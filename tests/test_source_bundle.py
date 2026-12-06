import hashlib
import io
import tarfile

import pytest

from tools import build_source_bundle as bundle


def test_source_plan_rejects_an_unmapped_copyleft_wheel():
    with pytest.raises(ValueError, match="unknown-wheel 2.0: no corresponding source"):
        bundle.wheel_source_plan(
            [{"name": "unknown-wheel", "license": "LGPL-2.1-or-later"}],
            {"unknown-wheel": "2.0"},
        )


def test_source_plan_includes_piper_and_espeak_but_not_bundled_libgfortran():
    sources = bundle.wheel_source_plan(
        [
            {"name": "piper-tts", "license": "GPL-3.0-or-later"},
            {"name": "numpy", "license": "BSD-3-Clause"},
        ],
        {"piper-tts": "1.8.0", "numpy": "2.5.5"},
    )
    assert {source.name for source in sources} == {
        "piper-1.8.0.tar.gz",
        "espeak-ng.tar.gz",
    }


def test_debian_source_versions_match_dpkg_status():
    status = (
        "Package: libsample\nStatus: install ok installed\nArchitecture: amd64\n"
        "Multi-Arch: same\n"
        "Version: 1:2.0-1+b1\nSource: sample (1:2.0-1)\n\n"
        "Package: example\nStatus: install ok installed\nArchitecture: all\n"
        "Version: 3\n"
    )
    first = "libsample:amd64\t1:2.0-1+b1\tsample\t1:2.0-1\n"
    second = "example\t3\texample\t3\n"
    assert bundle.debian_source_plan(first + second, status) == [
        ("example", "3"),
        ("sample", "1:2.0-1"),
    ]
    with pytest.raises(ValueError, match="does not match dpkg status"):
        bundle.debian_source_plan(second, status)


def test_debian_uses_exact_version_and_refuses_missing_source_file(
    tmp_path, monkeypatch
):
    name, version = "sample", "1:2.0-1"
    payload = b"example source tar contents"
    filename = "sample_2.0.orig.tar.gz"
    dsc = (
        f"Source: {name}\nVersion: {version}\nChecksums-Sha256:\n"
        f" {hashlib.sha256(payload).hexdigest()} {len(payload)} {filename}\n"
    ).encode()
    dsc_name = "sample_2.0-1.dsc"
    dsc_hash = hashlib.sha1(dsc).hexdigest()
    src_hash = hashlib.sha1(payload).hexdigest()
    urls = []

    def snapshot(url):
        urls.append(url)
        return {
            "package": name,
            "version": version,
            "result": [{"hash": dsc_hash}, {"hash": src_hash}],
            "fileinfo": {
                dsc_hash: [{"name": dsc_name, "size": len(dsc)}],
                src_hash: [{"name": filename, "size": len(payload)}],
            },
        }

    def request(url):
        if url.endswith(dsc_hash):
            return io.BytesIO(dsc)
        return io.BytesIO(payload)

    monkeypatch.setattr(bundle, "get_json", snapshot)
    monkeypatch.setattr(bundle, "request", request)
    bundle.collect_debian(name, version, tmp_path / "ok")
    assert urls[0].endswith("/sample/1%3A2.0-1/srcfiles?fileinfo=1")
    assert (tmp_path / "ok" / filename).read_bytes() == payload
    monkeypatch.setattr(bundle, "request", lambda url: io.BytesIO(dsc))
    with pytest.raises(ValueError, match="source bytes differ"):
        bundle.collect_debian(name, version, tmp_path / "bad")


def test_bundle_writes_a_member_manifest_and_archive_checksum(tmp_path):
    stage = tmp_path / "stage"
    stage.mkdir()
    (stage / "source").write_bytes(b"foo")
    out = tmp_path / "source.tar.gz"
    bundle.write_bundle(stage, out)
    digest = hashlib.sha256(b"foo").hexdigest()
    with tarfile.open(out) as archive:
        manifest = archive.extractfile("SHA256SUMS")
        assert manifest is not None
        assert manifest.read() == f"{digest}  source\n".encode()
    sidecar = out.with_suffix(".gz.sha256")
    assert sidecar.read_text().split() == [
        hashlib.sha256(out.read_bytes()).hexdigest(),
        out.name,
    ]
