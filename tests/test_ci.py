from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]


def test_images_use_pinned_emulation_and_no_push():
    import re

    workflow = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text())
    images = workflow["jobs"]["images"]
    actions = {
        step.get("uses", "").split("@")[0]: step
        for step in images["steps"]
        if "uses" in step
    }
    for action in ("docker/setup-qemu-action", "docker/setup-buildx-action"):
        assert re.fullmatch(r"[a-f0-9]{40}", actions[action]["uses"].split("@")[1])
    assert actions["docker/setup-buildx-action"]["with"]["driver"] == "docker-container"
    build = next(
        step["run"]
        for step in images["steps"]
        if step.get("name") == "Build and check platform artifacts"
    )
    assert "--push" not in build
    assert "linux/amd64 linux/arm64" in build
    assert "type=oci" in build and "RUNNER_TEMP" in build
    assert "--image" in build and "--compare-inventory" in build
    assert "--expect-platform" in build
    assert "images" in workflow["jobs"]["ci-complete"]["needs"]


def test_release_checks_inspect_artifacts_and_check_pypi():
    workflow = yaml.safe_load(
        (ROOT / ".github/workflows/release-artifacts.yml").read_text()
    )
    scripts = "\n".join(
        step.get("run", "")
        for job in workflow["jobs"].values()
        for step in job["steps"]
    )
    assert "--wheel" in scripts and "--image" in scripts
    assert "--pypi-version" in scripts and "--require-published" in scripts
    assert not any(
        step.get("uses", "").startswith("actions/upload-artifact")
        for job in workflow["jobs"].values()
        for step in job["steps"]
    )


def test_secret_scans_include_history_and_full_checkout(tmp_path):
    import json
    import os
    import subprocess
    import sys

    workflow = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text())
    steps = workflow["jobs"]["secret-scan"]["steps"]
    checkout = next(
        step for step in steps if step.get("uses", "").startswith("actions/checkout@")
    )
    assert checkout["with"]["fetch-depth"] == 0
    scan = next(step for step in steps if step.get("name") == "Scan history and files")
    script = tmp_path / "gitleaks"
    script.write_text(
        f"#!{sys.executable}\nimport json, os, sys\n"
        "with open(os.environ['CALLS'], 'a') as f:\n"
        "    f.write(json.dumps(sys.argv[1:]) + '\\n')\n"
    )
    script.chmod(0o755)
    log = tmp_path / "calls"
    env = {
        **os.environ,
        "PATH": str(tmp_path) + os.pathsep + os.environ["PATH"],
        "CALLS": str(log),
    }
    subprocess.run(
        ["bash", "-e", "-c", scan["run"]],
        env=env,
        cwd=tmp_path,
        check=True,
        capture_output=True,
    )
    assert {json.loads(line)[0] for line in log.read_text().splitlines()} == {
        "git",
        "dir",
    }
    task = yaml.safe_load((ROOT / "Taskfile.yml").read_text())
    log.write_text("")
    for command in task["tasks"]["secret-scan"]["cmds"]:
        subprocess.run(
            ["bash", "-e", "-c", command],
            env=env,
            cwd=tmp_path,
            check=True,
            capture_output=True,
        )
    assert {json.loads(line)[0] for line in log.read_text().splitlines()} == {
        "git",
        "dir",
    }


