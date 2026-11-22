@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
rem Ayni Wi-Fi'deki telefonun Android uygulamasiyla baglanabilmesi icin yerel aga da acilir.
rem Telefon her istekte eslesme cerezi gosterir; API anahtarlari bu bilgisayardan cikmaz.
set RWSE_LAN=1
title Real World Strategy Engine v6 - Telefon erisimi acik
rem Eski bir surum hala 8765 portunda calisiyorsa kapat (yoksa tarayici eski uygulamayi gosterir)
for /f "tokens=5" %%a in ('netstat -ano ^| findstr /R /C:":8765 .*LISTENING"') do (
  tasklist /FI "PID eq %%a" | findstr /I "python py.exe" >nul && (
    echo Eski surum kapatiliyor - PID %%a
    taskkill /F /PID %%a >nul
  )
)
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 backend\server.py
) else (
  python backend\server.py
)
pause
