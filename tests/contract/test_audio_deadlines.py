import asyncio
import json
import logging
import threading
from types import SimpleNamespace
from uuid import uuid7

import pytest
from aiohttp import WSMsgType, web
from aiohttp._websocket.writer import WebSocketWriter
from assist_live_client.protocol import encode_audio, encode_control
from assist_live_server import app, audio_gateway
from assist_live_server.audio_gateway import AudioGateway
from assist_live_server.providers.parakeet import ParakeetSession
from assist_live_server.store import SQLiteStore
from assist_live_server.turn import detector as detector_module
from assist_live_server.turn.detector import TurnDetector

from tests.contract import test_streaming_stt
from tests.contract.test_streaming_stt import connect, service
from tests.stt_fakes import FirstBlockCommandDetector

# Hang guard only: service startup and cleanup under host load are not timed behavior.
HANG_GUARD = 60


@pytest.mark.parametrize(
    "phase", ["negotiated", "heartbeat", "final", "post_end", "close_drain"]
)
def test_nonreading_audio_peer_releases_connection_and_turn(
    tmp_path, monkeypatch, phase
):
    monkeypatch.setattr(app, "MAX_AUTH_CONNECTIONS", 1)
    monkeypatch.setattr(app, "MESSAGE_DEADLINE", 0.05)
    monkeypatch.setattr(app, "HEARTBEAT_INTERVAL", 0.01)
    monkeypatch.setattr(app, "TURN_TIMEOUT", 0.15 if phase == "post_end" else 60)

    async def run():
        blocked = asyncio.Event()
        finished = asyncio.Event()
        cancelled = asyncio.Event()
        release_close = asyncio.Event()
        closes = []
        original_send = web.WebSocketResponse.send_json
        original_close = web.WebSocketResponse.close
        original_writer_close = WebSocketWriter.close
        blocked_writer = None

        async def writer_close(writer, *args, **kwargs):
            if writer is blocked_writer:
                await release_close.wait()
            return await original_writer_close(writer, *args, **kwargs)

        async def send(ws, value, *args, **kwargs):
            nonlocal blocked_writer
            if value["type"] == ("heartbeat" if phase == "close_drain" else phase):
                if phase == "close_drain":
                    blocked_writer = ws._writer
                blocked.set()
                await asyncio.Event().wait()
            return await original_send(ws, value, *args, **kwargs)

        async def close(ws, *args, **kwargs):
            closes.append((kwargs.get("code"), kwargs.get("message")))
            asyncio.current_task().add_done_callback(lambda _: finished.set())
            return await original_close(ws, *args, **kwargs)

        class Session(ParakeetSession):
            async def finish(self):
                if phase == "post_end":
                    blocked.set()
                    await asyncio.Event().wait()
                return await super().finish()

            def cancel(self):
                cancelled.set()
                super().cancel()

        gateway = AudioGateway(
            lambda _: Session(lambda _: "final words"),
            detector_factory=FirstBlockCommandDetector,
        )
        monkeypatch.setattr(web.WebSocketResponse, "send_json", send)
        monkeypatch.setattr(web.WebSocketResponse, "close", close)
        monkeypatch.setattr(WebSocketWriter, "close", writer_close)
        async with service(tmp_path, gateway=gateway) as (_, session, turn, _):
            if phase == "negotiated":
                ws = await session.ws_connect(
                    "http://service.invalid/v1/audio",
                    headers={"Authorization": "Bearer synthetic-token"},
                )
                await ws.send_json(
                    encode_control(
                        "negotiate", turn.turn_id, mode="stt", capabilities=["stt"]
                    )
                )
            else:
                ws = await connect(session, turn)
                if phase not in {"heartbeat", "close_drain"}:
                    await ws.send_bytes(encode_audio(turn.turn_id, 0, bytes(1024)))
                    await ws.send_json(encode_control("end", turn.turn_id))
            try:
                await asyncio.wait_for(blocked.wait(), 1)
                await asyncio.wait_for(finished.wait(), 1)
                assert (1008, b"audio timeout") in closes
                if phase != "negotiated":
                    assert cancelled.is_set()
                monkeypatch.setattr(web.WebSocketResponse, "send_json", original_send)
                monkeypatch.setattr(web.WebSocketResponse, "close", original_close)
                other = await connect(session, turn)
                await other.close()
            finally:
                release_close.set()
                await ws.close()

    asyncio.run(asyncio.wait_for(run(), HANG_GUARD))


