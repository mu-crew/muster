# Config

Optional. Without a config file muster lists live sessions, zoxide and the scan
with sensible filters. Copy [examples/config.toml](../examples/config.toml) to
`~/.config/muster/config.toml` (`$XDG_CONFIG_HOME/muster/config.toml`, or the
file `$MUSTER_CONFIG` names) to pin sessions or change the filters. If that
file does not exist (and `$MUSTER_CONFIG` is unset), muster reads the
pre-3.0 `~/.config/tsesh/config.toml`, else the older `~/.config/tmux/tms.toml`,
and prints a warning to move it.

## Config keys

All keys are optional; the example file sets some of them to other values than
the defaults.

| Key | Default | Meaning |
| --- | --- | --- |
| `find_max_depth` | `2` | How deep the find view's scan goes below `$HOME` (non-negative integer) |
| `preview_command` | `eza --all --git --icons --color=always {path}` if `eza` is installed, else `ls -la {path}` | Directory preview; `{path}` is the shell-quoted directory |
| `live_session_threshold` | `0` | Open the all view as the sessions view once at least this many sessions are live; `0` disables |
| `fzf_exact` | `true` | Query tokens match as literal substrings (prefix a token with `'` for fuzzy); `false` is classic fzf fuzzy matching |
| `blacklist` | `.cache`, `.config`, `.local`, `Library`, `tmp` | Path segments that hide a directory and everything under it |
| `noisy_basenames` | `node_modules`, `target`, `dist`, `build`, `.git` | Directory names that are never offered |
| `[[sessions]]` | none | Pinned sessions: `name` and `path` (required), `startup` (typed into the first pane), `split` (`""`, `"vertical"` or `"horizontal"`) |

## Environment variables

`MUSTER_MURMUR` names the murmur to run (default `murmur` on `PATH`) and
`MUSTER_MURMUR_TIMEOUT` its time limit in seconds (default 1).
`MUSTER_REX` names the `rex` to run (default `rex` on `PATH`; empty turns Rex
support off, see [rex.md](rex.md)).
`MUSTER_CONFIG` names the config file (see above).
`MUSTER_TMUX_SOCKET_PATH` / `MUSTER_TMUX_SOCKET_NAME` point muster at another
tmux server; they exist for the tests. The tests also read `MUSTER_FAST=1` (the
fast gate, see [development.md](development.md)); `bin/muster` does not.
`MUSTER_PICKER_DIR`, `MUSTER_CURRENT_PANE` and `MUSTER_CURRENT_SESSION` are set
by muster itself for the picker's own reloads and previews; do not set them.
The cache and last-session state live in `$XDG_STATE_HOME/muster`
(`~/.local/state/muster`).

## Layout and columns

The picker fits its columns to the popup. The preview sits right of the list
from 120 columns, below it from 80, and starts hidden under 80 (`ctrl-/` shows
it). The name column grows from 16 to 40 cells with the list; a long name keeps
its last part whole and shortens the start (`projects/te…/demo`), and a long
path keeps its end (`…ects/team/demo`).
On a narrow list the window counts go first, then the path. Widths are counted
in terminal cells, so wide (CJK) names keep the columns aligned. Resizing the
popup lays the list out again.

## Preview

The preview of a live session lists every window (active marker, index, agent
state, name, pane count, directory) above the active pane's contents.

## Theme

Catppuccin Mocha, hardcoded in `bin/muster` between `THEME BEGIN` / `THEME END`
markers so a local theme generator can rewrite them.
