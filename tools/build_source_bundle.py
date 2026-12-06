"""Collect corresponding source for one checked OCI image."""

import argparse
import gzip
import hashlib
import json
import re
import shutil
import sys
import tarfile
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from email.parser import Parser
from http.client import HTTPException
from pathlib import Path, PurePosixPath
from typing import IO, Any, BinaryIO, cast
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from tools.check_assets import release_files  # noqa: E402
from tools.check_release import archive_json, check_image, safe_member  # noqa: E402

SNAPSHOT = "https://snapshot.debian.org"
DEBIAN_TABLE = "app/debian-source-packages.tsv"
DPKG_STATUS = "var/lib/dpkg/status"
IMAGE_FILES = {DEBIAN_TABLE, DPKG_STATUS, "app/wheel-provenance.json"}
COPYLEFT = re.compile(r"\b(?:A?GPL|LGPL)\b|General Public License", re.IGNORECASE)


@dataclass(frozen=True)
class Source:
    name: str
    url: str
    sha256: str


WHEEL_SOURCES = {
    ("piper-tts", "1.8.0"): (
        Source(
            "piper-1.8.0.tar.gz",
            "https://codeload.github.com/OHF-Voice/piper1-gpl/tar.gz/"
            "639388b6317fc4731e91d53da42aea68fd4166ff",
            "a7045b7ef4268d1088047c20a69ae447b552e579dacb42d3dc18f53576aa54ce",
        ),
        Source(
            "espeak-ng.tar.gz",
            "https://codeload.github.com/espeak-ng/espeak-ng/tar.gz/"
            "724808c5a83f9ef95fdd0db886ba7ba537ff224a",
            "7d8ebd78201923a443245362a928999977d1721c3eeba596eafc6ea8db7e243c",
        ),
    ),
}


def wheel_source_plan(
    licenses: list[dict[str, str]],
    versions: dict[str, str],
    copyleft_classifiers: tuple[str, ...] = (),
) -> list[Source]:
    sources: list[Source] = []
    for row in licenses:
        name = row["name"]
        version = versions[name]
        pin = (name, version)
        if pin in WHEEL_SOURCES:
            sources.extend(WHEEL_SOURCES[pin])
        elif (
            COPYLEFT.search(row["license"])
            or name in copyleft_classifiers
            or row["license"] == "NOASSERTION"
            or (name == "numpy" and version != "2.5.5")
        ):
            raise ValueError(f"{name} {version}: no corresponding source record")
    return sources


def debian_source_plan(table: str, status: str) -> list[tuple[str, str]]:
    expected = set()
    parser = Parser()
    for paragraph in status.strip().split("\n\n"):
        fields = parser.parsestr(paragraph)
        if fields["Status"] != "install ok installed":
            continue
        name, version = fields["Package"], fields["Version"]
        if fields["Multi-Arch"] == "same":
            name += ":" + fields["Architecture"]
        source = fields.get("Source", fields["Package"])
        parts = re.fullmatch(r"([a-z0-9+.-]+)(?: \(([^()]+)\))?", source)
        if parts is None:
            raise ValueError(f"{name}: invalid source field in dpkg status")
        expected.add((name, version, parts[1], parts[2] or version))
    rows = [tuple(line.split("\t")) for line in table.splitlines()]
    if not expected or len(rows) != len(expected) or set(rows) != expected:
        raise ValueError("Debian source table does not match dpkg status")
    return sorted({(source_file(row[2]), source_file(row[3])) for row in rows})


def request(url: str) -> BinaryIO:
    for attempt in range(3):
        try:
            return cast(
                BinaryIO,
                urlopen(
                    Request(url, headers={"User-Agent": "assist-live-source-bundle"}),
                    timeout=60,
                ),
            )
        except (HTTPError, URLError) as error:
            if attempt == 2 or (isinstance(error, HTTPError) and error.code < 500):
                raise
    raise AssertionError("unreachable")


def get_json(url: str) -> Any:
    with request(url) as response:
        return json.load(response)


def file_hash(path: Path, algorithm: str = "sha256") -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, algorithm).hexdigest()


def download(url: str, path: Path) -> None:
    with request(url) as response, path.open("wb") as output:
        shutil.copyfileobj(response, output)


def source_file(name: str) -> str:
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_+.~:-]*", name):
        raise ValueError("invalid source filename")
    return name


