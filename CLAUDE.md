## FinSight-AI Skills

Start the API before any skill:

```bash
python backend/run.py
# or: make run
```

Verify: `GET http://localhost:8000/health`

| Skill | Purpose |
|-------|---------|
| `/analyse TICKER [question]` | Full single-stock analysis |
| `/compare US INDIA` | US vs Indian stock side-by-side |
| `/portfolio T1 T2 ...` | Equal-weight vs max-Sharpe allocation |
| `/backtest TICKER [start end]` | Historical signal backtest |
| `/sector TICKER` | Stock vs sector peers (sync) |
| `/digest` | Analyse entire watchlist |

Shared API notes: [skills/reference.md](skills/reference.md)
