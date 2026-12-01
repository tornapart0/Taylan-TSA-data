on run
	set appPath to POSIX path of (path to me)
	set appFolder to do shell script "/usr/bin/dirname " & quoted form of appPath
	set scriptRoot to appFolder & "/../work"
	do shell script "/usr/bin/sandbox-exec -f " & quoted form of (scriptRoot & "/offline.sb") & " " & quoted form of (scriptRoot & "/zim-env/bin/python") & " -I " & quoted form of (scriptRoot & "/zim-reader.py") & " >" & quoted form of (scriptRoot & "/zim-reader.log") & " 2>&1 &"
end run
