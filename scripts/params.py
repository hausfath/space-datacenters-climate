"""Shared parameters for the lifecycle, atmosphere and temperature steps.

One vehicle, one set of satellite masses, one set of lifetimes. Priors are (kind, low, central, high):
'tri' triangular, 'U' uniform (low, high). Sources are given here in brief and in METHODS.md in full.
Inputs marked ASSUMPTION have no published source; inputs marked SECONDARY rest on a source that we
have not read in the original.
"""
import numpy as np

# ------------------------------------------------------------------ launch vehicle
# Starship-class, methane/oxygen, both stages reused. Propellant loads and mixture ratio: FAA environmental
# assessment for Boca Chica, 2025 (https://www.faa.gov/media/94346). The same document lists a 6,750 t version.
BOOSTER_PROP_T = 3700.0
SHIP_PROP_T = 1500.0
OF_RATIO = 3.6
CH4_T = (BOOSTER_PROP_T + SHIP_PROP_T) / (1 + OF_RATIO)          # ~1,130 t
LOX_T = (BOOSTER_PROP_T + SHIP_PROP_T) - CH4_T                   # ~4,070 t
PRIORS = dict(
    payload_sso_t=("tri", 40.0, 65.0, 110.0),     # t to a ~300 km sun-synchronous insertion orbit; our rocket-equation estimate
    payload_30_t=("tri", 60.0, 95.0, 140.0),      # t to a 30-degree orbit; our rocket-equation estimate
    vol_limit_t=("tri", 75.0, 85.0, 100.0),       # limit from payload-bay volume (ICEF roadmap: 82-85% fill of ~100 t)
    booster_frac_above_15km=("U", 0.50, 0.65),    # share of booster propellant burned above 15 km; our estimate from the flight profile
    ship_reentry_t=("tri", 130.0, 150.0, 175.0),  # ship dry mass and residuals returning per launch; ASSUMPTION
    life_yr=("tri", 3.0, 5.0, 8.0),               # satellite service life; 5 years from SpaceX's application (SECONDARY)
    extra_30deg_kg_per_kw=("U", 15.0, 25.0),      # extra mass for eclipses in 30-degree orbits; ASSUMPTION, sensitivity only
    kw_per_sat=("tri", 100.0, 175.0, 250.0),      # SpaceX AI1: 175 kW average, 250 kW peak; low = "early satellites generating 100 kilowatts" in the prospectus
)
# Launched mass per kW of average computing load. Central: "75 kW / ton" on SpaceX's AI1 page
# (https://www.spacex.com/spacexsi/starmind) taken on the 175 kW average load = 13.3 kg/kW. Alternatives: the prospectus
# target of "over 100 kilowatts of compute power per metric ton" (10 kg/kW), and 75 kW/t taken on the 250 kW peak (19 kg/kW).
COMPANY_KW_PER_TON, AI1_KW_AVG, AI1_KW_PEAK = 75.0, 175.0, 250.0
MASS_CASES_KG_PER_KW = {"company_design": 1000.0 / COMPANY_KW_PER_TON, "company_target": 10.0,
                        "company_peak": 1000.0 / COMPANY_KW_PER_TON * AI1_KW_PEAK / AI1_KW_AVG}
ALL_MASS_CASES_KG_PER_KW = MASS_CASES_KG_PER_KW
CENTRAL_MASS_CASE = "company_design"
MAX_SAT_KG = 4000.0                # satellite mass limit in SpaceX's September 2026 filing (SECONDARY)
# Solar array, kW of panel per kW of average computing. Central: the 210 kW array on the AI1 page over the 175 kW average
# load. Low: array equal to the average load. High: array sized for the 250 kW peak.
AI1_ARRAY_KW = 210.0
ARRAY_RATIO = (1.0, AI1_ARRAY_KW / AI1_KW_AVG, AI1_KW_PEAK / AI1_KW_AVG)
SPACE_SUN_RATING = 1.22            # sensitivity only: output in space sunlight over output at ground test conditions; our estimate
HEADLINE_SSO_SHARE = 1.0           # all satellites in dawn-dusk sun-synchronous orbit; a 50:50 split with 30-degree orbits is a sensitivity
CAPACITY_FACTOR_SPACE = 0.85       # allows for failures in a fleet that cannot be serviced; ASSUMPTION

