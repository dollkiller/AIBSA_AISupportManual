@echo off
setlocal
cd /d "%~dp0"
if not defined ANDROID_HOME set "ANDROID_HOME=%LOCALAPPDATA%\Android\Sdk"
if not exist "node_modules\.bin\cap.cmd" (
  call npm.cmd ci --ignore-scripts
  if errorlevel 1 goto fail
)
call npm.cmd run mobile
if errorlevel 1 goto fail
pushd android
call gradlew.bat :app:assembleDebug --max-workers=3
set "result=%errorlevel%"
popd
if not "%result%"=="0" goto fail
echo APK: android\app\build\outputs\apk\debug\app-debug.apk
exit /b 0
:fail
echo Check Android SDK, Java, and Node.js.
pause
exit /b 1
