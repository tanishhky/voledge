"""Sharpe ratios are on returns in excess of T-bills (perf.py)."""
import numpy as np
import pandas as pd

from perf import excess_sharpe, tbill_daily_returns
from strategy_engine import StrategyConfig, StrategyDefinition, StrategyRunner

ALL_BILLS = '''
def detect_regime(data, config):
    return 0
def get_allocations(regime, data, tickers, config):
    return {"SPY": 0.0, "BIL": 1.0}
'''


def _prices(n=900, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2015-01-01", periods=n)
    spy = 100 * np.exp(np.cumsum(0.0004 + 0.01 * rng.standard_normal(n)))
    bil = 100 * np.exp(np.cumsum(0.0002 + 0.00002 * rng.standard_normal(n)))   # ~5%/yr, tiny noise
    return pd.DataFrame({"SPY": spy, "BIL": bil}, index=idx)


def test_excess_sharpe_matches_definition():
    rng = np.random.default_rng(1)
    rf = pd.Series(0.0002, index=range(500))
    r = rf + 0.0005 + 0.01 * pd.Series(rng.standard_normal(500))
    ex = r - rf
    assert np.isclose(excess_sharpe(r, rf), ex.mean() / ex.std() * np.sqrt(252))


def test_tbill_series_prefers_bil_and_falls_back_to_none():
    px = _prices()
    rf, src = tbill_daily_returns(px)
    assert src == "BIL" and np.isclose(rf.iloc[5], px["BIL"].pct_change().iloc[5])
    rf0, src0 = tbill_daily_returns(px[["SPY"]], fetch=False)
    assert src0 == "none" and (rf0 == 0).all()


def test_holding_only_bills_earns_no_sharpe():
    """The old CAGR/vol ratio scored a T-bill-only strategy at roughly
    5% / 0.03% vol, i.e. in the hundreds. On excess returns it is about zero."""
    px = _prices()
    defn = StrategyDefinition(name="bills", tickers=["SPY", "BIL"], benchmark="SPY",
                              config=StrategyConfig(rebalance_days=21, min_training_days=252,
                                                    transaction_cost=0.0),
                              regime_code=ALL_BILLS)
    res = StrategyRunner(defn).run(data=px)
    m = res["metrics"]
    assert m["sharpe_rf"] == "BIL"
    assert abs(m["sharpe"]) < 0.5
    assert all("rf" in row for row in res["daily_log"])
