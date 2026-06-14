from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import aiosqlite


class AgentMemory:
    def __init__(self, db_path: str = "./data/memory.sqlite") -> None:
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    async def _ensure_schema(self) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "\n                CREATE TABLE IF NOT EXISTS memories (\n                    id INTEGER PRIMARY KEY AUTOINCREMENT,\n                    ticker TEXT NOT NULL,\n                    agent_name TEXT NOT NULL,\n                    signal TEXT NOT NULL,\n                    confidence REAL NOT NULL,\n                    key_metrics TEXT NOT NULL,\n                    created_at TEXT NOT NULL\n                )\n                "
            )
            await db.execute(
                "CREATE INDEX IF NOT EXISTS idx_memories_ticker_agent ON memories(ticker, agent_name, created_at)"
            )
            await db.commit()

    async def store(
        self,
        ticker: str,
        agent_name: str,
        signal: str,
        confidence: float,
        key_metrics: dict[str, Any],
    ) -> None:
        await self._ensure_schema()
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "\n                INSERT INTO memories (ticker, agent_name, signal, confidence, key_metrics, created_at)\n                VALUES (?, ?, ?, ?, ?, ?)\n                ",
                (
                    ticker,
                    agent_name,
                    signal,
                    float(confidence),
                    json.dumps(key_metrics, default=str),
                    datetime.now(timezone.utc).isoformat(),
                ),
            )
            await db.commit()

    async def recall(self, ticker: str, agent_name: str, limit: int = 5) -> list[dict]:
        await self._ensure_schema()
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "\n                SELECT id, ticker, agent_name, signal, confidence, key_metrics, created_at\n                FROM memories\n                WHERE ticker = ? AND agent_name = ?\n                ORDER BY datetime(created_at) DESC, id DESC\n                LIMIT ?\n                ",
                (ticker, agent_name, int(limit)),
            )
            rows = await cursor.fetchall()
        return [self._row_to_dict(row) for row in rows]

    async def trend(self, ticker: str, agent_name: str) -> dict:
        await self._ensure_schema()
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "\n                SELECT signal\n                FROM memories\n                WHERE ticker = ? AND agent_name = ?\n                ORDER BY datetime(created_at) DESC, id DESC\n                LIMIT 10\n                ",
                (ticker, agent_name),
            )
            rows = await cursor.fetchall()
        signals = [row[0] for row in reversed(rows)]
        if not signals:
            trend = "mixed"
        elif len(set(signals)) == 1:
            trend = f"consistently_{signals[-1]}"
        elif len(signals) >= 3 and len(set(signals[-3:])) == 1:
            trend = f"shifting_to_{signals[-1]}"
        elif signals[-1] != signals[0]:
            trend = f"shifting_to_{signals[-1]}"
        else:
            trend = "mixed"
        return {"trend": trend, "signals": signals}

    async def summary(self, ticker: str) -> dict:
        await self._ensure_schema()
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "\n                SELECT agent_name, signal, confidence, created_at\n                FROM memories\n                WHERE ticker = ?\n                ORDER BY datetime(created_at), id\n                ",
                (ticker,),
            )
            rows = await cursor.fetchall()
        history = [dict(row) for row in rows]
        return {
            "first_seen": history[0]["created_at"] if history else None,
            "analysis_count": len(history),
            "signal_history": history,
        }

    def store_and_recall_sync(
        self,
        ticker: str,
        agent_name: str,
        signal: str,
        confidence: float,
        key_metrics: dict[str, Any],
        limit: int = 5,
    ) -> dict:
        async def _run() -> dict:
            await self.store(ticker, agent_name, signal, confidence, key_metrics)
            return {
                "recent": await self.recall(ticker, agent_name, limit=limit),
                "trend": await self.trend(ticker, agent_name),
            }

        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(_run())
        loop = asyncio.new_event_loop()
        try:
            return loop.run_until_complete(_run())
        finally:
            loop.close()

    def _row_to_dict(self, row: aiosqlite.Row) -> dict:
        data = dict(row)
        try:
            data["key_metrics"] = json.loads(data["key_metrics"])
        except (TypeError, json.JSONDecodeError):
            data["key_metrics"] = {}
        return data


memory = AgentMemory()
