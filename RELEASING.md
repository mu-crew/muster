# Releasing

muster is on npm as `@mu-crew/muster`, and TPM installs from git. A release is a tag plus an npm publish.

1. Make sure `main` has everything and is clean.
2. Bump `VERSION` in `bin/muster` and `"version"` in `package.json` to the same
   SemVer number.
3. In `CHANGELOG.md`, rename `## [Unreleased]` to `## [X.Y.Z] - YYYY-MM-DD` and
   add a fresh empty `## [Unreleased]` above it.
4. Run the full gate (see Gates in [docs/development.md](docs/development.md#gates)):

   ```sh
   uv run --frozen python -m unittest discover -s tests && uv run --frozen ruff check . && uv run --frozen ruff format --check . && uv run --frozen ty check
   ```

5. Check the package contents and that `muster --version` matches
   `package.json`:

   ```sh
   npm pack --dry-run
   ./bin/muster --version
   ```

6. Commit: `muster: release X.Y.Z`.
7. Tag it, annotated: `git tag -a vX.Y.Z -m "muster X.Y.Z"`.
8. Push the commit and the tag: `git push && git push origin vX.Y.Z`.
9. Publish to npm: `npm publish --access public`.

Users pin a release with TPM:

```tmux
set -g @plugin 'mu-crew/muster#vX.Y.Z'
```

or with npm: `npm install -g @mu-crew/muster@X.Y.Z`.

## Compatibility with murmur

muster detects murmur's abilities by probing them (a command that succeeds, a
field that is present), never by comparing version numbers. A release note only
needs to say which murmur features it can use.
