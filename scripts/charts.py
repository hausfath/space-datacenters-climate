"""Charts and the data behind them.

    python scripts/charts.py      -> charts/<slug>.csv, charts/meta.json, docs/figures/<slug>.png
Reads the results in data/. Every number in a title is computed here from those files.
"""
import csv, json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import plot_style as cb
from plot_style import DARK_BLUE, RED, LIGHT_BLUE, YELLOW, ORANGE, GREY, LILAC, INK, MUTED, GRID
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import params as P

D = cb.DATA
META = {}
_finish = cb.finish
def _f(fig, slug, title, subtitle, sources, **kw):
    META.setdefault(slug, {}).update(title=title, long_subtitle=subtitle, source=sources)
    return _finish(fig, slug, title, subtitle, sources, **kw)
def _w(slug, headline, subhead, sources, caption):
    META.setdefault(slug, {}).update(subtitle=subhead, caption=caption)
cb.finish, cb.write_meta = _f, _w
HEAD, MASS = "100GW_per_year", P.CENTRAL_MASS_CASE
SRC = "Carbon Brief analysis"
LAB = {HEAD: "100GW a year"}
WORDS = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine"}
MK = {k: f"{v:.0f}kg/kW" for k, v in P.MASS_CASES_KG_PER_KW.items()}
MLAB = {"company_design": f"Current design ({MK['company_design']})", "company_target": f"Prospectus target ({MK['company_target']})", "company_peak": f"Design, if rated at peak power ({MK['company_peak']})"}
import lca as LC
GLOBAL_DC_GW_2024, GLOBAL_DC_GW_2030 = 100.0, 225.0        # IEA, Energy and AI (2025)


def scen_rows():
    with open(D / "scenario_central.csv") as f:
        return [{k: (v if k in ("scenario", "mass_case", "branch") else float(v)) for k, v in r.items()} for r in csv.DictReader(f)]


