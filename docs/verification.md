# Verification record

## Package metadata

Home Assistant 2026.10.3 has Python floor `>=3.14.2`.
Source: https://pypi.org/pypi/homeassistant/2026.10.3/json, field `info.requires_python`.

The standalone package test ran before package metadata was available:

```sh
cd $WORKSPACE/assist-live-server && uv run --no-project --with pytest pytest tests/test_package.py -q
```

Result: `ModuleNotFoundError: No module named 'assist_live_client'`. Date: 2026-10-24.

## Package checks

Command:

```sh
cd $WORKSPACE/assist-live-server && uv sync --locked && uv run pytest tests/test_package.py -q && uv run python tools/check_bootstrap.py
```

Result: `1 passed` and `PASS server bootstrap`. Date: 2026-10-24.

Command:

```sh
cd $WORKSPACE/assist-live-server && uv run python -c "import assist_live_server, assist_live_client; print('import ok')"
```

Result: `import ok`. Date: 2026-10-24.

Command: `cd $WORKSPACE/assist-live-server && uv tree`.

Result: the workspace root lists the server and client. The client has no dependencies. Date: 2026-10-24.

## Formatting and lint

Command: `cd $WORKSPACE/assist-live-server && uvx ruff format --check . && uvx ruff check .`.

Result: `14 files already formatted` and `All checks passed!`. Date: 2026-10-24.

## Documentation checks

The ASD-STE100 checker reported no findings. Date: 2026-10-24.

## Repository checks

The Git root check printed `PASS own Git root`. Date: 2026-10-24.

The public-file checker read 22 files. It found 0 private-denylist terms, 0 absolute home paths, and 0 RFC1918 addresses. Date: 2026-10-24.

The package test also ran from the client directory:

```sh
cd $WORKSPACE/assist-live-server/client && uv run pytest ../tests/test_package.py -q
```

Result: `1 passed`. Date: 2026-10-24.

Dependency checks rejected `tensorflow`, `huggingface-hub`, and `faster-whisper` with `FAIL client model-runtime dependencies`. They accepted `pydantic-model` and printed `PASS server bootstrap`. The missing app descriptor check printed `FAIL app descriptor`. Date: 2026-10-24.

The checker import test printed `PASS importable checker` and did not start package checks. A failure-collection probe printed 10 named `FAIL` lines to stdout. It printed no traceback. Date: 2026-10-24.

## Deferred checks

There are no protocol contract tests at this time. CI builds the client and server packages.
It installs the client wheel alone and checks that there is no server module.
Type checks and unit tests stop on warnings. HA runtime tests and HACS validation belong to the integration repository.

## Review of all three repositories

On 2026-10-24, the review checked `assist-live`, `assist-live-server`, and `assist-live-esphome` for cross-repository contracts and convention drift.
It also checked comment and prose hygiene and privacy across history.
Result: the server documents did not follow the shared conventions.
This change makes the repository documents follow the shared conventions.
It also gives the bootstrap checker a main entry point, complete failure reporting, stdout results, and a Python-floor check.

A static analysis snapshot reported 0 errors, 0 warnings, 0 info, and 0 hints across 5 source files. Date: 2026-10-24.

## Asset license policy

The asset gate checks included files and startup downloads.
The ESPHome source stays external to the Apache server image and this policy.

The manifest accepts an asset list or an object with an `assets` list.
The object sets `release_root` relative to the manifest directory.
`image_inventory` and `download_plan` are asset-ID lists or file paths.
These paths are relative to the release root. Each file contains a JSON asset-ID list.

A null image inventory means that there is no image inventory. The gate prints `NOT CHECKED image inventory`.
It does not claim an image check in that state.

Each model, voice, runtime, phonemizer, tokenizer, and voice-data part must have its own record or a nested `components` record.
Each included record must have these fields:

- `id`, `kind`, and `status: confirmed_included`.
- An HTTPS `url` with the immutable `revision`, and a 64-digit `sha256`.
- An approved SPDX `license` and pinned `license_sources` for the file.
- `redistribution: true`, `download: included` or `startup`, and non-empty `attribution`.
- Relative artifact `paths` and an explicit `components` list, empty if there are no parts.

Approved licenses are `Apache-2.0`, `MIT`, `BSD-2-Clause`, `BSD-3-Clause`, `CC0-1.0`, and `CC-BY-4.0`.
Other licenses stop the release. This includes unknown, non-commercial, and no-derivatives terms and GPL, AGPL, or LGPL components.

Each source URL must contain its own pinned revision or package version.
A badge URL is not a license grant.
The gate checks the recorded facts. A rights investigation must check the source text before the manifest includes the record.

The gate checks SHA-256 against each available local artifact. A startup downloader must check that hash before it uses a downloaded file.
An image or download-plan ID without an included record stops the release.
The release-tree check stops on model, audio, or runtime files with no manifest record.
It does not include development environments, caches, or build output. The image inventory must list all image assets.

A provider configuration starts when `server/assist_live_server/providers/` contains a Python module other than `__init__.py`.
The check includes subdirectories.
After that signal, a release must have one or more included assets and a non-null image inventory.
An empty included-asset list is satisfactory only before that signal.
Provider changes must list all transitive parts and update the inventory and download plan.

`confirmed_blocked_absent` records must have paths to check and `download: none`.
The gate checks those paths in the release tree.
It examines runtime source and package metadata for the asset ID, URL, and listed identifiers.
It also checks the image inventory and the download plan. Tests and rights documents are not runtime inputs.

Unconfirmed artifact hashes and revisions can stay empty for blocked assets.
Their `license_sources` must contain source text and a clear scope, with or without a file-level grant.
Those records are not permission to supply the assets.

Piper has a `confirmed_blocked_absent` record.
Smart Turn v3.2 has a `confirmed_included` record and a planned startup download.
Its ONNX file has a pinned revision, SHA-256, and file-level BSD-2-Clause sources.
There is no startup downloader or server image at this time.

Asset tests ran before the checker was available:

```sh
cd $WORKSPACE/assist-live-server && uv run pytest tests/test_asset_gate.py -q
```

Result: `ModuleNotFoundError: No module named 'tools'`, `4 failed`. Date: 2026-10-24.

## CI and release boundaries

`task check` runs formatting, lint, type checks, unit tests, package checks, asset checks, and the default Gitleaks rules.
The project sets Ruff rule groups `E`, `F`, `W`, `I`, `B`, and `UP`, with target `py314` from the recorded Python floor.
Mypy checks the server, client, and tools. Pytest stops on warnings.

## Client dependency range

The client accepts `aiohttp` versions from 3.14.4 to less than 4. The server keeps its pinned dependency.

The dependency guard reported a failure before the metadata change because the client requirement was `aiohttp==3.14.5`. The assertion was `assert aiohttp.specifier.contains("3.14.4")`. Date: 2026-10-25.

The guard reported success after the metadata change. The wheel installed with `aiohttp==3.14.4` on Python 3.14.2. A client import, `TurnOpen` construction, and a `parse_json` and `encode_control` cycle completed. The client-only tests do not include this import and protocol smoke test.

Dry-run resolution with the wheel and Home Assistant 2026.10.1 on Python 3.14.2 selected `aiohttp==3.14.4`. Dry-run resolution with Home Assistant 2026.10.3 selected `aiohttp==3.14.5`. Date: 2026-10-25.
The Pyright client import path stays. Pyright and Mypy also have server and repository import paths.

CI runs the same named tasks. `ci-complete` is the single mandatory check.
It runs after each other `job`, also on failure.
A result other than `success`, such as `skipped` or `cancelled`, stops the check.
Tests parse the workflow and run its last check with each result value.

The contract check builds the two wheels and source packages in temporary directories.
It installs each wheel in an isolated environment and imports it from an external directory.
The client check also refuses a server module in the client wheel or environment.
These are package-boundary checks, not protocol compatibility claims.

The two release workflows accept manual dispatch only.
Their first step checks `vars.ASSIST_LIVE_RELEASES_APPROVED == 'true'`.
The repository `variable` is not set. The operator sets it only after explicit publication approval.

### Release metadata

Release-please uses manifest mode for the server and client, with different component tags.
Only its `job` has write permissions, for release metadata and pull requests.
The artifact workflow checks the server and client in isolated `jobs` in runner temporary storage.
It uploads and publishes nothing. It has no PyPI or GHCR step.

## GitHub Actions pins

Each GitHub Actions step uses a full commit SHA. GitHub API tag records gave these pins on 2026-10-24:

| Action | Version | Commit SHA | Source command |
|---|---|---|---|
| `actions/checkout` | `v4.3.1` | `34e114876b0b11c390a56381ad16ebd13914f8d5` | `gh api repos/actions/checkout/git/ref/tags/v4.3.1` |
| `astral-sh/setup-uv` | `v7.1.2` | `85856786d1ce8acfbcc2f13a5f3fbd6b938f9f41` | `gh api repos/astral-sh/setup-uv/git/ref/tags/v7.1.2` |
| `go-task/setup-task` | `v1.0.0` | `0ab1b2a65bc55236a3bc64cde78f80e20e8885c2` | `gh api repos/go-task/setup-task/git/ref/tags/v1.0.0` |
| `actions/setup-go` | `v5.5.0` | `d35c59abb061a4a6fb18e82ac0862c26744d6ab5` | `gh api repos/actions/setup-go/git/ref/tags/v5.5.0` |
| `googleapis/release-please-action` | `v4.4.0` | `16a9c90856f42705d54a6fda1823352bdc62cf38` | `gh api repos/googleapis/release-please-action/git/ref/tags/v4.4.0` |

All five tag records point directly to commits. No annotated-tag step was necessary.
CI pins `uv` to `0.13.1`, Task to `3.45.5`, Go to `1.26.1`, Actionlint to `1.7.12`, and Gitleaks to `8.30.0`.

## Asset and CI checks

Command:

```sh
cd $WORKSPACE/assist-live-server && uv run pytest tests/test_asset_gate.py tests/test_ci.py -q && task check && uv run python tools/check_assets.py --manifest assets/manifest.json --release && gitleaks dir . --redact --exit-code 1
```

Result: `40 passed` for the asset and CI tests, and `41 passed` for all tests.
The output includes `PASS CI boundaries`, `PASS server bootstrap`, `PASS isolated client and server packages`, and `PASS asset licenses`.
Ruff reports `All checks passed!`. Mypy reports `Success: no issues found in 5 source files`.

Actionlint has no output. Gitleaks reports `no leaks found`. Date: 2026-10-24.

The image check reports `NOT CHECKED image inventory: no image inventory exists`.
There is no claim about a built image.

Command: `python3 -` with a temporary copy of the public release tree and five manifest mutations.

Result: the complete permissive test asset is satisfactory.
Each mutation stops the release: a missing hash, a non-commercial license, a badge-only source, a GPL startup runtime, and a blocked file in the tree.
Date: 2026-10-24.

The ASD-STE100 check reports 0 findings in this record and the pull request template.
The public-file self-scan reports 0 private terms, 0 absolute home paths, and 0 private network addresses.
The public-tree check reports `PASS history secrets commits=2` and `PASS public data matches=0`.
A static analysis snapshot reports 0 errors and 0 warnings across 10 source files. Date: 2026-10-24.

## Smart Turn input contract

The first input-window test ran before the probe module was available:

```sh
cd $WORKSPACE/assist-live-server && uv run pytest tests/test_probe_smart_turn.py -q
```

Result: `ModuleNotFoundError: No module named 'tools.probe_smart_turn'`, `1 failed`.
Date: 2026-10-24.

The input contract is eight seconds of mono audio at 16 kHz.
The probe keeps the last 128000 samples and adds `zero padding` on the left for shorter inputs.
`WhisperFeatureExtractor(chunk_length=8)` uses the prototype arguments.
The ONNX input is `input_features`, with shape `(1, 80, 800)` and dtype `float32`.
The extractor uses constructor defaults. It downloads no configuration or tokenizer.
No external tensor file is necessary for the model session.

## Smart Turn dependency metadata

The probe uses development dependencies only.
The server and client package dependencies do not change.
The client has no model-runtime dependencies.
`uv.lock` pins the probe dependencies, their transitive dependencies, and wheel SHA-256 values.

All new package requirements accept Python `3.14.2`. The `flatbuffers` field is empty.
The CI interpreter is Python `3.14.3`.

Source for each row: `https://pypi.org/pypi/<package>/<version>/json`, field `info.requires_python`.
Access date: 2026-10-24.
The check compared each requirement with Python `3.14.2` through `packaging.specifiers.SpecifierSet`.
Result: `PASS dependency floors packages=27`.

| Package | Version | `requires_python` |
|---|---|---|
| `annotated-doc` | `0.0.5` | `>=3.9` |
| `anyio` | `4.15.1` | `>=3.10` |
| `click` | `8.5.0` | `>=3.10` |
| `filelock` | `4.2.4` | `>=3.11` |
| `flatbuffers` | `25.12.19` | Empty |
| `fsspec` | `2026.9.0` | `>=3.10` |
| `h11` | `0.16.0` | `>=3.8` |
| `hf-xet` | `1.7.0` | `>=3.8` |
| `httpcore2` | `2.16.0` | `>=3.11` |
| `httpx2` | `2.16.0` | `>=3.11` |
| `httpx2-jsfetch` | `1.0` | `>=3.12` |
| `huggingface-hub` | `2.3.0` | `>=3.10.0` |
| `idna` | `3.20` | `>=3.9` |
| `markdown-it-py` | `4.2.0` | `>=3.10` |
| `mdurl` | `0.1.2` | `>=3.7` |
| `numpy` | `2.5.4` | `>=3.12` |
| `onnxruntime` | `1.31.0` | `>=3.11` |
| `protobuf` | `7.36.2` | `>=3.10` |
| `regex` | `2026.9.29` | `>=3.10` |
| `rich` | `15.0.0` | `>=3.9.0` |
| `safetensors` | `0.8.0` | `>=3.10` |
| `shellingham` | `1.5.4` | `>=3.7` |
| `tokenizers` | `0.23.3` | `>=3.10` |
| `tqdm` | `4.70.1` | `>=3.8` |
| `transformers` | `5.20.2` | `>=3.10.0` |
| `truststore` | `0.10.5` | `>=3.10` |
| `typer` | `0.27.3` | `>=3.10` |

Probe dependency license declarations:

- NumPy: `info.license_expression` is `BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0`.
  Source: https://pypi.org/pypi/numpy/2.5.4/json.
- ONNX Runtime: `info.license` is `MIT License`.
  Source: https://pypi.org/pypi/onnxruntime/1.31.0/json.
- Transformers: `info.license` is `Apache 2.0 License`.
  Source: https://pypi.org/pypi/transformers/5.20.2/json.

Mypy uses explicit package bases for the `tools` namespace.
This prevents duplicate module names when one tool imports a different tool.
The NumPy-only extractor uses no PyTorch model.
Its optional-framework advisory is not applicable to this use.
The upstream logging interface supplies `TRANSFORMERS_NO_ADVISORY_WARNINGS` for that condition.
Source: https://huggingface.co/docs/transformers/main_classes/logging.

## Smart Turn rights and cost

The file-level rights sources and cost table are in `docs/research/q5-smart-turn.md`.
The full BSD-2-Clause notice is in `THIRD_PARTY_NOTICES.md`.
The rights decision uses a pinned `model card` and the model project's full license text.
The project names the v3.2 model and explicitly includes model weights.
It supplies a URL for the pinned file's repository.
The downloaded bytes agree with the recorded SHA-256.

The measurement uses 100 local synthetic candidates after five warm-up candidates.
It reports process CPU time and wall time independently, for `feature extraction`, inference, and the total.
It records p50 and p90 for each phase and clock.
ONNX intra-op and inter-op `thread counts` are 1. Numerical-library `thread limits` are also 1.

This development host is not a validated target host.
There is no claim about correct model decisions or release performance.

Command:

```sh
cd $WORKSPACE/assist-live-server && uv run pytest tests/test_probe_smart_turn.py -q && uv run python tools/probe_smart_turn.py --record-decision --allow-blocked-absent --candidates 100 --report docs/research/q5-smart-turn.md && uv run python tools/check_assets.py --manifest assets/manifest.json --release
```

Result: `13 passed`, `PASS decision recorded`, `PASS included rights`, and `PASS asset licenses`.
The image check prints `NOT CHECKED image inventory: no image inventory exists`.
Date: 2026-10-24.

Command: `cd $WORKSPACE/assist-live-server && task check`.

Result: `22 files already formatted`, `All checks passed!`, `PASS CI boundaries`, and `54 passed`.
Mypy prints `Success: no issues found in 6 source files`.
The package checks print `PASS server bootstrap` and `PASS isolated client and server packages`.
The asset check prints `PASS asset licenses`. The `secret scan` reports `no leaks found`.
Date: 2026-10-24.

Command: `uv run --locked --python 3.14.3 pytest tests/ -q` with an isolated temporary environment.

Result: `54 passed`. The same command with the Python floor, `3.14.2`, also reports `54 passed`.
Date: 2026-10-24.

The ASD-STE100 checker reports 0 findings in this record, the research report, and the notices.
The public-file self-check reads 43 files and reports 0 private terms, 0 home paths, and 0 private addresses.
The public-tree check with `--history` reports `PASS own Git root`, `PASS history secrets commits=3`, and `PASS public data matches=0`.
A current Python analysis reports 0 errors and 0 warnings for the two changed Python files.
Date: 2026-10-24.

## Local synthesis rights test

The first rights test ran before the Kokoro checker was available:

```sh
cd $WORKSPACE/assist-live-server && uv run pytest tests/test_kokoro_licenses.py -q
```

Result: `ModuleNotFoundError: No module named 'tools.probe_kokoro_licenses'`, `1 failed`.
Date: 2026-10-24.

## Local synthesis package boundaries

The actual candidate packages cannot run in the server environment as packaged.
Version-specific PyPI metadata gives these requirements:

| Package | Version | `info.requires_python` | Source |
|---|---|---|---|
| `kokoro` | `0.9.4` | `<3.13,>=3.10` | https://pypi.org/pypi/kokoro/0.9.4/json |
| `misaki` | `0.9.4` | `<3.13,>=3.8` | https://pypi.org/pypi/misaki/0.9.4/json |

Access date: 2026-10-24.
The server floor is `>=3.14.2`. No package or Python-floor change follows from this inspection.
The repository checker uses the standard library only.
The root development group, server dependencies, client dependencies, and lock file stay unchanged.

The candidate inspection used an isolated Python `3.12` environment in scratch storage.
It installed `kokoro==0.9.4`, `misaki==0.9.4`, `torch==2.6.0+cpu`, and `transformers==4.51.3`.
The install resolver supplied the remaining declared dependencies.
The inspection installed no system package or runtime external to that scratch environment.

Commands, with `$PROBE` set to the isolated scratch directory:

```sh
uv venv --python 3.12 $PROBE/venv
uv pip install --python $PROBE/venv/bin/python --index-url https://download.pytorch.org/whl/cpu torch==2.6.0+cpu
uv pip install --python $PROBE/venv/bin/python kokoro==0.9.4 misaki==0.9.4 transformers==4.51.3
```

Result: the candidate and its declared English phonemizer dependencies installed in scratch storage.
The model, voice, and first-use G2P model loaded there. Date: 2026-10-24.

## Local synthesis first-use inspection

The inspection used `KPipeline(lang_code="a", trf=False, device="cpu")` and candidate voice `af_heart`.
The model download calls used Hugging Face revision `f3ff3571791e39611d31c381e3a41a3af07b4987`.
The model and voice loaded without synthesis. The inspection made no audio file.
All download caches stayed in scratch storage.

Downloads:

- `config.json`: `5abb01e2403b072bf03d04fde160443e209d7a0dad49a423be15196b9b43c17f`.
- `kokoro-v1_0.pth`: `496dba118d1a58f5f3db2efc88dbdc216e0483fc89fe6e47ee1f2c53f18ad1e4`.
- `voices/af_heart.pt`: `0ab5709b8ffab19bfd849cd11d98f75b60af7733253ad0d67b12382a102cb4ff`.
- `en_core_web_sm-3.8.0-py3-none-any.whl`: `1932429db727d4bff3deed6b34cfc05df17794f4a52eeb26cf8928f7c1a0fb85`.

The voice tensor shape was `(510, 1, 256)`.
The inspection tested the English out-of-dictionary fallback with synthetic text.
The active bundled eSpeak library reported version `1.52.0`.
Its SHA-256 was `b15ce0803b26254e8a0d088c6b9281a2637b2b02613147cc320cfdefaf2c3ccf`.

The installed loader source bytes agree with the pinned upstream source.
The wheel has no license file, although the loader source has an MIT license.
The loaded library and its data have GPL rights and Unicode data notices.
The data inventory includes 364 files, with individual SHA-256 values in scratch storage.
The manifest records the necessary English data digests and the complete tree digest.

The inspection also checked packaged Misaki dictionaries, `phonemizer-fork`, `num2words`, and spaCy model notices.
GPL and LGPL components stop inclusion in the image policy.
The unconfirmed voice and configuration scopes also stop inclusion.
The full source records are in `docs/research/q7-kokoro.md` and `assets/manifest.json`.

## Local synthesis release checks

The decision is `confirmed_blocked_absent`, with an explicit empty `kokoro_default_voices` allowlist.
No voice name, digest, or attribution can go into that allowlist without file-scoped rights for the complete necessary chain.
The release check also examines blocked paths, runtime source, image-inventory records, and the startup download plan.
No Kokoro component is in that plan. The Smart Turn record stays unchanged.

Command:

```sh
cd $WORKSPACE/assist-live-server && uv run pytest tests/test_kokoro_licenses.py -q && uv run python tools/probe_kokoro_licenses.py --record-decision --allow-blocked-absent --check assets/manifest.json --report docs/research/q7-kokoro.md && uv run python tools/check_assets.py --manifest assets/manifest.json --release
```

Result: `20 passed`, `PASS decision recorded`, `PASS blocked asset absent`, and `PASS asset licenses`.
The image check prints `NOT CHECKED image inventory: no image inventory exists`.
Date: 2026-10-24.

Command: `cd $WORKSPACE/assist-live-server && task check`.

Result: `25 files already formatted`, `All checks passed!`, `PASS CI boundaries`, and `74 passed`.
Mypy prints `Success: no issues found in 7 source files`.
The package checks print `PASS server bootstrap` and `PASS isolated client and server packages`.
The asset check prints `PASS asset licenses`. The `secret scan` reports `no leaks found`.
Date: 2026-10-24.

Command: `uv run --locked --python 3.14.3 pytest tests/ -q` with an isolated temporary environment.

Result: `74 passed`. The same command with Python `3.14.2` also reports `74 passed`.
Date: 2026-10-24.

The ASD-STE100 checker reports 0 findings in the research report, notices, and this record.
The public-file self-check reads 46 files and reports 0 private terms, 0 home paths, and 0 private addresses.
The public-tree check with `--history` reports `PASS own Git root`, `PASS history secrets commits=4`, and `PASS public data matches=0`.
Date: 2026-10-24.

## Voice detector rights test

Command: `cd $WORKSPACE/assist-live-server && uv run pytest tests/test_silero_license.py -q`.

Before the checker was available, the result was `ModuleNotFoundError: No module named 'tools.probe_silero_license'`, `1 failed`.
Date: 2026-10-24.

## Voice detector source and input contract

Command: `gh api repos/snakers4/silero-vad/tags --jq '[.[]|{name,sha:.commit.sha}]'`.

Result: tag `v6.2.3` names commit `5cd7945676eb32225748052e2e6a0580e4686a08`.
Date: 2026-10-24.

The selected file is `src/silero_vad/data/silero_vad.onnx` at that commit.
Its SHA-256 is `1a153a22f4509e292a94e67d6f9b85e8deb25b4988682b7e174c65279d8788e3`.
The file size is `2327524` bytes.
The `silero_vad-6.2.3-py3-none-any.whl` SHA-256 is `7b7f5436cfcb02fae583a05b512ea96467fd449fe54cb49a5e4f06c51a1e43b8`.
Its `silero_vad/data/silero_vad.onnx` member has the same model bytes.

PyPI metadata source: https://pypi.org/pypi/silero-vad/6.2.3/json .
Its `Requires-Python` is `>=3.8`, which includes the server floor `3.14.2`.
The checker uses the standard library only. No repository package or dependency changed.
The model and package stayed in scratch storage for inspection.
Access date: 2026-10-24.

The prototype names `silero_vad.onnx`, but its binary and source pin are not available.
Its byte identity stays `unverified`. This investigation selects a named release file for the rights check.
The installed ONNX Runtime `1.31.0` loaded the selected file and printed `PASS prototype ONNX input contract`.

Its actual inputs are `input: tensor(float)`, `state: tensor(float)`, and `sr: tensor(int64)`.
The state shape is `[2, null, 128]`. The sampling-rate input is scalar.
The embedded model metadata has no license statement.

## Voice detector license sources

The repository `LICENSE`, README body, package classifier, and attached package license state MIT.
README line `1` and wheel `METADATA` line `51` have badge alt text `License: CC BY-NC 4.0`.
The image URL says MIT and has the repository license as its `link target`.
The MIT and non-commercial claims stay unresolved for the selected model file.
The badge is not a file-license grant.

The repository and package license-text SHA-256 is `2e63e9a38b6e8fc0c7bc37ce174caca1862870856c6daf5697cfb785e925520b`.
The wheel metadata SHA-256 is `ff91344bc524cfe9970eabf27b7ec68e721aa32968079b0012b797803725b529`.
The investigation examined all textual package members for license statements.
Six license-related lines occur in `METADATA` and its attached `LICENSE`.
The package and selected model directory have no `model card`.
The manifest and research report keep each statement, source location, URL, and file digest.

The Silero rights records use only `license_sources`.
Each source has `kind`, `url`, `quote`, `revision_or_version`, and `file_binding`.
The `file_binding` has the selected model `path` and `sha256` in the same entry.
The checker reads the claims from `quote`. The earlier asset records stay unchanged.

## Voice detector clarification search

Commands:

```sh
gh search issues --repo snakers4/silero-vad license --json number,title,url --limit 10
gh search issues --repo snakers4/silero-vad 'CC BY-NC' --json number,title,url --limit 30
gh search issues --repo snakers4/silero-vad badge --json number,title,url --limit 30
gh search issues --repo snakers4/silero-vad commercial --json number,title,url --limit 30
gh api --paginate --slurp 'repos/snakers4/silero-vad/discussions?per_page=100'
gh api --paginate --slurp 'repos/snakers4/silero-vad/commits?path=README.md&per_page=100'
```

Results: `license=5`, `CC BY-NC=1`, `badge=0`, and `commercial=5`.
The discussion query gave `263` titles and bodies. The history query gave `108` root README commits.
The positive `license` results checked that the query could find known issues.
The investigation read nine issues and their comments, plus replies to the two related discussions.

The owner replies are about custom training, tuning, and conversion services.
No examined `OWNER` or `MEMBER` statement grants a license for this model file and revision.
Source URLs, dates, associations, and source statements are in `docs/research/q8-silero.md`.

The README rename led to the initial `silero-vad/README.md` path.
Its history has one commit: `56860ee673881e211ff2bda6f560cf9bc496575e`, dated `2020-11-23T10:28:37Z`.
The diff adds the non-commercial alt text with an AGPL image.
The `link target` is a different model project.
Commit `dbf3adf06046fee7caa4fef096974c1891b3440d`, dated `2020-11-23T10:42:52Z`, changes the image to MIT but keeps the alt text.

This history suggests inherited text. It supplies no license clarification for the selected model.

The historical AGPL image is not a license finding for the selected release.

The investigation made no upstream contact.
The research report has a proposed question for operator approval.
Access date: 2026-10-24.

## Voice detector release checks

Command:

```sh
cd $WORKSPACE/assist-live-server && uv run pytest tests/test_silero_license.py -q && uv run python tools/probe_silero_license.py --record-decision --allow-blocked-absent --check assets/manifest.json --report docs/research/q8-silero.md && uv run python tools/check_assets.py --manifest assets/manifest.json --release
```

Result: `31 passed`, `PASS decision recorded`, `PASS blocked asset absent`, and `PASS asset licenses`.
The image check prints `NOT CHECKED image inventory: no image inventory exists`.
Date: 2026-10-24.

Command: `cd $WORKSPACE/assist-live-server && task check`.

Result: `28 files already formatted`, `All checks passed!`, `PASS CI boundaries`, and `105 passed`.
Mypy prints `Success: no issues found in 8 source files`.
The package checks print `PASS server bootstrap` and `PASS isolated client and server packages`.
The asset check prints `PASS asset licenses`. The `secret scan` reports `no leaks found`.
Date: 2026-10-24.

Command: `uv run --locked --python 3.14.3 pytest tests/ -q` with an isolated temporary environment.

Result: `105 passed`. The same command with Python `3.14.2` also reports `105 passed`.
Date: 2026-10-24.

The ASD-STE100 checker reports 0 findings in this record, the research report, and the notices.
The public-file self-check reads 49 files and reports 0 private terms, 0 home paths, and 0 private addresses.
The public-tree check with `--history` reports `PASS own Git root`, `PASS history secrets commits=5`, and `PASS public data matches=0`.
The three earlier asset records are byte-identical. Their probes and the package metadata stay unchanged.
Date: 2026-10-24.

## Rights source record contract

All 16 asset and component records use one `license_sources` shape.
The six support-package records use the same shape.
Each entry has `kind`, `url`, `quote`, and `revision_or_version`.
It also has `file_binding` with `path` and `sha256`, or a non-empty `scope`.
The gate must find a non-empty `quote` from the cited source for included and blocked records.

An included record must have a license-text or model-card entry with the selected file SHA-256.
The download plan uses the same asset record and digest.
The source can have its own upstream-project revision, different from the model revision.
Its statement and file identity must be in the same entry.
`upstream_project` contains navigation only.
The gate refuses `evidence` and `license_claims` fields.

The source audit downloaded the pinned source files and package archives to temporary storage.
Each of the 45 source statements is one text segment from its cited source.
Package-archive fragments identify the source member.
The audit also checked dictionary bytes and the attached-license digests.

Command: `python $PROBE/audit_sources.py` against a saved initial manifest and the current manifest.

```text
PASS decision-bearing fields unchanged records=16
PASS canonical sources=45 quotes are contiguous verbatim source excerpts
PASS each fetched source digest and embedded dictionary digest verified
```

The compared fields include ID, status, license, revision, version, file SHA-256, URL, and download behavior.
Redistribution flags, the download plan, the default voice list, and the image inventory also stay unchanged.
Piper, Kokoro, and Silero stay blocked. Smart Turn stays included for the planned startup download.
Date: 2026-10-24.

## Shared source failure conditions

The new source-contract tests ran before the gate changes.

Command: `uv run pytest tests/test_asset_gate.py tests/test_probe_smart_turn.py -q`.

Result: `29 failed, 45 passed`.
The tests found missing source fields, legacy lists, and a missing file-digest bridge.
They also found report inputs that were not compatible.
They also found that corrupt cache recovery and saved-measurement use were not available.
The missing-quote test gave `AssertionError: assert False` before the check was available.
Date: 2026-10-24.

The gate reports the record name and missing field on stdout.
A mutation test removed `quote` from each top-level record in turn.

Command: `uv run python $PROBE/mutations.py`.

```text
FAIL asset licenses: piper-runtime: license source quote required
FAIL asset licenses: smart-turn-v3.2-cpu: license source quote required
FAIL asset licenses: kokoro-82m: license source quote required
FAIL asset licenses: silero-vad: license source quote required
PASS quote-removal mutations rejected=4 of 4
```

Each mutated gate command gave exit 1. The mutation script gave exit 0 after all four checks.
The gate also reports the missing source-field set for each mutation.
Date: 2026-10-24.

## Rights report generation

The three probes use the shared source reader.
Each probe can render all 16 asset and component records.
The renderers use manifest-owned source URLs, revisions, file hashes, and inspection values.
No rights decision reads a parallel source list.

The source data keeps the upstream line breaks, Markdown, and source-header comment prefixes.
The voice table's `af\_heart` identifier keeps its backslash in the source record.
The two non-contiguous Silero metadata lines have individual source entries.
These changes keep the license-statement words and the upstream format.

The saved Smart Turn measurement has its initial 100 rows and digest.
No model download, session construction, or cost measurement ran for report generation.
The cached JSON digest is `62270a7120211374463cda06c2fef1677247c411821fec8189b77fe18f10d1e7`.

Commands, with `ASSIST_LIVE_PROBE_DIRECTORY` set to temporary storage and `UV_LINK_MODE=copy`:

```sh
uv run pytest tests/test_probe_smart_turn.py -q
uv run python tools/probe_smart_turn.py --record-decision --reuse-measurements $PROBE/measurements.json --allow-blocked-absent --candidates 100 --report docs/research/q5-smart-turn.md
uv run python tools/check_assets.py --manifest assets/manifest.json --release
uv run pytest tests/test_kokoro_licenses.py -q
uv run python tools/probe_kokoro_licenses.py --record-decision --allow-blocked-absent --check assets/manifest.json --report docs/research/q7-kokoro.md
uv run python tools/check_assets.py --manifest assets/manifest.json --release
uv run pytest tests/test_silero_license.py -q
uv run python tools/probe_silero_license.py --record-decision --allow-blocked-absent --check assets/manifest.json --report docs/research/q8-silero.md
uv run python tools/check_assets.py --manifest assets/manifest.json --release
```

Results: Smart Turn `15 passed`, `PASS decision recorded`, and `PASS included rights`.
Kokoro reports `22 passed`, `PASS decision recorded`, and `PASS blocked asset absent`.
Silero reports `32 passed`, `PASS decision recorded`, and `PASS blocked asset absent`.
Each asset command reports `PASS asset licenses`.

Image inventory stays `NOT CHECKED`. There is no image.
Date: 2026-10-24.

The Smart Turn runtime and measurement text is byte-identical to the previous report.
The Kokoro inspection values and earlier source-statement words stay unchanged.
All earlier report SHA-256 values stay available in the reports.
The report diff contains source data and its display only, with the corrected phrase `six license statements`.

## Cached model validation

The model cache checks the file digest before use.
A corrupt cached file starts a new download, but replacement must have the correct SHA-256.
A bad download keeps the cached file unchanged and stops the command.
The tests use an in-memory downloader with no network.

The installed Transformers `5.20.2` source checks package availability in `is_torch_available()`.
It does not read the `USE_TORCH` or `USE_TF` settings.
Its `USE_TORCH_XLA` setting is a different setting.
The NumPy-only feature-extractor test gives `PASS` without those two assignments.
Date: 2026-10-24.

## Rights release checks

Command: `task check`.

```text
29 files already formatted
All checks passed!
PASS CI boundaries
Success: no issues found in 9 source files
148 passed
PASS server bootstrap
PASS isolated client and server packages
NOT CHECKED image inventory: no image inventory exists
PASS asset licenses
no leaks found
```

Command: `uv run --locked --python 3.14.2 pytest tests/ -q` in an isolated temporary environment.
Result: `148 passed`. The same command with the CI version, Python `3.14.3`, reports `148 passed`.

Command: `unshare -rn sh -c 'UV_LINK_MODE=copy uv run --offline --no-sync pytest tests/ -q'`.
Result: `148 passed` with the network namespace disabled.
Date: 2026-10-24.

The ASD-STE100 checker reports 0 findings in each of the four changed Markdown files.
The public-file self-check reads 50 files, with 0 private terms, 0 home paths, and 0 private addresses.
The public-tree check with `--history` reports `PASS own Git root`, `PASS history secrets commits=6`, and `PASS public data matches=0`.
Client and server package metadata, the lockfile, and CI stay unchanged.
Date: 2026-10-24.

Workspace analysis reports 31 unresolved imports and 0 warnings.
Its workspace root is not the repository root.
Configured Mypy and pytest resolve those modules. No import or type exemption is in use.

## Component records and checks (2026-10-25)

Date: 2026-10-25.
The sections above keep the 2026-10-24 commands and results without changes.
Their historical commands and policies do not give the current repository state.
Use the commands and rules in this section for the current repository.

### Current source-record contract

Decision statuses use `included` and `not_selected`.
Each `not_selected` record must have a `reason` code.
The consent option is `--allow-not-selected`. There are no aliases for previous status or flag names.

The release gate checks records, not permission for commercial use.
GPL and non-commercial components can have an `included` decision.
Missing quotations, file bindings, or attribution notices stay release errors.
The measured TTS candidates use `reason: technical`.

The `license` field accepts known SPDX identifiers, `NOASSERTION`, or a specified custom term.
An expression can connect known identifiers with `AND` or `OR`.
The field does not accept arbitrary custom identifiers.
`NOASSERTION` records no file-level grant without an invented license name.
`LicenseRef-Blizzard-2013-Research` is a descriptive `dataset_license` field.
It is not the model's `license` value.

