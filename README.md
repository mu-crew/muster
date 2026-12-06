# muster

`muster` is a session picker for tmux and [Rex](https://www.superlogical.com/rex).
One fzf popup lists pinned sessions, live tmux and Rex sessions, zoxide
directories and a directory scan. Pick a row and muster switches to that
session, creating it in the directory first if needed. With
[murmur](https://github.com/mu-crew/murmur), the same popup also lists coding
agents and jumps to them.

What you get:

- one popup for pinned sessions, live sessions, zoxide and a scan under `$HOME`
- session reuse by directory (real path), with name collisions kept apart
- jump to the last session, or a session rooted at the current pane's directory
- kill a session from the picker
- with murmur: each session's agent state (`crashed`, `error`, `blocked`,
  `done`, `working`, `waiting`; `idle` is only counted), attention rows and an
  agents view
- with Rex: the same picker in a Rex pane, Rex sessions next to tmux ones,
  and Enter crossing between them (a tmux session opens in a Rex tab, a new
  project becomes a named Rex session)

What it is not:

- not a tmux session manager or restorer: it creates and switches sessions,
  and leaves saving and restoring them to your tmux setup
- not a replacement for murmur's state collection: it only reads what murmur
  publishes
- no agent control beyond jumping to an agent
- no runtime dependencies beyond tmux, fzf and Python; murmur and Rex are
  optional

On vtmux >= 3.8-rc3 (`set -s vtmux-program-status on`) the state column is
native, read from `#{session_program_state}`. On vanilla tmux 3.8, which drops
OSC 7501, the picker, zoxide, root-dir, kill and last-session all work; the
state column is blank and local agents do not appear in `prefix a`. murmur 3.x
sees no local panes there; murmur 2.x (branch `release/2.x`) is the clean out.

## Install

Needs tmux 3.2+ (or vtmux), Python 3.11+ and
[fzf](https://github.com/junegunn/fzf) 0.46+.
[zoxide](https://github.com/ajeetdsouza/zoxide), [fd](https://github.com/sharkdp/fd)
and [eza](https://github.com/eza-community/eza) are used when present.
[murmur](https://github.com/mu-crew/murmur) (agents view, jumps to agents on
other hosts) and [Rex](https://www.superlogical.com/rex) are optional.

With npm (or Nix), the `muster` command goes on PATH (for Rex panes and scripts too),
and `npm update -g @mu-crew/muster` (or `nix profile upgrade`) is the only update step:

```sh
npm install -g @mu-crew/muster
# or: nix profile add github:mu-crew/muster (also exposes overlays.default)
```

In tmux or vtmux, bind the keys from that same install by adding this to
`~/.tmux.conf` (after any `@muster_key_*` options):

```tmux
run-shell "muster bind"
```

Or, instead of `muster bind`, use [TPM](https://github.com/tmux-plugins/tpm).
It binds the keys from its own checkout, not from the npm install, so then
two copies of muster exist; prefer `muster bind` if you installed with npm:

```tmux
set -g @plugin 'mu-crew/muster'
```

Without npm or TPM, clone the repo and add
`run-shell ~/path/to/muster/muster.tmux` to `~/.tmux.conf`.

Releases are git tags and npm versions. Pin one with
`npm install -g @mu-crew/muster@X.Y.Z` (or `set -g @plugin
'mu-crew/muster#vX.Y.Z'` with TPM).

## Upgrading from tsesh

muster is tsesh, renamed in 3.0.0 (the repo was `tmux-session-picker`):

- the binary is `muster` (was `tsesh`), the entry point `muster.tmux`, and the
  npm package `@mu-crew/muster`
- tmux: replace `set -g @plugin 'mu-crew/tmux-session-picker'` with
  `run-shell "muster bind"` (or, with TPM, `set -g @plugin 'mu-crew/muster'`),
  and point any binding that ran `tsesh` at `muster`
- environment variables `TSESH_*` are `MUSTER_*`
- tmux options `@tsesh_key_*` are `@muster_key_*`
- the state directory is `$XDG_STATE_HOME/muster` (cached views are rebuilt)
- the config is `~/.config/muster/config.toml`; the old
  `~/.config/tsesh/config.toml` (and `~/.config/tmux/tms.toml`) are still read,
  with a warning to move them

## Leaving TPM

If you installed muster as a TPM plugin, switch to the npm install:

1. `npm install -g @mu-crew/muster`.
2. In `~/.tmux.conf`, remove `set -g @plugin 'mu-crew/muster'` (or the old
   `mu-crew/tmux-session-picker`) and add `run-shell "muster bind"`. Sourcing
   `mu-crew.conf` runs it for you.
3. Reload tmux (`tmux source-file ~/.tmux.conf`). `muster bind` rebinds
   `prefix s` / `a` / `g` / `T` to the npm install.
4. Remove the old plugin directory: run `~/.tmux/plugins/tpm/bin/clean_plugins`,
   or delete `~/.tmux/plugins/tmux-session-picker`.
5. Rename `TSESH_*` environment variables to `MUSTER_*` and `@tsesh_key_*`
   tmux options to `@muster_key_*`. The old names are ignored without a warning.
6. Move `~/.config/tsesh/config.toml` (or `~/.config/tmux/tms.toml`) to
   `~/.config/muster/config.toml`. The old paths still work, with a warning.
7. Remove any PATH entry for `~/.tmux/plugins/tmux-session-picker/bin`, in your
   shell or Rex config. Use npm's global bin directory (`$(npm prefix -g)/bin`).
8. Delete `~/.local/state/tsesh`. It is a cache that muster rebuilds.

## Keys

| Key | Does |
| --- | --- |
| `prefix s` | Picker popup (`@muster_key_pick`) |
| `prefix a` | Picker popup, agents view (`@muster_key_agents`) |
| `prefix g` | Last session (`@muster_key_last`) |
| `prefix T` | Session rooted at the current pane's directory (`@muster_key_root`) |
| `ctrl-a` / `ctrl-s` / `ctrl-f` | All / sessions / find view |
| `ctrl-g` | Agents view; again: show or hide crew agents |
| `ctrl-x` | Kill the highlighted tmux or Rex session (not the tmux session you are in); on an agent, dismiss its crash |
| `ctrl-/` | Show or hide the preview |
| `tab` / `shift-tab` | Down / up |
| `enter` | Switch to the row (creating the session if needed) or jump to the agent |
| `esc` / `ctrl-c` | Abort |

Set an option to move a key, or to `""` to unbind it.

## Rex

Run `muster pick-and-connect` in a Rex pane, or bind it in a floating layer:
[mu-crew/dotfiles](https://github.com/mu-crew/dotfiles) does that with
`cmd+b s` (picker) and `cmd+b a` or `cmd+j` (agents), matching `prefix s` and
`prefix a`. Rex sessions are listed only when a Rex.app runs on this machine
and is connected to its Rex server, since nothing else can show one. Showing a
session (`rex do`) needs Remote Control enabled in Rex.app under Settings >
General. Details are in [docs/rex.md](docs/rex.md).

## More

- [docs/keys-and-views.md](docs/keys-and-views.md): keys, options, views, row
  markers and the command line
- [docs/agents.md](docs/agents.md): murmur integration, agent rows, the agents
  view, safety rules and `--client`
- [docs/config.md](docs/config.md): `config.toml`, environment variables,
  layout and columns, preview, theme
- [docs/sessions.md](docs/sessions.md): session rows, reuse by path, name
  collisions, kill, last, server lifetime
- [docs/rex.md](docs/rex.md): Rex session rows, what Enter does from tmux and
  from Rex, agents, opening muster in Rex
- [docs/development.md](docs/development.md): gates, uv pins, tests, releasing
- [CHANGELOG.md](CHANGELOG.md) and [RELEASING.md](RELEASING.md)

---

Part of [mu-crew](https://github.com/mu-crew). Written mostly by AI coding agents, with a human reviewing what ships, and built for running them.
