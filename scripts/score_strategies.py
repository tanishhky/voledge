"""Score the two premium-driven strategies the paper reports, fairly.

For each strategy and window this runs the repo's own walk-forward
StrategyRunner (no look-ahead, net of costs) and reports:

  * the Sharpe ratio on returns in excess of T-bills (backend/perf.py),
  * SPY buy-and-hold over the same days,
  * for the GARCH strategy, a constant SPY/BIL mix holding the strategy's
    AVERAGE SPY weight, same rebalance days and costs. A de-risking rule beats
    a fully invested SPY almost mechanically; the fair question is whether
    timing beats the same average exposure held constant,
  * a 21-day block bootstrap of the Sharpe difference against that mix.

Windows: the one first published (data from 2019, so the GARCH model's
252-day burn-in ends before the 2020 crash) and the longest the ETFs allow,
both pinned so the paper reproduces. Writes paper/generated/numbers.tex and
paper/generated/scores.json.  Run from the repo root: python scripts/score_strategies.py
"""
from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from perf import excess_sharpe                                              # noqa: E402
from strategy_engine import (STRATEGY_TEMPLATES, StrategyConfig,           # noqa: E402
                             StrategyDefinition, StrategyRunner)

END = "2026-11-30"
WINDOWS = {
    "garch_volmanaged": {"Pub": ("2019-01-01", "2024-12-31"), "Long": ("2007-06-01", END)},
    "vix_vrp":          {"Pub": ("2019-01-01", "2024-12-31"), "Long": ("2011-10-04", END)},
}
CONST = '''
W = {w}
def detect_regime(data, config):
    return 0
def get_allocations(regime, data, tickers, config):
    return {{"SPY": W, "BIL": 1.0 - W}}
'''
OUT = ROOT / "paper" / "generated"
OUT.mkdir(parents=True, exist_ok=True)


def run(tid, start, end, code=None):
    t = STRATEGY_TEMPLATES[tid]
    d = StrategyDefinition(name=t["name"], tickers=t["default_tickers"], benchmark="SPY",
                           config=StrategyConfig(**t["default_config"]), regime_code=code or t["code"])
    return StrategyRunner(d).run(start_date=start, end_date=end)


def log_frame(res):
    df = pd.DataFrame(res["daily_log"])
    df["date"] = pd.to_datetime(df["date"])
    return df.set_index("date")


def stats(value: pd.Series, rf: pd.Series) -> dict:
    v = value.astype(float).dropna()
    r = v.pct_change().dropna()
    years = len(r) / 252
    return {"sharpe": excess_sharpe(r, rf), "cagr": float((v.iloc[-1] / v.iloc[0]) ** (1 / years) - 1),
            "vol": float(r.std() * np.sqrt(252)), "maxdd": float((v / v.cummax() - 1).min()),
            "start": str(v.index[0].date()), "end": str(v.index[-1].date())}


