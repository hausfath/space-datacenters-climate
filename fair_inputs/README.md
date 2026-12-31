# Inputs for the temperature step

`scripts/temperature.py` needs the files below. They are not included in this repository. The results it produced are in `data/temperature_100GW_per_year_company_design.json`, so the charts and the page can be rebuilt without them.

1. **`fair-calibrate-1.6.0/`**: run `python scripts/fetch_fair_inputs.py`. It downloads six files (about 1.7 MB) from [Zenodo](https://doi.org/10.5281/zenodo.18828694) (Smith, CC BY 4.0) and checks them against their published checksums.
2. **`emissions_medium.csv`**: global emissions for the CMIP7 "medium" marker scenario, 1750-2100. The marker scenarios are released by ScenarioMIP under IIASA's terms, so they are not redistributed here. The version used was produced with [FLEX](https://github.com/benmsanderson/FLEX), whose README explains what to obtain, with emissions before 2023 replaced by the history used in the FaIR calibration. Columns: `scenario` (`medium`), `region` (`World`), `variable` (FaIR species names, such as `CO2 FFI`, `CH4`, `Sulfur`), `unit`, then one column per year from `1750.5` to `2100.5`, in FaIR's default units.
3. **`natural_forcing.csv`** (optional): solar and volcanic forcing. Without it, the script uses the series in the calibration files.

The results in `data/` were run with a different solar and volcanic series, supplied as `natural_forcing.csv`. A rerun with the calibration's own series changes the background warming (2.8°C instead of 2.7°C in 2100, relative to 1850-1900) but changes no result by more than 0.0002°C, because every result is a difference from the same background.

Set the environment variable `FAIR_INPUTS` to keep these files somewhere else.