def write_csv(slug, header, rows):
    cb.CHARTS.mkdir(exist_ok=True)
    with open(cb.CHARTS / f"{slug}.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(rows)


def sel(rows, **kw):
    return [r for r in rows if all(r[k] == v for k, v in kw.items())]


def tjson(scen, mass):
    p = D / f"temperature_{scen}_{mass}.json"
    return json.load(open(p)) if p.exists() else None


def band(ax, x, v, colour, label=None, ls="-", alpha=0.18, lw=2.4, lo="p5", hi="p95"):
    ax.fill_between(x, v[lo], v[hi], color=colour, alpha=alpha, lw=0)
    ax.plot(x, v["p50"], color=colour, lw=lw, ls=ls, label=label)


# ------------------------------------------------------------------ 1. scale
def fig_scale(S):
    fig, ax = cb.new_fig(top=0.78)
    out = []
    for scen, col in ((HEAD, RED),):
        r = sel(S, scenario=scen, mass_case=MASS, branch="continue")
        x = [q["year"] for q in r]; y = [q["fleet_gw"] for q in r]
        ax.plot(x, y, color=col, lw=2.8)
        ax.text(2061, y[x.index(2060)] + 12, "Orbital data centers", color=col, fontsize=12.5, fontweight="bold", va="bottom")
        out.append((scen, x, y))
    for v, t in ((GLOBAL_DC_GW_2024, "All data centers worldwide, 2024"), (GLOBAL_DC_GW_2030, "IEA projection for 2030")):
        ax.axhline(v, color=GREY, lw=1.4, ls=(0, (4, 3))); ax.text(2026.5, v + 8, t, color=MUTED, fontsize=11, va="bottom")
    ax.set_xlim(2026, 2075); ax.set_ylim(0, 560); ax.set_ylabel("Orbital data center capacity, GW of IT load")
    peak = max(out[0][2]); ratio = peak / GLOBAL_DC_GW_2024
    title = f"SpaceX's goal is {WORDS.get(round(ratio), round(ratio))} times today's global data center capacity"
    sub = (f"Orbital computing capacity (gigawatts) if SpaceX launched 100GW a year from 2040, with each satellite replaced after five years. "
           f"The build-up follows the milestone schedule in its FCC filing. Dashed lines show data center capacity on the ground.")
    cb.finish(fig, "01_scale", title, sub, "SpaceX filings and statements; FCC; IEA; " + SRC)
    write_csv("01_scale", ["year", "fleet_gw_100GW_a_year"], [(int(a), round(b, 1)) for a, b in zip(out[0][1], out[0][2])])
    cb.write_meta("01_scale", title, "Orbital data center capacity, gigawatts of IT load, 2026-2075.", "SpaceX; FCC; IEA; Carbon Brief analysis",
                  "Dashed lines show global data center capacity in 2024 and the IEA base-case projection for 2030 (IEA, Energy and AI, 2025).")


# ------------------------------------------------------------------ 2. launches
def fig_launches(S):
    fig, ax = cb.new_fig(top=0.78, left=0.30)
    rows = []; labels = []; vals = []; cols = []
    for scen, col in ((HEAD, RED),):
        for m in sorted(P.MASS_CASES_KG_PER_KW, key=P.MASS_CASES_KG_PER_KW.get):
            r = [q for q in sel(S, scenario=scen, mass_case=m, branch="continue") if 2046 <= q["year"] <= 2055]
            v = float(np.mean([q["launches"] for q in r])); mt = float(np.mean([q["mass_launched_mt"] for q in r]))
            labels.append(MLAB[m]); vals.append(v); cols.append(col); rows.append((scen, m, round(v), round(mt, 2)))
    y = np.arange(len(vals))[::-1]
    ax.barh(y, vals, color=cols, height=0.62)
    for yi, v in zip(y, vals):
        ax.text(v + max(vals) * 0.012, yi, f"{v:,.0f}  ({v / 365:.0f} a day)", va="center", fontsize=11.5, color=INK)
    ax.set_yticks(y); ax.set_yticklabels(labels, fontsize=11); ax.grid(axis="y", visible=False); ax.grid(axis="x", visible=True)
    ax.set_xlim(0, max(vals) * 1.28)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:,.0f}")
    ax.set_xlabel("Starship-class launches per year, 2046-2055 average")
    h = [r for r in rows if r[0] == HEAD and r[1] == MASS][0]
    title = f"100GW a year would require around {round(h[2], -3):,.0f} Starship launches"
    sub = ("Launches per year needed to launch 100GW of computing a year, for three readings of SpaceX's stated satellite mass per kilowatt of computing. Assumes 65 tonnes "
           "delivered per launch, with all satellites in sun-synchronous orbit.")
    cb.finish(fig, "02_launches", title, sub, "FAA; SpaceX; " + SRC)
    write_csv("02_launches", ["scenario", "mass_case", "launches_per_year", "mass_to_orbit_Mt_per_year", "label"], [r + (MLAB[r[1]],) for r in rows])
    cb.write_meta("02_launches", title, "Launches per year, 2046-2055 average.", "FAA; SpaceX; Carbon Brief analysis",
                  "Assumes 65 tonnes delivered per launch, with all satellites in sun-synchronous orbit.")


