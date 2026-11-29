import asyncio
import json
import logging
from contextlib import asynccontextmanager
from uuid import uuid7

import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
from assist_live_client import AssistLiveClient, TurnOpen
from assist_live_client.models import TTSAudio, TTSSentenceEnd
from assist_live_client.protocol import ProtocolError
from assist_live_server.app import create_app
from assist_live_server.auth import Registry
from assist_live_server.providers import openai_tts
from assist_live_server.store import SQLiteStore
from assist_live_server.tts_gateway import TTSGateway
from yarl import URL

from tests.loop_clock import LoopClock

from .test_openai_tts import FORMAT, configured, parts, speech_server, wav_bytes
from .test_openai_tts import loopback_only as loopback_only

TOKEN = "test-token"
AUTH = {"Authorization": f"Bearer {TOKEN}"}


@asynccontextmanager
async def gateway_client(factory, path):
    store = SQLiteStore(path / "turns.sqlite3")
    registry = Registry(replay_store=store)
    registry.bind("satellite-a", "satellite-a", b"synthetic-device-secret")
    registry.add_token(TOKEN, ["satellite-a"])
    try:
        async with TestClient(
            TestServer(create_app(registry, store, providers=factory))
        ) as service:
            yield (
                service,
                AssistLiveClient(
                    str(service.make_url("/")).rstrip("/"),
                    TOKEN,
                    session=service.session,
                ),
            )
    finally:
        store.close()


async def health_and_metrics(service):
    async with service.get("/health", headers=AUTH) as health:
        assert health.status == 200
        capabilities = (await health.json())["capabilities"]
        health_text = await health.text()
    async with service.get("/metrics", headers=AUTH) as metrics:
        assert metrics.status == 200
        return capabilities, health_text, await metrics.text()


@pytest.mark.parametrize(
    ("status", "detail"),
    [
        pytest.param(200, None, id="wav"),
        pytest.param(400, "invalid voice name", id="invalid-voice"),
        pytest.param(400, "missing 'input'", id="empty-input"),
        pytest.param(400, "'input' must contain text", id="blank-input"),
        pytest.param(413, "'input' is too long", id="long-input"),
        pytest.param(413, "request body is too large", id="large-body"),
        pytest.param(429, "generation queue is full", id="generation-quota"),
        pytest.param(429, "coalescer queue is full", id="coalescer-quota"),
        pytest.param(429, "synthetic input echo; retry after quota reset", id="remedy"),
        pytest.param(500, "Internal Server Error", id="synthesis-error"),
        pytest.param(503, "synthetic upstream outage", id="proxy-error"),
    ],
)
def test_chatterbox_speech_preserves_fallback_boundary_and_hides_error_body(
    monkeypatch, tmp_path, caplog, status, detail
):
    first_pcm, second_pcm = b"\x01\x00", b"\x02\x00"
    caplog.set_level(logging.DEBUG)

    async def speech(request, count):
        if count == 1 or status == 200:
            pcm = first_pcm if count == 1 else second_pcm
            return web.Response(body=wav_bytes(pcm=pcm), content_type="audio/wav")
        if status >= 500:
            return web.Response(status=status, text=detail)
        return web.json_response({"detail": detail}, status=status)

    async def run():
        async with speech_server(speech) as (url, requests, _):
            factory = await configured(monkeypatch, url)
            async with gateway_client(factory, tmp_path) as (service, client):
                turn_id = str(uuid7())
                await client.open_turn(
                    TurnOpen(turn_id, "satellite-a", "tts_only", None, None)
                )
                items = []
                stream = client.tts_stream(
                    turn_id, parts("One. Two."), voice="voice-a", text_positions=True
                )
                if status == 200:
                    items = [item async for item in stream]
                    assert items == [
                        FORMAT,
                        TTSAudio(first_pcm),
                        TTSSentenceEnd(0, 4),
                        TTSAudio(second_pcm),
                        TTSSentenceEnd(1, 9),
                    ]
                else:
                    with pytest.raises(ProtocolError) as exc:
                        async for item in stream:
                            items.append(item)
                    assert exc.value.kind == "refused"
                    assert str(exc.value) == "audio refused"
                    assert items == [FORMAT, TTSAudio(first_pcm), TTSSentenceEnd(0, 4)]
                    assert "One. Two."[items[-1].text_end :].lstrip() == "Two."

                turn = await client.turn(turn_id)
                stages = [row["stage"] for row in turn["events"]]
                assert stages.count("tts_sentence") == (2 if status == 200 else 1)
                assert stages.count("tts_failed") == (0 if status == 200 else 1)
                capabilities, health, metrics = await health_and_metrics(service)
                assert capabilities["tts_voices"] == [
                    {"id": name, "name": name, "language": "en"}
                    for name in ("voice-a", "voice-b")
                ]
                if detail is not None:
                    assert all(
                        detail not in output
                        for output in (json.dumps(turn), health, metrics, caplog.text)
                    )
            assert requests == [
                {"input": "One.", "voice": "voice-a"},
                {"input": "Two.", "voice": "voice-a"},
            ]

    asyncio.run(run())


