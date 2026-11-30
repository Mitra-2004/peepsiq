# Python dependency reproducibility

requirements.txt currently lists FastAPI, Uvicorn, python-multipart and openpyxl without version pins. Installation can therefore resolve different versions over time.

For a reproducible review, create a clean virtual environment, install requirements.txt, run `python -m pip check`, then capture `python -m pip freeze` to a separate local snapshot. Record Python version and operating system alongside it. Do not overwrite the source requirements file with unrelated packages from a developer environment.

When upgrading, rerun the API acceptance suite and workbook-related checks in a fresh environment before promoting the snapshot. This procedure does not assert compatibility of any untested version.
