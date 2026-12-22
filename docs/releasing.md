# Releasing

Releases are prepared automatically, but nothing is published until a maintainer approves it.

## Make a release

1. Choose the version (see below). In a pull request:
   - set it in `pyproject.toml` and in `__version__` in every template's `code.py`
   - in `CHANGELOG.md`, change the "Unreleased" heading to the version and date, such as `## 1.1.0 - 2027-01-31`
   - run `uv lock`
2. Merge the pull request. When CI passes on `main`, the [Release workflow](https://github.com/ageagainstthemachine/CircuitPython-Program-Templates/actions/workflows/release.yml) builds the downloads and waits.
3. Open the waiting run. Read the release notes in its summary, download the "release" artifact, and try the template on a real board. The automatic tests cannot do that part.
4. Select **Review deployments**, then approve or reject.

After approval, the workflow creates the version tag and publishes the files you tried. If you reject it, nothing is published. Fix the problem and merge it, and a new run will wait for approval.

If more changes are merged while a release waits, the newer run replaces it.

## Choose the version

All templates share one version, such as `1.4.2`:

- **First number:** people must change their program or settings when they update, or a CircuitPython version is no longer supported.
- **Second number:** something was added, such as a setting or a template.
- **Third number:** only fixes.

Changes that users do not notice, such as documentation or tests, do not need a release.

## Rehearse

On the workflow's page, select **Run workflow** and leave "Rehearsal" ticked. It goes through every step, including approval, but publishes nothing.

## Update the libraries

The versions of the libraries in the downloads are set in [`tools/build_release.py`](../tools/build_release.py), with checksums. Check for updates before each release.

## What enforces this

- Only the people listed under **Settings > Environments > release** can approve, and only for `main`. The workflow stops if nobody is listed.
- `main` only accepts pull requests where "CI passed" is green.
