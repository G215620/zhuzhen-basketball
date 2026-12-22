@echo off
setlocal
chcp 65001 >nul
pushd "%~dp0" || exit /b 1
echo EPFL CVLab research samples / https://www.epfl.ch/labs/cvlab/data/data-pom-index-php/
if exist "runtime\python.exe" (
  "runtime\python.exe" -X utf8 -u get_samples.py
) else (
  ".venv\Scripts\python.exe" -X utf8 -u get_samples.py
)
popd
pause
