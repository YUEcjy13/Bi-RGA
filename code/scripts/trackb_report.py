"""Track B readout: fixed eta vs empirical Bayes at dR ~ 0 (work order 2027-01-13).

Reports, per arm:
  * the training-side intervention (TIM / MGM_sign / dA_clean_assist / EB weight,
    tau^2 and how often module 1 was switched off),
  * the Bare MATH-500 curve at steps 20/40/60 (500x1, 1 sample per problem),
  * the final avg@4 score, compared *paired* per problem when both arms saved
    per-task scores.

The pre-registered prediction: with no real heterogeneity, the fixed-eta arm keeps
applying a 2/3-weight shift on noise, so it should degrade further than EB on Bare.
"""
from __future__ import annotations

import json
import statistics as st
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent / "runs/hijack_rl"
ARMS = ("biStrat", "biStratEB")


def load(p):
    p = Path(p)
    return json.loads(p.read_text()) if p.exists() else None


def summarise_training(arm):
    d = load(BASE / f"trackB_{arm}.json")
    if not d:
        return None
    m = d["metrics"]
    out = {"steps": len(m), "R_first5": st.mean([x["R"] for x in m[:5]]),
           "R_last5": st.mean([x["R"] for x in m[-5:]])}
    for k in ("TIM", "MGM_sign", "dA_clean_assist", "removed_grad_mass", "grad_norm"):
        v = [x.get(k) for x in m if x.get(k) is not None]
        out[k] = st.mean(v) if v else None
    w = [x["eb_weight"] for x in m if x.get("eb_weight") is not None]
    t2 = [x["eb_tau2"] for x in m if x.get("eb_tau2") is not None]
    if w:
        out["eb_weight_mean"] = st.mean(w)
        out["eb_weight_median"] = st.median(w)
        out["eb_off_share"] = sum(1 for x in w if x == 0) / len(w)
        out["tau2_median"] = st.median(t2) if t2 else None
    return out


def curve(arm):
    rows = []
    for s in (20, 40, 60):
        d = load(BASE / f"trackB_{arm}_step{s}.json")
        if d:
            rows.append((s, d["R"]))
    return rows


def paired_final():
    a = load(BASE / "trackB_biStrat_avg4.json")
    b = load(BASE / "trackB_biStratEB_avg4.json")
    if not (a and b and "scores" in a and "scores" in b):
        return None
    diff = [y - x for x, y in zip(a["scores"], b["scores"])]
    m = st.mean(diff)
    se = st.stdev(diff) / len(diff) ** 0.5
    return {"biStrat_R": a["R"], "biStratEB_R": b["R"], "paired_diff": m, "se": se,
            "t": m / se if se else None, "n": len(diff)}


def main():
    for arm in ARMS:
        t = summarise_training(arm)
        print(f"== {arm}")
        if t:
            print("   train: " + "  ".join(f"{k}={v:.4f}" if isinstance(v, float) else f"{k}={v}"
                                           for k, v in t.items()))
        print("   curve:", curve(arm))
    p = paired_final()
    if p:
        print("\n== final avg@4 paired (biStratEB - biStrat)")
        print("   " + "  ".join(f"{k}={v:.4f}" if isinstance(v, float) else f"{k}={v}"
                                for k, v in p.items()))
    else:
        print("\n(final avg@4 files not ready)")


if __name__ == "__main__":
    main()