# ------------------------------------------------------------------ 3. lifecycle
def fig_lifecycle(Lr):
    fig, ax = cb.new_fig(top=0.78, left=0.27)
    sp = Lr["space"]; gr = Lr["ground"]
    three = [sp[k]["total"] for k in (LC.TARGET, LC.HEADLINE, LC.PEAK)]
    orb = dict(p50=sp[LC.HEADLINE]["total"]["p50"], p5=min(t["p5"] for t in three), p95=max(t["p95"] for t in three))   # range spans the three mass readings
    items = [("Gas, on-site turbines\nand engines", gr["Gas, on-site turbines and engines"], None),
             ("Gas, combined cycle", gr["Gas, combined cycle"], None),
             ("Solar and storage,\n10% gas backup", Lr["checks"]["ground_solar_firmed"][LC.BACKUP], None),
             ("Low-carbon grid,\nas in France today", gr["Low-carbon grid"], None),
             ("Orbital data center", orb, sp[LC.HEADLINE]["parts"]),
             ("Nuclear", gr["Nuclear"], None)]
    items = items[:2] + sorted(items[2:], key=lambda it: -it[1]["p50"])
    y = np.arange(len(items))[::-1]; rows = []
    for yi, (lab, t, parts) in zip(y, items):
        if parts is None:
            ax.barh(yi, t["p50"], color=GREY, height=0.6)
        else:
            groups = [("Launch", sum(v for k, v in parts.items() if k.startswith("launch")), RED),
                      ("Spacecraft manufacturing", sum(v for k, v in parts.items() if k.startswith("mfg")), DARK_BLUE),
                      ("Computing hardware", parts["it"], LIGHT_BLUE)]
            tot = sum(g[1] for g in groups); left = 0.0
            for name, v, c in groups:
                w = v / tot * t["p50"]; ax.barh(yi, w, left=left, color=c, height=0.6); left += w
        ax.plot([t["p5"], t["p95"]], [yi, yi], color=INK, lw=1.6); ax.plot([t["p5"], t["p5"]], [yi - .12, yi + .12], color=INK, lw=1.6); ax.plot([t["p95"], t["p95"]], [yi - .12, yi + .12], color=INK, lw=1.6)
        ax.text(t["p95"] + 14, yi, f"{int(t['p50'] + 0.5)}", va="center", fontsize=12, color=INK, fontweight="bold")
        if parts is None: pr = (t["p50"], 0, 0, 0)
        else: pr = (0,) + tuple(round(g[1] / tot * t["p50"], 1) for g in groups)
        rows.append((lab.replace("\n", " "), t["p50"], t["p5"], t["p95"]) + pr)
    ax.set_yticks(y); ax.set_yticklabels([i[0] for i in items], fontsize=11.5); ax.grid(axis="y", visible=False); ax.grid(axis="x", visible=True)
    ax.set_xlabel("Lifecycle greenhouse gas emissions, gCO2e per kWh of computing load"); ax.set_xlim(0, 1200)
    ax.legend(handles=[Patch(color=RED, label="Launch"), Patch(color=DARK_BLUE, label="Spacecraft manufacturing"), Patch(color=LIGHT_BLUE, label="Computing hardware"), Patch(color=GREY, label="Ground options (total)")],
              loc="lower right", fontsize=11)
    g = gr["Gas, combined cycle"]["p50"]; low = [t["p50"] for lab, t, parts in items[2:] if parts is None]
    assert g / orb["p95"] > 3 and min(low) < orb["p50"] < max(low)      # far below gas, within the range of the low-carbon options
    title = "Orbital data centers emit far less than gas-powered ones"
    sub = (f"Lifecycle greenhouse gas emissions per kilowatt-hour of computing (gCO2e/kWh), greenhouse gases only. Bars show medians and lines the "
           f"5-95% range. The orbital bar uses SpaceX's current design mass ({MK['company_design']}) and its range also spans the company's {MK['company_target']} target and a {MK['company_peak']} reading. "
           f"Hardware built in {P.LCA_YEAR}. Orbital results use a five-year satellite life (range 3-8 years) and exclude soot, reentry and ozone effects.")
    cb.finish(fig, "03_lifecycle", title, sub, SRC + "; NREL; FAA; Ember; published lifecycle studies")
    write_csv("03_lifecycle", ["option", "median", "p5", "p95", "ground", "launch", "manufacturing", "computing"], rows)
    cb.write_meta("03_lifecycle", title, f"Lifecycle greenhouse gas emissions, gCO2e per kWh of IT load, for hardware built in {P.LCA_YEAR}. Medians and 5-95% ranges. The orbital range spans satellite masses of {MK['company_target'].replace('kg/kW', '')}-{MK['company_peak']}.", "Carbon Brief analysis; NREL; FAA; Ember",
                  "The backup case meets a constant load with 10% of electricity from gas. The low-carbon grid uses the 2025 carbon intensity of electricity in France, with a range from Norway to Finland. Emissions use 100-year global warming potentials. Ground options include a power usage effectiveness of 1.2 (1.1-1.4).")


