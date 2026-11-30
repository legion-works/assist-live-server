import asyncio
from contextlib import asynccontextmanager

import pytest

from tests.loop_clock import LoopClock


@asynccontextmanager
async def tts_socket(store, turn_id, provider):
    from aiohttp import ClientSession
    from aiohttp.test_utils import TestServer
    from assist_live_client import AssistLiveClient, TurnOpen
    from assist_live_client.protocol import encode_control
    from assist_live_server.app import create_app
    from assist_live_server.auth import Registry

    registry = Registry()
    registry.bind("satellite-a", "satellite-a", b"synthetic-device-key")
    registry.add_token("test-token", ["satellite-a"])
    async with (
        TestServer(create_app(registry, store, tts_provider=provider)) as server,
        ClientSession() as session,
        AssistLiveClient(
            str(server.make_url("/")), "test-token", session=session
        ) as client,
    ):
        await client.open_turn(TurnOpen(turn_id, "satellite-a", "tts_only", None, None))
        async with session.ws_connect(
            server.make_url("/v1/audio"), headers={"Authorization": "Bearer test-token"}
        ) as ws:
            await ws.send_json(
                encode_control("negotiate", turn_id, mode="tts", capabilities=["tts"])
            )
            assert (await ws.receive_json())["type"] == "negotiated"
            yield ws


async def tts_terminal(ws):
    from aiohttp import WSMsgType

    while True:
        message = await ws.receive()
        if message.type == WSMsgType.TEXT:
            control = message.json()
            if control["type"] in {"end", "error"}:
                return message.type, control["type"], control.get("code")
        elif message.type != WSMsgType.BINARY:
            return message.type, message.data, message.extra


@pytest.mark.parametrize("characters", [16_384, 16_385])
def test_tts_character_limit_returns_explicit_terminal_frame(
    store, turn_id, characters
):
    from aiohttp import WSMsgType
    from assist_live_client import TTSAudio, TTSFormat, TTSSentenceEnd
    from assist_live_client.protocol import encode_control

    sentence = "é" * 2_046 + ". "
    parts = [sentence] * 8 + (["x"] if characters == 16_385 else [])
    received = []

    class Provider:
        async def stream(self, text, voice):
            yield TTSFormat("pcm_s16le", 16000, 1, 2)
            received.extend([part async for part in text])
            yield TTSAudio(b"\x01\0")
            yield TTSSentenceEnd(0)

    async def run():
        async with tts_socket(store, turn_id, Provider()) as ws:
            for part in parts:
                await ws.send_json(encode_control("text", turn_id, text=part))
            await ws.send_json(encode_control("end", turn_id))
            terminal = await tts_terminal(ws)
            if characters == 16_384:
                assert terminal == (WSMsgType.TEXT, "end", None)
                assert received == parts
            else:
                assert terminal == (WSMsgType.CLOSE, 1008, "TTS text limit exceeded")

    asyncio.run(asyncio.wait_for(run(), 10))


@pytest.mark.parametrize("drain_one", [False, True], ids=["17-queued", "drained-to-16"])
def test_tts_enqueue_deadline_at_queue_boundary(store, turn_id, monkeypatch, drain_one):
    from aiohttp import WSMsgType
    from assist_live_client import TTSAudio, TTSFormat, TTSSentenceEnd
    from assist_live_client.protocol import encode_control
    from assist_live_server import app

    monkeypatch.setattr(app, "TEXT_IDLE_TIMEOUT", 4.0)

    async def run():
        loop = asyncio.get_running_loop()
        clock = LoopClock(monkeypatch)
        elapsed = 0.0
        monkeypatch.setattr(loop, "time", lambda: clock.time() + elapsed)
        full, empty_seen, take_one, drained, resume = (
            asyncio.Event() for _ in range(5)
        )
        parts = [f"Part {index}. " for index in range(17)]
        consumed = []
        receive = app.AudioWebSocket.receive

        async def observe_receive(ws, *args, **kwargs):
            message = await receive(ws, *args, **kwargs)
            if message.type == WSMsgType.TEXT:
                text = message.json().get("text")
                if text == parts[-1]:
                    full.set()
                elif text == "":
                    empty_seen.set()
            return message

        monkeypatch.setattr(app.AudioWebSocket, "receive", observe_receive)

        class Provider:
            async def stream(self, text, voice):
                yield TTSFormat("pcm_s16le", 16000, 1, 2)
                if drain_one:
                    await take_one.wait()
                    consumed.append(await anext(text))
                    drained.set()
                await resume.wait()
                consumed.extend(
                    [await anext(text) for _ in range(len(parts) - len(consumed))]
                )
                yield TTSAudio(b"\x01\0")
                yield TTSSentenceEnd(0)

        async def advance(seconds):
            nonlocal elapsed
            elapsed += seconds
            ready = asyncio.Event()
            loop.call_at(loop.time(), ready.set)
            await ready.wait()

        with clock.stopped():
            async with tts_socket(store, turn_id, Provider()) as ws:
                for part in parts:
                    await ws.send_json(encode_control("text", turn_id, text=part))
                await full.wait()
                if drain_one:
                    take_one.set()
                    await drained.wait()
                await advance(3.0)
                await ws.send_json(encode_control("text", turn_id, text=""))
                await empty_seen.wait()
                await advance(1.5)
                resume.set()
                terminal = await tts_terminal(ws)
                if drain_one:
                    assert terminal == (WSMsgType.TEXT, "end", None)
                    assert consumed == parts
                else:
                    assert terminal == (WSMsgType.CLOSE, 1008, "audio timeout")

    asyncio.run(asyncio.wait_for(run(), 15))


