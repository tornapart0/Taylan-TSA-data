#!/bin/zsh
pid=$1
log=$2
while /bin/kill -0 "$pid" 2>/dev/null; do /bin/sleep 20; done
if /usr/bin/grep -q '^Verified and installed ' "$log"; then
  if /usr/bin/grep -q 'wikipedia_en_all_nopic_2026-06.zim ·' "$log"; then
    /usr/bin/osascript -e 'display notification "The download passed verification and Offline Assistant can cite it." with title "English Wikipedia is ready"'
  else
    /usr/bin/osascript -e 'display notification "The archive passed verification and is in Books and Papers. The lookup test did not return a citation." with title "English Wikipedia downloaded"'
  fi
else
  /usr/bin/osascript -e 'display notification "The download stopped before verification. The verified chunks were saved." with title "Wikipedia download interrupted"'
fi
