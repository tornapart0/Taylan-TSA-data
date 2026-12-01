on run
	set appPath to POSIX path of (path to me)
	set appFolder to do shell script "/usr/bin/dirname " & quoted form of appPath
	set launcherPath to appFolder & "/Offline-Assistant.command"
	do shell script "/usr/bin/open -a Terminal " & quoted form of launcherPath
end run