def test_end_decision_switches_inflight_input_read_to_final_wait(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "MESSAGE_DEADLINE", 0.03)

    async def run():
        final_wait = asyncio.Event()
        receive = web.WebSocketResponse.receive

        async def observed_receive(ws, *args, **kwargs):
            if kwargs.get("timeout") == app.TURN_TIMEOUT:
                final_wait.set()
            return await receive(ws, *args, **kwargs)

        class Detector(FirstBlockCommandDetector):
            def push(self, pcm, partial):
                super().push(pcm, partial)
                return [{"reason": "early"}]

        class Session(ParakeetSession):
            async def finish(self):
                await final_wait.wait()
                return "final words"

        gateway = AudioGateway(
            lambda _: Session(lambda _: ""), detector_factory=Detector
        )
        monkeypatch.setattr(web.WebSocketResponse, "receive", observed_receive)
        async with service(tmp_path, gateway=gateway) as (_, session, turn, _):
            ws = await connect(session, turn)
            await ws.send_bytes(encode_audio(turn.turn_id, 0, bytes(1024)))
            replies = [message.json() async for message in ws]
            assert [r["text"] for r in replies if r["type"] == "final"] == [
                "final words"
            ], "FINAL_WAIT_WAS_CUT_BY_LIVE_INPUT_DEADLINE"
            assert final_wait.is_set()

    asyncio.run(asyncio.wait_for(run(), HANG_GUARD))


