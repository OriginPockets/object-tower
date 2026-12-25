@echo off
chcp 65001 > nul
rem ==============================================
rem  start.bat  ダブルクリックで ゲームを 始める
rem    ・Python を さがす（py ランチャー → python → Anaconda）
rem    ・pygame が なければ 入れるか きく
rem    start.bat check … ゲームを 起動せずに、準備ができているかだけ しらべる
rem ==============================================
cd /d "%~dp0"
set "PY="

py -3 -c "import sys" > nul 2>&1
if not errorlevel 1 set "PY=py -3"
if not defined PY (
    python -c "import sys" > nul 2>&1
    if not errorlevel 1 set "PY=python"
)
if not defined PY if exist "%USERPROFILE%\anaconda3\python.exe" set "PY="%USERPROFILE%\anaconda3\python.exe""
if not defined PY if exist "%USERPROFILE%\miniconda3\python.exe" set "PY="%USERPROFILE%\miniconda3\python.exe""
if not defined PY if exist "C:\Anaconda\python.exe" set "PY=C:\Anaconda\python.exe"
if not defined PY if exist "C:\ProgramData\anaconda3\python.exe" set "PY=C:\ProgramData\anaconda3\python.exe"

if not defined PY (
    echo Python が 見つかりません。
    echo https://www.python.org/ から Python 3 を 入れてから、もう一度 ためしてください。
    echo （入れるときに「Add python.exe to PATH」に チェックを 入れてください）
    pause
    exit /b 1
)
echo Python: %PY%

%PY% -c "import pygame" > nul 2>&1
if errorlevel 1 (
    echo pygame が 入っていません。
    if /i "%~1"=="check" exit /b 1
    choice /c YN /m "いま 入れますか？（インターネットを 使います）"
    if errorlevel 2 exit /b 1
    %PY% -m pip install -r requirements.txt
    if errorlevel 1 (
        echo pygame を 入れられませんでした。
        pause
        exit /b 1
    )
)
echo pygame: OK
if /i "%~1"=="check" exit /b 0

%PY% main.py
if errorlevel 1 pause