@pytest.mark.parametrize("mode", ["stuck", "progressing", "peer_close"])
def test_tts_post_end_output_deadline(store, turn_id, monkeypatch, mode):
    from aiohttp import ClientSession, WSMsgType
    from aiohttp.test_utils import TestServer
    from assist_live_client import (
        AssistLiveClient,
        TTSAudio,
        TTSFormat,
        TTSSentenceEnd,
        TurnOpen,
    )
    from assist_live_client.protocol import encode_control
    from assist_live_server import app
    from assist_live_server.auth import Registry

    monkeypatch.setattr(app, "TURN_TIMEOUT", 0.4)

    async def run():
        loop = asyncio.get_running_loop()
        clock = LoopClock(monkeypatch)
        elapsed = 0.0
        monkeypatch.setattr(loop, "time", lambda: clock.time() + elapsed)
        waiting = asyncio.Event()
        proceed = asyncio.Event()
        stopped = asyncio.Event()

        class Provider:
            async def stream(self, text, voice):
                yield TTSFormat("pcm_s16le", 16000, 1, 2)
                assert [part async for part in text] == ["One."]
                try:
                    for item in (
                        TTSAudio(b"\x01\0"),
                        TTSSentenceEnd(0),
                        TTSAudio(b"\x02\0"),
                        TTSSentenceEnd(1),
                    ):
                        waiting.set()
                        await proceed.wait()
                        proceed.clear()
                        yield item
                finally:
                    stopped.set()

        registry = Registry()
        registry.bind("satellite-a", "satellite-a", b"test-device-secret")
        registry.add_token("test-token", ["satellite-a"])
        async with (
            TestServer(
                app.create_app(registry, store, tts_provider=Provider())
            ) as server,
            ClientSession() as session,
            AssistLiveClient(
                str(server.make_url("/")), "test-token", session=session
            ) as client,
        ):
            await client.open_turn(
                TurnOpen(turn_id, "satellite-a", "tts_only", None, None)
            )
            async with session.ws_connect(
                server.make_url("/v1/audio"),
                headers={"Authorization": "Bearer test-token"},
            ) as ws:
                await ws.send_json(
                    encode_control(
                        "negotiate", turn_id, mode="tts", capabilities=["tts"]
                    )
                )
                assert (await ws.receive_json())["type"] == "negotiated"
                await ws.send_json(encode_control("text", turn_id, text="One."))
                await ws.send_json(encode_control("end", turn_id))

                async def next_frame():
                    while True:
                        message = await ws.receive(timeout=2)
                        if (
                            message.type != WSMsgType.TEXT
                            or message.json()["type"] != "heartbeat"
                        ):
                            return message

                async def advance(seconds):
                    nonlocal elapsed
                    await waiting.wait()
                    waiting.clear()
                    elapsed += seconds
                    # Let timers run before the provider sends its next frame.
                    ready = asyncio.Event()
                    loop.call_at(loop.time(), ready.set)
                    await ready.wait()
                    proceed.set()

                assert (await next_frame()).json()["type"] == "format"
                with clock.stopped():
                    if mode == "peer_close":
                        await waiting.wait()
                        await ws.close()
                        await asyncio.wait_for(stopped.wait(), 2)
                    elif mode == "stuck":
                        await advance(0.5)
                        closed = await next_frame()
                        assert (closed.type, closed.data, closed.extra) == (
                            WSMsgType.CLOSE,
                            1008,
                            "audio timeout",
                        )
                    else:
                        for sentence in range(2):
                            await advance(0.25)
                            assert (await next_frame()).type == WSMsgType.BINARY
                            await advance(0.25)
                            marker = await next_frame()
                            assert marker.type == WSMsgType.TEXT
                            assert marker.json()["sentence"] == sentence
                        assert (await next_frame()).json()["type"] == "end"

    asyncio.run(run())


