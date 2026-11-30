import asyncio
import json
import sqlite3
from contextlib import closing
from dataclasses import asdict, replace
from uuid import uuid7

import pytest
from assist_live_client import TimingEvent, TurnOpen
from assist_live_server.store import SQLiteStore

SECOND = 1_000_000_000
BASE = 100 * SECOND
VOICE = (
    ("wake_detected", "device"),
    ("mic_open", "device"),
    ("speech_start", "server"),
    ("end_decision", "server"),
    ("stt_final", "server"),
)
REPLY = (
    ("stt_final_received", "integration"),
    ("tts_first_text", "integration"),
    ("tts_first_byte", "server"),
)


class Scenario:
    def __init__(self, path):
        self.now = BASE
        self.store = SQLiteStore(path, now_ns=lambda: self.now)

    async def open(self, turn_type="voice", **kwargs):
        turn = TurnOpen(str(uuid7()), "satellite-a", turn_type, None, None)
        turn = replace(turn, **kwargs)
        await self.store.open_turn(turn)
        return turn

    async def event(self, turn, stage, source, at=None, *, seq=None, **data):
        await self.store.append(
            TimingEvent(
                turn.turn_id if turn else None,
                "satellite-a",
                source,
                stage,
                self.now if at is None else at,
                "proxy",
                0,
                seq=seq,
                data=data,
            )
        )

    async def stages(self, turn, stages):
        for stage, source in stages:
            await self.event(turn, stage, source)

    async def playback(self, turn=None):
        await self.event(turn, "playback_start", "device", self.now - 1)
        await self.event(turn, "playback_end", "device")

    async def record(self, turn):
        return await self.store.get_turn(turn.turn_id)

    async def closed(self, turn):
        return await self.store._call(
            lambda: self.store.connection.execute(
                "SELECT closed_ns FROM turns WHERE turn_id=?", (turn.turn_id,)
            ).fetchone()[0]
        )


