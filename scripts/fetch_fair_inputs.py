"""Download the FaIR calibration files used by temperature.py (fair-calibrate v1.6.0, CC BY 4.0).

    python scripts/fetch_fair_inputs.py     -> fair_inputs/fair-calibrate-1.6.0/

Source: Smith, C., "fair calibration data" v1.6.0, https://doi.org/10.5281/zenodo.18828694. About 1.7 MB.
Each file is checked against its published md5 sum.
"""
import hashlib, os, urllib.request

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fair_inputs", "fair-calibrate-1.6.0")
FILES = {
    "calibrated_constrained_parameters.csv": "b0fadc337e7b66525703f5b7f5fce2db",
    "species_configs_properties.csv": "7174759997d890824f6ec498dbb6b64b",
    "land_use_forcing_timebounds_cmip7.csv": "cb8dd7d69c6f232f85a2afde538cfd3e",
    "irrigation_forcing_timebounds_cmip7.csv": "e8abb5e5dfaefdec803c2bd96ba592c7",
    "solar_forcing_timebounds_cmip7.csv": "a1052f5e8323b20707558c8211d16cb5",
    "volcanic_forcing_timebounds_cmip7.csv": "46144fb7d00c6191d7c3ac3a0cdd2379",
}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, md5 in FILES.items():
        path = os.path.join(OUT, name)
        if not (os.path.exists(path) and hashlib.md5(open(path, "rb").read()).hexdigest() == md5):
            data = urllib.request.urlopen(f"https://zenodo.org/records/18828694/files/{name}?download=1", timeout=60).read()
            assert hashlib.md5(data).hexdigest() == md5, f"checksum mismatch for {name}"
            with open(path, "wb") as fh: fh.write(data)
        print("ok", name)
