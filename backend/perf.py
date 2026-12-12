"""One definition of the Sharpe ratio for every engine.

Sharpe = mean(daily return - daily T-bill return) / std(same) * sqrt(252).

Until December 2026 the engines reported CAGR / volatility under the name
"Sharpe". That ratio ignores the risk-free rate, so a strategy that sits in
T-bills part of the time gets credit for the bill yield, which flatters any
de-risking strategy against a fully invested benchmark.
"""
from __future__ import annotations

from typing import Optional, Tuple

import numpy as np
import pandas as pd

TBILL_ETF = "BIL"          # SPDR 1-3 month T-bill ETF (total return via adjusted close)
TBILL_YIELD = "^IRX"       # 13-week T-bill discount yield, percent


def tbill_daily_returns(data: pd.DataFrame, fetch: bool = False) -> Tuple[pd.Series, str]:
    """Daily T-bill return aligned to ``data.index`` and the name of its source.

    Uses the BIL column when the strategy's data has it. Otherwise, if
    ``fetch`` is true, the 13-week bill yield from Yahoo (yield / 100 / 252).
    Falls back to zero, labelled ``"none"``, so offline runs still work.
    """
    idx = data.index
    if TBILL_ETF in data.columns:
        r = data[TBILL_ETF].astype(float).pct_change()
        return r.reindex(idx).fillna(0.0), TBILL_ETF
    if fetch:
        try:
            import yfinance as yf
            y = yf.download(TBILL_YIELD, start=str(pd.Timestamp(idx[0]).date()),
                            end=str((pd.Timestamp(idx[-1]) + pd.Timedelta(days=5)).date()),
                            progress=False)
            y = y["Close"]
            if isinstance(y, pd.DataFrame):
                y = y.iloc[:, 0]
            r = (y.astype(float) / 100.0 / 252.0).reindex(idx).ffill().fillna(0.0)
            if r.abs().sum() > 0:
                return r, TBILL_YIELD
        except Exception:  # noqa: BLE001  (offline or Yahoo hiccup)
            pass
    return pd.Series(0.0, index=idx), "none"


def excess_sharpe(returns: pd.Series, rf: Optional[pd.Series] = None) -> float:
    """Annualized Sharpe ratio of daily returns in excess of ``rf``."""
    r = pd.Series(returns, dtype=float).dropna()
    if rf is not None:
        r = r - pd.Series(rf, dtype=float).reindex(r.index).fillna(0.0)
    sd = r.std()
    if len(r) < 2 or not np.isfinite(sd) or sd == 0:
        return 0.0
    return float(r.mean() / sd * np.sqrt(252))


def log_excess_sharpe(df: pd.DataFrame, value_col: str = "portfolio_value") -> float:
    """Sharpe from a daily_log frame; uses its ``rf`` column when present."""
    v = df[value_col].astype(float)
    ret = v.pct_change()
    rf = df["rf"].astype(float) if "rf" in df.columns else None
    mask = ret.notna()
    return excess_sharpe(ret[mask], None if rf is None else rf[mask])
