# Source for the container images

These instructions apply to the service image and the Home Assistant app image.
Read `/app/THIRD_PARTY_NOTICES.md` for component notices and license locations.

## Source inputs

| Component | Source | Revision |
| --- | --- | --- |
| Piper and its eSpeak NG bridge | [Piper source, with wheel build files](https://github.com/OHF-Voice/piper1-gpl/tree/639388b6317fc4731e91d53da42aea68fd4166ff) | `639388b6317fc4731e91d53da42aea68fd4166ff` (`1.8.0`) |
| Statically linked eSpeak NG and ucd-tools, with dictionary, phoneme, and Unicode data | [eSpeak NG source and build files](https://github.com/espeak-ng/espeak-ng/tree/724808c5a83f9ef95fdd0db886ba7ba537ff224a) | `724808c5a83f9ef95fdd0db886ba7ba537ff224a` |
| Debian packages from the Python base image | [Debian Snapshot](https://snapshot.debian.org/) | See `/app/debian-source-packages.tsv` |

The Debian table has four tab-separated fields: binary package, binary version, source package, and source version.
Use the source version, including its epoch if it has one.
Different binary packages can have the same source package and version.
Debian package copyright files are in `/usr/share/doc/<package>/copyright`.
The common license texts are in `/usr/share/common-licenses`.

## Before distribution

Export each target and platform as a single-platform OCI archive without attestations.
From the same checkout that built the image, run:

```sh
uv run --locked python tools/build_source_bundle.py --image service-amd64.tar --output service-amd64-source.tar.gz
sha256sum -c service-amd64-source.tar.gz.sha256
```

The bundle has an `image.json` file with the platform and OCI manifest digest, a `SHA256SUMS` file, and an `image-build` directory with the image build files.
The tool includes each exact Debian source package, including its `.dsc`, patches, and packaging files.
It does not substitute a newer source version.
Check `/app/wheel-provenance.json` for the Piper wheel in each image.
Piper's archive includes the wheel build scripts. The eSpeak NG archive includes the native code and the inputs for the compiled data.
To build a modified image, update the wheel and its hash in the build inputs, then build from the Dockerfile in `image-build`.
The release check for the original image does not accept modified wheel files.

Put a link to the source bundle next to each image download or pull instruction.
Give anyone who can get the image equivalent access to the source at no extra charge.
Test the source download with no sign-in before distribution.
Keep the source available while that image is available.
If you use a different source server, you must still make sure recipients can download the matching source.
These source locations and instructions are not a source bundle or a written offer.
