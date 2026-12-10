@echo off
REM Double-cliquez sur ce fichier (Windows) pour lancer le tableau de bord.
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Premiere ouverture : installation (2 a 3 minutes)...
  py -3 -m venv .venv || python -m venv .venv
  .venv\Scripts\python -m pip install -q -r requirements.txt
)
echo Le tableau de bord s ouvre dans le navigateur : http://localhost:8510
echo Pour l iPad : meme Wi-Fi, puis ouvrir l adresse Network URL affichee ci-dessous.
.venv\Scripts\python -m streamlit run app.py --server.port 8510
pause
