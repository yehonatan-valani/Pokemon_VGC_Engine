@echo off
chcp 65001 >nul
echo ========================================
echo   🚀 Starting Pokemon VGC Chess Engine
echo ========================================

:: 1. הפעלת שרת החישוב של Node.js בחלון רקע נפרד
echo [1/2] Booting up Smogon Calc API in the background...
start "Smogon Calc API" cmd /c "cd calc_api && node server.js"

:: השהייה קלה כדי לתת לשרת לעלות לפני שהפייתון פונה אליו
timeout /t 2 >nul

:: 2. הפעלת מנוע קבלת ההחלטות בפייתון
echo [2/2] Launching Python AI Engine...
cd ai_engine
call .\venv\Scripts\activate
python main.py

pause