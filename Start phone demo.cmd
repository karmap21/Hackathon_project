@echo off
setlocal
title VendorCredit phone demo
python -u "%~dp0phone-demo\start.py"
if errorlevel 1 pause
