from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from orchestrator import Orchestrator

st.set_page_config(page_title="Finance Agent System", layout="wide")


def _signal_color(signal: str) -> str:
    if signal == "BUY":
        return "#28a745"
    if signal == "SELL":
        return "#dc3545"
    return "#6c757d"


def _signal_badge(label: str, signal: str) -> None:
    color = _signal_color(signal)
    st.markdown(
        f'**{label}** <span style="background:{color};color:white;padding:4px 12px;border-radius:4px;font-weight:bold;">{signal}</span>',
        unsafe_allow_html=True,
    )


def _current_price(state: dict) -> float | None:
    ph = state.get("price_history")
    if ph is not None and len(ph) > 0:
        return float(ph["Close"].iloc[-1])
    return None


def _price_chart(state: dict) -> go.Figure:
    ph = state.get("price_history")
    ticker = state["ticker_meta"]["symbol"]
    fig = go.Figure()
    if ph is None or len(ph) == 0:
        fig.update_layout(
            title=f"{ticker} — 1 Year Price History",
            xaxis_title="Date",
            yaxis_title="Price",
        )
        return fig
    fig.add_trace(
        go.Scatter(x=ph.index, y=ph["Close"], name="Close", line=dict(color="#1f77b4"))
    )
    if len(ph) >= 50:
        sma50 = ph["Close"].rolling(50).mean()
        fig.add_trace(
            go.Scatter(x=ph.index, y=sma50, name="SMA 50", line=dict(color="#ff7f0e"))
        )
    if len(ph) >= 200:
        sma200 = ph["Close"].rolling(200).mean()
        fig.add_trace(
            go.Scatter(x=ph.index, y=sma200, name="SMA 200", line=dict(color="#2ca02c"))
        )
    fig.update_layout(
        title=f"{ticker} — 1 Year Price History",
        xaxis_title="Date",
        yaxis_title="Price",
    )
    return fig


def _rsi_gauge(rsi: float | None) -> go.Figure:
    value = rsi if rsi is not None else 50.0
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=value,
            gauge={
                "axis": {"range": [0, 100]},
                "bar": {"color": "#1f77b4"},
                "steps": [
                    {"range": [0, 30], "color": "#ffcdd2"},
                    {"range": [30, 70], "color": "#e8f5e9"},
                    {"range": [70, 100], "color": "#ffcdd2"},
                ],
                "threshold": {"line": {"color": "red", "width": 2}, "value": 70},
            },
            title={"text": "RSI (14)"},
        )
    )
    fig.update_layout(height=300)
    return fig


def _sentiment_pie(sentiment: dict) -> go.Figure:
    fig = go.Figure(
        data=[
            go.Pie(
                labels=["Bullish", "Bearish", "Neutral"],
                values=[
                    sentiment.get("bullish_pct", 0),
                    sentiment.get("bearish_pct", 0),
                    sentiment.get("neutral_pct", 0),
                ],
                title="Sentiment Distribution",
            )
        ]
    )
    fig.update_layout(title="Headline Sentiment Breakdown")
    return fig


