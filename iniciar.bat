@echo off
echo ====================================
echo  Analizador de Datos SoilFlux Pro
echo ====================================
echo.
echo Iniciando aplicacion en http://localhost:8502
echo Presiona Ctrl+C para detener el servidor
echo.

python -m streamlit run app.py --server.port 8502 --server.headless true

pause
