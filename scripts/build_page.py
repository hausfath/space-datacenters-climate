"""Fill the methodology template with computed results; write METHODS.md and docs/index.html.

    python scripts/build_page.py
Every result quoted in METHODS.md and on the page comes from data/*.json through the values below.
"""
import html, json, os, re, sys
from decimal import Decimal, ROUND_HALF_UP
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import params as P, lca as L, scenario as S

load = lambda f: json.load(open(os.path.join(ROOT, "data", f)))
LCA, SENS, A, HO = load("lca_results.json"), load("lca_sensitivities.json"), load("atmos_results.json"), load("holdouts.json")
T = load(f"temperature_100GW_per_year_{P.CENTRAL_MASS_CASE}.json")
DC_GW = (100.0, 225.0)          # installed data center capacity in 2024 and in 2030 (base case): IEA, Energy and AI (2025)
RUN = A["runs"][f"100GW_per_year|{P.CENTRAL_MASS_CASE}|continue"]; FIFTH = A["runs"][f"100GW_per_year|{P.CENTRAL_MASS_CASE}|continue|reentry_fifth"]
I50 = A["years"].index(2050)


def r(x, nd=0, sign=False):
    v = Decimal(str(x)).quantize(Decimal(1).scaleb(-nd), ROUND_HALF_UP)
    if v == 0: v = abs(v)
    return (("+" if sign and v > 0 else "") + f"{v:,}").replace("-", "\u2212")


def rng(lo, mid, hi, nd=0, sign=False):
    sep = " to " if sign or lo < 0 else "-"
    return r(mid, nd, sign), r(lo, nd, sign) + sep + r(hi, nd, sign)


def table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(x) + " |" for x in rows])


# ---------------------------------------------------------------- lifecycle
sp, gr, firm = LCA["space"], LCA["ground"], LCA["checks"]["ground_solar_firmed"]
d3 = lambda t: rng(t["p5"], t["p50"], t["p95"])
rows = [("Gas, on-site turbines and engines",) + d3(gr["Gas, on-site turbines and engines"]), ("Gas, combined cycle",) + d3(gr["Gas, combined cycle"]),
        ("Solar and batteries, 10% gas backup",) + d3(firm["solar, 90% clean, gas backup"]),
        ("Wind, solar and batteries, 10% gas backup",) + d3(firm["wind and solar, 90% clean, gas backup"]),
        ("**Orbit, SpaceX's current design mass (13.3kg/kW)**",) + d3(sp[L.HEADLINE]["total"]),
        ("Orbit, prospectus target (10kg/kW)",) + d3(sp[L.TARGET]["total"]), ("Orbit, design read at peak power (19kg/kW)",) + d3(sp[L.PEAK]["total"]),
        ("Low-carbon grid, as in France today",) + d3(gr["Low-carbon grid"]), ("Nuclear",) + d3(gr["Nuclear"])]
V = dict(lca_year=str(P.LCA_YEAR), table_lifecycle=table(("Option", "Median", "5-95% range"), rows))
parts = sp[L.HEADLINE]["parts"]
V["part_launch"] = r(sum(v for k, v in parts.items() if k.startswith("launch"))); V["part_mfg"] = r(sum(v for k, v in parts.items() if k.startswith("mfg"))); V["part_it"] = r(parts["it"])
V["p_backup"] = r(100 * firm["solar, 90% clean, gas backup"]["p_orbit_below"]); V["p_wind"] = r(100 * firm["wind and solar, 90% clean, gas backup"]["p_orbit_below"])
V["p_grid"] = r(100 * sp[L.HEADLINE]["p_below"]["Low-carbon grid"])
NAMES = [("headline", "**Central case**"), ("satellites last 3 years", "Satellites last 3 years (5 in the central case, 3-8 sampled)"), ("satellites last 8 years", "Satellites last 8 years"),
         ("satellites at the 4,000 kg cap", "Satellites at the 4,000kg limit (23kg/kW)"),
         ("half in 30-degree shells, 4,000 kg satellite cap", "Half the fleet in 30-degree orbits, satellites at the 4,000kg limit"),
         ("half in 30-degree shells, with eclipse penalty", "Half the fleet in 30-degree orbits, 15-25kg/kW heavier"),
         ("100 t delivered per launch (SpaceX design claim)", "100 tonnes delivered per launch"),
         ("upgraded 6,750 t vehicle, same payload", "Larger version of Starship (6,750 tonnes of propellant), same payload"),
         ("zero-carbon electricity for oxygen and all-electric liquefaction", "Launch propellant made with clean power"),
         ("plus all manufacturing emissions halved (satellite, rocket, computing)", "As above, and all manufacturing emissions halved"),
         ("solar in 2050 at 300 kgCO2e/kW", "Solar panels at 300kgCO2e per kW in 2050 (500 in the central case)"), ("solar in 2050 at 200 kgCO2e/kW", "Solar panels at 200kgCO2e per kW in 2050"),
         ("orbital panels counted as modules only", "Orbital panels counted as modules only, without ground mounting and other equipment"),
         ("array rated in space sunlight", "210kW array taken as a rating in space sunlight (22% above ground test conditions, our estimate)"),
         ("batteries at today's footprint", "Batteries at today's footprint"), ("hardware built in 2040", "Hardware built in 2040"), ("hardware built in 2050", "Hardware built in 2050")]
