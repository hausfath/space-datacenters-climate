"""Out-of-sample checks. Prints and writes data/holdouts.json.
1. Soot-ozone power law: fit on Maloney 2022's 10 and 30 Gg/yr runs, predict 100; cross-predict Maloney <-> Tsigaridis 2024.
2. Particle-surface ozone scaling (anchored on Vattioni 2025) against Weisenstein et al. 2015, which it was not fitted to.
"""
import json, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
res = {}
# ---- 1. soot
mal = {10: 3.5, 30: 9.05, 100: 20.0}            # Gg/yr -> DU loss, Maloney 2022 Table 1
tsi = {8.4: 2.0, 84.0: 13.0}                    # Tsigaridis 2024 BC-only, 1k and 10k launches (soot rates derived from its launch numbers)
b = np.log(mal[30] / mal[10]) / np.log(3); a = mal[10] / 10 ** b
fit = lambda E, a, b: a * E ** b
res["soot"] = dict(
    fit_low_two=dict(a=round(a, 3), b=round(b, 3), predicted_100=round(fit(100, a, b), 1), published_100=mal[100], error_pct=round((fit(100, a, b) / mal[100] - 1) * 100)),
    maloney_fit_on_tsigaridis={str(E): dict(pred=round(fit(E, 0.61, 0.76), 1), pub=v, error_pct=round((fit(E, 0.61, 0.76) / v - 1) * 100)) for E, v in tsi.items()},
    tsigaridis_fit_on_maloney={str(E): dict(pred=round(fit(E, 0.36, 0.81), 1), pub=v, error_pct=round((fit(E, 0.36, 0.81) / v - 1) * 100)) for E, v in mal.items()})
# ---- 2. surfaces: loss % = 1.3 * (A / 1.2e13 m2) ** x, x ~ U(0.5, 0.75); chlorine factor 1 (Weisenstein: 3.4 ppbv, near present)
RHO = 3950.0
def pred(burden_tg, r_nm):
    area = burden_tg * 1e9 * 3.0 / (RHO * r_nm * 1e-9)
    return area, [1.3 * (area / 1.2e13) ** x for x in (0.5, 0.625, 0.75)]
cases = [("240 nm, 4 Tg/yr (burden 4.6 Tg, stated)", 4.6, 240, 3.7),
         ("80 nm, 1 Tg/yr (burden not stated; 1.0 Tg assumed)", 1.0, 80, 5.0),
         ("80 nm, 1 Tg/yr (burden not stated; 1.5 Tg assumed)", 1.5, 80, 5.0)]
res["surface"] = []
for name, B, r, pub in cases:
    area, p = pred(B, r)
    res["surface"].append(dict(case=name, area_m2=float(f"{area:.3g}"), predicted_pct=[round(x, 2) for x in p], published_pct=pub, published_over_predicted=round(pub / p[1], 1)))
# ---- 2b. like for like: Weisenstein uses the lab reaction probability on bare alumina only, and 70-92% of its alumina is coated
b_hi = np.log(20 / 9) / np.log(4.1)
res["surface_like_for_like"] = []
for name, B, r, pub in cases:
    R = B * 1e9 * 3.0 / (RHO * r * 1e-9) / 1.2e13
    v = [9.0 * (bare * R) ** x for bare in (0.08, 0.30) for x in (0.5, b_hi)]
    res["surface_like_for_like"].append(dict(case=name, predicted_pct=[round(min(v), 1), round(max(v), 1)], published_pct=pub))
json.dump(res, open(os.path.join(HERE, "..", "data", "holdouts.json"), "w"), indent=1)
print(json.dumps(res, indent=1))
