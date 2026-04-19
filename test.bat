@echo off
REM Bu test betiği, Python programınızı konsol ile başlatır.
REM Bu sayede herhangi bir hata varsa görebiliriz.

REM Betiğin bulunduğu klasöre git (yani etiketos klasörüne)
cd /d "%~dp0"

echo Python programi baslatiliyor...
echo Dosya Yolu: %~dp0etiket_programi.py
echo -----------------------------------

REM python.exe kullanarak (konsol ile) programı çalıştır
REM "python.exe" yerine sadece "python" da yazılabilir
python.exe etiket_programi.py

echo -----------------------------------
echo Program kapandi.
echo.
echo Lutfen bu pencerede gorunen bir hata mesaji (Error, ModuleNotFound vb.) varsa,
echo tum yazilari kopyalayip bana gonderin.
echo.
echo Kapatmak icin bir tusa basin...
pause