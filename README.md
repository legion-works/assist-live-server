# assist-live-server

The project has three deliverables:

- `assist-live-server` is the server service package.
- `assist-live-client` is the Python client library used by the Home Assistant integration.
- `assist-live-server/` contains the Home Assistant app packaging.

The root `repository.yaml` identifies the HA app repository.

**Public alpha: `0.1.0-alpha.4`.** Install the standalone server with Docker Compose.

**The minimum version for a new installation is `0.1.0-alpha.4`.** Since 2026-12-20, versions `0.1.0-alpha.1` to `0.1.0-alpha.3` cannot download the speech model on a new host.

The server supplies timing storage, turn detection, STT, and TTS. The client supplies the integration's protocol interface.

## Install with Docker Compose

Save this file as `compose.yaml` in a new directory on a Docker host:

```yaml
services:
  server:
    image: ghcr.io/legion-works/assist-live-server:0.1.0-alpha.4
    ports:
      - "127.0.0.1:8099:8099"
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

### Provision access and start the server

Run these commands in a POSIX shell from the directory with `compose.yaml`.
Replace `kitchen` with your satellite identifier. Provision access before the first start.

```sh
SATELLITE_KEY=kitchen
docker compose pull
docker compose run --rm --no-deps server python -m assist_live_server.provision \
  --store /data/registry.json --satellite "$SATELLITE_KEY"
docker compose up -d
```

For the first start, internet access and about 700 MiB of free space in `server-data` are necessary.
The server downloads the models when `ASSIST_LIVE_LOCAL_ONLY` is `true`.
A slow download makes the first start longer. In two tests on the same connection, the server was `healthy` after 57 seconds and after 227 seconds. A restart with cached models took about 6 seconds.

Run `docker compose ps` until the server status shows `healthy`. Then run the server health check:

```sh
docker compose exec -T server assist-live-server --healthcheck
```

### Read the integration token and check HTTP

The `--print-token` option is available from `0.1.0-alpha.2`.
Run these commands in the same shell. The first command prints only the token for `SATELLITE_KEY` and does not start the server.

```sh
TOKEN=$(docker compose run --rm --no-deps -T server assist-live-server --print-token "$SATELLITE_KEY")
export SATELLITE_KEY TOKEN
```

To show the token for Home Assistant, run `printf '%s\n' "$TOKEN"` in a private terminal. Do not put the token in a URL or log.

On the Docker host, send `GET /health` with and without the bearer token:

```sh
curl -si -w '\n' http://127.0.0.1:8099/health
printf 'Authorization: Bearer %s\n' "$TOKEN" | curl -si -w '\n' -H @- http://127.0.0.1:8099/health
```

Without a token, the server gives HTTP `401`. With the correct token, a healthy server gives HTTP `200`.

### Test STT and TTS before Home Assistant setup

Use FFmpeg and Python (minimum version: 3.14.2). In a Python virtual environment, run `pip install assist-live-client==0.1.0a3`.
Run this example in the shell with the exported token and satellite identifier.
It uses the default Piper voice, `Lessac (medium)`, and sends the audio to Parakeet. Check for this transcript: `Turn on the kitchen lights.`

```sh
python - <<'PY'
import asyncio
import os
import subprocess
import uuid
from assist_live_client import AssistLiveClient, TTSAudio, TTSFormat, TurnOpen

async def stream(items):
    for item in items:
        yield item

async def main():
    async with AssistLiveClient('http://127.0.0.1:8099', os.environ['TOKEN']) as client:
        tts_id, stt_id = str(uuid.uuid7()), str(uuid.uuid7())
        key = os.environ['SATELLITE_KEY']
        await client.open_turn(TurnOpen(tts_id, key, 'tts_only', None, None))
        text = stream(['Turn on the kitchen lights.'])
        items = [item async for item in client.tts_stream(tts_id, text)]
        fmt = next(item for item in items if isinstance(item, TTSFormat))
        pcm = b''.join(item.data for item in items if isinstance(item, TTSAudio))
        pcm = subprocess.run(['ffmpeg', '-loglevel', 'error', '-f', 's16le', '-ar', str(fmt.rate),
                              '-ac', '1', '-i', 'pipe:0', '-ar', '16000', '-f', 's16le', 'pipe:1'],
                             input=pcm, capture_output=True, check=True).stdout
        chunks = stream(pcm[i:i + 640] for i in range(0, len(pcm), 640))
        await client.open_turn(TurnOpen(stt_id, key, 'voice', None, None))
        async for event in client.stt(stt_id, chunks):
            if event['type'] == 'final':
                print(event['text'])

asyncio.run(main())
PY
```

### Connect Home Assistant

If Home Assistant is on a different host, replace `127.0.0.1` in the `ports` entry with the Docker host's LAN address.
Use a TLS proxy or an isolated network. Plain HTTP sends the bearer token without encryption. The integration shows a warning for HTTP.
With a TLS proxy, give Home Assistant the proxy's `https://` URL. Give only the proxy access to port `8099`.

If the two containers share a private Docker network, remove the `ports` section. Use `http://server:8099` from Home Assistant.
In the Home Assistant container, `localhost` refers to that container, not to the server.

Follow the [integration setup](https://github.com/legion-works/assist-live/blob/main/docs/setup.md#server-and-standard-engines).
Set the server URL and the integration token in Home Assistant. Select the same satellite identifier that you provisioned.
Do not give the server a Home Assistant administrator credential.
After setup, run `unset TOKEN` in the shell.

### Stop or remove the server

Run `docker compose down` to stop the server and remove its container. This keeps the `server-data` volume.

**WARNING:** `docker compose down --volumes` also deletes the named volume. This deletes the models, registry, and tokens.

### Image digest and source bundles

To pin this release, replace the `image` value with:

```yaml
image: ghcr.io/legion-works/assist-live-server@sha256:bb29513bc0c83fe4dccac7c89c74c1c2e4113db7cefd6a635fb6dd319c7b6246
```

This is the image index digest, not a platform manifest digest or a local image ID. To look up the digest for the tag, run:

```sh
docker buildx imagetools inspect ghcr.io/legion-works/assist-live-server:0.1.0-alpha.4
```

See [source for the container images](docs/corresponding-source.md).
Download `SHA256SUMS` and your platform archive from the [source bundles for this release](https://github.com/legion-works/assist-live-server/releases/tag/server-v0.1.0-alpha.4).
Put the two files in the same directory. To check the `amd64` service archive, run:

```sh
grep '  service-amd64-source\.tar\.gz$' SHA256SUMS | sha256sum -c -
```

## Satellite firmware

The server operates with the standard firmware of an Assist satellite. No special firmware is necessary.
The project archived its optional [ESPHome firmware](https://github.com/legion-works/assist-live-esphome) on 2026-12-30. That firmware only added the device times to the turn records: wake, microphone, and playback.

Without these times, a turn record has the status `incomplete`, also when the user heard the reply. The reason is usually `timeout` or `newer_open`. See [turn status](docs/protocol.md#turn-status).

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
