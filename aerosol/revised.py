"""Priors, size-distribution averaging, residence time and coagulation for reentry particles,
and the steady-state forcing that the time-dependent model in scripts/atmos.py is checked against.

  * cases are particle shapes (open aggregates or compact particles), not sizes
  * explicit priors for residence time, shortwave anchor, size-distribution width, latitude of
    the burden and oxidation fraction
  * scattering plus infrared is reported separately from sunlight absorption
"""
import numpy as np
import model as M
import mixture as X

RNG = np.random.default_rng(20261125)
TAB = None                       # optics tables, set by the caller
N = 20000
KB = 1.381e-23

# ---------------------------------------------------------------- priors
# Each entry: (distribution, low, high). 'U' uniform, 'LU' log-uniform.
# Not used in the published results: f_ablate and f_al (particle yields come from data/composition.csv), ei_bc and payload.
# scripts/atmos.py replaces f_oxid and nox_coef. The unused draws are kept so the random sequence does not change.
PRIORS = dict(
    f_ablate=("U", 0.65, 1.00),      # Schulz+ 2025; Barker+ 2024
    f_al=("U", 0.20, 0.46),          # Schulz+ 2025 36%; archetype A 46%; ODC hardware unknown
    f_oxid=("U", 0.32, 1.00),        # Ferreira+ 2024 MD 32%; others ~100%
    tau_fac=("LU", 0.5, 1.5),        # scales both Maloney+ 2025 residence anchors
    sw_fac=("U", 1.0, 1.9),          # Vattioni all-sky ERF anchor ... thin-layer first principles
    lw_per_tg=("U", 0.025, 0.09),    # amorphous/crystalline x IRF/ERF, all-sky
    sigma_g=("U", 1.5, 2.2),         # width of coagulated size distribution
    lat_sw=("U", 0.60, 0.90),        # burden concentrated at high latitude vs tropical anchor
    lat_lw=("U", 0.45, 0.85),
    lat_abs=("U", 1.2, 1.8),
    vol_frac=("LU", 0.25, 1.0),      # fraction of stratosphere occupied
    abs_w=("U", 0.38, 1.22),         # absorption weight: 0.5x Maloney-2022-calibrated ... thin-layer theory
    rdg=("LU", 0.02, 0.14),          # open-aggregate scattering relative to compact
    arch_u=("U", 0.0, 1.0),          # position between low and high product yields of an archetype
    # ---- ozone ----
    ei_bc=("LU", 0.5, 7.5),          # g soot per kg propellant, methane/LOX
    f_ship=("U", 0.0, 1.0),          # fraction of ship soot (emitted above ~65 km) that acts like stratospheric soot
    payload=("U", 100.0, 200.0),     # t per launch
    no_yield=("LU", 0.06, 0.40),     # kg NO per kg reentering at orbital speed
    nox_coef=("LU", 0.1, 5.0),       # mDU per Gg NOx/yr
    cl_exp=("U", 0.5, 0.75),         # exponent on surface-area ratio, central chemistry
    cl_mult=("U", 0.5, 0.9),         # chlorine decline by 2040s-2050s
    br_frac=("LU", 0.001, 0.005),    # Br mass fraction of satellite (Schulz 0.19%; PCB-heavy 0.3-0.5%)
    br_abl=("U", 0.4, 0.95),
    br_tau=("U", 2.5, 4.5),
    br_o3=("U", 0.20, 0.45),         # % column per 100 ppt EESC (empirical assumption)
)
R_PRIMARY = 10.0                       # nm, primary particle radius in open aggregates


def draw(name, n=N):
    kind, lo, hi = PRIORS[name]
    u = RNG.random(n)
    return lo + u * (hi - lo) if kind == "U" else np.exp(np.log(lo) + u * (np.log(hi) - np.log(lo)))


# ---------------------------------------------------------------- polydisperse optics
SIG = np.linspace(1.0001, 2.4, 15)
LNR = np.log(X.RADII)


def poly_table(vals):
    """vals(r) per unit mass -> table[sigma, r_massmedian] averaged over a
    lognormal mass distribution (tails outside 3-1000 nm are clipped)."""
    out = np.zeros((len(SIG), len(X.RADII)))
    for i, s in enumerate(SIG):
        for j, lr in enumerate(LNR):
            w = np.exp(-0.5 * ((LNR - lr) / np.log(s)) ** 2)
            out[i, j] = np.trapezoid(vals * w, LNR) / np.trapezoid(w, LNR)
    return out