@pytest.mark.parametrize(
    "mode",
    [
        "enqueue_timeout",
        "end_timeout",
        "progress",
        "staggered",
        "close",
        "empty_close",
        "text_limit",
    ],
)
def test_tts_full_text_queue(store, turn_id, monkeypatch, mode):
    from aiohttp import ClientSession, ClientWSTimeout, WSMsgType, web
    from aiohttp.test_utils import TestServer
    from assist_live_client import (
        AssistLiveClient,
        TTSAudio,
        TTSFormat,
        TTSSentenceEnd,
        TurnOpen,
    )
    from assist_live_client.protocol import encode_control
    from assist_live_server import app
    from assist_live_server.auth import Registry

    from tests import loop_clock

    monkeypatch.setattr(app, "TEXT_IDLE_TIMEOUT", 4.0)
    monkeypatch.setattr(app, "TURN_TIMEOUT", 2.0)
    monkeypatch.setattr(loop_clock, "STOP_LIMIT", 3.0)

    async def run():
        loop = asyncio.get_running_loop()
        clock = LoopClock(monkeypatch)
        elapsed = 0.0
        monkeypatch.setattr(loop, "time", lambda: clock.time() + elapsed)
        started, full, end_seen, later_seen, resume, drained, finish, stopped = (
            asyncio.Event() for _ in range(8)
        )
        parts = [f"{index}. " for index in range(19)]
        if mode in {"progress", "text_limit"}:
            count = 4096 if mode == "progress" else 4095
            parts = [f"é{index:03x}" for index in range(count)]
        receive = web.WebSocketResponse.receive

        async def observe_receive(ws, *args, **kwargs):
            message = await receive(ws, *args, **kwargs)
            if message.type == WSMsgType.TEXT:
                control = message.json()
                if control.get("text") == parts[16]:
                    full.set()
                elif control.get("text") == "Later. ":
                    later_seen.set()
                elif control["type"] == "end":
                    end_seen.set()
            return message

        monkeypatch.setattr(web.WebSocketResponse, "receive", observe_receive)

        class Provider:
            async def stream(self, text, voice):
                try:
                    yield TTSFormat("pcm_s16le", 16000, 1, 2)
                    if mode == "empty_close":
                        started.set()
                        await anext(text)
                        pytest.fail("empty backlog yielded text")
                    if mode != "progress":
                        assert await anext(text) == "One."
                    started.set()
                    if mode == "staggered":
                        for sentence, part in enumerate(parts[:3]):
                            await resume.wait()
                            resume.clear()
                            assert await anext(text) == part
                            yield TTSAudio(b"\x01\0")
                            yield TTSSentenceEnd(sentence)
                        assert [part async for part in text] == parts[3:]
                        return
                    await resume.wait()
                    yield TTSAudio(b"\x01\0")
                    yield TTSSentenceEnd(0)
                    assert [part async for part in text] == parts
                    drained.set()
                    await finish.wait()
                    yield TTSAudio(b"\x02\0")
                    yield TTSSentenceEnd(1)
                finally:
                    stopped.set()

        registry = Registry()
        registry.bind("satellite-a", "satellite-a", b"test-device-secret")
        registry.add_token("test-token", ["satellite-a"])
        async with (
            TestServer(
                app.create_app(registry, store, tts_provider=Provider())
            ) as server,
            ClientSession() as session,
            AssistLiveClient(
                str(server.make_url("/")), "test-token", session=session
            ) as client,
        ):
            await client.open_turn(
                TurnOpen(turn_id, "satellite-a", "tts_only", None, None)
            )
            async with session.ws_connect(
                server.make_url("/v1/audio"),
                headers={"Authorization": "Bearer test-token"},
                timeout=ClientWSTimeout(ws_close=1),
            ) as ws:

                async def next_frame():
                    async with asyncio.timeout(1):
                        while True:
                            message = await ws.receive()
                            if (
                                message.type != WSMsgType.TEXT
                                or message.json()["type"] != "heartbeat"
                            ):
                                return message

                async def text(part):
                    await ws.send_json(encode_control("text", turn_id, text=part))

                async def wait_for_event(event):
                    try:
                        async with asyncio.timeout(1):
                            await event.wait()
                    except TimeoutError:
                        await session.close()
                        raise

                async def advance(seconds):
                    nonlocal elapsed
                    elapsed += seconds
                    ready = asyncio.Event()
                    loop.call_at(loop.time(), ready.set)
                    await ready.wait()

                await ws.send_json(
                    encode_control(
                        "negotiate", turn_id, mode="tts", capabilities=["tts"]
                    )
                )
                assert (await next_frame()).json()["type"] == "negotiated"
                assert (await next_frame()).json()["type"] == "format"
                with clock.stopped():
                    if mode == "empty_close":
                        await wait_for_event(started)
                        await advance(0.25)
                        assert (await ws.receive_json(timeout=1))["type"] == "heartbeat"
                        await asyncio.wait_for(ws.close(), 0.5)
                        await wait_for_event(stopped)
                        return
                    if mode != "progress":
                        await text("One.")
                    await asyncio.wait_for(started.wait(), 1)
                    if mode == "progress":
                        await text("")
                    for part in parts:
                        await text(part)
                    if mode == "text_limit":
                        await text("x")
                    if mode in {"end_timeout", "progress", "staggered"}:
                        await ws.send_json(encode_control("end", turn_id))
                        await wait_for_event(end_seen)
                    await asyncio.wait_for(full.wait(), 1)

                    if mode == "close":
                        await asyncio.wait_for(ws.close(), 0.5)
                        await asyncio.wait_for(stopped.wait(), 1)
                    elif mode == "text_limit":
                        closed = await next_frame()
                        assert (closed.type, closed.data, closed.extra) == (
                            WSMsgType.CLOSE,
                            1008,
                            "TTS text limit exceeded",
                        )
                    elif mode == "staggered":
                        for sentence in range(3):
                            await advance(1.5)
                            resume.set()
                            assert (await next_frame()).type == WSMsgType.BINARY
                            marker = (await next_frame()).json()
                            assert (marker["type"], marker["sentence"]) == (
                                "sentence_end",
                                sentence,
                            )
                        assert (await next_frame()).json()["type"] == "end"
                    elif mode == "progress":
                        await advance(1.5)
                        resume.set()
                        assert (await next_frame()).type == WSMsgType.BINARY
                        assert (await next_frame()).json()["type"] == "sentence_end"
                        await asyncio.wait_for(drained.wait(), 1)
                        await advance(1.5)
                        finish.set()
                        assert (await next_frame()).type == WSMsgType.BINARY
                        assert (await next_frame()).json()["type"] == "sentence_end"
                        assert (await next_frame()).json()["type"] == "end"
                    else:
                        if mode == "enqueue_timeout":
                            await advance(3)
                            await text("Later. ")
                            await wait_for_event(later_seen)
                        await advance(1.5 if mode == "enqueue_timeout" else 2.5)
                        closed = await next_frame()
                        assert (closed.type, closed.data, closed.extra) == (
                            WSMsgType.CLOSE,
                            1008,
                            "audio timeout",
                        )

    asyncio.run(run())


