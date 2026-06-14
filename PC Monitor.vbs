' PC Monitor - inicia o widget como administrador, sem janela de console.
' (admin e necessario pro driver PawnIO ler temperatura/potencia da CPU)
Set fso = CreateObject("Scripting.FileSystemObject")
folder = fso.GetParentFolderName(WScript.ScriptFullName)
Set sh = CreateObject("Shell.Application")
sh.ShellExecute "C:\Python314\pythonw.exe", """" & folder & "\widget.py""", folder, "runas", 0
