"""Check publication workflows and the separate Python distributions."""

import argparse
import hashlib
import json
import os
import re
import subprocess
import tempfile
import zipfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
REVIEWED_CLIENT_WHEEL_CHECK_SHA256 = (
    "5dc14da2de0f8690d75c7ef9c89cc6482895792dc0369ff9885e895fdd7957fb"
)
REVIEWED_IMAGE_VERSION_SCRIPT_SHA256 = (
    "e955ce62aa915b1c28977e592fcd4c29e05f5856ea6de980cfd388bc6a0b47e5"
)
REVIEWED_IMAGE_BUILD_SCRIPT_SHA256 = (
    "be4fd8ba34e0a7b60852199ef78a9aa856522f92feea583c8001899c8f92b7ee"
)
REVIEWED_IMAGE_PUBLISH_SCRIPTS_SHA256 = (
    "da9d7d1106c6825e45a217abfb5bce2941d9c2496c30924f1871cb4cd768ec18"
)


def _publishes_only_checked_client_wheel(workflow: dict) -> bool:
    jobs = workflow["jobs"]
    build = jobs["build"]["steps"]
    publish = jobs["publish"]["steps"]
    check, upload = build[-2:]
    checkout = [
        step for step in build if step.get("uses", "").startswith("actions/checkout@")
    ]
    uploads = [
        step
        for step in build
        if step.get("uses", "").startswith("actions/upload-artifact@")
    ]
    # PyYAML uses YAML 1.1 and reads the GitHub key `on` as True.
    triggers = workflow.get("on", workflow.get(True))
    return (
        triggers == {"workflow_dispatch": None}
        and workflow.get("permissions") == {"contents": "read"}
        and jobs["build"].get("permissions", {"contents": "read"})
        == {"contents": "read"}
        and jobs["publish"].get("permissions") == {"id-token": "write"}
        and set(jobs) == {"build", "publish"}
        and jobs["publish"].get("needs") == "build"
        and "if" not in jobs["publish"]
        and not jobs["build"].get("continue-on-error")
        and len(checkout) == 1
        and checkout[0].get("with") == {"fetch-depth": 0, "persist-credentials": False}
        and set(check) == {"name", "run"}
        and hashlib.sha256(check["run"].encode()).hexdigest()
        == REVIEWED_CLIENT_WHEEL_CHECK_SHA256
        and uploads == [upload]
        and "if" not in upload
        and upload.get("with")
        == {
            "name": "client-dist",
            "path": "dist/assist_live_client-*.whl",
            "if-no-files-found": "error",
        }
        and len(publish) == 3
        and publish[1].get("uses", "").startswith("actions/download-artifact@")
        and publish[1].get("with") == {"name": "client-dist", "path": "dist/"}
        and publish[2].get("uses", "").startswith("pypa/gh-action-pypi-publish@")
        and publish[2].get("with") == {"packages-dir": "dist/"}
    )