V["table_sens"] = table(("Change", "Median", "5-95% range"), [(lab,) + rng(*SENS[k]) for k, lab in NAMES])
V["pv_2045"] = r(round(LCA["checks"]["pv_kgco2e_per_kw"][str(P.LCA_YEAR)]["p50"], -1))
sc = S.run("100GW_per_year", P.MASS_CASES_KG_PER_KW[P.CENTRAL_MASS_CASE]); i = list(sc["year"]).index(2050)
V["mass_mt"], V["launches"] = r(sc["mass_launched_mt"][i], 1), r(round(float(sc["launches"][i]), -2))
V["ecl_500"], V["ecl_1002"] = r(L.eclipse_minutes(500)), r(L.eclipse_minutes(1002))
# ---------------------------------------------------------------- atmosphere
loss = lambda run, k, nd=1: rng(-run["series"][k][I50][2], -run["series"][k][I50][1], -run["series"][k][I50][0], nd)
rows = [("Launch soot, clean engines",) + loss(RUN, "oz_soot_clean"), ("Launch soot, higher soot",) + loss(RUN, "oz_soot_proxy"),
        ("Open particles if bare, central chemistry",) + loss(RUN, "oz_surface_open"), ("Open particles if bare, laboratory rate",) + loss(RUN, "oz_surface_open_lab"),
        ("Bromine from electronics",) + loss(RUN, "oz_bromine"), ("Nitrogen oxides from reentry",) + loss(RUN, "oz_nox"),
        ("**Combined, clean engines, compact particles**",) + loss(RUN, "oz_total_acid_mid_clean_compact"), ("**Combined, clean engines, open particles**",) + loss(RUN, "oz_total_acid_mid_clean"),
        ("**Combined, higher soot, open particles**",) + loss(RUN, "oz_total_acid_mid_proxy"),
        ("Combined, clean engines, open particles, a fifth of satellites reenter",) + loss(FIFTH, "oz_total_acid_mid_clean")]
V["table_ozone"] = table(("Effect", "Median", "5-95% range"), rows)
V["beyond_proxy"] = r(100 * RUN["share_soot_beyond_fit_2050"]["proxy"]); V["anchor_x"] = r(round(RUN["reentry_particles_x_anchor_2050"], -1)); V["area_ratio"] = r(RUN["series"]["area_ratio"][I50][1])
f3 = lambda run, k: rng(*run["series"][k][I50], 2, True)
V["table_forcing"] = table(("Radiative forcing from reentry particles in 2050, W/m2", "Median", "5-95% range"),
                           [("Compact particles",) + f3(RUN, "scat_lw_compact"), ("Open aggregates",) + f3(RUN, "scat_lw_open"),
                            ("Compact particles, a fifth of satellites reenter",) + f3(FIFTH, "scat_lw_compact"), ("Open aggregates, a fifth of satellites reenter",) + f3(FIFTH, "scat_lw_open")])
