"""Temperature effect with FaIR 2.2.4 and fair-calibrate v1.6.0 (841 members).

    python scripts/temperature.py  -> data/temperature_100GW_per_year_company_design.json

Background: CMIP7 "medium" marker scenario (FLEX emissions), run 1750-2101. Every experiment
is a paired difference from the same background, member by member. Each member is paired
with one joint draw of the lifecycle and atmosphere parameters.

Experiments (headline scenario and mass case from params.py unless stated):
  orbit_ghg                 CO2 and CH4 from launches and hardware manufacturing
  soot_{clean,proxy}        launch soot only, as a surface-equivalent forcing
  particles_{compact,open}  reentry particles only: scattering + infrared (efficacy 1) plus
                            the absorber term as a surface-equivalent forcing
  orbit_all_<soot>_<morph>  all of the above together (four branch combinations)
  *_stop                    the same with launches ending in 2060
  *_reentry_fifth           the same if only 20% of retired satellites reenter
  water_vapour              launch water vapour above 15 km, order of magnitude, on its own
  ground_gas / ground_mix / ground_clean   the same IT energy served on the ground
  ground_grid / ground_backup              low-carbon grid; solar and storage with 10% gas backup
Stratospheric absorbers are not entered as top-of-atmosphere forcing; see METHODS.md.
"""
import json, os, sys
import numpy as np
import pandas as pd
from fair import FAIR
from fair.io import read_properties

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import params as P, scenario as S, lca as L, atmos as A

INPUTS = os.environ.get("FAIR_INPUTS", os.path.join(HERE, "..", "fair_inputs"))   # see fair_inputs/README.md
C16 = os.path.join(INPUTS, "fair-calibrate-1.6.0")                               # filled by scripts/fetch_fair_inputs.py
BG = os.path.join(INPUTS, "emissions_medium.csv")                                # CMIP7 marker scenario; not redistributed here
NATURAL = os.path.join(INPUTS, "natural_forcing.csv")                            # optional; otherwise the calibration's own series
BG_SCEN = "medium"
END = 2101
SCEN = sys.argv[1] if len(sys.argv) > 1 else "100GW_per_year"
MASS_CASE = sys.argv[2] if len(sys.argv) > 2 else P.CENTRAL_MASS_CASE
GWP_CH4 = 29.8
MALONEY_K = -0.19            # K surface cooling at 100 Gg/yr soot, interactive-ocean run (Maloney et al. 2022, Table 1)
K_MODE = sys.argv[3] if len(sys.argv) > 3 else "member"      # "member" (calibrated) or "flat" (old U(-3.5, 0.5))