@pytest.mark.parametrize("enabled", [False, True])
@pytest.mark.parametrize("covering", [False, True])
def test_gateway_positions_are_opt_in_and_cover_all_input(turn_id, enabled, covering):
    from assist_live_client import TTSAudio, TTSFormat, TTSSentenceEnd
    from assist_live_server.tts_gateway import TTSGateway

    class Provider:
        async def stream(self, text, voice):
            assert "".join([part async for part in text]) == "\U0001f642. Tail  "
            yield TTSFormat("pcm_s16le", 16000, 1, 2)
            yield TTSAudio(b"\x01\0")
            yield TTSSentenceEnd(0, 2)
            yield TTSAudio(b"\x02\0")
            if not covering:
                yield TTSSentenceEnd(1, 9)

    async def run():
        async def text():
            for character in "\U0001f642. Tail  ":
                yield character

        replies = [
            item
            async for item in TTSGateway(lambda _: Provider()).stream(
                turn_id, text(), "voice", text_positions=enabled
            )
        ]
        markers = [
            item
            for item in replies
            if isinstance(item, dict) and item["type"] == "sentence_end"
        ]
        assert [m.get("text_end") for m in markers] == (
            [2, 9] if enabled else [None, None]
        )
        if not enabled:
            assert all(
                set(m) == {"type", "version", "turn_id", "sentence"} for m in markers
            )

    asyncio.run(run())


@pytest.mark.parametrize("method", ["tts", "tts_stream"])
@pytest.mark.parametrize("text_positions", [False, True])
@pytest.mark.parametrize(
    "positions,reject",
    [
        ([-1], True),
        ([True], True),
        ([False], True),
        ([1.5], True),
        ([1.0], True),
        (["2"], True),
        ([None], True),
        ([5], True),
        ([3, 2], True),
        ([0, 0, 2, 4], False),
    ],
)
def test_client_refuses_invalid_sentence_positions(
    tmp_path, turn_id, method, positions, reject, text_positions
):
    import json

    from aiohttp import ClientSession, UnixConnector, web
    from assist_live_client import AssistLiveClient
    from assist_live_client.protocol import ProtocolError, encode_control

    async def run():
        async def peer(request):
            ws = web.WebSocketResponse()
            await ws.prepare(request)
            negotiation = await ws.receive_json()
            assert negotiation.get("text_positions", False) is text_positions
            await ws.send_json(
                encode_control("negotiated", turn_id, capabilities=["tts"])
            )
            async for message in ws:
                if message.json()["type"] == "end":
                    break
            await ws.send_json(
                encode_control(
                    "format",
                    turn_id,
                    codec="pcm_s16le",
                    rate=16000,
                    channels=1,
                    width=2,
                )
            )
            for index, position in enumerate(positions):
                await ws.send_str(
                    json.dumps(
                        {
                            "type": "sentence_end",
                            "version": 1,
                            "turn_id": turn_id,
                            "sentence": index,
                            "text_end": position,
                        }
                    )
                )
            await ws.send_json(encode_control("end", turn_id))
            await ws.close()
            return ws

        app = web.Application()
        app.router.add_get("/v1/audio", peer)
        runner = web.AppRunner(app, access_log=None)
        await runner.setup()
        path = tmp_path / "positions.sock"
        await web.UnixSite(runner, path).start()
        try:
            async with ClientSession(connector=UnixConnector(path=path)) as session:
                client = AssistLiveClient(
                    "http://service.invalid", "synthetic-token", session=session
                )

                async def text():
                    yield "\U0001f642. x"

                stream = getattr(client, method)(
                    turn_id, text(), "voice", text_positions=text_positions
                )
                if reject and text_positions:
                    with pytest.raises(ProtocolError):
                        [item async for item in stream]
                else:
                    from assist_live_client import TTSSentenceEnd

                    items = [item async for item in stream]
                    if method == "tts_stream":
                        assert [
                            i.text_end for i in items if isinstance(i, TTSSentenceEnd)
                        ] == (positions if text_positions else [None] * len(positions))
        finally:
            await runner.cleanup()

    asyncio.run(run())


