# Release artifacts

Local builds and `release-artifacts.yml` do not publish an artifact.
Release Please sets the first server version to `0.1.0-alpha.1`.
It uses the `prerelease` versioning strategy, so each subsequent release increases only the alpha number, for example `0.1.0-alpha.2`.
Its pull request changes the version in the app descriptor and the release manifest. It does not change Python package versions or `uv.lock`.
Keep the changelog in `CHANGELOG.md`.

Release Please can propose a server release for a `feat:`, `fix:`, `perf:`, `revert:`, `deps:`, or `build:` commit.
Use `docs:` for changes to documentation only: the path filter keeps all of `docs/` because the image contains `docs/corresponding-source.md`.

## Build and check

Run these commands from the repository root. Set `RUNROOT` to a temporary output directory.

```sh
uv run pytest tests/test_release.py tests/test_main.py -q
uv build --package assist-live-client
mkdir -p "$RUNROOT"

docker build --platform linux/amd64 --tag assist-live-server:check .
docker save --output "$RUNROOT/server-image.tar" assist-live-server:check

uv run python tools/check_release.py --wheel dist --image "$RUNROOT/server-image.tar" --assets assets/manifest.json --inventory "$RUNROOT/amd64.json"
task check
```

The base image has a pinned multi-platform digest. The service `runtime stage` runs as UID `10001`.
The `runtime stage` copies no compiler, `uv`, or build environment from the `build stage`.
It has no build argument for credentials.

The pinned base image keeps its own installer and headers. The server does not use these files.
The build does not delete base-image paths or change installed runtime wheel files.

Compose uses a named data volume, a read-only root filesystem, and no more `Linux capabilities`.
Its health check uses a registry token when one is available. With an empty registry, `401 unauthorized` means that the server accepts requests.
Other health failures print `FAIL health: server unavailable or health response invalid` and give a nonzero status.

The `/health` route calls `allowed()`, which gives `401 unauthorized` without a credential.
Source: [`app.py`](../server/assist_live_server/app.py), functions `health` and `allowed`.

Do not put credentials in a Dockerfile, build argument, image layer, or Compose file.
Supply cloud keys at runtime through the documented `environment variables` or HA password options.

The image and server command set `ORT_DISABLE_TELEMETRY=1` before ONNX Runtime loads, to disable its default 1DS `telemetry channel`.

The client wheel uses only `aiohttp>=3.14.4,<4` as a dependency.
The package check installs it in a new environment without server model dependencies.

## Asset and license records

`assets/manifest.json` has two source plans:

- `download_plan` lists startup models, tokenizers, and voices that are not bundled.
- `build_plan` identifies runtime, phonemizer, and voice-data wheels from `uv.lock`.

