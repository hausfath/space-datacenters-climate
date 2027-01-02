# Climate and ozone effects of orbital data centers

Code and data for an analysis of what launching 100 gigawatts of computing capacity to orbit every year, SpaceX's stated goal, would mean for greenhouse gas emissions, stratospheric ozone and global temperature. The analysis was carried out by Zeke Hausfather for Carbon Brief.

## Methodology: [read METHODS.md](METHODS.md)

**[METHODS.md](METHODS.md) is the full methodology for the Carbon Brief article.** It sets out the results with their uncertainty ranges, the inputs and their sources, with assumptions marked, the checks and the limitations. Main sections:

- [Main results](METHODS.md#main-results) and [sensitivity of the orbital figure](METHODS.md#sensitivity-of-the-orbital-figure)
- [Other figures quoted in the article](METHODS.md#other-figures-quoted-in-the-article), with how each is derived
- [Deployment scenario](METHODS.md#deployment-scenario), [launch](METHODS.md#launch) and [manufacturing](METHODS.md#manufacturing)
- [Ground-based options](METHODS.md#ground-based-options)
- [Launch soot and ozone](METHODS.md#launch-soot-and-ozone) and [reentry particles](METHODS.md#reentry-particles)
- [Temperature](METHODS.md#temperature)
- [Checks](METHODS.md#checks) and [limitations](METHODS.md#limitations)

The same text is also available as a [web page](https://hausfath.github.io/space-datacenters-climate/).

## Headline result

In the central case, orbital computing emits 74 (52-110) gCO2e per kWh of computing load for hardware built in 2045. The ozone and temperature results extrapolate published simulations by up to two orders of magnitude and are indicative only.

## Pipeline

| Step | Script | Output | Time |
|---|---|---|---|
| Fleet, launches, propellant and reentry by year | `scripts/scenario.py` | `data/scenario_central.csv` | seconds |
| Lifecycle greenhouse gas emissions, orbit and ground | `scripts/lca.py` | `data/lca_results.json`, `data/lca_sensitivities.json` | seconds |
| Launch soot, reentry particles and ozone, 2026-2100 | `scripts/atmos.py` | `data/atmos_results.json` | under a minute |
| Out-of-sample checks | `scripts/holdouts.py` | `data/holdouts.json` | seconds |
| Global temperature with FaIR | `scripts/temperature.py` | `data/temperature_100GW_per_year_company_design.json` | a few minutes |
| Charts and their data | `scripts/charts.py` | `charts/*.csv`, `docs/figures/*.png` | seconds |
| Methodology text and web page | `scripts/build_page.py` | `METHODS.md`, `docs/index.html` | seconds |

All inputs are in `scripts/params.py` (shared), at the top of `scripts/lca.py` (lifecycle draws) and in `aerosol/` (particle optics, residence and ozone priors). `aerosol/data/composition.csv` holds the assumed make-up of a satellite and the particles it leaves.

## Running the code

Tested with Python 3.13, numpy 2.x and matplotlib 3.x.

```bash
pip install -r requirements.txt
python scripts/scenario.py
python scripts/lca.py
python scripts/atmos.py
python scripts/holdouts.py
python scripts/charts.py
python scripts/build_page.py
```

The temperature step is separate, because it needs FaIR and an emissions scenario that cannot be redistributed here. Its results are included, so the steps above work without it. To rerun it, see [fair_inputs/README.md](fair_inputs/README.md), then:

```bash
pip install -r requirements-temperature.txt
python scripts/fetch_fair_inputs.py
python scripts/temperature.py
```

Random seeds are fixed, so a rerun should reproduce the files in `data/`. `python scripts/atmos.py validate` compares the time-dependent particle model with a steady-state calculation.

## Data sources and licenses

Code and results are under the [MIT license](LICENSE). Inputs are individual values quoted from the sources linked in [METHODS.md](METHODS.md), which remain under their own terms. The main ones:

- [fair-calibrate v1.6.0](https://doi.org/10.5281/zenodo.18828694) (Smith), CC BY 4.0. Downloaded by script, not included.
- CMIP7 ScenarioMIP "medium" scenario, under IIASA's terms ([explainer](https://www.carbonbrief.org/explainer-the-cmip7-emissions-scenarios-and-how-they-explore-future-climate-change)). Not included.
- [Carbon intensity of electricity](https://ourworldindata.org/grapher/carbon-intensity-electricity), Ember via Our World in Data. Three country values.
- SpaceX's website and prospectus, and documents from the US Federal Communications Commission and Federal Aviation Administration.
- A harmonized review of electricity lifecycle studies by the author, not yet published. Values for solar panels, storage and backed-up solar.

An earlier, simpler lifecycle model from June 2026 is at [hausfath/space_datacenters](https://github.com/hausfath/space_datacenters). It uses different inputs and gives different results.