@pytest.mark.parametrize(
    "end_rule,path,reason,cause,final_written,age_ms,code",
    [
        ("partial", "explicit", "input_end", "client_end", "yes", 12, 1000),
        ("partial", "stall", "input_end", "stall", "yes", 600, 1000),
        ("checkpoint", "explicit", "input_end", "client_end", "yes", 12, 1000),
        ("checkpoint", "stall", "input_end", "stall", "yes", 600, 1000),
        ("partial", "detector", "early", "none", "yes", 0, 1000),
        ("partial", "hard_pending_read", "hard", "none", "yes", 0, 1000),
        ("partial", "stall_before_detector", "max_silence", "none", "yes", 600, 1000),
        ("partial", "disconnect", None, "none", "no", 25, 1000),
        ("partial", "peer_close", "input_end", "client_end", "unknown", 12, 1000),
        ("partial", "cancel_append", "input_end", "client_end", "no", 12, 1000),
        ("partial", "write_timeout", "input_end", "stall", "unknown", 600, 1008),
    ],
)
def test_stt_end_log_preserves_wire_and_export(
    tmp_path,
    monkeypatch,
    caplog,
    end_rule,
    path,
    reason,
    cause,
    final_written,
    age_ms,
    code,
):
    log_name = f"{app.__name__}.stt_end"
    detector_race = path in {"hard_pending_read", "stall_before_detector"}

    async def run(directory, monkeypatch, log_enabled):
        receive = web.WebSocketResponse.receive
        send = web.WebSocketResponse.send_json
        append = SQLiteStore.append
        handler = None
        finished = asyncio.Event()
        reading_again = asyncio.Event()
        endpoint_sent = asyncio.Event()
        final_wait = asyncio.Event()
        final_started = asyncio.Event()
        decision_committed = asyncio.Event()
        loop = asyncio.get_running_loop()
        pending_read = loop.create_future()
        detector_ready = asyncio.Event()
        release_detector = threading.Event()
        asyncio.current_task().add_done_callback(lambda _: release_detector.set())
        received_frames = 0
        mono_ns = 0
        stalled = path in {"stall", "write_timeout", "stall_before_detector"}

        async def audio_receive(ws, *, timeout=None):
            nonlocal handler, received_frames, mono_ns
            if handler is None:
                handler = asyncio.current_task()
                handler.add_done_callback(lambda _: finished.set())
            if received_frames == 2 and timeout == app.MESSAGE_DEADLINE:
                reading_again.set()
                if detector_race:
                    async with asyncio.timeout(None) as deadline:
                        pending_read.set_result(deadline)
                        return await receive(ws, timeout=None)
                if stalled or path == "detector":
                    if path == "detector":
                        await endpoint_sent.wait()
                    mono_ns += 600_000_000
                    raise TimeoutError
            if timeout == app.TURN_TIMEOUT:
                final_wait.set()
                if path == "stall_before_detector":
                    release_detector.set()
            message = await receive(ws, timeout=timeout)
            if message.type == WSMsgType.BINARY:
                received_frames += 1
                mono_ns += 1_000_000
            elif message.type == WSMsgType.TEXT and received_frames == 2:
                mono_ns += 12_000_000
            elif message.type == WSMsgType.CLOSE:
                mono_ns += 25_000_000
            return message

        async def audio_send(ws, value):
            nonlocal mono_ns
            if value["type"] == "final":
                if path == "detector" or detector_race:
                    await final_wait.wait()
                mono_ns += 99_000_000
                if path == "write_timeout":
                    raise TimeoutError
                if path == "peer_close":
                    final_started.set()
                    await asyncio.Event().wait()
            await send(ws, value)
            if value["type"] == "end_decision":
                endpoint_sent.set()

        async def store_append(store, event):
            await append(store, event)
            if path == "cancel_append" and event.stage == "end_decision":
                decision_committed.set()
                await asyncio.Event().wait()

        class Detector(TurnDetector):
            def __init__(self):
                super().__init__(
                    vad_probability=lambda _: float(path == "hard_pending_read"),
                    turn_probability=lambda _: 0,
                )

            def push(self, pcm, partial):
                if detector_race:
                    if self.samples == 512:
                        loop.call_soon_threadsafe(detector_ready.set)
                        assert release_detector.wait(HANG_GUARD), (
                            "DETECTOR_NOT_RELEASED"
                        )
                    return super().push(pcm, partial)
                self.samples += len(pcm) // 2
                return (
                    [{"reason": "early"}]
                    if path == "detector" and self.samples == 768
                    else []
                )

            def flush(self, partial):
                return super().flush(partial) if detector_race else []

        if detector_race:
            monkeypatch.setattr(audio_gateway, "STALL_INTERVAL", HANG_GUARD)
            limit = (
                "HARD_ENDPOINT_MS" if path == "hard_pending_read" else "COMMAND_WAIT_MS"
            )
            monkeypatch.setattr(detector_module, limit, 48)

        monkeypatch.setattr(app, "HEARTBEAT_INTERVAL", HANG_GUARD)
        monkeypatch.setattr(
            app,
            "time",
            SimpleNamespace(time_ns=lambda: 100, monotonic_ns=lambda: mono_ns),
        )
        monkeypatch.setattr(web.WebSocketResponse, "receive", audio_receive)
        monkeypatch.setattr(web.WebSocketResponse, "send_json", audio_send)
        monkeypatch.setattr(SQLiteStore, "append", store_append)
        gateway = AudioGateway(
            lambda _: ParakeetSession(lambda _: "unused"),
            detector_factory=Detector,
            end_rule=end_rule,
        )
        async with service(directory, gateway=gateway) as (client, session, turn, _):
            async with await connect(session, turn) as ws:
                await ws.send_bytes(encode_audio(turn.turn_id, 0, bytes(1024)))
                await ws.send_bytes(encode_audio(turn.turn_id, 1, bytes(512)))
                if detector_race:
                    deadline = await pending_read
                    await detector_ready.wait()
                    if path == "hard_pending_read":
                        release_detector.set()
                        await endpoint_sent.wait()
                    mono_ns += 600_000_000
                    deadline.reschedule(loop.time())
                if path in {"explicit", "peer_close", "cancel_append"}:
                    await ws.send_json(encode_control("end", turn.turn_id))
                if path == "disconnect":
                    await reading_again.wait()
                    await ws.close(code=1001)
                if path == "cancel_append":
                    await decision_committed.wait()
                    handler.cancel()
                replies = []
                async for message in ws:
                    reply = message.json()
                    replies.append(reply)
                    if path == "peer_close" and reply["type"] == "end_decision":
                        await final_started.wait()
                        await ws.close(code=1001)
                assert ws.close_code == code
            await finished.wait()

            expected_controls = []
            if path not in {"disconnect", "cancel_append"}:
                expected_controls.append(encode_control("end_decision", turn.turn_id))
            if final_written == "yes":
                expected_controls.extend(
                    [
                        encode_control("final", turn.turn_id, text=""),
                        encode_control(
                            "speaker_result",
                            turn.turn_id,
                            name="",
                            distance=0.0,
                            destination="local",
                        ),
                        encode_control("end", turn.turn_id),
                    ]
                )
            assert replies == expected_controls

            expected_rows = []
            metadata = {"part": "stt", "provider": "parakeet"}
            if reason is not None:
                expected_rows.append(
                    (
                        "end_decision",
                        {
                            **metadata,
                            "reason": reason,
                            "decision_source": "server",
                            "end_sample": 768,
                        },
                    )
                )
            if path not in {"disconnect", "cancel_append"}:
                expected_rows.append(("stt_final", metadata))
            if final_written == "yes":
                expected_rows.append(
                    ("speaker_result", {"destination": "local", "distance": 0.0})
                )
            rows = [row async for row in client.export(turn.satellite, 0)]
            assert rows == [
                {
                    "version": 1,
                    "event_id": event_id,
                    "event": {
                        "turn_id": turn.turn_id,
                        "satellite": turn.satellite,
                        "source": "server",
                        "stage": stage,
                        "t_utc_ns": 100,
                        "quality": "measured",
                        "uncertainty_ms": None,
                        "t_device_ms": None,
                        "seq": None,
                        "data": data,
                    },
                }
                for event_id, (stage, data) in enumerate(expected_rows, start=1)
            ]
            stored = await client.turn(turn.turn_id)
            assert stored["status"] == "open"
            assert stored["events"] == [row["event"] for row in rows]

            records = [
                json.loads(record.getMessage())
                for record in caplog.records
                if record.name == log_name
                and record.levelno == logging.INFO
                and record.getMessage().startswith('{"event":"stt_stream_end",')
            ]
            expected_records = [
                {
                    "event": "stt_stream_end",
                    "turn_id": turn.turn_id,
                    "input_end_cause": cause,
                    "last_pcm_age_ms": age_ms,
                    "pcm_bytes_received": 1536,
                    "final_written": final_written,
                    "ws_close_code": code,
                }
            ]
            if log_enabled:
                assert len(records) == 1, "EXPECTED_ONE_STT_END_LOG"
                assert records[0]["input_end_cause"] == cause, "STT_END_CAUSE_MISMATCH"
                assert records == expected_records
            else:
                assert not records

            async with session.get(
                "http://service.invalid/metrics",
                headers={"Authorization": "Bearer synthetic-token"},
            ) as response:
                assert response.status == 200
                metrics = (await response.text()).splitlines()
            assert f"assist_live_stt_input_stalls_total {int(stalled)}" in metrics, (
                "STT_INPUT_STALL_COUNT_MISMATCH"
            )
            return replies, ws.close_code, rows, stored["status"]

    def observe(directory, level):
        caplog.clear()
        with monkeypatch.context() as scoped, caplog.at_level(level, logger=log_name):
            return asyncio.run(
                asyncio.wait_for(
                    run(directory, scoped, level == logging.INFO), HANG_GUARD
                )
            )

    if detector_race:
        turn_id = uuid7()
        monkeypatch.setattr(test_streaming_stt, "uuid7", lambda: turn_id)
        off, on = tmp_path / "off", tmp_path / "on"
        off.mkdir()
        on.mkdir()
        unlogged = observe(off, logging.WARNING)
        assert observe(on, logging.INFO) == unlogged, "STT_END_LOG_CHANGED_TURN"
    else:
        observe(tmp_path, logging.INFO)
