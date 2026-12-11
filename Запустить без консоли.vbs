' Запуск без консольного окна
Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")
folder = fso.GetParentFolderName(WScript.ScriptFullName)
pyw = folder & "\Запустить.pyw"
py = folder & "\Запустить.py"
If fso.FileExists(pyw) Then
    sh.Run """" & pyw & """", 0, False
Else
    sh.Run "pythonw.exe """ & py & """", 0, False
End If
