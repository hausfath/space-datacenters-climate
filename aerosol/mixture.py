"""Optics of the mixture of particles left by a reentering satellite.

Input: data/composition.csv (elemental make-up of an aluminium-bus satellite and the
particle yields per kg reentering).

Forcing per Tg of species s at radius r (top of atmosphere):
    F = C * ( -MUE_s(r) + A * MAE_s(r) ) + LW_s
  C   = 0.228 / MUE_alumina(240 nm)   [anchors scattering on Vattioni+ 2025]
  A   = 2 Rs / (1 - Rs)^2             [thin absorbing layer over a system of
                                       albedo Rs; Haywood & Shine 1995 form]
  LW_s = 0.050 * (8-13 um mass absorption of s / that of crystalline alumina)
"""
import csv
import os
import numpy as np
from mie import mie, upscatter_fraction
import model as M

HERE = os.path.dirname(os.path.abspath(__file__))
WL = np.linspace(0.30, 2.50, 34)
h, c, kb = 6.626e-34, 2.998e8, 1.381e-23
_B = 1.0 / ((WL * 1e-6) ** 5 * (np.exp(h * c / (WL * 1e-6 * kb * 5778.0)) - 1.0))
W = _B / np.trapezoid(_B, WL)
_PTS = np.array([0.3, 0.4, 0.55, 0.7, 1.0, 2.0, 2.5])


def spec(nv, kv):
    """n,k on WL from values at 0.3/0.4/0.55/0.7/1.0/2.0 um."""
    nv, kv = list(nv) + [nv[-1]], list(kv) + [kv[-1]]
    return np.interp(WL, _PTS, nv) + 1j * np.interp(WL, _PTS, kv)


def const(n, k=0.0):
    return np.full(WL.shape, n + 1j * k)


# CuO: no tabulated constants exist. n = 2.7, k = 0.8 in the visible (k of
# 0.7-0.95 inverted from reflectance), tapering to 0.05 by 1.2 um because the
# band gap is ~1.2-1.5 eV. The taper is an assumption.
_cuo_k = np.interp(WL, [0.3, 0.8, 1.2, 2.5], [0.8, 0.8, 0.05, 0.02])
SPECIES = {
    #            refractive index                rho   LW rel. to cryst. alumina (8-13 um MAC ratio)
    "Al2O3": dict(m=const(1.77), rho=3.95, lw=1.00),
    "SiO2": dict(m=const(1.46), rho=2.20, lw=0.29 / 0.402),
    "CuO": dict(m=2.7 + 1j * _cuo_k, rho=6.45, lw=0.0),
    "FeCrNi oxides": dict(m=spec([2.307, 2.756, 3.318, 2.972, 2.775, 2.665],      # hematite o-ray (Querry)
                                 [1.21, 1.29, 0.498, 0.031, 0.015, 0.031]), rho=5.26, lw=0.007 / 0.402),
    "Black carbon": dict(m=spec([1.15, 1.365, 1.522, 1.65, 1.814, 2.222],          # amorphous carbon cel1000 (Jena)
                                [0.59, 0.677, 0.696, 0.74, 0.782, 0.926]), rho=1.8, lw=0.149 / 0.402),
    "Other oxides": dict(m=const(1.9), rho=4.5, lw=0.0),                           # ZnO, MgO, TiO2, CaO, SnO2 ...
}
GROUP = {"Al2O3": "Al2O3", "SiO2": "SiO2", "CuO": "CuO", "BC": "Black carbon",
         "Fe2O3": "FeCrNi oxides", "Cr2O3": "FeCrNi oxides", "NiO": "FeCrNi oxides",
         "CoO": "FeCrNi oxides", "MnO": "FeCrNi oxides"}
RADII = np.logspace(np.log10(3), np.log10(1000), 56)  # nm
# Absorption weight A. Theory (Haywood & Shine form) gives 2Rs/(1-Rs)^2 = 1.22
# for Rs = 0.3. The value used is instead calibrated in atmos.setup() so that black
# carbon reproduces the WACCM6 TOA forcing in Maloney+ 2022 (1.38 W/m2 per Tg);
# the sampled range (revised.PRIORS) is 0.5x the calibrated value up to 1.22.
AW = dict(c=None, lo=None, hi=2 * 0.3 / (1 - 0.3) ** 2)


def species_optics():
    out = {}
    for name, p in SPECIES.items():
        mue = np.zeros(len(RADII)); mae = np.zeros(len(RADII))
        for i, r in enumerate(RADII):
            ks = np.zeros(len(WL)); ka = np.zeros(len(WL))
            for j, wl in enumerate(WL):
                x = 2 * np.pi * r * 1e-3 / wl
                qe, qs, qa, g = mie(p["m"][j], x)
                f = 3 / (4 * r * 1e-9 * p["rho"] * 1e6)  # m2/g per unit Q
                ks[j] = qs * f * upscatter_fraction(p["m"][j], x, nmu=241)
                ka[j] = qa * f
            mue[i] = np.trapezoid(ks * W, WL); mae[i] = np.trapezoid(ka * W, WL)
        out[name] = (mue, mae)
    return out


def load_archetypes():
    arch = {}
    with open(os.path.join(HERE, "data", "composition.csv")) as fh:
        for row in csv.DictReader(fh):
            a = arch.setdefault(row["archetype"], dict(products={}, elements={}))
            if row["kind"] == "product_kg_per_kg_reentering":
                item = row["item"]
                if item.startswith("C to"):
                    continue  # gas
                g = GROUP.get(item, "Other oxides")
                v = a["products"].setdefault(g, np.zeros(3))
                v += np.array([float(row["low"]), float(row["central"]), float(row["high"])])
            elif row["kind"] == "element_mass_fraction":
                a["elements"][row["item"]] = float(row["central"])
    return arch


OPT = None
C_SW = None


def per_tg(name, r_nm, A=None, absorb=True):
    """(scatter, absorb, lw) forcing per Tg burden of a species at radius r."""
    mue, mae = OPT[name]
    A = AW["c"] if A is None else A
    sc = -C_SW * np.interp(r_nm, RADII, mue)
    ab = C_SW * A * np.interp(r_nm, RADII, mae) if absorb else 0.0
    lw = M.PARAMS["lw_per_tg"]["c"] * SPECIES[name]["lw"]
    return sc, ab, lw
