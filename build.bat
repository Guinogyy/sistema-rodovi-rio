@echo off
echo Instalando dependencias...
pip install -r requirements.txt
pip install pyinstaller

echo Criando executavel...
:: --add-data "assets;assets" copies the local 'assets' folder to 'assets' folder inside the EXE (sys._MEIPASS/assets)
pyinstaller --noconsole --onefile --name="SistemaRodoviaria" --add-data "assets;assets" src/main.py

echo Concluido! O arquivo esta na pasta 'dist'.
pause