def _publishes_only_approved_images(workflow: dict) -> bool:
    jobs = workflow["jobs"]
    build = jobs["build"]
    publish = jobs["publish"]
    build_steps = build["steps"]
    _, download, verify, attach, push = publish["steps"]
    checkout = [
        step
        for step in build_steps
        if step.get("uses", "").startswith("actions/checkout@")
    ]
    setup_uv = [
        step
        for step in build_steps
        if step.get("uses", "").startswith("astral-sh/setup-uv@")
    ]
    version = [step for step in build_steps if step.get("id") == "version"]
    image_build = [
        step
        for step in build_steps
        if step.get("name") == "Build and check release images"
    ]
    artifact_dir = "${{ runner.temp }}/checked-images"
    approval = {
        "name": "Require publication approval",
        "env": {"RELEASES_APPROVED": "${{ vars.ASSIST_LIVE_RELEASES_APPROVED }}"},
        "run": 'test "$RELEASES_APPROVED" = "true"',
    }
    build_env = [
        (step.get("name", step.get("run")), step["env"])
        for step in build_steps
        if "env" in step
    ]
    return (
        workflow.get("on", workflow.get(True)) == {"workflow_dispatch": None}
        and workflow.get("permissions") == {"contents": "read"}
        and workflow.get("defaults") == {"run": {"shell": "bash"}}
        and "env" not in workflow
        and set(jobs) == {"build", "publish"}
        and build.get("permissions", {"contents": "read"}) == {"contents": "read"}
        and "env" not in build
        and re.search(r"\bsecrets\b", json.dumps(build), re.IGNORECASE) is None
        and build_env
        == [
            (approval["name"], approval["env"]),
            ("uv sync --locked", {"UV_LINK_MODE": "copy"}),
            (
                "Build and check release images",
                {"VERSION": "${{ steps.version.outputs.version }}"},
            ),
        ]
        and build.get("outputs") == {"version": "${{ steps.version.outputs.version }}"}
        and all("${{" not in step.get("run", "") for step in build_steps)
        and all(
            re.fullmatch(r"[\w.-]+/[\w.-]+@[0-9a-f]{40}", step["uses"])
            for job in (build, publish)
            for step in job["steps"]
            if "uses" in step
        )
        and len(checkout) == 1
        and checkout[0].get("with") == {"fetch-depth": 0, "persist-credentials": False}
        and len(setup_uv) == 1
        and setup_uv[0]["with"].get("enable-cache") is False
        and len(version) == 1
        and set(version[0]) == {"id", "name", "run"}
        and hashlib.sha256(version[0]["run"].encode()).hexdigest()
        == REVIEWED_IMAGE_VERSION_SCRIPT_SHA256
        and len(image_build) == 1
        and set(image_build[0]) == {"name", "env", "run"}
        and hashlib.sha256(image_build[0]["run"].encode()).hexdigest()
        == REVIEWED_IMAGE_BUILD_SCRIPT_SHA256
        and set(publish) == {"if", "needs", "runs-on", "permissions", "steps"}
        and publish.get("permissions") == {"contents": "write", "packages": "write"}
        and publish.get("needs") == "build"
        and publish.get("runs-on") == "ubuntu-24.04"
        and all(
            job.get("if") == "github.ref == 'refs/heads/main'"
            and not job.get("continue-on-error")
            and job["steps"][0] == approval
            for job in (build, publish)
        )
        and set(download) == {"uses", "with"}
        and download["uses"]
        == "actions/download-artifact@9000827ccba6bdab643e8b6fd33ac0654aef8333"
        and download["with"] == {"name": "checked-images", "path": artifact_dir}
        and set(verify) == {"name", "run", "working-directory"}
        and all(
            set(step) == {"name", "run", "working-directory", "env"}
            for step in (attach, push)
        )
        and all(
            step["working-directory"] == artifact_dir for step in (verify, attach, push)
        )
        and attach["env"]
        == push["env"]
        == {
            "GH_TOKEN": "${{ secrets.GITHUB_TOKEN }}",
            "VERSION": "${{ needs.build.outputs.version }}",
        }
        and hashlib.sha256(
            "\n".join(step["run"] for step in (verify, attach, push)).encode()
        ).hexdigest()
        == REVIEWED_IMAGE_PUBLISH_SCRIPTS_SHA256
    )


def _release_preserves_locked_versions(config: dict) -> bool:
    packages = config["packages"]
    if set(packages) != {"."}:
        return False
    server = packages["."]
    version_overrides = {"version-file", "changelog-path", "plugins", "release-as"}
    return (
        not version_overrides.intersection(config)
        and "extra-files" not in config
        and not version_overrides.intersection(server)
        and server.get("release-type") == "simple"
        and server.get("initial-version") == "0.1.0-alpha.1"
        and server.get("prerelease") is True
        and server.get("versioning") == "prerelease"
        and server.get("skip-changelog") is True
        and server.get("extra-files")
        == [
            {
                "type": "yaml",
                "path": "/assist-live-server/config.yaml",
                "jsonpath": "$.version",
            }
        ]
    )