# ------------------------------------------------------------------ 4. emissions
def fig_emissions(T):
    fig, ax = cb.new_fig(top=0.78)
    yrs = T["emission_years"]; E = T["emissions"]; rows = {}
    ser = [("ground_gas", "Ground, all gas", GREY, "-"), ("ground_mix", "Ground, decarbonizing mix", ORANGE, "-"),
           ("ground_grid", "Ground, low-carbon grid", LIGHT_BLUE, "-"), ("orbit_ghg", "Orbit", RED, "-")]
    for k, lab, c, ls in ser:
        y = np.array(E[k]["co2_gt"]) + np.array(E[k]["ch4_mt"]) * 29.8 / 1e3
        ax.plot(yrs, y, color=c, lw=2.8, ls=ls); rows[lab] = y
        nudge = {"ground_mix": 0.05, "ground_grid": -0.06}.get(k, 0.0)          # keeps the three lower labels apart
        ax.text(2100.6, y[-1] + nudge, lab, color=c, fontsize=12, va="center", fontweight="bold")
    ax.set_xlim(2030, 2100); ax.set_ylim(0, None); ax.set_ylabel("Greenhouse gas emissions, GtCO2e per year")
    fig.axes[0].set_position([0.08, 0.15, 0.66, 0.63])
    cum = {k: E[k]["cum_co2_gt_2100"][1] for k, *_ in ser}
    title = f"A 500GW orbital fleet would emit around {round(rows['Orbit'][yrs.index(2050)] * 1000, -1):,.0f}MtCO2e a year"
    sub = (f"Annual greenhouse gas emissions (GtCO2e) from launching and replacing a 500GW orbital fleet at SpaceX's current design mass, against "
           f"serving the same computing on the ground. Cumulative CO2 to 2100: orbit {cum['orbit_ghg']:.0f}Gt, low-carbon grid {cum['ground_grid']:.0f}Gt, "
           f"mix {cum['ground_mix']:.0f}Gt, gas {cum['ground_gas']:.0f}Gt.")
    cb.finish(fig, "04_emissions", title, sub, SRC)
    write_csv("04_emissions", ["year"] + list(rows), [[y] + [round(float(rows[k][i]), 4) for k in rows] for i, y in enumerate(yrs)])
    cb.write_meta("04_emissions", title, "Greenhouse gas emissions, GtCO2e per year, medians, 2030-2100.", "Carbon Brief analysis",
                  "The decarbonizing mix assumes gas supplies 60% of ground data center power in 2030, falling to 10% by 2060, with the rest from solar and storage. The low-carbon grid uses the 2025 carbon intensity of electricity in France. Methane converted at a 100-year global warming potential of 29.8.")


