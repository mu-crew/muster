# Keys and views

## tmux keys

| Prefix + | Does | Option |
| --- | --- | --- |
| `s` | Picker popup | `@muster_key_pick` |
| `a` | Picker popup, agents view | `@muster_key_agents` |
| `g` | Last session | `@muster_key_last` |
| `T` | Session rooted at the current pane's directory | `@muster_key_root` |

Set an option before TPM or `muster bind` runs to move a key, or to `""` to leave it unbound.
Sourcing `muster.tmux` again after a change releases the key it bound before
(unless you have rebound that key yourself).
[mu-crew/dotfiles](https://github.com/mu-crew/dotfiles) sets these for you from
its own `@mu_crew_key_session_*` options, so configure them there if you use it.

```tmux
set -g @muster_key_pick 'f'
set -g @muster_key_last ''
```

## Inside the picker

| Key | Does |
| --- | --- |
| `ctrl-a` | All view: pinned, live, agents needing attention, zoxide (the default) |
| `ctrl-s` | Sessions view: pinned and live sessions |
| `ctrl-g` | Agents view; again in the agents view: show or hide crew agents |
| `ctrl-f` | Find view: directory scan under `$HOME` |
| `ctrl-x` | Kill the highlighted session (tmux or Rex session rows; refuses the tmux session you are in); on a crashed agent, dismiss the crash |
| `ctrl-/` | Show or hide the preview |
| `tab` / `shift-tab` | Down / up |
| `enter` | Switch to the row, creating the session first if needed, or jump to the agent |
| `esc` / `ctrl-c` | Abort |

The first column marks where you are: `◆` is the session (and, in the agents
view, the agent pane) of the client that opened the picker, and `◇` is a
session another client has attached.

## Opening from the cache

The popup first shows the rows that the last open of the same view left
behind, then replaces them with a fresh list as soon as it is ready. The fresh
list is usually ready within a few hundred milliseconds, or as soon as murmur
answers. It keeps your query, and you can type and move at once. A view key or
`ctrl-x` pressed before it arrives keeps the list it asked for. If you press Enter before the fresh list
arrives, the popup closes and muster looks the row up again in a fresh list: it
acts on the row as it is now, or says the row is gone. The cache lives in
`$XDG_STATE_HOME/muster/views/` (`~/.local/state/muster/views/`). There is one
file per view, tmux server, popup width and muster version. A first open, or an
open at a new width, lists fresh rows as before.

## Command line

`muster` also works on its own, outside a popup: `muster pick-and-connect`
(from npm, or `bin/muster` in a clone). Its commands are `pick-and-connect`,
`picker` (prints the chosen row), `list` (prints the rows), `connect TARGET`
(a session name or a directory; `--pane` uses a tmux pane's directory, as
`prefix T` does), `last`, `kill` and `bind` (binds the tmux keys; see the
README).

`muster list|picker|pick-and-connect --mode` takes `all`, `sessions`, `find` or
`agents`; `muster list --mode agents --crew` includes crew agents. `muster last`
says "muster: no previous session" in tmux when there is none, and
`muster kill --kind=tmux --session-id='$N'` is `ctrl-x` from a shell.
`muster --help` lists the commands. `muster --version` prints the version.

See [sessions.md](sessions.md) for what each session row shows and how
picking a directory finds its session, and [agents.md](agents.md) for the
agents view.
