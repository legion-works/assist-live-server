import asyncio
import contextlib
import json
import logging
import os
import shutil
import sqlite3
import tempfile
import time
import unicodedata
from collections import Counter
from collections.abc import AsyncIterator, Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
from pathlib import Path
from typing import Any

from assist_live_client.models import (
    EVENT_CODES,
    EVENT_NUMBERS,
    MAX_TURN_EVENT_BYTES,
    MAX_TURN_EVENTS,
    STAGE_OWNERS,
    STAGES,
    ConversationIdError,
    TimingEvent,
    TurnOpen,
    TurnRecord,
    identifier,
)
from assist_live_client.protocol import MAX_CONTROL

from .auth import Credential, Registry, fingerprint
from .protocol import DeviceEvent, TurnExistsError, stored_integer
from .replay_store import SQLiteReplayStore, connect

LOGGER = logging.getLogger(__name__)
ROW_ERRORS = (ValueError, TypeError, KeyError, OverflowError, RecursionError)
OPEN_CLOCK_TOLERANCE_NS = 1_000_000_000
REORDER_NS = 5_000_000_000
MAX_PENDING_PLAYBACK = 16
CLOSING_GRACE_NS = 5_000_000_000
TURN_LIFETIME_NS = 120_000_000_000
PLAYBACK_STAGES = frozenset({"playback_start", "playback_end"})
PRE_ROLL_STAGES = frozenset({"wake_detected", "mic_open"})

type DeviceConversion = Callable[[DeviceEvent], tuple[TimingEvent, Callable[[], None]]]


class WrongOwnerError(ValueError):
    def __init__(self) -> None:
        super().__init__("wrong_owner")


class CredentialStateError(RuntimeError):
    def __init__(self) -> None:
        super().__init__("device credential state unknown; restart required")


class TurnLimitError(ValueError):
    pass


class RecordSizeError(ValueError):
    pass


SPEAKER_NAME_DROPS: Counter[str] = Counter(
    dict.fromkeys(
        ("stage", "type", "empty", "control", "whitespace", "bound", "encoding"), 0
    )
)


def safe_speaker_name(value: object, stage: str) -> str | None:
    reason = ""
    if stage != "speaker_result":
        reason = "stage"
    elif not isinstance(value, str):
        reason = "type"
    else:
        value = unicodedata.normalize("NFC", value)
        if not value:
            reason = "empty"
        elif any(unicodedata.category(c) == "Cc" for c in value):
            reason = "control"
        elif value != value.strip():
            reason = "whitespace"
        else:
            try:
                if len(value) > 64 or len(value.encode("utf-8")) > 256:
                    reason = "bound"
            except UnicodeEncodeError:
                reason = "encoding"
        if not reason:
            return value
    SPEAKER_NAME_DROPS[reason] += 1
    return None


def safe_data(event: TimingEvent, transcript: bool = False) -> dict[str, object]:
    data: dict[str, object] = {}
    fields = set(EVENT_CODES.get(event.stage, {})) | EVENT_NUMBERS.get(
        event.stage, frozenset()
    )
    if event.stage.startswith("tts_"):
        fields.add("request")
    if event.stage == "end_decision" and event.source != "server":
        fields.discard("end_sample")
    for key in fields:
        if key in event.data:
            data[key] = event.data[key]
    if event.stage == "stt_final" and event.data.get("replaced") is True:
        data["replaced"] = True
    if event.stage == "speaker_result" and event.data.get("reason") == "no_command":
        data["reason"] = "no_command"
    if event.stage == "mic_open" and "pre_roll_ms" in event.data:
        data["pre_roll_ms"] = event.data["pre_roll_ms"]
    for key in ("part", "destination", "provider", "name", "original_stage"):
        value = event.data.get(key)
        if key == "name":
            if key in event.data:
                name = safe_speaker_name(value, event.stage)
                if name is not None:
                    data[key] = name
            continue
        if not isinstance(value, str):
            continue
        if key == "part" and value not in {"stt", "tts"}:
            continue
        if key == "destination" and value not in {"local", "cloud"}:
            continue
        if key == "original_stage" and value not in STAGES:
            continue
        try:
            identifier(value)
        except ValueError:
            continue
        data[key] = value
    distance = event.data.get("distance")
    if (
        isinstance(distance, (float, int))
        and not isinstance(distance, bool)
        and 0 <= distance <= 2
    ):
        data["distance"] = distance
    text = event.data.get("transcript")
    if transcript and event.stage == "stt_final" and isinstance(text, str):
        data["transcript"] = text
    return data


def reply_marker(event: TimingEvent) -> bool:
    return (
        event.stage == "stt_final_received"
        or (event.stage == "stt_final" and event.source == "integration")
        or (
            event.stage == "satellite_state" and event.data.get("state") == "responding"
        )
        or event.stage.startswith("tts_")
    )


def committed_state(
    row: tuple[int, str] | None, active: Credential
) -> tuple[int, str] | None:
    if row is not None:
        return row
    if active.epoch == 0:
        # A device that never rotated has no row: keep its legacy key.
        return 0, fingerprint(active.secret)
    # A file epoch without a row can come from a database restored from an
    # older backup. Its replay state can then belong to a different key.
    return None


def start_decision(
    committed: tuple[int, str] | None,
    active: Credential,
    pending: dict[str, Any] | None,
) -> str:
    """Give the start result for one device: promote, drop, keep, or refuse."""
    if pending is not None and committed == (
        pending["epoch"],
        fingerprint(bytes.fromhex(pending["secret"])),
    ):
        return "promote"
    if committed != (active.epoch, fingerprint(active.secret)):
        return "credential_state_mismatch"
    return "keep" if pending is None else "drop"


def committed_lookup(
    connection: sqlite3.Connection, device: str, active: Credential
) -> tuple[int, str] | None:
    """Read the committed state of one device with the SQL of the start."""
    # The comparison uses the collation of the device column, so the start and
    # the credential check must use this same parameterized statement.
    row = connection.execute(
        "SELECT epoch, fingerprint FROM credential_state WHERE device=?",
        (device,),
    ).fetchone()
    return committed_state(None if row is None else (int(row[0]), str(row[1])), active)