def collect_debian(name: str, version: str, destination: Path) -> None:
    url = f"{SNAPSHOT}/mr/package/{quote(name, safe='')}/{quote(version, safe='')}"
    index = get_json(url + "/srcfiles?fileinfo=1")
    if index["package"] != name or index["version"] != version:
        raise ValueError(f"{name} {version}: Debian source index does not match")
    files: dict[str, tuple[str, int]] = {}
    mirrors: dict[str, set[str]] = {}
    for row in index["result"]:
        digest = row["hash"]
        if not re.fullmatch(r"[0-9a-f]{40}", digest):
            raise ValueError("invalid Debian Snapshot hash")
        for info in index["fileinfo"][digest]:
            filename = source_file(info["name"])
            entry = (digest, info["size"])
            if files.setdefault(filename, entry) != entry:
                raise ValueError(f"{name} {version}: ambiguous source file {filename}")
            archive_name = info.get("archive_name")
            pool = info.get("path", "")
            if archive_name in {"debian", "debian-security"} and pool.startswith(
                "/pool/"
            ):
                mirrors.setdefault(filename, set()).add(
                    f"https://deb.debian.org/{archive_name}{pool}/{quote(filename)}"
                )
    descriptors = [filename for filename in files if filename.endswith(".dsc")]
    if len(descriptors) != 1:
        raise ValueError(f"{name} {version}: expected one Debian source descriptor")
    destination.mkdir(parents=True)

    def fetch(filename: str) -> Path:
        if filename not in files:
            raise ValueError(
                f"{name} {version}: source file missing from index: {filename}"
            )
        sha1, size = files[filename]
        path = destination / filename
        snapshot = f"{SNAPSHOT}/file/{sha1}"
        for source_url in [*sorted(mirrors.get(filename, ())), snapshot, snapshot]:
            try:
                download(source_url, path)
                if path.stat().st_size == size and file_hash(path, "sha1") == sha1:
                    return path
            except OSError, HTTPException:
                continue
        raise ValueError(f"{name} {version}: source bytes differ for {filename}")

    dsc_name = descriptors[0]
    dsc = fetch(dsc_name).read_text()
    if dsc.startswith("-----BEGIN PGP SIGNED MESSAGE-----"):
        dsc = dsc.split("\n\n", 1)[1].split("\n-----BEGIN PGP SIGNATURE-----", 1)[0]
    metadata = Parser().parsestr(dsc)
    checksums = metadata.get("Checksums-Sha256", "").splitlines()
    if metadata["Source"] != name or metadata["Version"] != version or not checksums:
        raise ValueError(
            f"{name} {version}: wrong or incomplete Debian source descriptor"
        )
    seen = {dsc_name}
    for line in checksums:
        if not line.strip():
            continue
        sha256, size_text, filename = line.split()
        filename = source_file(filename)
        if filename in seen:
            raise ValueError(f"{name} {version}: duplicate source file {filename}")
        path = fetch(filename)
        if path.stat().st_size != int(size_text) or file_hash(path) != sha256:
            raise ValueError(f"{name} {version}: source bytes differ for {filename}")
        seen.add(filename)
    if len(seen) == 1:
        raise ValueError(f"{name} {version}: empty Debian source descriptor")


def oci_blob(archive: tarfile.TarFile, descriptor: dict[str, Any]) -> str:
    digest = descriptor["digest"]
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", digest):
        raise ValueError("unsupported OCI digest")
    path = "blobs/sha256/" + digest.removeprefix("sha256:")
    member = archive.getmember(path)
    stream = archive.extractfile(member)
    if stream is None or not member.isfile() or member.size != descriptor["size"]:
        raise ValueError(f"invalid OCI blob: {digest}")
    hasher = hashlib.sha256()
    with stream:
        while chunk := stream.read(1024 * 1024):
            hasher.update(chunk)
    if hasher.hexdigest() != digest.removeprefix("sha256:"):
        raise ValueError(f"wrong OCI blob bytes: {digest}")
    return path


def image_inputs(path: Path) -> tuple[str, dict[str, bytes]]:
    files: dict[str, bytes] = {}
    with tarfile.open(path, "r:*") as archive:
        top = archive_json(archive, "index.json")["manifests"]
        if len(top) != 1 or "manifest.json" in archive.getnames():
            raise ValueError("expected one OCI image without attestations")
        manifest = archive_json(archive, oci_blob(archive, top[0]))
        oci_blob(archive, manifest["config"])
        for descriptor in manifest["layers"]:
            blob = oci_blob(archive, descriptor)
            stream = archive.extractfile(blob)
            if stream is None:
                raise ValueError("missing OCI layer")
            files.update(read_inputs_from_layer(stream, files))
    if files.keys() != IMAGE_FILES:
        raise ValueError("image is missing corresponding source inputs")
    return top[0]["digest"], files


def read_inputs_from_layer(
    stream: IO[bytes], files: dict[str, bytes]
) -> dict[str, bytes]:
    current: dict[str, bytes] = {}
    with tarfile.open(fileobj=stream, mode="r|*") as layer:
        for member in layer:
            name = PurePosixPath(safe_member(member.name))
            if name.name.startswith(".wh."):
                removed = (
                    name.parent
                    if name.name == ".wh..wh..opq"
                    else name.parent / name.name.removeprefix(".wh.")
                )
                for target in IMAGE_FILES:
                    if PurePosixPath(target).is_relative_to(removed):
                        files.pop(target, None)
            elif not member.isdir():
                for target in IMAGE_FILES:
                    if PurePosixPath(target).is_relative_to(name):
                        files.pop(target, None)
                        current.pop(target, None)
                if str(name) in IMAGE_FILES:
                    if not member.isfile() or not 0 < member.size <= 4 * 1024 * 1024:
                        raise ValueError(f"invalid source input file: {name}")
                    content = layer.extractfile(member)
                    if content is None:
                        raise ValueError(f"unreadable source input file: {name}")
                    current[str(name)] = content.read()
    return current


