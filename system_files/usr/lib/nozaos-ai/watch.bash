# shellcheck shell=bash
# Read by the shell of a command of NozaOS Assistant before the command itself
# (BASH_ENV, set in nozaos_ai/free.py). "ls x | tail" and "ls x; echo done" end
# well when x is not there, and the assistant said that all was well. This
# writes down how each part ended, for the assistant to read afterwards
# (nozaos_ai/parts.py). It changes nothing about the command.
#
# Written, each ended by a zero byte:
#   D <how the parts before ended> <the part about to run>
#   E <its code> <how the parts of its pipe ended> <the part that failed>
#   X <how the last parts ended>
# A trap's own first line writes a D as well. $_ is put back as it was: "mkdir
# new && cd $_" is a thing people write. When nothing can be written down,
# nothing is said about it: 2> /dev/null comes first for that.
unset BASH_ENV
__nozaos_parts="${NOZAOS_AI_PARTS:-/dev/null}"
__nozaos_left=2000
__nozaos_last=''
__nozaos_were=''
unset NOZAOS_AI_PARTS
trap '__nozaos_last="$_" __nozaos_were="${PIPESTATUS[*]}"; printf "D %s\t%s\0" "${__nozaos_were}" "${BASH_COMMAND:0:200}" 2> /dev/null >> "${__nozaos_parts}"; ((--__nozaos_left > 0)) || trap - DEBUG ERR; : "${__nozaos_last}"' DEBUG
trap 'printf "E %s\t%s\0" "$? ${PIPESTATUS[*]}" "${BASH_COMMAND:0:200}" 2> /dev/null >> "${__nozaos_parts}"' ERR
trap 'printf "X %s\t\0" "${PIPESTATUS[*]}" 2> /dev/null >> "${__nozaos_parts}"' EXIT