A custom identifier must have an entry in `CUSTOM_LICENSE_TERMS`.
Its source `kind` must equal that identifier.
The SHA-256 of its `quote` must equal the stored term digest.
The only current custom entry is `LicenseRef-OpenRAIL-M` for Supertonic weights.
Its pinned license source has the actual grant and points to the use restrictions.
An invented MIT name or a quotation with no grant does not satisfy that rule.

Each source must have `kind`, `url`, `quote`, and `revision_or_version`.
Each source must also have a `file_binding` or a non-empty `scope`.
An included record must have a `license_text`, `model_card`, or `owner_statement` source with the asset's SHA-256 in `file_binding`.
The gate does not accept a badge URL as the file-level source.

An `owner_statement` uses a specified issue-comment URL and names the selected model release.
A dataset-license snapshot uses the captured HTML SHA-256 and a dataset-only scope.
Its URL is not immutable, and its terms are not a model-weight grant.

Included attribution must occur in `THIRD_PARTY_NOTICES.md`.
Not-selected assets must not be in the release tree, runtime inputs, image inventory, or download plan.
Image inventory stays `NOT CHECKED` when there is no image inventory.

### Planned model files

The download plan has 10 explicit entries. Each entry has `id`, `url`, `sha256`, and `path`.
The URL and digest must agree with the selected asset record.
The target must be a declared relative artifact path. Duplicate entry IDs are errors.
The plan can be inline or in a JSON file below the release root.

Each included model, voice, and tokenizer file not in the image must have a pinned plan entry.
An ID alone is not sufficient for those files. There is no implicit model download list.
Image-inventory IDs show image contents for this gate.
The asset record and its license sources must also have the same file digest.

The plan has these model-file targets:

- Smart Turn: `models/smart-turn-v3.2-cpu.onnx`.
- Silero: `models/silero_vad.onnx`.
- Piper voice: `models/piper/en_US-lessac-medium.onnx`.
- Piper configuration: `models/piper/en_US-lessac-medium.onnx.json`.

Silero uses its primary GitHub source at commit `5cd7945676eb32225748052e2e6a0580e4686a08`.
Its SHA-256 is `1a153a22f4509e292a94e67d6f9b85e8deb25b4988682b7e174c65279d8788e3`.
The Piper source URLs use the pinned voice repository commit `5041a7a49ae5b3a0f30e6837769eb03fdbb231bd`.
The plan records each voice-file digest, not a package-level digest.
Runtime wheel entries also have explicit URLs, digests, and targets.
The bundled Piper bridge and data use the same wheel URL, digest, and target as the runtime.

### Selected components

The repository owner answered the Silero file-scoped question with this text:

```text
MIT
```

Command: `gh api repos/snakers4/silero-vad/issues/comments/6393620007`.
Result: `author_association: OWNER`, `created_at: 2026-10-25T04:51:19Z`, and `body: MIT`.
The issue closed as completed at `2026-10-25T04:51:32Z`.
Source: https://github.com/snakers4/silero-vad/issues/816#issuecomment-6393620007
The source entry names `v6.2.3` and gives the selected model SHA-256.
The earlier MIT and badge statements stay in `license_sources`.

Piper 1.8.0 is the selected local TTS, with `en_US-lessac-medium` and four intra-op `threads`.
The runtime package declares GPL-3.0-or-later and Python `>=3.9`.
Source: https://pypi.org/pypi/piper-tts/1.8.0/json
The Lessac `model card` supplies a dataset-license URL, not a model-weight grant.
The weights and configuration records use `NOASSERTION`.
The custom dataset terms and their captured HTML digest stay explicit.
This record does not change the test-audio license rule or give publication approval.

### Record failure tests

The tests ran before the record-rule changes.

Command: `UV_LINK_MODE=copy uv run --locked pytest tests/test_asset_gate.py tests/test_probe_tts.py -q`.
Result: `23 failed, 72 passed`.

The GPL and non-commercial acceptance tests reported this error:

```text
AssertionError: assert ['test-voice: license does not permit this Apache image policy'] == []
```

The missing-notice test reported `AssertionError: assert False`.
The owner-comment test reported `license source immutable revision or version required`.
The renderer test found Python dictionary syntax in a public report.
The new TTS tests reported `ModuleNotFoundError: No module named 'tools.probe_tts'`.
The `quote` and `file_binding` checks gave `PASS` before these changes.
The new tests keep those checks for GPL and non-commercial records.

Command: `uv run --locked pytest tests/test_asset_gate.py -q -k 'unrecognized_license_reference or noassertion_records'`.
Result before the identifier check changed: `3 failed, 1 passed, 82 deselected`.
The three unrecognized-reference tests reported `AssertionError: assert 0 == 1` and printed `PASS asset licenses`.
The `NOASSERTION` test gave `PASS`.
The repaired gate rejects the unrecognized identifiers with a named error.

The pinned-download tests ran before their implementation.
Command: `uv run --locked pytest tests/test_asset_gate.py -q -k 'model_outside_image or image_model or download_entry or pinned_model_download or unrecognized_license_reference'`.
Result: `16 failed, 4 passed, 83 deselected`.
These tests found missing explicit file entries, incorrect URL/hash/target bindings, duplicate IDs, and an unrecognized non-SPDX identifier.

The custom-term test also ran before its implementation.
Command: `uv run --locked pytest tests/test_asset_gate.py -q -k registered_custom_license`.
Result: `1 failed, 3 passed, 103 deselected`.
The correct term must have the named source `kind` and its grant quotation.
Negative source mutations stay errors.

Command: `uv run --locked python $PROBE/mutations.py`.
Result: `PASS mutation evidence: 12 compiled mutants killed`.
Each mutant has correct Python syntax. Its behavioral test gave exit 1.
The mutation names are `license-reference`, `license-policy`, `quote`, `binding`, `notice`, `reason`, and `owner-binding`.
The other names are `custom-term-kind`, `custom-term-quote`, `model-download-required`, `model-download-binding`, and `model-download-duplicates`.

### Offline TTS metrics

Set `ASSIST_LIVE_PROBE_DIRECTORY` to temporary storage external to the repository.
Set `UV_LINK_MODE=copy`. `$PROBE` below means that temporary storage.
The metric inputs stay external to the repository. No synthesis ran for these checks.

```sh
uv run --locked python tools/probe_tts.py --timings $PROBE/timings.csv --transcripts $PROBE/transcripts.csv --scores $PROBE/mos-scores.csv --record-decision --report docs/research/q7t-local-tts.md
```

```text
PASS offline TTS metrics
PASS TTS selection recorded
PASS TTS records
```

The metrics use pooled word edits and audio time, plus linear interpolation for the naturalness 10th percentile.
The probe does not include warm-up transcripts. It keeps engine, `thread`, and input-length groups apart.
The live path must have `--live`, an installed Piper 1.8.0 runtime, and local files with the recorded hashes.
It downloads no model and installs no package.

### Current probe and release checks

The Smart Turn command uses the saved 100-candidate measurement and its initial model digest.
No Smart Turn model download or new cost measurement ran.

The three rights probes can render all 28 asset and component records.
The Smart Turn measurement values stay unchanged.
The earlier report diff also removed the project-page title sentence.
The current report has that sentence and readable file bindings.

```sh
uv run --locked pytest tests/test_probe_smart_turn.py -q
uv run --locked python tools/probe_smart_turn.py --record-decision --reuse-measurements $PROBE/smart-measurements.json --candidates 100 --report docs/research/q5-smart-turn.md
uv run --locked pytest tests/test_kokoro_licenses.py -q
uv run --locked python tools/probe_kokoro_licenses.py --record-decision --allow-not-selected --check assets/manifest.json --report docs/research/q7-kokoro.md
uv run --locked pytest tests/test_silero_license.py -q
uv run --locked python tools/probe_silero_license.py --record-decision --check assets/manifest.json --report docs/research/q8-silero.md
uv run --locked python tools/probe_tts.py --record-decision --report docs/research/q7t-local-tts.md
uv run --locked python tools/check_assets.py --manifest assets/manifest.json --release
```

Results: the three rights probes report `PASS decision recorded`.
Smart Turn tests report `15 passed`. Kokoro tests report `21 passed`. Silero tests report `31 passed`.

Smart Turn and Silero report `PASS included rights`.
Kokoro reports `PASS not-selected asset absent`.
The TTS probe reports `PASS TTS selection recorded` and `PASS TTS records`.
The asset gate reports `NOT CHECKED image inventory: no image inventory exists` and `PASS asset licenses`.

Command: `task check`.

```text
32 files already formatted
All checks passed!
PASS CI boundaries
Success: no issues found in 10 source files
205 passed
PASS server bootstrap
PASS isolated client and server packages
NOT CHECKED image inventory: no image inventory exists
PASS asset licenses
no leaks found
```

Command: `UV_PROJECT_ENVIRONMENT=$PROBE/venv3142 uv run --locked --python 3.14.2 pytest tests/ -q`.
Result: `205 passed`. CI-version Python 3.14.3 also reports `205 passed` through `task check`.

Command: `unshare -rn sh -c 'UV_LINK_MODE=copy uv run --offline --no-sync pytest tests/ -q'`.
Result: `205 passed` without network access.

The last analysis snapshot reports 0 errors and 0 warnings across 11 Python files.
The ASD-STE100 checker reports 0 findings for each of the six changed Markdown files.
The public-file self-check reads 53 files, with 0 private terms, 0 home paths, and 0 private addresses.
The public-tree check with `--history` reports `PASS own Git root`, `PASS history secrets commits=8`, and `PASS public data matches=0`.
Package metadata, `uv.lock`, and CI stay unchanged. This change adds no TTS runtime dependency.

The filesystem check examines all 53 publishable files.
It finds 0 current retired-decision words, with 18 occurrences in the historical record.
The full historical prefix agrees byte-for-byte with `04372a7`.
There is one new dated section, with the current commands, counts, and rules.

## Protocol and authenticated gateways

Date: 2026-10-25 (UTC).

Initial command: `uv run --locked pytest tests/contract -q`.
The initial result included `ModuleNotFoundError: No module named 'assist_live_server.auth'`.
More RED tests reported a missing replay-store argument and a missing replay-window constant.
The arrival-time test reported `AttributeError: 'DeviceEvent' object has no attribute 'arrival_ns'` before implementation.

Command: `uv run --locked pytest tests/contract -q`.
Result: `25 passed`.
The two timing adapters use the same tag, mapping, replay, restart, and size tests.
The service tests use Unix sockets and synthetic PCM bytes.

Command: `task check`.

```text
42 files already formatted
All checks passed!
PASS CI boundaries
Success: no issues found in 16 source files
174 passed
PASS server bootstrap
PASS isolated client and server packages
NOT CHECKED image inventory: no image inventory exists
PASS asset licenses
no leaks found
```

Command: `uv run --locked --python 3.14.2 pytest tests/ -q` in an isolated temporary environment.
Result: `174 passed`.
The complete gate uses the CI version, Python `3.14.3`.

Command: `unshare -rn .venv/bin/python -m pytest tests/ -q`.
Result: `174 passed` with the network namespace disabled.

The numbered mutation tests change one guard at a time in external source copies.
Each copy has a satisfactory Python parse check before pytest runs.
Result: `22/22 behavioral mutants killed`.
The guards include signed fields, byte order, duplicates, reordered events, previous boots, message limits, credentials, satellite access, queues, and heartbeats.
They also include transcript policy, reboot limits, long-running traffic, stale classes, bitmap size, replay persistence failures, and window boundaries.
The unmodified long-run test accepts 200,000 sequential events with a bounded bitmap.

The ASD-STE100 checker reports 0 findings in `docs/protocol.md`, `STRUCTURE.md`, and this record.
The public-tree check with `--history` reports:

```text
PASS own Git root
PASS history secrets commits=7
PASS public data matches=0
```

The file self-check reports 0 private terms, 0 home paths, and 0 private addresses.
Workspace diagnostics are unavailable because the analyzer does not recognize the isolated worktree root.
Configured Mypy and pytest supply the type and execution checks.

Replay persistence and device-clock conversion have interfaces but no production store in this module.
The timing store must supply durable replay hooks before the service accepts device traffic.
The server's client-version pin must equal the client package version in release configuration.
The device trial did not run because no test device is available.
Transport selection stays open.

## Clock conversion and SQLite records

Date: 2026-10-25 (UTC).

Initial command: `uv run --locked pytest tests/test_clock.py tests/test_store.py tests/test_pending_events.py -q`.
The initial result included `ModuleNotFoundError: No module named 'assist_live_server.clock'` and missing store modules.
The complete-turn test also reported `KeyError: 'events'` before the query supplied stored events.

Command: `uv run --locked pytest tests/test_clock.py tests/test_store.py tests/test_pending_events.py tests/contract -q`.
Result: `55 passed`.
The output includes `PASS event-to-store-to-client`, `PASS identity isolation`, and `PASS transcript opt-in`.
The tests check clock units, window limits, boot changes, pending events, expiry, retention, restart, and cursor order.
The service tests use the configured UDP listener and the WebSocket path.
Byte checks examine SQLite files, WAL files, exports, diagnostics, and logs with synthetic PCM markers.

Command: `task check`.

```text
51 files already formatted
All checks passed!
PASS CI boundaries
Success: no issues found in 21 source files
204 passed
PASS server bootstrap
PASS isolated client and server packages
NOT CHECKED image inventory: no image inventory exists
PASS asset licenses
no leaks found
```

Command: `UV_LINK_MODE=copy UV_PROJECT_ENVIRONMENT="$FLOOR_ENV" uv run --locked --python 3.14.2 pytest tests/ -q`.
Result: `204 passed`.

Command: `UV_OFFLINE=1 unshare -rn sh -c 'ip link set lo up && .venv/bin/python -m pytest tests/ -q'`.
Result: `204 passed`.
The temporary network namespace has loopback only. The package test uses cached build dependencies without external network access.
An earlier run without `UV_OFFLINE=1` could not refresh the cached `hatchling` index.

A synthetic trial sends 10,000 signed events in groups of 64, with a concurrent 100 ms heartbeat.
The server accepts all events. The queue has no drops in this trial.
The SQLite writer uses WAL with `synchronous=NORMAL` and owns all checkpoints.

| Measurement | Samples | p50 ms | p99 ms | Maximum ms |
|---|---:|---:|---:|---:|
| Event-loop lag, 1 ms probe | 11,445 | 0.418762 | 1.061935 | 2.012874 |
| Heartbeat lag, 100 ms interval | 115 | 0.463090 | 1.056299 | 1.060818 |
| Arrival to transaction commit | 10,000 | 20.291497 | 163.966180 | 223.147937 |

The event-loop p99 is below the 10 ms test target. These values are from a synthetic local trial, not a device performance test.
The replay update and device event share one transaction. A unique device, boot, and sequence key supplies a second duplicate check.
An earlier synchronous FULL-write trial had a p99 of 69.886903 ms and a maximum of 456.996348 ms on the event loop.
The dedicated SQLite writer keeps such storage waits off the audio event loop.

Mutation result: `15/15 behavioral mutants killed` after Python parse checks.
The changes test minimum offset, units, satellite access, expiry, transcript defaults, replay restart, arrival time, writer count, and duplicate keys.
They also test the two clock-window limits, boot changes, and playback quality.
The last two changes test backend validation before storage and refusal of queued events after credential revocation.
The writer-count test checks concurrent acceptance. The different unique-key test checks duplicate commits.

The ASD-STE100 checker reports 0 findings in `docs/protocol.md`, `STRUCTURE.md`, and this record.
The public-tree check with `--history` reports:

```text
PASS own Git root
PASS history secrets commits=9
PASS public data matches=0
```

The file self-check reports 0 private terms, 0 home paths, and 0 private addresses.
Workspace diagnostics cannot identify the isolated worktree root. Configured Mypy and pytest supply the type and execution checks.
Device timing and transport selection stay open because no test device is available.

## Device gateway limits and credential checks

Date: 2026-10-25 (UTC).

Initial command: `uv run --locked pytest tests/contract -q`.
Result before the corrections: `12 failed, 49 passed`.
The failures include missing HMAC work, identity-only device mapping, credential-write order, connection expiry, text deadlines, JSON depth, and HTTP errors.

Command: `uv run --locked pytest tests/test_clock.py tests/test_store.py tests/test_pending_events.py tests/contract -q`.
Result: `89 passed`.
The output includes `PASS event-to-store-to-client`, `PASS identity isolation`, and `PASS transcript opt-in`.
New tests also check a mismatched correct UUIDv7, correctly signed oversized events on the two adapters, and credentials on all integration routes.

Command: `task check`.

```text
51 files already formatted
All checks passed!
PASS CI boundaries
Success: no issues found in 21 source files
238 passed
PASS server bootstrap
PASS isolated client and server packages
PASS asset licenses
no leaks found
```

The image inventory stays unchecked because there is no image inventory.

Command: `UV_LINK_MODE=copy UV_PROJECT_ENVIRONMENT="$FLOOR_ENV" uv run --locked --python 3.14.2 pytest tests/ -q`.
Result: `238 passed`.

Command: `UV_OFFLINE=1 unshare -rn sh -c 'ip link set lo up && .venv/bin/python -m pytest tests/ -q'`.
Result: `238 passed`.

The device route has a limit of 64 concurrent connections and a two-second first-event deadline.
Ping frames cannot extend that deadline. A peer has 100 ms to reply to a close frame before the transport closes.
The 150-connection test accepts 64, refuses 86, and checks expiry and slot recovery.
Its traced-memory peak increases by less than 32 MiB.

A client/server RSS probe uses two groups of 150 connections in one process.
Each group accepts 64, refuses 86, and has no open device connections after the deadline.
The maximum RSS increase is 4,792 KiB. This is a synthetic local trial, not a hardware capacity recommendation.

The unknown-key and wrong-tag paths each run HMAC and `hmac.compare_digest`.
A 10,000-pair trial gives median times of 11,841 ns for a known key and 11,821 ns for an unknown key.
The ratio is 1.001692. These measurements check for the previous HMAC omission, not a constant-time guarantee for the complete HTTP stack.

The new 10,000-event writer trial has no queue drops or replay refusals. SQLite uses WAL with `synchronous=NORMAL`.

| Measurement | Samples | p50 ms | p99 ms | Maximum ms |
|---|---:|---:|---:|---:|
| Event-loop lag, 1 ms probe | 9,067 | 0.375385 | 1.059113 | 1.976853 |
| Heartbeat lag, 100 ms interval | 91 | 0.354328 | 1.068698 | 1.068698 |
| Arrival to transaction commit | 10,000 | 18.230015 | 100.250800 | 255.152572 |

The event-loop p99 is below the 10 ms target.
The durable server-restart test refuses a duplicate and a previous boot before the next correct event.
Device routes without replay hooks refuse the WebSocket upgrade and a configured UDP listener.

Mutation results: `35/35 behavioral mutants killed` for the gateway checks, and `15/15 behavioral mutants killed` for the timing store.
All source copies parse before the test runs. The tests import the changed copy, not the installed source tree.
The ASD-STE100, secret, and public-tree checks examine the changed files. No hardware or cloud test ran.

## Local STT replay measurements

Date: 2026-10-25.

Command, with no benchmark module: `uv run --locked pytest tests/test_benchmark_stt.py -q`.

```text
E   ModuleNotFoundError: No module named 'tools.benchmark_stt'
1 error during collection
```

The development group adds `onnx-asr==0.12.0` and `sherpa-onnx==2.0.0`.
The lock includes `sherpa-onnx-core==2.0.0`.
The server and client runtime dependencies stay unchanged.

PyPI metadata declares `Requires-Python: >=3.10` for onnx-asr and `>=3.7` for sherpa-onnx.
The first package has a universal Python wheel. The second has CPython 3.14 Linux wheels.
No different interpreter is necessary for these models.

- Metadata: https://pypi.org/pypi/onnx-asr/0.12.0/json
- Metadata: https://pypi.org/pypi/sherpa-onnx/2.0.0/json
- Access date: 2026-10-25.

The model files and corpus audio stay in external directories.
The test uses the 250 human replay records, with 50 tuning and 200 held-out records.
The initial 500 ms streaming tail removes some Zipformer word endings.
The corrected test uses the upstream-example 660 ms tail.
The selection rule and its 1.0 percentage-point WER margin stay unchanged.
The report records the two tests and the remaining tail sensitivity.

Command, from the server root:

```sh
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
STT_MODEL_ROOT="$PROBE/run2-models" uv run python tools/benchmark_stt.py \
  --labels "$WORKSPACE/assist-live/tests/data/labels.jsonl" \
  --audio-root "$CORPUS_AUDIO" --selection-split tuning --gate-split held_out \
  --partials-output docs/reports/q6-partials.jsonl \
  --candidates parakeet,sherpa-zipformer,fastconformer \
  --report docs/research/q6-streaming-stt.md --check
```

```text
PASS asset licenses
PASS Q6 comparison: parakeet; no streaming default
```

The corrected tuning word-error counts are Parakeet 30/394, Zipformer 129/394, and FastConformer 79/394.
The held-out counts are 81/1551, 490/1551, and 254/1551.
The selection freeze occurs before all held-out scores.
The paired bootstrap uses 5000 resamples and seed `20261025` for information only.
The report gives first-word counts by source onset time.

Intent results must come from the HA harness. They do not come from transcript scores.

The two streaming models decode their upstream WAVs with 0/18 and 1/48 word errors each.
Their first words have 2/2 preservation. The one error is British versus American spelling.
Five tuning rows show the same normalization rules for all candidates.
The model-file hashes, input sample rate, padding, flush, and endpoint settings have explicit checks.

Command: `uv run --locked pytest tests/test_benchmark_stt.py -q`.
Result: `17 passed`.

The numbered semantic mutations each cause the applicable test to give a failure:

1. Accept a held-out selection row.
2. Accept an audio SHA-256 mismatch.
3. Export decreasing `audio_ms` timestamps.
4. Remove the first word from the WER corpus transcript.
5. Replace the frozen 660 ms tail with 500 ms.

The transcript consumer checker accepts 250 rows, with 50 tuning and 200 held-out records.
It checks the frozen identity, field contract, monotonic timestamps, and source-audio length limits.

Command: `uv run --locked python tools/check_assets.py --manifest assets/manifest.json --release`.

```text
NOT CHECKED image inventory: no image inventory exists
PASS asset licenses
```

Command: `UV_LINK_MODE=copy task check`.

```text
35 files already formatted
All checks passed!
PASS CI boundaries
Success: no issues found in 11 source files
222 passed
PASS server bootstrap
PASS isolated client and server packages
NOT CHECKED image inventory: no image inventory exists
PASS asset licenses
no leaks found
```

Command: `UV_LINK_MODE=copy UV_PROJECT_ENVIRONMENT=$PROBE/venv3142 uv run --locked --python 3.14.2 pytest tests/ -q`.
Result: `222 passed`. The CI interpreter, Python 3.14.3, also reports `222 passed` through `task check`.

The current record does not claim device acceptance, pause-set acceptance, or an image inventory result.

The ASD-STE100 checker reports 0 findings in each of the three changed Markdown files.
The publishable-file privacy self-check and the public-tree checker examine the worktree.
The public-tree check with history gives:

```text
PASS own Git root
PASS history secrets commits=11
PASS public data matches=0
```

## STT report generation and runtime parameters

Date: 2026-10-25.

The tool is the only source of `docs/research/q6-streaming-stt.md`.
The manifest stores historical measurement summaries, audit counts, and source-cache hashes.
The renderer includes the initial 500 ms test and the corrected 660 ms test.
The complete command keeps the disclosure headings, initial counts, and audit results.
It does not read a prior Markdown report to make those sections.

The new CLI tests first give these results:

```text
7 failed, 18 passed
AssertionError: '## Initial test and corrected tail' missing from generated report
AssertionError: split command changed complete export bytes
IndexError: list index out of range
ImportError: cannot import name 'recognition_metrics'
AssertionError: model-file change did not change provider_config_sha256
AssertionError: inert --check option was accepted
```

The hash uses the runtime parameters that the decoder uses:
the audio step, tail, sample rate, sample scale, `threads`, and model-file pins.
The hash does not include `decode_mode` description text.
No input audio, model file, selection rule, or WER margin changes.
The replay keeps Parakeet as the selected provider.

The second latency column counts the first transcript with the corpus first word.
It uses normalized word tokens and source-audio time.
It does not change the frozen selection rule.
The report states that full-buffer output before voice onset usually contains filler text.
The provider must gate full-buffer decoding on `VAD speech onset` in a future change.

Commands with `--split` write external measurement caches only.
They do not write the public report or the complete 250-row export.
The CLI does not accept `--check`. That option had no behavior.
The historical command records above keep that spelling.
The current command below does not use it.

Use an external directory for this STT experiment.
`PROBE` names that directory. `CORPUS_AUDIO` names its fetched-WAV directory.
The model-root directory must have no prior `selection.json`.
Set these paths before the command:

```sh
PROBE="$HOME/.cache/assist-live/stt-benchmark"
CORPUS_AUDIO="$PROBE/audio"
STT_MODEL_ROOT="$PROBE/repair-models"
```

Command, from the server root:

```sh
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
STT_MODEL_ROOT="$STT_MODEL_ROOT" uv run python tools/benchmark_stt.py \
  --labels "$WORKSPACE/assist-live/tests/data/labels.jsonl" \
  --audio-root "$CORPUS_AUDIO" --selection-split tuning --gate-split held_out \
  --partials-output docs/reports/q6-partials.jsonl \
  --candidates parakeet,sherpa-zipformer,fastconformer \
  --report docs/research/q6-streaming-stt.md
```

```text
PASS asset licenses
PASS Q6 comparison: parakeet; no streaming default
PASS all 750 final counts and partial sequences reproduce corrected run
PASS full report equals renderer output; disclosures and historical counts retained
```

The WER and first-word counts agree with the earlier corrected test.
The new provider configuration digest is
`b4ede9e1a2e15e6dafd8e40680691d40760ad11904a9496edc2afe653a331eab`.
All 250 selected-provider rows have that digest.

Command, with the transcript consumer checkout as a read-only input:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$TURN_CHECKOUT/server" \
uv run --locked python "$TURN_CHECKOUT/tools/tune_profiles.py" \
  --validate-partials --labels "$WORKSPACE/assist-live/tests/data/labels.jsonl" \
  --partials docs/reports/q6-partials.jsonl \
  --stt-model-id nvidia/parakeet-tdt-0.6b-v2 \
  --stt-revision 0bbb45a3365852604aef28b538a8f066f4ccaa85 \
  --provider-config-sha256 b4ede9e1a2e15e6dafd8e40680691d40760ad11904a9496edc2afe653a331eab
```

```text
PASS partial trajectories rows=250 tuning=50 held_out=200
```

The isolated semantic mutations each give a test failure:

1. Change the manifest tail from 660 ms to 500 ms.
2. Replace the configured decode step with hardcoded intervals.
3. Replace the runtime tail with 500 ms.

Command: `uv run --locked pytest tests/test_benchmark_stt.py -q`.
Result: `27 passed`.

The copy-of-tree CLI test runs the documented complete command with synthetic model fixtures.
It checks all disclosure headings, the initial counts, the added latency column, and the provider follow-up.
The split-mode tests check that the public export bytes do not change.
The empty-reference test checks a named `FAIL Q6 comparison` line without a traceback.
The manifest-tail and runtime-step mutations each cause their named tests to give a failure.

The runtime consumes keys from its preprocessor dictionary.
A dictionary copy keeps the canonical configuration unchanged.
A regression test first gives a failure with `{}` for those parameters.
The initialized decoder's configuration hash agrees with the recorded digest after this repair.

Command: `UV_LINK_MODE=copy task check`.

```text
35 files already formatted
All checks passed!
PASS CI boundaries
Success: no issues found in 11 source files
232 passed
PASS server bootstrap
PASS isolated client and server packages
NOT CHECKED image inventory: no image inventory exists
PASS asset licenses
no leaks found
```

Command: `UV_LINK_MODE=copy UV_PROJECT_ENVIRONMENT=$PROBE/venv3142 uv run --locked --python 3.14.2 pytest tests/ -q`.
Result: `232 passed`.

The ASD-STE100 checker reports 0 findings in each changed Markdown file.
The public-tree checker with history gives these results:

```text
PASS own Git root
PASS history secrets commits=17
PASS public data matches=0
```

## Store resilience and record integrity

Date: 2026-10-25.

Acceptance errors refuse the current event, resolve its result, count the error, and log no event data.
The acceptance and maintenance tasks continue with intervals that have a five-second maximum.
Device result waits have a two-second limit.
Shutdown counts queued and in-flight discards and resolves their results.

The audio and subscription routes share 64 connection slots, with a limit of 16 for each integration token.
The device route keeps its 64-slot limit and a four-slot limit for each authenticated device.
A device connection cannot change its authenticated identity.

Credential changes must use the store and its bound registry.
The protocol gives the recovery steps for a process crash between the credential-file write and the SQLite commit.
`Registry.rotate` cannot clear the replay window.

### Behavioral checks

Command before the implementation:

```sh
uv run --locked pytest tests/contract/test_event_store.py \
  tests/contract/test_connection_limits.py -q \
  -k 'worker_store_error or maintenance_recovers or shutdown_counts or result_wait or share_global or reserves_slots'
```

Result: `6 failed, 18 deselected`.
The failures include `TimeoutError`, unresolved results, and `DID NOT RAISE WSServerHandshakeError`.

The query-plan test first gave `SCAN events` for the retention delete.
The direct-rotation test first gave `DID NOT RAISE ValueError`.
All 11 historical-evidence changes first gave exit code 0. The necessary exit code is 1.
The stored canonical SHA-256 checks the complete `stt_benchmark_evidence`, not selected report strings.

Command: `uv run --locked pytest tests/test_store.py tests/test_probe_tts.py tests/test_benchmark_stt.py tests/contract/ -q`.
The full test suite also runs these checks.
The mutation checks remove task guards, result resolution, indexes, connection limits, credential-change guards, and record protection.
Each changed guard must cause a test failure. The historical-evidence test checks all 11 reported summary changes.

### Writer measurements

The timing probe seeds 10,000 rows, then accepts 10,000 device events through the SQLite writer.
A different run seeds 100,000 rows and accepts 10,000 events.
The two runs include the 100 ms maintenance task and a 5 ms event-loop timer.
Times include the writer queue wait and commit. Other processes share the host.

`PROBE` names the external directory with the timing probe and its output.
Command for each source tree: `uv run --locked python "$PROBE/bench.py" "$PROBE/output"`.

| Seeded rows | Commit p50 before / after ms | Commit p99 before / after ms | Loop-lag p99 before / after ms |
|---:|---:|---:|---:|
| 10,000 | 0.922 / 0.186 | 40.730 / 0.757 | 1.060 / 1.103 |
| 100,000 | 4.039 / 0.181 | 58.402 / 0.550 | 1.072 / 0.851 |

The 10,000-row loop-lag difference is 0.043 ms. The 100,000-row result decreases.
These measurements do not give a target-host performance guarantee.
Retention runs each minute, not in the acceptance transaction. Status updates check each turn's deadlines.
The query-plan checks use range searches and an expression-index search for unmatched-event counts.

### Probe records

Command:

```sh
uv run --locked python tools/probe_tts.py --record-decision \
  --report docs/research/q7t-local-tts.md
```

Results: `PASS TTS selection recorded` and `PASS TTS records`.
The record is byte-identical. A copied-tree test compares the complete file after this command.
The `Dataset` and `Training` sections come from the manifest's model-card text.
The renderer keeps those sections. A mutation that removes the source text causes a copied-tree test failure.

The documented STT command also ran with the pinned model files and corpus audio in external storage.
The command used the same arguments as the complete-comparison command above, in a copied tree.
Result: `PASS Q6 comparison: parakeet; no streaming default`.
The record is different only in host load, uptime, and the first-partial and `final_latency_ms` columns.
The selected trajectory export is byte-identical, with 250 rows.

### Repository checks

Command: `task check`.
Results: `All checks passed!`, `PASS CI boundaries`, `Success: no issues found in 23 source files`, and `347 passed`.
The bootstrap, isolated-package, asset-license, and secret-scan checks give exit code 0.
Image inventory stays `NOT CHECKED`: there is no image inventory.

Command: `UV_LINK_MODE=copy uv run --locked --python 3.14.2 pytest -q`.
Result: `347 passed`.

Command: `unshare -rn sh -c 'ip link set lo up && UV_OFFLINE=1 uv run --locked pytest -q'`.
Result: `347 passed`.

The public-tree checker with `--history` reports:

```text
PASS own Git root
PASS history secrets commits=23
PASS public data matches=0
```

The ASD-STE100 checker reports 0 findings in the protocol and verification records.
The privacy self-scan checks 82 publishable files and gives `private_terms=0 home_paths=0 private_addresses=0`.
All 24 numbered behavioral mutations cause test failures. The 11 historical-evidence changes also give the necessary command failure.

## Guarded turn detection

Date: 2026-10-25 (UTC).

Initial command: `uv run --locked pytest tests/turn -q`.
Initial result: `ModuleNotFoundError: No module named 'assist_live_server.turn'`.

Command: `uv run --locked pytest tests/turn -q` with a prefilled external model cache.
Result: `125 passed`.
The tests use synthetic PCM and `vad_probability` and `turn_probability` inputs for policy checks.
The inference test uses the two pinned models. A missing cache is a named failure, not a skipped test.
Four NumPy `feature` tests agree with the locked Transformers probe to a tolerance of `2e-5`.

The two `Profile` objects have unmeasured defaults: `min_silence_ms=400`, `smart_turn_limit=0.8`, and `max_silence_ms=1500`.
The two settings keep the transcript guard and the 15 s hard endpoint.
Each detector instance processes one turn. Its events use the consumed audio clock.

The model loader checks SHA-256 before inference. It does not download files during inference.
The runtime reads the packaged asset manifest. Only the tuning tool accepts an external manifest override.

The server packages contain one copy of the asset manifest.
Tests compare its bytes with the source manifest in `direct wheels` and wheels from source archives.
The client wheel contains no server module or manifest.
NumPy `2.5.4` and ONNX Runtime `1.31.0` are server runtime dependencies.
The client does not have these dependencies. The server does not install PyTorch or the Silero Python package.

The `TRAJECTORY_SCHEMA` constant in `tools/tune_profiles.py` gives the partial-trajectory format.
Each row has a recording ID, `split`, audio hash, frozen STT identity, provider-configuration digest, and timestamped `partials`.
The corpus `labels` use `id`, `split`, `audio_sha256`, and an `audio_path` relative to the external audio root.
The tool reads the source type from `speaker_type`, or from the documented `speaker_id` prefix when `speaker_type` is missing.
The STT identity comes from the trajectory rows and must agree with the declared frozen identity, not with corpus-label fields.

Interval fields are not necessary for `set=replay` rows.
For rows with `set=pause`, `pause_intervals_ms` is necessary. For rows with `executable_prefix=true`, `executable_prefix_intervals_ms` is also necessary.
Each interval is a two-item array of start and end milliseconds. The time window does not include its end.

The corpus must add these two interval fields for those rows before pause and prefix tuning can run.
The named failures are `pause interval labels missing` and `prefix interval labels missing`.

The tool rejects unknown `split` values, mismatched hashes or revisions, missing recordings, duplicate recordings, and timestamps that decrease.
It checks actual WAV bytes and reads only `partials` with timestamps at or before the current audio time.

Tuning uses tuning rows only. For freeze, a minimum of 300 different held-out human pause recordings is necessary.
The frozen record checks the held-out recording identities and trajectories with SHA-256.
The held-out command does not tune or rewrite `Profile` values.

12 numbered behavioral mutations cause test failures in the review repair:

1. Disable the transcript guard in `fast`: the candidate test accepts `turn on the`.
2. Let `turn on the` cause an endpoint: the push test gets an endpoint at 416 ms.
3. Accept held-out rows for tuning: the partition test does not get the necessary error.
4. Accept freeze below 300 pause recordings: the denominator test does not get the necessary error.
5. Accept a model hash mismatch: the CI fetch test gets exit code 0, not 1.
6. Remove the maximum-silence endpoint: the fallback test gets no event.
7. Remove the endpoint at 15 s: the continuous-speech test gets no event.
8. Drop digits from the last token: the guard does not accept complete number endings.
9. Run Smart Turn each 32 ms frame: the inference count is more than seven.
10. Keep the previous turn's VAD state: the two-turn test disagrees with new runtimes.
11. Change the canonical privacy-checker URL: the CI assertion rejects it.
12. Remove `--history` from the CI privacy command: the shell test sees the missing argument.

The code contains no mutations after the tests. The repository has no frozen `Profile` file.

Command: `uv run --locked python tools/tune_profiles.py --fetch-models` with no manifest override.
Result: `PASS pinned turn models fetched with SHA-256 checks`.
The loader uses the landed download-plan objects: `id`, `url`, `sha256`, and `path`.
The acceptance status check reports `silero-vad=included smart-turn-v3.2-cpu=included`.
Files stay below the external cache path specified by the manifest, with symlink checks.

Command: `task check`, with the optional private denylist supplied and no manifest override.
Result: `455 passed`, `PASS server bootstrap`, `PASS isolated client and server packages`, and `PASS asset licenses`.
The directory and Git-history secret checks report `no leaks found`.
The earlier four asset/probe test failures do not occur. No asset check changed.

Command: `uv run --locked --python 3.14.2 pytest tests/ -q` in an isolated temporary environment.
Result: `455 passed`.
Command: `unshare -rn sh -c 'ip link set lo up && .venv/bin/python -m pytest tests/ -q'` with the cache prefilled.
Result: `455 passed`.

A concurrent floor/offline test showed a Hatchling index request in the isolated network.
The package tests use `uv build --offline` to use the build backend cached by workspace sync.
This prevents network requests, not source builds. Three concurrent floor/offline pairs then give satisfactory results.

Command: `uv run --locked mypy`.
Result: `Success: no issues found in 30 source files`.
Python workspace diagnostics are unavailable for the isolated worktree.

The public-tree check with `--history` reports `PASS history secrets` and `PASS public data matches=0`.
Its count can change with the reachable Git state. It is not a constant verification value.

CI runs unit tests on Python `3.14.3` and the declared floor, `3.14.2`.
Secret and public-tree tasks use a full checkout. CI checks the Gitleaks archive SHA-256 before installation.

The only privacy checker is `assist-live/tools/check_public_tree.py`.
CI downloads that file from the canonical repository's `main` branch into `RUNNER_TEMP`.
The download must succeed before the checker runs with Python 3.14 and `--history --root .`.

There is no second checkout or nested Git root.
The canonical file imports only the standard library. Its external commands are Git and Gitleaks, which CI supplies.

The local task uses `../assist-live/tools/check_public_tree.py` when that file is available.
If it is missing, the task prints `NOT CHECKED public tree`.
An explicit canonical check supplies the privacy result for isolated worktrees.
Without an external private denylist, the checker prints `NOT CHECKED private denylist` and continues the public-pattern checks.

The ASD-STE100 checker reports 0 findings in `STRUCTURE.md` and this record.

The selected STT export has a satisfactory `--validate-partials` result: `rows=250 tuning=50 held_out=200`.
The export path is `assist-live-server/docs/reports/q6-partials.jsonl`, relative to the workspace.
The corpus path is `assist-live/tests/data/labels.jsonl`.
The export file SHA-256 is `750c5aa56d8ec7ace237b8a5816f1f9a7fa3f9f7ef6a937ff4435813dc0ae186`.
The declared STT model is `nvidia/parakeet-tdt-0.6b-v2`, revision `0bbb45a3365852604aef28b538a8f066f4ccaa85`.
The declared provider-configuration SHA-256 is `b4ede9e1a2e15e6dafd8e40680691d40760ad11904a9496edc2afe653a331eab`.

The command checks corpus recording IDs, corpus audio hashes, `split` values, ordered timestamps, and declared frozen STT identity.
It does not check audio bytes in this metadata-only mode. The input export stays unchanged.

Human pause recordings and executable-prefix interval records are not available.
The 250 replay trajectories do not supply the 300-command held-out pause denominator.
The tuning and human safety acceptance steps stay pending. No freeze command ran.
Run the tuning and held-out commands only when the pause and prefix inputs are available:

```sh
uv run --locked python tools/tune_profiles.py --fetch-models
uv run --locked python tools/tune_profiles.py \
  --labels "$LABELS" --audio-root "$CORPUS_AUDIO" --partials "$PARTIALS" \
  --stt-model-id "$STT_MODEL_ID" --stt-revision "$STT_REVISION" \
  --provider-config-sha256 "$PROVIDER_CONFIG_SHA256" \
  --split tuning --profile safe --profile fast \
  --output docs/reports/p1-profiles.json --freeze
