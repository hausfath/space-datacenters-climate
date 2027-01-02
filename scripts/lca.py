"""Lifecycle greenhouse-gas model (greenhouse gases only).

    python scripts/lca.py     -> data/lca_results.json, data/lca_sensitivities.json, prints tables
Per kW of IT load per hardware build, amortised over the build's life, so fractional
numbers of builds need no special handling. Non-CO2 launch effects (soot, water vapour,
NOx, reentry particles) are NOT here; they are in the atmosphere step.
Sources for the inputs are in METHODS.md and params.py. All results are Monte Carlo medians with 5-95% ranges.
"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import params as P

HERE = os.path.dirname(os.path.abspath(__file__))
N = 40000
GWP_CH4 = 29.8
SIGMA = 5.670374419e-8
H = 8760.0

# Mass components, kg per kW IT, dawn-dusk SSO: (low, central, high). Authors' estimates, used only to split the
# company's stated total mass between arrays, batteries, computing and everything else.
COMPONENTS = dict(
    array=(4.6, 9.0, 14.0), battery=(3.0, 7.0, 10.0), compute=(2.5, 4.0, 6.0), shielding=(0.5, 2.0, 4.0),
    pmad_harness=(2.0, 4.0, 8.0), avionics=(1.0, 2.0, 3.0), propulsion=(1.5, 2.5, 5.0))
STRUCT_SHARE = (0.12, 0.18, 0.20)
# radiator physics inputs: (optimistic, central, pessimistic)
RAD = dict(t_rad=(345.0, 330.0, 315.0), areal=(3.0, 5.0, 8.0), t_sink_earth=(237.0, 245.0, 260.0),
           t_sink_space=(3.0, 120.0, 200.0), margin=(1.1, 1.2, 1.3), heat=(1.05, 1.10, 1.15), overhead=(1.3, 1.4, 1.6))
EMISS = 0.9


def radiator_kg_per_kw(t_rad, areal, t_e, t_s, margin, heat, overhead):
    flux = EMISS * SIGMA * ((t_rad**4 - t_e**4) + (t_rad**4 - t_s**4)) / 1000.0     # kW per m2 of panel, two faces
    return areal / flux * heat * margin * overhead


def pv_kg_per_kw(d, year):
    """Manufacturing footprint of solar panels built in `year`, kgCO2e per kW, same for ground and orbit."""
    y0, y1 = P.PV_PATH_YEARS
    w = np.clip((np.asarray(year, float) - y0) / (y1 - y0), 0.0, 1.0)
    lo, mode, hi = P.PV_TODAY_KG_PER_KW; u = d["pv_u"]; c = (mode - lo) / (hi - lo)      # triangular, by inversion
    today = np.where(u < c, lo + np.sqrt(u * (hi - lo) * (mode - lo)), hi - np.sqrt((1 - u) * (hi - lo) * (hi - mode)))
    end = np.minimum(d["pv_kwp"], today)                                                 # footprints never rise
    return today + (end - today) * (w[..., None] if np.ndim(w) else w)


def batt_ratio(d, year):
    """Battery footprint in `year` relative to today."""
    y0, y1 = P.PV_PATH_YEARS
    return 1.0 - (1.0 - d["batt_2050"]) * float(np.clip((year - y0) / (y1 - y0), 0.0, 1.0))


def eclipse_minutes(alt_km, tilt=23.44):
    """Longest eclipse per orbit for a dawn-dusk sun-synchronous orbit at alt_km (at the solstice)."""
    R, mu, J2 = 6378.137, 398600.44, 1.08263e-3
    a = R + alt_km; n = np.sqrt(mu / a**3)
    inc = np.degrees(np.arccos(-1.99099e-7 / (1.5 * J2 * R**2 * n) * a**2))
    beta = np.radians(90.0 - tilt - (inc - 90.0))
    x = np.sqrt(alt_km**2 + 2 * R * alt_km) / (a * np.cos(beta))
    return float(np.arccos(min(x, 1.0)) / np.pi * 2 * np.pi / n / 60.0)


def eclipse_days(h_km):
    """Days a year on which a dawn-dusk sun-synchronous orbit enters Earth's shadow (circular orbit, mean sun)."""
    re, mu, j2, ob = 6378.137, 398600.44, 1.08263e-3, np.radians(23.44); a = re + h_km
    inc = np.arccos(-(2 * np.pi / (365.2422 * 86400)) / (1.5 * np.sqrt(mu / a**3) * j2 * (re / a) ** 2))
    lon = 2 * np.pi * np.arange(365) / 365.2422; dec = np.arcsin(np.sin(ob) * np.sin(lon)); ra = np.arctan2(np.cos(ob) * np.sin(lon), np.cos(lon))
    beta = np.arcsin(np.cos(dec) * np.sin(inc) * np.sin(lon + np.pi / 2 - ra) + np.sin(dec) * np.cos(inc))
    return int(np.sum(np.abs(beta) < np.arcsin(re / a)))