be = RUN["breakeven_ei_2050"]; V["be1"], V["be2"], V["be5"] = r(be["1pct"], 1), r(be["2pct"], 1), r(be["5pct"], 1)
w = RUN["higher_soot_to_7p5_2050"]; V["wide_soot"], V["wide_total"] = ("{1}% ({0}-{2}%)".format(*(r(-x, 1) for x in w[k][::-1])) for k in ("oz_soot", "oz_total_acid_mid"))
V["soot_end"] = r(100.0 / RUN["soot_gg_per_unit_ei_2050"], 1)          # g/kg at which launch soot reaches 100 Gg a year
V["D"] = "{} ({})".format(*rng(*RUN["series"]["D"][I50], 1))
# ---------------------------------------------------------------- temperature
j = T["years"].index(2100)
def temp(k, nd=3): v = T["delta"][k]; return rng(v["p5"][j], v["p50"][j], v["p95"][j], nd, True)
rows = [("Orbit, greenhouse gases only",) + temp("orbit_ghg"), ("**Orbit, all effects, clean engines, compact particles**",) + temp("orbit_all_clean_compact", 2), ("**Orbit, all effects, clean engines, open particles**",) + temp("orbit_all_clean_open", 2),
        ("Orbit, all effects, higher soot, compact particles",) + temp("orbit_all_proxy_compact", 2), ("Orbit, all effects, higher soot, open particles",) + temp("orbit_all_proxy_open", 2),
        ("Orbit, all effects, clean engines, compact particles, a fifth of satellites reenter",) + temp("orbit_all_clean_compact_reentry_fifth", 2),
        ("Orbit, all effects, clean engines, compact particles, launches stop in 2060",) + temp("orbit_all_clean_compact_stop", 2),
        ("Ground, all gas",) + temp("ground_gas"), ("Ground, decarbonizing mix",) + temp("ground_mix"), ("Ground, solar and batteries with 10% gas backup",) + temp("ground_backup"), ("Ground, low-carbon grid",) + temp("ground_grid")]
V["table_temp"] = table(("Change in global average surface temperature in 2100 against a world without these data centers, \u00b0C", "Median", "5-95% range"), rows)
V["n_fair"] = str(T["n"]); wv = RUN["water_vapour_2050"]["ppmv"]; V["wv_ppm"] = rng(wv[0], wv[1], wv[2], 2)[1]; V["wv_t"] = temp("water_vapour", 2)[1].replace("+", "")
s = HO["soot"]["fit_low_two"]; V["ho_pred"], V["ho_pub"], V["ho_err"] = r(s["predicted_100"]), r(s["published_100"]), r(s["error_pct"])
lf = HO["surface_like_for_like"]; V["ho_s1"] = "-".join(r(x, 1) for x in lf[0]["predicted_pct"]); V["ho_s2"] = "{}-{}".format(r(min(x["predicted_pct"][0] for x in lf[1:]), 1), r(max(x["predicted_pct"][1] for x in lf[1:]), 1))


# ---------------------------------------------------------------- figures quoted in the article
import csv
ser = RUN["series"]; m50 = T["years"].index(2050); yi = A["years"].index; near = lambda x, n: r(round(float(x), n))
STOP = A["runs"][f"100GW_per_year|{P.CENTRAL_MASS_CASE}|stop"]["series"]
V["day"], V["mins"] = r(float(sc["launches"][i]) / 365.25), r(365.25 * 1440 / float(sc["launches"][i]))
V["ch4_mt"] = r(float(sc["launches"][i]) * P.CH4_T / 1e6)
V["n_sats"], V["fleet_x"], V["fleet_x30"] = r(500.0 / P.AI1_KW_AVG, 1), r(500 / DC_GW[0]), r(500 / DC_GW[1], 1)
V["dc24"], V["dc30"] = r(DC_GW[0]), r(DC_GW[1])
pvg, orb = P.PV_GROUND_KWH_PER_KW / 30.0, L.H / P.ARRAY_RATIO[1]
V["pv_ground"], V["pv_orbit"], V["pv_x"], V["pv_x_low"] = near(pvg, -1), near(orb, -2), r(orb / pvg, 1), r(0.85 * orb / pvg, 1)
V["ecl_days_500"], V["ecl_days_1002"] = near(L.eclipse_days(500), -1), near(L.eclipse_days(1002), -1)
k50 = T["emission_years"].index(2050); em = {k: 1e3 * v["co2_gt"][k50] + 29.8 * v["ch4_mt"][k50] for k, v in T["emissions"].items()}
for k, n in (("orbit_ghg", "em_orbit"), ("ground_gas", "em_gas"), ("ground_mix", "em_mix"), ("ground_backup", "em_backup"), ("ground_grid", "em_grid")): V[n] = near(em[k], -1)
V["em_ratio"] = r(em["ground_gas"] / em["orbit_ghg"], 1)
comp = {(x["kind"], x["item"]): x for x in csv.DictReader(open(os.path.join(ROOT, "aerosol", "data", "composition.csv")))}
debris_t = float(sc["sat_reentry_mt"][i]) * 1e6
al = [debris_t * float(comp[("product_kg_per_kg_reentering", "Al2O3")][q]) * 2 * 26.98 / 101.96 for q in ("low", "central", "high")]      # t Al vaporized and oxidized a year
V["al_t"] = near(al[1], -4); V["al_x"], V["al_x_lo"], V["al_x_hi"] = (near(x / 20.0, -3) for x in (al[1], al[0], al[2]))
V["met_lo"], V["met_hi"] = near(debris_t / 20000, -1), near(debris_t / 3000, -1)
V["shape_x"] = r(ser["area_ratio"][I50][1] / ser["area_ratio_compact"][I50][1])
V["soot_hi"] = "{}-{}%".format(*(r(float(x)) for x in list(csv.reader(open(os.path.join(ROOT, "charts", "07_soot_curve.csv"))))[-1][1:3]))
V["soot_60"], V["soot_65"], V["soot_70"] = r(-ser["oz_soot_proxy"][yi(2060)][1], 1), r(-STOP["oz_soot_proxy"][yi(2065)][1], 1), r(-STOP["oz_soot_proxy"][yi(2070)][1], 1)
V["launch_x"] = r(float(sc["launches"][i]) / 10000, 1)
t50 = T["delta"]["particles_compact"]["p50"]; V["cool50"], V["cool2100"] = r(-t50[m50], 2), r(-t50[j], 2); V["cool_x"] = r(-t50[j] / T["delta"]["orbit_ghg"]["p50"][j])
V["wv_mt"] = r(RUN["water_vapour_2050"]["emis"][1]); V["wv_years"] = r(146 / RUN["water_vapour_2050"]["emis"][1])


