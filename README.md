# assist-live-server

The project has three deliverables:

- `assist-live-server` is the server service package.
- `assist-live-client` is the Python client library used by the Home Assistant integration.
- `assist-live-server/` contains the Home Assistant app packaging.

The root `repository.yaml` identifies the HA app repository.

**First public alpha: `0.1.0-alpha.1`.** Install the standalone server with Docker Compose.

The server supplies timing storage, turn detection, STT, and TTS. The client supplies the integration's protocol interface.

## Install with Docker Compose

Save this file as `compose.yaml` in a new directory on a Docker host:

```yaml
services:
  server:
    image: ghcr.io/legion-works/assist-live-server:0.1.0-alpha.1
    ports:
      - "8099:8099"
    environment:
      ASSIST_LIVE_LOCAL_ONLY: "true"
      ASSIST_LIVE_RECORD_TRANSCRIPTS: "false"
    volumes:
      - server-data:/data
    cap_drop:
      - ALL
    security_opt:
      - no-new-privileges:true
    read_only: true
    tmpfs:
      - /tmp
volumes:
  server-data:
```

To pin the image by digest, replace the `image` value with `ghcr.io/legion-works/assist-live-server@sha256:<digest>`.
Use the digest for the release image index or for your platform.
See [source for the container images](docs/corresponding-source.md) and the [source bundles for this release](https://github.com/legion-works/assist-live-server/releases/tag/server-v0.1.0-alpha.1).

Use TLS or an isolated network. Do not give the server a Home Assistant administrator credential.
Run the commands from the directory with `compose.yaml`.
Set `SATELLITE_KEY` to the identifier for your satellite. Then pull the image and provision access before the first start:

```sh
docker compose pull
docker compose run --rm --no-deps server python -m assist_live_server.provision \
  --store /data/registry.json --satellite "$SATELLITE_KEY"
docker compose up -d
```

The first start downloads the default local models. The `server-data` volume keeps the models and server data.
See [credentials and identity](docs/protocol.md#credentials-and-identity) for the device secret and the integration token.
Then follow the [integration setup](https://github.com/legion-works/assist-live/blob/main/docs/setup.md#server-and-standard-engines).

## Alpha limits

- Local speech-to-text (STT) transcribes English only.
- Keep the Voice PE wake sound off. See the [wake sound trade-off](https://github.com/legion-works/assist-live-esphome/blob/main/docs/pre-roll.md#wake-sound-trade-off).
- Tests ran in one household only.
- The Home Assistant OS app is not supported in this alpha.

The project makes no measured claims about latency, pause safety, or accuracy.

## Functions

- Authenticated WebSocket audio, signed device timing through WebSocket or UDP, SQLite turn records, JSON Lines export, and Prometheus metrics.
- Local Parakeet STT with beam search for the last transcript and optional satellite-specific name hints.
- Local Piper TTS with sentence-level audio. Cloud options are Deepgram or OpenAI STT and ElevenLabs TTS.
- Guarded turn detection with the default `partial` rule or the Parakeet-only `checkpoint` rule.
- Local-only mode on by default, transcript storage off by default, and optional Murdock speaker metadata without transcript changes.
- A Python client with typed TTS audio, optional request-text positions, health metadata, timing subscriptions, and DNS-failure recovery.

See [server configuration](docs/configuration.md), [turn settings](docs/profiles.md), and [the protocol](docs/protocol.md) for options and limits.
The [release instructions](docs/release.md) give container build commands, platform checks, and the client pre-release workflow.
Client versions `0.1.0a1`, `0.1.0a2`, and `0.1.0a3` are pre-releases on PyPI. Version `0.1.0a3` is available as a wheel only.

See [the architecture](ARCHITECTURE.md), [the structure](STRUCTURE.md), [development checks](CONTRIBUTING.md), and [verification notes](docs/verification.md).

## License

Project code uses Apache-2.0. Third-party components keep their own licenses.
See [LICENSE](LICENSE) and [third-party notices](THIRD_PARTY_NOTICES.md).

A Legion Works project.