# ------------------------------------------------------------------ 5. particle forcing
def fig_particles(A):
    fig, ax = cb.new_fig(top=0.78)
    yrs = np.array(A["years"]); rows = [list(yrs)]; hdr = ["year"]
    def series(key, k):
        a = np.array(A["runs"][key]["series"][k]); return dict(p5=a[:, 0], p50=a[:, 1], p95=a[:, 2])
    for morph, col, lab in (("compact", DARK_BLUE, "If particles are compact"), ("open", ORANGE, "If particles are open aggregates")):
        v = series(f"{HEAD}|{MASS}|continue", "scat_lw_" + morph); band(ax, yrs, v, col, lab)
        s = series(f"{HEAD}|{MASS}|stop", "scat_lw_" + morph); ax.plot(yrs, s["p50"], color=col, lw=2, ls=(0, (4, 2)))
        for nm, d in ((f"{morph}_p5", v["p5"]), (f"{morph}_median", v["p50"]), (f"{morph}_p95", v["p95"]), (f"{morph}_median_stop_2060", s["p50"])):
            hdr.append(nm); rows.append([round(float(x), 4) for x in d])
    ax.axhline(0, color=INK, lw=1); ax.set_xlim(2030, 2100); ax.set_ylabel("Radiative forcing, W/m2")
    ax.legend(handles=[Line2D([], [], color=DARK_BLUE, lw=2.6, label="Compact particles"), Line2D([], [], color=ORANGE, lw=2.6, label="Open aggregates"),
                       Line2D([], [], color=MUTED, lw=2, ls=(0, (4, 2)), label="Launches stop in 2060")],
              loc="lower left", bbox_to_anchor=(0, 1.0), ncol=3, fontsize=10.5, borderaxespad=0.3, handlelength=2)
    i = list(yrs).index(2050); c = series(f"{HEAD}|{MASS}|continue", "scat_lw_compact"); o = series(f"{HEAD}|{MASS}|continue", "scat_lw_open")
    assert c["p50"][i] < 0 < o["p50"][i]
    title = "Satellite reentry particles could cool or warm the planet"
    sub = (f"Radiative forcing (W/m2) from particles left by reentering satellites in the 100GW-a-year case, scattering plus infrared. Lines are "
           f"medians and shading the 5-95% range. In 2050: {c['p50'][i]:+.2f}W/m2 if compact, {o['p50'][i]:+.2f}W/m2 if open aggregates.")
    cb.finish(fig, "05_particle_forcing", title, sub, SRC + "; Maloney et al. (2025); Vattioni et al. (2025)")
    write_csv("05_particle_forcing", hdr, list(zip(*rows)))
    cb.write_meta("05_particle_forcing", title, "Radiative forcing from reentry particles, W/m2, 2030-2100.", "Carbon Brief analysis; Maloney et al. (2025); Vattioni et al. (2025)",
                  "Forcing is scaled from studies of injecting 1-16Mt of alumina a year for geoengineering; the debris here enters higher, at different sizes, and would need about as much sulfuric acid as the stratosphere receives each year, a regime no model has simulated. Sunlight absorbed by the particles is not included.")


# ------------------------------------------------------------------ 6. ozone channels
def fig_ozone(A):
    fig, ax = cb.new_fig(top=0.78, left=0.30)
    i = A["years"].index(2050)
    ch = [("oz_soot_clean", "Launch soot,\nclean-engine case"), ("oz_soot_proxy", "Launch soot,\nhigher-soot case"), ("oz_surface_open", "Open particles, if bare:\ncentral chemistry"),
          ("oz_surface_open_lab", "Open particles, if bare:\nlab reaction rate"), ("oz_bromine", "Bromine from\nelectronics"), ("oz_nox", "Nitrogen oxides\nfrom reentry"),
          ("oz_total_acid_mid_clean_compact", "All effects, clean engines,\ncompact particles"), ("oz_total_acid_mid_clean", "All effects, clean engines,\nopen particles"),
          ("oz_total_acid_mid_proxy", "All effects, higher soot,\nopen particles")]
    y = np.arange(len(ch))[::-1].astype(float); y[-3:] -= 0.25; rows = []; tot = {}
    for scen, col, dy, ms in ((HEAD, RED, 0.0, 9),):
        for yi, (k, lab) in zip(y, ch):
            p5, p50, p95 = A["runs"][f"{scen}|{MASS}|continue"]["series"][k][i]
            big = k == "oz_total_acid_mid_clean"
            if big: tot[scen] = (-p95, -p50, -p5)
            if k == "oz_total_acid_mid_clean_compact": tot["compact"] = (-p95, -p50, -p5)
            ax.plot([-p95, -p5], [yi + dy, yi + dy], color=col, lw=9 if big else 5, alpha=0.35, solid_capstyle="round"); ax.plot(-p50, yi + dy, "o", color=col, ms=ms + (2 if big else 0))
            rows.append((LAB[scen], lab.replace("\n", " "), round(-p50, 2), round(-p95, 2), round(-p5, 2)))
    for v, t in ((2, "Depletion\nremaining today"), (5, "Peak depletion,\nearly 1990s")):
        ax.axvline(v, color=INK, lw=1.2, ls=(0, (4, 3))); ax.text(v + 0.12, y[0] + 0.62, t, fontsize=10.5, color=MUTED, va="bottom", linespacing=1.1)
    ax.set_xscale("symlog", linthresh=1, linscale=0.6); ax.set_xlim(0, 50); ax.set_xticks([0, 0.5, 1, 2, 5, 10, 20, 40]); ax.set_xticklabels(["0", "0.5", "1", "2", "5", "10", "20", "40"])
    ax.set_yticks(y); ax.set_yticklabels([c[1] for c in ch], fontsize=11.5); ax.grid(axis="y", visible=False); ax.grid(axis="x", visible=True); ax.set_ylim(-0.95, len(ch) - 0.1)
    ax.axhline(2.4, color=INK, lw=0.8)
    ax.set_xlabel("Loss of global ozone column in 2050, %")
    lo, hi = tot["compact"][0], tot[HEAD][2]            # lowest to highest across the two particle shapes
    title = f"Ozone losses could range from {lo:.0f}% to {hi:.0f}% with clean engines"
    sub = ("Loss of the global ozone column in 2050 (%), by separate effect and combined, in the 100GW-a-year case. Dots are medians and bars the 5-95% range. "
           "In the combined bars, the share of bare surface depends on the acid available to coat the particles. Dashed lines show depletion today and at its early-1990s peak (WMO, 2026).")
    cb.finish(fig, "06_ozone", title, sub, SRC + "; Maloney et al; Tsigaridis et al; Vattioni et al; WMO")
    write_csv("06_ozone", ["scenario", "effect", "median_loss_pct", "p5_loss_pct", "p95_loss_pct"], rows)
    cb.write_meta("06_ozone", title, "Loss of global ozone column in 2050, percent, by effect and combined. Medians and 5-95% ranges.", "Carbon Brief analysis; Maloney et al. (2022); Tsigaridis et al. (2024); Vattioni et al. (2025); WMO (2026)",
                  "WMO benchmarks are near-global (60S-60N) relative to 1964-1980. Surface-chemistry results apply only if particles are bare, and lie beyond any published simulation; the coated case in the combined bar is a judgment (0.5-5% in the larger case), not a calculation. The combined bar treats effects as independent fractional losses; no model has simulated them together, and the two bare-surface chemistries are weighted equally, and the bare share is set by the acid film the stratospheric sulfur supply could provide. Heating by reentry particles is not shown as its sign is uncertain.")


