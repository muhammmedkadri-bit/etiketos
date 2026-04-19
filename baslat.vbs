' Bu betik, aynı klasörde bulunan "etiket_programi.py" dosyasını
' siyah komut satırı penceresi (konsol) olmadan çalıştırır.

Set objShell = CreateObject("WScript.Shell")

' Betiğin bulunduğu klasörün yolunu al
strPath = CreateObject("Scripting.FileSystemObject").GetParentFolderName(WScript.ScriptFullName)

' Çalıştırılacak python dosyasının tam yolunu oluştur
strScript = strPath & "\etiket_programi.py"

' pythonw.exe kullanarak (konsolsuz) programı çalıştır
' Tırnak işaretleri, klasör adlarında boşluk olsa bile çalışmasını sağlar
objShell.Run "pythonw.exe """ & strScript & """", 1, False

Set objShell = Nothing