@pytest.mark.parametrize("use_denylist", [False, True])
def test_public_tree_is_in_local_and_ci_gates(tmp_path, use_denylist):
    import json
    import os
    import subprocess
    import sys

    task = yaml.safe_load((ROOT / "Taskfile.yml").read_text())
    assert {"task": "public-tree"} in task["tasks"]["check"]["cmds"]
    command = task["tasks"]["public-tree"]["cmds"][0]
    workspace = tmp_path / "workspace"
    server = workspace / "server"
    server.mkdir(parents=True)
    checker = workspace / "assist-live/tools/check_public_tree.py"
    checker.parent.mkdir(parents=True)
    checker.write_text("# Synthetic command-path fixture\n")
    script = tmp_path / "uv"
    script.write_text(
        f"#!{sys.executable}\nimport json, os, sys\n"
        "with open(os.environ['CALLS'], 'w') as f:\n"
        "    json.dump(sys.argv[1:], f)\n"
    )
    script.chmod(0o755)
    log = tmp_path / "calls"
    denylist = tmp_path / "denylist.txt"
    denylist.write_text("synthetic-only-marker\n")
    env = {
        **os.environ,
        "PATH": str(tmp_path) + os.pathsep + os.environ["PATH"],
        "CALLS": str(log),
        "PRIVATE_DENYLIST": str(denylist) if use_denylist else "",
        "RUNNER_TEMP": str(tmp_path / "runner"),
    }
    Path(env["RUNNER_TEMP"]).mkdir()
    curl = tmp_path / "curl"
    curl.write_text(
        f"#!{sys.executable}\nimport os, pathlib, sys\n"
        "if os.environ.get('FAIL_CURL'): sys.exit(22)\n"
        "assert sys.argv[2] == (\n"
        "    'https://raw.githubusercontent.com/legion-works/assist-live/main/'\n"
        "    'tools/check_public_tree.py')\n"
        "pathlib.Path(sys.argv[-1]).write_text('# fixture\\n')\n"
    )
    curl.chmod(0o755)
    subprocess.run(
        ["bash", "-e", "-c", command],
        cwd=server,
        env=env,
        check=True,
        capture_output=True,
    )
    args = json.loads(log.read_text())
    assert args[:6] == [
        "run",
        "--no-project",
        "--python",
        "3.14",
        "python",
        "../assist-live/tools/check_public_tree.py",
    ]
    assert "--history" in args and args[args.index("--root") + 1] == "."
    assert ("--private-denylist" in args) == use_denylist
    if use_denylist:
        assert args[args.index("--private-denylist") + 1] == str(denylist)
    workflow = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text())
    checks = workflow["jobs"]["checks"]
    assert "public-tree" in checks["strategy"]["matrix"]["check"]
    checkout = next(
        step
        for step in checks["steps"]
        if step.get("uses", "").startswith("actions/checkout@")
    )
    assert checkout["with"]["fetch-depth"] == 0
    assert (
        len(
            [
                step
                for step in checks["steps"]
                if step.get("uses", "").startswith("actions/checkout@")
            ]
        )
        == 1
    )
    public = next(
        step for step in checks["steps"] if step.get("name") == "Check public tree"
    )
    assert public["if"] == "matrix.check == 'public-tree'"
    log.unlink()
    downloaded = subprocess.run(
        ["bash", "-e", "-c", public["run"]],
        cwd=server,
        env=env,
        capture_output=True,
        text=True,
    )
    assert downloaded.returncode == 0, downloaded.stdout + downloaded.stderr
    ci_args = json.loads(log.read_text())
    assert ci_args[:5] == args[:5]
    assert ci_args[5] == str(Path(env["RUNNER_TEMP"]) / "check_public_tree.py")
    assert ci_args[6:] == args[6:]
    log.unlink()
    failed = subprocess.run(
        ["bash", "-e", "-c", public["run"]],
        cwd=server,
        env={**env, "FAIL_CURL": "1"},
        capture_output=True,
    )
    assert failed.returncode == 22
    assert not log.exists()
    checker.unlink()
    result = subprocess.run(
        ["bash", "-e", "-c", command],
        cwd=server,
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )
    assert result.stdout.strip() == "NOT CHECKED public tree"
    assert not log.exists()
    assert not (ROOT / "tools/check_public_tree.py").exists()
    assert not (ROOT / "tests/test_public_tree.py").exists()
    install = next(
        step for step in checks["steps"] if step.get("name") == "Install Gitleaks"
    )
    assert install["if"] == "matrix.check == 'unit' || matrix.check == 'public-tree'"
    assert (
        "79a3ab579b53f71efd634f3aaf7e04a0fa0cf206b7ed434638d1547a2470a66e"
        in install["run"]
    )


