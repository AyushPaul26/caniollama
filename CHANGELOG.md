# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Fixed
- Registry: include validated PR submissions without an ID in file-backed queries and log skipped malformed files.

## [0.1.7] - 2026-12-23
### Fixed
- An invalid chat response from Ollama counts as one failed case instead of crashing the whole run.
- `caniollama check` shows a short error and exits with code 1 when Ollama's models can't be listed.
- Registry: `latest_suite_version` orders versions numerically, so `1.10.0` comes after `1.9.0`.
- Docs: the API guide and README examples match the registry's real responses.

## [0.1.6] - 2026-12-23
### Added
- `caniollama --version`.
### Fixed
- A model that isn't pulled now gives a clear error and exit code 1. It was reported as "rejected by backend" and could be submitted to the registry.
- Only Ollama's "does not support tools" error counts as "rejected by backend"; other request errors are reported as "error / timeout".
- `caniollama check <model>` shows and submits the model's quantization instead of "unknown".

## [0.1.5] - 2026-12-23
### Changed
- Registry: `X-Forwarded-For` is ignored unless `COMPAT_REGISTRY_TRUST_FORWARDED_FOR=true`. Self-hosters behind a reverse proxy should set it (already set for Vercel and `deploy/docker-compose.yml`).
- Registry container image now uses Python 3.13.
### Fixed
- Registry: submission timestamps without a timezone are treated as UTC.
- Registry: `case_results` is limited to 50 cases with IDs of up to 100 characters.

## [0.1.4] - 2026-11-07
### Changed
- Default registry URL is now `https://registry.caniollama.ghimireanjal.com.np` (the old `registry.caniollama.dev` never resolved, so `--submit` always failed).
### Fixed
- `caniollama --version` and the registry's `/health` reported `0.1.0`; the version now comes from package metadata.
### Added
- Postgres storage backend, used automatically when `DATABASE_URL` is set.
- Vercel deployment (`compat-registry/api/index.py`, `vercel.json`) for the public registry, backed by Neon Postgres.
- `compat-registry/deploy/`: Docker Compose + Caddy (automatic HTTPS) for self-hosting.
- Root CI (lint, type check, tests with coverage), CodeQL, Dependabot, docs site.
- Build provenance attestations for PyPI and container releases.

## [0.1.3] - 2026-08-09
### Fixed
- Clean release; Dockerfile no longer depends on `uv.lock`.

## [0.1.0] - 2026-08-09
### Added
- Initial CLI: `caniollama check [model]`
- Fixed test suite v1.0.0: single tool, 5-tool selection, no-tool control, multi-turn tool result
- Opt-in, metadata-only submission to the registry

[Unreleased]: https://github.com/AnjalLLL/caniollama/compare/v0.1.7...HEAD
[0.1.7]: https://github.com/AnjalLLL/caniollama/compare/v0.1.6...v0.1.7
[0.1.6]: https://github.com/AnjalLLL/caniollama/compare/v0.1.5...v0.1.6
[0.1.5]: https://github.com/AnjalLLL/caniollama/compare/v0.1.4...v0.1.5
[0.1.4]: https://github.com/AnjalLLL/caniollama/compare/v0.1.3...v0.1.4
[0.1.3]: https://github.com/AnjalLLL/caniollama/compare/v0.1.0...v0.1.3
[0.1.0]: https://github.com/AnjalLLL/caniollama/releases/tag/v0.1.0
