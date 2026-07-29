@echo off
setlocal

pyinstaller --noconfirm --onefile --windowed --name Eyesey ^
  --add-data "..\EYESY_Modes_Pygame-master;EYESY_Modes_Pygame-master" ^
  eyesey\__main__.py

endlocal