The startup command downloads only `download_plan`. It checks each SHA-256 before an atomic rename.
Each download has the time and byte limits in [Server configuration](configuration.md#local-only-runtime-paths).
It also checks files in the cache. A mismatch stops startup if the configuration selects Parakeet or Piper.

With cloud STT and no Piper, a detector-model fetch or verification error does not stop startup.
If the detector models are missing or invalid, the server reports STT as unavailable without disabling TTS.

The selected voice stays Lessac. No other bundled package file selects a different voice.

The image keeps each runtime wheel without changes. Some wheels contain ONNX files and NumPy arrays that the selected providers do not use.
The manifest records these files as bundled, with `runtime_used: false` where applicable.
`fbanks.npz` has `runtime_used: true`. The NumPy preprocessor uses its `filter-bank constants`.
Its usage source is in the manifest.

To regenerate package-data records from the locked environment, run:

```sh
uv sync --locked
uv run python tools/check_release.py --catalog-installed --assets assets/manifest.json
```

Review the new records and attribution notices before a build.
The build records installed wheel versions, URLs, and hashes in `/app/wheel-provenance.json`.

The image check compares these with the manifest and the installed metadata.
The image check reads Docker-save and OCI archives without filesystem extraction.

It examines each layer, with files that a subsequent layer deletes.
It lists model-like files by extension, size, SHA-256, and license.
Missing records, changed bytes, missing quotations, missing attribution, and incorrect Apache claims stop the check.
License terms alone do not stop technical selection.

The OCI `license label` applies Apache-2.0 only to project code.
It points to `/app/THIRD_PARTY_NOTICES.md` for other components.
The image keeps package license files and Debian notices.
It adds the eSpeak NG Unicode and Libtashkeel notices missing from the Piper wheel.
Before you distribute an image, prepare and make the exact source bundle available as specified in [Source for the container images](corresponding-source.md).
A pass on the image check does not show that recipients can download the source bundle.

## Platform checks

CI uses SHA-pinned QEMU and Buildx `actions` with the `docker-container` driver.
The emulator and BuildKit images also have pinned digests.
CI builds different `linux/amd64` and `linux/arm64` OCI archives in runner temporary storage.
It checks each platform and compares their license inventories. It does not push an image.

The HA name `aarch64` identifies the OCI platform `linux/arm64`.
Local native checks include amd64 only. A CI definition does not prove a completed aarch64 build.

## Publication approval

Repository publication does not give permission to publish packages or images.
Get new approval from the maintainer before PyPI publication, a registry login, or an image push.
Get the maintainer's approval for the release before you tag it.
The manual artifact workflow first makes sure that `vars.ASSIST_LIVE_RELEASES_APPROVED` equals `true`.
Its default permission is `contents: read`. It has no upload or publish step.

Publish the approved client version before an integration release consumes that same version.
The manual artifact workflow checks the version in `client/pyproject.toml` against PyPI.
An unavailable or yanked wheel stops that check. This check does not publish anything.

```sh
uv run python tools/check_release.py --pypi-version "$CLIENT_VERSION" --require-published
```

After new approval, publication commands include `uv publish`, `docker login`, `docker push`, and `docker buildx build --push`.
They are not part of the local gate or the CI image check.

## Client pre-release on PyPI

The manual `publish-client.yml` workflow publishes the version of `client/pyproject.toml` as a client pre-release on PyPI.
The published versions are `0.1.0a1`, `0.1.0a2`, and `0.1.0a3`.
It does not publish the server or a container image.

The `build` task checks the client package, asset records, and wheel before publication.
The workflow builds, uploads, and publishes only the checked wheel, without a source distribution.
Its PyPI check accepts only HTTP `404` for a missing version. A published version or a different error stops publication.

Only the `publish` task gets `id-token: write`. It uses PyPI trusted publishing without a token or secret.

Before the first publication, complete these steps:

1. On PyPI, open the account tab **Publishing**, then **Add a new pending publisher**.
2. Select GitHub as the publisher.
3. Record these values:
   - PyPI project name: `assist-live-client`.
   - GitHub owner: `legion-works`.
   - Repository name: `assist-live-server`.
   - Workflow name: `publish-client.yml`.
   - Environment name: `pypi`.
4. In the GitHub repository settings, make the environment `pypi`.
5. Add a `required reviewer` to that environment before publication.
6. Set the repository `variable` `ASSIST_LIVE_RELEASES_APPROVED` to `true` only after the maintainer gives approval.

Release Please manages the server release only. It does not change the client version in the release manifest.
For a new client release:

1. Set the PEP 440 version in `client/pyproject.toml`.
2. Run `uv lock`. Record the same client version in `.release-please-manifest.json`.
3. Run the release checks. Get approval for the revision and publication.
4. Make and push the annotated tag `client-v<version>` at that revision.
5. Open **Actions → Publish client to PyPI → Run workflow** on the tagged revision. The workflow checks that the tag points to the dispatched commit.
6. Give approval for the `pypi` environment after the `build` task succeeds.

After publication, run **Actions → Release artifact checks → Run workflow** on the same revision.
Its client check uses `--require-published` to check that PyPI supplies a wheel for the specified version.
The complete artifact workflow also checks server images. It does not publish them.
Set `ASSIST_LIVE_RELEASES_APPROVED` to `false` after the checks.