def read_committed_states(
    path: Path, registry: Registry
) -> tuple[dict[str, tuple[int, str] | None], set[str]]:
    """Give the committed state of each device and each stored fingerprint.

    The database files do not change.
    """
    states = {
        device: committed_state(None, active)
        for device, active in registry.credentials.items()
    }
    # SQLite opens the destination of a symbolic link and finds the journal
    # files beside that destination, so the check uses the same files.
    source = Path(os.path.realpath(path))
    # Each read-only open can still make or rebuild a "-shm" file. A private
    # copy with the usual connection gets the usual WAL and journal recovery,
    # and the original files do not change.
    with tempfile.TemporaryDirectory(prefix="assist-live-check-") as scratch:
        copy = Path(scratch) / "turns.sqlite3"
        for suffix in ("", "-wal", "-shm", "-journal"):
            # Only a missing file is absent. A different read error, for
            # example no permission, must not hide stored credential rows.
            try:
                shutil.copyfile(f"{source}{suffix}", f"{copy}{suffix}")
            except FileNotFoundError:
                if not suffix:
                    return states, set()
        connection = connect(copy)
        try:
            try:
                digests = {
                    str(digest)
                    for (digest,) in connection.execute(
                        "SELECT fingerprint FROM credential_state"
                    )
                }
            except sqlite3.OperationalError as error:
                # The start makes this table when it is not there: no rows.
                if str(error) != "no such table: credential_state":
                    raise
                return states, set()
            for device, active in registry.credentials.items():
                states[device] = committed_lookup(connection, device, active)
        finally:
            connection.close()
    return states, digests


def check_credentials(data: Path) -> list[tuple[str, str]]:
    """Give each satellite that the start would change or refuse, with the cause.

    A satellite label that is not safe to show becomes "device N", with the
    position of the device in the credential file.
    """
    registry = Registry.load(data / "registry.json")
    states, digests = read_committed_states(data / "turns.sqlite3", registry)
    # The file is not validated when it loads, so a label can hold any text,
    # also a key that is in a different field. A label that contains a
    # credential value or a fingerprint is not shown.
    hidden = set(digests) | set(registry.tokens)
    for device, row in registry.devices.items():
        active = registry.credentials[device]
        hidden.update((active.secret.hex(), fingerprint(active.secret)))
        if isinstance(pending := row.get("pending"), dict):
            secret = str(pending.get("secret", ""))
            hidden.add(secret)
            with contextlib.suppress(ValueError):
                hidden.add(fingerprint(bytes.fromhex(secret)))
    hidden = {value.lower() for value in hidden if value}
    faults: list[tuple[str, str]] = []
    for position, (device, row) in enumerate(registry.devices.items(), start=1):
        active = registry.credentials[device]
        try:
            label = identifier(active.satellite)
            valid = True
        except ValueError:
            valid = False
        if valid and not any(value in label.lower() for value in hidden):
            name = label
        else:
            name = f"device {position}"
        decision = start_decision(states[device], active, row.get("pending"))
        if decision != "keep":
            # Only a start of this version promotes or removes a pending entry.
            # An earlier version ignores the entry and uses the previous key.
            reason = "pending" if decision in {"promote", "drop"} else decision
            faults.append(
                (name, reason if valid else f"{reason} (invalid satellite id)")
            )
        elif not valid:
            faults.append((name, "invalid satellite id"))
    return sorted(faults)


