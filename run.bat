@echo off
REM Gmail Todo Analyzer 실행 스크립트 (Windows)

echo ========================================
echo Gmail Todo Analyzer 시작 중...
echo ========================================

REM 가상 환경 활성화 (있는 경우)
if exist venv\Scripts\activate.bat (
    call venv\Scripts\activate.bat
)

REM Streamlit 실행
streamlit run gmail_todo_analyzer.py

pause