# ---------------------------------------------------------------- render
def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", lambda m: f'<img src="{m[2]}" alt="{ALT.get(m[2], m[1])}" loading="lazy">', t)
    t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t); t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"(?<=[\d(])-(?=\d)", "\u2013", t) if "<a " not in t and "<img" not in t else re.sub(r"(>[^<]*)", lambda m: re.sub(r"(?<=\d)-(?=\d)", "\u2013", m[1]), ">" + t)[1:]
    return t.replace("CO2", "CO<sub>2</sub>").replace("W/m2", "W/m<sup>2</sup>")


def to_html(md):
    out, toc = [], []
    for b in re.split(r"\n\s*\n", md.strip()):
        ls = b.split("\n")
        if b.startswith("#"):
            n = len(b) - len(b.lstrip("#")); txt = b[n:].strip(); sid = re.sub(r"[^a-z0-9]+", "-", txt.lower()).strip("-")
            if n == 2: toc.append((sid, txt))
            if n > 1: out.append(f'<h{n} id="{sid}">{inline(txt)}</h{n}>')
        elif ls[0].startswith("|"):
            cells = [[inline(c.strip()) for c in l.strip().strip("|").split("|")] for l in ls]
            num = cells[0][-1].startswith("5")
            th = "".join(f'<th scope="col">{c}</th>' for c in cells[0]); body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in cells[2:])
            out.append(f'<div class="scroll" tabindex="0"><table class="{"num" if num else "inp"}"><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>')
        elif ls[0].startswith("- "): out.append("<ul>" + "".join(f"<li>{inline(l[2:])}</li>" for l in ls) + "</ul>")
        elif b.startswith("!["):
            slug = re.search(r"figures/(\w+)\.png", b)[1]
            out.append(f'<figure>{inline(b)}<figcaption>{inline(META[slug]["caption"])} <a href="{REPO}/blob/main/charts/{slug}.csv">Data (CSV)</a></figcaption></figure>')
        else: out.append(f"<p>{inline(b)}</p>")
    return "\n".join(out), toc


REPO = "https://github.com/hausfath/space-datacenters-climate"
META = json.load(open(os.path.join(ROOT, "charts", "meta.json")))
ALT = {f"figures/{k}.png": html.escape(v["title"] + ". " + v.get("subtitle", "")) for k, v in META.items() if isinstance(v, dict) and "title" in v}
md = open(os.path.join(ROOT, "templates", "methods.md")).read()
used = set(re.findall(r"\{\{(\w+)\}\}", md)); assert used == set(V), (used ^ set(V))
for k, v in V.items(): md = md.replace("{{" + k + "}}", v)
note = "<!-- Generated by scripts/build_page.py from templates/methods.md. Edit the template, not this file. -->\n\n"
open(os.path.join(ROOT, "METHODS.md"), "w").write(note + md.replace("](figures/", "](docs/figures/"))
body, toc = to_html(md)
page = open(os.path.join(ROOT, "templates", "page.html")).read()
page = page.replace("{{body}}", body).replace("{{toc}}", "".join(f'<li><a href="#{s_}">{t}</a></li>' for s_, t in toc))
open(os.path.join(ROOT, "docs", "index.html"), "w").write(page)
head = "{} ({})".format(*d3(sp[L.HEADLINE]["total"]))
readme = os.path.join(ROOT, "README.md")
assert not os.path.exists(readme) or head in open(readme).read(), f"README should quote {head}"
print("wrote METHODS.md and docs/index.html; orbit", head)