def write_bundle(stage: Path, out: Path) -> None:
    sources = sorted(file for file in stage.rglob("*") if file.is_file())
    sums = stage / "SHA256SUMS"
    sums.write_text(
        "".join(
            f"{file_hash(file)}  {file.relative_to(stage).as_posix()}\n"
            for file in sources
        )
    )
    with (
        out.open("xb") as output,
        gzip.GzipFile(
            filename="", mode="wb", compresslevel=1, fileobj=output, mtime=0
        ) as compressed,
        tarfile.open(fileobj=compressed, mode="w|") as archive,
    ):
        for file in [*sources, sums]:
            member = archive.gettarinfo(str(file), file.relative_to(stage).as_posix())
            member.uid = member.gid = member.mtime = 0
            member.uname = member.gname = ""
            member.mode = 0o644
            with file.open("rb") as stream:
                archive.addfile(member, stream)
    out.with_suffix(out.suffix + ".sha256").write_text(
        f"{file_hash(out)}  {out.name}\n"
    )


def copy_build_files(destination: Path) -> None:
    named = {
        ".dockerignore",
        "Dockerfile",
        "LICENSE",
        "THIRD_PARTY_NOTICES.md",
        "assist-live-server/run.py",
        "assets/licenses/espeak-ng/COPYING.UCD",
        "assets/licenses/libtashkeel/LICENSE",
        "assets/manifest.json",
        "docs/corresponding-source.md",
        "pyproject.toml",
        "tools/asset_rights.py",
        "tools/check_assets.py",
        "tools/check_release.py",
        "uv.lock",
    }
    for file in release_files(ROOT):
        relative = file.relative_to(ROOT)
        if relative.as_posix() not in named and relative.parts[0] not in {
            "client",
            "server",
        }:
            continue
        if not file.is_file() or file.is_symlink():
            raise ValueError(f"invalid build source file: {relative}")
        copy = destination / relative
        copy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(file, copy)


def build_bundle(image: Path, assets: Path, output: Path) -> tuple[str, str]:
    errors, inventory = check_image(image, json.loads(assets.read_text()))
    if errors:
        raise ValueError("; ".join(errors))
    if len(inventory["platforms"]) != 1:
        raise ValueError("expected one OCI platform")
    platform = inventory["platforms"][0]
    image_digest, files = image_inputs(image)
    sources = wheel_source_plan(
        inventory["licenses"],
        inventory["package_versions"],
        tuple(inventory["copyleft_classifiers"]),
    )
    debian = debian_source_plan(
        files[DEBIAN_TABLE].decode(), files[DPKG_STATUS].decode()
    )
    print(
        f"Build source for {image_digest} {platform}: {len(debian)} Debian sources",
        flush=True,
    )
    checksum = output.with_suffix(output.suffix + ".sha256")
    if output.exists() or checksum.exists():
        raise ValueError("source bundle output already exists")
    with tempfile.TemporaryDirectory(
        dir=output.parent, prefix="source-bundle-"
    ) as temp:
        temporary = Path(temp)
        stage = temporary / "files"
        stage.mkdir()
        for source in sources:
            destination = stage / source.name
            download(source.url, destination)
            if file_hash(destination) != source.sha256:
                raise ValueError(f"wrong source SHA-256: {source.name}")
        with ThreadPoolExecutor(max_workers=6) as workers:
            jobs = [
                workers.submit(
                    collect_debian, name, version, stage / "debian" / name / version
                )
                for name, version in debian
            ]
            for job in jobs:
                job.result()
        (stage / "image.json").write_text(
            json.dumps({"image_digest": image_digest, "platform": platform}, indent=2)
            + "\n"
        )
        (stage / "debian-source-packages.tsv").write_bytes(files[DEBIAN_TABLE])
        (stage / "wheel-provenance.json").write_bytes(
            files["app/wheel-provenance.json"]
        )
        copy_build_files(stage / "image-build")
        bundle = temporary / output.name
        write_bundle(stage, bundle)
        bundle.rename(output)
        bundle.with_suffix(bundle.suffix + ".sha256").rename(checksum)
    return image_digest, platform


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--assets", type=Path, default=ROOT / "assets/manifest.json")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        image_digest, platform = build_bundle(args.image, args.assets, args.output)
    except (OSError, ValueError, KeyError, TypeError, tarfile.TarError) as error:
        print(
            "FAIL source bundle: " + " ".join(str(error).splitlines()), file=sys.stderr
        )
        return 1
    print(f"PASS source bundle {image_digest} {platform}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