def tri(rng, lo, mode, hi, n=None):
    lo, hi = min(lo, hi), max(lo, hi)
    return rng.triangular(lo, mode, hi, N if n is None else n)


def draws(seed=20261201):
    r = np.random.default_rng(seed)
    d = dict(
        leak=tri(r, 0.010, 0.023, 0.035), grid=tri(r, 0.05, 0.30, 0.45),            # shared: CH4 leakage; grid tCO2e/MWh
        payload_sso=tri(r, *P.PRIORS["payload_sso_t"][1:]), payload_30=tri(r, *P.PRIORS["payload_30_t"][1:]),
        vol=tri(r, *P.PRIORS["vol_limit_t"][1:]), life=tri(r, *P.PRIORS["life_yr"][1:]),
        cf_space=tri(r, 0.75, 0.85, 0.92), extra30=r.uniform(15, 25, N),
        upstream_co2=tri(r, 0.15, 0.25, 0.35), liquef=tri(r, 0.20, 0.37, 0.50), lox_mwh=tri(r, 0.5, 0.67, 0.9),
        slip=tri(r, 0.01, 0.033, 0.05), static=tri(r, 1.02, 1.03, 1.10), veh_kg=tri(r, 20, 30, 50), refurb=tri(r, 0.01, 0.02, 0.03),
        booster_dry=tri(r, 175, 250, 325), ship_dry=tri(r, 91, 130, 169),
        hw_kg=tri(r, 12, 20, 40), ait=tri(r, 1.05, 1.075, 1.10),
        pv_kwp=tri(r, *P.PV_2050_KG_PER_KW), array_ratio=tri(r, *P.ARRAY_RATIO),
        batt_kg_kwh=tri(r, 50, 60, 100), it_t_per_kw=tri(r, 0.30, 0.40, 0.60),
        pue=tri(r, 1.10, 1.20, 1.40), pv_u=r.random(N), gpd=tri(r, 1.3, 1.5, 2.0), frac_st=tri(r, 0.45, 0.55, 0.65),
        storage_g=tri(r, *P.STORAGE_G_PER_KWH), nuclear=tri(r, 5, 13, 20), onsite_eff=tri(r, 0.33, 0.40, 0.46), onsite_slip=tri(r, 0.0, 0.01, 0.03),
    )
    d_late = np.random.default_rng(seed + 1)             # separate stream, so the draws above and below keep their values
    d.update(batt_2050=tri(d_late, *P.BATT_2050_RATIO), low_c_grid=tri(d_late, *P.LOW_CARBON_GRID_G))
    for i, (k, v) in enumerate(P.FIRMED_SPREAD.items()):
        if i: d_late.triangular(0, 0.5, 1, N)            # unused draws, kept so the random sequence matches the published results
        d["firm_" + k] = tri(d_late, *v)
    for k, v in COMPONENTS.items(): d["m_" + k] = tri(r, *v)
    d["struct"] = tri(r, *STRUCT_SHARE)
    for k, v in RAD.items(): d["r_" + k] = tri(r, v[0], v[1], v[2])
    return d