def test_cloud_gateway_refuses_before_provider_or_text():
    from assist_live_server.tts_gateway import TTSGateway

    def forbidden(_):
        raise AssertionError("cloud factory reached")

    async def text():
        raise AssertionError("text consumed before refusal")
        yield ""

    async def run():
        gateway = TTSGateway(
            forbidden, provider="elevenlabs", destination="cloud", local_only=True
        )
        replies = [
            r
            async for r in gateway.stream(
                "01900000-0000-7000-8000-000000000001", text(), "voice"
            )
        ]
        assert [r["type"] for r in replies] == ["error"]
        assert replies[0]["code"] == "tts_failed"

    asyncio.run(run())


@pytest.mark.parametrize(
    "response", ["aligned", "unaligned", "silent", "empty", "whitespace"]
)
@pytest.mark.parametrize("text_positions", [False, True])
@pytest.mark.parametrize("voice", [None, "", "test-voice"])
def test_configured_cloud_tts_factory_keeps_wire_contract(
    monkeypatch, tmp_path, turn_id, store, replay_store, response, text_positions, voice
):
    import base64

    from aiohttp import ClientSession, UnixConnector, web
    from assist_live_client import (
        AssistLiveClient,
        TTSAudio,
        TTSFormat,
        TTSSentenceEnd,
        TurnOpen,
    )
    from assist_live_server.app import create_app
    from assist_live_server.auth import Registry
    from assist_live_server.config import ProviderFactory, ServerConfig
    from assist_live_server.providers.elevenlabs import ElevenLabsProvider

    sent = []
    original = ElevenLabsProvider.__init__

    async def run():
        async def handler(request):
            ws = web.WebSocketResponse()
            await ws.prepare(request)
            async for message in ws:
                value = message.json()
                sent.append(value)
                if value.get("text") == "Test. " and response != "silent":
                    payload = {"audio": base64.b64encode(b"\x01\x00").decode()}
                    if response == "aligned":
                        payload["alignment"] = {
                            "chars": list("Test. "),
                            "charStartTimesMs": list(range(6)),
                            "charDurationsMs": [1] * 6,
                        }
                    await ws.send_json(payload)
                if value == {"text": ""}:
                    await ws.send_json({"isFinal": True})
                    await ws.close()
            return ws

        fake = web.Application()
        fake.router.add_get("/v1/text-to-speech/test-voice/stream-input", handler)
        cloud = web.AppRunner(fake, access_log=None)
        await cloud.setup()
        site = web.TCPSite(cloud, "127.0.0.1", 0)
        await site.start()
        port = site._server.sockets[0].getsockname()[1]

        def construct(self, key, **kwargs):
            original(self, key, endpoint=f"http://127.0.0.1:{port}", **kwargs)

        monkeypatch.setattr(ElevenLabsProvider, "__init__", construct)
        monkeypatch.setenv("ELEVENLABS_API_KEY", "synthetic-key")
        monkeypatch.setenv("ELEVENLABS_VOICE_ID", "test-voice")
        monkeypatch.setenv("ELEVENLABS_VOICE_NAME", "Test voice")
        monkeypatch.setenv("ELEVENLABS_VOICE_LANGUAGE", "en-US")
        config = await ServerConfig.load(
            stt_provider=None, tts_provider="elevenlabs", local_only=False
        )
        providers = await ProviderFactory.load(config)
        registry = Registry(replay_store=replay_store)
        registry.bind("satellite-a", "satellite-a", b"synthetic-device-key")
        registry.add_token("synthetic-token", ["satellite-a"])
        runner = web.AppRunner(
            create_app(registry, store, providers=providers), access_log=None
        )
        await runner.setup()
        path = tmp_path / "tts.sock"
        await web.UnixSite(runner, path).start()
        try:
            async with ClientSession(connector=UnixConnector(path=path)) as session:
                client = AssistLiveClient(
                    "http://service.invalid", "synthetic-token", session=session
                )
                health = await client.health_capabilities()
                assert [(v.id, v.name, v.language) for v in health.tts_voices] == [
                    ("test-voice", "Test voice", "en-US")
                ]
                assert health.tts_default_voice == "test-voice"
                await client.open_turn(
                    TurnOpen(turn_id, "satellite-a", "tts_only", None, None)
                )

                async def text():
                    yield {"empty": "", "whitespace": " \n "}.get(response, "Test. ")

                stream = client.tts_stream(
                    turn_id, text(), voice, text_positions=text_positions
                )
                if response == "silent":
                    from assist_live_client.protocol import ProtocolError

                    with pytest.raises(ProtocolError):
                        [item async for item in stream]
                    return
                if response in {"empty", "whitespace"}:
                    assert [item async for item in stream] == [
                        TTSFormat("pcm_s16le", 16000, 1, 2)
                    ]
                    assert not any(
                        row["event"]["stage"] == "tts_failed" for row in store.rows
                    )
                    return
                assert [item async for item in stream] == [
                    TTSFormat("pcm_s16le", 16000, 1, 2),
                    TTSAudio(b"\x01\x00"),
                    TTSSentenceEnd(
                        0,
                        (5 if response == "aligned" else 6) if text_positions else None,
                    ),
                ]
                status = await client.health_capabilities()
                assert status.tts and not status.stt and status.healthy
                assert status.text_positions
                assert sent == [
                    {"text": " ", "generation_config": {"chunk_length_schedule": [50]}},
                    {"text": "Test. "},
                    {"text": " ", "flush": True},
                    {"text": ""},
                ]
                events = [row["event"] for row in store.rows]
                assert [e["stage"] for e in events] == [
                    "tts_text_received",
                    "tts_first_byte",
                    "tts_sentence",
                    "tts_last_byte",
                ]
                metadata = [e["data"] for e in events if e["data"].get("part") == "tts"]
                assert len(metadata) == 2
                assert all(data["destination"] == "cloud" for data in metadata)
        finally:
            await runner.cleanup()
            await cloud.cleanup()

    asyncio.run(asyncio.wait_for(run(), 10))


