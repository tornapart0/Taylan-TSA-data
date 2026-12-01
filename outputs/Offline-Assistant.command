#!/bin/zsh
set -eu
here=${0:A:h}
export LOCAL_ASSISTANT_ROOT="${here:h}"
/usr/bin/sandbox-exec -f "${here:h}/work/offline.sb" "/Applications/ChatGPT.app/Contents/Resources/node" "${here:h}/work/assistant.mjs" "$@"