uv run --locked python tools/tune_profiles.py \
  --labels "$LABELS" --audio-root "$CORPUS_AUDIO" --partials "$PARTIALS" \
  --stt-model-id "$STT_MODEL_ID" --stt-revision "$STT_REVISION" \
  --provider-config-sha256 "$PROVIDER_CONFIG_SHA256" \
  --split held_out --profiles-file docs/reports/p1-profiles.json --check-held-out
```

If the safe prefix gate gives a failure, use the constant safety fallback without a new threshold search:

```sh
uv run --locked python tools/tune_profiles.py --disable-safe-early \
  --profiles-file docs/reports/p1-profiles.json --output "$SAFE_FALLBACK_PROFILES"
```

Then run the held-out command with that output as `--profiles-file`.
The two turn-model statuses are `included` in the landed manifest.

### Review repairs

The guard keeps digits in the last token. Number endings such as "set volume to 50" can end a command.

The mandatory word-class list causes a longer wait for complete particle endings such as "turn the lights on".
This is a known latency cost. Keep the word-class list unchanged before measurements.
The human pause and prefix measurements will quantify that cost. See `profiles.md`.

Smart Turn runs for a changed complete `partial`, or after 160 ms of new audio with an unchanged `partial`.
The low-score test counts seven inferences from 416 through 1376 ms, not one inference for each 32 ms frame.

The maximum-silence and hard endpoints do not wait for this throttle.
A new detector sets shared VAD state and context to their initial values. Runtime sharing is for sequential turns only.

Call `flush(partial)` at a stream stall or end to consume the received sub-block samples.
VAD padding does not change the audio clock. Empty flush calls do not add time without voice.
The replay tool calls flush after the last received samples.
Unknown `Profile` names and duplicate asset records give `ValueError`.
Model fetch refuses other CLI modes and inputs before side effects.

CI uses the same SHA-256-checked actionlint 1.7.12 archive and Task 3.51.1 as the sibling repositories.

## Local voice recognition

Date: 2026-10-25.

The provider uses `onnx-asr==0.12.0` as a server runtime dependency.
The client package has no model-runtime dependency.
The [PyPI metadata](https://pypi.org/pypi/onnx-asr/0.12.0/json) declares `requires_python: >=3.10` (accessed 2026-10-25).
The server floor stays Python `3.14.2`.

The initial provider test reported `ModuleNotFoundError` for the missing `providers.parakeet` and `providers.stt` modules.
The interval-label tests reported `Failed: DID NOT RAISE ValueError` in six conditions before the new checks.
The slow-decoder test reported `TimeoutError` because an audio push waited for inference.
The session accepts audio during inference and merges ticks into one pending update.
The slow-decoder test checks two snapshots: the first buffer and the newest complete buffer.
Thirteen concurrent callers share those two decodes without a queue for each tick.

The finish-priority test first reported decode order `1, 2, 3, 4`, not the necessary `1, 4, 2, 3`.
Finish work runs before queued `partial` work from other sessions, without interruption of an active decode.
The capacity test reported `completed work still consumes an admission slot` before the handoff change.
The executor releases capacity before it gives a result to the caller.

The image inventory is empty because all model, voice and runtime assets download at startup.
No container image is available at this time. The image build must compare the built image with this inventory.
The manifest contains 0 records with `download: included`, with component records in that count.
The asset checker and its tests stay unchanged.

Commands from the repository root:

```sh
uv run --locked pytest tests/providers -q
ASSIST_LIVE_MODEL_CACHE="$TURN_MODEL_CACHE" task check
UV_PROJECT_ENVIRONMENT="$FLOOR_ENV" uv run --locked --python 3.14.2 pytest tests/ -q
unshare -rn sh -c 'ip link set lo up && UV_OFFLINE=1 uv run --locked pytest -q'
uv lock --check
uv run --locked python tools/tune_profiles.py --validate-partials \
  --labels "$WORKSPACE/assist-live/tests/data/labels.jsonl" \
  --partials docs/reports/q6-partials.jsonl \
  --stt-model-id nvidia/parakeet-tdt-0.6b-v2 \
  --stt-revision 0bbb45a3365852604aef28b538a8f066f4ccaa85 \
  --provider-config-sha256 b4ede9e1a2e15e6dafd8e40680691d40760ad11904a9496edc2afe653a331eab
uv run --project "$WORKSPACE/assist-live" python \
  "$WORKSPACE/assist-live/tools/check_public_tree.py" --history --root . \
  --private-denylist "$PRIVATE_DENYLIST"
```

The provider suite reports `15 passed`.
The complete suite, floor suite, and network-blocked suite each report `505 passed`.
The complete check reports `All checks passed!`, `PASS CI boundaries`, and `Success: no issues found in 34 source files`.
It also reports `PASS server bootstrap`, `PASS isolated client and server packages`, and `PASS asset licenses`.
The lock check resolves 60 packages without a change.
The unchanged export reports `PASS partial trajectories rows=250 tuning=50 held_out=200`.

The worktree task reports `NOT CHECKED public tree` because the sibling checker is missing there.
The explicit canonical check reports `PASS own Git root`, `PASS history secrets`, and `PASS public data matches=0`.
The ASD-STE100 checker reports 0 findings in this record, `STRUCTURE.md`, and `docs/providers/stt.md`.

Nine valid-Python mutations each cause a behavioral test failure:

1. Remove the onset gate.
2. Remove the 15 s limit.
3. Put input chunks in opposite order.
4. Decode only the last interval at finish.
5. Remove the 400 ms pause minimum.
6. Remove the 800 ms pause maximum.
7. Remove the sorted, non-overlap interval check.
8. Discard the newest pending tick.
9. Remove finish-first scheduling.

The 250-recording replay used the pinned Silero VAD, 512-sample frames, and threshold 0.5.
The automatic corpus `alignment_words` field supplies the first-word time.
Nonempty results before that time fell from 319 to 12, across 229 to 12 recordings.
All 250 recordings had a VAD onset. The 12 remaining results follow a VAD signal before the aligned first-word time.
No held-out threshold changed.

The external cost test used one, two, and four concurrent sessions with a 100 ms heartbeat.
The 15 s test used 100 sessions for each of the one-session and four-session configurations.
With four 15 s sessions, interval wall-time p50/p99 was 570.39/926.56 ms, with queue time.
Finish wall-time p50/p99 was 901.48/968.36 ms. Heartbeat lag p99 was 1.82 ms.

The same four-session workload then ran again with finish-first scheduling.
Finish wall-time p50/p99 was 496.30/555.33 ms, with heartbeat lag p99 of 1.74 ms.
Interval wall-time p50/p99 rose to 844.61/1636.86 ms.
The second test had 100 finish calls and 498 heartbeat observations. Background host load was not constant between tests.
One-minute host load stayed below 32.

See [local voice recognition](providers/stt.md) for the two cost tables, worker-only times, source pins, and measurement limits.

The gateway connection to `speech_started()` is not in this provider change.
Human pause acceptance and the target-device baseline stay pending.
No container image, device trial, cloud call, model file, or audio file is part of this change.

## Runtime package record for onnx-asr

Date: 2026-10-25.

The local Parakeet provider made `onnx-asr==0.12.0` a server runtime dependency.
`THIRD_PARTY_NOTICES.md` records it as a runtime package.
The record gives the MIT license, the copyright line, and the source.
The earlier notice said that `onnx-asr` was a benchmark development dependency only.
That statement is incorrect after the provider change.

The section "Local STT replay measurements" above says that the server and client runtime dependencies stay unchanged.
That statement was correct at that date.
The section "Local voice recognition" supersedes it.
`sherpa-onnx==2.0.0` stays a benchmark development dependency only.

The package metadata of the installed wheel gives `License-Expression: MIT` and `License-File: LICENSE`.

## Streaming voice recognition gateway

Date: 2026-10-25 (UTC).

The streaming gateway selects one configured STT session before input audio.
Each turn has its own detector. The detector's VAD onset starts interval decode in the STT session.
The heartbeat has its own timer. Detection and STT decode run at the same time.

The server stops input at the detector endpoint, at 15 seconds of audio, or 15 seconds after input starts.
It flushes received samples at a stream stall and calls `finish()` after input stops.
The store receives onset, candidate, decision, `stt_partial`, `stt_final`, and speaker timing events.
The store keeps no text from `partial`. The two-setting policy controls `stt_final` text only.

The audio route had a boundary defect: aiohttp refused a correct 32,021-byte frame at the protocol maximum.
The route accepts that frame. A 32,022-byte frame closes with code `1009`.
The contract test checks the two boundaries.

The client stops its audio sender when it receives `final` or `end`.
A late `ClientConnectionResetError` from that sender does not replace the complete result.
Transport errors before `final` and other source errors propagate.
The Home Assistant integration gets this client change only after its client dependency pin changes.

Commands from the server repository:

```sh
uv run pytest tests/test_audio_gateway.py tests/contract/test_streaming_stt.py -q
task check
UV_LINK_MODE=copy UV_PROJECT_ENVIRONMENT="$CHECK_ENVIRONMENT" uv run --locked --python 3.14.2 pytest tests/ -q
unshare -rn sh -c 'ip link set lo up && UV_OFFLINE=1 uv run --locked pytest -q'
uv run python "$REPLAY_PROBE"
uv run python "$MUTATION_PROBE"
uv run --project "$WORKSPACE/assist-live" python "$WORKSPACE/assist-live/tools/check_public_tree.py" --history --root . --private-denylist "$PRIVATE_DENYLIST"
```

Set `ASSIST_LIVE_MODEL_CACHE` to the same external cache that `task unit` uses.
The RED result was `ModuleNotFoundError: No module named 'assist_live_server.audio_gateway'`.

The gateway tests gave `PASS`. The complete suite gave `PASS` on Python 3.14.3 and 3.14.2.
The suite also gave `PASS` without external network access.

The `task check` command gave `PASS` for Ruff, mypy, unit tests, bootstrap, the two packages, asset checks, and secret checks.
Its public-tree step reported `NOT CHECKED public tree` because the worktree has no sibling integration checkout.
The explicit canonical checker gave `PASS own Git root` and `PASS public data matches=0`.
The history secret check also gave `PASS`.

The external replay probe used the Parakeet provider and Silero VAD and Smart Turn models, not test doubles.
It sent 32 ms frames at real-time intervals, then added a maximum of 1.6 seconds without voice.
All five recordings sent `end_decision`, one `final`, and `speaker_result` before stream close.
The probe compared each `final.text` value with the provider's `finish()` result. All values stayed unchanged.

The five source WAV SHA-256 values were:

```text
00f7031f4ecbe360965e9012a7b2c7f713f1dc0315eee73b2eec418a57f20fa6
0136e4bde0e4e9511f0394cefd5b06c21f8534d17eac88dc87b3f9a100aa48dc
02cbc1043f5991259e71669d7bce7f5d5442d042c45909856064d1f9518b75ba
0311dcfa53376ffe166231f91e97d26e75fd52d3057be2988cd54d439c28ed91
042c1802259254dc52523c510fd34bcdafd622432bcd425de26c9f1aab0052a2
```

These recordings are from the external licensed STT replay corpus. No audio file is in this change.
This small probe does not measure recognition quality, human pause acceptance, or target-device capacity.

Eight isolated source mutations each gave an unsatisfactory result in its target test:

1. A heartbeat that waits for an audio frame.
2. Two complete results for one turn.
3. Work that continues after turn cancellation.
4. No forwarding of the VAD onset to STT.
5. No `finish()` call at the audio bound.
6. Acceptance after a non-SQLite store failure.
7. Refusal of the inclusive audio-frame maximum.
8. Continued source input after `final`.

The non-SQLite acceptance task refuses a store failure.
A typed `TurnExistsError`, not error text, selects HTTP `409` for concurrent opens of the same turn.
The `feature.yml` template tells users not to include secrets or household recordings.
These checks include no device trial, cloud call, publication, or commit.

## Audio stream boundary checks

Date: 2026-10-25 (UTC).

The client and server accept the inclusive 32,021-byte audio-frame maximum.
The client TTS test also checks that a 32,022-byte frame closes with code `1009`.
The STT gateway imports its audio-byte bound from the provider. There is one definition.

The tests use `sqlite3.OperationalError` to stop `stt_partial`, `stt_final`, and `speaker_result` writes.
Before a `final` result, the server tries to write a `stt_failed` record and sends one error.
The error stays available if the server cannot write that record.
After a `final` result, a speaker-write failure adds no error message or terminal timing event.
The metrics endpoint counts that failure. A log entry contains no error text or transcript text.

A barrier test sends a late frame after the input deadline and before the endpoint record.
The receiver drops that frame. The stream completes with one `final` result.

The server refuses a second active stream for the same turn with code `1008` and `reason` `audio turn active`.
That stream writes no timing rows and does not release the first stream's slot.
Tests check the same slot after a complete result, provider error, malformed input, and disconnect.
Sequential streams follow the turn-existence and satellite-access rules. They can add different STT records to the same stored ID.

The device, audio, and subscription routes use one 100 ms close timeout.
Tests with peers that do not reply to close frames check slot release on all three routes.

Commands from the server repository:

```sh
uv run pytest tests/test_audio_gateway.py tests/contract/test_streaming_stt.py -q
task check
UV_LINK_MODE=copy UV_PROJECT_ENVIRONMENT="$CHECK_ENVIRONMENT" uv run --locked --python 3.14.2 pytest tests/ -q
unshare -rn sh -c 'ip link set lo up && UV_OFFLINE=1 uv run --locked pytest -q'
uv run python "$REPLAY_PROBE"
uv run python "$MUTATION_PROBE"
uv run --project "$WORKSPACE/assist-live" python "$WORKSPACE/assist-live/tools/check_public_tree.py" --history --root . --private-denylist "$PRIVATE_DENYLIST"
```

The new regression tests initially gave `15 failed, 2 passed, 22 deselected`.
The same tests then gave `17 passed, 22 deselected`.
The two initial satisfactory tests checked the oversized frame and the device close timeout.
Set `ASSIST_LIVE_MODEL_CACHE` to the external turn-model cache before these commands.

The complete checks gave these results:

```text
Gateway tests: 32 passed in 44.93s
Python 3.14.3: 545 passed in 96.29s
Python 3.14.2: 545 passed in 130.42s
No external network, loopback up: 545 passed in 129.12s
Ruff: All checks passed!
Mypy: Success: no issues found in 35 source files
PASS server bootstrap
PASS isolated client and server packages
PASS asset licenses
PASS own Git root
PASS public data matches=0
PASS real Parakeet and real detector: 5 replay clips
PASS finding mutations: 9/9 killed; sources parse; worktree unchanged
```

The history secret check and the two Gitleaks checks also gave `PASS`.
The relative public-tree step reported `NOT CHECKED public tree` because the worktree has no sibling integration checkout.
The explicit canonical checker supplied that check with history and the private denylist.

The replay used the same five source WAV digests in the streaming verification section above.
Each stream sent one `final`, followed by `speaker_result` and `end`. Its `final.text` equaled the provider's `finish()` result.
All five streams kept transcript text out of the timing store.

The nine mutations remove each boundary guard, the post-final error guard, slot release, or slot ownership.
Each changed source parsed before its target test gave an unsatisfactory result. No mutant changed the working source.
These checks include no device trial, cloud call, publication, or commit.

## Sentence-level local voice synthesis (2026-10-25)

The local provider uses Piper 1.8.0, `en_US-lessac-medium`, native 22050 Hz mono int16 PCM, and four ONNX intra-op `threads`.
The voice and configuration came from the manifest download plan. Each file agreed with its pinned SHA-256 before loading.
No voice bytes or synthetic audio are in the repository.

Initial command:

```sh
uv run --locked pytest tests/providers/test_piper.py tests/contract/test_streaming_tts.py tests/test_ci.py -q
```

Initial result:

```text
ImportError: cannot import name 'TTSAudio' from 'assist_live_client.models'
```

The legacy-format refusal test also gave `Failed: DID NOT RAISE ProtocolError` before the guard was available.
The native-format schema and checker-digest tests also gave unsatisfactory results before their changes.

Commands and satisfactory results:

```sh
uv run --locked pytest tests/providers/test_piper.py -q
uv run --locked pytest tests/providers/test_piper.py tests/contract/test_streaming_tts.py tests/test_ci.py -q
ASSIST_LIVE_MODEL_CACHE="$TURN_MODEL_CACHE" task check
UV_PROJECT_ENVIRONMENT="$FLOOR_ENVIRONMENT" uv run --locked --python 3.14.2 pytest tests/ -q
unshare -rn sh -c 'ip link set lo up && UV_OFFLINE=1 uv run --locked pytest -q'
uv lock --check
uv run --locked python tools/check_assets.py --manifest assets/manifest.json --release
actionlint
uv run --project "$WORKSPACE/assist-live" python "$WORKSPACE/assist-live/tools/check_public_tree.py" --history --root . --private-denylist "$PRIVATE_DENYLIST"
```

Set `ASSIST_LIVE_MODEL_CACHE` to the external turn-model cache for each suite.
`TURN_MODEL_CACHE` names that cache. `FLOOR_ENVIRONMENT` names an external Python 3.14.2 environment.

```text
Provider tests: 15 passed
Provider, client contract, and CI tests: 42 passed
task check: 568 passed in 29.08s
Python 3.14.2: 568 passed in 37.62s
No external network, loopback up: 568 passed in 39.46s
Ruff: All checks passed!
Mypy: Success: no issues found in 37 source files
PASS CI boundaries
PASS server bootstrap
PASS isolated client and server packages
PASS asset licenses
Lock check: 62 packages, exit 0
actionlint: exit 0
PASS own Git root
History secret check: PASS
PASS public data matches=0
```

The relative public-tree step reports `NOT CHECKED public tree` because this worktree has no sibling integration checkout.
The explicit canonical checker supplied that check with history and the private denylist. Gitleaks found no leaks in files or history.

The HTTP probe and the latency probe used external scratch scripts:

```sh
uv run --locked python "$ASSIST_LIVE_TTS_PROBE"
uv run --locked python "$ASSIST_LIVE_TTS_MEASUREMENT"
```

The HTTP probe sent text in three parts, with 150 ms and 500 ms pauses.
It sent `3.` and `5 degrees. ` in different parts. The last fragment had no punctuation.
The client received the format at 2.48 ms, the first audio at 239.12 ms, and sentence `0` end at 239.27 ms.

The first sentence text completed at 153.57 ms. The client received the last text part at 654.24 ms.
Sentence `1` end was at 689.02 ms. All times use one monotonic clock relative to probe start.
Result: `PASS HTTP client → route → native Piper → typed items; audio before text end`.

The [local TTS provider record](providers/tts-local.md) gives the measured p50 and p99 latency for one and four TTS sessions.
It also gives the same configurations with four Parakeet sessions and p99 event-loop lag at a 100 ms heartbeat interval.
The four Parakeet sessions used the pinned models and decoded synthetic Piper audio at 16 kHz for the probe only.
The production path has no sample-rate conversion. The probe checked `intra_op_num_threads=4` on the loaded Piper session.

Twelve numbered mutations each made a target test give an unsatisfactory result:

1. Wait for complete text: first-audio test timed out.
2. Drop the last fragment: the sentence assertion did not agree.
3. Divide `3.5` at the decimal point: the sentence assertion did not agree.
4. Accept an unlisted voice: the necessary `ValueError` did not occur.
5. Remove the sentence-end control: route contract timed out before the sentence end.
6. Supply cancelled audio to the next session: the next session received incorrect bytes.
7. Change `tts()` from bytes to typed items: the legacy byte assertion did not agree.
8. Accept 22050 Hz through the legacy API: the necessary `ProtocolError` did not occur.
9. Bypass voice-file hashes: the necessary SHA-256 error did not occur.
10. Use the STT executor for TTS: a full STT queue refused the TTS request.
11. Accept a fifth inference: the necessary `TTSBusyError` did not occur.
12. Remove the downloaded checker digest: the CI output did not contain the known SHA-256.

Each Python mutation parsed and ran before its behavioral assertion gave an unsatisfactory result.
The four changed Python modules agreed with their pre-mutation snapshots after restoration. The 42 target tests then gave satisfactory results.

The installed wheel metadata and license files supplied the runtime package records in `THIRD_PARTY_NOTICES.md`.
Piper and pathvalidate each declare Python `>=3.9`. The workspace floor stays `>=3.14.2`.

Sources: https://pypi.org/pypi/piper-tts/1.8.0/json and https://pypi.org/pypi/pathvalidate/3.3.1/json, accessed 2026-10-25.
Piper declares `GPL-3.0-or-later`. pathvalidate declares `MIT License`.
The Piper wheel has no program copyright line. Its GPL text has a Free Software Foundation copyright line, which is not a Piper copyright statement.

The client dependency ranges did not change. The typed API accepts 22050 Hz and keeps sentence boundaries.
The bytes-only API refuses that rate before audio because a legacy consumer can use a constant 16 kHz WAV header.
Target-device measurements and a listening check stay open. No cloud call, device trial, publication, or commit is part of these checks.

## Incremental sentence assembly (2026-10-25)

Abbreviation-dense input made the assembler examine the complete prefix for each text part on the event loop.
The assembler keeps character, boundary, and token state across parts. It does not examine previous text again.
The abbreviation spelling has a five-character limit. A constant-state check identifies dotted initials without a token-length limit.

Opening straight or curly quotation marks and brackets do not change abbreviation lookup.
Decimal numbers, ellipsis, the last fragment, and the 16384-character limit keep their contracts.

Initial command:

```sh
uv run --locked pytest tests/providers/test_piper.py -k 'below_200 or scaling_stays or opening_quotes or curly_quoted' -q --tb=short
```

Initial results:

```text
9 failed, 19 deselected in 21.54s
Abbreviation-dense cap test: subprocess.TimeoutExpired after 10 seconds
4000/8000-character scaling test: subprocess.TimeoutExpired after 10 seconds
Seven quotation-mark and bracket cases: sentence assertions did not agree
```

Each performance test runs in a subprocess with a 10-second limit, so a slow assembler cannot stop the complete test suite indefinitely.
The maximum-input test asserts a time below 200 ms. The scaling test uses three samples at each length and asserts a median ratio below 3.
The heartbeat test asserts p99 loop lag below 20 ms, with a 100 ms heartbeat and 1 ms between streams.

Measured results on the development host, with a one-minute load of 24.70:

| Measurement | Result |
|---|---:|
| 16383 characters, one-character parts | 7.411 ms |
| 4000 characters, median | 1.806 ms |
| 8000 characters, median | 3.648 ms |
| Scaling ratio | 2.020 |
| Heartbeat p99 lag | 6.416 ms |
| Maximum stream time during heartbeat test | 9.990 ms |
| Complete streams during heartbeat test | 161 |
| Heartbeat samples in 1.2 seconds | 13 |

The equivalent boundary probe used 30 replies with three deterministic input sequences each.
All 90 sentence lists agreed with the lists captured before the change.
The two quoted-abbreviation examples and one bracket example each give one sentence.
A set of 10000 deterministic one-character input sequences agreed with the previous assembler on punctuation, whitespace, decimals, and initials.

Commands for the external probes:

```sh
uv run --locked python "$ASSEMBLY_BOUNDARY_PROBE" before
uv run --locked python "$ASSEMBLY_BOUNDARY_PROBE" after
```

Results:

```text
PASS captured 90 baseline feeds and 3 quoted cases
PASS 90/90 feed segmentations unchanged; 3/3 quoted cases corrected
PASS 10000 deterministic character-feed differential cases
Provider tests: 28 passed in 4.62s
Mypy: Success: no issues found in 37 source files
Ruff: All checks passed!
```

Gate commands:

```sh
uv run --locked pytest tests/providers/test_piper.py -q
ASSIST_LIVE_MODEL_CACHE="$TURN_MODEL_CACHE" task check
UV_PROJECT_ENVIRONMENT="$FLOOR_ENVIRONMENT" uv run --locked --python 3.14.2 pytest tests/ -q
unshare -rn sh -c 'ip link set lo up && UV_OFFLINE=1 uv run --locked pytest -q'
uv run --project "$WORKSPACE/assist-live" python "$WORKSPACE/assist-live/tools/check_public_tree.py" --history --root . --private-denylist "$PRIVATE_DENYLIST"
```

Set `ASSIST_LIVE_MODEL_CACHE` to the external turn-model cache for each suite.
Results:

```text
task check: 581 passed in 70.31s
Python 3.14.2: 581 passed in 46.45s
No external network, loopback up: 581 passed in 43.77s
PASS CI boundaries
PASS server bootstrap
PASS isolated client and server packages
PASS asset licenses
PASS own Git root
History secret check: PASS
PASS public data matches=0
```

The relative public-tree task reports `NOT CHECKED public tree` because the worktree has no sibling integration checkout.
The explicit canonical checker supplied the history and private-data check. Gitleaks found no leaks in files or history.
No runtime dependencies or public signatures changed.

Two mutation checks tested the new guards:

1. Remove opening-delimiter normalization: all seven quotation-mark and bracket tests gave unsatisfactory sentence lists.
2. Examine the complete prefix again: the 16383-character test took 2324.13 ms, and the scaling ratio increased to 3.654.

The second mutation made the maximum-input and scaling assertions give unsatisfactory results, not only subprocess timeouts.
The parser agreed with its saved snapshot after restoration.

## Explicit cloud voice adapters

Date: 2026-10-25 (UTC).
The provider data-use and protocol sources are in [Cloud voice services](providers/cloud.md).

The initial command was:

```sh
uv run pytest tests/providers/test_deepgram.py tests/providers/test_elevenlabs.py -q
```

Initial result:

```text
ModuleNotFoundError: No module named 'assist_live_server.providers.deepgram'
ModuleNotFoundError: No module named 'assist_live_server.providers.elevenlabs'
2 errors in 0.17s
```

The adapters supply constructors without cloud factory entries.
Each connection sends credentials only in the documented authentication header.
Tests use fake WebSocket servers with the documented request and response fields.
The fake-server fixture refuses other TCP destinations and DNS queries.
Its teardown also finds refused connections when an adapter catches their errors.

The adapter tests examine reconnect opt-out, first audio before input end, text order, flush, cancellation, and credential protection.
Other tests examine redirect refusal, character times, PCM chunk limits, and cleanup after the last response.
These tests are protocol checks, not live latency measurements.

Live checks: `NOT RUN (needs operator credentials and spend approval)`.

### Cloud adapter repository checks

Date: 2026-10-26 (UTC).
The model cache uses `${XDG_CACHE_HOME:-$HOME/.cache}/assist-live/turn` through `ASSIST_LIVE_MODEL_CACHE`.
The environment also sets `UV_LINK_MODE=copy`.

Command:

```sh
uv run pytest tests/providers/test_deepgram.py tests/providers/test_elevenlabs.py -q && task check && uv run python tools/check_assets.py --manifest assets/manifest.json --release
```

Result:

```text
53 passed in 0.46s
93 files already formatted
All checks passed!
PASS CI boundaries
Success: no issues found in 39 source files
PASS pinned turn models fetched with SHA-256 checks
634 passed in 31.13s
PASS server bootstrap
PASS isolated client and server packages
PASS isolated client and server packages
PASS asset licenses
NOT CHECKED public tree
PASS asset licenses
```

Gitleaks found no leaks in files or the 37-commit history.
The relative public-tree task has no sibling integration checkout. The explicit canonical check below supplies this gate.

Command:

```sh
UV_PROJECT_ENVIRONMENT=$SCRATCH/venv3142 uv run --locked --python 3.14.2 pytest -q
```

Result: `634 passed in 36.01s`.

Command:

```sh
unshare -rn sh -c 'ip link set lo up && UV_OFFLINE=1 uv run --locked pytest -q'
```

Result: `634 passed in 31.33s`.
The suite completed with no external network and with loopback available for fake servers.

The ASD-STE100 checker found 0 findings in `docs/providers/cloud.md`, `STRUCTURE.md`, and this record.

Command:

```sh
uv run --project $WORKSPACE/assist-live python $WORKSPACE/assist-live/tools/check_public_tree.py --history --root . --private-denylist $WORKSPACE/.opencode/private/denylist.txt
```

Result:

```text
PASS own Git root
History secret check: PASS
PASS public data matches=0
```

Six mutation checks made isolated copies of the server source.
The Python parser accepted each copy. Each test loaded its copy from the isolated path.
Each mutation caused one unsatisfactory behavioral test result:

1. Remove opt-out on reconnect: unsatisfactory request-option assertion.
2. Put the credential in a log: unsatisfactory credential-protection assertion.
3. Use the default chunk schedule: unsatisfactory initial-message assertion.
4. Add a second 120-character text buffer: first-audio timeout before input end.
5. Remove flush: unsatisfactory flush-message assertion.
6. Call a cloud constructor from the default factory: unsatisfactory default-provider assertion.

No mutation changed the working source. No commit or live cloud check occurred.

### Cloud response limits

Date: 2026-10-26 (UTC).
Fake-server tests sent too many committed transcript segments, interim text, `alignment` text, and PCM audio.
The initial limit tests gave 9 unsatisfactory results. The cumulative `alignment` test also gave an unsatisfactory result after sentence punctuation changed.
The fragment limit did not test a total budget across complete sentences.
The count-free history-result test also found the commit count in this record.

The Deepgram receiver limits committed message count, segment bytes, and total transcript bytes before it keeps new text.
The ElevenLabs receiver limits each `alignment` message, total `alignment` bytes, total audio bytes, and stream time.
The tests examine socket closure, static errors, memory use, audio limits, and accepted transcript boundaries.
The [cloud provider contract](providers/cloud.md) gives the limits and their units.

Command:

```sh
uv run --locked pytest tests/providers/test_deepgram.py tests/providers/test_elevenlabs.py tests/turn/test_profiles.py::test_profile_documentation_records_particle_cost_without_fixed_ref_counts -q
```

The initial corrected limit checks gave `63 passed in 0.66s` before the boundary-control tests.

The complete provider suite then gave `80 passed in 0.71s`.
This includes text-derived time and PCM budgets, quiet `partial` results, optional `is_final` flags, request logging, and the URL-parser dependency.
Long reply controls use 160 seconds of output at 16000, 22050, and 24000 Hz.
Short-input controls reject audio above the allowance for the text sent.
The deadline test changes the monotonic clock at a message boundary. It does not wait for real-time audio playback.

Cancellation tests call only the cancellation operation before they examine socket, HTTP session, and task state.
The STT test waits for the cleanup task that `cancel` itself schedules. It does not use `aclose` to close the session first.
The TTS test cancels its pending stream read and examines cleanup without one more stream close.

Eleven mutation checks removed transcript limits, `alignment` limits, output budgets, cancellation cleanup, the input ceiling, and the URL-parser dependency.
Each changed copy gave an unsatisfactory test result. The working source did not change during the checks.
The logging default stays the provider default, `enable_logging=True`. An explicit adapter option can request `False` for an eligible account.
The provider contract records the public logging, account restriction, and PCM format sources.

## Provider destinations and speaker metadata

Date: 2026-10-26 (UTC).

Initial command:

```sh
uv run pytest tests/test_destinations.py tests/test_speaker.py tests/contract/test_streaming_tts.py -q
```

Initial result: `22 failed, 8 passed`.
The failures included `ModuleNotFoundError: No module named 'assist_live_server.destinations'`.

Plan command: `69 passed in 1.28s`.

Expanded command:

```sh
uv run pytest tests/test_destinations.py tests/test_speaker.py tests/test_audio_gateway.py tests/contract/test_streaming_tts.py -q
```

Expanded command: `78 passed in 1.68s`.
The tests use synthetic PCM and local fake HTTP and WebSocket services.
No paid cloud request or live Murdock request ran.
The Murdock request shape comes from release `v0.13.0`, as recorded in `configuration.md`.

The health matrix checks STT-only, TTS-only, full, and disabled configurations.
Its initial TTS-only result was `assert False is ((False or True))`.
The client and SQLite tests check unchanged transcripts, speaker metadata, and the two transcript options.
Speaker names use NFC, 1 to 64 characters, and at most 256 UTF-8 bytes.
Invalid names have no stored value and no truncated value. Counters identify each drop cause without the name.

The DNS tests check configuration answers and connection answers independently.
They also check the HTTP host, the explicit TLS name, and the destination class of the selected connection.
Standard address definitions use integer octets and prefix lengths, not deployment addresses.

The Python parser accepted 23 isolated source mutations. Each mutation caused a behavioral test failure:

1. Check DNS only at configuration load.
2. Use `is_private` as the address policy.
3. Follow an HTTP redirect.
4. Load a cloud provider because of a credential.
5. Accept a cloud provider with `local_only`.
6. Add a speaker prefix to the transcript.
7. Write speaker audio to a file.
8. Remove TTS from health.
9. Set transcript storage to `true` by default.
10. Remove NFC from speaker names.
11. Accept control characters in speaker names.
12. Accept a speaker name one character above the limit.
13. Accept an empty speaker name.
14. Accept whitespace at the start or end of a speaker name.
15. Accept a display name in a different event `stage`.
16. Accept a display name in the provider key.
17. Do not count a dropped speaker name.
18. Decrease the speaker-name byte limit by one.
19. Remove the factory destination check at request selection.
20. Put a speaker name in a log message.
21. Put a speaker name in a metric dimension.
22. Truncate a speaker name before storage.
23. Use the pinned address as the TLS name.

The working source did not change for these tests.

Repository commands:

```sh
ASSIST_LIVE_MODEL_CACHE="$MODEL_CACHE" task check
UV_LINK_MODE=copy ASSIST_LIVE_MODEL_CACHE="$MODEL_CACHE" UV_PROJECT_ENVIRONMENT="$FLOOR_ENV" uv run --locked --python 3.14.2 pytest tests/ -q
ASSIST_LIVE_MODEL_CACHE="$MODEL_CACHE" unshare -rn sh -c 'ip link set lo up && UV_OFFLINE=1 uv run --locked pytest -q'
```

The first repository, floor-Python, and network-blocked runs each had one unsatisfactory documentation check:
`test_profile_documentation_records_particle_cost_without_fixed_ref_counts`.
Formatting, lint, CI boundaries, and mypy gave satisfactory results. The network-blocked run had loopback enabled.

The ASD-STE100 check found no findings in `configuration.md`, `protocol.md`, or `STRUCTURE.md`.
The canonical public-tree check gave `PASS public data matches=0`.
No commit occurred.

Complete runs on 2026-10-26 use the current tree:

Repository gate: `733 passed in 24.46s`.

Floor Python: `733 passed in 24.43s`.

Network-blocked suite: `733 passed in 22.88s`.

The plan commands and repository gate ran from `2026-10-26T09:01:04Z` to `2026-10-26T09:01:42Z`.
The floor command ran from `2026-10-26T09:01:04Z` to `2026-10-26T09:01:29Z`.
The network-blocked command ran from `2026-10-26T09:02:22Z` to `2026-10-26T09:02:46Z`.
The documentation history-count check gave a satisfactory result in each run.
The repository check also gave `PASS server bootstrap`, `PASS isolated client and server packages`, and `PASS asset licenses`.
Gitleaks found no leaks in the working tree or history.

The worktree has no adjacent copy of the canonical checker. Its `task check` public-tree step reports `NOT CHECKED public tree`.
The canonical command below checks the working tree and history with the private denylist:

```sh
uv run --project "$WORKSPACE/assist-live" python "$WORKSPACE/assist-live/tools/check_public_tree.py" --history --root . --private-denylist "$WORKSPACE/.opencode/private/denylist.txt"
```

Result: `PASS public data matches=0`.

## Health readiness and backend synthesis

Date: 2026-10-26 (UTC).

Initial command:

```sh
uv run pytest tests/contract/test_health.py tests/contract/test_streaming_tts.py -q
```

Initial result: `9 failed, 11 passed`.
The response did not have the nested `capabilities` object. The client did not export `HealthCapabilities`.
The legacy backend also sent a 16000 Hz format for declared 22050 Hz audio.

Complete command:

```sh
uv run pytest tests/test_destinations.py tests/test_speaker.py tests/test_audio_gateway.py tests/contract/test_streaming_tts.py tests/contract/test_health.py -q
```

Health-inclusive command: `88 passed in 1.72s`.
The health body has `version`, `healthy`, and `capabilities` only.
`healthy` shows store and replay readiness without a provider condition.
The client keeps `health()` and adds `health_capabilities()`. An older body gives two `false` function flags without an error.

The legacy backend stays available for embedding code and uses the TTS gateway.
Its `audio_format` field declares the sample rate. Each sentence must end with `sentence_end`.
The gateway refuses a missing format, a missing last marker, and an incorrect sentence index.
An `error` response before audio also stops the client sender before cleanup.

Five more isolated checks gave unsatisfactory behavioral test results:

24. Make legacy output use 16000 Hz.
25. Accept a backend sentence without its last marker.
26. Accept an incorrect backend sentence index.
27. Make health readiness use an audio provider condition.
28. Advertise audio functions for an older server without `capabilities`.

All 28 changed copies gave the necessary test failure. The working source did not change during these checks.

## Speaker response and provider registry checks

Date: 2026-10-26 (UTC).

Local fake-server checks use unmatched cosine distances of `1.4` and `2.0`.
The two distances must give an empty-name `speaker_result` message and a recorded event with the distance.
Distances above `2` or below `0` get `ValueError("invalid speaker result")`.
The store refuses those invalid distances too.

The server transcript option controls the route and the SQLite writer before requests start.
Tests use all four server-option and turn-option combinations, with an opposite initial store option.
Only two `true` values let the server store transcript text. Default-value tests also change each default to `true` in an isolated source copy.

Configuration uses the STT and TTS registry helpers for names, destinations, and construction.
A helper call can select a cloud provider, but a credential alone cannot select one.
A provider supplied with `tts_provider` declares its identifier without a destination-based name guess.

Concurrent speaker results have their own destination. Missing response fields get a constant `ValueError`.
Speaker URLs with a user or a password are invalid. An empty user does not change this rule.

The repair tests ran before the source repairs and gave unsatisfactory results.
The baseline checks and each repair mutation ran against isolated copies. No mutation changed the working source.
Mutation results: `PASS numbered mutations=28` and `PASS repair mutations=16`.

## Text limits and TTS stream end

Date: 2026-10-26 (UTC).

The TTS gateway adds one last sentence marker if provider audio is after the last marker.
Aligned streams keep their own markers. Nonempty text without audio gets `tts_failed`.
Empty and whitespace-only text can end cleanly without audio or sentence markers.

The client divides large text parts at code-point boundaries.
It measures the complete JSON message, with JSON-escaped text, before it sends each part.
The fake server gets ASCII text, JSON-escaped text, and four-byte characters unchanged.

The transcript budget is 16000 JSON-escaped bytes, without the two outer quotation marks.
Deepgram and the local STT gateway use this budget. It fits the two control messages, `final` and `partial`.
Text above the budget gives one terminal `stt_failed` error. The gateway does not send oversized text.

The server keeps the dependency pin `yarl==1.25.1`.
The public `SentenceAssembler` keeps the same sentence rules.

Commands from the repository root:

```sh
uv run --locked pytest -q tests/contract/test_streaming_tts.py tests/contract/test_streaming_stt.py tests/providers/test_deepgram.py tests/providers/test_piper.py -k 'configured_cloud_tts_factory or covers_only_audio or splits_text_to_actual or transcript_cap or local_final_deliverable_bound or public_sentence_assembler'
uv run --locked pytest -q tests/providers/test_deepgram.py -k cloud_transcript_encoded_budget --tb=short
uv run --locked pytest -q tests/contract/test_streaming_tts.py -k 'configured_cloud_tts_factory and (empty or whitespace)' --tb=short
uv run --locked pytest -q tests/contract/test_streaming_tts.py tests/contract/test_streaming_stt.py tests/providers/test_deepgram.py tests/providers/test_elevenlabs.py tests/providers/test_piper.py tests/test_audio_gateway.py --tb=short
```

Initial results: `22 failed, 2 passed, 106 deselected in 4.94s` and `4 failed, 4 passed, 48 deselected in 0.19s`.

The first command gives `30 passed, 115 deselected`.
The initial results came from an earlier `-k` expression that did not select the 8 `test_local_final_deliverable_bound` tests.
If the gateway sends the local `final` message without the transcript budget, 4 of these 8 tests give a failure.

The empty-text check first gave `2 failed, 25 deselected in 0.49s` with `ProtocolError: audio refused`.

The complete test run gave `195 passed in 5.79s`.

Thirteen isolated mutations test missing or duplicate markers, silent output, text division, byte size, JSON-escaped text, transcript limits, and the public assembler.
They also test the empty-text rule and the dependency pin.
Result: `PASS numbered mutations=13`. The working source did not change during these checks.

## TTS sentence text positions

Date: 2026-10-26.

The protocol contract is in `docs/protocol.md`.
Request positions count Unicode code points, not encoded bytes or graphemes.
Piper gives positions from the sentence assembler.
ElevenLabs gives a request position only when the sentence text from `alignment` agrees with the request sentence after whitespace normalization.
The last added gateway marker gives the full input count.
Legacy backend markers have no position.

The initial position command was:

```sh
uv run --locked pytest -q tests/providers/test_piper.py -k positions
```

Result: `11 failed, 29 deselected in 0.87s`.
The error was `AttributeError: 'TTSSentenceEnd' object has no attribute 'text_end'`.

The initial protocol, cloud, and health checks gave `16 failed, 22 passed, 77 deselected in 0.48s`.
The schema refused `text_end`. The gateway had no request option. The health body had no position flag.

The property test uses random text and random code-point divisions.
For each marker, the test checks this equality:

```python
" ".join(full_text[:text_end].split()) == " ".join(" ".join(spoken_sentences).split())
```

This normalizes whitespace on each side. The right side connects the spoken sentences through the current marker.
Tests also check nondecreasing positions and the unsaid suffix.

Historical decoders at `8f3d60a` and `eb35c61` refuse unknown request and marker keys.
The historical decoders accept default server markers.
The historical server decoders accept the two default client TTS methods.
The historical decoders refuse the explicit position option.
Thus the client requests positions only after the caller reads the server's health flag.
The method option and the missing health flag default to `false`.

The mutation checks gave `PASS 25/25 behavioral mutations killed; all source files restored`.
The selected tests gave `173 passed in 3.02s`.

Commands from the repository root:

```sh
export UV_LINK_MODE=copy
export ASSIST_LIVE_MODEL_CACHE="${XDG_CACHE_HOME:-$HOME/.cache}/assist-live/turn"
task check
UV_PROJECT_ENVIRONMENT="$FLOOR_ENV" uv run --locked --python 3.14.2 pytest -q
unshare -rn sh -c 'ip link set lo up && UV_OFFLINE=1 uv run --locked pytest -q'
uv run --project "$WORKSPACE/assist-live" python "$WORKSPACE/assist-live/tools/check_public_tree.py" --history --root . --private-denylist "$PRIVATE_DENYLIST"
```

`FLOOR_ENV` selects an isolated temporary environment. `PRIVATE_DENYLIST` selects the local privacy input.

| Check | UTC time on 2026-10-26 | Result |
| --- | --- | --- |
| `task check` | 10:42:03Z to 10:42:40Z | Exit 0. `831 passed in 30.74s`. |
| Python 3.14.2 | 10:42:03Z to 10:42:35Z | `831 passed in 31.57s`. |
| Offline network namespace | 10:42:03Z to 10:42:35Z | `831 passed in 31.55s`. |
| Privacy, history, and compatibility | 10:42:03Z to 10:42:07Z | All checks give exit 0. |
| ASD-STE100 | 10:42:03Z to 10:42:07Z | `docs/protocol.md`: 0 findings. `docs/verification.md`: 0 findings. |

The load averages before the complete gates were `6.86, 7.67, 8.74`, below the limit of `32`.
Formatting checked `101` files. Ruff gave `All checks passed!`.
Mypy gave `Success: no issues found in 43 source files`.
The bootstrap, isolated client and server packages, and asset license checks gave `PASS`.
Gitleaks found no leaks in files or checked history.

The embedded public-tree command gave `NOT CHECKED public tree` because this worktree has no sibling checkout for that tool.
The canonical command above ran the full check:

```text
PASS own Git root
PASS history secrets
PASS public data matches=0
```

The publishable-file count check found `denylist=0 home_paths=0 private_ipv4=0`.
The historical compatibility check gave `PASS` for each revision and each default TTS method.
No cloud service or paid API was necessary.

## TTS sentence position proof

Date: 2026-10-26.

The contract is in `docs/protocol.md`.
An ElevenLabs position is correct only when request and `alignment` sentence text agrees after whitespace normalization.
The first mismatch stops positions for that marker and each subsequent marker.
`normalizedAlignment` without `alignment` also stops positions for the remaining part of the stream.
The audio and sentence markers continue when text does not agree or the provider gives more sentences.

Tests include month and abbreviation expansion, decimal spelling, different sentence structures in the two `alignment` fields, and a mismatch in the middle.
They also check whitespace normalization, divided words, and the same sentence after positions stop.
The two client TTS methods ignore incoming positions without the request option.
With the option, the position checks apply.

The initial full suite gave `29 failed, 831 passed in 25.21s`.
The document test refused the history count. The other failures showed unproved positions and a turn failure for more provider sentences.
The public record does not keep a commit count for these checks.

The full suite then gave `862 passed in 27.52s`.
The mutation checks gave `PASS 9/9 repair mutations killed by the full suite; all source files restored`.
The tests find a preference for `normalizedAlignment` and missing sentence text checks.
They find position recovery after a mismatch and turn failures when the provider gives more sentences.
They also find unrequested client positions and acceptance of decimal integer tokens.

Commands from the repository root:

```sh
export UV_LINK_MODE=copy
export ASSIST_LIVE_MODEL_CACHE="${XDG_CACHE_HOME:-$HOME/.cache}/assist-live/turn"
task check
UV_PROJECT_ENVIRONMENT="$FLOOR_ENV" uv run --locked --python 3.14.2 pytest -q
unshare -rn sh -c 'ip link set lo up && UV_OFFLINE=1 uv run --locked pytest -q'
uv run --project "$WORKSPACE/assist-live" python "$WORKSPACE/assist-live/tools/check_public_tree.py" --history --root . --private-denylist "$PRIVATE_DENYLIST"
```

The full suite runs after all file changes, with this document included.
The full checks run again after each result entry.

## Release artifact packaging

Date: 2026-10-26 (UTC).

The initial `uv run pytest tests/test_release.py -q` gave `1 failed`.
The error was `FileNotFoundError` for the missing initial app configuration file.
The test checks that the app has no HA API access.

The package check command is:

```sh
uv run pytest tests/test_release.py tests/test_main.py tests/test_ci.py -q
```

Result: `53 passed`. The tests include archive record mutations and server startup on loopback.
Bad configuration and an incorrect SHA-256 give one named failure line without secret values.

The native artifact commands are:

```sh
uv build --package assist-live-client
docker build --platform linux/amd64 --tag assist-live-server:check .