@pytest.mark.parametrize("marked", [False, True])
def test_gateway_covers_only_audio_after_the_last_provider_marker(turn_id, marked):
    from assist_live_client import TTSAudio, TTSFormat, TTSSentenceEnd
    from assist_live_server.tts_gateway import TTSGateway

    class Provider:
        async def stream(self, text, voice):
            assert [part async for part in text] == ["First. Tail"]
            yield TTSFormat("pcm_s16le", 16000, 1, 2)
            yield TTSAudio(b"\x01\x00")
            yield TTSSentenceEnd(0)
            yield TTSAudio(b"\x02\x00")
            if marked:
                yield TTSSentenceEnd(1)

    async def run():
        async def text():
            yield "First. Tail"

        gateway = TTSGateway(lambda _: Provider())
        replies = [item async for item in gateway.stream(turn_id, text(), "voice")]
        assert [r["type"] if isinstance(r, dict) else "audio" for r in replies] == [
            "format",
            "audio",
            "sentence_end",
            "audio",
            "sentence_end",
        ]
        assert [
            r["sentence"]
            for r in replies
            if isinstance(r, dict) and r["type"] == "sentence_end"
        ] == [0, 1]

    asyncio.run(run())


@pytest.mark.parametrize("method", ["tts", "tts_stream"])
@pytest.mark.parametrize(
    "part",
    ["x" * 16384, '"\x01' * 8192, "\U0001f642" * 16384],
    ids=["ascii", "escaped", "four-byte"],
)
def test_client_splits_text_to_actual_wire_bound(tmp_path, turn_id, method, part):
    from aiohttp import ClientSession, UnixConnector, web
    from assist_live_client import AssistLiveClient, TTSFormat
    from assist_live_client.protocol import MAX_CONTROL, decode_control, encode_control

    async def run():
        received = []
        sizes = []

        async def peer(request):
            ws = web.WebSocketResponse()
            await ws.prepare(request)
            await ws.receive_json()
            await ws.send_json(
                encode_control("negotiated", turn_id, capabilities=["tts"])
            )
            async for message in ws:
                value = decode_control(message.data, turn_id)
                sizes.append(len(message.data.encode("utf-8")))
                if value["type"] == "end":
                    break
                assert value["type"] == "text"
                received.append(value["text"])
            await ws.send_json(
                encode_control(
                    "format",
                    turn_id,
                    codec="pcm_s16le",
                    rate=16000,
                    channels=1,
                    width=2,
                )
            )
            await ws.send_json(encode_control("end", turn_id))
            await ws.close()
            return ws

        app = web.Application()
        app.router.add_get("/v1/audio", peer)
        runner = web.AppRunner(app, access_log=None)
        await runner.setup()
        path = tmp_path / "text-bound.sock"
        await web.UnixSite(runner, path).start()
        try:
            async with ClientSession(connector=UnixConnector(path=path)) as session:
                client = AssistLiveClient(
                    "http://service.invalid", "synthetic-token", session=session
                )

                async def text():
                    yield part
                    yield " unchanged tail"

                items = [
                    item
                    async for item in getattr(client, method)(turn_id, text(), "voice")
                ]
                assert items == (
                    [] if method == "tts" else [TTSFormat("pcm_s16le", 16000, 1, 2)]
                )
            assert "".join(received) == part + " unchanged tail"
            assert len(received) > 2
            assert max(sizes) <= MAX_CONTROL
        finally:
            await runner.cleanup()

    asyncio.run(asyncio.wait_for(run(), 3))