def test_ci_matches_shared_workflow_tool_versions():
    workflow = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text())
    steps = workflow["jobs"]["checks"]["steps"]
    task = next(
        step for step in steps if step.get("uses", "").startswith("go-task/setup-task@")
    )
    assert task["with"]["version"] == "3.51.1"
    actionlint = next(
        step for step in steps if step.get("name") == "Install actionlint"
    )
    assert "actionlint_1.7.12_linux_amd64.tar.gz" in actionlint["run"]
    assert (
        "8aca8db96f1b94770f1b0d72b6dddcb1ebb8123cb3712530b08cc387b349a3d8"
        in actionlint["run"]
    )
    assert "sha256sum -c -" in actionlint["run"]


def test_ci_and_task_fetch_pinned_turn_models(tmp_path):
    import hashlib
    import json
    import os
    import shlex
    import subprocess

    workflow = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text())
    steps = workflow["jobs"]["checks"]["steps"]
    fetch = next(
        step for step in steps if step.get("name") == "Fetch pinned turn models"
    )
    assert fetch["if"] == "matrix.check == 'unit'"
    task = yaml.safe_load((ROOT / "Taskfile.yml").read_text())
    assert task["tasks"]["unit"]["cmds"][0] == fetch["run"]
    records = json.loads((ROOT / "assets/manifest.json").read_text())["assets"]
    selected = [
        row for row in records if row["id"] in ("silero-vad", "smart-turn-v3.2-cpu")
    ]
    assert len(selected) == 2
    assert all(len(row["sha256"]) == 64 and row["revision"] for row in selected)
    source = tmp_path / "model"
    source.write_bytes(b"synthetic model bytes")
    for record in selected:
        record["url"] = source.as_uri()
        record["sha256"] = hashlib.sha256(source.read_bytes()).hexdigest()
        record["path"] = f"models/{record['id']}.onnx"
        record["bytes"] = source.stat().st_size
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "download_plan": [
                    {k: r[k] for k in ("id", "url", "sha256", "path", "bytes")}
                    for r in selected
                ],
                "assets": selected,
            }
        )
    )
    env = {
        **os.environ,
        "ASSIST_LIVE_ASSET_MANIFEST": str(manifest),
        "ASSIST_LIVE_MODEL_CACHE": str(tmp_path / "cache"),
    }
    command = shlex.split(fetch["run"])
    good = subprocess.run(command, cwd=ROOT, env=env, text=True, capture_output=True)
    assert good.returncode == 0, good.stdout + good.stderr
    assert "PASS pinned turn models fetched with SHA-256 checks" in good.stdout
    for record in selected:
        assert (
            hashlib.sha256(
                (tmp_path / "cache" / record["path"]).read_bytes()
            ).hexdigest()
            == record["sha256"]
        )
    source.write_bytes(b"wrong hash")
    env["ASSIST_LIVE_MODEL_CACHE"] = str(tmp_path / "bad-cache")
    bad = subprocess.run(command, cwd=ROOT, env=env, text=True, capture_output=True)
    assert bad.returncode == 1
    assert "SHA-256 mismatch" in bad.stdout


