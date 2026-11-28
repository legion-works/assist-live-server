import asyncio
from uuid import uuid7

from assist_live_client import TimingEvent, TurnOpen
from assist_live_server.store import SQLiteStore


def test_new_turn_supersedes_current_closing_turn(tmp_path):
    async def run():
        now = 100_000_000_000
        store = SQLiteStore(tmp_path / "turns.db", now_ns=lambda: now)
        first = TurnOpen(str(uuid7()), "satellite-a", "tts_only", None, None)
        newer = TurnOpen(str(uuid7()), first.satellite, "voice", None, None)
        try:
            await store.open_turn(first)
            await store.append(
                TimingEvent(
                    None, first.satellite, "device", "playback_end", now, "measured", 0
                )
            )
            before = await store.get_turn(first.turn_id)
            assert before["status"] == "open"
            assert [event["stage"] for event in before["events"]] == ["playback_end"]

            now += 1
            await store.open_turn(newer)

            assert (await store.get_turn(first.turn_id))["status"] == "incomplete"
            assert (await store.get_turn(newer.turn_id))["status"] == "open"
        finally:
            store.close()

    asyncio.run(run())
