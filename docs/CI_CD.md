# CI/CD pipeline

The repository uses GitHub Actions for validation, security analysis, source packaging, and gated releases. The pipeline is designed for the current bounded local MVP. It does not deploy a network, publish a container, or claim production consensus.

## Pipeline stages

### Pull requests and pushes to `main`

`.github/workflows/ci.yml` runs these jobs:

1. **Metadata** resolves the Python version matrix and project version.
2. **Static validation** installs the package, compiles Python sources, checks whitespace, and validates project metadata.
3. **MVP tests** run the supported `tests.test_local_mvp` suite on Python 3.11, 3.12, and 3.13. The optimized-chain demo also runs as a smoke test.
4. **Dependency audit** runs `pip-audit` against the declared Python project.
5. **CodeQL** analyzes Python and JavaScript/TypeScript sources.
6. **Package** creates a source archive after successful validation on `main`.

The jobs use least-privilege permissions. Pull request runs are isolated through a concurrency group, so a newer commit cancels obsolete runs.

## Releases

`.github/workflows/release.yml` validates a semantic-version tag such as `v0.2.0`, creates a source archive, and publishes a GitHub Release. The publish job uses the `release` environment.

Configure required reviewers for the `release` environment in repository settings before using the release workflow. Without environment approval, validation can complete but publishing remains blocked.

A release can be started by pushing a version tag or by manually dispatching the workflow with an existing semantic-version tag. The workflow does not deploy infrastructure or distribute a production network.

## Dependabot

`.github/dependabot.yml` checks Python dependencies weekly and GitHub Actions monthly. Updates are grouped to reduce pull-request noise. Dependabot does not replace review or the CI security gate.

## Known test boundary

The default CI path runs the supported local MVP tests. The repository also contains older tests that currently reference stale modules or contain pre-existing syntax problems. The full legacy suite is available only through manual workflow dispatch with `run_full_legacy_suite=true`, so those failures remain visible without blocking routine development.

## Maintainer checklist

Before merging code:

- Confirm the CI matrix is green.
- Review CodeQL and dependency-audit artifacts.
- Run the local MVP tests and smoke demo.
- Keep changes compatible with the documented single-node, in-memory scope.
- Update the README or architecture documentation when behavior changes.

Before publishing a release:

- Update the project version and changelog.
- Create and push an annotated `vMAJOR.MINOR.PATCH` tag.
- Confirm the release environment has an approving reviewer.
- Review the generated source archive before publishing.
