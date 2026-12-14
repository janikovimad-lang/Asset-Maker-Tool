@echo off
setlocal
set "PYTHONPATH=%~dp0;%PYTHONPATH%"
if not defined AMT_PYTHON set "AMT_PYTHON=python"
"%AMT_PYTHON%" -m amt %*
exit /b %errorlevel%
