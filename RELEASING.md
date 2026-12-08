# Releasing

Both packages are published by [`.github/workflows/release.yml`](.github/workflows/release.yml)
when a GitHub release is published. No token is stored anywhere: npm and PyPI trust that workflow
through trusted publishing (OpenID Connect), and npm attaches a provenance statement that links
the package on the registry to the commit and the workflow run that built it.

The workflow first checks that the tag, `js/package.json` and `python/pyproject.toml` carry the
same version, builds the data, runs the conformance table, the README check and the parity fuzz,
then publishes the very files it tested.

## Once, before the first release

1. **PyPI.** On pypi.org, *Your account*, *Publishing*, add a pending publisher: project
   `slurguard`, owner `TristanUlrich`, repository `slurguard`, workflow `release.yml`, environment
   `pypi`. The project is created by the first publish; nothing needs uploading by hand.
2. **npm.** npm cannot trust a workflow for a package that does not exist yet, so the first
   version is published once from a maintainer's machine, with two-factor authentication:

   ```console
   $ python3 tools/build_data.py
   $ cd js && npm login && npm publish --access public
   ```

   Then on npmjs.com, *slurguard*, *Settings*, *Trusted publishing*: GitHub Actions, owner
   `TristanUlrich`, repository `slurguard`, workflow `release.yml`, environment `npm`, and leave
   *Allow npm publish* unchecked: the workflow only stages a version (`npm stage publish`), and it
   goes public when a maintainer approves it with two-factor authentication. In the same page, set
   *Publishing access* to require two-factor authentication and disallow tokens.
3. **GitHub.** In the repository settings, *Environments*, create `pypi` and `npm`, each with
   the maintainer as required reviewer: a release then waits for one click before it goes out.

## Each release

1. Update `version` in `js/package.json`, `python/pyproject.toml`, and the fallback in
   `python/slurguard/__main__.py`; move the *Unreleased* part of `CHANGELOG.md` under the version.
2. Commit, push, and wait for the `ci` workflow to pass.
3. Create a GitHub release with the tag `v` + version (`v0.2.0`). The `release` workflow runs,
   waits for approval of the two environments, publishes on PyPI and stages on npm.
4. On npmjs.com, *slurguard*, *Staged Packages*, approve the staged version (or run
   `npm stage approve <id>`); it is checked against the GitHub release before approval.

A data-only change is a release like any other: `slurguard --version` prints the data version
next to the package version, so a verdict can always be traced back to the list that gave it.
