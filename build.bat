@echo off
pyinstaller --name "Modbus·ÖÎö¹¤¾ß" --windowed --icon=icon.ico --hidden-import=serial --hidden-import=serial.tools.list_ports --clean main.py
pause