def boot_diff(a: pd.Series, b: pd.Series, rf: pd.Series, n_boot=2000, block=21, seed=0) -> dict:
    """Block bootstrap of the excess-Sharpe difference a - b on common days."""
    ra, rb = a.pct_change(), b.pct_change()
    idx = ra.dropna().index.intersection(rb.dropna().index)
    x = (ra[idx] - rf.reindex(idx).fillna(0)).to_numpy()
    y = (rb[idx] - rf.reindex(idx).fillna(0)).to_numpy()
    sr = lambda u: u.mean() / u.std() * np.sqrt(252)  # noqa: E731
    rng = np.random.default_rng(seed)
    n = len(x)
    d = []
    for _ in range(n_boot):
        st = rng.integers(0, n - block, n // block + 1)
        ii = np.concatenate([np.arange(s, s + block) for s in st])[:n]
        d.append(sr(x[ii]) - sr(y[ii]))
    d = np.array(d)
    return {"diff": float(sr(x) - sr(y)), "lo90": float(np.percentile(d, 5)),
            "hi90": float(np.percentile(d, 95)), "share_le0": float((d <= 0).mean())}


scores, macros = {}, {}


def mac(k, v, f="{:.2f}"):
    macros[k] = v if isinstance(v, str) else f.format(v)


for tid, short in (("garch_volmanaged", "G"), ("vix_vrp", "V")):
    for win, (start, end) in WINDOWS[tid].items():
        res = run(tid, start, end)
        lg = log_frame(res)
        rf = lg["rf"]
        s = stats(lg["portfolio_value"], rf)
        spy = stats(lg["benchmark_value"], rf)
        row = {"strategy": s, "spy": spy, "rf_source": res["metrics"]["sharpe_rf"]}
        if tid == "garch_volmanaged":
            w = float(np.mean([x["weights"]["SPY"] for x in res["rebalance_log"]]))
            cres = run(tid, start, end, code=CONST.format(w=round(w, 4)))
            cv = log_frame(cres)["portfolio_value"]
            row["mix_weight"] = w
            row["mix"] = stats(cv, rf)
            row["vs_mix"] = boot_diff(lg["portfolio_value"], cv, rf)
            row["vs_spy"] = boot_diff(lg["portfolio_value"], lg["benchmark_value"].astype(float), rf)
        scores[f"{tid}:{win}"] = row
        p = f"{short}{win}"
        for who, key in (("strategy", ""), ("spy", "Spy"), ("mix", "Mix")):
            if who not in row:
                continue
            x = row[who]
            mac(f"{p}{key}Sharpe", x["sharpe"]); mac(f"{p}{key}Cagr", 100 * x["cagr"], "{:.1f}")
            mac(f"{p}{key}Vol", 100 * x["vol"], "{:.1f}"); mac(f"{p}{key}DD", 100 * x["maxdd"], "{:.1f}")
        mac(f"{p}Start", pd.Timestamp(s["start"]).strftime("%B %Y"))
        mac(f"{p}End", pd.Timestamp(s["end"]).strftime("%B %Y"))
        if "mix" in row:
            mac(f"{p}MixW", 100 * row["mix_weight"], "{:.0f}")
            v = row["vs_mix"]
            mac(f"{p}DiffMix", v["diff"], "{:+.2f}"); mac(f"{p}DiffMixLo", v["lo90"], "{:+.2f}")
            mac(f"{p}DiffMixHi", v["hi90"], "{:+.2f}"); mac(f"{p}DiffMixLeZero", 100 * v["share_le0"], "{:.0f}")
            mac(f"{p}DDCutMix", 100 * (1 - row["strategy"]["maxdd"] / row["mix"]["maxdd"]), "{:.0f}")
            mac(f"{p}DDCutSpy", 100 * (1 - row["strategy"]["maxdd"] / row["spy"]["maxdd"]), "{:.0f}")
            v = row["vs_spy"]
            mac(f"{p}DiffSpy", v["diff"], "{:+.2f}"); mac(f"{p}DiffSpyLo", v["lo90"], "{:+.2f}")
            mac(f"{p}DiffSpyHi", v["hi90"], "{:+.2f}")
        print(tid, win, json.dumps({k: (round(v, 4) if isinstance(v, float) else v)
                                    for k, v in {**{f's_{a}': b for a, b in s.items()},
                                                 **{f'spy_{a}': b for a, b in spy.items()}}.items()}))
        if "mix" in row:
            print("   mix", round(row["mix_weight"], 3), {k: round(v, 4) if isinstance(v, float) else v for k, v in row["mix"].items()})
            print("   vs mix", {k: round(v, 3) for k, v in row["vs_mix"].items()})
            print("   vs spy", {k: round(v, 3) for k, v in row["vs_spy"].items()})

with open(OUT / "numbers.tex", "w") as fh:
    fh.write("% Generated by scripts/score_strategies.py. Do not edit by hand.\n")
    for k, v in macros.items():
        fh.write(f"\\newcommand{{\\{k}}}{{{v}}}\n")
with open(OUT / "scores.json", "w") as fh:
    json.dump({"end": END, "windows": WINDOWS, "scores": scores}, fh, indent=2)
print(f"wrote {len(macros)} macros")
