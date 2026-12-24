@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Dang mo giao dien tom tat van ban...
python -m streamlit run app.py
pause