# ------------------------------------------------------------------ 7. soot curve
def fig_soot(A):
    """Ozone loss against soot per kg of propellant, up to the value implied by Marais and Barker (2026)."""
    fig, ax = cb.new_fig(top=0.78)
    run = A["runs"][f"{HEAD}|{MASS}|continue"]; u = run["soot_gg_per_unit_ei_2050"]; sim = 100.0 / u      # sim: g/kg at the largest published simulation, 100 Gg a year
    end = round(P.MARAIS_BARKER_SOOT_G_PER_KG, 1)
    ei = np.unique(np.append(np.linspace(0, end, 251), sim)); E = ei * u; ok = ei <= sim; far = ei >= sim
    fit = lambda E, a, b: a * E ** b / 300 * 100
    lo, hi = fit(E, 0.36, 0.81), fit(E, 0.61, 0.76); mid = 0.5 * (lo + hi)
    hdr = ["soot_index_g_per_kg", f"{HEAD}_loss_pct_low_fit", f"{HEAD}_loss_pct_high_fit", f"{HEAD}_soot_Gg_per_year"]
    rows = [list(np.round(ei, 4)), list(np.round(lo, 3)), list(np.round(hi, 3)), list(np.round(E, 2))]
    ax.axvspan(0.02, 0.6, color=GRID, alpha=0.6, lw=0, zorder=0)
    ax.fill_between(ei[ok], lo[ok], hi[ok], color=RED, alpha=0.30, lw=0); ax.fill_between(ei[far], lo[far], hi[far], color=RED, alpha=0.12, lw=0)
    ax.plot(ei[ok], mid[ok], color=RED, lw=2.4); ax.plot(ei[far], mid[far], color=RED, lw=2.4, ls=(0, (4, 2)))
    ax.text(0.31, 9.8, "Clean-engine range", fontsize=10.5, color=MUTED, ha="center", va="top")
    ax.axvline(0.6, color=MUTED, lw=1, ls=":"); ax.text(0.63, 9.8, "Model with\nfilm cooling", fontsize=10.5, color=MUTED, va="top", linespacing=1.05)
    ax.axvline(end, color=MUTED, lw=1, ls=":"); ax.text(end - 0.03, 9.8, "Marais & Barker\npreprint", fontsize=10.5, color=MUTED, ha="right", va="top", linespacing=1.05)
    for v, x, ha, t in ((2, 2.47, "right", "Depletion remaining today"), (5, 0.03, "left", "Early-1990s peak")):
        ax.axhline(v, color=INK, lw=1.1, ls=(0, (4, 3))); ax.text(x, v + 0.08, t, fontsize=10.5, color=MUTED, ha=ha, va="bottom")
    ax.set_xlim(0, 2.55); ax.set_ylim(0, 10); ax.set_xticks(np.arange(0, 2.6, 0.5)); ax.set_xticklabels([f"{v:.1f}" if v else "0" for v in np.arange(0, 2.6, 0.5)])
    ax.set_xlabel("Soot produced by methane rocket engines, grams per kg of propellant (unmeasured)"); ax.set_ylabel("Loss of global ozone column, %")
    be = run["breakeven_ei_2050"]
    title = "Ozone loss from launches depends on rocket soot emissions"
    sub = (f"Ozone loss from launch soot in 2050 (%) against the soot produced per kilogram of propellant, using two published model fits (shaded "
           f"range). In the 100GW-a-year case, soot alone removes 1% of global ozone at {be['1pct']:.1f}g/kg and 5% at {be['5pct']:.1f}g/kg. Lighter "
           f"shading, above {sim:.1f}g/kg, marks more soot than published studies have simulated.")
    cb.finish(fig, "07_soot_curve", title, sub, SRC + "; Maloney et al; Tsigaridis et al; Callsen et al; Marais and Barker; WMO")
    write_csv("07_soot_curve", hdr, list(zip(*rows)))
    cb.write_meta("07_soot_curve", title, "Loss of global ozone column in 2050, percent, by grams of soot per kg of propellant.",
                  "Carbon Brief analysis; Maloney et al. (2022); Tsigaridis et al. (2024); Callsen et al. (2026); Marais and Barker (2026); WMO (2026)",
                  f"Lighter shading, above {sim:.1f}g/kg, marks launch soot of more than 100,000 tonnes a year, the largest amount in the published simulations used. An engine analysis prepared for SpaceX predicts no soot; no measurement exists. A chemistry-only model (Ma, 2025) finds a small ozone increase from methane-rocket soot.")


