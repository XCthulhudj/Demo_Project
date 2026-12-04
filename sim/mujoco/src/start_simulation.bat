@echo off

call ..\.venv\Scripts\activate.bat

python -m examples.test_demo

deactivate

pause