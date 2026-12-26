@echo off
set GHIDRA=C:\re\tools\ghidra_12.1.4_PUBLIC
call "%GHIDRA%\support\analyzeHeadless.bat" C:\re\ghidra_projects PUTest -process Porsche.exe -noanalysis -readOnly -scriptPath C:\re\scripts -postScript DumpAsm.java C:\re\notes\asm_v19.txt range:40ef40:40efb0 range:415fc0:416010 range:41696c:4169b0