# ------------------------------------------------------------------ 8-10. temperature
def fig_temp_net(T):
    fig, ax = cb.new_fig(top=0.78)
    x = T["years"]; Dl = T["delta"]; hdr = ["year"]; rows = [x]
    ser = [("ground_gas", "Ground, all gas", GREY, "-"), ("ground_mix", "Ground, decarbonizing mix", ORANGE, "-"), ("ground_grid", "Ground, low-carbon grid", LIGHT_BLUE, "-"),
           ("orbit_all_clean_open", "Orbit, if reentry particles are open aggregates", RED, "-"), ("orbit_all_clean_compact", "Orbit, if reentry particles are compact", DARK_BLUE, "-")]
    for k, lab, c, ls in ser:
        if k in ("orbit_all_clean_open", "orbit_all_clean_compact"): ax.fill_between(x, Dl[k]["p5"], Dl[k]["p95"], color=c, alpha=0.10, lw=0)
        ax.plot(x, Dl[k]["p50"], color=c, lw=2.5, ls=ls, label=lab)
        for p in ("p5", "p50", "p95"): hdr.append(f"{k}_{p}"); rows.append(Dl[k][p])
    ax.axhline(0, color=INK, lw=1); ax.set_xlim(2030, 2100); ax.set_ylabel("Change in global temperature, °C")
    ax.legend(loc="lower left", fontsize=10.5, ncol=1)
    i = x.index(2100); lo, hi = sorted(Dl[k]["p50"][i] for k in ("orbit_all_clean_open", "orbit_all_clean_compact"))
    title = f"Net temperature effect in 2100 ranges from {lo:+.2f}°C to {hi:+.2f}°C"
    sub = (f"Change in global average surface temperature (°C) against a world with no such data centers, with all effects combined and clean engines, for "
           f"two assumptions about reentry particles (medians; shading 5-95%). Ground options serving the same computing shown for comparison.")
    cb.finish(fig, "09_temperature_net", title, sub, SRC + " using the FaIR climate model")
    write_csv("09_temperature_net", hdr, list(zip(*rows)))
    cb.write_meta("09_temperature_net", title, "Change in global mean surface temperature, °C, all effects combined, 2030-2100. Medians and 5-95% ranges, assuming clean engines.", "Carbon Brief analysis using FaIR",
                  "Cooling from reentry particles is an unintended side effect that comes with ozone loss and stratospheric heating, and fades over a few decades if launches stop.")