@pytest.mark.parametrize("failure", ["5xx", "deadline", "201", "wrong-shape"])
def test_chatterbox_catalog_preserves_last_known_voices_then_refuses_removed_voice(
    monkeypatch, tmp_path, caplog, failure
):
    caplog.set_level(logging.DEBUG)
    body = "synthetic catalog failure detail"

    async def run():
        now = 100.0
        elapsed = 0.0
        clock = LoopClock(monkeypatch)
        monkeypatch.setattr(
            asyncio.get_running_loop(), "time", lambda: clock.time() + elapsed
        )
        monkeypatch.setattr(openai_tts, "monotonic", lambda: now)

        async def catalog(request, count):
            nonlocal elapsed
            if count == 1:
                return web.json_response({"voices": ["voice-a", "voice-b"]})
            if count == 2:
                if failure == "deadline":
                    elapsed += 0.2
                    return web.json_response({"voices": ["voice-a", body]})
                if failure == "201":
                    return web.json_response({"voices": ["voice-b"]}, status=201)
                if failure == "wrong-shape":
                    return web.json_response({"voices": {"voice-a": body}})
                return web.Response(status=500, text=body)
            return web.json_response({"voices": ["voice-a"]})

        async with speech_server(catalog_handler=catalog) as (url, speech, refreshes):
            factory = await configured(monkeypatch, url)
            async with gateway_client(factory, tmp_path) as (service, client):
                with clock.stopped():
                    now += 61
                    capabilities, health, metrics = await health_and_metrics(service)
                    assert capabilities["tts_default_voice"] == "voice-a"
                    assert [v["id"] for v in capabilities["tts_voices"]] == [
                        "voice-a",
                        "voice-b",
                    ]
                    assert body not in health and body not in metrics
                    now += 61
                    capabilities, health, metrics = await health_and_metrics(service)
                    assert capabilities["tts_default_voice"] == "voice-a"
                    assert [v["id"] for v in capabilities["tts_voices"]] == ["voice-a"]
                    turn_id = str(uuid7())
                    await client.open_turn(
                        TurnOpen(turn_id, "satellite-a", "tts_only", None, None)
                    )
                    with pytest.raises(ProtocolError, match="^unknown_tts_voice$"):
                        async for item in client.tts_stream(
                            turn_id, parts("One."), voice="voice-b"
                        ):
                            pytest.fail(f"removed voice produced {item!r}")
                    turn = await client.turn(turn_id)
                    assert not speech
                    assert len(refreshes) == 3
                    assert all(
                        body not in output
                        for output in (json.dumps(turn), health, metrics, caplog.text)
                    )

    asyncio.run(run())


@pytest.mark.parametrize("names", [["voice-b"], []], ids=["no-default", "empty"])
@pytest.mark.parametrize("initial", [True, False], ids=["startup", "runtime"])
def test_chatterbox_starts_or_refreshes_without_default_and_recovers(
    monkeypatch, tmp_path, caplog, names, initial
):
    monkeypatch.setenv("OPENAI_TTS_VOICES", "voice-a,voice-b")
    removal_fetch = 1 if initial else 2

    async def run():
        now = 100.0
        monkeypatch.setattr(openai_tts, "monotonic", lambda: now)
        clock = LoopClock(monkeypatch)

        async def catalog(request, count):
            return web.json_response(
                {"voices": names if count == removal_fetch else ["voice-a", "voice-b"]}
            )

        async with speech_server(catalog_handler=catalog) as (url, speech, refreshes):
            factory = await configured(monkeypatch, url)
            async with gateway_client(factory, tmp_path) as (_, client):
                with clock.stopped():
                    if not initial:
                        now += 61
                    health = await client.health_capabilities()
                    assert health.healthy
                    assert [voice.id for voice in health.tts_voices] == names
                    assert health.tts_default_voice is None
                    turn_id = str(uuid7())
                    await client.open_turn(
                        TurnOpen(turn_id, "satellite-a", "tts_only", None, None)
                    )
                    for voice in (None, "voice-a"):
                        with pytest.raises(ProtocolError, match="^unknown_tts_voice$"):
                            async for item in client.tts_stream(
                                turn_id, parts("One."), voice=voice
                            ):
                                pytest.fail(f"missing default produced {item!r}")
                    assert not speech
                    if names:
                        items = [
                            item
                            async for item in client.tts_stream(
                                turn_id, parts("One."), voice="voice-b"
                            )
                        ]
                        assert any(isinstance(item, TTSAudio) for item in items)

                    now += 61
                    items = [
                        item async for item in client.tts_stream(turn_id, parts("Two."))
                    ]
                    assert any(isinstance(item, TTSAudio) for item in items)
                    assert speech[-1] == {"input": "Two.", "voice": "voice-a"}
                    health = await client.health_capabilities()
                    assert [voice.id for voice in health.tts_voices] == [
                        "voice-a",
                        "voice-b",
                    ]
                    assert health.tts_default_voice == "voice-a"
                    assert len(refreshes) == (2 if initial else 3)
                    warnings = [
                        row.getMessage()
                        for row in caplog.records
                        if row.name == openai_tts.__name__
                        and row.levelno == logging.WARNING
                    ]
                    if initial:
                        expected_ids = "voice-a" if names else "voice-a,voice-b"
                        assert warnings == [
                            f"openai_tts_startup_voices_missing ids={expected_ids}"
                        ]
                    else:
                        assert warnings == []

    asyncio.run(run())


