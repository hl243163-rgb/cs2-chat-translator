@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo [1/3] 安装依赖...
python -m pip install -q --upgrade pip
python -m pip install -q -r requirements.txt pyinstaller || goto :fail

echo [2/3] 打包 EXE...
python -m PyInstaller --noconfirm --clean --windowed --onefile ^
  --name CS2-Chat-Translator ^
  --icon app_icon.ico ^
  --add-data "app_icon.ico;." ^
  src/cs2_chat_translator_qt.py || goto :fail

echo [3/3] 完成
echo 产物: dist\CS2-Chat-Translator.exe
pause
exit /b 0

:fail
echo 打包失败，请检查上面的错误信息。
pause
exit /b 1