def test_only_post_reply_pair_closes_voice_turn_even_when_reordered(tmp_path):
    async def run():
        case = Scenario(tmp_path / "turns.db")
        try:
            await case.event(None, "playback_start", "device", BASE - SECOND // 4)
            turn = await case.open()
            case.now += SECOND
            await case.event(None, "playback_end", "device")
            assert await case.closed(turn) is None

            case.now += SECOND
            await case.stages(turn, VOICE)
            await case.event(turn, "stt_final_received", "integration")
            await case.event(turn, "tts_first_text", "integration")
            await case.event(turn, "tts_first_byte", "server")

            case.now += SECOND
            await case.event(None, "playback_end", "device")
            assert await case.closed(turn) is None
            await case.event(None, "playback_start", "device", case.now - 1)
            assert await case.closed(turn) == case.now
            record = await case.record(turn)
            assert record["status"] == "complete"
            assert [
                event["t_utc_ns"]
                for event in record["events"]
                if event["stage"].startswith("playback_")
            ] == [case.now - 1, case.now]
            case.now += 5 * SECOND
            unmatched = [
                row["event"]
                async for row in case.store.export(turn.satellite, 0)
                if row["event"]["stage"] == "unmatched"
            ]
            assert [event["data"]["original_stage"] for event in unmatched] == [
                "playback_start",
                "playback_end",
            ]
            assert all(event["turn_id"] is None for event in unmatched)
        finally:
            case.store.close()

    asyncio.run(run())


@pytest.mark.parametrize(
    "boundary,source",
    [
        ("stt_final_received", "integration"),
        ("satellite_state", "ha_state"),
        ("tts_first_text", "integration"),
        ("tts_first_byte", "server"),
    ],
    ids=["stt_final_received", "satellite_state", "tts_first_text", "tts_first_byte"],
)
def test_reply_boundary_uses_event_time_even_if_boundary_arrives_after_pair(
    tmp_path, boundary, source
):
    async def run():
        case = Scenario(tmp_path / "turns.db")
        try:
            turn = await case.open()
            case.now += 2 * SECOND
            await case.playback()
            assert await case.closed(turn) is None
            if boundary == "satellite_state":
                await case.event(
                    turn, boundary, source, BASE + SECOND, state="processing"
                )
                assert await case.closed(turn) is None
            await case.event(
                turn,
                boundary,
                source,
                BASE + SECOND,
                **({"state": "responding"} if boundary == "satellite_state" else {}),
            )
            assert await case.closed(turn) == case.now
        finally:
            case.store.close()

    asyncio.run(run())


def test_server_stt_final_does_not_unlock_playback(tmp_path):
    async def run():
        case = Scenario(tmp_path / "turns.db")
        try:
            turn = await case.open()
            await case.event(turn, "stt_final", "server")
            case.now += SECOND
            await case.playback()
            case.now += SECOND
            await case.event(turn, "stt_final_received", "integration")
            assert [e["stage"] for e in (await case.record(turn))["events"]] == [
                "stt_final",
                "stt_final_received",
            ]

            case.now += SECOND
            await case.playback()
            assert await case.closed(turn) == case.now
        finally:
            case.store.close()

    asyncio.run(run())


@pytest.mark.parametrize("buffered", [True, False], ids=["buffered", "live"])
def test_equal_playback_timestamps_attach_both_stages(tmp_path, buffered):
    async def run():
        case = Scenario(tmp_path / "turns.db")
        try:
            turn = await case.open()
            case.now += SECOND
            if buffered:
                await case.event(None, "playback_end", "device")
                await case.event(None, "playback_start", "device")
            await case.event(turn, "stt_final_received", "integration", BASE)
            if not buffered:
                await case.event(None, "playback_start", "device")
                await case.event(None, "playback_end", "device")
            assert await case.closed(turn) == case.now
            assert [
                (e["stage"], e["t_utc_ns"])
                for e in (await case.record(turn))["events"]
                if e["source"] == "device"
            ] == [("playback_start", case.now), ("playback_end", case.now)]
        finally:
            case.store.close()

    asyncio.run(run())


def test_unmatched_end_expires_but_eligible_start_can_span_long_playback(tmp_path):
    async def run():
        case = Scenario(tmp_path / "turns.db")
        try:
            turn = await case.open()
            await case.event(turn, "stt_final_received", "integration")
            case.now += SECOND
            await case.event(None, "playback_end", "device")
            case.now += 5 * SECOND
            await case.event(None, "playback_start", "device", BASE + SECOND - 1)
            assert await case.closed(turn) is None
            case.now += 6 * SECOND
            await case.store.maintain()
            await case.event(None, "playback_end", "device")
            assert await case.closed(turn) == case.now
        finally:
            case.store.close()

    asyncio.run(run())


@pytest.mark.parametrize("tts", [None, "tts_failed", "tts_first_text"])
def test_voice_with_playback_requires_first_stages_only_if_tts_observed(tmp_path, tts):
    async def run():
        case = Scenario(tmp_path / "turns.db")
        try:
            turn = await case.open()
            await case.stages(turn, VOICE)
            await case.event(turn, "stt_final_received", "integration")
            if tts:
                await case.event(
                    turn, tts, "server" if tts == "tts_failed" else "integration"
                )
            assert (await case.record(turn))["status"] == "open"
            case.now += SECOND
            await case.playback()
            case.now += 5 * SECOND
            record = await case.record(turn)
            assert record["status"] == ("incomplete" if tts else "complete")
            assert record["tts_coverage"] == ("observed" if tts else "not_observed")
        finally:
            case.store.close()

    asyncio.run(run())


def test_unknown_trigger_still_requires_wake(tmp_path):
    async def run():
        case = Scenario(tmp_path / "turns.db")
        try:
            turn = await case.open()
            await case.stages(turn, VOICE[1:])
            await case.event(turn, "stt_final_received", "integration")
            case.now += SECOND
            await case.playback()
            assert await case.closed(turn) == case.now
            case.now += 5 * SECOND
            assert (await case.record(turn))["status_reason"] == "missing_stages"
        finally:
            case.store.close()

    asyncio.run(run())


def test_delayed_tts_during_grace_is_not_recorded_as_unobserved(tmp_path):
    async def run():
        case = Scenario(tmp_path / "turns.db")
        try:
            turn = await case.open()
            await case.stages(turn, VOICE)
            await case.event(turn, "stt_final_received", "integration")
            case.now += SECOND
            await case.playback()
            case.now += 4 * SECOND
            assert (await case.record(turn))["status"] == "open"
            await case.event(turn, "tts_audio_received", "integration")
            case.now += SECOND
            record = await case.record(turn)
            assert record["status"] == "incomplete"
            assert record["status_reason"] == "missing_stages"
            assert record["tts_coverage"] == "observed"
        finally:
            case.store.close()

    asyncio.run(run())


def test_announcement_playback_does_not_close_following_voice_turn(tmp_path):
    async def run():
        case = Scenario(tmp_path / "turns.db")
        try:
            announcement = await case.open("tts_only")
            await case.stages(
                announcement,
                [("tts_first_text", "integration"), ("tts_first_byte", "server")],
            )
            case.now += SECOND
            await case.playback()
            assert (await case.record(announcement))["status"] == "complete"

            case.now += SECOND
            voice = await case.open(parent_turn_id=announcement.turn_id)
            await case.event(None, "playback_end", "device", BASE + SECOND + 1)
            assert await case.closed(voice) is None
            assert (await case.record(voice))["parent_turn_id"] == announcement.turn_id
            assert (await case.record(announcement))["status"] == "complete"
        finally:
            case.store.close()

    asyncio.run(run())


def test_tts_only_completes_with_buffered_start_before_open(tmp_path):
    async def run():
        case = Scenario(tmp_path / "turns.db")
        try:
            start = BASE - 50_000_000
            await case.event(None, "playback_start", "device", start)
            turn = await case.open("tts_only", opened_utc_ns=BASE)
            await case.event(turn, "tts_first_text", "integration")
            await case.event(turn, "tts_first_byte", "server")
            case.now += SECOND
            await case.event(None, "playback_end", "device")
            record = await case.record(turn)
            assert record["status"] == "complete"
            assert (
                next(
                    row["t_utc_ns"]
                    for row in record["events"]
                    if row["stage"] == "playback_start"
                )
                == start
            )
        finally:
            case.store.close()

    asyncio.run(run())


@pytest.mark.parametrize("offset", [30 * SECOND, 5 * SECOND + 1, 5 * SECOND, SECOND])
def test_tts_only_preopen_playback_uses_event_time(tmp_path, offset):
    async def run():
        case = Scenario(tmp_path / "turns.db")
        try:
            turn = await case.open("tts_only")
            await case.stages(turn, REPLY[1:])
            case.now += SECOND
            start, end = BASE - offset, BASE - offset + 1
            await case.event(None, "playback_start", "device", start)
            await case.event(None, "playback_end", "device", end)
            in_window = offset <= 5 * SECOND
            assert (await case.record(turn))["status"] == (
                "complete" if in_window else "open"
            )
            if not in_window:
                case.now += 5 * SECOND
                unmatched = [
                    (e["t_utc_ns"], e["data"]["original_stage"])
                    async for row in case.store.export(turn.satellite, 0)
                    if (e := row["event"])["stage"] == "unmatched"
                ]
                assert unmatched == [(start, "playback_start"), (end, "playback_end")]
                await case.playback()
            record = await case.record(turn)
            assert record["status"] == "complete"
            assert [
                e["t_utc_ns"]
                for e in record["events"]
                if e["stage"] == "playback_start"
            ] == [start if in_window else case.now - 1]
        finally:
            case.store.close()

    asyncio.run(run())


def test_pending_playback_work_is_bounded_and_later_pair_closes(tmp_path, monkeypatch):
    async def run():
        case = Scenario(tmp_path / "turns.db")
        limit = 16
        decoded = 0
        decode_event = case.store._decode_event

        def count_pending(raw, satellite, kind="event", **kwargs):
            nonlocal decoded
            if kind == "pending":
                decoded += 1
            return decode_event(raw, satellite, kind, **kwargs)

        monkeypatch.setattr(case.store, "_decode_event", count_pending)
        try:
            turn = await case.open()
            case.now += SECOND
            for index in range(3 * limit):
                decoded = 0
                await case.event(None, "playback_end", "device", BASE + index)
                assert decoded <= limit + 1
                count = await case.store._call(
                    lambda: case.store.connection.execute(
                        "SELECT count(*) FROM pending_playback WHERE turn_id=?",
                        (turn.turn_id,),
                    ).fetchone()[0]
                )
                assert count <= limit
            unmatched = [
                row["event"]
                async for row in case.store.export(turn.satellite, 0)
                if row["event"]["stage"] == "unmatched"
            ]
            assert len(unmatched) == 2 * limit
            assert all(e["data"]["original_stage"] == "playback_end" for e in unmatched)
            assert await case.closed(turn) is None

            await case.event(turn, "stt_final_received", "integration")
            case.now += SECOND
            await case.event(None, "playback_end", "device")
            await case.event(None, "playback_start", "device", case.now - 1)
            assert await case.closed(turn) == case.now
        finally:
            case.store.close()

    asyncio.run(run())


def test_late_unkeyed_mic_can_complete_closing_turn_without_successor(tmp_path):
    async def run():
        case = Scenario(tmp_path / "turns.db")
        try:
            turn = await case.open()
            await case.stages(turn, (item for item in VOICE if item[0] != "mic_open"))
            await case.event(turn, "stt_final_received", "integration")
            await case.event(turn, "tts_first_text", "integration")
            await case.event(turn, "tts_first_byte", "server")
            case.now += SECOND
            await case.playback()
            assert await case.closed(turn) == case.now
            assert (await case.record(turn))["status"] == "open"

            case.now += SECOND
            await case.event(None, "mic_open", "device", BASE + SECOND // 2)
            record = await case.record(turn)
            assert record["status"] == "complete"
            assert record["events"][-1]["turn_id"] == turn.turn_id
            assert record["events"][-1]["stage"] == "mic_open"
        finally:
            case.store.close()

    asyncio.run(run())


@pytest.mark.parametrize("mic_first", [False, True])
@pytest.mark.parametrize("old_mic", [False, True])
def test_reordered_successor_wake_and_mic_are_not_given_to_closing_turn(
    tmp_path, mic_first, old_mic
):
    async def run():
        case = Scenario(tmp_path / "turns.db")
        try:
            first = await case.open()
            await case.stages(first, VOICE[0:1] + VOICE[2:] + REPLY[:-1])
            if old_mic:
                await case.event(first, "mic_open", "device")
            case.now += SECOND
            await case.event(None, "playback_start", "device", case.now - 100_000_000)
            if old_mic and mic_first:
                wake = case.now - 200_000_000
                mic = case.now - 150_000_000
            else:
                wake = case.now - 50_000_000
                mic = case.now - 10_000_000
            await case.event(None, "playback_end", "device")
            case.now += 300_000_000
            newer = await case.open()

            if mic_first:
                await case.event(None, "mic_open", "device", mic)
            await case.event(None, "wake_detected", "device", wake)
            if not mic_first:
                await case.event(None, "mic_open", "device", mic)
            await case.stages(newer, VOICE[2:] + REPLY)
            case.now += SECOND
            await case.playback()
            old = await case.record(first)
            new = await case.record(newer)
            for stage, stamp in (("wake_detected", wake), ("mic_open", mic)):
                assert [
                    e["t_utc_ns"] for e in old["events"] if e["stage"] == stage
                ] == ([BASE] if stage == "wake_detected" or old_mic else [])
                assert [
                    e["t_utc_ns"] for e in new["events"] if e["stage"] == stage
                ] == [stamp]
            assert new["status"] == "complete"
        finally:
            case.store.close()

    asyncio.run(run())


@pytest.mark.parametrize("wake_offset", [300_000_000, 5 * SECOND, 5 * SECOND + 1])
def test_only_closing_turn_accepts_delayed_wake_in_pre_roll_window(
    tmp_path, wake_offset
):
    async def run():
        case = Scenario(tmp_path / "turns.db")
        try:
            turn = await case.open()
            await case.stages(turn, VOICE[1:] + REPLY)
            case.now += SECOND
            await case.playback()
            case.now += SECOND
            await case.event(None, "wake_detected", "device", BASE - wake_offset)
            case.now += 4 * SECOND
            record = await case.record(turn)
            if wake_offset <= 5 * SECOND:
                assert record["status"] == "complete"
                assert [
                    e["t_utc_ns"]
                    for e in record["events"]
                    if e["stage"] == "wake_detected"
                ] == [BASE - wake_offset]
            else:
                assert record["status"] == "incomplete"
                assert all(e["stage"] != "wake_detected" for e in record["events"])
        finally:
            case.store.close()

    asyncio.run(run())


def test_successor_pre_roll_wins_even_if_predecessor_lacks_wake_and_mic(tmp_path):
    async def run():
        case = Scenario(tmp_path / "turns.db")
        try:
            first = await case.open()
            await case.stages(first, VOICE[2:] + REPLY)
            case.now += SECOND
            await case.playback()
            case.now += 300_000_000
            newer = await case.open()
            await case.event(None, "wake_detected", "device", BASE + SECOND - 2)
            await case.event(None, "mic_open", "device", BASE + SECOND - 1)
            assert all(
                e["source"] != "device" or e["stage"].startswith("playback_")
                for e in (await case.record(first))["events"]
            )
            assert [e["stage"] for e in (await case.record(newer))["events"]] == [
                "wake_detected",
                "mic_open",
            ]
        finally:
            case.store.close()

    asyncio.run(run())


@pytest.mark.parametrize(
    "ingress", ["pending", "unkeyed", "explicit", "playback", "mic"]
)
def test_duplicate_device_stage_is_unmatched(tmp_path, ingress):
    async def run():
        case = Scenario(tmp_path / "turns.db")
        try:
            stage = {"playback": "playback_start", "mic": "mic_open"}.get(
                ingress, "wake_detected"
            )
            turn = None if ingress == "pending" else await case.open()
            if ingress == "playback":
                await case.event(turn, "stt_final_received", "integration")
            case.now += 2
            first = case.now
            for index in range(2):
                await case.event(
                    turn if ingress == "explicit" else None,
                    stage,
                    "device",
                    first - 1 if ingress == "playback" and index == 1 else case.now,
                    seq=index,
                )
                case.now += 1
            if turn is None:
                turn = await case.open()
            if ingress == "playback":
                await case.event(None, "playback_end", "device", first - 1)
                assert await case.closed(turn) is None
            record = await case.record(turn)
            assert [e["t_utc_ns"] for e in record["events"] if e["stage"] == stage] == [
                first
            ]
            unmatched = [
                row["event"]
                async for row in case.store.export(turn.satellite, 0)
                if row["event"]["stage"] == "unmatched"
            ]
            assert [(e["turn_id"], e["data"]["original_stage"]) for e in unmatched] == [
                (None, stage)
            ]
        finally:
            case.store.close()

    asyncio.run(run())


def test_pending_wake_at_pre_open_reorder_boundary_attaches(tmp_path):
    async def run():
        case = Scenario(tmp_path / "turns.db")
        try:
            await case.event(None, "wake_detected", "device", BASE - 4 * SECOND)
            case.now += SECOND
            turn = await case.open()
            assert [
                (e["stage"], e["t_utc_ns"]) for e in (await case.record(turn))["events"]
            ] == [("wake_detected", BASE - 4 * SECOND)]
        finally:
            case.store.close()

    asyncio.run(run())


def test_open_exactly_one_reorder_window_after_arrival_is_not_current(tmp_path):
    async def run():
        case = Scenario(tmp_path / "turns.db")
        try:
            case.now += 5 * SECOND
            turn = await case.open()
            event = TimingEvent(
                None, turn.satellite, "device", "barge_in", BASE, "proxy", 0
            )
            await case.store.append_device(event, arrival_ns=BASE)
            assert (await case.record(turn))["events"] == []
            events = [
                row["event"] async for row in case.store.export(turn.satellite, 0)
            ]
            assert [
                (e["turn_id"], e["stage"], e["data"].get("original_stage"))
                for e in events
            ] == [(None, "unmatched", "barge_in")]
        finally:
            case.store.close()

    asyncio.run(run())


def test_mic_on_successor_reorder_boundary_does_not_attach_during_old_playback(
    tmp_path,
):
    async def run():
        case = Scenario(tmp_path / "turns.db")
        try:
            first = await case.open()
            await case.event(first, "stt_final_received", "integration")
            case.now += 3 * SECOND
            await case.event(None, "playback_start", "device", BASE + SECOND)
            await case.event(None, "playback_end", "device")
            assert await case.closed(first) == case.now

            case.now += 4 * SECOND
            successor = await case.open()
            await case.event(None, "mic_open", "device", BASE + 2 * SECOND)
            assert all(
                e["stage"] != "mic_open" for e in (await case.record(first))["events"]
            )
            assert [
                (e["stage"], e["t_utc_ns"])
                for e in (await case.record(successor))["events"]
            ] == [("mic_open", BASE + 2 * SECOND)]
        finally:
            case.store.close()

    asyncio.run(run())


@pytest.mark.parametrize(
    ("mic_time", "arrival_delay"),
    [(BASE - 1, SECOND), (BASE + SECOND + 1, SECOND), (BASE + 1, 5 * SECOND)],
    ids=["before-open", "after-playback", "at-grace-deadline"],
)
def test_unkeyed_mic_outside_closing_window_does_not_complete(
    tmp_path, mic_time, arrival_delay
):
    async def run():
        case = Scenario(tmp_path / "turns.db")
        try:
            turn = await case.open()
            await case.stages(turn, (item for item in VOICE if item[0] != "mic_open"))
            await case.event(turn, "stt_final_received", "integration")
            await case.event(turn, "tts_first_text", "integration")
            await case.event(turn, "tts_first_byte", "server")
            case.now += 2 * SECOND
            await case.event(None, "playback_start", "device", BASE + SECOND - 1)
            await case.event(None, "playback_end", "device", BASE + SECOND)
            assert await case.closed(turn) == case.now

            case.now += arrival_delay
            await case.event(None, "mic_open", "device", mic_time)
            case.now += 5 * SECOND - arrival_delay
            record = await case.record(turn)
            assert record["status_reason"] == "missing_stages"
            assert all(event["stage"] != "mic_open" for event in record["events"])
        finally:
            case.store.close()

    asyncio.run(run())


@pytest.mark.parametrize("marker_first", [True, False])
def test_superseded_marker_does_not_end_verified_reply_grace(tmp_path, marker_first):
    async def run():
        case = Scenario(tmp_path / "turns.db")
        try:
            first = await case.open()
            await case.stages(first, (item for item in VOICE if item[0] != "mic_open"))
            await case.event(first, "stt_final_received", "integration")
            await case.event(first, "tts_first_text", "integration")
            case.now += SECOND
            await case.playback()
            closed = case.now
            assert await case.closed(first) == closed

            case.now = closed + 2 * SECOND
            if marker_first:
                await case.event(first, "turn_superseded", "integration")
                assert (await case.record(first))["status"] == "open"
            newer = await case.open(opened_utc_ns=closed - SECOND // 2)
            if not marker_first:
                await case.event(first, "turn_superseded", "integration")
            await case.event(None, "mic_open", "device", BASE + 1)
            await case.event(None, "mic_open", "device", closed - 1)
            case.now = closed + 4 * SECOND
            await case.event(first, "tts_first_byte", "server")
            record = await case.record(first)
            assert record["status"] == "complete"
            assert any(row["stage"] == "turn_superseded" for row in record["events"])
            assert [
                row["t_utc_ns"]
                for row in record["events"]
                if row["stage"] == "mic_open"
            ] == [BASE + 1]
            assert [
                (row["stage"], row["t_utc_ns"])
                for row in (await case.record(newer))["events"]
            ] == [("mic_open", closed - 1)]
        finally:
            case.store.close()

    asyncio.run(run())


def test_no_tts_completion_does_not_change_coverage_on_late_tts(tmp_path):
    async def run():
        case = Scenario(tmp_path / "turns.db")
        try:
            turn = await case.open()
            await case.stages(turn, VOICE)
            await case.event(turn, "stt_final_received", "integration")
            case.now += SECOND
            await case.playback()
            case.now += 5 * SECOND
            before = await case.record(turn)
            assert before["status"] == "complete"
            assert before["tts_coverage"] == "not_observed"

            case.now += SECOND
            await case.event(turn, "tts_first_text", "integration")
            after = await case.record(turn)
            assert after["events"][-1]["stage"] == "tts_first_text"
            for field in (
                "status",
                "status_reason",
                "status_changed_utc_ns",
                "tts_coverage",
            ):
                assert after[field] == before[field]
        finally:
            case.store.close()

    asyncio.run(run())


@pytest.mark.parametrize("deliver_stage", [True, False])
def test_newer_open_preserves_closing_grace_and_routes_device_events(
    tmp_path, deliver_stage
):
    async def run():
        case = Scenario(tmp_path / "turns.db")
        try:
            first = await case.open()
            await case.stages(first, VOICE)
            await case.event(first, "stt_final_received", "integration")
            await case.event(first, "tts_first_text", "integration")
            case.now += SECOND
            await case.playback()
            closed = case.now
            assert await case.closed(first) == closed

            case.now = closed + 2 * SECOND
            newer = await case.open()
            assert (await case.record(first))["status"] == "open"
            await case.event(None, "mic_open", "device")
            case.now = closed + 4 * SECOND
            if deliver_stage:
                await case.event(first, "tts_first_byte", "server")
            else:
                assert (await case.record(first))["status"] == "open"
                case.now += SECOND

            first_record = await case.record(first)
            assert first_record["status"] == (
                "complete" if deliver_stage else "incomplete"
            )
            assert first_record["status_reason"] == (
                "required_stages" if deliver_stage else "missing_stages"
            )
            assert first_record["status_changed_utc_ns"] == case.now
            assert [
                event["stage"] for event in (await case.record(newer))["events"]
            ] == ["mic_open"]
        finally:
            case.store.close()

    asyncio.run(run())


@pytest.mark.parametrize(
    "reason",
    ["superseded_marker", "newer_open", "startup", "timeout", "stale_admission"],
)
def test_incomplete_status_records_first_terminal_reason_and_time(tmp_path, reason):
    async def run():
        path = tmp_path / "turns.db"
        case = Scenario(path)
        try:
            turn = await case.open()
            case.now += SECOND
            if reason == "superseded_marker":
                await case.event(turn, "turn_superseded", "integration", BASE)
            elif reason == "newer_open":
                await case.open()
            elif reason == "startup":
                case.store.close()
                case.store = SQLiteStore(path, now_ns=lambda: case.now)
            elif reason == "timeout":
                case.now = BASE + 120 * SECOND
                await case.store.maintain()
            else:
                turn = await case.open(opened_utc_ns=BASE - 1)
            record = await case.record(turn)
            assert record["status"] == "incomplete"
            assert record["status_reason"] == reason
            assert record["status_changed_utc_ns"] == case.now
            case.now += SECOND
            await case.event(turn, "turn_superseded", "integration")
            after = await case.record(turn)
            assert after["status_reason"] == reason
            assert after["status_changed_utc_ns"] == record["status_changed_utc_ns"]
        finally:
            case.store.close()

    asyncio.run(run())


def test_positive_transit_delay_and_idempotent_retry_are_not_late(tmp_path):
    async def run():
        case = Scenario(tmp_path / "turns.db")
        try:
            await case.event(None, "wake_detected", "device", BASE - SECOND // 5)
            turn = await case.open(opened_utc_ns=BASE - SECOND // 10)
            first = await case.record(turn)
            assert first["late_open"] is False
            assert [event["stage"] for event in first["events"]] == ["wake_detected"]
            await case.event(turn, "speech_start", "server")
            case.now += SECOND
            await case.open()
            original = await case.record(turn)
            await case.store.open_turn(turn)
            assert await case.record(turn) == original
            late = await case.open(opened_utc_ns=BASE - SECOND)
            record = await case.record(late)
            assert record["late_open"] is True
            assert record["status"] == "incomplete"
        finally:
            case.store.close()

    asyncio.run(run())


def test_legacy_turn_table_opens_without_inventing_old_terminal_metadata(tmp_path):
    async def run():
        path = tmp_path / "turns.db"
        turn = TurnOpen(str(uuid7()), "satellite-a", "voice", None, None)
        with closing(sqlite3.connect(path)) as conn, conn:
            conn.execute(
                "CREATE TABLE turns(turn_id TEXT PRIMARY KEY,satellite TEXT NOT NULL,"
                "payload TEXT NOT NULL,opened_ns INTEGER NOT NULL,status TEXT NOT NULL,"
                "closed_ns INTEGER)"
            )
            conn.execute(
                "INSERT INTO turns VALUES(?,?,?,?,?,?)",
                (
                    turn.turn_id,
                    turn.satellite,
                    json.dumps(asdict(turn)),
                    BASE,
                    "complete",
                    BASE,
                ),
            )
        case = Scenario(path)
        try:
            record = await case.record(turn)
            assert record["status"] == "complete"
            assert "status_reason" not in record
            assert "status_changed_utc_ns" not in record
            with closing(sqlite3.connect(path)) as conn, conn:
                conn.execute(
                    "INSERT INTO turns VALUES(?,?,?,?,?,?)",
                    (str(uuid7()), turn.satellite, "{}", BASE, "open", None),
                )
        finally:
            case.store.close()

    asyncio.run(run())


def test_open_after_already_stored_same_turn_event_is_late_but_not_stale(tmp_path):
    async def run():
        case = Scenario(tmp_path / "turns.db")
        turn = TurnOpen(str(uuid7()), "satellite-a", "voice", None, None)
        event = TimingEvent(
            turn.turn_id, turn.satellite, "server", "speech_start", BASE, "proxy", 0
        )
        try:
            await case.store._call(
                case.store.connection.execute,
                "INSERT INTO events(satellite,turn_id,utc_ns,payload,stored_ns) "
                "VALUES(?,?,?,?,?)",
                (turn.satellite, turn.turn_id, BASE, json.dumps(asdict(event)), BASE),
            )
            await case.store.open_turn(turn)
            record = await case.record(turn)
            assert record["late_open"] is True
            assert record["status"] == "open"
            assert [row["stage"] for row in record["events"]] == [event.stage]
        finally:
            case.store.close()

    asyncio.run(run())