def space(d, sso_share=1.0, reuse=(20, 10), mass_override=None, life=None, clean_power=False, mfg_scale=1.0, prop_scale=1.0, delivered_override=None,
          year=P.LCA_YEAR, eclipse=True, pv_scale=1.0, extra30=None):
    """Returns dict of g CO2e/kWh components and bookkeeping arrays."""
    rad = radiator_kg_per_kw(d["r_t_rad"], d["r_areal"], d["r_t_sink_earth"], d["r_t_sink_space"], d["r_margin"], d["r_heat"], d["r_overhead"])
    parts = sum(d["m_" + k] for k in COMPONENTS) + rad
    m_sso = parts / (1 - d["struct"])
    scale = np.ones(N)
    if mass_override is not None:                       # stated total mass; every component scaled in proportion
        scale = float(mass_override) / m_sso
        m_sso = np.full(N, float(mass_override))
    m = sso_share * m_sso + (1 - sso_share) * (m_sso + ((d["extra30"] if extra30 is None else extra30) if eclipse else 0.0))   # 30-degree shells carry the eclipse penalty unless switched off
    life = d["life"] if life is None else np.full(N, float(life))
    kwh = H * d["cf_space"] * life                      # kWh delivered per kW per build
    # --- launch, t CO2e per launch
    ch4 = P.CH4_T * prop_scale
    comb = ch4 * 2.75 * d["static"]
    leak = ch4 * d["leak"] * GWP_CH4
    up = ch4 * d["upstream_co2"] * d["static"]
    liq = ch4 * d["liquef"] * d["static"] * (0.0 if clean_power else 1.0)
    lox = P.LOX_T * prop_scale * d["lox_mwh"] * d["grid"] * d["static"] * (0.0 if clean_power else 1.0)
    slip = ch4 * d["slip"] * GWP_CH4
    emb_b, emb_s = d["booster_dry"] * d["veh_kg"], d["ship_dry"] * d["veh_kg"]
    veh = (emb_b / reuse[0] + emb_s / reuse[1] + d["refurb"] * (emb_b + emb_s)) * mfg_scale
    per_launch = comb + leak + up + liq + lox + slip + veh
    delivered = 1.0 / (sso_share / np.minimum(d["payload_sso"], d["vol"]) + (1 - sso_share) / np.minimum(d["payload_30"], d["vol"]))   # t per launch
    if delivered_override is not None: delivered = np.full(N, float(delivered_override))
    f = m / 1000.0 / delivered                           # launches per kW per build
    g = lambda t: t * f * 1e6 / kwh                       # t CO2e per launch -> g/kWh
    # --- manufacturing, kg CO2e per kW per build
    extra_frac = (1 - sso_share) if eclipse else 0.0
    array_kwp = d["array_ratio"] * (1 + 0.55 * extra_frac)
    batt_kwh = 0.5 / 0.4 * 1.15 * (1 + 1.5 * extra_frac)
    other_mass = np.maximum(m - scale * (d["m_array"] + d["m_battery"] + d["m_compute"]), 0.0)
    man = dict(array=array_kwp * pv_kg_per_kw(d, year) * pv_scale * mfg_scale, battery=batt_kwh * d["batt_kg_kwh"] * batt_ratio(d, year if np.ndim(year) == 0 else P.LCA_YEAR) * mfg_scale, hardware=other_mass * d["hw_kg"] * d["ait"] * mfg_scale)
    out = dict(launch_combustion=g(comb), launch_ch4=g(leak + slip), launch_propellant_supply=g(up + liq + lox), launch_vehicle=g(veh),
               mfg_array=man["array"] * 1e3 / kwh, mfg_battery=man["battery"] * 1e3 / kwh, mfg_hardware=man["hardware"] * 1e3 / kwh,
               it=d["it_t_per_kw"] * mfg_scale * 1e6 / kwh)
    out["total"] = sum(out.values())
    book = dict(mass_kg_per_kw=m, radiator_kg_per_kw=rad, launch_kgco2e_per_kg=per_launch / delivered,
                per_launch_co2_t=comb + up + liq + lox + veh, per_launch_ch4_t=ch4 * (d["leak"] + d["slip"]),
                mfg_kgco2_per_kw=man["array"] + man["battery"] + man["hardware"] + d["it_t_per_kw"] * 1e3,
                array_kwp_per_kw=array_kwp * mfg_scale, mfg_ex_array_kgco2_per_kw=man["battery"] + man["hardware"] + d["it_t_per_kw"] * 1e3, batt_kwh_per_kw=batt_kwh,
                per_launch_t=per_launch, delivered_t=delivered, ch4_kg_per_kwh=(ch4 * (d["leak"] + d["slip"])) * f * 1e3 / kwh)
    return out, book


def ground(d, year=P.LCA_YEAR, pv_kg=None):
    it = d["it_t_per_kw"] * 1e6 / (H * 0.95 * 6.0) + 1.0          # 6-yr machine life on the ground; +1 g facility
    ccgt = 393.0 + 0.135 * d["leak"] * GWP_CH4 * 1000.0            # NREL harmonised 486 at 2.3% leakage
    ch4_kwh = 3.6 / (d["onsite_eff"] * 50.0)                        # kg CH4 per kWh, LHV 50 MJ/kg
    onsite = ch4_kwh * (2.75 + d["upstream_co2"] + (d["leak"] + d["onsite_slip"]) * GWP_CH4) * 1000.0
    storage = d["frac_st"] * d["storage_g"] * batt_ratio(d, year)
    pv_kg = pv_kg_per_kw(d, year) if pv_kg is None else pv_kg                      # kgCO2e per kW, same path as the orbital arrays
    solar = pv_kg * 1000.0 / P.PV_GROUND_KWH_PER_KW * d["gpd"] + storage
    nuc = d["nuclear"] * P.GRID_LOSSES
    return {"Gas, combined cycle": d["pue"] * ccgt + it, "Gas, on-site turbines and engines": d["pue"] * onsite + it,
            "Solar plus storage": d["pue"] * solar + it, "Nuclear": d["pue"] * nuc + it,
            "Low-carbon grid": d["pue"] * d["low_c_grid"] * P.GRID_LOSSES + it}, it