@pytest.mark.parametrize("direct_wheel", [False, True])
def test_server_wheel_requires_client(tmp_path, direct_wheel):
    import email
    import subprocess
    import tomllib
    import zipfile

    completed = subprocess.run(
        [
            "uv",
            "build",
            "--offline",
            "--package",
            "assist-live-server",
            "--out-dir",
            str(tmp_path),
        ]
        + (["--wheel"] if direct_wheel else []),
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr
    wheel_path = next(tmp_path.glob("*.whl"))
    with zipfile.ZipFile(wheel_path) as wheel:
        metadata_path = next(
            n for n in wheel.namelist() if n.endswith(".dist-info/METADATA")
        )
        metadata = email.message_from_bytes(wheel.read(metadata_path))
    client_version = tomllib.loads((ROOT / "client/pyproject.toml").read_text())[
        "project"
    ]["version"]
    assert f"assist-live-client=={client_version}" in metadata.get_all(
        "Requires-Dist", []
    )
    requirements = metadata.get_all("Requires-Dist", [])
    assert "numpy==2.5.5" in requirements
    assert "onnxruntime==1.32.0" in requirements
    assert not any("torch" in value or "silero-vad" in value for value in requirements)
    with zipfile.ZipFile(wheel_path) as wheel:
        manifest = wheel.read("assist_live_server/assets/manifest.json")
    assert manifest == (ROOT / "assets/manifest.json").read_bytes()


def test_client_wheel_has_no_server_or_manifest(tmp_path):
    import subprocess
    import zipfile

    subprocess.run(
        [
            "uv",
            "build",
            "--offline",
            "--package",
            "assist-live-client",
            "--out-dir",
            str(tmp_path),
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
    )
    with zipfile.ZipFile(next(tmp_path.glob("*.whl"))) as wheel:
        assert not any(
            name.startswith("assist_live_server/") or name.endswith("manifest.json")
            for name in wheel.namelist()
        )


def test_ci_accepts_checked_publishers():
    from tools.check_ci import check_ci

    assert not check_ci(ROOT)


def test_ci_requires_build_commits_in_server_release_notes(ci_tree):
    import json

    from tools.check_ci import check_ci

    path = ci_tree / "release-please-config.json"
    config = json.loads(path.read_text())
    server = next(iter(config["packages"].values()))
    server["changelog-sections"] = [
        {"type": kind, "section": kind, "hidden": kind == "build"}
        for kind in ("feat", "fix", "deps", "build")
    ]
    path.write_text(json.dumps(config))

    assert "release-please: build commits must appear in server release notes" in (
        check_ci(ci_tree)
    )


def test_ci_refuses_release_path_filter_that_drops_dockerfile(ci_tree):
    import json

    from tools.check_ci import check_ci

    path = ci_tree / "release-please-config.json"
    config = json.loads(path.read_text())
    server = next(iter(config["packages"].values()))
    server.setdefault("exclude-paths", []).append(".")
    path.write_text(json.dumps(config))

    assert (
        "release-please: server release paths must cover Dockerfile and image inputs"
        in (check_ci(ci_tree))
    )


def test_ci_requires_image_publisher(ci_tree):
    from tools.check_ci import check_ci

    assert "publish-images: invalid workflow" in check_ci(ci_tree)


@pytest.mark.parametrize(
    "change",
    [
        {"release-type": "python"},
        {"version-file": "pyproject.toml"},
        {
            "extra-files": [
                {
                    "type": "toml",
                    "path": "pyproject.toml",
                    "jsonpath": "$.project.version",
                }
            ]
        },
    ],
    ids=["python-strategy", "version-file", "extra-files"],
)
def test_ci_refuses_release_updates_to_locked_versions(ci_tree, change):
    import json

    from tools.check_ci import check_ci

    relative_path = Path("release-please-config.json")
    config = json.loads((ROOT / relative_path).read_text())
    config["packages"]["."].update(change)
    (ci_tree / relative_path).write_text(json.dumps(config))
    assert (
        "release-please: release metadata must not update uv-locked projects"
        in check_ci(ci_tree)
    )


@pytest.mark.parametrize(
    "fault",
    ["pep440", "client-package", "write-changelog", "default-versioning"],
    ids=str,
)
def test_ci_refuses_unsafe_server_alpha_proposal(ci_tree, fault):
    import json

    from tools.check_ci import check_ci

    path = ci_tree / "release-please-config.json"
    config = json.loads(path.read_text())
    config["packages"] = {".": config["packages"]["."]}
    server = config["packages"]["."]
    server.update(
        {
            "initial-version": "0.1.0-alpha.1",
            "prerelease": True,
            "versioning": "prerelease",
            "skip-changelog": True,
        }
    )

    def release_errors():
        path.write_text(json.dumps(config))
        return [
            error for error in check_ci(ci_tree) if error.startswith("release-please:")
        ]

    assert release_errors() == []
    if fault == "pep440":
        server["initial-version"] = "0.1.0a1"
    elif fault == "client-package":
        config["packages"]["client"] = {"release-type": "simple", "component": "client"}
    elif fault == "default-versioning":
        # The default strategy turns a feature after 0.1.0-alpha.1 into 0.2.0-alpha.1.
        del server["versioning"]
    else:
        server["skip-changelog"] = False
    assert len(release_errors()) == 1


def test_server_release_updates_app_descriptor_version_without_changing_lock(tmp_path):
    import json
    import shutil
    import subprocess

    config = json.loads((ROOT / "release-please-config.json").read_text())
    assert set(config["packages"]) == {"."}
    assert config["packages"]["."]["initial-version"] == "0.1.0-alpha.1"
    assert {
        "type": "yaml",
        "path": "/assist-live-server/config.yaml",
        "jsonpath": "$.version",
    } in config["packages"]["."]["extra-files"]
    manifest = json.loads((ROOT / ".release-please-manifest.json").read_text())
    app = yaml.safe_load((ROOT / "assist-live-server/config.yaml").read_text())
    assert app["version"] == manifest["."]

    for file in (
        "pyproject.toml",
        "uv.lock",
        "server/pyproject.toml",
        "client/pyproject.toml",
    ):
        target = tmp_path / file
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / file, target)
    manifest["."] = app["version"] = "9.8.7"
    (tmp_path / ".release-please-manifest.json").write_text(json.dumps(manifest))
    (tmp_path / "assist-live-server").mkdir()
    (tmp_path / "assist-live-server/config.yaml").write_text(yaml.safe_dump(app))
    result = subprocess.run(
        ["uv", "sync", "--locked", "--offline", "--dry-run"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.fixture
def ci_tree(tmp_path):
    relative_path = Path(".github/workflows/publish-client.yml")
    path = tmp_path / relative_path
    path.parent.mkdir(parents=True)
    path.write_bytes((ROOT / relative_path).read_bytes())
    config = "release-please-config.json"
    (tmp_path / config).write_bytes((ROOT / config).read_bytes())
    return tmp_path


def test_ci_refuses_upload_outside_checked_client_wheels(ci_tree):
    from tools.check_ci import check_ci

    path = ci_tree / ".github/workflows/publish-client.yml"
    path.write_text(
        path.read_text().replace("path: dist/assist_live_client-*.whl", "path: dist/")
    )
    assert "publish-client: only checked client wheels can be published" in check_ci(
        ci_tree
    )


@pytest.mark.parametrize(
    "old,new",
    [
        (
            "  build:\n    runs-on: ubuntu-latest\n",
            "  build:\n    runs-on: ubuntu-latest\n"
            "    permissions:\n      id-token: write\n",
        ),
        (
            "permissions:\n  contents: read\n",
            "permissions:\n  contents: read\n  id-token: write\n",
        ),
        ("on:\n  workflow_dispatch:\n", "on:\n  workflow_dispatch:\n  push:\n"),
    ],
    ids=["build-id-token", "top-level-id-token", "push-trigger"],
)
def test_ci_refuses_publication_token_outside_publish_job(ci_tree, old, new):
    from tools.check_ci import check_ci

    path = ci_tree / ".github/workflows/publish-client.yml"
    text = path.read_text()
    assert text.count(old) == 1
    path.write_text(text.replace(old, new))
    assert "publish-client: only checked client wheels can be published" in check_ci(
        ci_tree
    )


def test_ci_refuses_unchecked_client_version_source(ci_tree):
    from tools.check_ci import check_ci

    path = ci_tree / ".github/workflows/publish-client.yml"
    text = path.read_text()
    assert 'Path("client/pyproject.toml")' in text
    path.write_text(
        text.replace('Path("client/pyproject.toml")', 'Path("pyproject.toml")')
    )
    assert "publish-client: only checked client wheels can be published" in check_ci(
        ci_tree
    )


@pytest.mark.parametrize("tag_commit", ["", "different-commit", "dispatched-commit"])
def test_client_wheel_check_requires_tag_at_dispatched_commit(tmp_path, tag_commit):
    import os
    import subprocess

    workflow = yaml.safe_load(
        (ROOT / ".github/workflows/publish-client.yml").read_text()
    )
    check = workflow["jobs"]["build"]["steps"][-2]["run"]
    stubs = """
uv() {
    if [[ "$4" == -c ]]; then
        printf '0.1.0a3\\n'
    else
        printf 'checked\\n' > wheel-check
    fi
}
git() {
    test "$*" = 'rev-parse --verify refs/tags/client-v0.1.0a3^{commit}' || return 2
    test -n "$TAG_COMMIT" || return 1
    printf '%s\\n' "$TAG_COMMIT"
}
"""
    result = subprocess.run(
        ["bash", "-eo", "pipefail", "-c", stubs + check],
        cwd=tmp_path,
        env={**os.environ, "GITHUB_SHA": "dispatched-commit", "TAG_COMMIT": tag_commit},
        capture_output=True,
        text=True,
    )
    matching = tag_commit == "dispatched-commit"
    assert (result.returncode == 0) == matching, result.stdout + result.stderr
    assert (tmp_path / "wheel-check").exists() == matching


@pytest.mark.parametrize(
    "old,new",
    [
        ("on:\n  workflow_dispatch:\n", "on:\n  workflow_dispatch:\n  push:\n"),
        ("github.ref == 'refs/heads/main'", "github.ref == 'refs/heads/preview'"),
        ("permissions:\n  contents: read\n", "permissions:\n  packages: write\n"),
        ("  build:\n", "  build:\n    permissions:\n      packages: write\n"),
        ("      packages: write\n", "      packages: write\n      id-token: write\n"),
        ("      packages: write\n", "      packages: read\n"),
        ("    needs: build\n", ""),
        (
            "      - uses: actions/download-artifact@",
            "      - uses: actions/checkout@34e114876b0b11c390a56381ad16ebd13914f8d5\n"
            "      - uses: actions/download-artifact@",
        ),
        (
            "          export DOCKER_CONFIG=",
            "          python repo.py\n          export DOCKER_CONFIG=",
        ),
        (
            "actions/checkout@34e114876b0b11c390a56381ad16ebd13914f8d5",
            "actions/checkout@v4",
        ),
        (
            "actions/download-artifact@9000827ccba6bdab643e8b6fd33ac0654aef8333",
            "actions/download-artifact@" + "a" * 40,
        ),
        (
            'if ! test "$(git rev-parse',
            'if false && ! test "$(git rev-parse',
        ),
        (
            "version: ${{ steps.version.outputs.version }}",
            "version: ${{ github.ref_name }}",
        ),
        (
            "org.opencontainers.image.version=$VERSION",
            "org.opencontainers.image.version=${{ github.event.head_commit.message }}",
        ),
        ("ASSIST_LIVE_VERSION=$VERSION", "ASSIST_LIVE_VERSION=0.0.0+local"),
        (
            "    needs: build\n    runs-on: ubuntu-24.04",
            "    needs: build\n    runs-on: self-hosted",
        ),
        (
            "          enable-cache: false\n",
            "          enable-cache: true\n",
        ),
        (
            "      - uses: actions/upload-artifact",
            "      - run: echo test\n        env:\n"
            "          TOKEN: ${{ secrets.SOME_SECRET }}\n"
            "      - uses: actions/upload-artifact",
        ),
        (
            '          python-version: "3.14.3"',
            "          python-version: ${{ secrets['PYTHON_VERSION'] }}",
        ),
        ("          UV_LINK_MODE: copy", "          UV_LINK_MODE: clone"),
        (
            "    outputs:\n",
            "    env:\n      EXTRA_SETTING: value\n    outputs:\n",
        ),
        ("defaults:\n", "env:\n  EXTRA_SETTING: value\ndefaults:\n"),
    ],
    ids=[
        "push-trigger",
        "wrong-ref",
        "top-level-write",
        "build-write",
        "oidc",
        "no-write",
        "no-gate",
        "write-job-checkout",
        "write-job-script",
        "unpinned-checkout",
        "unreviewed-download",
        "tag-check-bypassed",
        "output-from-ref",
        "build-run-interpolation",
        "build-version-not-from-release",
        "self-hosted-publish",
        "shared-uv-cache",
        "build-secret-env",
        "build-secret-action-input",
        "changed-step-env",
        "new-job-env",
        "new-workflow-env",
    ],
)
def test_ci_refuses_unrestricted_image_publication(ci_tree, old, new):
    from tools.check_ci import check_ci

    relative_path = Path(".github/workflows/publish-images.yml")
    text = (ROOT / relative_path).read_text()
    assert old in text
    (ci_tree / relative_path).write_text(text.replace(old, new, 1))
    assert (
        "publish-images: only approved images from main can be published"
        in check_ci(ci_tree)
    )


@pytest.mark.parametrize("bundle_status", [0, 23])
def test_image_build_checks_then_bundles_each_archive(tmp_path, bundle_status):
    import os
    import subprocess

    workflow = yaml.safe_load(
        (ROOT / ".github/workflows/publish-images.yml").read_text()
    )
    build = next(
        step["run"]
        for step in workflow["jobs"]["build"]["steps"]
        if step.get("name") == "Build and check release images"
    )
    stubs = """
docker() {
    local version_count=0
    for arg; do
        if [[ "$arg" == ASSIST_LIVE_VERSION=* ]]; then
            test "$arg" = 'ASSIST_LIVE_VERSION=9.8.7'
            version_count=$(( version_count + 1 ))
        fi
        if [[ "$arg" == type=oci,dest=* ]]; then
            printf 'archive' > "${arg#type=oci,dest=}"
        fi
    done
    if [[ "$version_count" != 1 ]]; then
        echo 'missing image version build argument' >&2
        return 1
    fi
}
tar() { printf '{}\\n'; }
jq() {
    cat >/dev/null
    printf 'sha256:%064d\\n' 0
}
uv() {
    local script="$4" image="$6" output="${!#}"
    test -s "$image"
    printf '%s %s\\n' "$script" "${image##*/}" >> "$RUNNER_TEMP/calls"
    if [[ "$script" == tools/build_source_bundle.py ]]; then
        if [[ "$BUNDLE_STATUS" != 0 ]]; then return "$BUNDLE_STATUS"; fi
        printf 'source' > "$output"
        (cd "${output%/*}"; sha256sum -- "${output##*/}") > "$output.sha256"
    fi
}
"""
    result = subprocess.run(
        ["bash", "-eo", "pipefail", "-c", stubs + build],
        env={
            **os.environ,
            "RUNNER_TEMP": str(tmp_path),
            "VERSION": "9.8.7",
            "GITHUB_SHA": "f" * 40,
            "BUNDLE_STATUS": str(bundle_status),
        },
        capture_output=True,
        text=True,
    )
    assert result.returncode == bundle_status, result.stdout + result.stderr
    archives = [
        f"{target}-{arch}.tar"
        for target in ("service", "app")
        for arch in ("amd64", "arm64")
    ]
    if bundle_status:
        archives = archives[:1]
    assert (tmp_path / "calls").read_text().splitlines() == [
        f"tools/{tool}.py {archive}"
        for archive in archives
        for tool in ("check_release", "build_source_bundle")
    ]


@pytest.mark.parametrize("matches_digest", [True, False])
def test_image_publish_verifies_bundle_digest_before_upload(tmp_path, matches_digest):
    import hashlib
    import io
    import json
    import subprocess
    import tarfile

    workflow = yaml.safe_load(
        (ROOT / ".github/workflows/publish-images.yml").read_text()
    )
    verify = next(
        step["run"]
        for step in workflow["jobs"]["publish"]["steps"]
        if step.get("name") == "Verify artifact SHA-256 sums"
    )
    bundle_sums = []
    artifact_sums = []

    def checksum(path):
        return f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}\n"

    digest = "sha256:" + "a" * 64
    for target in ("service", "app"):
        for arch in ("amd64", "arm64"):
            stem = f"{target}-{arch}"
            image = tmp_path / f"{stem}.tar"
            image.write_bytes(b"synthetic OCI archive")
            digest_file = tmp_path / f"{stem}.digest"
            digest_file.write_text(digest + "\n")
            bundle = tmp_path / f"{stem}-source.tar.gz"
            data = json.dumps(
                {
                    "image_digest": digest if matches_digest else "sha256:" + "b" * 64,
                    "platform": f"linux/{arch}",
                }
            ).encode()
            with tarfile.open(bundle, "w:gz") as archive:
                member = tarfile.TarInfo("image.json")
                member.size = len(data)
                archive.addfile(member, io.BytesIO(data))
            bundle_sha = tmp_path / f"{bundle.name}.sha256"
            bundle_sha.write_text(checksum(bundle))
            bundle_sums.append(checksum(bundle))
            artifact_sums.extend(
                checksum(path) for path in (image, digest_file, bundle_sha)
            )
    sums = tmp_path / "SHA256SUMS"
    sums.write_text("".join(bundle_sums))
    (tmp_path / "artifact.sha256").write_text("".join(artifact_sums) + checksum(sums))
    result = subprocess.run(
        ["bash", "-eo", "pipefail", "-c", verify],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )
    assert result.returncode == (0 if matches_digest else 1), (
        result.stdout + result.stderr
    )


@pytest.mark.parametrize("result", ["failure", "skipped", "cancelled", "success"])
def test_ci_complete_fails_unless_all_jobs_succeed(tmp_path, result):
    import json
    import os
    import subprocess

    workflow = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text())
    jobs = workflow["jobs"]
    final = jobs["ci-complete"]
    results = {name: {"result": "success"} for name in final["needs"]}
    results[final["needs"][0]]["result"] = result
    step = final["steps"][0]
    assert step["env"]["NEEDS_JSON"] == "${{ toJSON(needs) }}"
    completed = subprocess.run(
        ["bash", "-e", "-c", step["run"]],
        env={**os.environ, "NEEDS_JSON": json.dumps(results)},
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )
    assert (completed.returncode == 0) == (result == "success"), completed.stdout


@pytest.mark.parametrize("approval", ["", "false", "TRUE", "true"])
def test_release_guard_runs_fail_closed(tmp_path, approval):
    import os
    import subprocess

    for name in (
        "release-please",
        "release-artifacts",
        "publish-client",
        "publish-images",
    ):
        workflow = yaml.safe_load((ROOT / f".github/workflows/{name}.yml").read_text())
        for job in workflow["jobs"].values():
            guard = job["steps"][0]
            assert guard["env"]["RELEASES_APPROVED"] == (
                "${{ vars.ASSIST_LIVE_RELEASES_APPROVED }}"
            )
            result = subprocess.run(
                ["bash", "-e", "-c", guard["run"]],
                env={**os.environ, "RELEASES_APPROVED": approval},
                cwd=tmp_path,
                capture_output=True,
            )
            assert (result.returncode == 0) == (approval == "true")