docker save --output "$RUNROOT/server-image.tar" assist-live-server:check
uv run python tools/check_release.py --wheel dist --image "$RUNROOT/server-image.tar" --assets assets/manifest.json
```

Result: `PASS release checks`. The image contains 42 recorded model-like package files, with 32980143 bytes in total.
The selected providers do not use 32960567 of these bytes. The image keeps all runtime wheel files without changes.

The client wheel uses `aiohttp<4,>=3.14.4` as its only `direct dependency`.
A new Python `3.14.2` environment installed this wheel and its dependencies only.
Result: `PASS isolated model-free client`. The environment had no server package or model runtime.

The app uses `root`. The standalone service uses UID `10001`.
The [HA options notice](https://developers.home-assistant.io/blog/2020/10/29/supervisor-update/#add-on-options) states that `/data/options.json` uses mode `600`.
It gives `root` as the default container user.

The [current HA folder document](https://developers.home-assistant.io/docs/apps/configuration/#folders) identifies `/data` as private app data with read and write access.
A local app container read root-owned mode-`0600` options and wrote its SQLite store to a root-owned `/data` directory.
Result: `PASS app started with root-owned mode-0600 options and wrote SQLite store`.
No live Supervisor installation test ran.

The [HA BuildKit document](https://developers.home-assistant.io/blog/2026/04/02/builder-migration/#update-dockerfiles) says that new builds do not use `build.yaml`.
The app uses Dockerfile base-image definitions, not the deprecated file.

The startup plan downloads models, tokenizers, and voices only. The build plan identifies installed runtime wheel sources.
The image checker compares installed versions and wheel hashes with these records.
It also checks model-like file bytes, source quotations, attribution, and license claims.

Seventeen isolated source mutations each gave an unsatisfactory behavior test result.
Result: `PASS numbered mutations=17`. The source tree did not change during the mutation checks.

The base image keeps its installer and headers without changes.
A runtime-image check makes sure that no compiler or `uv` is available.
The Dockerfile test refuses a base-image path deletion or a build-tool copy from the build environment.

Command: `ASSIST_LIVE_MODEL_CACHE="$MODEL_CACHE" task check`.
Results: `806 passed`, `Success: no issues found in 45 source files`, `PASS CI boundaries`, and `PASS asset licenses`.
The two isolated package checks gave `PASS isolated client and server packages`.
The `secret scans` found no leaks in the files or history.

The worktree has no sibling privacy-checker directory, so the task prints `NOT CHECKED public tree`.
The last privacy gate uses the canonical checker from the integration repository with `--history` and the private denylist.
This command does not change the public tree or its history.

CI has amd64 and aarch64 OCI builds that compare license inventories without a push.
No local aarch64 build or hosted run completed in this check.
The artifact workflow stays manual and fail-closed behind the publication approval `variable`.
No publication, registry login, tag, or release ran.

## Release packaging review checks

The review repair tests check telemetry before ONNX Runtime import, with an explicit `0` in the caller's environment.
They also check an empty registry, a provisioned registry, named health failures, and incorrect health refusals.
The repository-layout test accepts only `assist_live_server/config.yaml` in the release tree.
It checks the root repository descriptor and makes sure that no second app Dockerfile is available.

The app directory agrees with its `slug`. Its configuration uses `stage: experimental` and the default container init process.
The root Dockerfile supplies the service and app targets.

The local-only trial starts the service image with an empty model directory and network access for the approved startup downloads.
It records the eight pinned files, their sizes and SHA-256 values, and the download interval.
The next service run uses the same files with `--network none`.
Synthetic Piper audio supplies the Parakeet STT request through the client and server routes.

The network `syscall trace` includes provider initialization and the requests. A loopback connection supplies its positive control.
The trial also checks the image telemetry setting, the `installed distribution list`, and that no `telemetry_1ds` log line occurs.
The configuration document lists the examined package download paths and their local-only status.

The release-record mutations add an unlisted model file, change the `fbanks.npz` bytes, remove its record, remove a source quotation, and change the `license label`.
Each mutation must give a named release failure without a traceback.
The unchanged image is the positive control.

The full gates run after all source and documentation changes.
No history length is part of the privacy result record.

The app folder and its slug use `assist-live-server`. This name is different from the Python package name.

## Startup runtime imports

Date: 2026-10-26.

The Python `3.14.2` and `3.14.3` CI checks reported `5 failed, 901 passed`.
The failure line included `[W:onnxruntime:Default, device_discovery.cc:95 GetPciBusId] Skipping pci_bus_id`.
An eager detector import loaded ONNX Runtime before configuration and model checks.
The Hyper-V CI host then emitted a PCI device-discovery warning on stderr.

The command sets `ORT_DISABLE_TELEMETRY=1` before provider setup. The caller cannot override this value.
Shared path and SHA-256 checks do not import the detector.
The detector loads ONNX Runtime only when it makes a model runtime, after the model checks.
The server imports `app` after configuration, download checks, and selected provider setup.

Subprocess tests examine `sys.modules` after a live health check, disabled-provider startup, bad configuration, and bad cached hashes.
These paths must not load ONNX Runtime. Their stderr assertions stay empty.
A synthetic selected Piper module imports ONNX Runtime only after telemetry and cached-file checks.
Other subprocess tests check missing and broken runtimes, named startup failures, and detector construction failures.

Command: `uv run --locked pytest -q tests/test_main.py -k 'valid_startup or health_failure or bad_configuration or bad_cached_hash'`.
RED result: `6 failed, 10 deselected` with `AssertionError: assert ['onnxruntime', ...] == []`.
Command: `uv run --locked pytest -q tests/test_main.py`.
GREEN result: `22 passed`.

The eager-import mutation gave `6 failed, 16 deselected` in the no-import tests.
The telemetry-override mutation gave `3 failed, 3 passed, 16 deselected`.
The eager detector mutation gave `2 failed, 20 deselected` in the construction tests.
The provider-before-hash-check mutation gave `6 failed, 16 deselected`.
The last gates use source with no mutations.

## Health policy and destinations

Date: 2026-10-27 (UTC).

The authenticated health body reports `local_only` and the configured STT, TTS, and speaker destinations.
Missing fields from older servers give `None`. Servers without configuration report `local_only: null`.
The speaker field uses the completed address check, not a new DNS request.
Unauthenticated requests get `401 unauthorized` with no configuration information.

Command: `uv run --locked pytest -q tests/contract/test_health.py`.
RED result: `23 failed, 1 passed`, with `AttributeError: 'HealthCapabilities' object has no attribute 'local_only'`.
Command: `uv run --locked pytest -q tests/contract/test_health.py tests/test_speaker.py`.
GREEN result: `67 passed`.

The health tests check local-only on and off, local and cloud STT, TTS-only operation, and missing or unchecked speaker plug-ins.
Configuration checks must refuse cloud STT with local-only on before server startup.
Loaded speaker tests use synthetic local and documentation addresses. Health requests must not resolve those addresses again.

The clients at `8f3d60a`, `eb35c61`, and `b4a9202` accept the new default response without negotiation.
Their initial health routes also accept the current client. Missing policy and destination fields decode to `None`.
The first two client decoders read only `stt` and `tts`. The third also reads `text_positions`.
All three ignore unknown top-level keys and unknown keys in `capabilities`.

Sixteen mutations each gave a test failure.
They changed policy reporting, provider or speaker destinations, missing parts, authentication, DNS access, defaults, field validation, and completed address checks.
The last gates use source with no mutations.

## Current speaker destination state

Date: 2026-10-28 (UTC).

Speaker health reports a completed class only for a literal IP address. A hostname always reports `unknown`.
Each new request clears the class before resolution. Only the newest request can publish its checked class.
A policy refusal publishes its class. A resolution failure with no class keeps `unknown`.

The constructor's request-guard `mode` does not supply a completed check.
The provider factory publishes the checked startup class for a literal address.

STT and TTS sources supplied without a declared destination report `unknown`.
Their request guards keep their previous defaults. Health does not use those defaults as destination information.

Command: `uv run --locked pytest -q tests/contract/test_health.py -k 'speaker or injected_provider' --tb=line`.
RED result: `12 failed, 4 passed, 24 deselected`.
The failures include stale local state after a cloud policy refusal, state during resolution, and out-of-order checks.
Hostname, constructor-mode, and undeclared-provider checks also gave destination assertion failures.

Command: `uv run --locked pytest -q tests/contract/test_health.py tests/test_speaker.py tests/test_destinations.py tests/test_audio_gateway.py`.
GREEN result: `106 passed`.

Explicit invalid TTS destination attributes keep their earlier refusal. An attribute with `None` is not a missing attribute.

The out-of-order test uses events, not time intervals. Its result was `PASS` in 20 subprocess runs, one after the other.
The mutation without the sequence guard gave the same assertion failure in all five subprocess runs.

Ten production-site mutations each gave a named test assertion failure. The unchanged import control gave `PASS`.
The mutation checks left production files unchanged. The last gates use source with no mutations.

## Declared timing destinations and health keys

STT and TTS timing records do not include the destination when the supplied source has no declared class.
Health keeps `unknown` for these sources. The request guards keep their earlier defaults.
The timing destination values stay `local` and `cloud`.
The packaged Parakeet and Piper paths keep their local destination records.

The client keeps only `stt`, `tts`, and `speaker` destination keys.
It drops other keys without an error or output of those keys.
Invalid values for known keys cause a protocol error.
Missing fields and explicit null values keep their earlier results.

The initial destination tests gave `10 failed, 9 passed`.
The failures found invented local timing destinations and unknown health keys.
The packaged paths and the three historical health bodies gave `PASS` as controls before the change.
The complete health tests then gave `69 passed`.

Four isolated mutations each gave a named test assertion failure.
Three used the request-guard default in timing metadata.
One kept unknown destination keys in the decoded health result.
The mutation checks left production files unchanged. The last gates use source with no mutations.

## TTS voice lists and defaults

Date: 2026-10-29 (UTC).

The health response adds `capabilities.tts_voices` and `capabilities.tts_default_voice` without changes to the earlier boolean flags.
Piper reports `en_US-lessac-medium`, name `Lessac (medium)`, and language `en-US`.
The pinned voice configuration gives `language.code=en_US`, `dataset=lessac`, and `audio.quality=medium`.
The response uses BCP-47 syntax for the language.

ElevenLabs reports its configured voice. Its app options and environment settings supply the identifier, name, and language.
Backends without a list do not add voice fields. The client gives an empty tuple and no default for these fields.

Missing and empty request voices use the provider default. A nonempty unlisted voice gives `unknown_tts_voice` before synthesis.
Piper keeps its provider guard. The client keeps this named error.
The two client methods send no voice field for `None` and keep an explicit string unchanged.

Command: `uv run --locked pytest tests/contract/test_health.py tests/contract/test_tts_voices.py -q`.
Initial RED result: `37 failed, 61 passed`.
Failures included missing metadata checks, missing default selection, and an unwanted voice field.
The last tests in an isolated baseline tree gave `72 failed, 228 passed`.
The configured cloud voice and app option tests also found missing metadata and mappings.

Command: `ASSIST_LIVE_MODEL_CACHE="$MODEL_CACHE" uv run --locked pytest -q`.
GREEN result: `1024 passed`.
The tests include Piper requests through the client and raw WebSocket messages, configured ElevenLabs default requests, malformed metadata, and earlier bodies.
Clients from `8f3d60a`, `eb35c61`, `b4a9202`, and `b4fd28b` each decoded the new body with health `true` and `false`.
The current client also decodes the four earlier body shapes without voice metadata.

Eight isolated mutations each gave a behavior test failure after a satisfactory Python syntax check:

1. No default voice selection: `4 failed, 10 passed`.
2. No voice list in health: `2 failed, 13 passed, 70 deselected`.
3. An empty voice field for client `None`: `2 failed, 4 passed, 8 deselected`.
4. Acceptance of an unlisted Piper voice: `2 failed, 6 passed, 6 deselected`.
5. No configured ElevenLabs voice guard: `1 failed, 54 deselected`.
6. No voice field validation: `4 failed, 8 passed, 73 deselected`.
7. Acceptance of duplicate identifiers: `1 failed, 11 passed, 73 deselected`.
8. Acceptance of an unlisted default: `3 failed, 9 passed, 73 deselected`.

The fourth mutation disables the gateway and Piper guards together to test actual acceptance.
All mutation changes stay in disposable copies. No cloud service, paid API, or device was necessary.

Last commands from the repository root:

```sh
RUFF_CACHE_DIR="$RUFF_CACHE" uv run --locked ruff format --check .
RUFF_CACHE_DIR="$RUFF_CACHE" uv run --locked ruff check .
PRIVATE_DENYLIST="$PRIVATE_DENYLIST" task check
UV_PROJECT_ENVIRONMENT="$FLOOR_ENV" uv run --locked --python 3.14.2 pytest -q
unshare -rn sh -c 'ip link set lo up && UV_OFFLINE=1 uv run --locked pytest -q'
uv run --project "$WORKSPACE/assist-live" python "$WORKSPACE/assist-live/tools/check_public_tree.py" --history --root . --private-denylist "$PRIVATE_DENYLIST"
git diff --check
```

The Ruff cache starts empty. The ASD-STE100 checker examines the two changed Markdown files.
The worktree has no sibling privacy checker, so the explicit public-tree command supplies that check.
The last gates run after this record, with source that has no mutations.

## Turn start guard

Date: 2026-10-29 (UTC).

The detector ignores the first 400 ms for voice onset and time without voice.
It must then have 250 ms of continuous voice before command start.
Before command start, `early` and maximum-silence endpoints stay off.
A turn without command start ends at 5000 ms of received audio.
The end value stays `max_silence`: the control message has no `reason` field, and the store drops `reason` metadata.
No client or protocol schema changed.

Command: `uv run --locked pytest tests/turn/test_start_guard.py -q --tb=short`.
RED result: `10 failed`. The wake tail caused an `early` end at 700 ms.
Time without voice at the turn start caused an end at 1500 ms.
GREEN result: `10 passed`.
The tests include the two `Profile` settings, continuous voice, the wait boundary, and a follow-up turn.

Command: `uv run --locked pytest tests/contract/ -q --tb=short`.
Result: `272 passed`. The protocol assertions stay unchanged.

A local synthetic replay used the pinned Piper voice, Parakeet provider, Silero VAD, and Smart Turn.
All eight model files gave satisfactory SHA-256 checks before use.
The input used the last 250 ms of "Okay Nabu", 600 ms without voice, and "What time is it?".
The replay resampled Piper audio to 16 kHz and kept all audio for STT.
Before the change, the transcript was `you`, and the detector ended at 576 ms before the command.
After the change, the transcript was `What time is it?`, and the detector ended at 2112 ms after the command.

No wake-tail prefix occurred in that transcript.
This replay is a local check, not a CI test. CI runs the 10 deterministic guard tests.
No synthetic audio is part of the repository.

Four isolated mutations each gave a named test assertion failure.
They removed the guard, decreased the continuous-voice time, counted time without voice before command start, and removed the 5 s wait.
The unchanged control gave `10 passed`. The mutation checks left production files unchanged.

### Voice at the wait boundary

Date: 2026-10-29 (UTC).

The 5 s wait does not stop a continuous voice run that starts before the wait boundary.
The detector continues until that run qualifies or stops.
After qualification, the usual end rules apply, with the hard endpoint at 15 s.
If the run stops after 5 s without qualification, the first audio frame without voice ends the turn with `max_silence`.
The public design record is `assist-live docs/design.md`.

Command: `uv run --locked pytest tests/turn/test_start_guard.py -q -k 'open_voice_run or open_run_residual' --tb=short`.
RED result: `4 failed, 10 deselected`. Each test ended at 5000 ms while voice continued.
Command: `uv run --locked pytest tests/turn/test_start_guard.py tests/turn/test_detector.py -q --tb=short`.
GREEN result: `47 passed`.

The late-command tests start voice at 4900 ms for 1 s and 20 s.
They check command onset at 4900 ms, the usual `early` endpoint, and the 15 s hard endpoint.
A 150 ms run that stops at 5050 ms ends at its first 32 ms frame without voice, at 5082 ms.
A different test keeps 4 ms of audio pending at 4996 ms.
Its `flush()` consumes the remaining audio at 5000 ms. A second empty `flush()` adds no audio time.

Five isolated mutations each gave a named test assertion failure. The unchanged control gave `14 passed`.
The new mutation removed the open-run check. The late-command test then gave an assertion failure at 5000 ms.
The mutation checks left production files unchanged.

Command: `ASSIST_LIVE_MODEL_CACHE="$MODEL_CACHE" uv run --locked pytest "$REPLAY" -q -s --tb=short`.
`REPLAY` identifies the local synthetic test, not a CI test. `MODEL_CACHE` contains the eight checked model files.
Result: `1 passed`. The transcript was `What time is it?`, without a wake-tail prefix.
The detector ended at 2112 ms, after the command audio ended at 1813.625 ms.

## Continuous voice at turn start

Date: 2026-10-29 (UTC).

Command start uses the first voice run with a minimum length of 250 ms and an end after 400 ms.
The run length includes voice before 400 ms. Its onset is the first voiced audio frame.
A run that ends at or before 400 ms does not start a command.

The server keeps all audio for STT. Time without voice starts only after command start.
The 5 s wait and its open-run rule stay unchanged. The hard endpoint stays 15 s.

Command: `uv run --locked pytest tests/turn/test_start_guard.py -q -k 'initial_continuous or run_crossing_guard or run_ending_at_guard or wake_tail' --tb=short`.
RED result: `3 failed, 4 passed, 12 deselected`.
Initial voice for 600 ms gave no onset. Initial voice for 900 ms gave onset 400 ms, not 0 ms.
A 250 ms run from 200 ms to 450 ms also gave no onset.
The wake-tail, 200 ms run, and 400 ms end-boundary controls gave satisfactory results before the change.

Command: `uv run --locked pytest tests/turn/ tests/test_audio_gateway.py -q --tb=short`.
GREEN result: `165 passed`.
The 600 ms and 900 ms commands start at 0 ms and end with the usual rules.
The 250 ms run starts at 200 ms. The 200 ms run does not start a command.
The tests keep the wake-tail pause, open-run deadline, reset-frame, and residual-flush assertions.

Three isolated mutations each gave a named test assertion failure. The unchanged control gave `19 passed`.
The mutations accepted a wake tail, counted voice only after 400 ms, and counted time without voice before command start.
The mutation checks left production files unchanged.

## Microphone audio history

Date: 2026-10-29 (UTC).

The optional `mic_open` data field `pre_roll_ms` gives the audio history length in milliseconds.
The server accepts integers from 0 to 1000 inclusive.
It refuses booleans, other types, values less than 0 or more than 1000, and use on other `stage` values.
Events without the field stay correct. Stored events and turn queries keep the value.

Command: `uv run --locked pytest tests/test_pre_roll.py -q --tb=short`.
The initial result was `24 failed, 2 passed`. The storage assertion gave `stored pre_roll_ms was dropped`.
The last result was `27 passed`, with an HTTP turn-query check.

The empty-data `mic_open` vector kept its canonical bytes and HMAC tag.
The archived client from `b3b1e16` decoded server turn and event records with this field.
The current client also accepted `mic_open` without it.

Command: `uv run --locked python "$MUTATION_PROBE"`.
Three isolated source mutations each parsed and gave a named assertion failure.
They accepted 1001 ms, accepted the field on `wake_detected`, or accepted a boolean.
The production files stayed unchanged during these checks.

The audio control schema stays unchanged because this field belongs to signed device events, not audio control messages.

### Unmatched audio history and invalid stored rows

Date: 2026-10-29 (UTC).

Expired microphone events become `unmatched` records without `pre_roll_ms`.
The records keep `original_stage=mic_open`, quality, and uncertainty.
The same rule applies to expired pending events and events with a queue wait of more than five seconds.

Command: `uv run --locked pytest tests/test_pre_roll.py -q --tb=line`.
The initial result was `18 failed, 27 passed`. The four expiry tests gave `ValueError: invalid event data`.
Invalid pending, event, and turn rows also stopped store operations or had no refusal counters.

The regression tests check maintenance, turn opening, turn queries, exports, and subscriptions.
They check pending deletion, the two expiry paths, and store restart.
Invalid event and turn rows stay in the database. Invalid pending rows do not.
Each rejected row increments a satellite-scoped counter and logs only its type and error class.

Command: `uv run --locked python "$MUTATION_PROBE"`.
Two isolated mutations copied history incorrectly, one at each conversion site.
Each source parsed before a named expiry assertion gave an unsatisfactory result.
The production files stayed unchanged during the mutation checks.

## Public documentation check

Date: 2026-10-29 (UTC).

The current documents give the server and client functions, not only the initial packages.
The configuration table includes the ElevenLabs voice options and their app mappings.
The protocol document distinguishes device keys from satellite keys and the client's dependency range from the server's version pin.
To change a device secret, use `SQLiteStore.rotate`, not the refused `Registry.rotate` method.
The 5 s command wait does not end a continuing voice run.

The app README agrees with its options, build target, user, and network access.
The client API documentation is in `docs/protocol.md`. The client package has no Markdown file.
Dated research findings stay unchanged. Current provider contracts are in `docs/providers/`.

Commands from the repository root:

```sh
export UV_LINK_MODE=copy
export ASSIST_LIVE_MODEL_CACHE="${XDG_CACHE_HOME:-$HOME/.cache}/assist-live/turn"
PRIVATE_DENYLIST="$PRIVATE_DENYLIST" task check
UV_PROJECT_ENVIRONMENT="$FLOOR_ENV" uv run --locked --python 3.14.2 pytest -q
unshare -rn sh -c 'ip link set lo up && UV_OFFLINE=1 uv run --locked pytest -q'
python3 "$WORKSPACE/assist-live/tools/check_public_tree.py" --root . --private-denylist "$PRIVATE_DENYLIST"
git diff --check
```

`FLOOR_ENV` selects an isolated temporary environment. `PRIVATE_DENYLIST` selects an external privacy input.
The ASD-STE100 checker examines each changed Markdown file.
The worktree has no sibling privacy checker, so the explicit public-tree command supplies that check.

The complete repository check gave `1089 passed`, with satisfactory formatting, lint, type, package, asset, and secret checks.
The full gates run again after this record. No code or test behavior changed.

## Pre-roll authentication vectors

Date: 2026-10-30 (UTC).

The shared device vectors include `mic_open` events with `pre_roll_ms: 500` and `pre_roll_ms: 0`.
The server's `canonical_event` and `sign_event` functions supplied the new bytes and tags with the public test key.
The two previous vectors keep their initial bytes.
The SHA-256 in `docs/protocol.md` identifies the updated file.

Command: `uv run --locked pytest tests/contract/test_auth.py -q -k pre_roll_vectors`.
Initial result: `4 failed, 32 deselected`, with `missing mic_open vector with pre_roll_ms=0` and `missing mic_open vector with pre_roll_ms=500`.
The tests check canonical bytes, signatures, and acceptance through the two device transports.

Commands from the repository root:

```sh
export UV_LINK_MODE=copy
export ASSIST_LIVE_MODEL_CACHE="${XDG_CACHE_HOME:-$HOME/.cache}/assist-live/turn"
uv run --locked ruff format --check .
uv run --locked ruff check .
PRIVATE_DENYLIST="$PRIVATE_DENYLIST" task check
UV_PROJECT_ENVIRONMENT="$FLOOR_ENV" uv run --locked --python 3.14.2 pytest -q
unshare -rn sh -c 'ip link set lo up && UV_OFFLINE=1 uv run --locked pytest -q'
python3 "$WORKSPACE/assist-live/tools/check_public_tree.py" --history --root . --private-denylist "$PRIVATE_DENYLIST"
git diff --check
```

`FLOOR_ENV` selects an isolated temporary environment. `PRIVATE_DENYLIST` selects an external privacy input.
The explicit public-tree command supplies the privacy check when there is no sibling checker.
The ASD-STE100 checker examines the two changed Markdown files.

The complete repository check gave `1093 passed`, with satisfactory formatting, lint, type, package, asset, and secret checks.
The Python 3.14.2 suite gave `1093 passed`.
The network-isolated suite gave `1093 passed`.

Four isolated fixture mutations removed each new field or changed canonical bytes or a tag.
Each mutation caused an assertion failure through each transport. The unchanged fixture gave a satisfactory result.

The full suites run again after this record.

## Transcript replacement

Date: 2026-10-30 (UTC).

The gateway compares a new `final` with the last `partial` sent in the same turn.
Only sessions with `final_redecodes=True` use this rule. Parakeet declares this function. Deepgram does not.

The shared transcript-guard tokenizer supplies the words. It keeps apostrophes and uses Unicode `casefold`.
The last `partial` must have two or more words. The `final` must have fewer words and no word from that `partial`.
All other `final` results stay unchanged. Shorter corrections that remove `not` but keep other words stay unchanged.

Command: `uv run --locked pytest tests/contract/test_streaming_stt.py -k 'redecode_replacement or previous_turn_partial' -q --tb=short`.
Initial result: `15 failed, 32 deselected`.
The assertions found missing replacement text and a missing metric counter.

Command: `uv run --locked pytest tests/contract/test_streaming_stt.py tests/test_audio_gateway.py tests/test_store.py tests/providers/test_deepgram.py -q --tb=short`.
Result: `160 passed`.
The tests include word counts, shared words, punctuation, apostrophes, Unicode `casefold`, corrections, and different turns.
They also check missing provider functions, Deepgram, an unsent decode, stored data, and the counter.

Seven isolated mutations each parsed and caused a named assertion failure.
They removed the shared-word guard, minimum word count, `final` word count, provider-function check, event marker, or counter.
One mutation copied a `partial` from a previous turn. The separate-turn assertion found that error.
The mutation checks left production files unchanged.

The `stt_final` event keeps only `replaced: true` for a replacement, without transcript text by default.
The metric `assist_live_stt_final_replaced_total` counts replacements without `labels` or transcript text.
The archived client at `b3b1e16` accepted the audio result, turn query, event subscription, and `TimingEvent` data.
The audio control fields did not change.

A local check replayed 25 device turns through the client and WebSocket with 10 ms frames and history at 2× speed.
The command checks gave 22/25 before the change and 25/25 after the change, with 3 replacements.
The other 22 turns stayed correct. Each turn used one `final` decode.
This local check is not a general command-safety result.

All six cached model files agreed with the manifest download plan. The check downloaded no model or audio file.

The licensed replay corpus supplied 250 recordings: 50 tuning and 200 held-out recordings.
The check used complete audio, 400 ms interval decode, and input-end finalization through the production gateway and provider.
It did not change or measure detector endpoints. The benchmark helpers checked audio hashes and counted word errors.

One replacement changed the pooled word-error count from 111/1945 to 104/1945.
That recording changed from 8/8 to 1/8 word errors. The other 249 transcripts stayed unchanged.

Commands for the external local checks:

```sh
uv run --locked python "$FINAL_CLIENT_CHECK"
uv run --locked python "$FINAL_REPLAY" device
uv run --locked python "$FINAL_REPLAY" corpus
```

The external scripts keep audio external to the repository and limit each displayed transcript to five words.
The full gates run after this record, in this order:

```sh
export UV_LINK_MODE=copy
export ASSIST_LIVE_MODEL_CACHE="${XDG_CACHE_HOME:-$HOME/.cache}/assist-live/turn"
uv run --locked ruff format --check .
uv run --locked ruff check --no-cache .
PRIVATE_DENYLIST="$PRIVATE_DENYLIST" task check
UV_PROJECT_ENVIRONMENT="$FLOOR_ENV" uv run --locked --python 3.14.2 pytest tests/ -q
UV_OFFLINE=1 unshare -rn sh -c 'ip link set lo up && uv run --locked pytest tests/ -q'
python3 "$STE_CHECKER" docs/protocol.md docs/verification.md
python3 "$WORKSPACE/assist-live/tools/check_public_tree.py" --root . --private-denylist "$PRIVATE_DENYLIST"
git diff --check
```

The explicit public-tree command supplies the privacy check when there is no sibling checker.
No dependency, runtime setting, deployment, or publication changed.

## Client DNS recovery

Date: 2026-11-01 (UTC).

The client keeps the supplied HTTP session for control requests, exports, events, STT, and TTS.
Only a `ClientConnectorDNSError` starts one system-resolution retry.
The retry keeps `Host`, authorization, TLS certificate checks, SNI, and the initial deadline.
Numeric addresses and refused TCP connections do not start system resolution.

The DNS test command is:

```sh
uv run --locked pytest tests/contract/test_dns_recovery.py -q
```

Before the change, the first 20 tests gave `17 failed, 3 passed`.
Failures included `DNS_RETRY_REQUIRED`, `IPV6_RECOVERY_REQUIRED`, and `TLS_DNS_RETRY_REQUIRED`.
The complete DNS suite then gave `26 passed`.
It also gave `PASS` with only the loopback network available.

The tests use an aiohttp server and a supplied resolver that keeps an NXDOMAIN answer.
The system path uses `loop.getaddrinfo` without the supplied resolver's cache.
TLS tests make short-lived certificates and keys in temporary storage with `openssl`.
They check the initial name and refuse a certificate for a different name.

Named assertions found changes that removed the retry or `Host`.
They also found changes that removed SNI or the DNS-only error guard.

`ORIGINAL_DEADLINE_REQUIRED` found a change that removed the resolution deadline.
Other tests check the response-body budget, address-family selection, and numeric addresses.
They also check WebSocket stream time and cancellation without an orphan task.

A different process used Home Assistant 2026.10.3, aiohttp 3.14.5, aiodns 4.0.4, and pycares 5.0.1.
A local UDP DNS responder first gave NXDOMAIN with an SOA record, then a loopback address.
The shared resolver used DNS-only lookup for a name that the system resolver resolves to loopback.
After the server started, the previous client gave an unsatisfactory result at 5.005 s.
The new client gave a satisfactory result at 5.008 s on the first five-second health interval.

The shared resolver made no new DNS query. The server received the initial `Host` and authorization fields.
The process used no mock DNS lookup. No Home Assistant runtime state changed.

The acceptance commands run from the server repository:

```sh
export UV_LINK_MODE=copy
export ASSIST_LIVE_MODEL_CACHE="${XDG_CACHE_HOME:-$HOME/.cache}/assist-live/turn"
uv run --locked ruff format --check .
uv run --locked ruff check --no-cache .
PRIVATE_DENYLIST="$PRIVATE_DENYLIST" task check
UV_PROJECT_ENVIRONMENT="$FLOOR_ENV" uv run --locked --python 3.14.2 pytest tests/ -q
UV_OFFLINE=1 unshare -rn sh -c 'ip link set lo up && uv run --locked pytest tests/ -q'
python3 "$STE_CHECKER" docs/protocol.md docs/verification.md
python3 "$WORKSPACE/assist-live/tools/check_public_tree.py" --root . --private-denylist "$PRIVATE_DENYLIST"
git diff --check
```

The explicit public-tree command supplies the privacy check when there is no sibling checker.
No dependency, deployment, or publication changed.

## TDT beam search for `final` transcripts (2026-11-01)

The Parakeet `final` decoder uses NeMo `default_beam_search` with width 16 and NeMo score normalization.
The `partial` decoder keeps greedy search. The `final_redecodes` replacement rule stays unchanged.
No model, audio, language model, word list, client, protocol, or store changes.

The [public design record](https://github.com/legion-works/assist-live/blob/main/docs/design.md) gives this `final` decoder's contract.
The [STT documentation](providers/stt.md#decode-search-for-the-final-transcript) gives its rules and pinned runtime interface.
The [third-party notices](../THIRD_PARTY_NOTICES.md#nemo-derived-tdt-beam-search) give the NeMo source commit and license.

The first test used a fake NumPy decoder and joint through the provider session.
The `partial` assertion gave a satisfactory result with `filler`.
The `final` assertion gave an unsatisfactory result: `filler`, not `command`.
The unchanged provider gave `1 failed` before implementation.
The last provider tests give `22 passed`, with the real-model contract enabled.

The unit tests check duplicate score sums, frame skips, zero-duration tokens, and predictor state after `blank` tokens.
They also check `final` score normalization, raw-score pruning, and width-one agreement with greedy on the same fake.
The runtime contract checks private signatures, tensor shapes, and the same greedy tokens and text on synthetic noise.
All 65536 int16 values give the same float32 samples in the `partial` and `final` paths.
Four valid-Python mutations each gave an unsatisfactory result at a named assertion:

| Mutation | Assertion |
|---|---|
| No duplicate merge | `merge must use log-add-exp` |
| No normalization | `final ranking must normalize by tokens plus blank` |
| `final` width one | `final must use beam width 16` |
| Beam for `partial` | `partials must remain greedy` |

The private replay used 70 selected device cuts from 36 recordings.
The beam corrected all 17 complete-command errors and introduced no new error on those cuts.
The corpus of 250 recordings used the benchmark's normalization, edit distance, and audio SHA-256 checks.
New greedy inference gave 111/1945 word errors (5.707%). Beam gave 96/1945 (4.936%).
No corpus recording was worse than greedy.

All 70 device transcripts and 250 corpus transcripts were the same as the earlier NumPy probe at width 16.

The replay also reproduced a known command error on one more 1500 ms prefix not in the selected cuts.
Thus these results do not show command safety on all prefixes.
The test did not run native NeMo parity. The initial checkpoint was not available, and model downloads had no approval.
The replay made no private audio copy. Private audio, transcripts, model files, and result JSON stay external to the repository.

### Paired `final` decode cost

The test used four ONNX `threads`, one executor worker, warm models, and 30 pairs with opposite order for each second pair.
The 1.5 s input was a private device cut. Its ten repetitions supplied the 15 s input in memory.
Times include the provider's finish call and executor admission. Percentiles use NumPy linear interpolation.
The p99 estimate has only 30 observations for each mode and audio length.

| Audio | Greedy p50, ms | Greedy p99, ms | Beam p50, ms | Beam p99, ms |
|---|---:|---:|---:|---:|
| 1.5 s | 42.85 | 48.11 | 62.13 | 73.82 |
| 15 s | 222.70 | 277.11 | 433.00 | 543.07 |

### Four-session cost

Each run reproduced the earlier 15 s workload: 100 sessions, four concurrent sessions, and a 100 ms heartbeat.
Each session decoded one complete 15 s `partial` buffer and then the same buffer at finish.
The test kept finish-first scheduling and the source recording documented in [local voice recognition](providers/stt.md#cost-at-the-15-s-limit).
The run order was greedy, beam, beam, greedy. Each mode used the same loaded model and four ONNX `threads`.

| Run | Partial p50/p99, ms | Final p50/p99, ms | Worker final p50/p99, ms | Heartbeat lag p99, ms | One-minute load, start/end |
|---|---:|---:|---:|---:|---:|
| Greedy 1 | 1366.34/1508.35 | 450.63/542.84 | 224.41/277.94 | 1.91 | 6.76/7.61 |
| Beam 1 | 1902.87/3325.70 | 789.71/1368.50 | 415.08/791.36 | 1.98 | 7.61/10.76 |
| Beam 2 | 2204.87/3408.76 | 876.74/1593.02 | 458.57/886.04 | 1.70 | 10.76/12.48 |
| Greedy 2 | 1475.58/2718.17 | 498.41/1144.49 | 242.51/598.46 | 1.93 | 12.48/10.32 |

The `partial` and `final` times include queue time. Worker times do not.
Host load changed during the tests. These are local compute-cost results, not target-device acceptance or sustained-capacity results.

The acceptance commands run after all code and documentation edits:

```sh
uv run --locked ruff format --check .
uv run --locked ruff check --no-cache .
PRIVATE_DENYLIST="$PRIVATE_DENYLIST" task check
UV_PROJECT_ENVIRONMENT="$FLOOR_ENV" uv run --locked --python 3.14.2 pytest tests/ -q
UV_OFFLINE=1 unshare -rn sh -c 'ip link set lo up && uv run --locked pytest tests/ -q'
python3 "$WORKSPACE/assist-live/tools/check_public_tree.py" --history --root . --private-denylist "$PRIVATE_DENYLIST"
git diff --check
```

The model cache points to the hash-checked external copy. `PARAKEET_MODEL_CACHE` enables the real-model contract test.
The STE checker examines each changed Markdown file. No commit, publication, deployment, or live hardware change is part of this work.

### Decoder work limits

NeMo's pinned `default_beam_search` has no zero-step token limit.
The server limits each path to ten zero-step tokens before it moves to a subsequent frame.
It also limits each frame to `beam_width * (10 + 1)` search steps, with cache hits in that count.
The search makes at most 176 joint calls for a width-16 frame.
At the frame budget, the search uses the kept future-frame paths without an error.
Positive-step tokens and `blank` tokens can move the path to a subsequent frame at the token limit.

A fake joint always gave its best score to a token with a frame step of 0.
Before the repair, a call-budget assertion stopped frame 0 after 45 joint calls.
With the repair, the width-four test uses all 44 joint calls in its frame budget and gives kept paths.
Different tests check positive-step tokens and `blank` tokens at the ten-token limit.
The cap-removal mutation gives an unsatisfactory result at `ten zero-duration tokens must be followed by a positive-duration token`.
The four earlier mutations also give unsatisfactory results at their named assertions.

The model config has no `duration` list. The documented frame steps are `[0, 1, 2, 3, 4]`.
The adapter checks the joint output width one time for each model and caches only a satisfactory check.
A symbolic width uses one joint output from inference. A different layout gives `ParakeetDurationLayoutError`.

Five layout tests gave unsatisfactory results before this guard.
The runtime contract checks `_decoder_joint` and its output metadata.
The target provider tests give `31 passed` with the real-model contract enabled.

The real-model test uses the decoder from `ac20e24` for the earlier output.
All 70 selected device transcripts and 250 corpus transcripts stay the same.
The 17 complete-command errors stay corrected, with no new error on the selected cuts.
The corpus keeps 96/1945 word errors (4.936%), with no recording worse than the greedy baseline.
The test checked all four model hashes and all corpus audio hashes again. It made no private audio copy.

The cost tables above give results before these limits. The test did not run those cost trials again.
The test does not check other prefixes for command safety.

## Candidate selection in the `final` decoder

The test uses server commit `992d82b` for the earlier results.
The pinned joint accepts two encoder frames, tokens, and predictor states in one call.
The output has shape `[2, 1, 1, 1030]`, with two states of shape `[2, 2, 640]`.

The search continues to make sequential joint calls.
A new zero-step path can come before each queued path. An `early stop` can prevent the next call.
Thus a batch of queued paths cannot keep the same expansion order and membership.

The unchanged 15 s search `profile` gives 1702 joint calls and seven cache hits for each decode.
With cProfile, the joint uses 130.67 ms, the Python pair generator uses 53.74 ms, and Python sorts use 45.59 ms.
Duplicate merge uses 56.65 ms with its sort in that total.

Argsort uses 15.98 ms, and log-softmax uses 16.36 ms.
The complete search uses 389.50 ms. These `profile` times do not include the encoder. They include instrumentation cost.

Candidate selection uses a float32 outer sum and `np.lexsort`.
Equal scores keep the descending token-ID and frame-step-ID order of Python tuples.
The vocabulary selection, path scores, duplicate merge, `early stop`, cache, budget, and token limit stay unchanged.

The fake-joint suite uses 200 seeds at each width 1, 4, and 16.
It checks tokens, frame indices, a maximum score error of 1e-5, predictor states, and the same joint-call order.
The seeds include equal scores and heavy zero-step paths.

The initial baseline run gives `620 passed`. The changed search with one more edge test gives `621 passed`.
The edge test checks no token candidates, which the pinned model's vocabulary cannot give.
Compiled mutations of path order and equal-score order give unsatisfactory results at their named behavior assertions.

The real-model test checks all 5638 paths on 27 device cuts and 250 corpus recordings against `992d82b`.
Tokens, frame indices, predictor states, and transcripts are the same. The maximum score difference is 0.0.
Each transcript also agrees with the saved earlier result.
The test checks model and corpus audio hashes. It makes no private audio copy.

The 25 earlier D2 recordings were missing after an approved recording cleanup.
Their 43 selected cuts could not run. The 27 cuts from all 11 D5 recordings stay available.
Thus this test does not include the complete earlier 70-cut device set.

The changed 15 s search `profile` gives 284.94 ms, with the same 1702 joint calls and seven cache hits.
The joint uses 91.13 ms, duplicate merge uses 49.65 ms, and Python sorts use 24.29 ms of self time.
Argsort uses 13.77 ms, and log-softmax uses 14.55 ms.
The Python pair generator is gone. NumPy `tile` uses 8.20 ms, and `repeat` uses 2.63 ms.
Some native NumPy time stays in the search function's self time.

These different `profile` runs have different host load. Their time difference does not measure the change alone.

The last cost test uses 30 paired trials for each input length, in AB/BA order (15 ABBA groups).
It records the one-minute load before and after each pair.
The table gives complete-decode wall times in milliseconds, with executor queue time.

| Audio | Baseline p50/p99 | Changed p50/p99 | Paired savings p50 | Savings p25/p75 |
|---|---:|---:|---:|---:|
| 1.5 s | 63.87/72.42 | 65.01/71.62 | 0.17 | -4.29/3.40 |
| 15 s | 452.66/1261.08 | 430.02/1090.66 | 27.90 | 6.68/39.60 |

Positive savings mean less time. The ABBA-block median savings are -1.60 ms and 27.90 ms.
The 15 s savings are small, approximately 6% of the baseline median.
The test does not show short-input savings. Other workspaces ran tests on the same host.
One-minute load is 8.73 to 9.81 during the pairs.

The reconstructed four-session test uses 100 turns for each run, in ABBA order.
Each turn decodes the same 15 s buffer for its `partial` and `final` transcripts.

| Run | Final wall p50/p99 (ms) | Final worker p50/p99 (ms) |
|---|---:|---:|
| Baseline 1 | 820.12/3475.66 | 457.46/3022.67 |
| Changed 1 | 834.72/4124.02 | 453.59/2875.65 |
| Changed 2 | 792.57/2741.70 | 435.26/2019.21 |
| Baseline 2 | 860.28/4854.20 | 479.84/3946.26 |

One-minute load is 9.81 to 22.59 across these runs.
Unchanged greedy `partial` decodes also have large tail times.
Thus the four-session tails do not show a speed change. Heartbeat p99 is at most 2.47 ms.
The test does not show sustained real-time capacity.

## DNS deadline clock checks (2026-11-01 UTC)

`test_resolve_consumes_original_deadline` was the only client DNS recovery test with an elapsed-time assertion.
Its three tests include health, events, and STT. The initial assertion used `0.06 <= elapsed < 0.115` seconds.
An 80 ms event-loop stall at system resolution entry made the unchanged events test use 0.121373 seconds.
It gave `1 failed` at `ORIGINAL_DEADLINE_REQUIRED`, without a production change.

Reproduction command, with the external test plugin on `PYTHONPATH`:

```sh
uv run --locked pytest -p stall_plugin 'tests/contract/test_dns_recovery.py::test_resolve_consumes_original_deadline[events]' -q --tb=short
```

The test uses the controlled loop-clock offset from the response-body deadline test.
The initial budget is 60 seconds. The cached lookup consumes 40 clock seconds before system resolution starts.
An event shows that resolution or the retry has started. The operation must stay pending at this point.

The clock then increases by 21 seconds. The initial deadline must stop the operation, without a new retry budget.
The five-second wait is a failure guard, not an elapsed-time acceptance bound.

The pending-operation check and expiry after the controlled clock increase replace the elapsed-time assertion.
The health result of `False` and the events/STT `ProtocolError` checks stay the same.
The resolver-call and resolver-stop checks stay the same. A new assertion refuses a retry after resolution expires.
Each entry has different resolution and retry tests. Cleanup cancels the operation, waits for it, and closes its stream.

Two runtime mutations tested these guards without a production file edit:

| Mutation | Named test case | Result |
|---|---|---|
| Give the retry a new deadline | `test_resolve_consumes_original_deadline[retry-events]` | `ORIGINAL_DEADLINE_REQUIRED` |
| Remove the deadline during system resolution | `test_resolve_consumes_original_deadline[resolve-events]` | `ORIGINAL_DEADLINE_REQUIRED` |

The complete DNS recovery file gave `33 passed`.
The six controlled-clock tests ran 50 times with the same 80 ms stall: all 300 results were satisfactory.
No production code, public API, dependency, or timeout policy changed.

Ruff reported `114 files already formatted` and `All checks passed!`.
`task check`, Python 3.14.2, and the network-isolated suite each gave `1185 passed, 1 skipped`.
Mypy reported no issues in 46 source files. Package, bootstrap, CI, asset, and secret checks were satisfactory.
The relative public-tree task reported `NOT CHECKED public tree` because this worktree has no sibling integration checkout.
The canonical privacy check gave `PASS public data matches=0` and a satisfactory history check for 67 commits.
`git diff --check` and the STE check were satisfactory.

Repository gate commands:

```sh
uv run --locked ruff format --check .
uv run --locked ruff check --no-cache .
PRIVATE_DENYLIST="$PRIVATE_DENYLIST" task check
ASSIST_LIVE_MODEL_CACHE="$TURN_MODEL_CACHE" UV_PROJECT_ENVIRONMENT="$FLOOR_ENV" uv run --locked --python 3.14.2 pytest tests/ -q
ASSIST_LIVE_MODEL_CACHE="$TURN_MODEL_CACHE" unshare -rn sh -c 'ip link set lo up && UV_OFFLINE=1 uv run --locked pytest tests/ -q'
uv run --locked python "$WORKSPACE/assist-live/tools/check_public_tree.py" --history --root . --private-denylist "$PRIVATE_DENYLIST"
git diff --check
python3 "$STE_CHECKER" docs/verification.md
```

## OpenAI live transcription

Date: 2026-11-02 (UTC).

The `openai` STT provider declares destination `cloud`. Local-only mode refuses it before construction and at request selection.
Each turn uses one transcription WebSocket session with `gpt-live-transcribe` and provider turn detection off.
Only the server end decision causes `input_audio_buffer.commit`.
The adapter selects the last transcript by the committed `item_id`, not event arrival order.
The [public design record](https://github.com/legion-works/assist-live/blob/main/docs/design.md) gives the contract.

### Mocked protocol and faults

The first command ran before the adapter and configuration changes:

```sh
uv run --locked pytest tests/providers/test_openai_stt.py -q
```

RED result: `45 failed`. The adapter, provider registry entry, and app mappings were missing.
After implementation, the OpenAI and adjacent Deepgram, destination, and startup tests gave `142 passed`.
The live rate check below then removed the rejected 16 kHz option and its tests. The last OpenAI suite gives `39 passed`.
A test for removal of that option first gave `DID NOT RAISE TypeError` before the removal.

The tests check the session configuration, header-only authentication, deltas for each item, and `final` selection with unrelated events first.
They check provider errors, redirects, message limits, transcript limits, `final` timeout, audio limits, cancellation, and local-only refusal.
They also check app options, environment mapping, and all five `delay` values.
The resampling test checks 16000 input samples against 24000 output samples and a 1000 Hz sine frequency.
It checks the same output for one complete push, 321-sample pushes, and one-sample pushes.

Four isolated valid-Python mutations gave named assertion failures:

| Mutation | Assertion |
|---|---|
| Commit during audio input | `commit sent before end decision` |
| Use the first completed item | `final selected by arrival order, not committed item ID` |
| Remove the segment limit | `remote limit did not close socket` |
| Put the API key in an error | `credential leaked in exception` |

The mutation copies did not change production files. No dependency changed.

### Live rate and replay check

The live service refused the 16 kHz transcription configuration with this error:

```text
Invalid 'session.audio.input.format.rate': integer below minimum value. Expected a value >= 24000, but got 16000 instead.
```

The response type was `invalid_request_error`, with code `integer_below_min_value` and parameter `session.audio.input.format.rate`.
A 24 kHz `session.update` succeeded with `gpt-live-transcribe` and `turn_detection: null`.
The two configuration probes sent no audio. The adapter always changes 16 kHz input to 24 kHz output, with no rate setting.

The replay used the 50 tuning recordings, numeric manifest positions `201` through `250`, with `delay: low`.
Each source WAV gave the specified SHA-256 from the manifest and its filename before replay.
The adapter and server gateway used the default local turn detector, 32 ms real-time input frames, and at most 2 seconds of audio without voice.
The shared `assist-live tools/result_text.py:words` function supplied the rules to compare text.
Word errors use the pooled edit distance. Percentiles use NumPy linear interpolation.

| Rate | Accepted | Clips with a final result | Word errors | End-decision to final p50/p90 |
|---|---|---:|---:|---:|
| 16000 Hz | No | Not run | Not measured | Not measured |
| 24000 Hz | Yes | 50/50 | 34/348 (9.7701%) | 1006.28/1068.59 ms |

The replay sent 3.224533 minutes of audio, with trailing audio without voice in this total. The approved limit was 30 minutes.
The rate rule selects 24 kHz because the service refused 16 kHz.
The test made no local audio or transcript artifact. It kept numeric recording results and aggregate measurements only.
This is a tuning result, not a held-out or target-device acceptance result.

Acceptance commands, after the last edit:

```sh
uv run --locked ruff format --check
uv run --locked ruff check --no-cache .
PRIVATE_DENYLIST="$PRIVATE_DENYLIST" ASSIST_LIVE_MODEL_CACHE="$TURN_MODEL_CACHE" task check
UV_PROJECT_ENVIRONMENT="$FLOOR_ENV" uv run --locked --python 3.14.2 pytest tests/ -q
UV_OFFLINE=1 unshare -rn sh -c 'ip link set lo up && uv run --locked pytest tests/ -q'
python3 "$WORKSPACE/assist-live/tools/check_public_tree.py" --root . --private-denylist "$PRIVATE_DENYLIST"
git diff --check
python3 "$STE_CHECKER" docs/configuration.md docs/providers/cloud.md docs/verification.md
```

## Measurement owners and sentence times

The measurement tests check `stage` owners on the server and fallback paths.
A stored fallback marker must select the same turn and part before an integration event can use that path.
The server refuses a different owner with `wrong_owner`. The client gives `ProtocolError(kind="refused")`.
The data checks include fallback codes, detector rules, satellite states, audio onset, TTS request numbers, and sentence times.
Events without the new optional fields continue to validate.

The known-clock TTS test has two sentences with 200 ms and 50 ms of PCM.
It checks text arrival, first audio, last audio, sentence count, and stream number.
The sentence limit is 256 events for each turn across streams. The last-byte event counts sentences after that limit.
The onset test starts voice after three 32 ms frames and checks for `onset_ms: 96`.
Late-open tests check retention and the one-second future tolerance at the limits.

Each turn keeps a maximum of 1024 events and 1,048,576 encoded event bytes.
Real-server tests accept event 1024, refuse event 1025, fill the byte allowance, and read the full turn through the client.
The turn-response bound is 1,095,680 bytes: stored bytes plus 1024 times 42 JSON-format bytes plus 4096 metadata bytes.
The metadata test includes a 64-character conversation identifier with the approved identifier shape.

Health tests check the token's satellites, an unseen boot, the largest unsigned 64-bit boot, a late event, and a new boot.
The process-start time applies only to in-process counters. The device count belongs to its boot and can decrease.
No metric uses satellite `labels`.

The compatibility tests use `git archive` for clients `b3b1e16`, `c3aadd3`, `5ac300b`, and `0f5241f`.
Each archived client reads health and turn records with new fields, receives the earlier subscription values, and exports an earlier event.
The current client requests new subscription values explicitly.
Archived exports with unknown values are not part of this contract. Export tools must use the current client.
The device-vector digest in the protocol document does not change.

The initial measurement tests gave `57 failed, 2 passed`. The initial route tests gave `6 failed`.
The isolated base with the extended measurement tests gave `91 failed, 1 passed, 3 deselected`.
The two turn-limit tests also gave unsatisfactory results before their guards were available.
The two measurement test files then gave `98 passed`.

Seven scratch mutations parse and give unsatisfactory results at named assertions:

| Mutation | Assertion |
|---|---|
| Remove the owner check | `wrong_owner_not_refused` |
| Remove the fallback-path check | `fallback_path_not_required` |
| Remove a safe-data field | `safe_data_dropped_field` |
| Remove the sentence limit | `sentence_cap_broken` |
| Add one frame to onset | `onset_off_by_frame` |
| Remove the event limit | `event_1025_not_refused` |
| Remove the byte limit | `oversize_turn_not_refused` |

Commands for the repository checks:

```sh
uv run --locked ruff format --check .
uv run --locked ruff check --no-cache .
task check
UV_PROJECT_ENVIRONMENT="$FLOOR_ENV" uv run --locked --python 3.14.2 pytest tests/ -q
UV_OFFLINE=1 unshare -rn sh -c 'ip link set lo up && uv run --locked pytest tests/ -q'
python3 "$WORKSPACE/assist-live/tools/check_public_tree.py" --root . --private-denylist "$PRIVATE_DENYLIST"
git diff --check
python3 "$STE_CHECKER" docs/protocol.md docs/verification.md
```

Set `ASSIST_LIVE_MODEL_CACHE` before these checks. All audio and provider fixtures are synthetic.
These checks do not prove device playback timing or acoustic sentence boundaries. No cloud call, commit, or publication is part of this work.

## Measurement input boundary review

The integration's satellite-state event uses `source: ha_state` on the server and fallback paths.
The route stores that event without a source change. The same event with `source: integration` gives `wrong_owner`.
The route continues to accept the two integration-token source values for their permitted events.

Stored UTC times, open times, export filters, and subscription cursors use the non-negative signed SQLite INTEGER range.
The server accepts `2**63 - 1` for a stored UTC time or query filter. Negative values and values of `2**63` or more give `integer_out_of_range`.
HTTP requests get `400`. An invalid subscription cursor closes with code `1008` and the named code.
JSON-only timing numbers and signed-device fields keep their unsigned 64-bit range and HMAC bytes.

The producer check found no necessary integration event without a turn ID.
Usual timing marks, satellite states, and restart markers all have a turn ID.
The integration-token event route refuses null turns with `turn_required`.
The device route and server-generated unmatched events keep their current behavior.

The conversation identifier is `null` or 1 to 64 characters from `[A-Za-z0-9_-]`.
Invalid strings and incorrect types give `invalid_conversation_id`.
The current integration uses `null`. The four archived clients keep it as `null` through an actual turn-open request and read.
They do not change a missing identifier to an empty string. An explicitly supplied empty string is invalid input.

The review tests first gave `25 failed, 5 passed, 10 deselected` on `eb82ba8`.
The repaired boundary tests then gave `30 passed, 10 deselected`.
The complete suite before this documentation check gave `2013 passed, 1 skipped`.

Four isolated scratch mutations parse and give unsatisfactory results at named assertions:

| Mutation | Assertion |
|---|---|
| Use the incorrect satellite-state owner | `ha_state_owner_not_stored` |
| Remove the stored-integer guard | `sqlite_integer_http_refusal_missing` |
| Remove the null-turn guard | `null_integration_turn_not_refused` |
| Remove the conversation-identifier guard | `conversation_identifier_not_refused` |

### Historical conversation identifiers

The identifier rule refuses new writes, not historical reads.
SQLite fixtures include a 256-character Unicode identifier, an empty string, an overlength identifier, and a string with a space.
Each turn read keeps the turn and its events, with `conversation_id: null` in the output.
The stored payload stays unchanged. No identifier value goes to the logs.

The removal counter counts decoder reads that replace a value, not rows.
Two turn reads increase it by `2`. A maintenance read increases it again and keeps the turn complete.
The count includes only the token's satellites. Correct identifiers do not increase it.
The same fixtures keep export and subscription events readable without conversation metadata.

The initial read tests gave `6 failed, 41 deselected`. The repaired tests gave `6 passed, 41 deselected`.
A scratch mutation removes the read compatibility rule and drops the turn during validation.
It parses and gives unsatisfactory results for all four historical fixtures at `legacy_turn_read_dropped`.

## Spoken text before synthesis

The public [design record, "Spoken text"](https://github.com/legion-works/assist-live/blob/311f984/docs/design.md#spoken-text) gives the contract.
One streaming normalizer supplies Piper, ElevenLabs, and the legacy backend.
Sentence markers and timing events keep request-text positions after the normalizer removes Markdown marks.
ElevenLabs compares raw `alignment` with changed text before it gives a request position.

The first provider tests ran before implementation on `7ab511c` and found the missing Markdown rules.
The isolated base with corrected fixtures gave `23 failed, 3 passed, 1 deselected`.
The operation-count test did not run because the base does not contain the new normalizer.

The synthetic story includes a title, heading, lists, `[text](address)`, inline code, fenced code, and table.
The Piper model fake receives spoken sentences without those marks. The test checks correct request endpoints.
Other tests check each input division, unchanged arithmetic and identifiers, Unicode positions, HTML attributes, and CRLF line endings.

The hold-limit tests check 2047, 2048, and 2049 characters, plus release before input end.
An HTML tag candidate without a closing `>` has the same 2048-character hold limit and then goes through unchanged.
A 100000-character reply with an unclosed `<` gets its first audio before input end.
The text `x < 5 and y > 3` stays unchanged.

Operation counts at two input lengths check linear work for Markdown addresses, line prefixes, and emphasis marks.
The sentence assembler tests also check time scaling and event-loop heartbeats.

Marks-only and emoji-only sentences cause no synthesis call. The next marker includes their request characters.
A marks-only reply keeps the no-audio fallback result.
Fake raw cloud `alignment` checks changed text, stream divisions, heading boundaries, and request offsets before normalization.
Legacy backend tests keep the correct, incorrect-index, and missing-marker checks.

Fifteen isolated valid-Python mutations each give a failure at a named assertion.
They disable line marks, horizontal rules, fences, emphasis, Markdown address removal, HTML tags, table rows, table cells, or line sentence ends.
Other mutations use changed-text positions, remove the 2048-character hold limit, or send a marks-only sentence.
A cloud-specific mutation also uses a changed-text position.

One more mutation accepts a word after an unpunctuated fragment. The sentence-equality assertion finds that incorrect position.
The tag-hold mutation stops first audio before input end. The early-audio assertion finds that stall.
The mutation copies do not change the working source.

Commands from the repository root:

```sh
uv run --locked ruff format --check .
uv run --locked ruff check --no-cache .
PRIVATE_DENYLIST="$PRIVATE_DENYLIST" ASSIST_LIVE_MODEL_CACHE="$TURN_MODEL_CACHE" task check
UV_PROJECT_ENVIRONMENT="$FLOOR_ENV" ASSIST_LIVE_MODEL_CACHE="$TURN_MODEL_CACHE" uv run --locked --python 3.14.2 pytest tests/ -q
ASSIST_LIVE_MODEL_CACHE="$TURN_MODEL_CACHE" unshare -rn sh -c 'ip link set lo up && UV_OFFLINE=1 uv run --locked pytest tests/ -q'
python3 "$STE_CHECKER" docs/protocol.md docs/verification.md
git diff --check
```

These tests use no live cloud service, device, or household audio.

## Turn open retries

The public [design record, "Background timing events"](https://github.com/legion-works/assist-live/blob/7c9eeda/docs/design.md#background-timing-events) specifies the retry rule.
Equal received values give the new-turn response without a store change. A different value gives `turn_conflict` with HTTP `409`.
Private payload fields keep the received parent and optional open time after server normalization.
Earlier rows use stored values. A cleared parent or server-supplied open time from an earlier row can cause a conflict.

The initial tests on `3905140` gave `25 failed` before the server change.
The complete regression file against an isolated copy of that base gave `28 failed, 5 passed`.
The five satisfactory cases check invalid private fields, not retry success.

Command from the repository root:

```sh
uv run --locked pytest tests/contract/test_turn_open_retry.py tests/contract/test_event_store.py tests/test_store.py -q
```

Result: `100 passed`. Mypy reported no issues in 48 source files.

The tests compare all six fields, dropped responses, cleared parents, earlier conversation identifiers, and the two concurrent-open cases.
Snapshots compare each table, SQLite write counts, and in-process counters. A different test checks store notifications.

Public-read tests include turn queries, exports, subscriptions, turn decoding, diagnostics, and metrics.
Archived clients from `b3b1e16`, `c3aadd3`, `5ac300b`, and `7ab511c` each send an equal request two times without an error.

Three isolated source mutations each gave one failure at a named assertion:

- Always refuse a second open: `identical_retry_response`.
- Ignore transcript permission: `conflict_compares_record_transcripts`.
- Write one more turn row on retry: `identical_retry_store_unchanged`.

The mutations did not change the working source or test assertions.

Repository gate commands:

```sh
uv run --locked ruff format --check .
uv run --locked ruff check --no-cache .
PRIVATE_DENYLIST="$PRIVATE_DENYLIST" ASSIST_LIVE_MODEL_CACHE="$TURN_MODEL_CACHE" task check
UV_PROJECT_ENVIRONMENT="$FLOOR_ENV" ASSIST_LIVE_MODEL_CACHE="$TURN_MODEL_CACHE" uv run --locked --python 3.14.2 pytest tests/ -q
UV_PROJECT_ENVIRONMENT="$FLOOR_ENV" ASSIST_LIVE_MODEL_CACHE="$TURN_MODEL_CACHE" unshare -rn sh -c 'ip link set lo up && UV_OFFLINE=1 uv run --locked --python 3.14.2 pytest tests/ -q'
python3 "$STE_CHECKER" docs/protocol.md docs/verification.md
git diff --check
uv run --locked python "$PUBLIC_TREE_CHECKER" --history --root . --private-denylist "$PRIVATE_DENYLIST"
```

## STT name hints

The [public design, "STT name hints"](https://github.com/legion-works/assist-live/blob/main/docs/design.md#stt-name-hints) specifies memory-only lists for each satellite.
The route validates names without changes and reports only the count and canonical SHA-256 digest.
The initial tests against `8f9c620` gave `34 failed` before implementation.
The hint contracts, prefix scoring, reserved positions, and list-cache tests give `62 passed`.
Mypy reports no issues in 50 source files.

The tests include each validation rule, token scope, store writes, logs at all levels, restart digests, and satellite snapshots.
Clients from `b3b1e16`, `c3aadd3`, `5ac300b`, `7ab511c`, and `8f9c620` decode health without changes.
Five isolated mutations give failures at these assertions:

- No bonus withdrawal: `leave must withdraw partial bonus`.
- Bonuses on `partial` transcripts: `partials must not use hint bonus`.
- Names to a cloud provider: `cloud provider must not receive hints`.
- Names in logs: `hint names must not appear in logs at any level`.
- No reserved acoustic positions: `RESERVED_UNBIASED_SLOTS_REQUIRED`.

The last decoder keeps eight positions by the score with the bonus and eight by the score without it, without duplicates.
With 500 names and bonus `1.0`, the 250 CC0 recordings have `96/1945` word errors with and without names.
No recording gets a name that the speaker did not say.

The 21 selected device turns have 112 words and nine entity-name commands.
On the accepted audio prefixes, names decrease word errors from `7/112` to `6/112` and entity errors from `3/9` to `2/9`.
On complete recordings, the selected decoder gives `6/112` word errors and `1/9` entity errors.
No selected turn gets a name that the speaker did not say.

Without reserved positions, the same lists give `5/112` prefix word errors and `1/9` entity errors, but `97/1945` corpus word errors.
Names with the `stairs` prefix change candidate pruning for one near-tie number transcript, despite complete bonus withdrawal.
The `12+4` and `8+8` position tests each give `96/1945`, but correct only one device-prefix entity error.
The `8+8` rule gives the lower complete-recording word-error count.
The selected rule satisfies the design rule, with a smaller decrease in device errors.

With an empty list, all 7521 n-best paths agree with `8f9c620`, with a maximum score difference of `0.0`.
This test includes all 250 corpus recordings and 116 cuts from 29 available device recordings.
Predictor states agree as arrays for device cuts and as SHA-256 byte digests for corpus paths.
The earlier 27 device cuts were unavailable after recording cleanup, so this test uses the available recordings.

Each available recording supplies its full audio and three cuts from automatic Whisper word-time estimates.
The cuts follow the first positive word-end time, the command midpoint, and 80 ms before the last word-end time.
These times are model estimates, not manually checked word boundaries.

The latency test uses 250 interleaved baseline and hinted decode pairs with a warm model and one decode at a time.
Each pair uses the same audio. The option order and recording order use a seeded shuffle.
The hinted decoder uses the satellite list's prefix `graph` after its background build.
The one-time build cost for 500 names is `228.87 ms`.

The paired added decode time is `2.31/9.67 ms` at p50/p90.
Baseline and hinted decode medians are `101.21/104.16 ms`.
These times include the encoder and search, but do not include model loading, WAV reads, or the one-time `graph` build.
The accepted PUT request schedules that build. A turn before the build finishes uses the previous prepared list, without a wait for the build.
The test ran from `2026-11-02T12:01:42+00:00` to `2026-11-02T12:02:35+00:00` on a 32-logical-CPU host.

ONNX uses `intra_op_num_threads=4` and `inter_op_num_threads=1`.
The one-minute load is `1.91` to `4.29`, with median `3.71`.

The session-start test uses 1000 interleaved pairs with an actual SQLite turn read and the ready-snapshot lookup.
Against ordinary factory session creation, the added p50/p90 time is `0.03685/0.05179 ms`. The one-minute load is `1.35`.
This test does not include turn detection, audio processing, or decode time.

Missing turns and store or lookup errors keep audio available, with one lookup-miss metric increment and only an error-class log.
Without a prepared list, the session uses empty hints without a metric increment.
Tests also check the previous list during a pending build, one build for each accepted list, superseded generations, and shutdown task cancellation.

The corpus audio and device recordings stay external to the public tree.
The tests use no live cloud request, bench change, or new device recording.
Repository gate commands:

```sh
uv run --locked ruff format --check .
uv run --locked ruff check --no-cache .
PRIVATE_DENYLIST="$PRIVATE_DENYLIST" ASSIST_LIVE_MODEL_CACHE="$TURN_MODEL_CACHE" task check
UV_PROJECT_ENVIRONMENT="$FLOOR_ENV" ASSIST_LIVE_MODEL_CACHE="$TURN_MODEL_CACHE" uv run --locked --python 3.14.2 pytest tests/ -q
ASSIST_LIVE_MODEL_CACHE="$TURN_MODEL_CACHE" unshare -rn sh -c 'ip link set lo up && UV_OFFLINE=1 uv run --locked pytest tests/ -q'
python3 "$STE_CHECKER" docs/protocol.md docs/configuration.md docs/providers/stt.md docs/verification.md
git diff --check
uv run --locked python "$PUBLIC_TREE_CHECKER" --history --root . --private-denylist "$PRIVATE_DENYLIST"
```

## Three spellings and a shared sparse name tree

Date: 2026-11-02 (UTC).

The [public design, "STT name hints"](https://github.com/legion-works/assist-live/blob/main/docs/design.md#stt-name-hints) specifies three spellings and one sparse tree for each different list.
The provider makes lower-case, initial-capital, and word-initial-capital token paths.
The same path occurs one time only. Shared token positions get one bonus, not a sum of spelling bonuses.
The protocol list and digest stay in lower case. Withdrawal and the eight acoustic positions stay unchanged.

Six compact arrays keep node offsets, edge tokens, edge targets, failure arcs, output values, and `potential` values.
Candidate ranking uses a root bonus row and at most 32 cached rows.
The weak-reference index shares one built tree between satellite snapshots with the same canonical list.
A different satellite's list change does not change that tree.
The tree stays available while a prepared list or an active turn uses it.
The index does not keep the tree alive after the last snapshot releases it.

The initial tests against `8339fee` gave `4 failed, 10 passed` before implementation.
The named assertions were `THREE_SPELLINGS_REQUIRED`, `SPARSE_ROW_API_REQUIRED`, `SPARSE_TREE_FOUR_MB_REQUIRED`, and `IDENTICAL_SATELLITES_ONE_BUILD`.
The maximum-length test also refused a dictionary tree at `WORST_VALID_HINTS_FOUR_MB_REQUIRED`, with 24,481,467 bytes.
The last `graph` and hint contract tests give `69 passed`.
Synthetic cases compare all `transitions`, bonus rows, and n-best paths with `DenseReference`.
The sharing tests use provider snapshots and two satellites through the HTTP route.

Four scratch-only mutations each give a failure at a named assertion:

- No capital spellings: `THREE_SPELLINGS_REQUIRED`.
- Summed shared-position credit: `SHARED_SPELLING_POSITION_CREDIT_ONCE`.
- Different trees for equal satellite lists: `IDENTICAL_SATELLITES_ONE_BUILD`.
- Dense tables: `SPARSE_TREE_FOUR_MB_REQUIRED`.

The 14 new device turns use the accepted audio prefixes to compare their transcripts with live text.
Turn 5 changes from "Best light." to "Test light.". The other 13 transcripts stay equal to live text.
The 29 earlier device recordings supply accepted prefixes and complete audio.
The selected subset has 21 recordings, 112 words, and nine name commands.

| Earlier device audio | Names | Word errors | Name-command errors |
|---|---:|---:|---:|
| Accepted prefix | 8 | 6/112 | 2/9 |
| Complete recording | 8 | 7/112 | 1/9 |
| Accepted prefix | 500 | 6/112 | 2/9 |
| Complete recording | 500 | 6/112 | 1/9 |

With 500 names, the 250 CC0 replay recordings have `96/1945` word errors and no name that the speaker did not say.
All 6752 sparse/dense n-best paths have the same text and scores.
With an empty list, all 7262 n-best paths agree with `8339fee`, with a maximum score difference of `0.0`.
The test includes the 14 new turns, 29 earlier recordings, and 250 corpus recordings.
The corpus audio and device recordings stay external to the public tree.
The tests use no cloud service, bench change, or new recording.

The pinned vocabulary has 1025 tokens.
Each character in its non-special pieces has a one-token fallback.
A full Unicode check finds eight representable multi-character capital expansions.
A capital expansion at a word start and the space before it use at most three tokens.
The initial pair has two characters.

A stripped 64-character name has at most 32 space-separated words.
Thus each spelling uses at most `65 + 32 = 97` tokens.

A Unicode ligature example has 97 tokens: 31 repetitions of U+FB03 and a space, then U+FB03 and `q`.
The 500-name list at this token bound has 35,725 nodes, a 490.52 ms build, and 1,002,474 bytes.
The model-independent test uses 1500 different 97-token paths and 145,025 nodes.
With the full row cache, it uses 3,625,674 bytes and builds in 152.92 ms.

The conservative node bound is 145,501. Its six arrays and 33 bonus rows use at most 3,627,320 bytes before container metadata.
The test also adds the missing nodes to its measured memory count and checks the 4 MB limit.

The 500-name replay list has 7260 nodes and uses 320,858 bytes with the full cache and container metadata.
Its arrays use 309,536 bytes, with 131,200 bytes for the 32 cached rows.
Nine interleaved builds give median times of 66.9651 ms for the sparse tree and 231.4251 ms for the lower-case dense tree.
The temporary construction dictionaries are not part of the built-tree memory count.

The latency test uses the same 250 recordings, with seven interleaved repetitions for each recording and option.
It subtracts each recording's no-hint median from its hinted median.
The result uses linear percentiles of these paired differences.
All options use the same encoder output. Thus the encoder cost cancels from the added time.

| Tree | Added time p50 (ms) | Added time p90 (ms) |
|---|---:|---:|
| Lower-case dense tree from `8339fee` | 2.6941 | 4.9945 |
| Three-spelling sparse tree | 2.0074 | 4.5273 |

The run uses a 32-logical-CPU x86-64 host, ONNX intra/inter `threads` 4/1, and one `thread` for numerical libraries.
The one-minute host load min/median/max is `7.1143/8.6133/11.8169`.
The run starts at `2026-11-02T17:53:25.326729+00:00` and ends at `2026-11-02T17:57:00.083516+00:00`.
These measurements include a built tree and search work, not model loading or live-device latency.

Repository gate commands, in order:

```sh
uv run --locked ruff format --check .
uv run --locked ruff check --no-cache .
PRIVATE_DENYLIST="$PRIVATE_DENYLIST" ASSIST_LIVE_MODEL_CACHE="$TURN_MODEL_CACHE" task check
UV_PROJECT_ENVIRONMENT="$FLOOR_ENV" ASSIST_LIVE_MODEL_CACHE="$TURN_MODEL_CACHE" uv run --locked --python 3.14.2 pytest tests/ -q
ASSIST_LIVE_MODEL_CACHE="$TURN_MODEL_CACHE" unshare -rn sh -c 'ip link set lo up && UV_OFFLINE=1 uv run --locked pytest tests/ -q'
python3 "$STE_CHECKER" docs/providers/stt.md docs/verification.md
git diff --check
uv run --locked python "$PUBLIC_TREE_CHECKER" --history --root . --private-denylist "$PRIVATE_DENYLIST"
```

## Hint-build queue and missing-turn lookup

The [public design, "STT name hints"](https://github.com/legion-works/assist-live/blob/main/docs/design.md#stt-name-hints) specifies prepared name lists for local STT.
Builds use the serial decode executor after queued decodes, without decode-admission slots or polling.
The wait counter counts each build that queues behind active work. Canceled builds also count.

The initial queue tests gave `2 failed` before implementation.
An isolated base archive with the shared-bound test gives `3 failed` at named assertions.
The hint contracts, name-tree tests, and Parakeet tests give `86 passed` after the repair.

Four admitted decode tasks hold the test executor. A build queues, one decode slot becomes free, and a `final` decode queues.
The `final` decode runs before the build. A fifth decode gets `STTBusyError` while all four decode slots are full.

One hundred list updates for one satellite keep at most one queued build at each enqueue.
A different satellite can queue its build without a wait for a list-build lock.
Supersede and shutdown remove waiting builds without a wait for the decoder.

Three isolated mutations each give one failure at a named assertion:

- Polling with no queued build: `HINT_BUILD_MUST_WAIT_IN_EXECUTOR_QUEUE`.
- A build before a `final` decode: `FINAL_DECODE_PRECEDES_WAITING_BUILD`.
- No supersede cancellation: `SUPERSEDE_REMOVES_OLD_QUEUED_BUILD`.

The missing-turn test uses the HTTP route and an actual SQLite store.
A barrier holds the route after its owner check. Retention removes the turn before the hint-snapshot read.
The session gets no hints, the lookup-miss counter increases by 1, and the lookup log contains only `LookupError`.
The store refuses subsequent timing writes with `turn satellite mismatch`. The client gets the `audio refused` error.

The client protocol supplies the single hint-body bound. Server and client checks each give the previous value, `386002` bytes.
The five archived-client health tests stay in the contract suite.

## Unavailable fallback `reason`

The client and server share `FALLBACK_REASONS` through `EVENT_CODES`.
The table includes `fallback_unavailable`. The protocol lists all 14 values.

The new tests gave `5 failed, 2 passed` on `35b715c` before the repair.
After the repair, `uv run --locked pytest tests/contract/test_fallback_unavailable.py -q` gives `7 passed`.

The client accepts the `stt` and `tts` parts.
An HTTP test with SQLite gives HTTP `200`. The store keeps each part and its `reason` value.
A subsequent query gives the same fields.
Unknown `reason` values give HTTP `400` with the plain-text body `invalid request`, without a stored event.
The documentation test compares the count and the two lists with the shared table.

Archived clients `8339fee` and `c3aadd3` each open a turn and send the two parts with `health_timeout` to the new server.
The server at `35b715c` refuses the new `reason` for the two parts with HTTP `400`.
Its response body is `invalid request`, with `Content-Type: text/plain; charset=utf-8`, not a JSON error object.
The integration keeps refused events local.

A scratch copy removes the new value from the shared table, not from a different server table.
The HTTP tests then give `2 failed, 2 passed` at `fallback_unavailable_server_accepted`.
All HTTP checks use an actual server and SQLite store. Each check stops its server and closes its store.

## Empty transcript without a command start (2026-11-06 UTC)

The gateway follows the command-start rule in `docs/design.md`.
Without a command start, it sends an empty `final` for each provider and each type of turn end.
It cancels the session without a `final` decode or a `partial` replacement.
Cloud connection tests check closure without an OpenAI commit or a Deepgram `CloseStream` request.
An empty `final` keeps the message fields and the `stt_final` event.

The initial gateway tests gave `5 failed, 1 passed` on unchanged production code.
The new gateway tests include noise, PCM with all samples at 0, a wake tail, input end, and the hard endpoint.
The command control keeps its transcript after `max_silence`.
Two scratch mutations gave `7 failed, 1 passed` without the gate and `4 failed, 4 passed` with an endpoint-based condition.

The short-word check found command starts in 33 of 36 Piper cases.
With no initial audio wait, fast `no` and the two rates of `stop` did not start a command in follow-up turns.
A live `Stop!` command with a 192 ms voice run also had no command start.
The operator accepted this limit. The test `test_accepted_short_command_limit_192ms_run_has_empty_final` keeps that behavior explicit.

P1 sets the start rule with volunteer recordings. Detector thresholds, the start guard, and beam ranking stay unchanged.

The archive check read 545 WAV paths without a copy, with 282 unique file hashes and 48 turns without a command start.
It found 183 paths with stored transcript text. The other 362 paths have no transcript text from a mapped live event.
Those paths have greedy decoder results, not human transcript records.
No source audio changed or left its archive.

The corpus check used the 250 rows with `status=final` in `correct_transcripts.jsonl`.
The archive also has one `unintelligible` row, not in this set.
Paired gateway replays used the pinned detector and Parakeet decoder on the same audio.
All 250 recordings started commands and kept the same nonempty transcript with the gate.
Each gateway made 250 `final` decode calls.

The replay disabled `partial` decodes to keep endpoint inputs constant.
It ran without real-time waits. This check does not measure live latency or transcript errors.

`task check`, Python 3.14.2, and the network-isolated suite each gave `2244 passed, 1 skipped`.
Ruff reported `130 files already formatted` and `All checks passed!`.
Mypy reported no issues in 50 source files. Package, bootstrap, CI, asset, and secret checks were satisfactory.
The relative public-tree task reported `NOT CHECKED public tree` because this worktree has no sibling integration checkout.
The canonical privacy check gave `PASS public data matches=0` and a satisfactory history check for 79 commits.

The initial `final`-size fixture could decode a `partial` before input end after its audio increased to 416 ms.
That `partial` could add a message or cause a size error before an end decision.
The same paths occur on the base gateway. The error occurs before an endpoint decision, not after it.
The changed fixtures use a test detector that starts a command on the first PCM input.
Final-only fixtures use an empty `partial` callback and a different `final` callback, with their initial short inputs.

All 28 cases use the fixed-block detector. The production gateway stays unchanged during this fixture repair.
The five changed test files each ran 20 times in new processes: 3240 tests gave satisfactory results, with no failure.
A subsequent run on cores 4 and 5 used two busy workers on those same cores.
All 162 tests gave satisfactory results during that load. The runner stopped and reaped the two workers.

## `final` audio at the detector end sample (2026-11-06 UTC)

The gateway follows the end-sample rule in `docs/design.md`, revision 32.
It sends each STT provider only the audio that the detector processes, through the end sample.
Audio after that sample in the same message does not go to the provider or the `final` decode.
When the client stops audio first, the last received sample ends the turn.
Without a command start, the gateway makes no `final` decode.
No detector threshold, start guard, beam ranking, protocol, or store schema changed.

The initial tests on unchanged production code gave `6 failed, 22 passed`.
The failures show more audio in the local decode and in actual OpenAI and Deepgram sessions with test WebSocket servers.
The same tests after the repair gave `28 passed` across 320-, 640-, 1024-, and 2048-byte messages.
An archive of the base source with the completed tests gave the same six failures.
Two scratch mutations send the complete pending buffer or do not send the last 512 samples.
They gave `6 failed, 22 passed` and `24 failed, 4 passed` at the audio-prefix assertions.

Real-model replays used the 80-input subset from the R1 test, 1024-byte messages, and real-time waits.
Each replay starts only after two seconds at no more than 35% host CPU use.
During the replay, the limit is 50%.
Eight model-file hash checks were satisfactory before and after the runs.
The maximum host CPU use was 42.87% across 83 accepted runs.

All 78 inputs with the same end sample gave the same text as R1.
Two inputs had different end samples. Their text also stayed the same, for the same text on all 80 inputs.
The audio length at the provider equaled the detector end sample in all 83 runs.

Q11 slot 4 gave `Set timer for 1 hour 30 minutes.` in all four message sizes.
The end sample was 65920 for 320 and 1024 bytes, and 61440 for 640 and 2048 bytes.
The `reference` says three minutes. The repair does not correct that recognition error or guarantee the same detector endpoint with different message sizes.

For the 74 inputs with `partial` decodes in the two runs, the first decode used the same sample count.
The total `partial` count changed from 491 to 483. Each turn changed by at most one `partial` decode.
The median end-decision wall-time change was -9.83 ms for the 78 inputs with the same end sample.
Its range was -73.50 to +35.94 ms.

These timing values use different run times and host loads. They do not isolate the timing effect of the repair.
The gateway waits for detector processing before each provider push. It keeps less than 32 ms of unprocessed audio between pushes.

`task check`, Python 3.14.2, and the network-isolated suite each gave `2273 passed, 1 skipped`.
Ruff reported `132 files already formatted` and `All checks passed!`. Mypy found no issues in 50 source files.
Package, bootstrap, CI, asset, and secret checks were satisfactory.

The relative public-tree task reported `NOT CHECKED public tree` because this worktree has no sibling integration checkout.
The canonical checker gave `PASS public data matches=0` and a satisfactory history check for 81 commits.
The streaming STT contract file ran ten times in new processes: `530 passed`, with no failure.

## Checkpoint end rule

The [public design](https://github.com/legion-works/assist-live/blob/main/docs/design.md#end-of-turn-and-stt-fallback) specifies the optional checkpoint rule.
`ASSIST_LIVE_END_RULE=partial` stays the default. The app also supplies the `end_rule` option.
Checkpoint text uses 6400-sample positions. Only that text and the audio can change Smart Turn test positions.
Stream stops do not flush a voice detector window in checkpoint mode.
The command-start guard, detector limits, and end-sample cut for the `final` decode stay unchanged.

The initial tests gave `18 failed` before implementation.
Eight synthetic command/no-command event streams, at four message sizes, agree byte for byte with the baseline.
The unchanged suite gave `2280 passed, 1 skipped` on the baseline.

Offline inference agrees with D22 rule C for all 250 corpus recordings and all 80 subset inputs.
The sets share 38 inputs, so this is 292 unique inputs, not 330.
The 80-input paced test gives the same end sample and `final` text at 320, 640, 1024, and 2048 bytes.
All 320 checkpoint turns agree with D22 rule C. No checkpoint deadline or wall-limit failure occurs.
The `partial` comparator uses 1024 bytes on the same 80 inputs.

The table values come from the end-decision wait histogram, not the `final` decode time.
ASR uses intra/inter-op `threads` 2/1 for the D22 test. Each turn model uses 1/1.
Each accepted replay has at most 35% CPU busy in the 2 s window before it and at most 50% during replay.

| Mode and layouts | Turns | Wait median / p90 / maximum (ms) | Sent-partial interval median / p90 (ms) |
|---|---:|---|---|
| `checkpoint`, four layouts | 320 | 24.46 / 75.62 / 168.74 | 408.18 / 460.79 |
| `checkpoint`, 1024 bytes | 80 | 24.17 / 88.76 / 150.14 | 409.90 / 453.71 |
| `partial`, 1024 bytes | 80 | 23.99 / 27.23 / 34.71 | 425.17 / 433.09 |

At 1024 bytes, checkpoint mode makes 705 greedy calls, versus 484 for `partial` mode.
Their summed greedy decode times are 57.06 s and 43.10 s. UI `partial` transcripts use the checkpoint results.
Four bound tests show the same audio and all checkpoints when the reader pauses.
The `queue` capacity is 16, and at most two checkpoint requests are unfinished.
A held checkpoint gives `stt_failed` at its deadline or wall limit, not a different satisfactory end sample.

Five batches at each concurrency use the same quiet-host gates.
At the production ASR setting, intra/inter-op `threads` 4/1, the load results are:

| Mode | Concurrent turns | Total turns | Wait median / p90 / maximum (ms) | Deadline / wall failures | Other failures |
|---|---:|---:|---|---|---|
| `checkpoint` | 2 | 10 | 24.85 / 78.62 / 104.07 | 0 / 0 | 0 |
| `checkpoint` | 4 | 20 | 25.05 / 79.66 / 157.31 | 0 / 0 | 0 |
| `partial` | 2 | 10 | 25.03 / 33.01 / 33.04 | 0 / 0 | 0 |
| `partial` | 4 | 20 | 25.98 / 27.30 / 32.34 | 0 / 0 | 0 |

At the 2/1 ASR study setting, one of 20 four-way checkpoint turns gives `stt_failed` after its end decision.
A replay of the same input group records `STTBusyError` at `final` admission.
The two results do not select a different satisfactory endpoint.
The other 2/1 batches have no error. These small batches do not give a production capacity limit.

Three scratch mutations give failures at named tests: use of sent `partial` text for checkpoint text, no checkpoint wait, and UI-driven cadence changes.
A usual app-lifecycle test also finds a shutdown callback error with canceled checkpoint work.
The queue repair consumes canceled entries without an executor submission and releases their slots in queue order.

An executor that refuses a non-canceled entry gives a clean session error and releases its slot.
App-lifecycle tests examine the two modes. A fourth mutation sends canceled entries to the executor again and gives a named-test failure.
The queue, lifecycle, and provider checks give `79 passed`. The partial-mode event files stay byte-identical.

`task check`, the Python 3.14.2 suite, and the network-isolated suite each give `2323 passed, 1 skipped`.
The initial `task check` stops at four long test lines. After the line-only corrections, the three gates give exit 0.
Ruff gives `138 files already formatted` and `All checks passed!`. Mypy finds no issues in 51 source files.
Package, bootstrap, CI, asset, and secret checks are satisfactory.

The relative public-tree task gives `NOT CHECKED public tree` in this worktree layout.
The canonical checker gives `PASS public data matches=0` and checks 82 commits.
The streaming STT contract file runs ten times in new processes: `53 passed` each time, or 530 tests with no failure.
All commands use `idle-run.sh`. No audio playback, hardware access, commit, or publication occurs.

## DRIFT 35 notes (2026-11-06)

- `checkpoint_failure` counts only the named causes `deadline` and `wall_limit`. An unknown cause gives a `ValueError`. Before this change, the server counted an unknown cause as a wall-limit failure.
- Test: `tests/test_checkpoint_review_fixes.py::test_checkpoint_failure_counts_each_named_cause_and_refuses_others` gave a failure on `f8e154c` and is satisfactory after the change.
- `docs/configuration.md` states that the server cancels queued checkpoint work before it sends the end decision.

## Object-final particles

The [public design](https://github.com/legion-works/assist-live/blob/ab31458/docs/design.md#end-of-turn-and-stt-fallback), `docs/design.md`, lets six particles complete a command after its object.
The guard accepts `on`, `off`, `up`, `down`, `out`, and `over` in that position.
Opening verb-particle pairs keep the turn open. The verb sets use `home-assistant-intents` 2026.10.6 English templates (see `docs/profiles.md`).
The other 86 words in `INCOMPLETE_ENDINGS` keep their effect. The `Profile` settings, thresholds, and command-start guard stay unchanged.

Tests on `cbac0e9` gave `15 failed, 102 passed` before implementation.
An isolated archive with the new tests gave the same result after implementation.
After the review repairs, the turn suite gives `203 passed`.
The detector test ends "turn the light on" after 416 ms without voice, with a satisfactory Smart Turn score.

Offline detector replay uses the pinned Silero and Smart Turn models, with greedy transcript checkpoints at 400 ms positions.
The audio clock supplies end times. This test isolates the text rule, not wall-time arrival of `partial` text.
All 250 corpus inputs keep the same end sample and `reason`: 128 `early`, 122 `input_end`.
Their median end time stays 3600 ms from input start.
All 24 recent device A/B inputs and 31 wake-test inputs also keep their end samples and `reason` fields.

Six archived device inputs end in `on`. Before the repair, all six end with `max_silence`.
After the repair, five end `early`, each 1088 ms sooner. The sixth keeps `max_silence` because its highest Smart Turn score is 0.588.
Their median end time changes from 3632 ms to 2544 ms.

A different test uses 22 preferred operator recordings: six object-final commands, six pause commands, six short commands, two follow-ups, and two compound commands.
For wake-word recordings, input starts 200 ms before the estimated wake-word end. This is a device-history simulation.
Each recording also has a test with two seconds of recorded room noise after its initial end.
The unextended recordings all end at `input_end`, with no change.

With the room-noise tail, four object-final commands change from `max_silence` to `early`, each 1088 ms sooner.
A fifth command ends `early` 32 ms sooner.
One object-final command and the object-final pause command keep `max_silence`. Their highest Smart Turn scores are 0.296 and 0.012.
No decision in the six pause commands occurs in its estimated natural pause or before its remaining voice, with or without the tail.
These single-speaker simulations do not replace human pause acceptance.

The rule does not parse grammar. It can accept "turn off the light and turn on" because an earlier verb uses the same particle.
It keeps the previous longer wait for "is the switch on", where the object is also a word in the verb set.
The rule can accept a particle that starts a phrase after the object, for example "turn on the lights on" before "the porch".

A transcript that is only one opening verb keeps the longer wait.
The words "next", "skip", and "replay" can end alone, because the templates use them as complete commands.
`test_single_word_media_command_can_complete` gives no failure on `cbac0e9`.
It gave two failures with an earlier version of this change that did not let "skip" and "replay" end alone.
The word `next` is also an opening verb for `on`, from template line 2530.

Two isolated mutations give behavioral failures at named tests:

- Without the verb check, `test_particle_directly_after_command_verb_stays_incomplete` and `test_particle_after_prefixed_command_verb_stays_incomplete` give 21 failures.
- With the previous full-list rule, `test_particle_after_object_can_complete_command` and `test_particle_after_object_ends_early_with_silence_and_smart_turn` give 14 failures.

`task check`, the Python 3.14.2 floor suite, and the network-isolated suite each give `2382 passed, 1 skipped`.
Ruff reports `139 files already formatted` and `All checks passed!`. Mypy finds no issues in 51 source files.
Package, bootstrap, CI, asset, and secret checks are satisfactory.

The relative public-tree task gives `NOT CHECKED public tree` in this worktree layout.
The canonical checker gives `PASS public data matches=0` and checks 84 commits.
All test, gate, and replay commands use `idle-run.sh`. No audio playback, device access, commit, or publication occurs.

## Client PyPI pre-release workflow

The client version is `0.1.0a1`. The server dependency selects that same version.
The manual `publish-client.yml` workflow checks and builds the client before PyPI trusted publishing.
Each task first checks publication approval. Only the `publish` task gets `id-token: write`.
The release-please metadata task keeps its named permissions.

The release-please manifest stays at `0.0.0` for the client. This PEP 440 pre-release does not use release-please.

The initial CI permission tests give `8 failed, 1 passed` before the checker change.
The initial pre-publication tests give `5 failed, 4 passed` before the release-checker change.
The complete CI and release-checker tests give `67 passed` after the changes.
The pre-publication check accepts only HTTP `404`. A published version or a different error stops the check.

The tests use a synthetic PyPI response. The wheel metadata must agree with the requested version.
The `--require-published` check accepts a PyPI wheel only if it is not yanked.

A parsed scratch mutation lets a second task get `id-token: write`.
The named `second-token` assertion finds that mutation, with `1 failed, 29 deselected`.

All test and gate commands use `idle-run.sh`.
`task check`, the Python `3.14.2` floor suite, and the network-isolated suite each give `2400 passed, 1 skipped`.
The floor and network-isolated suites use the same model-cache setting as `task check`.
Ruff reports `139 files already formatted` and `All checks passed!`. Mypy finds no issues in 51 source files.
`actionlint`, package checks, asset checks, and secret checks give exit code `0`.

The build makes `assist_live_client-0.1.0a1-py3-none-any.whl`. Its metadata version is `0.1.0a1`.
`check_release.py --wheel dist` gives `PASS release checks`.
The relative public-tree task gives `NOT CHECKED public tree` in this worktree layout.
The explicit canonical checker uses the private denylist and gives `PASS public data matches=0` for 88 commits.
No workflow dispatch, repository-setting change, commit, or publication occurs in these checks.

## Test time limits that include startup work (2026-11-21)

Some tests put startup, connection, or cleanup work in the same time limit as the behavior that the test checks.
With a high host load, that work can use the full time limit. The test then gives a failure, but the server has no defect.

The repair moves startup and explicit connections before the time limit of the behavior.
Each design deadline and each assertion stays the same.
Two time limits are hang guards, not design limits, and they increase:

- The outer limit of the decode shutdown test increases from 10 s to 60 s.
- The event-writer observation in the device connection test increases from 1 s to 10 s, because SQLite maintenance can run before the write.

The test helper also closes the SQLite store when startup stops or gives an error.
Before this change, a stopped startup left an open database, and a subsequent test gave a failure on the `ResourceWarning`.

| Test | Controlled delay | Before | After |
|---|---|---|---|
| Speaker contract | 10.5 s startup pause, 10.5 s cleanup pause | Two timeouts | Satisfactory |
| Device connection count | 1.25 s SQLite writer pause | Timeout at 1 s | Satisfactory |
| Local transcript budget | 3.5 s startup pause | Timeout at 3 s | Satisfactory, budget stays 3 s |
| Checkpoint failure protocol | 4.5 s startup pause | Timeout at 4 s | Satisfactory, budget stays 4 s |
| Hint decode order | 5.5 s and 10.5 s startup pauses | Queue assertion and timeout | Satisfactory, barrier stays 5 s |
| Hint replacement and shutdown | 10.5 s startup pause | Queue assertion | Satisfactory, barrier stays 10 s |
| Removed-turn hint snapshot | 8.5 s startup pause | Timeout at 8 s | Satisfactory, budget stays 8 s |

The controlled-delay probe gives `9 failed` before the repair and `9 passed` after the repair.
A script compares the syntax trees and finds all 341 assertions and `pytest.raises` checks in the 82 earlier test functions unchanged.
With CPU and disk load, the four tests that the first repair changed gave a satisfactory result in 30 of 30 batches (390 test runs).

Complete gates, one at a time, each with a limit of 40 minutes:

- `task check`: `2402 passed, 1 skipped`.
- Python 3.14.2 floor suite: `2402 passed, 1 skipped`.
- Network-isolated suite: `2402 passed, 1 skipped`.

## Opening verb after start words

Before this change, the guard kept the turn open only when the transcript was one opening verb.
Thus "please turn" could complete a command before the object.
With this change, the turn also stays open for an opening verb at the end of a transcript after only start words.
The same rule applies to a particle at the end, as in "please on" and "uh off".

The start words are `please`, `you`, and the fillers `uh`, `um`, `er`, `erm`, `ah`, `hmm`, `so`, `okay`, and `ok`.
The request words `can`, `could`, `would`, and `will` are start words only directly before `you`.
A bare `you` is a start word, because a short first word such as "can" can have no transcript.

A start word must not be a likely device name.
The templates accept "well on" for a switch with the name "Well" (`data/en.json` lines 3861 and 4267), so "well" is not a start word.
The same templates accept "can on" for a light with the name "Can". Thus "can" alone is not a start word.
A follow-up can use the name hints of the satellite to find the difference between an object and a start word.

The media commands "next", "skip", and "replay" can end after start words, as in "please skip".
The word `set` is also an opening verb, so "set" and "please set" keep the turn open.

The source for `set` is `home-assistant-intents` 2026.10.6, `data/en.json`, with the same SHA-256 hash as the cited source.
The rules `set` (line 4945) and `numeric_value_set` (line 4943) contain the word `set`.
A script with `hassil` 3.12.1 expanded the 861 English templates. 119 templates can contain `set`.
In each of them, a minimum of two tokens comes after `set`.
No expansion with three or fewer tokens ends in `set`.

The same script finds the one-word templates "skip", "next", and "replay". Thus it can find a one-word template.
The `hassil` recognizer accepts no intent for "set", "please set", or "could you set".
The template skip words include "please", "can you", and "could you" (line 202).

The new tests on `d92b124` gave `7 failed, 94 passed` before the repair.
The seven failures are "please turn", "uh turn", "so switch", "could you turn", "can you open", "um please close", and "Please, turn…".
After the repair, `tests/turn/test_prefixes.py` gives `101 passed`.

The `set` tests on the module without `set` gave `4 failed, 104 passed`.
The four failures are "set", "please set", "could you set", and "Uh, set…".
With `set` as an opening verb, `tests/turn/test_prefixes.py` gives `108 passed` and `tests/turn/test_detector.py` gives `35 passed`.

The particle tests on `da4a340` gave `5 failed, 111 passed`.
The five failures are "please on", "uh off", "could you up", "Um, please down…", and "so out".
After the particle repair, `tests/turn/test_prefixes.py` gives `116 passed` and `tests/turn/test_detector.py` gives `35 passed`.

The device-name tests on `0a7c5ef` gave `3 failed, 116 passed`.
The three failures are "well on", "well off", and "uh well on".
Without "well" as a start word, `tests/turn/test_prefixes.py` gives `119 passed`.

The request-word tests on `dea0dff` gave `4 failed, 126 passed`.
The four failures are "can on", "can off", "will on", and "please can on".
With request words only before `you`, `tests/turn/test_prefixes.py` gives `130 passed` and `tests/turn/test_detector.py` gives `35 passed`.

A scratch mutation, `any-final-verb`, keeps the turn open for each opening verb at the end.
`test_verb_word_after_an_object_can_complete` kills it with three failures: "is the door open", "turn on the kitchen light", and "turn off the switch".

The repository tests contain no corpus replay, so this change has no new corpus replay.
All test commands use `idle-run.sh`. No audio playback, device access, commit, or publication occurs.

## Turn robustness (2026-11-21 UTC)

The public [design, "End-of-turn and STT fallback"](https://github.com/legion-works/assist-live/blob/main/docs/design.md#end-of-turn-and-stt-fallback) specifies the turn limits and optional transcripts.
A full decode pool does not make an optional `partial` refusal terminal.
The gateway keeps the last text, counts the refusal without text, and tries again on the next audio change.
The `final` admission and failure rules stay unchanged.

Each audio WebSocket send has a 600 ms limit, with its send-lock wait.
This limit agrees with the client's 600 ms receive deadline. It stops a stalled transport, not slow network transmission.
After input end, each read has a 15 s limit for the last results.
An in-flight live-input read can expire one time before that wait starts, without cutting a correct `final` decode.

On expiry, the route tries a `1008` close with `audio timeout` and releases the turn and connection slots.
The close operation has its own 100 ms limit, also when the close-frame write stalls.

After a satisfactory cloud `finish()`, cancellation starts no second close task.
A callee's `TimeoutError` stays a provider failure, not a hard end or a checkpoint wall-limit count.
The timeout tests also check actual wall expiry in each end-rule mode and a callee error during the hard-end grace.

The new tests first gave these intended failures:

| Repair | Before the repair | Result after the repair |
|---|---|---|
| Refused optional decode | `partial`, then `error` | Last text stays available, retry and `final` complete |
| Stalled send or `final` wait | Handler does not release its slots | Timeout close and subsequent slot use |
| Cloud close after `finish()` | Each adapter starts a second close task | One close, no second task |
| Timeout cause | Hard `final` or incorrect wall-limit count | Callee failure, actual wall expiry keeps its cause |

Four named, isolated source mutations put those defects back.
`m01-partial-fatal`, `m02-unbounded-send`, `m03-close-again`, and `m04-false-wall` each parse and give failures in their target behavioral tests.
The mutation runner checks the imported package path. No mutation changes the working source.

### First detector frame

Twenty sequential turns use actual Silero and Smart Turn models, with a new detector and two new ONNX sessions for each turn.
The test starts its monotonic clock before the HTTP turn-open request and stops it after the detector processes its first 512-sample frame.
The route uses a local socket and a synthetic silent frame. The STT callback is a test double and does no ASR decode.

The ONNX module import occurs before the test. The model files use the filesystem cache. This is not a cold-disk test.

| Measurement | p50 | p90 |
|---|---:|---:|
| Turn open to first processed frame | 40.89 ms | 44.23 ms |
| Model-file reads | 2.08 ms | 2.39 ms |
| SHA-256 computation | 4.24 ms | 4.35 ms |
| Reads and hashing together | 6.36 ms | 6.64 ms |
| ONNX session creation | 31.79 ms | 34.38 ms |
| Reads and hashing, share of each turn | 15.40% | 16.25% |
| ONNX creation, share of each turn | 78.06% | 79.18% |

The p50 is the median. The p90 is the eighteenth sorted value of twenty, by the nearest-rank rule.
The share rows use each turn's ratio, not a ratio of different percentiles.
Model verification, with path checks, has a p50/p90 time of 6.47/6.91 ms.

Python is 3.14.3 and ONNX Runtime is 1.31.0. The host reports 32 logical CPUs and a one-minute load of 5.87 after the run.
The run interval is `2026-11-21T11:40:58.086901+00:00` through `2026-11-21T11:40:58.962205+00:00`.

Audio waits in a buffer during this startup time. These values do not measure added reply latency.
No runtime pool, hash cache, or model-loading change is part of this repair.
The gate commands below use `idle-run.sh`, which forwards to the host runner.

### Repository gates

The gates run one at a time, each with a 40-minute limit:

```sh
idle-run.sh task check
idle-run.sh uv run --locked --python 3.14.2 pytest tests/ -q
idle-run.sh unshare -rn sh -c 'ip link set lo up && UV_OFFLINE=1 uv run --locked pytest tests/ -q'
```

Each command sets `ASSIST_LIVE_MODEL_CACHE` to the external turn-model cache.
The floor command also sets `UV_PROJECT_ENVIRONMENT` to an isolated Python 3.14.2 environment.
The project gate uses the external private-term denylist.

| Gate | Result |
|---|---|
| New gateway regression file | `6 passed` |
| New route regression file | `6 passed` |
| New cloud-close regression file | `2 passed` |
| `task check`, Python 3.14.3 | `2460 passed, 1 skipped` in 62.58 s |
| Python 3.14.2 floor | `2460 passed, 1 skipped` in 48.09 s |
| Network-isolated suite | `2460 passed, 1 skipped` in 49.61 s |

Ruff checks 142 formatted files. Mypy reports no issues in 51 source files.
The CI, package, bootstrap, model-pin, asset, and two Gitleaks checks give satisfactory results.
The relative public-tree step reports `NOT CHECKED public tree` because the worktree has no sibling integration checkout.

The STE check gives no errors. Its two advisories name unchanged earlier records.
No audio playback, device access, cloud call, commit, or publication occurs.

### Cross-family review repairs

The close-limit text specifies one 100 ms limit for the complete audio close operation: frame write, drain, and peer reply wait.
It does not specify a second 100 ms interval for the reply.

The checkpoint scope counts `deadline` only when its own timer expires or the session reports `STTCheckpointDeadlineError`.
A callee's ordinary `TimeoutError` sends `stt_failed` without a checkpoint deadline or wall-limit count.
The regression checks the callee error, actual timer expiry, and the typed session-deadline error.
Before the repair, the callee case gave `CALLEE_TIMEOUT_IS_NOT_CHECKPOINT_TIMER_EXPIRY`, with `1 failed, 8 passed`.
After the repair, the file gives `9 passed`.

The cloud adapters use `_closed` to record their close state, not `_finished`.
A refused `finish()` awaits its close operation before it gives an error.
The reader stops, the adapter closes the socket and the client, and cancellation starts no second close task.
Before the repair, the two failure cases gave `CLOSED_SESSION_STARTED_CLOSE_TASK`, with `2 failed, 2 passed`.
After the repair, the file gives `4 passed`.

Two isolated source mutations parse and give failures at those same assertions:

- `m05-checkpoint-callee` removes the checkpoint timer-expiry check. The callee test gives one failure. The two timer cases stay satisfactory.
- `m06-failed-close` uses `_finished` as the close guard. The two failed-finalization tests give failures.

The last gate sequence runs each changed test file through `idle-run.sh`, then the three complete suites from the earlier record.
Each suite runs alone, with a 40-minute limit. No source edit follows that last sequence.

Correction (2026-11-21 UTC) to "Test time limits that include startup work": the change also removed eight outer `asyncio.wait_for(run(), N)` limits.
The files are `tests/test_speaker.py`, `tests/contract/test_streaming_stt.py`, `tests/test_checkpoint_wire.py`, `tests/test_checkpoint_review_fixes.py`, and `tests/contract/test_hints.py`.
Those tests apply inner behavior limits after startup. Some inner limits also include cleanup.

## Speaker audio and hard-end recovery (2026-11-22 UTC)

The speaker plug-in and the `final` decoder receive the same accepted audio prefix with each end rule.
One regression puts sample 700 in a 1024-sample message. Each mode gives the speaker and decoder 1400 bytes.
Before the repair, the test gave `SPEAKER_MUST_USE_FINAL_AUDIO_PREFIX`.

After the hard-end grace, cancellation can end before detector work completes.
The gateway checks detector work independently of the canceled task.
If that work completes and no provider push started, the gateway pushes the unsent detector samples before `finish()`.
The catch-up push has its own 0.5 s deadline and no retry.
An active detector or an expired catch-up deadline keeps the accepted prefix. A provider failure gives `stt_failed`.

The regression controls cancellation with barriers. Its active-detector case waits a minimum of 0.6 s after the sample count increases.
The completed-detector case gave a missing-audio assertion before the repair.
The stalled-provider case gave `TimeoutError` before the catch-up deadline repair.
The repaired cases check the full consumed prefix, the bounded previous prefix, cancellation, and one push for each prefix.

The callee-timeout finding does not apply at base revision `a42f400`.
The four cases in `test_only_expired_wall_timer_gets_wall_limit_cause` give satisfactory results before and after these changes.
They check a second-push `TimeoutError` and actual wall expiry with each end rule.
The catch-up regression also checks a callee `TimeoutError` without a hard end.
The 15 s turn limit, 600 ms message deadline, 1 s checkpoint deadline, and initial 0.5 s grace stay unchanged.

Four isolated source mutations parse and give failures in their named behavioral tests:

| Mutation | Test | Decisive result |
|---|---|---|
| Copy all pending PCM to the speaker | `test_speaker_and_final_get_same_end_sample_under_both_rules` | `SPEAKER_MUST_USE_FINAL_AUDIO_PREFIX` |
| Remove the catch-up push | `test_hard_grace_recovers_only_audio_from_finished_detector[returned_during_cancel-ready]` | Incorrect provider push list |
| Remove the catch-up deadline | `test_hard_grace_recovers_only_audio_from_finished_detector[returned_during_cancel-stalled]` | `TimeoutError` at the test bound |
| Remove the timeout-cause checks | `test_only_expired_wall_timer_gets_wall_limit_cause` | `2 failed, 2 passed` |

The mutation runner checks the imported module path. No mutation changes the working source.
An isolated archive of the base revision gives the two intended audio-repair failures with the new tests.
The subsequent targeted run gives `33 passed` for `test_final_audio_cut.py` and `test_turn_robustness.py`.

The three complete gates run one at a time through the external wrapper, each with a 40-minute limit:

```sh
idle.sh task check
idle.sh uv run --locked --python 3.14.2 pytest tests/ -q -p no:cacheprovider
idle.sh unshare -rn sh -c 'ip link set lo up && UV_OFFLINE=1 uv run --locked pytest tests/ -q -p no:cacheprovider'
```

Each command sets `ASSIST_LIVE_MODEL_CACHE` to the external turn-model cache.
The floor command uses an isolated `UV_PROJECT_ENVIRONMENT`. The project gate uses the external private-term denylist.

| Gate | Result |
|---|---|
| `task check`, Python 3.14.3 | `2470 passed, 1 skipped` in 49.30 s |
| Python 3.14.2 floor | `2470 passed, 1 skipped` in 53.92 s |
| Network-isolated suite | `2470 passed, 1 skipped` in 53.90 s |

Ruff checks 142 formatted files. Mypy reports no issues in 51 source files.
CI, bootstrap, model pins, isolated packages, assets, and Gitleaks give satisfactory results.
The relative public-tree step reports `NOT CHECKED public tree` because the worktree has no sibling integration checkout.
No audio playback, device access, cloud call, commit, or publication occurs.

The STE check gives no errors. Its two advisories name unchanged earlier text.

## Start words without a command (2026-11-22 UTC)

A transcript with only start words keeps the turn open.
The named test `test_only_start_words_stay_incomplete` checks each start word, each request phrase, mixed case, and punctuation.
Before the change, the file gave `17 failed, 135 passed`. After the change, it gave `152 passed`.
Before the change, the case "so" kept the turn open. Bare request words can complete a name.

The opening-verb set includes 27 new command verbs, with `make`, `press`, and `push`.
The named test `test_template_opening_verb_without_object_stays_incomplete` checks each verb alone and after three types of start words.
Before the change, the file gave `108 failed, 191 passed`. After the change, it gave `299 passed`.

The tests keep complete commands with objects, complete one-word template commands, and the dialog replies `cancel` and `continue`.
Those replies stay complete because an opening-verb rule can increase their wait time in a dialog.
The query verbs `are`, `do`, and `is` are not in this command rule.

Hassil 3.12.1 expands the English templates from two installed `home-assistant-intents` versions:

| Version | Templates | SHA-256 of `data/en.json` |
|---|---|---|
| 2026.10.6 | 861 | `68003e5a8d7b2807dcaf817b2bf66f5e39fea80b0ee03c5fb7a37045f5ab1140` |
| 2026.10.27 | 862 | `0b9d606a216b1712409a3d822a8edfb9ff4458e51e421792882ea24e0ce1d456` |

The expansion resolves rule names, optional words, alternatives, and all permutation orders.
It keeps word fragments together and shows each slot as one necessary word.
No complete expansion of three words or fewer ends in one of the 27 new verbs in the two versions.
The verbs `press` and `push` are not in 2026.10.6. Each starts the new button template in 2026.10.27.

The verb `make` starts 81 templates in each version. None of their complete short expansions ends with `make`.
The controls find complete one-word expansions for `next`, `skip`, `replay`, `stop`, `pause`, and `resume`.

No complete expansion without slots consists only of start words in the two versions.
This result does not include all possible entity names.
The scene template at `data/en.json:4347` in 2026.10.6 accepts a scene name alone.
With synthetic name lists, Hassil accepts "okay" and "okay on" for `scene`, `script`, and `switch` entities in each version.

The guard has no satellite name hints, so these commands wait for the maximum time without voice. They do not get an `early` end.
The transcript does not change. A name-aware rule is not part of this change.

Two isolated source mutations parse and give failures in named tests:

- Removal of the start-only check gives `1 failed` in `test_only_start_words_stay_incomplete[please]`.
- Restoration of the previous opening-verb set gives `1 failed` in `test_template_opening_verb_without_object_stays_incomplete[-make]`.

The related suite command, through the test wrapper, is `uv run --frozen pytest -q -p no:cacheprovider tests/turn/`.
Result: `416 passed`. The start guard, detector, and protocol timeouts do not change.

### Repository gates

Three serialized gates run through the test wrapper with a 40-minute limit for each command:

| Gate | Command | Result |
|---|---|---|
| Repository | `task check` | Exit 0, `2634 passed, 1 skipped` |
| Python 3.14.2 floor | `uv run --locked --python 3.14.2 pytest tests/ -q` | Exit 0, `2634 passed, 1 skipped` |
| Isolated suite | `unshare -rn sh -c 'ip link set lo up && UV_OFFLINE=1 uv run --locked pytest tests/ -q'` | Exit 0, `2634 passed, 1 skipped` |

The floor gate uses an isolated Python environment. Each gate uses the external turn-model cache.
The repository gate includes format, lint, types, package builds, asset licenses, and Gitleaks.
Its public-tree task reports `NOT CHECKED public tree` because this worktree has no sibling integration checkout.
The integration checker runs independently with the private denylist and history checks. Its results close that check:
`PASS own Git root`, `PASS history secrets`, and `PASS public data matches=0`.

The one skipped test is the optional pinned Parakeet model contract. No new skip is part of this change.
No source or test edit follows these three gates. This gate record is the last documentation update.

## OpenAI-compatible HTTP TTS (2026-11-22 UTC)

The `openai_tts` provider sends one request for each sentence to a configured HTTP TTS server.
It keeps Piper's spoken-text rules and request positions. It reads each WAV header before audio output.
The published client stays unchanged: 16000 and 22050 Hz input stays unchanged, and other accepted source rates become 22050 Hz.
The source rate cannot change between sentences, also when the output rates can agree.

The first test gave `OpenAI-compatible TTS is not registered` before implementation.
The next tests gave failures for voice validation, WAV validation, request limits, error paths, and voice filtering.
Rate-conversion tests first showed incorrect 24000 and 48000 Hz output and a refused typed-client stream.
The cache tests first showed an empty list after an unsatisfactory refresh and refused startup without the TTS server.

Related tests run one file at a time, through the idle-CPU wrapper, with `uv run --frozen pytest -q -p no:cacheprovider <file>`:

| File | Result |
|---|---|
| `tests/providers/test_openai_tts.py` | `47 passed` |
| `tests/providers/test_piper.py` | `42 passed` |
| `tests/providers/test_spoken.py` | `96 passed` |
| `tests/providers/test_elevenlabs.py` | `56 passed` |
| `tests/test_destinations.py` | `17 passed` |
| `tests/test_main.py` | `22 passed` |
| `tests/contract/test_health.py` | `85 passed` |
| `tests/contract/test_streaming_tts.py` | `96 passed` |
| `tests/contract/test_tts_voices.py` | `14 passed` |

The tests use synthetic audio and loopback HTTP servers. A network guard refuses other connections and DNS lookups.
The actual typed client accepts the resampled reply and its sentence positions.
A spectral test keeps a 1 kHz tone and decreases the 11.5 kHz alias by more than 40 dB during 24-to-22.05 kHz conversion.
The planted test key does not occur in error text, health, metrics, logs, or an actual SQLite turn record.

Thirty-seven isolated, compiled source mutations each give a failure in a named behavioral test.
The first run found missing coverage for a default voice missing from the permitted list when the catalog is unavailable.
The added offline test finds that mutation. The second run finds all 37 mutations, without a working-source change.

The format, Ruff, Mypy, CI, actionlint, bootstrap, isolated-package, asset, and two Gitleaks checks give satisfactory results.
Mypy checks 52 source files. No dependency or client-protocol change is necessary.
The worktree has no sibling integration checkout for the relative public-tree check.
The external-worktree AFT inspection reports unknown diagnostics, not a clean result. Native checks supply the type and lint results.

One approved live smoke sends two short synthetic sentences to a local TTS server.
The model was not loaded, and the previous request was 1216 s earlier.
The first audio is available after 5.636709 s. The two sentences complete after 7.406738 s.

Each source WAV is 24000 Hz, mono, PCM16. Output is 22050 Hz, mono, PCM16, with 135828 bytes (3.08 s).
The sentence markers keep request positions 18 and 40. The test keeps no audio file.
These numbers are one cold-start smoke, not a capacity or listening-quality result.

The request limit is 15 s. Voice refresh uses a 60 s interval, with a 100 ms health-refresh limit.

An unsatisfactory refresh keeps the last-known list. Before the first satisfactory fetch, the configured voices stay available.
The health response has no list-freshness field. This cached selection lets a request use the usual HA fallback path.
No deployment, commit, push, or release is part of this change.

## HTTP TTS review repairs (2026-11-22 UTC)

The voice-name rule accepts only ASCII letters, digits, spaces, periods, underscores, and hyphens, with 1 through 128 characters.
Names with only spaces are invalid. Configuration and catalog validation refuse invisible format characters before health output.
The provider counts invalid names and gives a count-only warning without their text.
The tests examine literal names and their `unicode_escape` output in logs and keep the previous safe list after an invalid refresh.

One fixed-width sinc resampler replaces complete floating-point input copies, convolution, and linear interpolation.
Each output sample uses 128 input samples with a Kaiser window and float32 weights and sums.
Groups contain a maximum of 256 output samples and read the necessary input overlap.
Integer phase keeps sample positions the same at group boundaries and for long sentences.
The same code does upsampling and downsampling, with a cutoff below the lower Nyquist limit.

| Source rate | Output rate | Unwanted component relative to the kept tone |
|---|---|---|
| 24000 Hz | 22050 Hz | -99.86 dB at 10550 Hz |
| 11025 Hz | 22050 Hz | -103.24 dB at 8025 Hz |
| 8000 Hz | 22050 Hz | -114.57 dB at 6000 Hz |

The spectral tests use a 40 dB minimum. A different test uses one complete output group.
The maximum difference at group boundaries is one PCM16 count.
Conversion uses less than 8 MiB, with output PCM in that limit but not the source PCM or WAV.
For 60 s of source audio, measured peak conversion allocation is 5950373 bytes at 8000 Hz and 5936129 bytes at 24000 Hz.

The response limit is 2945536 bytes: 60 s of 24 kHz PCM16 plus 64 KiB for headers.
The source audio also has a 60 s limit, independently of its byte size.
The WAV, source PCM, and conversion memory together stay below 16 MiB for each active sentence, without HTTP-library buffers or other turns.
This replaces the earlier 16 MiB response limit.

The WAV parser also maps Python 3.14's bare `RuntimeError` for malformed odd-sized chunks to `openai_tts_bad_wav`.
An empty key file continues to give a named configuration error. It does not select a request without authentication.
With a key and `http://`, provider startup gives one warning without the key or URL. HTTPS and requests without a key give no warning.
The documentation states that HTTP sends the key in clear text and that HTTPS encrypts the request.

