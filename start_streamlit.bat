@echo off
cd /d "%~dp0"
.venv\Scripts\python.exe -m streamlit run app\ui.py --server.port 8501 --server.address 127.0.0.1
pause
