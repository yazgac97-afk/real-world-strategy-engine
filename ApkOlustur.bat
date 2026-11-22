@echo off
chcp 65001 >nul
cd /d "%~dp0android"
title Real World Strategy Engine - APK olusturma
rem Gerekenler: Android Studio (Android SDK ve icindeki Java ile birlikte gelir). Ilk derleme internetten
rem Gradle ve Android derleme eklentisini indirir (~1 GB, 5-15 dk). Sonrakiler 1 dakika civari surer.

if "%ANDROID_HOME%"=="" if exist "%LOCALAPPDATA%\Android\Sdk" set "ANDROID_HOME=%LOCALAPPDATA%\Android\Sdk"
if "%ANDROID_HOME%"=="" (
  echo Android SDK bulunamadi. Once Android Studio'yu kur ve bir kez acip "SDK" kurulumunu tamamla:
  echo   https://developer.android.com/studio
  pause & exit /b 1
)
where java >nul 2>nul
if errorlevel 1 if exist "%ProgramFiles%\Android\Android Studio\jbr\bin\java.exe" set "JAVA_HOME=%ProgramFiles%\Android\Android Studio\jbr"
if "%JAVA_HOME%"=="" (
  where java >nul 2>nul || (echo Java bulunamadi. Android Studio kurulu olmali. & pause & exit /b 1)
)
> local.properties echo sdk.dir=%ANDROID_HOME:\=\\%

call gradlew.bat --no-daemon assembleDebug
if errorlevel 1 (
  echo.
  echo APK olusturulamadi. Yukaridaki hata mesajini Claude'a gonder.
  pause & exit /b 1
)
copy /Y "app\build\outputs\apk\debug\app-debug.apk" "..\StratejiMotoru.apk" >nul
echo.
echo Hazir: %~dp0StratejiMotoru.apk
echo Bunu telefona at (USB, Drive, WhatsApp'ta kendine) ve ac; "bilinmeyen kaynaklar" iznini ver.
pause