The concurrency tests hold two turns at the same HTTP and format boundaries, then compare their audio, voices, and request positions.
Concurrent health requests also keep one catalog refresh in flight and use the cached voice list.

Before implementation, the first repair file gives `17 failed, 4 passed` for the intended defects.
The completed file gives `32 passed`. All ten related files run independently through the idle-CPU wrapper with the specified frozen pytest command.
Their results are `32`, `47`, `42`, `96`, `56`, `17`, `22`, `85`, `96`, and `14 passed`, with 507 tests in total.

All 55 compiled source mutations give failures in named behavioral tests, with 18 new repair mutations.
The first campaign found missing coverage for source-rate limits after the new audio-length guard also refused a zero-rate header.
The new nonzero boundary cases find that mutation without an audio-length failure. No working-source mutation occurs.

Ruff checks 145 formatted files. Mypy checks 52 source files without errors.
CI, actionlint, bootstrap, asset, and two Gitleaks checks give satisfactory results.
No new dependency, client change, live request, full suite, deployment, commit, or push is part of this repair.
The parent runs the complete landing suites after review.

## Invalid voice-name metric and document corrections (2026-11-23 UTC)

`/metrics` shows the invalid voice-name count as `assist_live_tts_invalid_voice_names_total`.
The test `test_invalid_voice_name_count_reaches_metrics` reads the counter before and after a voice-list refresh that contains one name that is not permitted. It gives `1 passed`.
With the `app.py` and `config.py` change removed, the same test gives a failure because the counter line is missing. With the change back, the two HTTP TTS test files give `80 passed`.

