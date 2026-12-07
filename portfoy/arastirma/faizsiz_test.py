"""Faizsiz profil backtest. Uzun test için vekiller: SPUS<-AMAGX (Amana Growth, şer'i), UMMA<-EFA, SPRE<-VNQ,
SPSK<-%0 nakit (sukuk ETF yok; muhafazakâr). Kısa test: gerçek ETF'ler (UMMA 2022 öncesi EFA ile)."""
import sys, copy, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np, pandas as pd
import portfolio_engine as pe
from backtest import run, stats, line

def ret(t, start): return pe.fetch_one(t, start=start)["adj"].pct_change()

def build(start, real_from):
    R = pd.DataFrame({t: ret(t, start) for t in ["SPUS", "AMAGX", "UMMA", "EFA", "SPRE", "VNQ", "SPSK", "GLD", "SLV", "SPY"]})
    R = R[R.index >= start]
    out = pd.DataFrame(index=R.index)
    for real, proxy in [("SPUS", "AMAGX"), ("UMMA", "EFA"), ("SPRE", "VNQ"), ("SPSK", None)]:
        s = R[real].copy(); first = s.first_valid_index()
        s.loc[:first] = (R[proxy] if proxy else 0.0) if True else 0
        if proxy: s.loc[:first] = R[proxy].loc[:first]
        else: s.loc[:first] = 0.0
        out[real] = s
    out["GLD"], out["SLV"], out["SPY"] = R.GLD, R.SLV, R.SPY
    out = out.dropna()
    return (1 + out.fillna(0)).cumprod() * 100

def core_blend(nav, adj, cfg):
    r = adj.pct_change().fillna(0).loc[nav.index]
    w = dict(cfg["core"]); m = None; c = [1.0]
    for g in r.index[1:]:
        gr = sum(w[t] * (1 + r.at[g, t]) for t in w); c.append(c[-1] * gr)
        w = {t: w[t] * (1 + r.at[g, t]) / gr for t in w}
        if g.month != m: m = g.month; w = dict(cfg["core"])
    core = pd.Series(c, index=r.index)
    cw = cfg["core_weight"]
    blend = (cw * core.pct_change().fillna(0) + (1 - cw) * nav.pct_change().fillna(0) + 1).cumprod()
    return core, blend

pe.use_profile("faizsiz"); cfg = copy.deepcopy(pe.CONFIG)
for ad, start in [("UZUN (vekilli, GFC dahil)", "2007-01-01"), ("KISA (gerçek ETF'ler)", "2019-12-31")]:
    adj = build(start, None)
    sat, _ = run(cfg, None, adj=adj)
    core, blend = core_blend(sat, adj, cfg)
    spy = (adj.SPY / adj.SPY.loc[sat.index[0]]).loc[sat.index]
    print(f"\n## {ad}: {sat.index[0].date()} → {sat.index[-1].date()}")
    for n, s in [("Faizsiz uydu", sat), ("Faizsiz çekirdek", core), ("FAİZSİZ SİSTEM (%50/%50)", blend), ("SPY al-tut", spy)]:
        print(line(n, stats(s)))
