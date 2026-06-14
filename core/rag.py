from __future__ import annotations

from pathlib import Path
from typing import Any

import chromadb
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer


class RAGPipeline:
    def __init__(
        self,
        persist_path: str = "./data/chroma",
        collection_name: str = "financial_documents",
        embedding_model: str = "all-MiniLM-L6-v2",
    ) -> None:
        Path(persist_path).mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(path=persist_path)
        self.embedder = SentenceTransformer(embedding_model)
        self.collection = self.client.get_or_create_collection(name=collection_name)

    def ingest_text(self, text: str, ticker: str, doc_type: str, source: str) -> int:
        chunks = self._chunk_text(text or "")
        if not chunks:
            return 0

        embeddings = self.embedder.encode(chunks, convert_to_numpy=True).tolist()
        existing_count = self.collection.count()
        ids = [
            f"{ticker}:{doc_type}:{source}:{existing_count + index}"
            for index in range(len(chunks))
        ]
        metadatas = [
            {
                "ticker": ticker,
                "doc_type": doc_type,
                "source": source,
                "chunk_index": index,
            }
            for index in range(len(chunks))
        ]
        self.collection.add(
            ids=ids,
            documents=chunks,
            embeddings=embeddings,
            metadatas=metadatas,
        )
        return len(chunks)

    def ingest_pdf(self, path: str, ticker: str, doc_type: str) -> int:
        reader = PdfReader(path)
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
        return self.ingest_text(text, ticker=ticker, doc_type=doc_type, source=path)

    def query(self, ticker: str, question: str, n_results: int = 5) -> list[dict]:
        return self._query(question, n_results=n_results, where={"ticker": ticker})

    def query_cross_market(self, question: str, n_results: int = 10) -> list[dict]:
        return self._query(question, n_results=n_results, where=None)

    def delete_ticker(self, ticker: str) -> None:
        self.collection.delete(where={"ticker": ticker})

    def stats(self) -> dict:
        total = self.collection.count()
        tickers: set[str] = set()
        if total:
            data = self.collection.get(include=["metadatas"], limit=total)
            for metadata in data.get("metadatas", []) or []:
                if metadata and metadata.get("ticker"):
                    tickers.add(str(metadata["ticker"]))
        return {
            "total_documents": total,
            "tickers": sorted(tickers),
            "collection_size": total,
        }

    def _query(self, question: str, n_results: int, where: dict[str, Any] | None) -> list[dict]:
        embedding = self.embedder.encode([question], convert_to_numpy=True).tolist()[0]
        kwargs: dict[str, Any] = {
            "query_embeddings": [embedding],
            "n_results": n_results,
            "include": ["documents", "metadatas", "distances"],
        }
        if where:
            kwargs["where"] = where
        result = self.collection.query(**kwargs)
        documents = (result.get("documents") or [[]])[0]
        metadatas = (result.get("metadatas") or [[]])[0]
        distances = (result.get("distances") or [[]])[0]
        rows: list[dict] = []
        for text, metadata, distance in zip(documents, metadatas, distances):
            metadata = metadata or {}
            rows.append(
                {
                    "text": text,
                    "source": metadata.get("source", ""),
                    "doc_type": metadata.get("doc_type", ""),
                    "distance": distance,
                }
            )
        return rows

    def _chunk_text(self, text: str, size: int = 500, overlap: int = 50) -> list[str]:
        cleaned = " ".join(text.split())
        if not cleaned:
            return []
        chunks: list[str] = []
        start = 0
        while start < len(cleaned):
            chunk = cleaned[start : start + size].strip()
            if chunk:
                chunks.append(chunk)
            if start + size >= len(cleaned):
                break
            start += size - overlap
        return chunks


rag_pipeline = RAGPipeline()
