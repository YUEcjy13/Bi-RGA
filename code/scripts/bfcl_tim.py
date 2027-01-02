"""biStrat TIM on BFCL rollouts (work order 2027-01-31 C).

The 29.5% TIM prediction was derived for a *stratified baseline* under dR ~ 0.  On
BFCL we previously reported 12.54% removed gradient mass, but that was biTraj
(module 2).  This script computes the stratified arms instead, token-weighted:

    TIM = sum|A_final - A_van| * n_tok / sum|A_van| * n_tok

``n_tok`` is the per-turn completion length; the diagnostic written before
2027-01-31 has no token counts, so it falls back to turn weights of 1 and says so.
Stratification keys on ``is_diverse`` (the scaffold flag in this environment).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def vanilla_adv(group):
    R = [r["reward"] for r in group]
    mu = sum(R) / len(R)
    sd = (sum((x - mu) ** 2 for x in R) / len(R)) ** 0.5
    return [(r - mu) / sd if sd > 0 else 0.0 for r in R]


def stratified_adv(group, eta=2.0, weight=None):
    R = [r["reward"] for r in group]
    mu_g = sum(R) / len(R)
    sd = (sum((x - mu_g) ** 2 for x in R) / len(R)) ** 0.5
    mus = {}
    for key in (True, False):
        S = [r["reward"] for r in group if bool(r["is_diverse"]) == key]
        mus[key] = (sum(S) / len(S)) if S else mu_g
    out = []
    for r in group:
        m = bool(r["is_diverse"])
        S = [x["reward"] for x in group if bool(x["is_diverse"]) == m]
        w = (len(S) / (len(S) + eta)) if weight is None else weight
        shift = 0.0 if sd <= 0 else w * (mus[m] - mu_g) / sd
        out.append(shift)
    return out


def tim(group, mode="strat", eta=2.0, weight=None):
    a_van = vanilla_adv(group)
    if mode == "strat":
        shift = stratified_adv(group, eta=eta, weight=weight)
    elif mode == "eb":
        shift = stratified_adv(group, eta=eta, weight=weight)
    else:                                                  # biTraj (module 2)
        shift = [0.0] * len(group)
    num = den = 0.0
    for r, a, sh in zip(group, a_van, shift):
        ntok = r.get("ntoks") or [1] * max(1, r["turns"])
        for role, n in zip(r["roles"] + ["norm"] * (len(ntok) - len(r["roles"])), ntok):
            w = float(n)
            den += abs(a) * w
            if mode == "biTraj":
                final = min(a, 0.0) if role == "err" else (max(a, 0.0) if role == "rec" else a)
            else:
                final = a - sh
            num += abs(final - a) * w
    return num, den


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--episodes", required=True)
    ap.add_argument("--g", type=int, default=8)
    ap.add_argument("--eta", type=float, default=2.0)
    args = ap.parse_args()
    d = json.loads(Path(args.episodes).read_text())
    eps = d["episodes"]
    has_tok = any(e.get("ntoks") for e in eps)
    groups = [eps[i:i + args.g] for i in range(0, len(eps), args.g)]
    R_h = [e["reward"] for e in eps if e["is_diverse"]]
    R_n = [e["reward"] for e in eps if not e["is_diverse"]]
    out = {"file": args.episodes, "n": len(eps), "weights": "tokens" if has_tok else "turns",
           "R_hint": sum(R_h) / max(1, len(R_h)), "R_no_hint": sum(R_n) / max(1, len(R_n)),
           "dR": (sum(R_h) / max(1, len(R_h)) - sum(R_n) / max(1, len(R_n)))}
    # EB weight from the same groups (tau^2 = max(0, mean d^2 - mean v), unbiased v)
    def eb_groups():
        ds, vs = [], []
        for g in groups:
            h = [x["reward"] for x in g if x["is_diverse"]]
            c = [x["reward"] for x in g if not x["is_diverse"]]
            if not h or not c:
                continue
            mh, mc = sum(h) / len(h), sum(c) / len(c)
            ds.append(mh - mc)
            vs.append(mh * (1 - mh) / max(len(h) - 1, 1) + mc * (1 - mc) / max(len(c) - 1, 1))
        if not ds:
            return 0.0, 0.0
        return max(0.0, sum(x * x for x in ds) / len(ds) - sum(vs) / len(vs)), sum(vs) / len(vs)

    tau2, v_bar = eb_groups()
    w_eb = tau2 / (tau2 + v_bar) if tau2 > 0 else 0.0
    out["eb_weight"] = w_eb
    out["eb_tau2"] = tau2
    for mode in ("strat", "eb", "biTraj"):
        wt = w_eb if mode == "eb" else None
        num = den = 0.0
        for g in groups:
            n, dd = tim(g, mode=mode, eta=args.eta, weight=wt)
            num += n
            den += dd
        out[f"TIM_{mode}"] = num / den if den else None
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