The configuration error for a rejected voice name also names the permitted voice list as a possible cause.
The protocol document `docs/protocol.md` has a new statement about a provider push that cancellation stops. The speaker audio can then be one push shorter than the `final` audio.
The speaker-audio record above starts its commands with `idle.sh`. That is the idle-CPU wrapper that earlier records call `idle-run.sh`.

## TTS server voice language (2026-11-23 UTC)

The household server showed the TTS server voices with the language `und`. The HA integration then refuses an `en` pipeline, because `und` agrees with no pipeline language.
The setting `OPENAI_TTS_LANGUAGE` gives one tag to all voices, with `en` as the default. An invalid tag is a named configuration error.

The new language file gives `16 passed`. With the provider change removed, the same file gives `15 failed, 1 passed`.
The one satisfactory result is the `und` tag, which the earlier code also gave.
The four HTTP TTS and destination test files give `113 passed`. Ruff and mypy give satisfactory results for all files.

## Test time limits with high host load (2026-11-23 UTC)

A landing run on a loaded host gave seven failures in `test_event_store.py` and `test_hints.py`.
Each failure came from SQLite work or connection setup in a short wall-clock window.

Waits for the SQLite writer use a 60 s hang guard.
Three tests have a protocol limit that also holds SQLite work or the device handshake.
These tests stop the event-loop clock while that work runs. The test helper is `tests/loop_clock.py`.
The 2 s device result limit, the 600 ms message deadline, and the 50 ms test value of the first-event deadline do not change.

