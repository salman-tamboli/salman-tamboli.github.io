@echo off
rem Only run this after the 2 test images are approved. Renders all 10 stages at 1080x1920.
call "%~dp0render_test.bat" --all