class SQLiteStore:
    def __init__(
        self,
        path: Path,
        *,
        record_transcripts: bool = False,
        retention_days: int = 30,
        now_ns: Callable[[], int] = time.time_ns,
    ) -> None:
        if type(retention_days) is not int or retention_days <= 0:
            raise ValueError("invalid retention")
        self.path = path
        self.record_transcripts = record_transcripts
        self.retention_ns = retention_days * 86_400_000_000_000
        self.now_ns = now_ns
        self.last_retention_ns: int | None = None
        self.invalid_rows: Counter[tuple[str, str]] = Counter()
        self.removed_parents: Counter[str] = Counter()
        self.transcript_omissions: Counter[str] = Counter()
        self.removed_conversation_ids: Counter[str] = Counter()
        self.wrong_owners: Counter[str] = Counter()
        self.turn_limits: Counter[tuple[str, str]] = Counter()
        self.changed = asyncio.Event()
        self.change_generation = 0
        self.device_write_failed = False
        self.replay_write_failed = False
        self.loop: asyncio.AbstractEventLoop | None = None
        self.writer = ThreadPoolExecutor(
            max_workers=1, thread_name_prefix="timing-writer"
        )
        try:
            self.writer.submit(self._initialize).result()
        except BaseException:
            self.writer.shutdown(wait=True)
            raise

    def _initialize(self) -> None:
        self.connection = connect(self.path)
        try:
            self.replay = SQLiteReplayStore(self.path, connection=self.connection)
            self._initialize_schema()
        except BaseException:
            self.connection.close()
            raise

    def _initialize_schema(self) -> None:
        self.connection.executescript("""
            CREATE TABLE IF NOT EXISTS turns (
                turn_id TEXT PRIMARY KEY, satellite TEXT NOT NULL,
                payload TEXT NOT NULL, opened_ns INTEGER NOT NULL,
                status TEXT NOT NULL, closed_ns INTEGER
            );
            CREATE INDEX IF NOT EXISTS turns_satellite ON turns(satellite, status);
            CREATE INDEX IF NOT EXISTS turns_satellite_opened
                ON turns(satellite, opened_ns);
            CREATE INDEX IF NOT EXISTS turns_opened ON turns(opened_ns);
            CREATE INDEX IF NOT EXISTS turns_status ON turns(status, opened_ns);
            CREATE TABLE IF NOT EXISTS turn_terminal (
                turn_id TEXT PRIMARY KEY, status TEXT NOT NULL,
                reason TEXT NOT NULL, changed_ns INTEGER NOT NULL
            );
            CREATE TRIGGER IF NOT EXISTS turn_terminal_cleanup AFTER DELETE ON turns
            BEGIN
                DELETE FROM turn_terminal WHERE turn_id=old.turn_id;
            END;
            CREATE TABLE IF NOT EXISTS events (
                event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                satellite TEXT NOT NULL, turn_id TEXT, utc_ns INTEGER NOT NULL,
                payload TEXT NOT NULL, stored_ns INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS events_satellite ON events(satellite, event_id);
            CREATE INDEX IF NOT EXISTS events_stored ON events(stored_ns);
            CREATE INDEX IF NOT EXISTS events_turn ON events(turn_id, event_id);
            CREATE INDEX IF NOT EXISTS events_stage
                ON events(json_extract(payload, '$.stage'), satellite);
            CREATE TABLE IF NOT EXISTS counters (
                satellite TEXT PRIMARY KEY, events_total INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS pending (
                pending_id INTEGER PRIMARY KEY, satellite TEXT NOT NULL,
                arrival_ns INTEGER NOT NULL, payload TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS pending_satellite ON pending(satellite);
            CREATE INDEX IF NOT EXISTS pending_arrival ON pending(arrival_ns);
            CREATE TABLE IF NOT EXISTS pending_playback (
                pending_id INTEGER PRIMARY KEY, satellite TEXT NOT NULL,
                turn_id TEXT NOT NULL, arrival_ns INTEGER NOT NULL,
                payload TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS pending_playback_turn
                ON pending_playback(turn_id);
            CREATE INDEX IF NOT EXISTS pending_playback_arrival
                ON pending_playback(arrival_ns);
            CREATE INDEX IF NOT EXISTS pending_playback_satellite
                ON pending_playback(satellite);
            CREATE TABLE IF NOT EXISTS device_events (
                device TEXT NOT NULL, boot TEXT NOT NULL, seq TEXT NOT NULL,
                payload TEXT NOT NULL, stored_ns INTEGER NOT NULL,
                UNIQUE(device, boot, seq)
            );
            CREATE INDEX IF NOT EXISTS device_events_stored ON device_events(stored_ns);
            CREATE TABLE IF NOT EXISTS credential_state (
                device TEXT PRIMARY KEY, epoch INTEGER NOT NULL,
                fingerprint TEXT NOT NULL
            );
        """)
        with self.connection:
            self.connection.execute("BEGIN IMMEDIATE")
            self._mark_terminal(
                "startup", self.now_ns(), "status IN ('open','closing')"
            )

    async def _call[T](self, function: Callable[..., T], *args: object) -> T:
        self.loop = asyncio.get_running_loop()
        return await self.loop.run_in_executor(self.writer, function, *args)

    def _notify(self) -> None:
        if self.loop is not None:
            self.loop.call_soon_threadsafe(self._publish_change)

    def _publish_change(self) -> None:
        self.change_generation += 1
        self.changed.set()

    async def configure_registry(self, registry: Registry) -> None:
        await self._call(self._configure_registry, registry)

    def _configure_registry(self, registry: Registry) -> None:
        registry.replay_store = self.replay
        for device in registry.devices:
            self._resolve_credential(registry, device)
            if state := self.replay.load_replay(device):
                registry.replay[device] = state

    def _committed(self, device: str, active: Credential) -> tuple[int, str] | None:
        return committed_lookup(self.connection, device, active)

    def _resolve_credential(self, registry: Registry, device: str) -> None:
        pending = registry.devices[device].get("pending")
        active = registry.credentials[device]
        decision = start_decision(self._committed(device, active), active, pending)
        if decision == "promote" and pending is not None:
            registry._publish(
                device, bytes.fromhex(pending["secret"]), pending["epoch"]
            )
            try:
                registry._promote_pending(device)
            except OSError:
                self._refuse(registry, device, "credential_file_write_failed")
        elif decision == "credential_state_mismatch":
            self._refuse(registry, device, decision)
        elif decision == "drop":
            try:
                registry._drop_pending(device)
            except OSError:
                self._refuse(registry, device, "credential_file_write_failed")

    def _refuse(self, registry: Registry, device: str, reason: str) -> None:
        # An earlier server version reads only the "secret" field, so a pending
        # entry that stays on disk must keep the device out of service.
        registry._block(device)
        LOGGER.error("%s: device events are refused", reason)

    def _promote(self, registry: Registry, device: str) -> None:
        try:
            registry._promote_pending(device)
        except OSError:
            LOGGER.error("credential file promotion failed; the next start retries")

    async def rotate(self, registry: Registry, device: str, secret: bytes) -> None:
        await self._call(self._rotate, registry, device, secret)

    def _rotate(self, registry: Registry, device: str, secret: bytes) -> None:
        if registry.replay_store is not self.replay:
            raise ValueError("registry must use this store")
        registry._check_rotation(device, secret)
        active = registry.credentials[device]
        if active.blocked or self._committed(device, active) != (
            active.epoch,
            fingerprint(active.secret),
        ):
            raise CredentialStateError()
        epoch = active.epoch + 1
        previous = (active.epoch, fingerprint(active.secret))
        new = (epoch, fingerprint(secret))
        # The file gets the new key as a pending entry before the store changes.
        # The store row is the only authority for which entry is active.
        registry._write_pending(device, secret, epoch)
        try:
            self._commit_rotation(device, *new)
        except Exception:
            # A COMMIT error does not show the result: SQLite can recover a
            # written commit frame later. Read the result from a new connection.
            committed = self._recover_committed(registry, device, active)
            if committed == previous:
                try:
                    registry._drop_pending(device)
                except OSError:
                    LOGGER.error(
                        "pending credential removal failed; the next start retries"
                    )
                raise
            if committed != new:
                registry._block(device)
                LOGGER.error("credential_state_mismatch: device events are refused")
                raise CredentialStateError() from None
            LOGGER.warning("credential rotation committed after a commit error")
        try:
            registry._publish(device, secret, epoch)
        except Exception:
            registry._block(device)
            LOGGER.error("credential_publish_failed: device events are refused")
            raise
        self._promote(registry, device)
        self.device_write_failed = False

    def _commit_rotation(self, device: str, epoch: int, digest: str) -> None:
        previous = int(self.connection.execute("PRAGMA synchronous").fetchone()[0])
        # The rotation must stay after an electrical supply failure, because the
        # registry file already holds the pending key.
        self.connection.execute("PRAGMA synchronous=FULL")
        try:
            with self.connection:
                self.connection.execute("BEGIN IMMEDIATE")
                self.replay.clear_replay(device)
                self.connection.execute(
                    "DELETE FROM device_events WHERE device=?", (device,)
                )
                self.connection.execute(
                    "INSERT INTO credential_state VALUES(?,?,?) "
                    "ON CONFLICT(device) DO UPDATE SET "
                    "epoch=excluded.epoch, fingerprint=excluded.fingerprint",
                    (device, epoch, digest),
                )
        finally:
            with contextlib.suppress(sqlite3.Error):
                self.connection.execute(f"PRAGMA synchronous={previous}")

    def _recover_committed(
        self, registry: Registry, device: str, active: Credential
    ) -> tuple[int, str] | None:
        try:
            with contextlib.suppress(sqlite3.Error):
                self.connection.close()
            # SQLite runs WAL recovery when the next connection opens.
            self.connection = connect(self.path)
            self.replay.connection = self.connection
            committed = self._committed(device, active)
        except (sqlite3.Error, OSError, MemoryError) as error:
            registry._block(device)
            self.device_write_failed = True
            LOGGER.error(
                "credential_state_unknown: device events are refused; restart required"
            )
            raise CredentialStateError() from error
        return committed

    async def accept_device(
        self,
        registry: Registry,
        device: DeviceEvent,
        convert: DeviceConversion,
    ) -> bool:
        return await self._call(self._accept_device, registry, device, convert)

    def _accept_device(
        self,
        registry: Registry,
        device: DeviceEvent,
        convert: DeviceConversion,
    ) -> bool:
        name = device.event["device"]
        original = registry.replay[name]
        try:
            with self.connection:
                self.connection.execute("BEGIN IMMEDIATE")
                committed = self.connection.execute(
                    "SELECT epoch FROM credential_state WHERE device=?", (name,)
                ).fetchone()
                # A writer that authenticated with a replaced key must not add
                # rows after the rotation cleared them.
                if device.credential_epoch != (committed[0] if committed else 0):
                    return False
                if not registry.accept_sequence(
                    name,
                    device.event["boot"],
                    device.event["seq"],
                    credential_epoch=device.credential_epoch,
                ):
                    return False
                self.connection.execute(
                    "INSERT INTO device_events VALUES(?,?,?,?,?)",
                    (
                        name,
                        str(device.event["boot"]),
                        str(device.event["seq"]),
                        "",
                        self.now_ns(),
                    ),
                )
                # Reserve the unique key before the clock prepares a sample.
                event, commit_conversion = convert(device)
                self.connection.execute(
                    "UPDATE device_events SET payload=? "
                    "WHERE device=? AND boot=? AND seq=?",
                    (
                        self._encode(event),
                        name,
                        str(device.event["boot"]),
                        str(device.event["seq"]),
                    ),
                )
                self._append_device_rows(event, device.arrival_ns)
        except Exception as error:
            registry.replay[name] = original
            if isinstance(error, OSError):
                LOGGER.error("device event persistence failed")
                self.replay_write_failed = True
                return False
            if (
                isinstance(error, sqlite3.Error)
                and getattr(error, "sqlite_errorcode", None)
                != sqlite3.SQLITE_CONSTRAINT_UNIQUE
            ):
                self.device_write_failed = True
            if isinstance(error, (sqlite3.Error, ValueError, TypeError, OverflowError)):
                return False
            raise
        commit_conversion()
        self.device_write_failed = False
        self.replay_write_failed = False
        self._notify()
        return True

    def _encode(self, event: TimingEvent) -> str:
        row = json.dumps(asdict(event), separators=(",", ":"), allow_nan=False)
        # The envelope also has a cursor and version within the protocol bound.
        if len(row.encode()) > MAX_CONTROL - 128:
            raise RecordSizeError("stored record too large")
        return row

    def _bad_row(self, satellite: str, kind: str, error: Exception) -> None:
        self.invalid_rows[satellite, kind] += 1
        LOGGER.warning(
            "invalid stored row kind=%s error=%s", kind, type(error).__name__
        )

    def _decode_event(
        self, raw: str, satellite: str, kind: str = "event"
    ) -> TimingEvent | None:
        try:
            event = TimingEvent(**json.loads(raw))
            if event.satellite != satellite:
                raise ValueError("stored satellite mismatch")
            self._encode(event)
            return event
        except ROW_ERRORS as error:
            self._bad_row(satellite, kind, error)
            return None

    def _decode_turn(
        self,
        raw: str,
        satellite: str,
        *,
        received: bool = False,
        count_errors: bool = True,
    ) -> TurnOpen | None:
        try:
            value = json.loads(raw)
            if not isinstance(value, dict):
                raise ValueError("stored turn object required")
            value.pop("late_open", None)
            parent = value.pop("received_parent_turn_id", value.get("parent_turn_id"))
            opened = value.pop("requested_opened_utc_ns", value.get("opened_utc_ns"))
            if opened is not None:
                stored_integer(opened)
            try:
                turn = TurnOpen(**value)
            except ConversationIdError:
                value["conversation_id"] = None
                turn = TurnOpen(**value)
                if count_errors:
                    self.removed_conversation_ids[satellite] += 1
            if turn.satellite != satellite:
                raise ValueError("stored satellite mismatch")
            request = replace(turn, parent_turn_id=parent, opened_utc_ns=opened)
            return request if received else turn
        except ROW_ERRORS as error:
            if count_errors:
                self._bad_row(satellite, "turn", error)
            return None

    def _unmatched(self, event: TimingEvent) -> TimingEvent:
        data = {**event.data, "original_stage": event.stage}
        data.pop("pre_roll_ms", None)
        event = replace(
            event, turn_id=None, source="server", stage="unmatched", data=data
        )
        return replace(event, data=safe_data(event))

    def _insert(self, event: TimingEvent) -> bool:
        stored_integer(event.t_utc_ns)
        if event.source == "device" and event.turn_id is not None:
            duplicate = self.connection.execute(
                "SELECT 1 FROM events WHERE turn_id=? "
                "AND json_extract(payload,'$.stage')=? LIMIT 1",
                (event.turn_id, event.stage),
            ).fetchone()
            if duplicate is not None:
                return self._insert(self._unmatched(event))
        transcript_omitted = False
        try:
            payload = self._encode(event)
        except RecordSizeError:
            if event.stage != "stt_final" or "transcript" not in event.data:
                raise
            data = {**event.data, "transcript_omitted": True}
            del data["transcript"]
            payload = self._encode(replace(event, data=data))
            transcript_omitted = True
        if event.turn_id is not None:
            count, size = self.connection.execute(
                "SELECT count(*),coalesce(sum(length(CAST(payload AS BLOB))),0) "
                "FROM events WHERE turn_id=?",
                (event.turn_id,),
            ).fetchone()
            limit = ""
            if count >= MAX_TURN_EVENTS:
                limit = "turn_event_limit"
            elif size + len(payload.encode()) > MAX_TURN_EVENT_BYTES:
                limit = "turn_size_limit"
            if limit:
                self.turn_limits[event.satellite, limit] += 1
                raise TurnLimitError(limit)
            now = self.now_ns()
            self._mark_terminal(
                "timeout",
                now,
                "turn_id=? AND status='open' AND opened_ns<=?",
                (event.turn_id, now - TURN_LIFETIME_NS),
            )
            self._refresh_status(event.turn_id)
        self.connection.execute(
            "INSERT INTO events(satellite,turn_id,utc_ns,payload,stored_ns) "
            "VALUES(?,?,?,?,?)",
            (
                event.satellite,
                event.turn_id,
                event.t_utc_ns,
                payload,
                self.now_ns(),
            ),
        )
        self.connection.execute(
            "INSERT INTO counters VALUES(?,1) ON CONFLICT(satellite) DO UPDATE "
            "SET events_total=events_total+1",
            (event.satellite,),
        )
        if event.turn_id and event.stage == "turn_superseded":
            self._mark_terminal(
                "superseded_marker",
                self.now_ns(),
                "turn_id=? AND status='open'",
                (event.turn_id,),
            )
        if event.turn_id:
            self._refresh_status(event.turn_id)
        return transcript_omitted

    def _finish(self, turn_id: str, status: str, reason: str) -> None:
        self._mark_terminal(
            reason,
            self.now_ns(),
            "turn_id=? AND status IN ('open','closing')",
            (turn_id,),
            status=status,
        )

    def _mark_terminal(
        self,
        reason: str,
        now: int,
        where: str,
        args: tuple[object, ...] = (),
        *,
        status: str = "incomplete",
    ) -> None:
        turns = self.connection.execute(
            f"UPDATE turns SET status=? WHERE {where} RETURNING turn_id",
            (status, *args),
        ).fetchall()
        self._write_terminal(turns, status, reason, now)

    def _write_terminal(
        self, turns: list[tuple[str]], status: str, reason: str, now: int
    ) -> None:
        self.connection.executemany(
            "INSERT INTO turn_terminal(turn_id,status,reason,changed_ns) "
            "VALUES(?,?,?,?) ON CONFLICT(turn_id) DO UPDATE SET "
            "status=excluded.status,reason=excluded.reason,changed_ns=excluded.changed_ns",
            ((turn_id, status, reason, now) for (turn_id,) in turns),
        )

    def _turn_events(self, turn_id: str) -> list[TimingEvent]:
        return [
            event
            for raw, satellite in self.connection.execute(
                "SELECT payload,satellite FROM events WHERE turn_id=?", (turn_id,)
            )
            if (event := self._decode_event(raw, satellite)) is not None
        ]

    def _buffer_playback(
        self, event: TimingEvent, arrival_ns: int, turn_id: str
    ) -> None:
        self.connection.execute(
            "INSERT INTO pending_playback(satellite,arrival_ns,payload,turn_id) "
            "VALUES(?,?,?,?)",
            (event.satellite, arrival_ns, self._encode(event), turn_id),
        )
        # Keep room for later pairs when the older candidates cannot match.
        for pending_id, raw in self.connection.execute(
            "SELECT pending_id,payload FROM pending_playback WHERE satellite=? "
            "AND turn_id=? ORDER BY pending_id DESC LIMIT -1 OFFSET ?",
            (event.satellite, turn_id, MAX_PENDING_PLAYBACK),
        ).fetchall():
            overflow = self._decode_event(raw, event.satellite, "pending")
            if overflow is not None:
                self._insert(self._unmatched(overflow))
            self.connection.execute(
                "DELETE FROM pending_playback WHERE pending_id=?", (pending_id,)
            )

    def _match_playback(self, satellite: str, turn_id: str) -> None:
        pending = self.connection.execute(
            "SELECT pending_id,arrival_ns,payload FROM pending_playback "
            "WHERE satellite=? AND turn_id=?",
            (satellite, turn_id),
        ).fetchall()
        if not pending:
            return
        now = self.now_ns()
        row = self.connection.execute(
            "SELECT payload,status,opened_ns FROM turns WHERE turn_id=?", (turn_id,)
        ).fetchone()
        active = (
            row is not None and row[1] == "open" and row[2] > now - TURN_LIFETIME_NS
        )
        turn = self._decode_turn(row[0], satellite) if active else None
        events = self._turn_events(turn_id) if turn is not None else []
        boundary = None
        if turn is not None:
            if turn.turn_type == "tts_only":
                # Device clock estimates can put a buffered start before the HA open.
                boundary = row[2] - REORDER_NS - 1
            else:
                earliest = min(
                    (e.t_utc_ns for e in events if reply_marker(e)), default=None
                )
                if earliest is not None:
                    boundary = max(earliest, row[2] - 1)
        start = min(
            (
                e.t_utc_ns
                for e in events
                if e.stage == "playback_start"
                and boundary is not None
                and e.t_utc_ns > boundary
            ),
            default=None,
        )
        candidates = []
        for pending_id, arrival, raw in pending:
            event = self._decode_event(raw, satellite, "pending")
            if event is None or turn is None or arrival <= now - REORDER_NS:
                if event is not None:
                    self._insert(self._unmatched(event))
                self.connection.execute(
                    "DELETE FROM pending_playback WHERE pending_id=?", (pending_id,)
                )
            else:
                candidates.append((event, pending_id))
        # Use event time because the device can send the end before the start.
        candidates.sort(
            key=lambda item: (item[0].t_utc_ns, item[0].stage == "playback_end")
        )
        closed = False
        for event, pending_id in candidates:
            is_start = event.stage == "playback_start"
            eligible = (
                boundary is not None
                and event.t_utc_ns > boundary
                and (is_start or (start is not None and event.t_utc_ns >= start))
            )
            if not closed and not eligible:
                continue
            if closed or (is_start and start is not None):
                self._insert(self._unmatched(event))
            else:
                try:
                    self._insert(replace(event, turn_id=turn_id))
                except TurnLimitError:
                    self._insert(self._unmatched(event))
                else:
                    if is_start:
                        start = event.t_utc_ns
                    else:
                        self.connection.execute(
                            "UPDATE turns SET status='closing',closed_ns=? "
                            "WHERE turn_id=? AND status='open'",
                            (self.now_ns(), turn_id),
                        )
                        self._refresh_status(turn_id)
                        closed = True
            self.connection.execute(
                "DELETE FROM pending_playback WHERE pending_id=?", (pending_id,)
            )

    def _refresh_status(self, turn_id: str) -> None:
        row = self.connection.execute(
            "SELECT payload,status,closed_ns,satellite FROM turns WHERE turn_id=?",
            (turn_id,),
        ).fetchone()
        if row is None or row[1] != "closing":
            return
        turn = self._decode_turn(row[0], row[3])
        if turn is None:
            self._finish(turn_id, "incomplete", "invalid_turn")
            return
        stages = {event.stage for event in self._turn_events(turn_id)}
        tts_required = turn.turn_type == "tts_only" or any(
            stage.startswith("tts_") for stage in stages
        )
        expected = set(PLAYBACK_STAGES)
        if tts_required:
            expected.update(("tts_first_text", "tts_first_byte"))
        if turn.turn_type == "voice":
            expected |= {
                "wake_detected",
                "mic_open",
                "speech_start",
                "end_decision",
                "stt_final",
            }
        expired = row[2] <= self.now_ns() - CLOSING_GRACE_NS
        # A turn with no TTS yet can get delayed synthesis timing during grace.
        if expected <= stages and (tts_required or expired):
            reason = "required_stages" if tts_required else "playback_without_tts"
            self._finish(turn_id, "complete", reason)
        elif expired:
            self._finish(turn_id, "incomplete", "missing_stages")

    def _maintain(self) -> None:
        now = self.now_ns()
        self._mark_terminal(
            "timeout",
            now,
            "status='open' AND opened_ns<=?",
            (now - TURN_LIFETIME_NS,),
        )
        for (turn_id,) in self.connection.execute(
            "SELECT turn_id FROM turns WHERE status='closing'"
        ).fetchall():
            self._refresh_status(turn_id)
        expired = False
        for table in ("pending", "pending_playback"):
            entries = self.connection.execute(
                f"SELECT pending_id,payload,satellite FROM {table} WHERE arrival_ns<=? "
                "ORDER BY arrival_ns,pending_id",
                (now - REORDER_NS,),
            ).fetchall()
            for pending_id, raw, satellite in entries:
                event = self._decode_event(raw, satellite, "pending")
                if event is not None:
                    self._insert(self._unmatched(event))
                self.connection.execute(
                    f"DELETE FROM {table} WHERE pending_id=?", (pending_id,)
                )
            expired = expired or bool(entries)
        if expired:
            self._notify()

    async def maintain(self) -> None:
        await self._call(self._maintain_transaction)

    def _maintain_transaction(self) -> None:
        now = self.now_ns()
        retention_due = (
            self.last_retention_ns is None
            or now - self.last_retention_ns >= 60_000_000_000
        )
        with self.connection:
            self.connection.execute("BEGIN IMMEDIATE")
            self._maintain()
            if retention_due:
                cutoff = now - self.retention_ns
                self.connection.execute(
                    "DELETE FROM events WHERE stored_ns<?", (cutoff,)
                )
                self.connection.execute(
                    "DELETE FROM turns WHERE opened_ns<?", (cutoff,)
                )
                self.connection.execute(
                    "DELETE FROM device_events WHERE stored_ns<?", (cutoff,)
                )
        self.device_write_failed = False
        if retention_due:
            self.connection.execute("PRAGMA wal_checkpoint(PASSIVE)")
            self.last_retention_ns = now

    async def open_turn(self, turn: TurnOpen) -> None:
        await self._call(self._open_turn, turn)

    def _open_turn(self, turn: TurnOpen) -> None:
        removal = None
        with self.connection:
            self.connection.execute("BEGIN IMMEDIATE")
            existing = self.connection.execute(
                "SELECT payload,satellite FROM turns WHERE turn_id=?", (turn.turn_id,)
            ).fetchone()
            if existing is not None:
                # A retry must not run maintenance or change read counters.
                if (
                    self._decode_turn(
                        existing[0], existing[1], received=True, count_errors=False
                    )
                    == turn
                ):
                    return
                raise TurnExistsError("turn_conflict")
            now = self.now_ns()
            opened = turn.opened_utc_ns if turn.opened_utc_ns is not None else now
            stored_integer(opened)
            if opened < now - self.retention_ns:
                raise ValueError("late_open_too_old")
            if opened > now + OPEN_CLOCK_TOLERANCE_NS:
                raise ValueError("late_open_in_future")
            self._maintain()
            # Keep received values because parent removal and server time lose them.
            received_parent = turn.parent_turn_id
            requested_opened = turn.opened_utc_ns
            if turn.parent_turn_id is not None:
                parent = self.connection.execute(
                    "SELECT satellite FROM turns WHERE turn_id=?",
                    (turn.parent_turn_id,),
                ).fetchone()
                if parent is None or parent[0] != turn.satellite:
                    removal = "absent" if parent is None else "other_satellite"
                    turn = replace(turn, parent_turn_id=None)
            superseded = (
                self.connection.execute(
                    "SELECT 1 FROM turns WHERE satellite=? AND opened_ns>? LIMIT 1",
                    (turn.satellite, opened),
                ).fetchone()
                is not None
            )
            if not superseded:
                self._mark_terminal(
                    "newer_open",
                    now,
                    "satellite=? AND status='open'",
                    (turn.satellite,),
                )
            late_open = (
                superseded
                or self.connection.execute(
                    "SELECT 1 FROM events WHERE turn_id=? AND satellite=? LIMIT 1",
                    (turn.turn_id, turn.satellite),
                ).fetchone()
                is not None
            )
            self.connection.execute(
                "INSERT INTO turns VALUES(?,?,?,?,?,NULL)",
                (
                    turn.turn_id,
                    turn.satellite,
                    json.dumps(
                        {
                            **asdict(turn),
                            "opened_utc_ns": opened,
                            "late_open": late_open,
                            "received_parent_turn_id": received_parent,
                            "requested_opened_utc_ns": requested_opened,
                        }
                    ),
                    opened,
                    "incomplete" if superseded else "open",
                ),
            )
            if superseded:
                self._write_terminal(
                    [(turn.turn_id,)], "incomplete", "stale_admission", now
                )
            else:
                pending = self.connection.execute(
                    "SELECT pending_id,arrival_ns,payload FROM pending "
                    "WHERE satellite=? ORDER BY pending_id",
                    (turn.satellite,),
                ).fetchall()
                pending_preopen_mic = False
                for pending_id, arrival, raw in pending:
                    event = self._decode_event(raw, turn.satellite, "pending")
                    if event is not None:
                        if event.stage in PLAYBACK_STAGES:
                            self._buffer_playback(event, arrival, turn.turn_id)
                        elif (
                            event.stage in PRE_ROLL_STAGES
                            and event.t_utc_ns < opened - REORDER_NS
                        ):
                            self._insert(self._unmatched(event))
                        elif event.stage == "mic_open" and event.t_utc_ns < opened:
                            pending_preopen_mic = True
                            continue
                        else:
                            try:
                                self._insert(replace(event, turn_id=turn.turn_id))
                            except TurnLimitError:
                                self._insert(self._unmatched(event))
                    self.connection.execute(
                        "DELETE FROM pending WHERE pending_id=?", (pending_id,)
                    )
                if pending_preopen_mic:
                    self._attach_pending_preopen_mics(turn.satellite, turn.turn_id, now)
                self._match_playback(turn.satellite, turn.turn_id)
        self.device_write_failed = False
        if removal is not None:
            self.removed_parents[turn.satellite] += 1
            LOGGER.info("turn parent removed: %s", removal)
        self._notify()

    def _sanitize(self, event: TimingEvent) -> TimingEvent:
        enabled = False
        if event.turn_id is not None:
            row = self.connection.execute(
                "SELECT satellite,payload FROM turns WHERE turn_id=?", (event.turn_id,)
            ).fetchone()
            if row is None or row[0] != event.satellite:
                raise ValueError("turn satellite mismatch")
            turn = self._decode_turn(row[1], event.satellite)
            if turn is None:
                raise ValueError("invalid stored turn")
            enabled = self.record_transcripts and turn.record_transcripts
        part = "tts" if event.stage.startswith("tts_") else "stt"
        fallback = (
            event.turn_id is not None
            and self.connection.execute(
                "SELECT 1 FROM events WHERE turn_id=? "
                "AND json_extract(payload,'$.stage')='fallback_used' "
                "AND json_extract(payload,'$.data.part')=? LIMIT 1",
                (event.turn_id, part),
            ).fetchone()
            is not None
        )
        owner = STAGE_OWNERS[event.stage]["fallback" if fallback else "server"]
        if event.source != owner:
            self.wrong_owners[event.satellite] += 1
            raise WrongOwnerError()
        return replace(event, data=safe_data(event, enabled))

    async def append(self, event: TimingEvent) -> None:
        await self._call(self._append, event)

    def _append(self, event: TimingEvent) -> None:
        if event.source == "device" and event.turn_id is None:
            self._append_device(event, self.now_ns())
            return
        with self.connection:
            self.connection.execute("BEGIN IMMEDIATE")
            event = self._sanitize(event)
            transcript_omitted = False
            if event.turn_id is not None and event.stage in PLAYBACK_STAGES:
                self._buffer_playback(event, self.now_ns(), event.turn_id)
                self._match_playback(event.satellite, event.turn_id)
            else:
                transcript_omitted = self._insert(event)
                if event.turn_id is not None and reply_marker(event):
                    self._match_playback(event.satellite, event.turn_id)
                if event.turn_id is not None and event.stage == "wake_detected":
                    self._attach_pending_preopen_mics(
                        event.satellite, event.turn_id, self.now_ns()
                    )
        self.device_write_failed = False
        if transcript_omitted:
            self.transcript_omissions[event.satellite] += 1
        self._notify()

    async def append_device(self, event: TimingEvent, arrival_ns: int) -> None:
        await self._call(self._append_device, event, arrival_ns)

    def _append_device(self, event: TimingEvent, arrival_ns: int) -> None:
        if event.source != "device" or event.turn_id is not None:
            raise ValueError("unattached device event required")
        with self.connection:
            self.connection.execute("BEGIN IMMEDIATE")
            self._append_device_rows(event, arrival_ns)
        self.device_write_failed = False
        self._notify()

    def _device_pre_roll_turn(
        self, event: TimingEvent, arrival_ns: int, now: int
    ) -> str | None:
        # The device can report wake before HA opens the pipeline.
        row = self.connection.execute(
            "SELECT t.turn_id FROM turns t WHERE t.satellite=? "
            "AND t.opened_ns>? AND t.opened_ns<=? "
            "AND ((t.status='open' AND t.opened_ns>? AND t.opened_ns-?<?) "
            "OR (t.status='closing' AND t.closed_ns>?)) "
            "AND (?='wake_detected' OR EXISTS ("
            "SELECT 1 FROM events e WHERE e.turn_id=t.turn_id "
            "AND json_extract(e.payload,'$.stage')='wake_detected' "
            "AND e.utc_ns BETWEEN t.opened_ns-? AND ?)) "
            "ORDER BY t.opened_ns LIMIT 1",
            (
                event.satellite,
                event.t_utc_ns,
                min(event.t_utc_ns + REORDER_NS, 2**63 - 1),
                now - TURN_LIFETIME_NS,
                REORDER_NS,
                arrival_ns,
                now - CLOSING_GRACE_NS,
                event.stage,
                REORDER_NS,
                event.t_utc_ns,
            ),
        ).fetchone()
        return row[0] if row is not None else None

    def _attach_pending_preopen_mics(
        self, satellite: str, turn_id: str, now: int
    ) -> None:
        wake = self.connection.execute(
            "SELECT t.opened_ns,min(e.utc_ns) FROM turns t "
            "JOIN events e ON e.turn_id=t.turn_id "
            "WHERE t.turn_id=? AND t.status IN ('open','closing') "
            "AND e.utc_ns>=t.opened_ns-? AND e.utc_ns<t.opened_ns "
            "AND CASE WHEN json_valid(e.payload) "
            "THEN json_extract(e.payload,'$.stage') END='wake_detected' "
            "GROUP BY t.opened_ns",
            (turn_id, REORDER_NS),
        ).fetchone()
        if wake is None:
            return
        opened, wake_ns = wake
        for pending_id, raw in self.connection.execute(
            "SELECT pending_id,payload FROM pending WHERE satellite=? AND arrival_ns>? "
            "AND CASE WHEN json_valid(payload) "
            "THEN json_extract(payload,'$.stage') END='mic_open' ORDER BY pending_id",
            (satellite, now - REORDER_NS),
        ).fetchall():
            mic = self._decode_event(raw, satellite, "pending")
            if mic is None or not wake_ns <= mic.t_utc_ns < opened:
                continue
            try:
                self._insert(replace(mic, turn_id=turn_id))
            except TurnLimitError:
                self._insert(self._unmatched(mic))
            self.connection.execute(
                "DELETE FROM pending WHERE pending_id=?", (pending_id,)
            )

    def _append_device_rows(self, event: TimingEvent, arrival_ns: int) -> None:
        stored_integer(arrival_ns)
        stored_integer(event.t_utc_ns)
        now = self.now_ns()
        row = self.connection.execute(
            "SELECT turn_id,opened_ns FROM turns "
            "WHERE satellite=? AND status='open' AND opened_ns>? "
            "ORDER BY opened_ns DESC LIMIT 1",
            (event.satellite, now - TURN_LIFETIME_NS),
        ).fetchone()
        if row is not None and row[1] >= arrival_ns + REORDER_NS:
            row = None
        event = replace(event, data=safe_data(event))
        if event.stage in PRE_ROLL_STAGES and (row is None or event.t_utc_ns < row[1]):
            pre_roll = self._device_pre_roll_turn(event, arrival_ns, now)
            if pre_roll is not None:
                self._insert(replace(event, turn_id=pre_roll))
                if event.stage == "wake_detected":
                    self._attach_pending_preopen_mics(event.satellite, pre_roll, now)
                return
        if event.stage not in PLAYBACK_STAGES and (
            row is None or event.t_utc_ns < row[1]
        ):
            # Input during playback may be for the next turn before its wake arrives.
            cutoff_stage = (
                "playback_start"
                if event.stage == "wake_detected"
                or (
                    event.stage == "mic_open"
                    and row is not None
                    and event.t_utc_ns >= row[1] - REORDER_NS
                )
                else "playback_end"
            )
            closing = self.connection.execute(
                "SELECT t.turn_id FROM turns t "
                "WHERE t.satellite=? AND t.status='closing' "
                "AND t.closed_ns>? AND t.opened_ns<=? AND EXISTS ("
                "SELECT 1 FROM events e WHERE e.turn_id=t.turn_id AND e.utc_ns>=? "
                "AND json_extract(e.payload,'$.stage')=?) "
                "AND NOT EXISTS (SELECT 1 FROM events e WHERE e.turn_id=t.turn_id "
                "AND json_extract(e.payload,'$.stage')=?) "
                "ORDER BY t.opened_ns DESC LIMIT 1",
                (
                    event.satellite,
                    now - CLOSING_GRACE_NS,
                    event.t_utc_ns,
                    event.t_utc_ns,
                    cutoff_stage,
                    event.stage,
                ),
            ).fetchone()
            if closing is not None:
                self._insert(replace(event, turn_id=closing[0]))
                return
        if (
            row is not None
            and (
                event.stage not in PRE_ROLL_STAGES
                or event.t_utc_ns >= row[1] - REORDER_NS
            )
            and (event.stage != "mic_open" or event.t_utc_ns >= row[1])
        ):
            if event.stage in PLAYBACK_STAGES:
                self._buffer_playback(event, arrival_ns, row[0])
                self._match_playback(event.satellite, row[0])
            else:
                self._insert(replace(event, turn_id=row[0]))
        elif arrival_ns <= now - REORDER_NS:
            self._insert(self._unmatched(event))
        else:
            self.connection.execute(
                "INSERT INTO pending(satellite,arrival_ns,payload) VALUES(?,?,?)",
                (event.satellite, arrival_ns, self._encode(event)),
            )

    async def get_turn(self, turn_id: str) -> TurnRecord | None:
        return await self._call(self._get_turn, turn_id)

    def _get_turn(self, turn_id: str) -> TurnRecord | None:
        self._maintain_transaction()
        row = self.connection.execute(
            "SELECT t.payload,t.status,t.satellite,m.reason,m.changed_ns FROM turns t "
            "LEFT JOIN turn_terminal m ON m.turn_id=t.turn_id AND m.status=t.status "
            "WHERE t.turn_id=?",
            (turn_id,),
        ).fetchone()
        if row is None:
            return None
        turn = self._decode_turn(row[0], row[2])
        if turn is None:
            return None
        payload = json.loads(row[0])
        payload.pop("received_parent_turn_id", None)
        payload.pop("requested_opened_utc_ns", None)
        value: TurnRecord = payload
        value["conversation_id"] = turn.conversation_id
        value["status"] = "open" if row[1] == "closing" else row[1]
        if row[3] is not None:
            value["status_reason"] = row[3]
            value["status_changed_utc_ns"] = row[4]
        value["events"] = [
            json.loads(raw)
            for raw, satellite in self.connection.execute(
                "SELECT payload,satellite FROM events WHERE turn_id=? "
                "ORDER BY event_id",
                (turn_id,),
            )
            if self._decode_event(raw, satellite) is not None
        ]
        value["tts_coverage"] = (
            "observed"
            if row[3] != "playback_without_tts"
            and any(event["stage"].startswith("tts_") for event in value["events"])
            else "not_observed"
        )
        return value

    async def export(
        self, satellite: str, since_utc_ns: int
    ) -> AsyncIterator[dict[str, Any]]:
        await self.maintain()
        cursor = 0
        while row := await self._call(
            self._next_event, satellite, cursor, since_utc_ns
        ):
            cursor = row[0]
            yield {"version": 1, "event_id": cursor, "event": json.loads(row[1])}

    async def events(
        self, satellite: str, after_event_id: int
    ) -> AsyncIterator[dict[str, Any]]:
        while True:
            generation = self.change_generation
            while row := await self._call(
                self._next_event, satellite, after_event_id, 0
            ):
                after_event_id = row[0]
                yield {
                    "version": 1,
                    "event_id": after_event_id,
                    "event": json.loads(row[1]),
                }
            if generation == self.change_generation:
                self.changed.clear()
                await self.changed.wait()

    def _next_event(
        self, satellite: str, cursor: int, since: int
    ) -> tuple[int, str] | None:
        stored_integer(cursor)
        stored_integer(since)
        while row := self.connection.execute(
            "SELECT event_id,payload FROM events WHERE satellite=? AND utc_ns>=? "
            "AND event_id>? ORDER BY event_id LIMIT 1",
            (satellite, since, cursor),
        ).fetchone():
            if (event := self._decode_event(row[1], satellite)) is not None:
                return row[0], self._encode(event)
            cursor = row[0]
        return None

    async def diagnostics(
        self, satellites: frozenset[str] | None = None
    ) -> dict[str, int]:
        return await self._call(self._diagnostics, satellites)

    def _diagnostics(self, satellites: frozenset[str] | None = None) -> dict[str, int]:
        clause = ""
        parameters: tuple[str, ...] = ()
        if satellites is not None:
            parameters = tuple(sorted(satellites))
            placeholders = ",".join("?" for _ in parameters)
            clause = f" AND satellite IN ({placeholders})"
        return {
            **{
                limit + "_total": sum(
                    count
                    for (satellite, kind), count in self.turn_limits.items()
                    if kind == limit and (satellites is None or satellite in satellites)
                )
                for limit in ("turn_event_limit", "turn_size_limit")
            },
            "wrong_owner_total": sum(
                count
                for satellite, count in self.wrong_owners.items()
                if satellites is None or satellite in satellites
            ),
            "parent_turn_id_removed_total": sum(
                count
                for satellite, count in self.removed_parents.items()
                if satellites is None or satellite in satellites
            ),
            "transcript_omitted_total": sum(
                count
                for satellite, count in self.transcript_omissions.items()
                if satellites is None or satellite in satellites
            ),
            "conversation_id_removed_total": sum(
                count
                for satellite, count in self.removed_conversation_ids.items()
                if satellites is None or satellite in satellites
            ),
            **{
                "invalid_" + kind + "_rows_total": sum(
                    count
                    for (satellite, row_kind), count in self.invalid_rows.items()
                    if row_kind == kind
                    and (satellites is None or satellite in satellites)
                )
                for kind in ("pending", "event", "turn")
            },
            "events_total": self.connection.execute(
                "SELECT coalesce(sum(events_total),0) FROM counters WHERE 1=1" + clause,
                parameters,
            ).fetchone()[0],
            "pending_events": sum(
                self.connection.execute(
                    f"SELECT count(*) FROM {table} WHERE 1=1" + clause, parameters
                ).fetchone()[0]
                for table in ("pending", "pending_playback")
            ),
            "unmatched_events": self.connection.execute(
                "SELECT count(*) FROM events "
                "WHERE json_extract(payload, '$.stage')='unmatched'" + clause,
                parameters,
            ).fetchone()[0],
            "incomplete_turns": self.connection.execute(
                "SELECT count(*) FROM turns WHERE status='incomplete'" + clause,
                parameters,
            ).fetchone()[0],
        }

    def close(self) -> None:
        self.writer.submit(self.connection.close).result()
        self.writer.shutdown(wait=True)