def _render_analysis(state: dict) -> None:
    meta = state["ticker_meta"]
    st.title(f"{meta['symbol']} — {meta['market']} Market")
    price = _current_price(state)
    fund = state.get("fundamental", {})
    tech = state.get("technical", {})
    sent = state.get("sentiment", {})
    risk = state.get("risk", {})
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Current Price", f"{price:.2f}" if price else "N/A")
    c2.metric("P/E Ratio", fund.get("pe_ratio", "N/A"))
    c3.metric("RSI", f"{tech.get('rsi', 'N/A'):.1f}" if tech.get("rsi") else "N/A")
    c4.metric("Beta", risk.get("beta", "N/A"))
    c5.metric("Sentiment", f"{sent.get('bullish_pct', 0):.1f}% Bullish")
    bc1, bc2, bc3 = st.columns(3)
    with bc1:
        _signal_badge("Fundamental Signal", fund.get("signal", "HOLD"))
    with bc2:
        _signal_badge("Technical Signal", tech.get("signal", "HOLD"))
    with bc3:
        _signal_badge("Sentiment Signal", sent.get("signal", "HOLD"))
    st.plotly_chart(_price_chart(state), use_container_width=True)
    tabs = st.tabs(["Report", "Fundamental", "Technical", "Sentiment", "Risk"])
    with tabs[0]:
        st.markdown(state.get("report", "No report generated."))
    with tabs[1]:
        fc1, fc2 = st.columns(2)
        fc1.write(f"**P/E Ratio:** {fund.get('pe_ratio', 'N/A')}")
        fc1.write(f"**ROE:** {fund.get('roe', 'N/A')}%")
        fc1.write(f"**Debt/Equity:** {fund.get('debt_equity', 'N/A')}")
        fc2.write(f"**Revenue Growth:** {fund.get('revenue_growth', 'N/A')}%")
        fc2.write(f"**Gross Margin:** {fund.get('gross_margin', 'N/A')}%")
        fc2.write(
            f"**Signal:** {fund.get('signal', 'N/A')} ({fund.get('confidence', 'N/A')}% confidence)"
        )
    with tabs[2]:
        st.plotly_chart(_rsi_gauge(tech.get("rsi")), use_container_width=True)
        st.write(f"**MACD:** {tech.get('macd_signal', 'N/A')}")
        st.markdown(f"**Trend:** `{tech.get('trend', 'N/A')}`")
        st.write(
            f"**SMA 50:** {tech.get('sma_50', 'N/A')} | **SMA 200:** {tech.get('sma_200', 'N/A')}"
        )
        st.write(
            f"**Bollinger Upper/Lower:** {tech.get('bollinger_upper', 'N/A')} / {tech.get('bollinger_lower', 'N/A')}"
        )
    with tabs[3]:
        st.plotly_chart(_sentiment_pie(sent), use_container_width=True)
        st.write("**Top Headlines:**")
        for headline in sent.get("top_headlines", []):
            st.write(f"- {headline}")
    with tabs[4]:
        rc1, rc2, rc3, rc4 = st.columns(4)
        rc1.metric("Beta", risk.get("beta", "N/A"))
        rc2.metric(
            "Volatility (Annual)", f"{risk.get('volatility_annual', 0) * 100:.2f}%"
        )
        rc3.metric("Sharpe Ratio", risk.get("sharpe_ratio", "N/A"))
        rc4.metric("95% VaR (Daily)", f"{risk.get('var_95', 0) * 100:.2f}%")
        st.markdown(f"**Risk Level:** `{risk.get('risk_level', 'N/A')}`")
        if risk.get("fx_risk"):
            st.warning(
                "FX Risk: This stock is denominated in INR and carries currency exposure."
            )
    errors = state.get("errors", [])
    if errors:
        with st.expander("Warnings"):
            for err in errors:
                st.error(err)


def _comparison_table(state_us: dict, state_in: dict) -> None:
    rows = []
    for label, st_data in [("US", state_us), ("India", state_in)]:
        meta = st_data["ticker_meta"]
        fund = st_data.get("fundamental", {})
        tech = st_data.get("technical", {})
        sent = st_data.get("sentiment", {})
        risk = st_data.get("risk", {})
        price = _current_price(st_data)
        rows.append(
            {
                "Market": label,
                "Ticker": meta["symbol"],
                "Price": f"{price:.2f}" if price else "N/A",
                "Fundamental": fund.get("signal", "N/A"),
                "Technical": tech.get("signal", "N/A"),
                "Sentiment": sent.get("signal", "N/A"),
                "Risk Level": risk.get("risk_level", "N/A"),
            }
        )
    st.subheader("Comparison Summary")
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


def main() -> None:
    st.sidebar.title("Finance Agent System")
    ticker = st.sidebar.text_input("Ticker", placeholder="e.g. AAPL or RELIANCE.NS")
    mode = st.sidebar.selectbox(
        "Mode", ["Single Stock Analysis", "US vs India Comparison"]
    )
    ticker_india = ""
    if mode == "US vs India Comparison":
        ticker_india = st.sidebar.text_input(
            "India Ticker", placeholder="e.g. RELIANCE.NS"
        )
    query = st.sidebar.text_area(
        "Your question", placeholder="e.g. Should I invest for 1 year?"
    )
    run_btn = st.sidebar.button("Run Analysis")
    with st.sidebar.expander("Market Guide"):
        st.write("US tickers need no suffix.")
        st.write("Indian NSE stocks: add .NS (e.g. INFY.NS).")
        st.write("Indian BSE stocks: add .BO.")
    if not run_btn:
        st.info("Enter a ticker and click **Run Analysis** to begin.")
        return
    if not ticker.strip():
        st.error("Please enter a ticker symbol.")
        return
    orchestrator = Orchestrator()
    try:
        with st.spinner("Running 6 agents..."):
            if mode == "US vs India Comparison":
                if not ticker_india.strip():
                    st.error("Please enter an India ticker for comparison mode.")
                    return
                result = orchestrator.run_comparison(
                    ticker.strip(), ticker_india.strip(), query
                )
                _comparison_table(result["us"], result["india"])
                col1, col2 = st.columns(2)
                with col1:
                    _render_analysis(result["us"])
                with col2:
                    _render_analysis(result["india"])
            else:
                state = orchestrator.run(ticker.strip(), query)
                _render_analysis(state)
    except RuntimeError as exc:
        st.error(str(exc))
    except Exception as exc:
        st.error(f"Analysis failed: {exc}")


if __name__ == "__main__":
    main()