def fig_temp_stop(T):
    fig, ax = cb.new_fig(top=0.78)
    x = T["years"]; Dl = T["delta"]; hdr = ["year"]; rows = [x]
    for k, lab, c, ls in (("orbit_all_clean_compact", "Launches continue", DARK_BLUE, "-"), ("orbit_all_clean_compact_stop", "Launches stop in 2060", DARK_BLUE, (0, (4, 2))),
                          ("orbit_ghg", "Greenhouse gases only, launches continue", RED, "-"), ("orbit_ghg_stop", "Greenhouse gases only, launches stop", RED, (0, (4, 2)))):
        if k == "orbit_all_clean_compact_stop": ax.fill_between(x, Dl[k]["p5"], Dl[k]["p95"], color=c, alpha=0.12, lw=0)
        ax.plot(x, Dl[k]["p50"], color=c, lw=2.6, ls=ls, label=lab)
        for p in ("p5", "p50", "p95"): hdr.append(f"{k}_{p}"); rows.append(Dl[k][p])
    ax.axhline(0, color=INK, lw=1); ax.axvline(2060, color=MUTED, lw=1, ls=":"); ax.set_xlim(2030, 2100); ax.set_ylabel("Change in global temperature, °C")
    ax.legend(loc="lower left", fontsize=11)
    i60, i75, i00 = x.index(2060), x.index(2075), x.index(2100); s = Dl["orbit_all_clean_compact_stop"]["p50"]; g = Dl["orbit_ghg_stop"]["p50"]
    assert s[i75] / s[i60] < 0.5
    title = "If launches stop, most of the cooling disappears within 15 years"
    sub = (f"Change in global average surface temperature (°C) in the 100GW-a-year case with compact particles and clean engines, if launches continue "
           f"or stop in 2060. After a stop the combined effect goes from {s[i60]:+.2f}°C in 2060 to {s[i75]:+.2f}°C in 2075 and {s[i00]:+.2f}°C in 2100; greenhouse gas warming alone is {g[i00]:+.3f}°C in 2100.")
    cb.finish(fig, "10_temperature_stop", title, sub, SRC + " using the FaIR climate model")
    write_csv("10_temperature_stop", hdr, list(zip(*rows)))
    cb.write_meta("10_temperature_stop", title, "Change in global mean surface temperature, °C, with and without a stop to launches in 2060. Compact particles and clean engines.", "Carbon Brief analysis using FaIR",
                  "Shading shows the 5-95% range for the stop case.")


if __name__ == "__main__":
    S = scen_rows(); Lr = json.load(open(D / "lca_results.json")); A = json.load(open(D / "atmos_results.json")); T = tjson(HEAD, MASS)
    fig_scale(S); fig_launches(S); fig_lifecycle(Lr); fig_emissions(T); fig_particles(A); fig_ozone(A); fig_soot(A)
    fig_temp_net(T); fig_temp_stop(T)
    META["_refs"] = dict(dc_2024_gw=GLOBAL_DC_GW_2024, dc_2030_gw=GLOBAL_DC_GW_2030)
    json.dump(META, open(cb.CHARTS / "meta.json", "w"), indent=1)
    print("charts written to", cb.CHARTS)
