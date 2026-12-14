# Replay guide

From the repository root run `python -m http.server 8080 --bind 127.0.0.1 --directory docs`. Visit http://127.0.0.1:8080/. This path needs only Python. To verify the bundle run `python tests/check.py` with NumPy and pandas. Edge and Playwright are required for `python tests/browser_release.py`, which refreshes screenshots. Run that test in a disposable copy.

## Analytical build on Windows

Use a new working directory outside the repository. Install Python 3.13 and create a virtual environment on the data drive. From a clean copy of the repository, with that environment active, run the following in PowerShell.

~~~powershell
python -m pip install -r requirements.txt
python scripts/workspace.py D:/OceanReplay
Set-Location D:/OceanReplay
$env:TEMP=$env:TMP="$PWD/Temp"
python Python_Scripts/zenodo.py
python -m Python_Scripts.effort
~~~

Review January 2024 before continuing. Check exit codes after each command. Supply preverified archives in Data/Raw/Global_Fishing_Watch before zenodo.py for offline reuse. The workspace utility creates a minimal Zenodo record from the six archived entries. No Earth Engine account is needed for the fishing analysis.

~~~powershell
python -m Python_Scripts.effort --full
python -m Python_Scripts.independent
python -m Python_Scripts.weights
python -m Python_Scripts.report
python -m Python_Scripts.sensitivity
python -m Python_Scripts.export
~~~

Compare Results/annual.csv with the public totals, ignoring machine timings. Use generated WebApp/local fishing files in a **working copy** of docs/local. Preserve the packaged limits and land files. From that repository copy run `python scripts/seasonal.py D:/OceanReplay` and `python scripts/figure.py`. Then rerun browser checks. Scripts in Phase3 are methodological records for separately authorised, private work. They require the original GIS project, staged inputs and separate environment. Never point those programs at docs. The archive and handover scripts are historical records, outside the replay sequence.