def check_ci(root: Path = ROOT) -> list[str]:
    errors = []
    checks = (
        (
            "publish-client",
            _publishes_only_checked_client_wheel,
            "only checked client wheels can be published",
        ),
        (
            "publish-images",
            _publishes_only_approved_images,
            "only approved images from main can be published",
        ),
    )
    for name, check, message in checks:
        path = root / f".github/workflows/{name}.yml"
        try:
            workflow = yaml.safe_load(path.read_text())
        except OSError, ValueError, yaml.YAMLError:
            errors.append(f"{name}: invalid workflow")
            continue
        try:
            if check(workflow):
                continue
        except ValueError, KeyError, TypeError, AttributeError, IndexError:
            pass
        errors.append(f"{name}: {message}")
    try:
        config = json.loads((root / "release-please-config.json").read_text())
        if not _release_preserves_locked_versions(config):
            errors.append(
                "release-please: release metadata must not update uv-locked projects"
            )
        server = config["packages"].get(".", {})
        if set(server.get("exclude-paths", [])) != {".github", "protocol", "tests"}:
            errors.append(
                "release-please: server release paths must cover "
                "Dockerfile and image inputs"
            )
        if not any(
            section["type"] == "build" and section.get("hidden", False) is False
            for section in server.get("changelog-sections", [])
        ):
            errors.append(
                "release-please: build commits must appear in server release notes"
            )
    except OSError, ValueError, KeyError, TypeError, AttributeError:
        errors.append("release-please: invalid release configuration")
    return errors


def check_packages(
    root: Path = ROOT, packages: tuple[str, ...] = ("client", "server")
) -> None:
    """Build both distributions. Install each wheel without the workspace."""
    environment = {**os.environ, "UV_LINK_MODE": "copy"}
    with tempfile.TemporaryDirectory(
        prefix="assist-live-packages-", dir=os.environ.get("RUNNER_TEMP")
    ) as directory:
        scratch = Path(directory)
        built: dict[str, Path] = {}
        build_packages = ("client", "server") if "server" in packages else packages
        for package in build_packages:
            output = scratch / package
            subprocess.run(
                [
                    "uv",
                    "build",
                    "--package",
                    f"assist-live-{package}",
                    "--out-dir",
                    str(output),
                ],
                cwd=root,
                env=environment,
                check=True,
            )
            wheels = list(output.glob("*.whl"))
            if len(wheels) != 1 or len(list(output.glob("*.tar.gz"))) != 1:
                raise ValueError(f"{package}: wheel and sdist required")
            with zipfile.ZipFile(wheels[0]) as wheel:
                if package == "client" and any(
                    name.startswith("assist_live_server/") for name in wheel.namelist()
                ):
                    raise ValueError("server module in client wheel")
            built[package] = wheels[0]
        for package in packages:
            venv = scratch / f"{package}-venv"
            subprocess.run(
                ["uv", "venv", str(venv)], cwd=scratch, env=environment, check=True
            )
            python = venv / "bin/python"
            subprocess.run(
                ["uv", "pip", "install", "--python", str(python), str(built[package])]
                + ([str(built["client"])] if package == "server" else []),
                cwd=scratch,
                env=environment,
                check=True,
            )
            code = f"import assist_live_{package}"
            if package == "client":
                code += (
                    "; import importlib.util; "
                    "assert importlib.util.find_spec('assist_live_server') is None"
                )
            subprocess.run([str(python), "-I", "-c", code], cwd=scratch, check=True)
    print("PASS isolated " + " and ".join(packages) + " packages")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packages", action="store_true")
    parser.add_argument("--package", choices=("client", "server"))
    args = parser.parse_args()
    if args.packages or args.package:
        try:
            check_packages(
                packages=(args.package,) if args.package else ("client", "server")
            )
        except (OSError, ValueError, subprocess.CalledProcessError) as failure:
            print(f"FAIL isolated packages: {failure}")
            return 1
        return 0
    errors = check_ci()
    for error in errors:
        print(f"FAIL CI: {error}")
    if errors:
        return 1
    print("PASS publication workflow checks")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
