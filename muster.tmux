#!/usr/bin/env bash
# TPM entry point, also run by `muster bind` (run-shell "muster bind" in
# tmux.conf, for an npm install). Binds under the prefix; override a key
# before it runs:
#   set -g @muster_key_pick s     # picker popup
#   set -g @muster_key_agents a   # picker popup, agents view
#   set -g @muster_key_last g     # last session
#   set -g @muster_key_root T     # session rooted at the pane's cwd
# Set a key to "" to leave it unbound.
set -euo pipefail

dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
muster="$dir/bin/muster"

opt() {
	local value
	value=$(tmux show-option -gqv "$1")
	# Unset means the default; an explicit empty string means "do not bind".
	if tmux show-options -g | grep -q "^$1 "; then
		printf '%s' "$value"
	else
		printf '%s' "$2"
	fi
}

# muster_bind NAME KEY NOTE COMMAND...: bind KEY, or with KEY "" bind nothing.
# Either way a key this script bound for NAME on an earlier source is released
# first, so re-sourcing after changing an option takes effect. The key is
# recorded in @muster_bound_NAME; it is unbound only while it still carries our
# note, so a key the user rebound since is left alone.
muster_bind() {
	local name=$1 key=$2 note=$3 prev
	shift 3
	prev=$(tmux show-option -gqv "@muster_bound_$name")
	if [[ -n $prev && $prev != "$key" ]] &&
		tmux list-keys -N -T prefix "$prev" 2>/dev/null | grep -qF "$note"; then
		tmux unbind-key -T prefix "$prev"
	fi
	if [[ -n $key ]]; then
		tmux bind-key -N "$note" "$key" "$@"
		tmux set-option -g "@muster_bound_$name" "$key"
	else
		tmux set-option -gu "@muster_bound_$name"
	fi
}

# quote WORD: WORD for sh, in single quotes; a ' inside is closed, escaped
# and reopened.
quote() {
	local q="'\\''"
	printf "'%s'" "${1//\'/$q}"
}

# Each binding's line passes through two parsers. run-shell format-expands it
# (so a literal "#" is written "##") and hands it to sh -c; display-popup hands
# its own argument to a shell again. The plugin path is quoted for each layer,
# so a directory like "Plugin's path" works. run-shell expands #{client_name}
# (display-popup's own command is not expanded), so the picker learns which
# client opened it and failures show there, not on whichever client tmux calls
# current. A client name is a tty path or "client-N": nothing a shell would
# split. #{pane_id} likewise: run-shell hands the expanded line to sh -c, and
# a path can carry a newline, so muster reads the cwd for the pane id itself.
exe=$(quote "$muster")
exe=${exe//#/##}
popup() {
	local inner="$exe pick-and-connect $1--client '#{client_name}'"
	printf '%s' "tmux display-popup -E -c '#{client_name}' -w 90% -h 85% $(quote "$inner")"
}
muster_bind pick "$(opt @muster_key_pick s)" "session picker (muster)" \
	run-shell -b "$(popup "")"
muster_bind agents "$(opt @muster_key_agents a)" "agent picker (muster)" \
	run-shell -b "$(popup "--mode agents ")"
muster_bind last "$(opt @muster_key_last g)" "last session (muster)" \
	run-shell -b "$exe last"
muster_bind root "$(opt @muster_key_root T)" "session at pane cwd (muster)" \
	run-shell -b "$exe connect --pane '#{pane_id}'"
