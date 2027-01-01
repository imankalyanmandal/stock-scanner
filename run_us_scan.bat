@echo off
cd /d "%~dp0"
set PYTHONUTF8=1
python -m pip install -q -r requirements.txt || goto :fail
python run_scan.py --config config_us.yaml || goto :fail
start "" "reports\us\trades.html"
start "" "reports\us\double7.html"
start "" "reports\us\selective7.html"
pause
exit /b 0
:fail
echo.
echo The US scan did not finish. See the messages above.
pause
exit /b 1