@pytest.mark.parametrize(
    "failure", [None, "missing_end", "wrong_index", "missing_format"]
)
def test_legacy_backend_declares_native_format_and_finishes_sentences(
    tmp_path, turn_id, store, replay_store, failure
):
    from aiohttp import ClientSession, UnixConnector, web
    from assist_live_client import (
        AssistLiveClient,
        TTSAudio,
        TTSFormat,
        TTSSentenceEnd,
        TurnOpen,
    )
    from assist_live_client.protocol import ProtocolError, encode_control
    from assist_live_server.app import create_app
    from assist_live_server.auth import Registry
    from assist_live_server.tts_gateway import TTSGateway

    class Backend:
        audio_format = (
            TTSFormat("pcm_s16le", 22050, 1, 2) if failure != "missing_format" else None
        )

        async def tts(self, turn, text, voice):
            assert [chunk async for chunk in text] == ["First. Second."]
            yield b"\x01\x00"
            if failure != "missing_end":
                yield encode_control(
                    "sentence_end", turn, sentence=1 if failure == "wrong_index" else 0
                )
            if failure is None:
                yield b"\x02\x00"
                yield encode_control("sentence_end", turn, sentence=1)

    async def run():
        async def text():
            yield "First. Second."

        if failure is not None:
            gateway = TTSGateway(backend=Backend(), provider="legacy")
            replies = [
                item async for item in gateway.stream(turn_id, text(), "test-voice")
            ]
            assert isinstance(replies[-1], dict)
            assert replies[-1].get("code") == "tts_failed"
        registry = Registry(replay_store=replay_store)
        registry.bind("satellite-a", "satellite-a", b"synthetic-key")
        registry.add_token("test-token", ["satellite-a"])
        runner = web.AppRunner(create_app(registry, store, Backend()), access_log=None)
        await runner.setup()
        path = tmp_path / "legacy-tts.sock"
        await web.UnixSite(runner, path).start()
        try:
            async with ClientSession(connector=UnixConnector(path=path)) as session:
                client = AssistLiveClient(
                    "http://service.invalid", "test-token", session=session
                )
                await client.open_turn(
                    TurnOpen(turn_id, "satellite-a", "tts_only", None, None)
                )

                assert not (await client.health_capabilities()).text_positions
                stream = client.tts_stream(
                    turn_id, text(), "test-voice", text_positions=True
                )
                if failure is None:
                    assert [item async for item in stream] == [
                        TTSFormat("pcm_s16le", 22050, 1, 2),
                        TTSAudio(b"\x01\x00"),
                        TTSSentenceEnd(0),
                        TTSAudio(b"\x02\x00"),
                        TTSSentenceEnd(1),
                    ]
                else:
                    with pytest.raises(ProtocolError):
                        [item async for item in stream]
        finally:
            await runner.cleanup()

    asyncio.run(asyncio.wait_for(run(), 5))


def test_typed_items_and_legacy_bytes(service, turn_id):
    async def run():
        from assist_live_client import TTSAudio, TTSFormat, TTSSentenceEnd, TurnOpen

        async def text():
            yield "test text"

        async with service() as (client, state):
            await client.open_turn(
                TurnOpen(turn_id, "satellite-a", "tts_only", None, None)
            )
            items = [
                item async for item in client.tts_stream(turn_id, text(), "test-voice")
            ]
            assert items == [
                TTSFormat("pcm_s16le", 16000, 1, 2),
                TTSAudio(b"\x01\x00"),
                TTSSentenceEnd(0),
            ]
            assert [
                chunk async for chunk in client.tts(turn_id, text(), "test-voice")
            ] == [b"\x01\x00"]

    asyncio.run(run())