# ------------------------------------------------------------------ solar panels, same path in orbit and on the ground
# kgCO2e per kW, linear from today's value to the 2050 value, never above the same draw's value today.
# Today: complete utility-scale system from a forthcoming harmonised review of electricity lifecycle studies by the author:
# module 350 (300-400; IEA PVPS 2026 inventory and recent product declarations) plus 284 for mounting, inverters, cabling,
# transport, 30 years of upkeep and end of life. Low = module at 300; high = older inventory with average Chinese grid power (517).
PV_TODAY_KG_PER_KW = (584.0, 634.0, 801.0)
# 2050: ASSUMPTION. Published projections and what they would imply are listed in METHODS.md; 300 and 200 are run as sensitivities.
PV_2050_KG_PER_KW = (400.0, 500.0, 700.0)
PV_MODULE_SHARE = 350.0 / 633.55   # module only; sensitivity in which orbital arrays carry no ground mounting
PV_PATH_YEARS = (2026, 2050)
PV_GROUND_KWH_PER_KW = 1700.0 * 0.80 * 30.0      # sunny site, 1,360 kWh per kW a year over 30 years
# Battery footprint in 2050 relative to today, same in orbit and on the ground, linear from 2026. Low: Xu et al. 2022
# (10.1016/j.resconrec.2022.106606), -74 to -81% over 2020-2050 with 2C policy; their no-policy case is -49 to -52%.
# High: cleaner electricity alone, up to -38% (Llamas-Orozco et al. 2023, 10.1093/pnasnexus/pgad361; abstract only).
BATT_2050_RATIO = (0.22, 0.45, 0.62)
# Ground storage today, g per kWh discharged, from the same forthcoming review: 140 kgCO2e per kWh nameplate / 0.80 depth of
# discharge x 1.33 replacements / 7,300 cycles = 31.9; low and high from its product range (178; 151).
STORAGE_G_PER_KWH = (178.0 / 7.3, 140.0 / 0.80 * 1.33 / 7.3, 151.0 / 0.80 * 1.33 / 7.3)

# ------------------------------------------------------------------ ground options
# Low-carbon grid: carbon intensity of electricity in 2025 (Ember via Our World in Data): Norway 28.1, France 41.4,
# Finland 57.5 gCO2e/kWh. Held at today's values.
LOW_CARBON_GRID_G = (28.1, 41.4, 57.5)
GRID_LOSSES = 1.075
LCA_YEAR = 2045                    # build year for the per-kWh figures: the first full year of a 500 GW fleet
# Ground solar that meets a flat load, from the same forthcoming review (hourly output, five US grids, least-cost designs):
# g/kWh from generation, batteries and gas backup. Generation is rescaled to the panel footprint of the build year (the review
# used FIRMED_PV_KG_PER_KW) and batteries by the battery path. In the wind and solar mix only the solar part (about 65% of
# generation emissions) is rescaled. FIRMED_SPREAD: lowest and highest of the five grids relative to the weighted mean.
FIRMED_PV_KG_PER_KW = 655.0
FIRMED_SOLAR = {"solar, 90% clean, gas backup": (22.14, 17.76, 38.03), "wind and solar, 90% clean, gas backup": (14.33, 5.97, 36.70)}
FIRMED_SPREAD = {"solar, 90% clean, gas backup": (0.916, 1.0, 1.212), "wind and solar, 90% clean, gas backup": (0.932, 1.0, 1.105)}
FIRMED_PV_SHARE = {"wind and solar, 90% clean, gas backup": 0.65}

# ------------------------------------------------------------------ scenario
# Milestones in the FCC's order of 25 November 2026 (DA 26-1273): first satellite by 2033, 10% by 2035, 50% by 2038, all by 2040.
MILESTONES = [(2032, 0.0), (2033, 0.001), (2035, 0.10), (2038, 0.50), (2040, 1.0)]
SCENARIOS = {"100GW_per_year": dict(kind="rate", full_rate_gw_per_yr=100.0, label="100 GW of compute launched a year")}
# Share of retired satellites that reenter. The FCC deferred SpaceX's request to dispose of satellites above 600 km without
# reentry; about 80% of the fleet would be affected (Marais and Barker 2026 preprint), so 0.2 is run as a sensitivity.
REENTRY_SHARES = {"all": 1.0, "fifth": 0.2}
# Launch water vapour above 15 km (reported separately). Residence: ASSUMPTION. W/m2 per ppmv: high = Solomon et al. 2010
# (10.1126/science.1182488), 0.24 for 1 ppmv spread evenly; low = about 0.05, from the forcing reported for the higher-altitude
# water of the Hunga eruption (10.1126/sciadv.adl2842; SECONDARY).
WATER = dict(residence_yr=(2.0, 5.0), w_per_ppmv=(0.05, 0.24))
# Soot per kg of propellant implied by Marais and Barker (2026 preprint, 10.22541/essoar.15011354/v1): 79,000 tonnes of soot from
# 5,000 launches burning 6,350 tonnes of propellant each. Top of the higher-soot range and end point of the soot and ozone chart.
MARAIS_BARKER_SOOT_G_PER_KG = 79000.0 * 1000.0 / (5000 * 6350)
STOP_YEAR = 2060
YEARS = np.arange(2026, 2101)


def central(name):
    p = PRIORS[name]
    return p[2] if p[0] == "tri" else 0.5 * (p[1] + p[2])