MC = P.MASS_CASES_KG_PER_KW
HEADLINE = "Orbit, company design mass (headline)"
TARGET = "Orbit, company prospectus target"
PEAK = "Orbit, company design, peak-power reading"
BACKUP = "solar, 90% clean, gas backup"          # firmed design drawn as the backup bar in chart 03
# One-at-a-time sensitivities on the headline case (data/lca_sensitivities.json)
SENS = {"headline": {},
        "zero-carbon electricity for oxygen and all-electric liquefaction": dict(clean_power=True),
        "plus all manufacturing emissions halved (satellite, rocket, computing)": dict(clean_power=True, mfg_scale=0.5),
        "upgraded 6,750 t vehicle, same payload": dict(prop_scale=6750.0 / (P.BOOSTER_PROP_T + P.SHIP_PROP_T)),
        "100 t delivered per launch (SpaceX design claim)": dict(delivered_override=100.0),
        "half in 30-degree shells, with eclipse penalty": dict(sso_share=0.5),
        "half in 30-degree shells, no eclipse penalty": dict(sso_share=0.5, eclipse=False),
        "hardware built in 2040": dict(year=2040), "hardware built in 2050": dict(year=2050),
        "satellites last 3 years": dict(life=3), "satellites last 8 years": dict(life=8),
        "half in 30-degree shells, 4,000 kg satellite cap": dict(sso_share=0.5, extra30=P.MAX_SAT_KG / P.AI1_KW_AVG - MC["company_design"]),
        "satellites at the 4,000 kg cap": dict(mass_override=P.MAX_SAT_KG / P.AI1_KW_AVG),
        "solar in 2050 at 300 kgCO2e/kW": dict(pv_2050=300.0),
        "solar in 2050 at 200 kgCO2e/kW": dict(pv_2050=200.0),
        "batteries at today's footprint": dict(batt_2050=1.0),
        "array rated in space sunlight": dict(pv_scale=1.0 / P.SPACE_SUN_RATING),
        "orbital panels counted as modules only": dict(pv_scale=P.PV_MODULE_SHARE)}


def swap(d, kw):
    """Move overrides of 2050 footprints from the keyword list into a copy of the draws."""
    kw = dict(kw); o = {k: np.full(N, kw.pop(v)) for k, v in (("pv_kwp", "pv_2050"), ("batt_2050", "batt_2050")) if v in kw}
    return {**d, **o}, kw


def sensitivities(d, mass):
    out = {}
    for k, kw in SENS.items():
        dd, kw = swap(d, kw)
        out[k] = [round(float(x), 1) for x in np.percentile(space(dd, **{**dict(sso_share=P.HEADLINE_SSO_SHARE, mass_override=mass), **kw})[0]["total"], [5, 50, 95])]
    return out


def firmed_ground(d, year=P.LCA_YEAR):
    """Ground solar that must hold a flat load through long lulls (harmonised LCA designs), g per kWh of IT load."""
    it = ground(d)[1]; s = pv_kg_per_kw(d, year) / P.FIRMED_PV_KG_PER_KW; b_ = batt_ratio(d, year); out = {}
    for k, (g, b, gas) in P.FIRMED_SOLAR.items():
        w = P.FIRMED_PV_SHARE.get(k, 1.0)
        out[k] = d["pue"] * (g * (w * s + 1 - w) + b * b_ + gas) * d["firm_" + k] + it
    return out


def q(x):
    p5, p50, p95 = np.percentile(x, [5, 50, 95])
    return dict(p5=round(float(p5), 1), p50=round(float(p50), 1), p95=round(float(p95), 1))