A stopped clock starts again after 30 s. Thus a store call that does not end gives a failure at the hang guard.
The websocket case of `test_event_to_store_to_client` also sends a ping after the first event.
It must receive a pong, not a close frame. This check has no time window.

A scratch plugin added a wait where the host load occurred.
Each class gave a failure before the repair and a satisfactory result after the repair with the same wait:

| Class | Added wait | Before | After |
|---|---|---|---|
| SQLite event commit | 2.5 s in each event commit | `TimeoutError` at the 2 s window | satisfactory |
| SQLite maintenance | 2.5 s in each maintenance call | `TimeoutError` at the 2 s window | satisfactory |
| SQLite turn open | 1.2 s in each turn open | `TimeoutError` at the 2 s window | satisfactory |
| Device result limit that holds the commit | 2.5 s in each event commit | `TimeoutError` at the 1 s or 2 s window | satisfactory |
| First-event window | 0.2 s stop of the event loop before the first send | `TimeoutError` at the 1 s window | satisfactory |
| Message deadline that holds SQLite work | 0.35 s in each turn read and maintenance call | `message deadline exceeded` | satisfactory |
| Outer startup guard | 3.5 s after service startup | `TimeoutError` at the 3 s guard | satisfactory |

Without the clock stop, the three protocol-limit classes give failures with the same wait.
Thus the hang guard alone does not repair them.

Six production mutations ran in scratch copies. Each mutation gives a failure in its repaired test:

| Mutation | Test | Result |
|---|---|---|
| Maintenance loop stops after an error | `test_maintenance_recovers_after_store_error` | `TimeoutError` at the 60 s hang guard |
| Store error gives an accepted result | `test_worker_store_error_resolves_result_and_accepts_next_event` | assertion, 0.63 s |
| Server closes the device after an accepted event | `test_event_to_store_to_client[websocket]` | `DEVICE_SOCKET_STAYS_OPEN`, 0.40 s |
| First-event deadline stays after authentication | `test_authenticated_device_outlives_first_event_deadline` | assertion `1 == 2` on accepted events |
| Server does not send the timing-write refusal | `test_turn_removed_between_route_check_and_hint_snapshot_keeps_store_refusal` | `DID NOT RAISE ProtocolError`, 0.23 s |
| Superseded hint build is not cancelled | `test_pending_hint_builds_are_joined_and_superseded_lists_do_not_publish[False]` | `TimeoutError` at the 60 s hang guard |

Four mutations give a fast failure with the test name.
The maintenance mutation and the hint-build mutation give a failure only at the 60 s hang guard.
In the hint-build case, the 1 s cancellation wait gives the first error. The cleanup then waits for the build that was not cancelled.

The repaired files give `28 passed` in `test_event_store.py`, `57 passed` in `test_hints.py`, and `3 passed` in `test_loop_clock.py`.
Ruff format and Ruff check give satisfactory results on the four changed files.
The first test runs used a cgroup with write limits. Subsequent runs used the host test queue without write limits. No production code changes.

The cross-family review found a timing fault in the helper test.
The test read the loop clock before the monotonic clock. A scheduler pause between the two reads could then give an incorrect failure.
The repaired helper test reads the monotonic clock first and last.
With a 20 ms pause at the first loop-clock read, the earlier test gives `1 failed` and the repaired test gives `1 passed`.

## Client redirects (2026-11-23 UTC)

The client refuses all redirects for the event and audio WebSockets. The same rule applies to HTTP requests.

`tests/contract/test_redirects.py` checks WebSocket status `307` and HTTP status `307` and `308` for a turn request. It checks that the client does not look up the other host. A WebSocket test without a redirect checks that the supplied session and connector stay open.

Without the refusal, four WebSocket tests give unsatisfactory results. The control tests give satisfactory results. The client test suite gives `675 passed` with `ResourceWarning` as an error.

## TTS server format before the first audio (2026-11-23 UTC)

With a voice-clone TTS server, the first sentence audio can come after more than 2 s.
The satellite firmware ends the reply when no reply audio starts in 2 s.
The HA integration can start the reply with audio that has no sound only when it knows the format before the first audio.

The `openai_tts` provider gives the format `pcm_s16le`, 22050 Hz, mono, 16-bit as its first item, after the voice check and before its first synthesis request.
An unknown voice gives only the error, without a format, as before this change.
The gateway sends a provider format as a `format` control immediately (`tts_gateway.py`, the `TTSFormat` branch of `stream`).
The published client `0.1.0a1` gives this control to the caller immediately as `TTSFormat` in `tts_stream()`. No client change is necessary.

The provider changes each source rate other than 22050 Hz to 22050 Hz, also 16000 Hz, for each sentence on its own.
Thus a subsequent sentence at a different rate is not an error. The `openai_tts_rate_changed` error had no other use. This change removes it.

Empty or whitespace-only text gives the format and no audio. The gateway and the client then give a usual end.
Before this change, empty text gave no format, and the typed client refused the stream as malformed.

A loopback test connects the typed client to the server app. The TTS server holds its synthesis response until the test releases it.
The client gets the `TTSFormat` before the release. The TTS server then gives HTTP 503.
The next client read gives `ProtocolError("audio refused")` with `kind="refused"`, from the gateway code `tts_failed`.

The two HTTP TTS test files give `14 failed, 73 passed` with the provider of the base revision.
The failures are the new and changed format, rate, empty-text, and client tests.
With the change, the three HTTP TTS test files give `103 passed`.

A scratch mutation sends the format after the first synthesis response, immediately before the first audio.
It gives `10 failed, 77 passed`. The failures include the held-response provider and client tests and the empty-text tests.

| Gate | Result |
|---|---|
| `task check` with the private denylist | Exit 0, `2755 passed, 1 skipped`. Gitleaks gives no leaks. `NOT CHECKED public tree`, because there is no sibling integration checkout. |
| Python 3.14.2 floor with an isolated environment | Exit 0, `2755 passed, 1 skipped` |
| Network-isolated suite | Exit 0, `2755 passed, 1 skipped` |

The floor and isolated suites use the external turn-model cache. A first floor run without `ASSIST_LIVE_MODEL_CACHE` gave four model-cache failures. They are not related to this change.

## Silero initial state (2026-11-25 UTC)

On `477a594`, four short recorded commands did not start at `phase 0`.
Each turn ended with `max_silence` at 5 s. All four commands start with the new model state.

Silero processes eight `512-sample blocks` (256 ms) before it gets turn audio. Each sample is `0`.
These samples change only the model state. They do not change the audio clock or the command rules.

The real-model test found an incorrect first `p` value before the change.
The turn test suite gave `416 passed` after the change.
The test found the same error when a mutation removed these samples.
The second mutation sent these samples through the turn input. The test got 4,608 samples, not 512.

| Detector test input | Trials | Cold starts | Primed starts | Result |
|---|---:|---:|---:|---|
| Short commands and controls from one recording session, 16 phases | 128 | 91 | 127 | Four misses at `phase 0` start. One miss stays at a different phase. |
| Public timer corpus, five phases | 1,250 | 1,250 | 1,250 | 489 onset changes and 103 end changes. This test used no `partial` transcripts. |
| Wake-only plays with room noise | 624 | 0 | 1 | The `final` decode at the new end gave `Yeah.`. The operator accepted this result. |
| Two recordings with voice from the room-noise test, 16 phases each | 32 | 25 | 30 | The two start counts changed from 16 to 16 and from 9 to 14. |
| Aligned wake-tail cuts, 16 phases | 672 | 0 | 0 | No end position changed. |

One noise turn started after a 256 ms run with `p` at or above 0.5, at only one of 16 offsets (28 ms). Its maximum `p` was 0.674.
Its start was at sample 23,488 on the recording clock. Its end moved 28,800 samples earlier.
The test did not send the `final` decoder output to Home Assistant.

| Phase-zero gateway input | Pairs | Cold starts | Primed starts | Transcript result | End positions that changed |
|---|---:|---:|---:|---|---:|
| Public timer corpus | 250 | 250 | 250 | 37 word errors in each test (1,755 words in the correct transcripts). No correct transcript became incorrect. | 7 |
| Commands from the operator script | 32 | 32 | 32 | No transcript changed. | 0 |
| Wake-only controls from the operator script | 12 | 1 | 3 | Two new starts each gave `Mm-hmm.`. | 0 |
| Control with no voice from the operator script | 1 | 0 | 0 | No transcript. | 0 |
| Live command recordings | 44 | 43 | 43 | Five transcripts changed. A different decoder found no increase in word errors. A human check is necessary for four changes. | 17 |

| Wake-only input | Added starts | Cut point |
|---|---:|---|
| Operator script controls | 2 of 12 | The input starts 200 ms before the estimated wake-word end. Each new start gave `Mm-hmm.`. |
| Aligned wake tails | 0 of 672 | Device recordings start at the recorded turn start. Playback sources start 200 ms before the estimated wake-word end. |

For the aligned wake inputs, the test uses the earlier of two times: the estimated wake-word end and the command start.
These tests do not measure the rate of incorrect starts in use.

The gateway tests used Parakeet and the `partial` end rule with 1,024-byte messages.
Corpus ends moved -512 to +2,048 samples. Three corpus transcripts changed, with no change in their word error counts.
Live ends moved -2,368 to +3,104 samples. The five changed live transcripts had nine word errors before the change and seven after, against the other decoder.
The live audio has no set of correct transcripts from a human check.

| Gate | Result |
|---|---|
| `task check` with the private denylist | Exit 0, `2755 passed, 1 skipped` |
| Python 3.14.2 floor with an isolated environment | Exit 0, `2755 passed, 1 skipped` |
| Network-isolated suite | Exit 0, `2755 passed, 1 skipped` |
| Public-tree check with the private denylist | Exit 0, no public data found |

The count does not change, because the new real-model test replaces the earlier test that a shared model gets its initial state again.

## Server image inputs (2026-11-26 UTC)

The build and runtime images use `python:3.14.10-slim-bookworm` at OCI index digest
`sha256:e60ad028afdcdd14772a3d46decf0eaf616720f9102aeb4397a2045ff6718c3d`.
The Docker Hub registry API supplied the index.
The index includes Linux amd64 and arm64 images.
The server lock pins NumPy `2.5.5` and ONNX Runtime `1.32.0`.
The two packages supply CPython 3.14 wheels for those platforms.
The bundled data files in those wheels have the same hashes as before.

| Package | Python floor | Source |
|---|---|---|
| NumPy `2.5.5` | `>=3.12` | https://pypi.org/pypi/numpy/2.5.5/json |
| ONNX Runtime `1.32.0` | `>=3.11` | https://pypi.org/pypi/onnxruntime/1.32.0/json |

NumPy updates OpenBLAS and corrects some array operations.
ONNX Runtime 1.32.0 release notes: `UNVERIFIED`.
The upstream release page and the page that compares the two tags gave HTTP 404.

The gateway test used baseline commit `574bc38` with CPython `3.14.3`, NumPy `2.5.4`, and ONNX Runtime `1.31.0`.
The test used the candidate with CPython `3.14.10` and the new lock.
Each tree used a different environment and its own lock.
The two trees used the same cached models, Parakeet, the `partial` end rule, and 1,024-byte messages.
Each pair had the same command onset sample, end sample, and last transcript.

| Set | Pairs | Onset differences | End differences | Transcript differences |
|---|---:|---:|---:|---:|
| Household | 8 | 0 | 0 | 0 |
| Operator script | 45 | 0 | 0 | 0 |
| Corpus | 250 | 0 | 0 | 0 |
| Live | 44 | 0 | 0 | 0 |
| Total | 347 | 0 | 0 | 0 |

| Replay | Slot start (UTC) | Final row write (UTC) |
|---|---|---|
| Household and operator script | `09:57:48Z` | `10:01:09.216Z` |
| Corpus | `10:33:00Z` | `11:05:02.803Z` |
| Live | `11:33:00Z` | `11:36:19.560Z` |

| Gate | Result |
|---|---|
| `task check` on Python 3.14.10 | Exit 0, `2759 passed, 1 skipped` |
| Python 3.14.2 floor | Exit 0, `2759 passed, 1 skipped` in 59.65 s |
| Network-isolated suite on Python 3.14.10 | Exit 0, `2759 passed, 1 skipped` in 62.57 s |
| `tests/test_package.py` and `tests/test_release.py` | Exit 0, `39 passed` in 1.41 s |
| Public-tree check with the private denylist | Exit 0, `PASS public data matches=0` |

`task check` did not run its public-tree step because this worktree has no sibling integration checkout.
The other public-tree check used the checker in the integration checkout.
The tests did not build, pull, or examine an image.

## Turn records and device provisioning (2026-11-26 UTC)

Five tests examine these rules with synthetic inputs:

