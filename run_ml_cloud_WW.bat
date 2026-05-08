@echo off
setlocal
cd /d "C:\Users\Niv.Medan\OneDrive - Surgical Science Sweden AB\Documents\Claude\BackOffice Tools\Cloud Dashboard"

"%USERPROFILE%\Anaconda3\python.exe" -m jupyter nbconvert ^
  --to notebook --inplace --ExecutePreprocessor.kernel_name=python3 ^
  --ExecutePreprocessor.timeout=18000 ^
  --execute "ML_cloud_WW.ipynb" >> "ML_cloud_WW.log" 2>&1
