@echo off
echo Генерирую иконку...
python assets.py

echo Устанавливаю PyInstaller...
pip install pyinstaller

echo Собираю EXE...
pyinstaller ^
  --onedir ^
  --windowed ^
  --name VoiceInput ^
  --icon icon.ico ^
  --collect-all customtkinter ^
  --collect-all faster_whisper ^
  --hidden-import ctranslate2 ^
  --hidden-import sounddevice._sounddevice ^
  --hidden-import pystray._win32 ^
  main.py

echo.
echo Готово. Папка: dist\VoiceInput\
echo Для установщика — запусти Inno Setup с файлом installer.iss
pause
