@echo off
rem DriverPilot launcher - asks for administrator rights and opens the app.
powershell.exe -NoProfile -ExecutionPolicy Bypass -STA -File "%~dp0DriverPilot.ps1"
