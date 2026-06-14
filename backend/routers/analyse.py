from __future__ import annotations

import asyncio
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

from fastapi import APIRouter, BackgroundTasks, HTTPException, Query

from backend.models import (
    AnalyseRequest,
    BacktestRequest,
    CompareRequest,
    JobResponse,
    PortfolioRequest,
)
from core.backtest import Backtester
from core.memory import memory
from core.model_registry import registry
from core.rag import rag_pipeline
from core.scheduler import WATCHLIST
from core.storage import storage
from orchestrator import orchestrator
from tools.sector_peers import get_peers

router = APIRouter(prefix="/api/v1", tags=["analysis"])

executor = ThreadPoolExecutor(max_workers=3)


@router.post("/analyse", response_model=JobResponse)
async def analyse(
    request: AnalyseRequest, background_tasks: BackgroundTasks
) -> JobResponse:
    job_id = str(uuid.uuid4())
    await storage.create_job(job_id, request.ticker, request.query)
    background_tasks.add_task(_run_single_job, job_id, request.ticker, request.query)
    return JobResponse(
        job_id=job_id, status="pending", message="Analysis job submitted"
    )


@router.post("/compare", response_model=JobResponse)
async def compare(
    request: CompareRequest, background_tasks: BackgroundTasks
) -> JobResponse:
    job_id = str(uuid.uuid4())
    ticker = f"{request.ticker_us},{request.ticker_india}"
    await storage.create_job(job_id, ticker, request.query)
    background_tasks.add_task(
        _run_compare_job, job_id, request.ticker_us, request.ticker_india, request.query
    )
    return JobResponse(
        job_id=job_id, status="pending", message="Comparison job submitted"
    )


@router.post("/portfolio", response_model=JobResponse)
async def portfolio(
    request: PortfolioRequest, background_tasks: BackgroundTasks
) -> JobResponse:
    job_id = str(uuid.uuid4())
    await storage.create_job(job_id, ",".join(request.tickers), request.query)
    background_tasks.add_task(
        _run_portfolio_job, job_id, request.tickers, request.query
    )
    return JobResponse(
        job_id=job_id, status="pending", message="Portfolio job submitted"
    )


@router.post("/backtest")
async def backtest(request: BacktestRequest) -> dict:
    try:
        start = datetime.fromisoformat(request.start)
        end = datetime.fromisoformat(request.end)
    except ValueError as exc:
        raise HTTPException(
            status_code=400, detail="start and end must be ISO dates"
        ) from exc
    days = (end - start).days
    if days < 183 or days > 1827:
        raise HTTPException(
            status_code=400, detail="date range must be between 6 months and 5 years"
        )
    if end <= start:
        raise HTTPException(status_code=400, detail="end date must be after start date")
    return Backtester().run(
        request.ticker,
        request.start,
        request.end,
        initial_capital=request.initial_capital,
    )


@router.get("/watchlist")
async def get_watchlist() -> dict:
    return {"tickers": WATCHLIST}


@router.post("/sector-compare")
async def sector_compare(request: AnalyseRequest) -> dict:
    peers = get_peers(request.ticker)
    tickers = [request.ticker, *peers]
    futures = {
        executor.submit(orchestrator.run, ticker, request.query, ""): ticker
        for ticker in tickers
    }
    results: dict[str, dict] = {}
    for future in as_completed(futures):
        ticker = futures[future]
        results[ticker] = orchestrator.serialise(future.result())
    return {"ticker": request.ticker, "peers": peers, "results": results}


@router.get("/status/{job_id}")
async def get_status(job_id: str) -> dict:
    job = await storage.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="job not found")
    return _serialise(job)


@router.get("/result/{job_id}")
async def get_result(job_id: str) -> dict:
    result = await storage.get_result(job_id)
    if result is None:
        raise HTTPException(status_code=404, detail="result not found")
    return result


@router.get("/result/{job_id}/evaluation")
async def get_evaluation(job_id: str) -> dict:
    result = await storage.get_result(job_id)
    if result is None:
        raise HTTPException(status_code=404, detail="result not found")
    return result.get("report_evaluation", {})


@router.post("/ingest")
async def ingest(body: dict) -> dict:
    missing = [
        key for key in ("ticker", "text", "doc_type", "source") if not body.get(key)
    ]
    if missing:
        raise HTTPException(
            status_code=400, detail=f"missing fields: {', '.join(missing)}"
        )
    chunks = rag_pipeline.ingest_text(
        body["text"], body["ticker"].strip().upper(), body["doc_type"], body["source"]
    )
    return {"chunks_ingested": chunks}


@router.get("/rag/query")
async def rag_query(
    ticker: str, question: str, n_results: int = Query(default=5, ge=1, le=20)
) -> dict:
    chunks = rag_pipeline.query(ticker.strip().upper(), question, n_results=n_results)
    return {"ticker": ticker.strip().upper(), "question": question, "chunks": chunks}


@router.get("/rag/stats")
async def rag_stats() -> dict:
    return rag_pipeline.stats()


@router.get("/memory/{ticker}")
async def get_memory(ticker: str) -> dict:
    ticker = ticker.strip().upper()
    return await memory.summary(ticker)


@router.get("/models/versions")
async def model_versions() -> dict:
    return registry.get_model_versions()


@router.get("/models/runs")
async def model_runs() -> dict:
    try:
        import mlflow

        experiment = mlflow.get_experiment_by_name("FinSight-AI")
        if experiment is None:
            return {"runs": []}
        rows = mlflow.search_runs([experiment.experiment_id], max_results=50)
        return {"runs": rows.to_dict(orient="records")}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


async def _run_single_job(job_id: str, ticker: str, query: str) -> None:
    await _run_job(job_id, lambda: orchestrator.run(ticker, query, job_id))


async def _run_compare_job(
    job_id: str, ticker_us: str, ticker_india: str, query: str
) -> None:
    await _run_job(
        job_id, lambda: orchestrator.run_comparison(ticker_us, ticker_india, query)
    )


async def _run_portfolio_job(job_id: str, tickers: list[str], query: str) -> None:
    await _run_job(job_id, lambda: orchestrator.run_portfolio(tickers, query))


async def _run_job(job_id: str, work) -> None:
    await storage.set_status(job_id, "running")
    loop = asyncio.get_running_loop()
    try:
        result = await loop.run_in_executor(executor, work)
        data = orchestrator.serialise(
            result if isinstance(result, dict) else {"result": result}
        )
        await storage.save_result(job_id, data)
        await storage.set_status(job_id, "completed")
    except Exception as exc:
        await storage.set_status(job_id, "failed", error=str(exc))


def _serialise(data: dict) -> dict:
    return orchestrator.serialise(data)