- The newer turn can complete after an earlier turn open.
- The server sends the full `final` when the transcript does not fit its timing record.
- In `partial` mode, the server sends the end decision before the `final`, also at a hard end.
- A refused device event does not change the clock window or the missing-sequence counts.
- The provision command writes a new device mapping and its integration token in the same file replacement.

The tests give five failures on `709883b` and five satisfactory results with these rules.
For each rule, one code change gives one failure in an isolated copy.

`task check`, the Python 3.14.2 suite, and the network-isolated suite each give `2764 passed, 1 skipped`.
The public-tree check gives `PASS public data matches=0`.

### Review checks

The transcript omission counter gives `0` before the write and `1` after it.
A count of `2` gives one failure in an isolated copy.
A newer turn in `closing` gets status `complete` after an earlier turn open.
The provision command replaces the registry file one time.

The five test files give `156 passed`.
`task check`, the Python 3.14.2 suite, and the network-isolated suite each give `2765 passed, 1 skipped`.

## Cloud STT readiness and transcript credential check (2026-11-27 UTC)

Tests examine these rules with fake provider servers and synthetic model files:

- Health reports STT only when the turn detector models are in the model cache. If they are not, `unavailable.stt` gives `turn_models_missing` or `turn_models_invalid`.
- With a cloud STT provider and no Parakeet or Piper selection, startup checks or downloads only the two turn detector models.
- The Deepgram and OpenAI STT adapters refuse a `partial` or `final` that contains the configured API key.
- The adapters also refuse the result when the key is in more than one result.

The tests give 14 failures on `7a2827e` and 20 satisfactory results with these rules.
For each rule, one code change gives failures in an isolated copy.
When the turn models are in the cache, the Parakeet health result does not change.

`task check`, the Python 3.14.2 suite, and the network-isolated suite each give `2785 passed, 1 skipped`.
The public-tree check gives `PASS public data matches=0`.

### Review changes

Tests examine three more rules:

- With a cloud STT provider, a download error or a changed turn model does not stop startup. The server command starts the HTTP service and the selected TTS, and health gives the cause in `unavailable.stt`.
- The adapters examine only a configured key of 16 characters or more. A shorter key in ordinary words does not cause a refusal.
- A refusal during the end decision of a turn without a command gives `stt_failed`, not an empty `final`.

The tests give 9 failures on `cafeab7` and 13 satisfactory results with these rules.
For each rule, one code change gives failures in an isolated copy.

`task check`, the Python 3.14.2 suite, and the network-isolated suite each give `2797 passed, 1 skipped`.

### Second review changes

- A turn model path that resolves to a location that is not in the cache does not stop startup. Health gives `turn_models_invalid`.
- The cloud STT startup check makes no basename alias, because the turn detector reads only the canonical paths.
- The no-command refusal test records the refusal at the end decision. Thus a defective test setup gives a failure, and a correct `stt_failed` result is not sufficient.

The server command test gives 2 failures on `b2a1268`.
For this check, a test server sends no result.
The earlier refusal test then gives 2 satisfactory results, and the new test gives 2 failures.
For each startup rule, one code change gives one failure in an isolated copy.

`task check`, the Python 3.14.2 suite, and the network-isolated suite each give `2799 passed, 1 skipped`.

Review round 3 (parent repair): the cloud-only turn-model fetch at startup catches each `Exception`. Thus a body read that stops before its end (`http.client.IncompleteRead`) does not stop HTTP and TTS. The real-CLI test `test_cloud_startup_serves_health_without_turn_models` adds the case `read_failed`. Before the repair, the case `read_failed` gave an assertion error at `tests/test_main.py:464` with `FAIL server: startup configuration or model check failed`. The run gave `1 failed, 5 passed`.

## Late turn opens after a turn ends (2026-11-27 UTC)

For the cloud STT change, `task check`, the Python 3.14.2 suite, and the network-isolated suite each gave `2800 passed, 1 skipped`.

The server can get an open request for an earlier turn after a subsequent turn for the same satellite ends.
The server records the earlier turn as `incomplete` and keeps the pending device events for the next turn.
The store test examines the two turn records, the pending event on the next turn, and a retry with the same request.

Before the change, the test gives `1 failed` because the earlier turn stays `open`.
After the change, it gives `1 passed`.
If the check examines only open or closing turns again, the test gives the same failure.

The selected store, startup, and health tests gave `25 passed`.
`task check`, the Python 3.14.2 suite, and the network-isolated suite each gave `2801 passed, 1 skipped` for this change.

## CI `uv` version for Python 3.14.10 (2026-11-27 UTC)

Hosted CI gave a failure on `709883b`, `7a2827e` and `ba9ca4b` at `uv sync --locked` with `error: No interpreter found for Python 3.14.10 in managed installations or search path`.
The pinned `uv` `0.13.1` does not know the Python `3.14.10` download.
The workflows pin `uv` to `0.13.9`, the version that installed Python `3.14.10` for the local gates.
The image build keeps `uv` `0.13.1`, because the base image supplies Python `3.14.10`.
The local gates on those commits gave no failure, because they use the local `uv`.

## HTTP, event, and store audit (2026-11-27 UTC)

The name-hint route checks JSON depth before it parses the list.
Export and subscription writes have a 600 ms limit. Store faults give `unavailable.timing_store` in health.
The startup downloader checks the total time and bytes for each file.

One subscriber cannot remove the notification for a different subscriber.
Pending device events that do not fit in a turn keep their timing as `unmatched`.
The store gives an invalid row result for a JSON turn payload that is not an object.
The client gives `ProtocolError(kind="closed")` when a subscription socket closes.
The check for a subsequent turn uses one `turns_satellite_opened` index search with the satellite and open time.

The regression suite gave `14 failed` on base `3503ed1` and `14 passed` with the changes.
Each of nine different source changes in scratch gave the related test failure again.

`task check` gave `2815 passed, 1 skipped`.
The Python 3.14.2 and network-isolated suites gave the same result.

Review added a size to each of the eight download entries. HTTP HEAD on each pinned URL gives the size.
The file time limit is 120 seconds plus one second for each 256 KiB.
The next SQLite write that completes without an error clears a device event write fault.
The client close rule starts with the next client release, `0.1.0a3`.

New tests on the first reviewed version of this change gave nine failures for the file time limit, size checks, and store recovery.
The tests for startup error messages and maintenance stalls gave no failures on that version.
Four source changes in scratch gave the specified test failures.
The review gates each gave `2827 passed, 1 skipped`.

## Server startup test hang guard (2026-11-27 UTC)

The landing gate for this change gave one failure in `tests/test_main.py::test_valid_startup_serves_health[False]`: the subprocess wrote no startup line in less than 20 s.
That `task check` run took 265 s at high host load. The Python 3.14.2 and isolated suites on the same commit gave no failure for that test.
The test has had this 20 s wait since 2026-10-26.
The three subprocess startup waits in `tests/test_main.py` use a 60 s hang guard.
The guard does not state a startup time requirement, and each test keeps its assertions.

## Client HTTP authorization errors (2026-11-27 UTC)

Client `0.1.0a3` gives `ProtocolError(kind="unauthorized")` for HTTP 401 on requests and WebSocket upgrades. For other statuses, `kind` does not change from `0.1.0a2`. `health()` gives `False` for HTTP 503 and timeouts.
The server response codes do not change. Client `0.1.0a3` also gives `closed` on an event subscription close.

The first loopback check gave `39 failed` before the client change. A change from `unauthorized` back to `refused` gave `24 failed`. After restoration, the check with the new health tests gave `99 passed`.
The same file and the two IPv6 loopback tests gave `101 passed` with resource warnings set to errors.

The package check gave `PASS isolated client and server packages`. The contract suite on the isolated runner gave `18 failed, 653 passed`. Those failures came from checks for Git history, IPv6 loopback, or packaged STT. The Git history checks gave `13 passed` in a repository with history.

The release procedure specifies an approved, annotated `client-v<version>` tag at the published commit after publication. No release or tag operation ran.

The compatibility check on the first reviewed version of this change gave `30 failed, 93 passed`. HTTP 403 and 503 gave `refused` in those failures, not `closed`. The repair keeps `closed` for those statuses on a WebSocket upgrade or when the HTTP session uses `raise_for_status`. An HTTP 403 or 503 response without a session error gives `refused`. Redirects give `refused`.

The repaired error-kind and redirect checks gave `133 passed` with resource warnings set to errors. The two IPv6 loopback checks also gave `2 passed`. A change from `unauthorized` to `refused` for HTTP 401 gave `25 failed, 98 passed`. The client keeps `unauthorized` for a proxy `CONNECT` reply with HTTP 401 on an HTTP request.

## Voice provider checks (2026-11-27 UTC)

- A checkpoint failure after the detector end sample does not stop the turn. The server cancels work after the end sample. A checkpoint failure at or before that sample stops the turn, with or without a command start. The server sends the end decision before it waits for pending checkpoints at or before the end sample.
- The beam search clears the joint cache before each frame. The beam tests gave `620 passed, 1 skipped`. The beam results had the same bytes before and after the change. In 64 seeded tests, the full and frame-local caches gave the same results at widths 1, 2, 4, 8, and 16. All cache lookups used the current frame. In an eight-frame test, peak score-array data decreased from 2816 to 352 bytes. These counts do not measure process memory. The landing gate must compare real-model results and measure peak process memory.
- If a command does not start, the server sends an empty `final` transcript and an empty `speaker_result`. It does not call the speaker plug-in. If the configuration sets a plug-in, the server records one `speaker_result` event with `reason=no_command`. This event also keeps the destination and the distance 0.0 of the empty message, so the integration accepts it. On the previous record, a test gives `KeyError: 'distance'`.
- The 16384-character limit includes the unfinished fragment and the text that the parser holds at the end of each part. The parser also limits the text it holds during each part. A sentence that ends in the same part can be longer.
- The typed client gets only the PCM format for empty or whitespace-only OpenAI-compatible TTS requests. No provider change was necessary for this behavior.
- A TTS request can refresh an expired OpenAI-compatible voice list. A voice that is not in the list after refresh gives `unknown_tts_voice` before the server reads text or sends a synthesis request. A refresh failure keeps the previous list.

The provider tests gave `921 passed, 1 skipped`. Each test found the error when its check ran with the related defect.

The isolated suite gave `16 failed, 2901 passed, 1 skipped`. The runner did not have Git history or IPv6 loopback. The failures include one IPv6 socket resource warning. A runner with Git history and IPv6 loopback gave `16 passed` for these tests. The bootstrap, package, and asset checks gave exit code 0.

The review checks gave `352 passed`. These checks include the empty speaker message, long complete sentences, checkpoint failure without a command start, and end-decision order. Changes that put the defects back gave six test failures. The isolated suite gave `16 failed, 2907 passed, 1 skipped`. The same 16 tests gave `16 passed` on a runner with Git history and IPv6 loopback.

## ElevenLabs request logging and voice metadata (2026-11-27 UTC)

The provider factory reads `ELEVENLABS_ENABLE_LOGGING`. The default `true` keeps the provider default. The value `false` sends `enable_logging=false`.

If ElevenLabs is the configured TTS provider, other values stop the server. The startup command gives the diagnostic `invalid ELEVENLABS_ENABLE_LOGGING option` without the value.
The provider documents that only select enterprise customers can use Zero Retention Mode. Live checks: `NOT RUN`.

The constructor refuses a configured voice identifier, voice name, or language that contains the API key or key-shaped text. It also examines the published name when the identifier is the name. The language must agree with the language tag rule of the OpenAI-compatible provider. The error names the field and does not contain its value. Thus health cannot serialize these values.

The new tests gave `16 failed, 6 passed` on base `1f675ca`. With the changes, the ElevenLabs, streaming TTS contract, and server command tests gave `212 passed`.
Three source changes in scratch gave the related test failures again.
The changes were a factory that ignores `ELEVENLABS_ENABLE_LOGGING`, no credential check on the voice name, and no language tag check.

Review of the first version found two problems. A key-shaped identifier without a name went into the health voice list as the identifier and the name. The startup command gave only its general configuration diagnostic for an invalid `ELEVENLABS_ENABLE_LOGGING`.

The new tests for these problems gave `5 failed` on that version. With the repair, the ElevenLabs, server command, and TTS contract tests gave `236 passed`.
The on-wire logging test runs with and without a configured voice.
Without the key-shaped identifier check, `1 failed`: the check of the published name refused the identifier when it was the name. Without the new startup diagnostic, `2 failed`.

## End-decision sample count

The store keeps `end_sample` on server `end_decision` events. It is the number of samples in the audio prefix for `final`.
The tests compare the stored count with the audio prefix for the two end rules, `max_silence`, `input_end`, and the audio and wall limits.
If a hard end stops a provider push, the count uses the audio that the provider accepted.

On base `d823389`, the first tests gave `22 failed`: the store did not keep the field, and the client did not refuse invalid values.
The related tests with the changes gave `229 passed`.
A decrease of 512 samples and a change to the detector count after a stalled flush each gave one test failure.
The published client `0.1.0a2` read a turn record with `end_sample` from the turn route. The wheel test gave `1 passed`.

The store removes `end_sample` from decisions from other sources. An integration proxy decision keeps its other data.
Before the source check, the store kept the field and the tests gave `4 failed`. The related tests gave `217 passed` after the repair.

The four hard-end grace tests also check `end_sample`. A change to the detector count gave `2 failed, 2 passed`.

## Release checks and cloud STT keys

CI downloads the public-tree checker from a Git commit, not a branch. It stops before it runs the checker if the SHA-256 does not agree.
The image check refuses an OCI whiteout that removes a directory with a bundled asset from an earlier layer.

The publication workflow sends only the client wheel after a satisfactory release check. It does not send a source archive.
Deepgram and OpenAI STT refuse short configured keys at startup. The error names the provider but does not show the key.

The regression tests give `10 failed, 2 passed` on `d823389` and `12 passed` with the changes.
The seven related test files give `337 passed`.

Each of these four isolated changes gives test failures:

- The checksum command shows the checksum but does not check it.
- The whiteout check examines only the path of the asset.
- The publication workflow uploads the full directory.
- The minimum key length is 15 characters.

## Credential rotation and SQL transaction failures (2026-11-28 UTC)

On base `d823389`, the rotation started the SQL transaction and then wrote the new device key to the registry file. It also made the new key active in memory before the device-event delete and the commit. If the delete or the commit had a failure, the SQL data stayed at the previous state, but the new key stayed active.

A first repair used a journal row and a file marker. Review found three problems in that version:

- The journal row used `synchronous=NORMAL`. An electrical supply failure could remove the row while the new file stayed.
- After a COMMIT error, the repair wrote the previous key back. SQLite can recover a commit frame that it wrote before the error. Then the previous key would be active with an empty replay window.
- If the change in memory failed after the commit, the previous key and epoch stayed active. Events with the previous key could add rows to the cleared tables again.

With this change, the SQLite store is the only authority for the active credential. In the rotation transaction, the store records the epoch and a SHA-256 fingerprint of the new key, not the key. This transaction uses `synchronous=FULL`, and the connection then gets its previous setting again.

Before the transaction, the registry file gets the new key as a `pending` entry. The previous key stays active.
After the commit, one assignment replaces the key, the epoch, and the replay state in memory. Then the file gets the pending key as the active key.

After a COMMIT error, the server does not write the previous key back. It closes the connection, opens the database again, and reads the committed epoch. If it cannot read the epoch, it refuses events from both keys of that device and reports that it is not healthy. At start, the server resolves each pending entry from the committed epoch. Each device-event write must have the committed epoch.

A file without a pending entry keeps the format that earlier versions read. An earlier version ignores a pending entry and uses the previous key.

The new tests cause a failure at each step, or simulate a stop with a synthetic exception and a clean close of the store. Each test examines which key the server accepts before and after a restart.

On the first repair, these tests gave `9 failed, 4 passed`. The synchronous check gave `assert 1 == 2`. A COMMIT error after the commit gave the error to the caller and kept the previous key. After a synthetic exception before the change in memory, the store accepted an event with the previous key.

With the change, the rotation tests gave `13 passed`. A scratch change that removed the epoch read after a COMMIT error gave `2 failed`. A scratch change that removed the epoch check on device-event writes gave `1 failed`.

A second review found one problem and two weak points:

- A start logged a failed write of the credential file and continued. Thus the file could keep a pending entry after a start without errors, and an earlier version would use the previous key.
- A missing store row was correct for each file epoch. A database from an older backup could then give a nonzero file epoch an incorrect replay state.
- Health did not show a refused device. A later write or maintenance cleared the related fault.

With the repair, a failed file write at start keeps the device refused. The new `--check-credentials` command reads the credential file and gives exit code 1 with the satellite identifiers that have a pending entry. A missing store row is correct only at file epoch 0. Health shows `unavailable.credentials: credential_blocked` until a rotation or a restart resolves the device.

On the previous version, the new tests gave `5 failed, 14 passed`. The start tests accepted a key while the file kept a pending entry. The missing-row test accepted the key at epoch 2. The check command was not available, and health gave `healthy: true`.

With the repair, the rotation tests gave `19 passed`. A scratch change that only logged the failed start write gave `2 failed`. A scratch change that removed the health check of refused devices gave `1 failed`.

## Turn detection setting

The Home Assistant app sets `ASSIST_LIVE_TURN_PROFILE` from its `turn_profile` option.
The default is `safe`. An unknown value stops startup and the error names `ASSIST_LIVE_TURN_PROFILE`.
The authenticated `/health` response gives `turn_profile`, also when the server cannot use STT.

On base `247ecb4`, the new checks gave `8 failed, 2 passed`. With the change, the related tests gave `224 passed`.
The tests give `fast` three different values and check each value on two turns with each end rule.
The server keeps the same values for `safe` and `fast` until measurements give different values.

One source change in scratch made all detectors use `safe`. It gave `2 failed, 2 passed` in the four turn cases.
The published client `0.1.0a2` read the authenticated response with `fast`. Its `health()` and `health_capabilities()` calls completed without errors.

The full suite on an isolated runner gave `2967 passed, 17 failed, 1 skipped`.
The runner had no Git history or IPv6 loopback. These limits caused 16 failures.
The second client bindings test on the same runner gave no error.
On a runner with Git history and IPv6 loopback, these tests gave `17 passed`.

## Credential check before a downgrade, repair of refused devices, and client type marker (2026-11-28 UTC)

On base `96d4e37`, `--check-credentials` read only the credential file. A start of that version refuses a device when the file has a nonzero epoch and the database has no `credential_state` row for it. It also refuses a device when that row has a different epoch or fingerprint. For such a device without a pending entry, the check gave exit code 0. An earlier version then uses the file key without the epoch check.

With this change, the check makes the same decision as a start for each device. It opens the database read-only and does not make tables. A database without the `credential_state` table has no rows. If the data directory has no `-wal` file, the connection is immutable, so SQLite makes no `-wal` or `-shm` file. The check gives exit code 1 and names each satellite with the cause `pending` or `credential_state_mismatch`. It does not show keys.

The new tests examine a missing row, a different epoch, and a different fingerprint, each without a pending entry. They also examine a pending entry with and without a committed rotation. A start with the same files refuses the same satellite.
Three cases with clean data from an earlier version give exit code 0. The cases are no database, a database without the `credential_state` table, and a database with the table but no rows. In each case, the SHA-256 of each file in the data directory does not change.

On base `96d4e37`, the rotation and release tests gave `6 failed, 67 passed`. The three refused-device cases gave `assert 0 == 1`. The two pending cases gave a failure on the new output format. The wheel test gave `KeyError` for `assist_live_client/py.typed`.

With the change, the same files gave `73 passed`. A scratch change that reported only pending entries gave `3 failed`. A scratch change that always used the usual read-only connection gave `5 failed`: SQLite made `-wal` and `-shm` files.

The record "Credential rotation and SQL transaction failures" says that a rotation clears a refused device. That is not correct. The store refuses a rotation of a refused device, and this change keeps that refusal. Only a restart that resolves the device clears it. The protocol document gives the repair for each cause:

- If the start did not write the credential file, repair the cause and restart. A test shows that the restart completes the rotation.
- If the database and the credential file do not agree, copy back the two files from the same backup. A test copies back only the database, and the device stays refused. Then it copies back the credential file from the same backup, and the next start accepts the device.

The provisioning command does not repair a mismatch, because it refuses a satellite that the credential file has. Without a backup of the two files from the same time, the server has no repair for a mismatch.

The client wheel has the empty `py.typed` marker. The test builds the wheel, reads the marker, and gives the wheel to the release check, which gives no errors.

The records "End-decision sample count", "Release checks and cloud STT keys", and "Turn detection setting" are from 2026-11-27 UTC.

The full suite on an isolated runner gave `20 failed, 2996 passed, 1 skipped`. That runner had no Git history, IPv6 loopback, or model cache. On a host with these items, the same 20 tests gave no failures. The bootstrap, package, and asset checks gave exit code 0.

## Credential check: journal files, symbolic links, and satellite names (2026-11-28 UTC)

A security review of the credential check in the record above found these problems:

- The check looked for a `-wal` file adjacent to the name in the data directory. SQLite uses the destination of a symbolic link and the journal files adjacent to that destination. Without a `-wal` file, the check used an immutable connection, which does not read a WAL. Thus a committed row in the WAL at the destination did not change the result. The check then gave a PASS for a device that the start refuses.
- A read-only connection can make or rebuild a `-shm` file.
- The check printed the satellite names from the credential file without validation. A damaged file can put control characters or a key in a name. The output also had no limit.
- The test for data from an earlier version used a schema that the start does not accept.

With the repair, the check finds the database like SQLite does at start. It copies the database and its `-wal`, `-shm`, and `-journal` files into a private temporary directory with mode 700. It opens the copy with the usual connection, so SQLite does the usual recovery. Then it removes the directory.

The check reads the rows with the SQL statement of the start. Only a missing `credential_state` table gives no rows. Other SQLite errors stop the check with exit code 1.

The check accepts only satellite names that agree with the identifier rule of the client and of `Registry.bind`. For other names, it shows `invalid satellite id` and gives exit code 1. It shows no more than 20 satellites and then the number of the other satellites.

The new tests use a stopped database. Its `-wal` file keeps a committed row that is not in the main file. In one test, the data directory has a symbolic link to the database. In the other test, the directory has the `-wal` file but no `-shm` file. The two tests compare the SHA-256 of each file and the list of files before and after the check.

A server start on a copy of the files gives the same decision as the check. The test for data from an earlier version uses the current schema without the `credential_state` table. A server start on a copy accepts the same credentials.

On the previous version, the new tests gave `4 failed, 9 passed`. The symbolic link test gave `assert 0 == 1`. The test without a `-shm` file found a new `turns.sqlite3-shm` file. The name test gave `assert 0 == 1`, and the limit test found 25 names.

With the repair, the rotation tests gave `34 passed`. A scratch change that used the path without the symbolic link destination gave `1 failed`. A scratch change that removed the name check gave `1 failed`.

The protocol document also says these items:

- A backup must have a complete SQLite database. This is a database that the server closed correctly, or a copy of one point in time with the committed WAL data.
- If a person or a log could have read a key in the backup, do a rotation of that key immediately after the start.
- Keep the server stopped until the earlier version starts, and run the check again after each repair.

The full suite on an isolated runner gave `21 failed, 2999 passed, 1 skipped`. That runner had no Git history, IPv6 loopback, or model cache setting for 20 of these tests. On a host with these items, the 20 tests and their files gave `151 passed`. The other failure was `test_http_status_error_kind[True-401-health-GET-/health]`. Its file gave `123 passed` three times on a different host. The bootstrap, package, and asset checks gave exit code 0.

## Credential check: row lookup and credential values in names (2026-11-28 UTC)

A second security review found two problems in the record above:

- The record says that the check reads the rows with the SQL statement of the start. That is not correct. The check read all rows and then found each device by the same text in Python. The start uses `WHERE device=?`, and SQLite compares with the collation of the column. A database from a backup can have a compatible table with a device column that ignores case. Then the start found a row of a different epoch, but the check used the legacy state and gave a PASS.
- The identifier rule accepts hexadecimal text. Thus a satellite name can be equal to a device key or a fingerprint, and the check printed it for a refused device.

With the repair, the start and the check use one function for the row lookup of each device. It has the same parameterized SQL statement and the same conversion. The check shows `device N` and not a name that contains a device key, a pending key, a token, or a fingerprint. N is the position of the device in the credential file. The check ignores case when it compares the name with these values. The check also shows `device N` for a name that is not a correct identifier.

One new test makes a database with `COLLATE NOCASE` on the device column. Its row has the name of a device at epoch 0 in a different case. A server start on a copy refuses the device, and the check gives exit code 1. A second new test gives refused devices names that are equal to a device key, a stored fingerprint, and a token. These names are not in the output, and a usual name of a refused device is in the output.

On the previous version, the two new tests gave `2 failed`. The collation test gave `assert 0 == 1`, and the name test found the device key in the output.

With the repair, the rotation tests gave `36 passed`. A scratch change that found the rows by the same text in Python gave `1 failed`. A scratch change that did not compare names with credential values gave `1 failed`.

The protocol document says to use a backup only if its keys stay safe. If a person or a log could have read a key in the backup, do not use that backup. The only alternative is to isolate the server from the devices from the start until the rotation of that key is complete.

The full suite on an isolated runner gave `20 failed, 3002 passed, 1 skipped`. That runner had no Git history, IPv6 loopback, or model cache setting for 19 of these tests. On a host with these items, those tests and their files gave `151 passed`. The other failure was `test_every_protocol_error_raise_has_an_explicit_valid_kind`. This change does not change the client files that the test reads, and its file gave `123 passed` three times on a different host. The bootstrap, package, and asset checks gave exit code 0.

## Credential check: read errors, and restore with replay rollback (2026-11-28 UTC)

A third review found these problems in the version at `2e12d56`:

- The check used `Path.exists()` for the database and its journal files. On Python 3.14, this function gives `False` for a path that it cannot read and for a path that is not there. Thus a database behind a directory without access permission was a missing database, and the check gave a PASS for devices at epoch 0. A server start cannot open that database, and the database can have credential rows.
- The protocol document said that a backup is safe if its keys stay secret. A restore also moves the replay window and the device-event rows back. Thus the server can accept again an event that a device sent after the time of the backup.
- The protocol document said that each rotation with an earlier version causes a refusal at the next start. For a device at file epoch 0 without a store row, the start accepts the new key of the file.

With the repair, the check copies the database and each journal file and ignores only a file that is not there. A different read error stops the check with exit code 1 and `FAIL credentials: credential file or database unreadable`.

The protocol document says that it is not correct to put a backup into service as a recovery in this release. The only correct recovery uses a new data directory and new keys. The repair of `credential_state_mismatch` refers to this recovery.

Stop the server and isolate it from all network hosts, because the server does not compare a device message with the address of the sender. Keep the previous data directory offline. Provision each satellite into a new credential file, without a binding from the previous file. Put each new key into the device firmware, build the firmware again, and install it. Start the server with only the Home Assistant host connected. Add one Home Assistant entry for each new access token. Then connect the satellites.

The document also says these items. A pending entry that agrees with the committed state becomes active first. After a rotation with an earlier version, the start refuses a device only if no pending entry agrees with its store row and its active key also does not agree with that row. The check does not copy one snapshot of all files. Thus, from the check until the earlier version starts, no other process can write, checkpoint, move, or remove the data files.

Known limit: this release has no offline operator command that rotates a device key or removes a binding. `store.rotate` is an internal method of the server process.

The new test has four cases. The database path is a symbolic link into a directory without access permission, a symbolic link through a file, or a symbolic link to itself. In the fourth case, the `-wal` path is a symbolic link to itself. For the three database cases, a server start also gives an error. The test skips the case without access permission for the root user. The tests for a database that is not there and for a correct symbolic link did not change.

On the previous version, the new test gave `4 failed, 36 passed` for the rotation tests. Each case gave `assert 0 == 1` with a PASS output.

With the repair, the rotation tests gave `40 passed`. A scratch change that ignored each `OSError` and not only `FileNotFoundError` gave `4 failed`.

The full suite on an isolated runner gave `20 failed, 3006 passed, 1 skipped`. That runner had no Git history, IPv6 loopback, or model cache setting. On a host with these items, the files of the 20 tests gave `484 passed`. The format, lint, type, bootstrap, package, and asset checks gave exit code 0.

## SQLite setup, credential recovery, and ElevenLabs app options (2026-11-28 UTC)

On base `8f98593`, a start with an unreadable `-wal` file gave `ResourceWarning` for an open connection. An error during replay table setup gave the same warning. After a commit error, a `MemoryError` from the recovery read went to the caller. The previous key stayed active. The app did not set `ELEVENLABS_ENABLE_LOGGING`.

The store closes its connection on a setup error. After a commit error, a `MemoryError` in the recovery read causes the server to refuse device events. The server reports `credential_state_unknown`. The app sets `ELEVENLABS_ENABLE_LOGGING` to `true` or `false` when you set `elevenlabs_enable_logging`. If you do not set this option, the app does not set `ELEVENLABS_ENABLE_LOGGING`.

The store, startup, app, release, and ElevenLabs test files gave `262 passed`. Three changes in a test copy caused test failures. Without connection cleanup, two tests gave `ResourceWarning`. Without the `MemoryError` handler, the recovery test gave `MemoryError`. Without the app mapping, the two tests with an explicit value gave `KeyError`.

The full suite on an isolated runner gave `16 failed, 3016 passed, 1 skipped`. This runner had no Git metadata or IPv6 loopback. On a runner with these two items, the same 16 tests gave `16 passed`. The bootstrap, contract, package, and asset checks gave exit code 0.

## Public-tree and release checks

CI downloads the public-tree checker from `main` in `legion-works/assist-live`.
The release checks examine the client wheel and refuse a PyPI version in use.
The package check installs and imports each wheel in an isolated virtual environment.
The publication check also requires manual dispatch only, read-only workflow and build permissions, and the PyPI token permission only on the publish job. Three changed copies of the workflow each give a refusal: a token permission on the build job, a token permission at the top level, and a push trigger. Before this check, the three copies gave no refusal: `3 failed`.
The CI tests gave `23 passed`. `actionlint`, Ruff, and mypy gave exit code 0.

## SQLite connection cleanup at startup

If table setup does not complete, the replay store closes the connection it opens. A connection from the caller stays open. If the app does not initialize, the server closes its store. The startup command gives exit code 1 and the same error message as before.

The new tests gave `2 failed, 1 passed` before the change. The store and startup test files gave `93 passed` with resource warnings set to errors. Two changes in a test copy caused the two failures again.

## Server behavior checks (2026-11-28 UTC)

Pytest reported `92 passed` with no changes to server behavior.
The tests gave one failure for each of ten code changes in a test copy.
The tests check the audio end decision, turn status, voice detection, and OpenAI TTS limits and cleanup.

## Health response size, TTS input end, and replay writes

On the base version, the client refused two large health responses. The TTS stream stopped before the second sentence. After a replay write error, health stayed `true`. With the repair, the provider, contract, and package checks gave `342 passed`. One packaged STT test gave `audio refused` on each version.

Changes in a test copy caused failures. These changes removed the health size checks or applied the TTS input deadline after `end`. Other changes hid the replay write fault, committed after the write error, or copied the cookie jar to the WebSocket session.

The follow-up tests found two errors: a stalled TTS provider kept the stream open, and maintenance cleared the replay write fault. The repaired server closes a stalled stream and keeps the replay fault until a signed device event write succeeds. The related checks gave `287 passed`. Removing the audio frame deadline update or clearing the replay fault during maintenance caused test failures.

## Documentation checks for client publication and server behavior

Checked the release, recovery, and health instructions against the current workflow and code. The documentation tests gave `3 passed`.

## Full TTS text queue

On the base version, the server did not receive `end` or a peer close when the text queue was full. With the repair, the provider gets 4,096 four-character frames in order. One character above the turn limit closes the stream with `TTS text limit exceeded`. The TTS contract, heartbeat, and ElevenLabs checks gave `195 passed`. In test copies, removal of the queue wait timer or the text limit caused a failure.

The stall timer lets a provider continue to get text for more than one input interval. A peer close stops a provider that waits for text with an empty queue. The test also receives a heartbeat during that wait. The TTS contract, heartbeat, and ElevenLabs checks gave `197 passed`. A timer based on frame arrival times caused the slow drain test to give a failure.

## Device clock and missing sequences

The selected tests gave `126 passed`. After a restart, the metrics test shows the same count of missing sequences. A refused event does not change the clock window. The next accepted boot starts a new window. In a test copy, keeping the previous window after a boot change gave one failure.

## Chatterbox voice list and TTS errors

The OpenAI-compatible TTS checks gave `137 passed`. The server starts if the initial list contains some configured voices or none. It logs the configured voices that are missing. The next correct list can make those voices available again. If the server cannot connect at startup, it keeps the configured voices.

A `201` response or an incorrect list does not replace the current list. A TTS error does not add a sentence position. The response error text does not go to logs, health, metrics, or turn records.

### 2026-11-29 review follow-up

A voice list whose JSON nesting exceeds the decoder limit raises `RecursionError`. The provider now counts that as a failed refresh and keeps the configured voices, also at startup. `test_too_deep_initial_catalog_keeps_configured_voices` failed before the change and passes after it.

## Turn status and playback timing

Synthetic store tests distinguish reply playback from earlier playback and from an end without a start. They also check replies without TTS timing, the five-second interval after playback, and late turn admission. Each of the four checks gave a failure before the repair and with its test mutation. The store, measurement, and protocol tests gave `342 passed`.

Review tests check late device timing, supersession during the five-second interval, pre-open announcement timing, and TTS timing after completion. The store, measurement, and protocol tests gave `350 passed`. Each of the four test mutations caused a failure.

Wake timing tests check the next turn, a wake with a time before open, the five-second limit, and duplicate events. The store, measurement, and protocol tests gave `362 passed`. Each of the four test mutations caused a failure.

## STT stream end log

Nine socket cases compare the controls, event export, and turn status with the base version. The tests check the INFO log for an `end` control, a read deadline, a detector decision, a peer close, and cancellation. The CLI test checks the log on standard error. In a test copy, a stall with the `client_end` cause gave a test failure.

### 2026-11-29 review follow-up (log writes off the event loop)

The end-of-speech log line goes to a bounded queue (1,024 records) that a listener thread writes to standard error; a full queue drops the record instead of waiting, so a slow log reader cannot delay live turns. `test_stt_diagnostics_never_wait_for_a_full_log_queue` checks the drop; `test_cli_writes_stt_diagnostics_to_stderr` still checks the line on standard error. 65 tests in `tests/test_main.py` and `tests/contract/test_audio_deadlines.py` passed.

Two Unix socket tests check the end log. In one test, the detector ends the turn at the sample limit during a read. In the other test, the read stops input before the detector ends the turn. The two tests give the log cause `none`. Only the read that stops input increases the stall counter. The socket messages, export, and turn status are the same with the log on or off.

## Log shutdown and turn event limits

The tests check shutdown with a blocked log write and with a full queue. They check the five-second playback limit for announcements and the 16-event playback buffer. A new playback pair can close the turn when the buffer is full.

## Server fault checks

The tests check turn timing, TTS queue deadlines, health response size, and short writes to standard error.
The TTS tests check for an `end` message at 16,384 characters and close code `1008` at 16,385 characters.
Each fault gave `1 failed` in an isolated copy. The same tests gave `14 passed` with unchanged server code.

## Python 3.14.11 image and CI checks (2026-12-13 UTC)

The Dockerfile uses `python:3.14.11-slim-bookworm` in `build` and `runtime`.
`docker buildx imagetools inspect` gave this OCI index digest:

```text
sha256:b295aff0442bf828c71e01c8e6f4eab2076635fd84acc31099132efda6baffb7
```

See the [Python 3.14.11 changelog](https://docs.python.org/release/3.14.11/whatsnew/changelog.html#security).
CI keeps Python `3.14.2` for the minimum-version test.
The `uv` versions `0.13.9` through `0.13.14` had no download for CPython `3.14.11` on Linux amd64.
`uv 0.13.15` installed and ran that version. The workflows use `uv 0.13.15`.

The first test run gave `317 passed` on Python `3.14.11` and `316 passed, 1 failed` on Python `3.14.3`.
In `test_image_build_checks_then_bundles_each_archive[0]`, the shell command gave exit `141`.
Eight subsequent runs of that test on Python `3.14.3` gave `8 passed` before the repair.
The `jq` test stub reads all its input before it writes the result.

After this change, the same set gave `317 passed` on each Python version.
The CI test gave `2 passed` in each of 20 runs on each Python version.
Ruff format, Ruff lint, mypy, actionlint, `tools/check_ci.py`, and `git diff --check` gave exit `0`.

Buildx built the `service` and `app` targets for `linux/amd64`.
`tools/check_release.py` gave `PASS release checks` for each OCI archive.
The `service` image printed Python `3.14.11`.
The `service` container used a temporary data volume, no network, and no model providers.
`GET /health` without a token gave HTTP `401`.
The Debian package list had the same 97 names as the notices.
