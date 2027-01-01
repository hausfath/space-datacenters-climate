"""Time-dependent launch soot, reentry particles and ozone, 2026-2100.

    python scripts/atmos.py            -> data/atmos_results.json, prints tables
    python scripts/atmos.py validate   -> constant-flux checks against the steady-state model

Builds on the steady-state scaling model in aerosol/ (mie, optics, mixture, revised), with these differences:
  * driven by the scenario stock-and-flow model, not steady state
  * launch soot: one box, residence 3.4 yr; emission index in two unweighted branches
  * reentry material: mesosphere box -> stratosphere box (lag U 0.3-1.5 yr);
    coagulation radius relaxes toward its quasi-steady target
  * oxidation fraction conserves mass (U 0.85-1.0), was U 0.32-1.0
  * acid-demand ratio D each year, as a validity marker
  * ozone as percent of a 300 DU column, by channel and combined as independent fractional losses
  * soot and absorbers also given as a surface-equivalent forcing for the FaIR step
Everything at megatonne scale is extrapolation; see METHODS.md.
"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "aerosol"))
import params as P, scenario as S
import model as M, mixture as X, revised as R

N = 4000
SUB = 8                      # sub-steps per year
SOOT_TAU = 3.4               # yr; Maloney 2022 burden/emission at 100 Gg/yr (340/100)
COLUMN_DU = 300.0
ACID_MOL_PER_KG = 2.4        # mol H2SO4 to neutralise the basic oxides in 1 kg reentering (from the composition in aerosol/data)
EI_BRANCHES = {"clean": (0.02, 0.6), "proxy": (0.6, round(P.MARAIS_BARKER_SOOT_G_PER_KG, 1))}      # g soot per kg propellant, log-uniform; top is 2.5 (Marais and Barker 2026 preprint)
EI_REFS = {"Callsen closed-cycle nominal": 0.0, "Callsen film-cooling surrogate": 0.6, "automotive proxy": 5.0,
           "Tsigaridis 2024": 7.5, "Callsen gas-generator": 10.7}
SOOT_FIT_MAX_GG = 100.0      # largest published soot run (Maloney 2022)
MA_DU_PER_GG = 1.26 / 80.0   # Ma (2025) methane case: +1.26 DU at ~80 Gg/yr soot in an offline chemistry model (no heating); "proportional" to soot
COATED_PCT_AT_REF = (0.5, 5.0)   # % column loss if all surfaces are acid-covered, at area ratio R = 16. JUDGEMENT, not computed: Weisenstein 2015 gets 5% at 1 Tg/yr of
                                 # 80 nm alumina with Reaction R1 contributing under 15-35%, i.e. several % from the acid-coated area; thin films are less reactive per area
COAT_FILM_NM = (0.5, 5.0)        # acid film (spread evenly) needed to shut off bare-surface chemistry: one monolayer (~0.45 nm) to about half of Vattioni 2024's 6-16 nm
ACID_WT, ACID_RHO = 0.70, 1650.0 # sulphuric acid solution, weight fraction and kg/m3
REENTRY_ANCHOR_GG = 10.0     # largest published reentry alumina run (Maloney 2025)


def setup():
    X.OPT = X.species_optics()
    X.C_SW = 0.228 / np.interp(240.0, X.RADII, X.OPT["Al2O3"][0])
    sc0, ab1, lw0 = X.per_tg("Black carbon", 50.0, A=1.0)
    X.AW["c"] = float((0.47 / 0.34 - sc0 - lw0) / ab1)
    return {k: (R.poly_table(v[0]), R.poly_table(v[1])) for k, v in X.OPT.items()}


def interp2(table, sig, r):
    """Vectorised bilinear lookup of table[sigma, ln r]."""
    si = np.clip(np.interp(sig, R.SIG, np.arange(len(R.SIG))), 0, len(R.SIG) - 1.001)
    i0 = si.astype(int); f = si - i0
    x = np.clip(np.log(r), R.LNR[0], R.LNR[-1])
    rj = np.clip(np.interp(x, R.LNR, np.arange(len(R.LNR))), 0, len(R.LNR) - 1.001)
    j0 = rj.astype(int); g = rj - j0
    t = table
    return ((t[i0, j0] * (1 - g) + t[i0, j0 + 1] * g) * (1 - f) + (t[i0 + 1, j0] * (1 - g) + t[i0 + 1, j0 + 1] * g) * f)


def make_draws(n=N, seed=20261201, f_oxid=(0.85, 1.0)):
    R.RNG = np.random.default_rng(seed)
    d = {k: R.draw(k, n) for k in R.PRIORS}
    r = np.random.default_rng(seed + 1)
    d["f_oxid"] = r.uniform(f_oxid[0], f_oxid[1], n)
    d["lag"] = r.uniform(0.3, 1.5, n)                       # mesosphere -> stratosphere transfer, yr
    d["booster_frac"] = r.uniform(*P.PRIORS["booster_frac_above_15km"][1:], n)
    d["ship_reentry"] = r.triangular(*P.PRIORS["ship_reentry_t"][1:], n)
    d["k_soot"] = r.uniform(-3.5, 0.5, n)                   # surface-equivalent forcing, mW/m2 per Gg/yr soot
    d["s_supply"] = r.uniform(0.064, 0.181, n)              # Tg S/yr to the stratosphere: Kremser et al. 2016 (64.2 gas precursors; 103 Sheng 2015; 181 with primary aerosol)
    d["nox_coef"] = np.exp(r.uniform(np.log(0.5), np.log(3.0), n))   # mDU per Gg NOx/yr, centred on Larson 2017 (1.1-1.5)
    d["u_ei"] = r.random(n); d["pick"] = r.random(n) < 0.5
    r2 = np.random.default_rng(seed + 2)                    # separate stream, so the draws above are unchanged
    d["u_surf"] = r2.random(n); d["soot_proxy"] = r2.random(n) < 0.5; d["chem_lab"] = r2.random(n) < 0.5
    d["coated_pct"] = r2.uniform(*COATED_PCT_AT_REF, n)
    d["coat_nm"] = np.exp(r2.uniform(np.log(COAT_FILM_NM[0]), np.log(COAT_FILM_NM[1]), n))
    d["neut_frac"] = r2.random(n)                          # share of the basic-oxide acid demand that is actually consumed (unknown: 0 = none, 1 = all)
    return d


def yields(arch, d, comp):
    if comp == "alumina_only":
        return {"Al2O3": d["f_ablate"] * d["f_al"] * d["f_oxid"] * M.PARAMS["al_to_al2o3"]}
    y = {}
    for k, (lo, c, hi) in arch[comp]["products"].items():
        u = d["arch_u"]
        y[k] = np.where(u < 0.5, lo + (c - lo) * 2 * u, c + (hi - c) * (2 * u - 1))
    y["Al2O3"] = y["Al2O3"] * d["f_oxid"]
    return y


def bc_ozone_du(E_gg, pick):
    a = np.where(pick, 0.61, 0.36); b = np.where(pick, 0.76, 0.81)       # Maloney 2022 / Tsigaridis 2024 fits
    return -a * np.maximum(E_gg, 0) ** b


def cl_factor(year, d):
    """Chlorine loading relative to ~2020, declining to the sampled 2040s-50s value by 2050, then held."""
    return 1.0 + (d["cl_mult"] - 1.0) * np.clip((year - 2026) / (2050 - 2026), 0, 1)


def simulate(sc, d, TAB, arch, comp="A_aluminum_bus", lag=True, relax=True):
    """sc: output of scenario.run(). Returns dict of arrays [year, draw]."""
    years = sc["year"]; ny = len(years); n = len(d["lag"])
    y = yields(arch, d, comp); names = list(y)
    ytot = sum(y.values())
    rho = ytot / sum(y[k] / X.SPECIES[k]["rho"] for k in names) * 1000.0
    out = {k: np.zeros((ny, n)) for k in ("soot_emis", "soot_burden", "soot_equiv", "flux_strat", "burden_compact", "burden_open", "r_compact",
                                         "scat_lw_compact", "scat_lw_open", "absorb_compact", "absorb_open", "area_al_open", "D",
                                         "oz_surface_open", "oz_surface_open_lab", "area_ratio", "oz_absorber", "oz_bromine", "oz_nox")}
    for br in EI_BRANCHES: out["ei_" + br] = None
    meso = np.zeros(n); r_c = np.full(n, 10.0)
    Bc = {k: np.zeros(n) for k in names}; Bo = {k: np.zeros(n) for k in names}
    soot_unit = np.zeros(n)                                  # soot burden per unit emission index (Gg per g/kg)
    br_b = np.zeros(n)
    dt = 1.0 / SUB
    tau_open = R.residence(np.full(n, R.R_PRIMARY), d["tau_fac"])
    for i in range(ny):
        E_re = sc["sat_reentry_mt"][i] * ytot                # Tg/yr of particles produced by ablation
        prop_gg = sc["launches"][i] * (P.BOOSTER_PROP_T * d["booster_frac"] + d["f_ship"] * P.SHIP_PROP_T) * 1e-3   # Gg propellant /yr above 15 km
        for _ in range(SUB):
            if lag:
                flux = meso / d["lag"]; meso = meso + (E_re - flux) * dt
            else:
                flux = E_re
            tau_c = R.residence(r_c, d["tau_fac"])
            for k in names:
                share = y[k] / ytot
                Bc[k] = Bc[k] + (flux * share - Bc[k] / tau_c) * dt
                Bo[k] = Bo[k] + (flux * share - Bo[k] / tau_open) * dt
            soot_unit = soot_unit + (prop_gg * 1e-3 - soot_unit / SOOT_TAU) * dt        # Gg soot per (g/kg)
            br_b = br_b + (sc["sat_reentry_mt"][i] * 1e9 * d["br_frac"] * d["br_abl"] - br_b / d["br_tau"]) * dt
        Btot = sum(Bc.values())
        # coagulation radius: quasi-steady target for the current effective flux, approached with e-folding time tau
        E_eff = np.maximum(Btot / np.maximum(tau_c, 1e-6), 1e-9)
        r_star = R.coag_r(E_eff, rho, d["tau_fac"], d["vol_frac"])
        r_c = r_star if not relax else r_c + (r_star - r_c) * (1 - np.exp(-1.0 / np.maximum(tau_c, 0.3)))
        r_c = np.maximum(r_c, 3.0)
        scat_c = np.zeros(n); scat_o = np.zeros(n); ab_c = np.zeros(n); ab_o = np.zeros(n); lw_c = np.zeros(n); lw_o = np.zeros(n); area_o = np.zeros(n)
        for k in names:
            mue = interp2(TAB[k][0], d["sigma_g"], r_c); mae = interp2(TAB[k][1], d["sigma_g"], r_c)
            mae_o = np.interp(R.R_PRIMARY, X.RADII, X.OPT[k][1])
            pre = X.C_SW * d["sw_fac"]
            scat_c += -Bc[k] * pre * d["lat_sw"] * mue
            scat_o += -Bo[k] * pre * d["lat_sw"] * mue * d["rdg"]
            ab_c += Bc[k] * pre * d["abs_w"] * d["lat_abs"] * mae
            ab_o += Bo[k] * pre * d["abs_w"] * d["lat_abs"] * mae_o
            lw_c += Bc[k] * d["lw_per_tg"] * X.SPECIES[k]["lw"] * d["lat_lw"]
            lw_o += Bo[k] * d["lw_per_tg"] * X.SPECIES[k]["lw"] * d["lat_lw"]
            if k == "Al2O3":
                area_c = Bc[k] * 1e12 * 3 / (X.SPECIES[k]["rho"] * 1e6 * r_c * 1e-9)                    # smooth compact spheres at the mean radius
                area_o = Bo[k] * 1e12 * 3 / (X.SPECIES[k]["rho"] * 1e6 * R.R_PRIMARY * 1e-9)
        o = out
        o["soot_emis"][i] = prop_gg * 1e-3                    # per unit EI
        o["soot_burden"][i] = soot_unit
        o["soot_equiv"][i] = soot_unit / SOOT_TAU             # equivalent steady emission per unit EI
        o["flux_strat"][i] = flux; o["burden_compact"][i] = Btot; o["burden_open"][i] = sum(Bo.values()); o["r_compact"][i] = r_c
        o["scat_lw_compact"][i] = scat_c + lw_c; o["scat_lw_open"][i] = scat_o + lw_o
        o["absorb_compact"][i] = ab_c; o["absorb_open"][i] = ab_o; o["area_al_open"][i] = area_o
        o.setdefault("area_al_compact", np.zeros((ny, n)))[i] = area_c; o.setdefault("tau_compact", np.zeros((ny, n)))[i] = tau_c
        o["D"][i] = sc["sat_reentry_mt"][i] * 1e9 * ACID_MOL_PER_KG * 0.032 / 1e9 / d["s_supply"]      # Tg S demanded / Tg S supplied
        Rr = area_o / 1.2e13
        o["oz_surface_open"][i] = -1.3 * Rr ** d["cl_exp"] * cl_factor(years[i], d)                    # % of column; not capped (flag instead). Vattioni "most reasonable" chemistry
        # same surfaces with the laboratory reaction probability (Molina 1997, gamma 0.02, no poisoning; Vattioni upper limit 9% at R=1, >20% at R=4.1; used by Weisenstein 2015)
        o.setdefault("oz_surface_open_lab", np.zeros((ny, n)))[i] = -9.0 * Rr ** (0.5 + (d["cl_exp"] - 0.5) * 0.28) * cl_factor(years[i], d)
        o.setdefault("area_ratio", np.zeros((ny, n)))[i] = Rr                                           # open alumina area / Vattioni 240 nm 5 Mt/yr run; nothing simulated beyond ~4
        Rc = area_c / 1.2e13                                                                            # same chemistry on the (much smaller) area of compact particles
        o.setdefault("area_ratio_compact", np.zeros((ny, n)))[i] = Rc
        o.setdefault("oz_surface_compact", np.zeros((ny, n)))[i] = -1.3 * Rc ** d["cl_exp"] * cl_factor(years[i], d)
        o.setdefault("oz_surface_compact_lab", np.zeros((ny, n)))[i] = -9.0 * Rc ** (0.5 + (d["cl_exp"] - 0.5) * 0.28) * cl_factor(years[i], d)
        bc_w_per_gg = (0.47 / 100.0)                                                                   # W/m2 per Gg/yr soot, Maloney 2022 at 100 Gg/yr
        # NOTE: dividing by lat_abs * sw_fac (median ~2.2) is a modelling choice inherited from the steady-state model; without it the
        # soot-equivalent and the absorber ozone channel roughly double (1.7% -> 3.1%). The sign of that channel is not supported by Maloney 2025.
        eq = ab_c / (d["abs_w"] / X.AW["c"]) / d["lat_abs"] / d["sw_fac"] / bc_w_per_gg                # soot-equivalent Gg/yr of the absorbers
        o["oz_absorber"][i] = bc_ozone_du(eq, d["pick"]) / COLUMN_DU * 100
        bry = br_b / 0.0799 / (M.PARAMS["m_strat"] / 0.02897) * 1e12
        o["oz_bromine"][i] = -bry * 60 / 100 * d["br_o3"]
        nox = d["no_yield"] * (sc["sat_reentry_mt"][i] * 1e3 + sc["launches"][i] * d["ship_reentry"] * 1e-3)   # Gg NO/yr
        o["oz_nox"][i] = -nox * d["nox_coef"] * 1e-3 / COLUMN_DU * 100
        o.setdefault("absorber_equiv_gg", np.zeros((ny, n)))[i] = eq
    for br, (lo, hi) in EI_BRANCHES.items():
        ei = np.exp(np.log(lo) + d["u_ei"] * (np.log(hi) - np.log(lo)))
        out["ei_" + br] = ei
        E = out["soot_equiv"] * ei
        out["soot_gg_" + br] = E
        out["oz_soot_" + br] = bc_ozone_du(E, d["pick"]) / COLUMN_DU * 100
        out["oz_soot_chem_" + br] = MA_DU_PER_GG * E / COLUMN_DU * 100        # chemistry-only offset, opposite sign; reported beside, not netted
        out["soot_surface_forcing_" + br] = E * d["k_soot"] * 1e-3            # W/m2, surface-equivalent
    out["absorber_surface_forcing"] = out["absorber_equiv_gg"] * d["k_soot"] * 1e-3
    return out


def combine(*losses):
    """Combine separate losses (negative % of column) as independent fractional losses. A convention: no model has simulated them together."""
    keep = np.prod([1 + np.clip(l, -99.0, 0.0) / 100.0 for l in losses], axis=0)
    return -(1 - keep) * 100.0


def totals(o, d):
    """Combined ozone loss [year, draw] for named corner cases and for two weightings of the unmeasured branches."""
    R = o["area_ratio"]; coated = -d["coated_pct"] * (R / 16.0) ** 0.5
    rest = (o["oz_bromine"], o["oz_nox"])
    t = {}
    for sb in EI_BRANCHES:
        for lab, surf in (("coated", coated), ("bare_central", o["oz_surface_open"]), ("bare_lab", o["oz_surface_open_lab"])):
            t[f"oz_total_{sb}_{lab}"] = combine(o["oz_soot_" + sb], surf, *rest)
    soot = np.where(d["soot_proxy"], o["oz_soot_proxy"], o["oz_soot_clean"])
    # (a) equal weights: soot clean / higher; surfaces coated / bare central chemistry / bare lab rate
    u = d["u_surf"]; surf = np.where(u < 1 / 3, coated, np.where(u < 2 / 3, o["oz_surface_open"], o["oz_surface_open_lab"]))
    t["oz_total_equal"] = combine(soot, surf, *rest)
    # (b) acid budget: bare fraction from the acid film that the stratospheric sulphur supply could lay on each year's new surface
    tau_open = R_residence_open(d)
    area_flux = np.maximum(o["area_al_open"] / tau_open, 1e-9)                                  # m2 of new alumina surface per year
    acid_m3 = d["s_supply"] * 1e9 * 98.0 / 32.0 / ACID_WT / ACID_RHO
    for lab, avail in (("gross", acid_m3 + 0 * R), ("net", acid_m3 * np.clip(1 - o["D"], 0, 1)),   # net: after neutralising basic oxides
                       ("mid", acid_m3 * np.clip(1 - d["neut_frac"] * o["D"], 0, 1))):             # chart 06: neutralised share uniform 0-1
        film_nm = avail / area_flux * 1e9
        fb = np.clip(1 - film_nm / d["coat_nm"], 0, 1)
        expn = np.where(d["chem_lab"], 0.5 + (d["cl_exp"] - 0.5) * 0.28, d["cl_exp"])
        bare = np.where(d["chem_lab"], o["oz_surface_open_lab"], o["oz_surface_open"]) * fb ** expn
        t[f"oz_total_acid_{lab}"] = combine(soot, bare + coated * (1 - fb), *rest)
        for sb in EI_BRANCHES: t[f"oz_total_acid_{lab}_{sb}"] = combine(o["oz_soot_" + sb], bare + coated * (1 - fb), *rest)
        t[f"film_nm_{lab}"] = film_nm; t[f"bare_frac_{lab}"] = fb
    # (c) as (b) "mid", if the particles are compact: same acid budget and chemistry on the compact surface area
    Rc = o["area_ratio_compact"]; coated_c = -d["coated_pct"] * (Rc / 16.0) ** 0.5
    film_c = acid_m3 * np.clip(1 - d["neut_frac"] * o["D"], 0, 1) / np.maximum(o["area_al_compact"] / o["tau_compact"], 1e-9) * 1e9
    fb = np.clip(1 - film_c / d["coat_nm"], 0, 1)
    bare = np.where(d["chem_lab"], o["oz_surface_compact_lab"], o["oz_surface_compact"]) * fb ** expn
    for sb in EI_BRANCHES:
        t[f"oz_total_acid_mid_{sb}_compact"] = combine(o["oz_soot_" + sb], bare + coated_c * (1 - fb), *rest)
    t["bare_frac_mid_compact"] = fb
    return t


def R_residence_open(d):
    return R.residence(np.full(len(d["lag"]), R.R_PRIMARY), d["tau_fac"])


def pct(a):
    return [round(float(x), 4) for x in np.percentile(a, [5, 50, 95])]


def breakeven_ei(unit_equiv_gg, pick, loss_pct):
    """Emission index (g/kg) at which soot ozone loss reaches loss_pct of the column; median across draws."""
    a = np.where(pick, 0.61, 0.36); b = np.where(pick, 0.76, 0.81)
    E = (loss_pct / 100 * COLUMN_DU / a) ** (1 / b)
    return float(np.median(E / np.maximum(unit_equiv_gg, 1e-12)))


def water_vapour(launches, n, seed=20261222):
    """Sustained launch water vapour above 15 km: burden (Mt), global-mean stratospheric increase (ppmv), forcing (W/m2).
    Order-of-magnitude only: one well-mixed box, residence and forcing efficiency sampled; see params.WATER."""
    r = np.random.default_rng(seed); W = P.WATER
    booster = P.BOOSTER_PROP_T * r.uniform(*P.PRIORS["booster_frac_above_15km"][1:], n)
    per = (booster + P.SHIP_PROP_T) * P.CH4_T * 2.25 / (P.BOOSTER_PROP_T + P.SHIP_PROP_T) / 1e6      # Mt per launch (2.25 t water per t methane)
    tau = r.uniform(*W["residence_yr"], n); B = np.zeros((len(launches), n)); b = np.zeros(n)
    for i, L_ in enumerate(launches):
        for _ in range(SUB): b = b + (L_ * per - b / tau) / SUB
        B[i] = b
    ppmv = B * 1e9 / (0.15 * 5.15e18) * 28.97 / 18.02 * 1e6                                          # stratosphere = 15% of atmospheric mass
    eff = np.exp(r.uniform(*np.log(W["w_per_ppmv"]), n))
    return dict(emis=np.outer(launches, per), burden=B, ppmv=ppmv, forcing=ppmv * eff)


def main():
    TAB = setup(); arch = X.load_archetypes(); d = make_draws()
    comp = [a for a in arch if not a.startswith("A2")][0]
    res = dict(n=N, years=[int(y) for y in P.YEARS], runs={}, ei_refs=EI_REFS, archetype=comp,
               notes="ozone in percent of a 300 DU global column; channels are not additive")
    rep_years = [2040, 2045, 2050, 2060, 2075]
    for scen in P.SCENARIOS:
        for mlab, m in P.MASS_CASES_KG_PER_KW.items():
            for branch, share in [("continue", "all"), ("stop", "all")] + ([("continue", "fifth")] if mlab == P.CENTRAL_MASS_CASE else []):
                sc = S.run(scen, m, branch=branch); sc["sat_reentry_mt"] = sc["sat_reentry_mt"] * P.REENTRY_SHARES[share]
                wv = water_vapour(sc["launches"], N)
                o = simulate(sc, d, TAB, arch, comp)
                tot = totals(o, d); o.update(tot)
                key = f"{scen}|{mlab}|{branch}" + ("" if share == "all" else "|reentry_" + share)
                rec = dict(launches=[round(float(x)) for x in sc["launches"]], sat_reentry_mt=[round(float(x), 3) for x in sc["sat_reentry_mt"]], series={})
                for k in ("scat_lw_compact", "scat_lw_open", "absorb_compact", "absorb_open", "absorber_surface_forcing", "area_ratio_compact", "oz_surface_compact", "oz_surface_compact_lab", "burden_compact", "r_compact", "D",
                          "oz_surface_open", "oz_surface_open_lab", "area_ratio", "oz_absorber", "oz_bromine", "oz_nox",
                          "soot_gg_clean", "soot_gg_proxy", "oz_soot_clean", "oz_soot_proxy", "oz_soot_chem_clean", "oz_soot_chem_proxy", "soot_surface_forcing_clean", "soot_surface_forcing_proxy") + tuple(tot):
                    rec["series"][k] = [pct(o[k][i]) for i in range(len(P.YEARS))]
                i50 = list(P.YEARS).index(2050)
                rec["water_vapour_2050"] = {k: pct(v[i50]) for k, v in wv.items()}
                rec["breakeven_ei_2050"] = {f"{p}pct": round(breakeven_ei(o["soot_equiv"][i50], d["pick"], p), 2) for p in (1, 2, 5)}
                rec["soot_gg_per_unit_ei_2050"] = round(float(np.median(o["soot_equiv"][i50])), 2)
                rec["share_soot_beyond_fit_2050"] = {br: round(float(np.mean(o["soot_gg_" + br][i50] > SOOT_FIT_MAX_GG)), 2) for br in EI_BRANCHES}
                # sensitivity: higher-soot range run up to the 7.5 g/kg assumed by Tsigaridis et al. 2024
                lo, hi = EI_BRANCHES["proxy"][0], EI_REFS["Tsigaridis 2024"]; ei = np.exp(np.log(lo) + d["u_ei"] * (np.log(hi) - np.log(lo)))
                wide = bc_ozone_du(o["soot_equiv"][i50] * ei, d["pick"]) / COLUMN_DU * 100
                others = (1 + o["oz_total_acid_mid_proxy"][i50] / 100) / (1 + o["oz_soot_proxy"][i50] / 100)
                rec["higher_soot_to_7p5_2050"] = dict(oz_soot=pct(wide), oz_total_acid_mid=pct(-(1 - others * (1 + wide / 100)) * 100))
                rec["reentry_particles_x_anchor_2050"] = round(float(np.median(o["flux_strat"][i50]) * 1e3 / REENTRY_ANCHOR_GG))
                res["runs"][key] = rec
                if branch == "continue":
                    print(f"\n== {scen} | {mlab} | reentry share {P.REENTRY_SHARES[share]:.1f} ({m:.0f} kg/kW): launches 2050 {sc['launches'][i50]:,.0f}/yr, satellite reentry {sc['sat_reentry_mt'][i50]:.2f} Mt/yr")
                    f3 = lambda k, i, s=1: "{:+.3f} [{:+.3f}, {:+.3f}]".format(*(np.percentile(o[k][i], [50, 5, 95]) * s))
                    for yv in rep_years:
                        i = list(P.YEARS).index(yv)
                        print(f"  {yv}: particles W/m2 compact {f3('scat_lw_compact', i)} open {f3('scat_lw_open', i)} | r {np.median(o['r_compact'][i]):.0f} nm | D {np.median(o['D'][i]):.2f} | "
                              f"soot Gg/yr clean {np.median(o['soot_gg_clean'][i]):.1f} proxy {np.median(o['soot_gg_proxy'][i]):.0f}")
                        print(f"        ozone % column: soot clean {f3('oz_soot_clean', i)} proxy {f3('oz_soot_proxy', i)} | surfaces(open) {f3('oz_surface_open', i)} | absorber {f3('oz_absorber', i)} | Br {f3('oz_bromine', i)} | NOx {f3('oz_nox', i)}")
                    for k in tot:
                        if k.startswith("oz_total"): print(f"  2050 {k:32s} {f3(k, i50)}")
                    print(f"  2050 acid film nm gross {f3('film_nm_gross', i50)} net {f3('film_nm_net', i50)} | bare fraction mean gross {o['bare_frac_gross'][i50].mean():.2f} net {o['bare_frac_net'][i50].mean():.2f}")
                    print(f"  break-even soot index 2050 (g/kg) for 1/2/5% loss: {rec['breakeven_ei_2050']} | share of soot draws beyond 100 Gg/yr: {rec['share_soot_beyond_fit_2050']} | particle flux = {rec['reentry_particles_x_anchor_2050']}x largest published run")
    json.dump(res, open(os.path.join(HERE, "..", "data", "atmos_results.json"), "w"))
    print("\nwrote data/atmos_results.json")


def validate():
    """Constant 1 Mt/yr reentry: (a) steady-state settings must converge to the steady-state model; (b) effect of each change."""
    TAB = setup(); arch = X.load_archetypes()
    comp = [a for a in arch if not a.startswith("A2")][0]
    yrs = np.arange(2026, 2126)
    const = dict(year=yrs, sat_reentry_mt=np.full(len(yrs), 1.0), launches=np.full(len(yrs), 1e6 / 150.0))
    # steady-state model: same priors, its own draws (oxidation fraction uniform 0.32-1.0)
    R.RNG = np.random.default_rng(20261125); R.TAB = TAB
    ds = {k: R.draw(k) for k in R.PRIORS}
    fs = lambda c, m: "{:+.3f} [{:+.3f}, {:+.3f}]".format(*np.percentile(R.forcing_mc(1000.0, yields(arch, ds, c), ds)[m]["scat_lw"], [50, 5, 95]))
    print("steady-state model, 1 Mt/yr:", comp, "compact", fs(comp, "compact"), "open", fs(comp, "open"), "| alumina only: compact", fs("alumina_only", "compact"))
    for label, kw, fo in [("steady-state settings (f_oxid U0.32-1, no lag)", dict(lag=False, relax=False), (0.32, 1.0)),
                          ("+ mass-conserving oxidation (U0.85-1)", dict(lag=False, relax=False), (0.85, 1.0)),
                          ("+ lag and relaxing radius (new default)", dict(lag=True, relax=True), (0.85, 1.0))]:
        d = make_draws(f_oxid=fo)
        for c in (comp, "alumina_only"):
            o = simulate(const, d, TAB, arch, c, **kw)
            p = lambda k: "{:+.3f} [{:+.3f}, {:+.3f}]".format(*np.percentile(o[k][-1], [50, 5, 95]))
            print(f"  {label:50s} {c:16s} steady: compact {p('scat_lw_compact')} open {p('scat_lw_open')} absorb(compact) {p('absorb_compact')}")


if __name__ == "__main__":
    validate() if len(sys.argv) > 1 and sys.argv[1] == "validate" else main()
