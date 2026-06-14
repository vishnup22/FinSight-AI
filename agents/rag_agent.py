from __future__ import annotations

import requests

from agents.base_agent import BaseAgent
from core.config import get_settings
from core.rag import rag_pipeline


class RAGAgent(BaseAgent):
    STANDARD_QUESTIONS = (
        "What are key risks for {symbol}?",
        "What is revenue outlook for {symbol}?",
        "What are growth drivers for {symbol}?",
        "What do analysts say about {symbol}?",
    )

    def __init__(self) -> None:
        super().__init__("rag")

    def run(self, state: dict) -> dict:
        meta = state.get("ticker_meta", {})
        symbol = meta.get("symbol", "")
        market = meta.get("market", "US")
        ingested = []
        try:
            if market == "US":
                ingested.extend(self._fetch_sec_filings(symbol))
            else:
                ingested.extend(self._fetch_bse_filings(symbol))
            ingested.extend(self._fetch_analyst_articles(symbol))
        except Exception as exc:
            self.log_error("RAG ingestion failed", exc)
            state.setdefault("errors", []).append(f"rag ingestion: {exc}")
        context: dict[str, list[dict]] = {}
        for template in self.STANDARD_QUESTIONS:
            question = template.format(symbol=symbol)
            try:
                context[question] = rag_pipeline.query(symbol, question, n_results=5)
            except Exception as exc:
                self.log_error(f"RAG query failed for {question}", exc)
                context[question] = []
        state["rag_context"] = {
            "ingested": ingested,
            "answers": context,
            "stats": self._safe_stats(),
        }
        return state

    def _fetch_sec_filings(self, symbol: str) -> list[dict]:
        cik = self._lookup_cik(symbol)
        if not cik:
            return []
        headers = {"User-Agent": "FinSight-AI contact@example.com"}
        url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"
        response = requests.get(url, headers=headers, timeout=20)
        response.raise_for_status()
        data = response.json()
        facts = data.get("facts", {}).get("us-gaap", {})
        lines = []
        for key in (
            "Revenues",
            "NetIncomeLoss",
            "Assets",
            "Liabilities",
            "OperatingIncomeLoss",
        ):
            units = facts.get(key, {}).get("units", {})
            for unit, values in units.items():
                for item in values[-8:]:
                    lines.append(
                        f"{key} {item.get('fy')} {item.get('fp')} {unit}: {item.get('val')}"
                    )
        text = "\n".join(lines)
        count = (
            rag_pipeline.ingest_text(text, symbol, "sec_companyfacts", url)
            if text
            else 0
        )
        return [{"source": url, "doc_type": "sec_companyfacts", "chunks": count}]

    def _lookup_cik(self, symbol: str) -> str:
        headers = {"User-Agent": "FinSight-AI contact@example.com"}
        response = requests.get(
            "https://www.sec.gov/files/company_tickers.json",
            headers=headers,
            timeout=20,
        )
        response.raise_for_status()
        for row in response.json().values():
            if row.get("ticker", "").upper() == symbol.upper():
                return str(row.get("cik_str", "")).zfill(10)
        return ""

    def _fetch_bse_filings(self, symbol: str) -> list[dict]:
        base_symbol = symbol.split(".")[0].upper()
        url = "https://api.bseindia.com/BseIndiaAPI/api/AnnSubCategoryGetData/w"
        params = {
            "pageno": 1,
            "strCat": "-1",
            "strPrevDate": "",
            "strScrip": base_symbol,
            "strSearch": "P",
            "strToDate": "",
            "strType": "C",
            "subcategory": "-1",
        }
        headers = {"User-Agent": "Mozilla/5.0", "Referer": "https://www.bseindia.com/"}
        response = requests.get(url, params=params, headers=headers, timeout=20)
        response.raise_for_status()
        rows = response.json().get("Table", [])
        ingested = []
        for row in rows[:10]:
            text = " ".join(
                (
                    str(row.get(key, ""))
                    for key in (
                        "NEWSUB",
                        "HEADLINE",
                        "MORE",
                        "CATEGORYNAME",
                        "SUBCATNAME",
                    )
                )
            )
            source = row.get("ATTACHMENTNAME") or url
            count = rag_pipeline.ingest_text(text, symbol, "bse_filing", source)
            ingested.append(
                {"source": source, "doc_type": "bse_filing", "chunks": count}
            )
        return ingested

    def _fetch_analyst_articles(self, symbol: str) -> list[dict]:
        api_key = get_settings().news_api_key
        if not api_key:
            return []
        response = requests.get(
            "https://newsapi.org/v2/everything",
            params={
                "q": f"{symbol} analyst OR outlook OR rating",
                "language": "en",
                "sortBy": "publishedAt",
                "pageSize": 20,
            },
            headers={"X-Api-Key": api_key},
            timeout=20,
        )
        response.raise_for_status()
        ingested = []
        for article in response.json().get("articles", []):
            text = " ".join(
                (
                    part
                    for part in (
                        article.get("title"),
                        article.get("description"),
                        article.get("content"),
                    )
                    if part
                )
            )
            if not text:
                continue
            source = article.get("url") or article.get("source", {}).get(
                "name", "NewsAPI"
            )
            count = rag_pipeline.ingest_text(text, symbol, "analyst_report", source)
            ingested.append(
                {"source": source, "doc_type": "analyst_report", "chunks": count}
            )
        return ingested

    def _safe_stats(self) -> dict:
        try:
            return rag_pipeline.stats()
        except Exception:
            return {}