def test_chatterbox_does_not_post_voice_removed_during_sentence_dns(monkeypatch):
    monkeypatch.setenv("OPENAI_TTS_DEFAULT_VOICE", "voice-a")

    async def run():
        now = 100.0
        resolutions = 0
        clock = LoopClock(monkeypatch)
        monkeypatch.setattr(openai_tts, "monotonic", lambda: now)

        async def resolve(host, port):
            nonlocal now, resolutions
            resolutions += 1
            if resolutions == 3:
                now += 61
                await provider.refresh_voices()
            return ("127.0.0.1",)

        async def catalog(request, count):
            return web.json_response(
                {"voices": ["voice-a", "voice-b"] if count == 1 else ["voice-a"]}
            )

        async def speech(request, count):
            return web.Response(body=wav_bytes(pcm=b"\x01\x00"))

        async with speech_server(speech, catalog_handler=catalog) as (url, posts, gets):
            with clock.stopped():
                provider = await openai_tts.OpenAITTSProvider.load(
                    ".",
                    base_url=f"http://speech.invalid:{URL(url).port}",
                    resolver=resolve,
                )
                gateway = TTSGateway(lambda _: provider, provider="openai_tts")
                items = [
                    item
                    async for item in gateway.stream(
                        str(uuid7()), parts("One. Two."), "voice-b", text_positions=True
                    )
                ]
                assert len(gets) == 2
                assert posts == [{"input": "One.", "voice": "voice-b"}]
                assert [v.id for v in provider.voices] == ["voice-a"]
                assert items[0]["rate"] == 22050
                assert items[1] == b"\x01\x00"
                assert items[2]["text_end"] == 4
                assert items[3]["code"] == "unknown_tts_voice"
                assert len(items) == 4

    asyncio.run(run())


def test_chatterbox_sentence_deadline_covers_dns_and_http_without_reset(monkeypatch):
    monkeypatch.setenv("OPENAI_TTS_DEFAULT_VOICE", "voice-a")
    monkeypatch.setenv("OPENAI_TTS_TIMEOUT", "15")

    async def run():
        elapsed = 0.0
        resolutions = 0
        clock = LoopClock(monkeypatch)
        monkeypatch.setattr(
            asyncio.get_running_loop(), "time", lambda: clock.time() + elapsed
        )

        async def resolve(host, port):
            nonlocal elapsed, resolutions
            resolutions += 1
            if resolutions == 3:
                elapsed += 8
            return ("127.0.0.1",)

        async def speech(request, count):
            nonlocal elapsed
            elapsed += 11 if count == 1 else 8
            return web.Response(body=wav_bytes(pcm=b"\x01\x00"))

        async with speech_server(speech) as (url, requests, _):
            with clock.stopped():
                provider = await openai_tts.OpenAITTSProvider.load(
                    ".",
                    base_url=f"http://speech.invalid:{URL(url).port}",
                    resolver=resolve,
                )
                gateway = TTSGateway(lambda _: provider, provider="openai_tts")
                items = [
                    item
                    async for item in gateway.stream(
                        str(uuid7()), parts("One. Two."), "voice-a", text_positions=True
                    )
                ]
                assert resolutions == 3
                assert [r["input"] for r in requests] == ["One.", "Two."]
                assert items[0]["rate"] == 22050
                assert items[1] == b"\x01\x00"
                assert items[2]["text_end"] == 4
                assert items[3]["code"] == "tts_failed"
                assert len(items) == 4

    asyncio.run(run())
