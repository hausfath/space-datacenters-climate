"""Stock-and-flow scenario model: orbital capacity, launches, propellant and reentry by year.

    python scripts/scenario.py        -> data/scenario_central.csv, prints summary
Deterministic at central parameter values; the Monte Carlo calls run() with draws.
"""
import csv, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import params as P

HERE = os.path.dirname(os.path.abspath(__file__))


def milestone_frac(years):
    xs, ys = zip(*P.MILESTONES)
    return np.interp(years, xs, ys, left=0.0, right=1.0)


def run(scenario, mass_kg_per_kw, sso_share=P.HEADLINE_SSO_SHARE, eclipse_penalty=True, life=None, branch="continue",
        payload_sso=None, payload_30=None, vol_limit=None, extra30=None, kw_per_sat=None,
        booster_frac=None, ship_reentry=None, years=P.YEARS):
    c = P.central
    life = c("life_yr") if life is None else life
    payload_sso = c("payload_sso_t") if payload_sso is None else payload_sso
    payload_30 = c("payload_30_t") if payload_30 is None else payload_30
    vol_limit = c("vol_limit_t") if vol_limit is None else vol_limit
    del_sso, del_30 = min(payload_sso, vol_limit), min(payload_30, vol_limit)   # t delivered per launch
    extra30 = c("extra_30deg_kg_per_kw") if extra30 is None else extra30
    kw_per_sat = c("kw_per_sat") if kw_per_sat is None else kw_per_sat
    booster_frac = c("booster_frac_above_15km") if booster_frac is None else booster_frac
    ship_reentry = c("ship_reentry_t") if ship_reentry is None else ship_reentry
    sc = P.SCENARIOS[scenario]
    n = len(years)
    frac = milestone_frac(years)
    k0 = int(np.floor(life)); fl = life - k0      # a cohort deorbits `life` years after launch (split across two years)
    add = np.zeros(n); retire = np.zeros(n); fleet = np.zeros(n)
    target = sc["n_sats"] * kw_per_sat / 1e6 * frac if sc["kind"] == "fleet" else None
    prev = 0.0
    for i in range(n):
        stopped = branch == "stop" and years[i] >= P.STOP_YEAR
        if stopped:
            add[i] = 0.0
        elif sc["kind"] == "rate":
            add[i] = sc["full_rate_gw_per_yr"] * frac[i]          # gross GW launched per year
        else:
            add[i] = max(target[i] - (prev - retire[i]), 0.0)     # growth plus replacement of retirees
        for k, w in ((k0, 1 - fl), (k0 + 1, fl)):
            if i + k < n: retire[i + k] += add[i] * w
        fleet[i] = prev + add[i] - retire[i]
        prev = fleet[i]
    m_sso, m_30 = mass_kg_per_kw, mass_kg_per_kw + (extra30 if eclipse_penalty else 0.0)
    mass_add_t = add * 1e6 * (sso_share * m_sso + (1 - sso_share) * m_30) / 1e3        # t launched
    mass_ret_t = retire * 1e6 * (sso_share * m_sso + (1 - sso_share) * m_30) / 1e3     # t reentering
    launches = add * 1e6 * (sso_share * m_sso / del_sso + (1 - sso_share) * m_30 / del_30) / 1e3
    out = dict(year=years, add_gw=add, retire_gw=retire, fleet_gw=fleet,
               mass_launched_mt=mass_add_t / 1e6, sat_reentry_mt=mass_ret_t / 1e6, launches=launches,
               ch4_mt=launches * P.CH4_T / 1e6, lox_mt=launches * P.LOX_T / 1e6,
               prop_above15km_mt=launches * P.BOOSTER_PROP_T * booster_frac / 1e6,
               prop_ship_mt=launches * P.SHIP_PROP_T / 1e6,
               ship_reentry_mt=launches * ship_reentry / 1e6)
    return out


if __name__ == "__main__":
    rows = []
    print(f"vehicle: CH4 {P.CH4_T:.0f} t, LOX {P.LOX_T:.0f} t per launch; delivered payload "
          f"{min(P.central('payload_sso_t'),P.central('vol_limit_t')):.0f} t (SSO), {min(P.central('payload_30_t'),P.central('vol_limit_t')):.0f} t (30 deg)")
    for s in P.SCENARIOS:
        for mlab, m in P.MASS_CASES_KG_PER_KW.items():
            for br in ("continue", "stop"):
                o = run(s, m, branch=br)
                for i, y in enumerate(o["year"]):
                    rows.append(dict(scenario=s, mass_case=mlab, branch=br, **{k: (int(v[i]) if k == "year" else round(float(v[i]), 4)) for k, v in o.items()}))
                if br == "continue":
                    i50, i60 = list(o["year"]).index(2050), list(o["year"]).index(2060)
                    print(f"{s:20s} {mlab:20s} 2050: fleet {o['fleet_gw'][i50]:6.0f} GW | launched {o['mass_launched_mt'][i50]:5.2f} Mt/yr | "
                          f"launches {o['launches'][i50]:8.0f}/yr ({o['launches'][i50]/365:5.0f}/day) | "
                          f"CH4 {o['ch4_mt'][i50]:6.1f} Mt | LOX {o['lox_mt'][i50]:6.1f} Mt | sat reentry {o['sat_reentry_mt'][i50]:5.2f} Mt | ship reentry {o['ship_reentry_mt'][i50]:5.2f} Mt")
    os.makedirs(os.path.join(HERE, "..", "data"), exist_ok=True)
    with open(os.path.join(HERE, "..", "data", "scenario_central.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print(len(rows), "rows -> data/scenario_central.csv")