def interp2(table, sig, r):
    si = np.clip(np.interp(sig, SIG, np.arange(len(SIG))), 0, len(SIG) - 1.001)
    i0 = si.astype(int); f = si - i0
    lo = np.array([np.interp(np.log(rr), LNR, table[i]) for rr, i in zip(r, i0)])
    hi = np.array([np.interp(np.log(rr), LNR, table[i + 1]) for rr, i in zip(r, i0)])
    return lo * (1 - f) + hi * f


def residence(r_nm, fac):
    p = M.PARAMS
    slope = (p["tau_100nm"] - p["tau_small"]) / (np.log(100) - np.log(10))
    t = p["tau_small"] + slope * (np.log(np.maximum(r_nm, 1e-3)) - np.log(10))
    return np.clip(t, 0.3, p["tau_small"]) * fac


def coag_r(E_tg_yr, rho, tau_fac, vol_frac):
    """Vectorized steady-state self-coagulation radius (nm, mass-equivalent)."""
    p = M.PARAMS
    V = p["m_strat"] / p["rho_air"] * vol_frac
    a = 4 * np.sqrt(2) * np.pi * np.sqrt(6 * KB * p["T_strat"] / (np.pi ** 2 * rho))  # K = a r^0.5
    r = np.full(E_tg_yr.shape, 50.0)
    for _ in range(60):
        tau = residence(r, tau_fac)
        B = E_tg_yr * tau * 1e9
        rm = (B * a * tau * 3.156e7 / (2 * V) / (4 / 3 * np.pi * rho)) ** (1 / 2.5)
        r = 0.5 * r + 0.5 * np.maximum(rm * 1e9, 3.0)
    return r


def forcing_mc(reentry_kt, yields, d):
    """yields: {species: array of kg per kg reentering}. Returns dict of arrays
    for both morphologies: scat (shortwave scattering), lw, absorb (TOA-equivalent
    of sunlight absorbed in the stratosphere), plus burden, radius, area."""
    names = list(yields)
    ytot = sum(yields[k] for k in names)
    rho = ytot / sum(yields[k] / X.SPECIES[k]["rho"] for k in names) * 1000
    E = reentry_kt * 1e-3 * ytot
    out = {}
    for morph in ("open", "compact"):
        if morph == "compact":
            r = coag_r(E, rho, d["tau_fac"], d["vol_frac"])
        else:
            r = coag_r(E, rho, d["tau_fac"], d["vol_frac"])  # mass-equivalent radius of the aggregate
        # open aggregates (fractal dimension < 2) settle like their primaries, so they keep the
        # small-particle residence time; compact particles use the size-dependent one
        tau = residence(r if morph == "compact" else np.full(N, R_PRIMARY), d["tau_fac"])
        scat = np.zeros(N); ab = np.zeros(N); lw = np.zeros(N); area = np.zeros(N); area_al = np.zeros(N)
        for k in names:
            B = reentry_kt * 1e-3 * yields[k] * tau
            if morph == "compact":
                mue = interp2(TAB[k][0], d["sigma_g"], r)
                mae = interp2(TAB[k][1], d["sigma_g"], r)
                a_k = B * 1e12 * 3 / (X.SPECIES[k]["rho"] * 1e6 * r * 1e-9)
            else:
                mue = interp2(TAB[k][0], d["sigma_g"], r) * d["rdg"]
                mae = np.full(N, np.interp(R_PRIMARY, X.RADII, X.OPT[k][1]))
                a_k = B * 1e12 * 3 / (X.SPECIES[k]["rho"] * 1e6 * R_PRIMARY * 1e-9)
            scat += -B * X.C_SW * d["sw_fac"] * d["lat_sw"] * mue
            ab += B * X.C_SW * d["sw_fac"] * d["abs_w"] * d["lat_abs"] * mae
            lw += B * d["lw_per_tg"] * X.SPECIES[k]["lw"] * d["lat_lw"]
            area += a_k
            if k == "Al2O3":
                area_al += a_k
        out[morph] = dict(scat=scat, lw=lw, absorb=ab, scat_lw=scat + lw, burden=E * tau, r=r,
                          area=area, area_al=area_al)
    return out
