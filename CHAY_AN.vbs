Set sh = CreateObject("WScript.Shell")
Set fs = CreateObject("Scripting.FileSystemObject")
d = fs.GetParentFolderName(WScript.ScriptFullName)
sh.CurrentDirectory = d
If fs.FileExists(d & "\.venv\ready3") Then
  sh.Run """" & d & "\.venv\Scripts\pythonw.exe"" chay_nen.py", 0, False
Else
  sh.Run """" & d & "\START.bat""", 1, False
End If