def test_legacy_bytes_refuse_native_piper_before_audio(monkeypatch):
    from assist_live_client import AssistLiveClient
    from assist_live_client.protocol import ProtocolError

    async def wire(self, *args):
        yield {
            "type": "format",
            "codec": "pcm_s16le",
            "rate": 22050,
            "channels": 1,
            "width": 2,
        }
        yield b"\x01\x00"
        yield {"type": "sentence_end", "sentence": 0}

    monkeypatch.setattr(AssistLiveClient, "_audio", wire)

    async def text():
        yield "Test. "

    async def run():
        async with AssistLiveClient("http://service.invalid", "test-token") as client:
            with pytest.raises(
                ProtocolError, match="audio format needs the typed TTS stream"
            ):
                await anext(client.tts("unused", text(), "test-voice"))
            assert [
                item async for item in client.tts_stream("unused", text(), "test-voice")
            ]

    asyncio.run(run())


def test_native_format_schema_and_codec(turn_id):
    import json
    from pathlib import Path

    from assist_live_client.protocol import decode_control
    from jsonschema import Draft202012Validator

    schema = json.loads(
        (
            Path(__file__).resolve().parents[2] / "protocol/control.schema.json"
        ).read_text()
    )
    value = {
        "type": "format",
        "version": 1,
        "turn_id": turn_id,
        "codec": "pcm_s16le",
        "rate": 22050,
        "channels": 1,
        "width": 2,
    }
    assert not list(Draft202012Validator(schema).iter_errors(value))
    assert decode_control(json.dumps(value)) == value


@pytest.mark.parametrize(
    "failure", ["missing_format", "duplicate_format", "missing_end", "wrong_index"]
)
def test_typed_stream_rejects_incomplete_sentence_contract(monkeypatch, failure):
    from assist_live_client import AssistLiveClient
    from assist_live_client.protocol import ProtocolError

    async def wire(self, *args):
        fmt = {
            "type": "format",
            "codec": "pcm_s16le",
            "rate": 22050,
            "channels": 1,
            "width": 2,
        }
        if failure != "missing_format":
            yield fmt
        if failure == "duplicate_format":
            yield fmt
        yield b"\x01\x00"
        if failure != "missing_end":
            yield {
                "type": "sentence_end",
                "sentence": 1 if failure == "wrong_index" else 0,
            }

    monkeypatch.setattr(AssistLiveClient, "_audio", wire)

    async def text():
        yield "Test. "

    async def run():
        async with AssistLiveClient("http://service.invalid", "test-token") as client:
            with pytest.raises(ProtocolError):
                [
                    item
                    async for item in client.tts_stream("unused", text(), "test-voice")
                ]

    asyncio.run(run())


@pytest.mark.parametrize(
    "provider_id,destination", [("piper", "local"), ("custom-cloud", "cloud")]
)
def test_local_provider_route_streams_before_text_end_and_marks_each_sentence(
    tmp_path, turn_id, store, provider_id, destination
):
    from types import SimpleNamespace

    from aiohttp import ClientSession, UnixConnector, web
    from assist_live_client import (
        AssistLiveClient,
        TTSAudio,
        TTSFormat,
        TTSSentenceEnd,
        TurnOpen,
    )
    from assist_live_server.app import create_app
    from assist_live_server.auth import Registry
    from assist_live_server.providers.piper import PiperProvider

    class Voice:
        config = SimpleNamespace(sample_rate=22050)

        def synthesize(self, text):
            yield SimpleNamespace(audio_int16_bytes=text.encode("utf-16le"))

    async def run():
        registry = Registry()
        registry.bind("satellite-a", "satellite-a", b"test-device-secret")
        registry.add_token("test-token", ["satellite-a"])
        provider = PiperProvider(Voice())
        provider.provider_id = provider_id
        provider.destination = destination
        runner = web.AppRunner(create_app(registry, store, tts_provider=provider))
        await runner.setup()
        path = tmp_path / "tts.sock"
        await web.UnixSite(runner, path).start()
        gate = asyncio.Event()

        async def text():
            yield "First. "
            await gate.wait()
            yield "Tail"

        try:
            async with ClientSession(connector=UnixConnector(path=path)) as session:
                async with AssistLiveClient(
                    "http://service.invalid", "test-token", session=session
                ) as client:
                    await client.open_turn(
                        TurnOpen(turn_id, "satellite-a", "tts_only", None, None)
                    )
                    stream = client.tts_stream(turn_id, text(), "en_US-lessac-medium")
                    assert await anext(stream) == TTSFormat("pcm_s16le", 22050, 1, 2)
                    assert await anext(stream) == TTSAudio("First.".encode("utf-16le"))
                    assert not gate.is_set()
                    assert await anext(stream) == TTSSentenceEnd(0)
                    gate.set()
                    assert [item async for item in stream] == [
                        TTSAudio("Tail".encode("utf-16le")),
                        TTSSentenceEnd(1),
                    ]
                    metadata = [
                        row["event"]["data"]
                        for row in store.rows
                        if row["event"]["stage"]
                        in {"tts_text_received", "tts_first_byte"}
                    ]
                    assert len(metadata) == 2
                    assert all(data["provider"] == provider_id for data in metadata)
        finally:
            await runner.cleanup()

    asyncio.run(asyncio.wait_for(run(), 5))
