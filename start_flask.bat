@echo off
echo ========================================
echo  GujiHuohua - ALL Flask Services Start
echo ========================================
echo.

set "PYTHON=C:\Users\pcd11\.conda\envs\GujiHuohua\python.exe"
set "BASE=C:\Users\pcd11\Desktop\GujiHuohua"

echo [1/8] Starting REL service (port: 5000)...
start "REL-5000" cmd /k "cd /d ""%BASE%\gujihuouha-main-rel-flask"" && ""%PYTHON%"" app.py"

echo [2/8] Starting NER service (port: 5001)...
start "NER-5001" cmd /k "cd /d ""%BASE%\gujihuouha-main-ner-flask"" && ""%PYTHON%"" app.py"

echo [3/8] Starting POF service (port: 5006)...
start "POF-5006" cmd /k "cd /d ""%BASE%\gujihuouha-main-pof-flask"" && ""%PYTHON%"" app.py"

echo [4/8] Starting EXE service (port: 5003)...
start "EXE-5003" cmd /k "cd /d ""%BASE%\gujihuouha-main-exe-flask"" && ""%PYTHON%"" app.py"

echo [5/8] Starting ERI service (port: 5004)...
start "ERI-5004" cmd /k "cd /d ""%BASE%\gujihuouha-main-eri-flask"" && ""%PYTHON%"" app.py"

echo [6/8] Starting Scenery service (port: 5005)...
start "SCENERY-5005" cmd /k "cd /d ""%BASE%\gujihuouha-main-scenery-flask"" && ""%PYTHON%"" app.py"

echo [7/8] Starting Story service (port: 5007)...
start "STORY-5007" cmd /k "cd /d ""%BASE%\gujihuouha-main-story-flask"" && ""%PYTHON%"" app.py"

echo [8/8] Starting His service (port: 5008)...
start "HIS-5008" cmd /k "cd /d ""%BASE%\gujihuouha-main-his-flask"" && ""%PYTHON%"" app.py"

echo.
echo ========================================
echo  All 8 services started!
echo  Port mapping:
echo    REL:      5000  (relation extraction)
echo    NER:      5001  (named entity recognition)
echo    POF:      5006  (person profiling)
echo    EXE:      5003  (event extraction)
echo    ERI:      5004  (event relation identification)
echo    Scenery:  5005  (location clustering)
echo    Story:    5007  (story analysis, needs Neo4j)
echo    His:      5008  (history analysis)
echo ========================================
echo.
echo  NOTE: Story service needs Neo4j to be running.
echo  PMAB is NOT a Flask service - it's a data import script.
echo  Check each window for error messages.
echo.
pause