def main():
    species, properties = read_properties(os.path.join(C16, "species_configs_properties.csv"))
    cfg = pd.read_csv(os.path.join(C16, "calibrated_constrained_parameters.csv"), index_col=0)
    ids = cfg.index; n = len(ids)
    years = np.arange(1750, END)                                                 # timepoints y+0.5
    iy = {int(y): i for i, y in enumerate(years)}
    # ---------------- joint draws: one per member
    L.N = n; d = L.draws(seed=20261202)
    mass = P.ALL_MASS_CASES_KG_PER_KW[MASS_CASE]
    _, book = L.space(d, sso_share=P.HEADLINE_SSO_SHARE, mass_override=mass)
    TAB = A.setup(); arch = A.X.load_archetypes(); da = A.make_draws(n=n, seed=20261203)
    comp = [a for a in arch if not a.startswith("A2")][0]
    # Soot coefficient calibrated member by member: the low end is the forcing that gives
    # Maloney et al. (2022)'s -0.19 K at 100 Gg/yr at equilibrium with this member's feedback parameter; high end +0.5.
    lam = cfg["ocean_heat_transfer[0]"].values                                   # W/m2/K
    k_low = MALONEY_K / 100.0 * lam * 1e3                                        # mW/m2 per Gg/yr
    u = (da["k_soot"] + 3.5) / 4.0                                               # reuse the uniform draw behind the old flat prior
    k_soot = (k_low + u * (0.5 - k_low)) if K_MODE == "member" else da["k_soot"]
    print(f"soot coefficient ({K_MODE}): low end {np.percentile(k_low, [5, 50, 95]).round(2)}, used {np.percentile(k_soot, [5, 50, 95]).round(2)} mW/m2 per Gg/yr")
    sims = {}
    for br in ("continue", "stop"):
        sc = S.run(SCEN, mass, branch=br)
        sims[br] = (sc, A.simulate(sc, da, TAB, arch, comp))
    sc5 = dict(sims["continue"][0]); sc5["sat_reentry_mt"] = sc5["sat_reentry_mt"] * P.REENTRY_SHARES["fifth"]
    sims["fifth"] = (sc5, A.simulate(sc5, da, TAB, arch, comp))                  # sensitivity: 80% of satellites never reenter
    # ---------------- experiments: emissions (CO2 Gt, CH4 Mt) and extra forcing, arrays [year 2026-2100, member]
    yy = P.YEARS
    exps = {"base": {}}
    pv_t = L.pv_kg_per_kw(d, yy)                                                 # [year, member] kgCO2e per kW of panel built that year
    gas_share = np.interp(yy, [2030, 2060], [0.6, 0.1])                          # ground "mix": gas share of supply over time
    for br, tag in (("continue", ""), ("stop", "_stop"), ("fifth", "_reentry_fifth")):
        sc, o = sims[br]
        launches = sc["launches"][:, None]; add_kw = sc["add_gw"][:, None] * 1e6
        co2 = (launches * book["per_launch_co2_t"][None, :] + add_kw * (book["mfg_ex_array_kgco2_per_kw"][None, :] + book["array_kwp_per_kw"][None, :] * pv_t) / 1e3) / 1e9
        ch4 = launches * book["per_launch_ch4_t"][None, :] / 1e6
        soot = {b: o["soot_gg_" + b] * k_soot[None, :] * 1e-3 for b in A.EI_BRANCHES}
        absf = o["absorber_equiv_gg"] * k_soot[None, :] * 1e-3
        part = {m: o["scat_lw_" + m] + (absf if m == "compact" else o["absorb_open"] / np.maximum(o["absorb_compact"], 1e-12) * absf) for m in ("compact", "open")}
        exps["orbit_ghg" + tag] = dict(co2=co2, ch4=ch4)
        for b in soot:
            for m in part:
                exps[f"orbit_all_{b}_{m}{tag}"] = dict(co2=co2, ch4=ch4, forcing=soot[b] + part[m])
        if br == "continue":
            exps["water_vapour"] = dict(forcing=A.water_vapour(sc["launches"], n)["forcing"])   # sensitivity, not in orbit_all_*
            for b in soot: exps["soot_" + b] = dict(forcing=soot[b])
            for m in part: exps["particles_" + m] = dict(forcing=part[m])
            kwh = sc["fleet_gw"][:, None] * 1e6 * 8760.0 * d["cf_space"][None, :]            # IT energy served
            pue = d["pue"][None, :]; leak = d["leak"][None, :]
            gas_co2 = pue * 393.0; gas_ch4_kg = pue * 0.135 * leak                           # per kWh: g CO2, kg CH4
            cum = np.cumsum(add_kw, axis=0)                                                  # ground panels are built as the load grows and last 30 years:
            pv_fleet = np.where(cum > 0, np.cumsum(add_kw * pv_t, axis=0) / np.maximum(cum, 1e-9), pv_t)   # capacity-weighted footprint of the panels in service
            gr_t = [L.ground(d, pv_kg=pv_fleet[j]) for j in range(len(yy))]
            itg = gr_t[0][1][None, :]
            clean = np.array([g_[0]["Solar plus storage"] for g_ in gr_t]) - itg             # g/kWh incl. PUE, [year, member]
            exps["ground_gas"] = dict(co2=kwh * (gas_co2 + itg) / 1e15, ch4=kwh * gas_ch4_kg / 1e9)
            exps["ground_clean"] = dict(co2=kwh * (clean + itg) / 1e15, ch4=0 * kwh)
            # today's low-carbon grids, and solar with 10% gas backup; CO2e per kWh entered as CO2
            exps["ground_grid"] = dict(co2=kwh * L.ground(d)[0]["Low-carbon grid"][None, :] / 1e15, ch4=0 * kwh)
            exps["ground_backup"] = dict(co2=kwh * L.firmed_ground(d)[L.BACKUP][None, :] / 1e15, ch4=0 * kwh)
            g = gas_share[:, None]
            exps["ground_mix"] = dict(co2=kwh * (g * gas_co2 + (1 - g) * clean + itg) / 1e15, ch4=kwh * g * gas_ch4_kg / 1e9)
    names = list(exps)
    # ---------------- FaIR
    f = FAIR()
    f.define_time(1750, END, 1); f.define_scenarios(names); f.define_species(species, properties)
    f.ch4_method = "Thornhill2021"; f.define_configs(ids); f.allocate()
    bg = pd.read_csv(BG); bg = bg[bg.scenario == BG_SCEN].set_index("variable")
    cols = [f"{y}.5" for y in years]
    for sp in f.species:
        if properties[sp]["input_mode"] != "emissions": continue
        if sp in bg.index: v = bg.loc[sp, cols].values.astype(float)
        elif sp == "Halon-1202": v = np.zeros(len(years))                        # not in the scenario file; zero throughout
        else: raise KeyError(f"{sp} missing from {BG}")
        for s in names: f.emissions.loc[dict(scenario=s, specie=sp)] = v[:, None]
    tb = [str(y) for y in range(1750, END + 1)]
    if os.path.exists(NATURAL):
        vs = pd.read_csv(NATURAL, encoding="utf-8-sig")
        def row(var):
            r_ = vs[(vs.iloc[:, 0] == BG_SCEN) & (vs.iloc[:, 1] == var)]
            v = r_[[c for c in tb if c in vs.columns]].values.flatten().astype(float)
            return np.append(v, np.full(len(tb) - len(v), v[-1]))                 # file ends at 2100; hold the last value
    else:
        def row(var):
            v = pd.read_csv(os.path.join(C16, f"{var.lower()}_forcing_timebounds_cmip7.csv"), index_col=0).iloc[:, 0]
            return v.loc[1750:END].values.astype(float)
    lu = pd.read_csv(os.path.join(C16, "land_use_forcing_timebounds_cmip7.csv"), index_col=0).loc[1750:END, "M"].values
    ir = pd.read_csv(os.path.join(C16, "irrigation_forcing_timebounds_cmip7.csv"), index_col=0).loc[1750:END, "M"].values
    i0 = iy[int(yy[0])]
    for s in names:
        f.forcing.loc[dict(scenario=s, specie="Volcanic")] = row("Volcanic")[:, None]
        f.forcing.loc[dict(scenario=s, specie="Solar")] = row("Solar")[:, None]
        f.forcing.loc[dict(scenario=s, specie="Irrigation")] = ir[:, None]
        luf = np.repeat(lu[:, None], n, axis=1)
        e = exps[s]
        if "forcing" in e:                                                       # extra forcing carried on the prescribed land-use specie (efficacy 1)
            luf[i0:i0 + len(yy)] += e["forcing"]
            luf[i0 + len(yy):] += e["forcing"][-1]                               # hold the last value on the final timebound
        f.forcing.loc[dict(scenario=s, specie="Land use")] = luf
        if "co2" in e:
            f.emissions.loc[dict(scenario=s, specie="CO2 FFI", timepoints=slice(yy[0] + 0.5, yy[-1] + 0.5))] += e["co2"]
            f.emissions.loc[dict(scenario=s, specie="CH4", timepoints=slice(yy[0] + 0.5, yy[-1] + 0.5))] += e["ch4"]
    f.fill_species_configs(os.path.join(C16, "species_configs_properties.csv"))
    f.override_defaults(os.path.join(C16, "calibrated_constrained_parameters.csv"))
    from fair.interface import initialise
    for v in (f.concentration, f.forcing, f.temperature, f.cumulative_emissions, f.airborne_emissions, f.ocean_heat_content_change):
        try: initialise(v, 0) if v is not f.concentration else None
        except Exception: pass
    conc0 = f.species_configs["baseline_concentration"]
    initialise(f.concentration, conc0)
    f.run(progress=False)
    T = f.temperature.sel(layer=0).values                                        # [timebounds, scenario, config]
    tbv = np.arange(1750, END + 1)
    ann = 0.5 * (T[:-1] + T[1:])                                                 # annual means for years 1750..2100
    b = names.index("base")
    base_rel = ann[:, b, :] - ann[100:151, b, :].mean(axis=0)                    # vs 1850-1900
    res = dict(scenario=SCEN, mass_case=MASS_CASE, soot_coefficient=dict(mode=K_MODE, mw_per_gg_p5_p50_p95=[round(float(x), 2) for x in np.percentile(k_soot, [5, 50, 95])]), mass_kg_per_kw=mass, background=BG_SCEN, n=int(n), years=[int(y) for y in range(2020, 2101)],
               base_gmst_1850_1900={k: [round(float(x), 3) for x in np.percentile(base_rel[270:], p, axis=1)] for k, p in (("p5", 5), ("p50", 50), ("p95", 95))},
               delta={}, emissions={}, forcing={})
    for s in names:
        if s == "base": continue
        dT = ann[270:, names.index(s), :] - ann[270:, b, :]
        res["delta"][s] = {k: [round(float(x), 4) for x in np.percentile(dT, p, axis=1)] for k, p in (("p5", 5), ("p17", 17), ("p50", 50), ("p83", 83), ("p95", 95))}
        e = exps[s]
        if "co2" in e:
            res["emissions"][s] = dict(co2_gt=[round(float(x), 4) for x in np.median(e["co2"], axis=1)], ch4_mt=[round(float(x), 4) for x in np.median(e["ch4"], axis=1)],
                                       cum_co2_gt_2100=[round(float(x), 1) for x in np.percentile(e["co2"].sum(axis=0), [5, 50, 95])],
                                       co2e_gt_2050=[round(float(x), 3) for x in np.percentile(e["co2"][24] + e["ch4"][24] * GWP_CH4 / 1e3, [5, 50, 95])])
        if "forcing" in e:
            res["forcing"][s] = {k: [round(float(x), 4) for x in np.percentile(e["forcing"], p, axis=1)] for k, p in (("p5", 5), ("p50", 50), ("p95", 95))}
    res["emission_years"] = [int(y) for y in yy]
    out = os.path.join(HERE, "..", "data", f"temperature_{SCEN}_{MASS_CASE}" + ("" if K_MODE == "member" else "_flatk") + ".json")
    json.dump(res, open(out, "w"))
    print(f"scenario {SCEN}, mass {MASS_CASE} ({mass} kg/kW), background {BG_SCEN}; base GMST vs 1850-1900: 2025 {res['base_gmst_1850_1900']['p50'][5]:.2f}, 2050 {res['base_gmst_1850_1900']['p50'][30]:.2f}, 2100 {res['base_gmst_1850_1900']['p50'][80]:.2f} C")
    print(f"{'experiment':34s} {'2050':>24s} {'2075':>24s} {'2100':>24s}   cum CO2 to 2100 (Gt)")
    for s, v in res["delta"].items():
        fm = lambda y: "{:+.3f} [{:+.3f},{:+.3f}]".format(v["p50"][y - 2020], v["p5"][y - 2020], v["p95"][y - 2020])
        cum = res["emissions"].get(s, {}).get("cum_co2_gt_2100", "")
        print(f"{s:34s} {fm(2050):>24s} {fm(2075):>24s} {fm(2100):>24s}   {cum}")
    print("wrote", out)


if __name__ == "__main__":
    main()
