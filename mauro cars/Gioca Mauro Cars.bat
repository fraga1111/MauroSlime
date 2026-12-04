@echo off
rem ================================================================
rem  MAURO CARS - avvia il gioco
rem  Copia la cartella "gioco" in %LOCALAPPDATA%\MauroCars (cosi' si gioca anche da una cartella
rem  OneDrive senza conflitti), la prepara e la avvia da li'.
rem  Godot: quello di Mauro of Duty (..\Godot), oppure quello gia' scaricato da Gioca.bat
rem  (%LOCALAPPDATA%\MauroSlime\Godot), oppure lo scarica la prima volta.
rem ================================================================
setlocal
set "TAR=%SystemRoot%\System32\tar.exe"
set "CURL=%SystemRoot%\System32\curl.exe"
cd /d "%~dp0"
set "GV=4.7.2"
set "CASA=%LOCALAPPDATA%\MauroCars"
set "LOCALE=%CASA%\gioco"
if not exist "%CASA%" mkdir "%CASA%"
echo.
echo   MAURO CARS

set "GDIR=%~dp0..\Godot"
if not exist "%GDIR%\Godot_v%GV%-stable_win64.exe" set "GDIR=%~dp0Godot"
if not exist "%GDIR%\Godot_v%GV%-stable_win64.exe" set "GDIR=%LOCALAPPDATA%\MauroSlime\Godot"
if not exist "%GDIR%\Godot_v%GV%-stable_win64.exe" set "GDIR=%CASA%\Godot"
if not exist "%GDIR%\Godot_v%GV%-stable_win64.exe" (
	echo   Prima volta: scarico Godot %GV% ^(circa 85 MB^)...
	if not exist "%GDIR%" mkdir "%GDIR%"
	"%CURL%" -L --fail -o "%CASA%\godot.zip" "https://github.com/godotengine/godot/releases/download/%GV%-stable/Godot_v%GV%-stable_win64.exe.zip" || goto errore
	"%TAR%" -xf "%CASA%\godot.zip" -C "%GDIR%" || goto errore
	del "%CASA%\godot.zip"
)
set "GODOT=%GDIR%\Godot_v%GV%-stable_win64.exe"
set "GODOTC=%GDIR%\Godot_v%GV%-stable_win64_console.exe"

rem la mappa (125 MB) non sta nel repo: se manca si scarica dalla Release di GitHub (la carica tools\crea_exe.py)
if not exist "%~dp0gioco\mappa\bari_pista.glb" (
	echo   Prima volta: scarico la mappa di Bari ^(circa 125 MB^)...
	"%CURL%" -L --fail -o "%CASA%\bari_pista.glb" "https://github.com/fraga1111/MauroSlime/releases/download/mauro-cars-gioco/bari_pista.glb" || goto errore
	move /y "%CASA%\bari_pista.glb" "%~dp0gioco\mappa\bari_pista.glb" >nul || goto errore
)
echo   Aggiorno i file del gioco...
robocopy "%~dp0gioco" "%LOCALE%" /MIR /XD .godot /NFL /NDL /NJH /NJS /NP >nul
if not exist "%LOCALE%\.godot" echo   Prima volta: preparo Bari ^(ci vuole un paio di minuti^)...
"%GODOTC%" --headless --path "%LOCALE%" --import >nul 2>&1
start "" "%GODOT%" --path "%LOCALE%"
exit /b 0

:errore
echo.
echo   Qualcosa e' andato storto. Riprova tra poco.
pause
exit /b 1