if __name__ == "__main__":
    d = draws()
    res = dict(n=N, space={}, ground={}, checks={})
    gr, it_g = ground(d)
    for k, v in gr.items(): res["ground"][k] = q(v)
    cases = {
        HEADLINE: dict(d=d, mass_override=MC["company_design"], sso_share=P.HEADLINE_SSO_SHARE),
        TARGET: dict(d=d, mass_override=MC["company_target"], sso_share=P.HEADLINE_SSO_SHARE),
        PEAK: dict(d=d, mass_override=MC["company_peak"], sso_share=P.HEADLINE_SSO_SHARE),
    }
    keep = {}
    for name, kw in cases.items():
        dd = kw.pop("d"); o, b = space(dd, **kw); keep[name] = (o, b)
        res["space"][name] = dict(total=q(o["total"]), parts={k: round(float(np.median(v)), 1) for k, v in o.items() if k != "total"},
                                  mass_kg_per_kw=q(b["mass_kg_per_kw"]), radiator_kg_per_kw=q(b["radiator_kg_per_kw"]),
                                  launch_kgco2e_per_kg=q(b["launch_kgco2e_per_kg"]),
                                  p_below={g: round(float(np.mean(o["total"] < gr[g])), 3) for g in gr})
    o, b = keep[HEADLINE]
    res["checks"]["pv_kgco2e_per_kw"] = {str(y): q(pv_kg_per_kw(d, y)) for y in (2026, 2040, 2045, 2050)}
    res["checks"]["ground_solar_by_year"] = {str(y): q(ground(d, year=y)[0]["Solar plus storage"]) for y in (2026, 2040, 2045, 2050)}
    res["checks"]["ground_solar_firmed"] = {k: dict(**q(v), p_orbit_below=round(float(np.mean(keep[HEADLINE][0]["total"] < v)), 2)) for k, v in firmed_ground(d).items()}
    res["checks"]["battery_ratio"] = {str(y): q(100 * batt_ratio(d, y)) for y in (2026, 2045, 2050)}
    res["checks"]["ground_solar_by_2050_footprint"] = {}
    for x in (200.0, 300.0, 500.0):
        dd = {**d, "pv_kwp": np.full(N, x)}
        res["checks"]["ground_solar_by_2050_footprint"][str(int(x))] = {"no backup": q(ground(dd)[0]["Solar plus storage"]), **{k: q(v) for k, v in firmed_ground(dd).items()}}
    res["checks"]["eclipse_minutes_dawn_dusk"] = {str(h): round(eclipse_minutes(h), 1) for h in (500, 750, 1002)}
    res["checks"]["battery_kwh_per_kw"] = round(float(np.median(b["batt_kwh_per_kw"])), 2)
    res["checks"]["per_launch_t_median"] = round(float(np.median(b["per_launch_t"])))
    res["checks"]["delivered_t_median"] = round(float(np.median(b["delivered_t"])), 1)
    res["checks"]["rank_corr_with_total"] = {k: round(float(np.corrcoef(np.argsort(np.argsort(d[k])), np.argsort(np.argsort(o["total"])))[0, 1]), 2)
                                              for k in ("life", "cf_space", "payload_sso", "vol", "hw_kg", "veh_kg", "grid", "leak", "it_t_per_kw", "r_areal", "r_t_rad", "m_array", "m_battery", "struct", "pv_kwp")}
    json.dump(res, open(os.path.join(HERE, "..", "data", "lca_results.json"), "w"), indent=1)
    sens = sensitivities(d, MC["company_design"])
    json.dump(sens, open(os.path.join(HERE, "..", "data", "lca_sensitivities.json"), "w"), indent=1)
    print("sensitivities:", sens)
    print("GROUND SOLAR, FIRMED:", res["checks"]["ground_solar_firmed"])
    print("GROUND (g CO2e/kWh of IT load; median [5-95%])")
    for k, v in res["ground"].items(): print(f"  {k:38s} {v['p50']:6.0f} [{v['p5']:.0f}-{v['p95']:.0f}]")
    print("ORBIT")
    for k, v in res["space"].items():
        print(f"  {k:50s} {v['total']['p50']:6.0f} [{v['total']['p5']:.0f}-{v['total']['p95']:.0f}]  mass {v['mass_kg_per_kw']['p50']:.0f} kg/kW, radiator {v['radiator_kg_per_kw']['p50']:.1f}, launch {v['launch_kgco2e_per_kg']['p50']:.0f} kgCO2e/kg | "
              + "P(below): " + ", ".join(f"{g.split(',')[0][:14]} {p:.2f}" for g, p in v["p_below"].items()))
    print("headline parts (medians):", res["space"][HEADLINE]["parts"])
    print("checks:", res["checks"])
