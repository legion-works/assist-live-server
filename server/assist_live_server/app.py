import asyncio
import contextlib
import hashlib
import json
import logging
import os
import re
import time
from collections import deque
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import asdict, replace
from typing import Any

from aiohttp import WSMsgType, web
from assist_live_client.models import (
    LEGACY_STAGES,
    STAGES,
    ConversationIdError,
    TimingEvent,
    TTSVoice,
    TurnOpen,
    identifier,
)
from assist_live_client.protocol import (
    HEARTBEAT_INTERVAL,
    MAX_AUDIO,
    MAX_CONTROL,
    MESSAGE_DEADLINE,
    decode_audio,
    decode_control,
    encode_audio,
    encode_control,
    parse_json,
)

from .audio_gateway import TURN_TIMEOUT, AudioGateway
from .auth import Registry
from .config import ProviderFactory, provider_destination
from .destinations import Destination
from .event_gateway import EventGateway
from .hints import (
    MAX_HINT_BYTES,
    HintList,
    hint_summary,
    parse_hint_json,
    validate_hints,
)
from .protocol import (
    WS_CLOSE_TIMEOUT,
    AudioBackend,
    IntegerRangeError,
    TimingIngress,
    TurnExistsError,
    TurnStore,
    UDPTransport,
    WebSocketTransport,
    stored_integer,
)
from .providers.stt import final_admission_refusals_total, hint_build_waits_total
from .providers.tts import MAX_TEXT_CHARACTERS, TTSProvider
from .store import (
    SPEAKER_NAME_DROPS,
    SQLiteStore,
    TurnLimitError,
    WrongOwnerError,
    safe_data,
)
from .tts_gateway import TTSGateway

UDP_ADDRESS = web.AppKey("udp_address", tuple[str, int])
SERVER_VERSION = web.AppKey("server_version", str)
TEXT_IDLE_TIMEOUT = 30.0
AUDIO_QUEUE_CHUNKS = 16
MAX_AUTH_CONNECTIONS = 64
MAX_AUTH_PER_TOKEN = 16
MAX_HEALTH_BYTES = MAX_CONTROL - 1
STORE_READY_SECONDS = 10.0
LOGGER = logging.getLogger(__name__)
STT_END_LOGGER = logging.getLogger(f"{__name__}.stt_end")


class TTSTextLimitError(ValueError):
    pass


class AudioWebSocket(web.WebSocketResponse):
    close_requested_code: int | None = None

    async def close(
        self, *, code: int = 1000, message: bytes = b"", drain: bool = True
    ) -> bool:
        # aiohttp calls close directly when it answers a peer's close frame.
        if self.close_requested_code is None and not self.closed:
            self.close_requested_code = code
        return await super().close(code=code, message=message, drain=drain)


def _health_json(value: object) -> str:
    return json.dumps(value, ensure_ascii=True, separators=(",", ":"))


def _add_health_details(
    body: dict[str, Any],
    sequence_gaps: dict[str, dict[str, int | None]],
    satellite_hints: dict[str, HintList],
    voices: tuple[TTSVoice, ...],
    default_voice: str | None,
) -> None:
    capabilities = body["capabilities"]
    remaining = MAX_HEALTH_BYTES - len(_health_json(body))
    advertised: list[dict[str, str]] = []
    first = next((voice for voice in voices if voice.id == default_voice), None)
    if first is None and default_voice is None and voices:
        first = voices[0]
    if first is not None:
        voice_fields = {
            "tts_default_voice": default_voice,
            "tts_voices": advertised,
        }
        advertised.append(asdict(first))
        size = len(_health_json(voice_fields)) - 1
        if size <= remaining:
            capabilities.update(voice_fields)
            remaining -= size
        else:
            advertised.clear()

    gaps = body["sequence_gaps_by_satellite"]
    hints = body["stt_hints_by_satellite"]
    for satellite, gap in sequence_gaps.items():
        summary = hint_summary(
            satellite_hints[satellite].names if satellite in satellite_hints else ()
        )
        # Omit the braces of the entry. Add a comma if the map has another entry.
        size = (
            len(_health_json({satellite: gap}))
            + len(_health_json({satellite: summary}))
            - (2 if gaps else 4)
        )
        if size > remaining:
            break
        gaps[satellite] = gap
        hints[satellite] = summary
        remaining -= size

    if first is not None and advertised:
        for voice in voices:
            if voice.id == first.id:
                continue
            row = asdict(voice)
            size = len(_health_json(row)) + 1
            if size > remaining:
                break
            advertised.append(row)
            remaining -= size
        order = {voice.id: index for index, voice in enumerate(voices)}
        advertised.sort(key=lambda row: order[row["id"]])


def create_app(
    registry: Registry,
    store: TurnStore | None = None,
    backend: AudioBackend | None = None,
    *,
    record_transcripts: bool = False,
    audio_gateway: AudioGateway | None = None,
    ingress: TimingIngress | None = None,
    udp_address: tuple[str, int] | None = None,
    tts_provider: TTSProvider | None = None,
    providers: ProviderFactory | None = None,
    tts_gateway: TTSGateway | None = None,
) -> web.Application:
    satellite_hints: dict[str, HintList] = {}
    ready_hints: dict[str, HintList] = {}
    empty_hints = HintList(())
    hint_tasks: set[asyncio.Task[None]] = set()
    hint_pending: dict[str, asyncio.Task[None]] = {}

    async def hint_snapshot(turn_id: str) -> HintList:
        turn = await storage().get_turn(turn_id)
        if turn is None:
            raise LookupError
        return ready_hints.get(turn["satellite"], empty_hints)

    async def build_hints(satellite: str, candidate: HintList) -> None:
        try:
            if satellite_hints.get(satellite) is candidate:
                if providers is not None:
                    await providers.prepare_hints(candidate)
                if satellite_hints.get(satellite) is candidate:
                    ready_hints[satellite] = candidate
        except asyncio.CancelledError:
            raise
        except Exception as error:
            LOGGER.warning("%s", type(error).__name__)

    if providers is not None:
        if any(
            value is not None
            for value in (backend, audio_gateway, tts_provider, tts_gateway)
        ):
            raise ValueError("configured providers and injected providers conflict")
        config = providers.config
        record_transcripts = config.record_transcripts
        if config.stt_provider is not None and providers.stt_unavailable is None:
            audio_gateway = AudioGateway(
                providers.stt,
                provider=config.stt_provider,
                destination=provider_destination(config.stt_provider),
                local_only=config.local_only,
                speaker=providers.speaker,
                hinted_factory=providers.stt_with_hints
                if config.stt_provider == "parakeet"
                else None,
                hint_snapshot=hint_snapshot,
                end_rule=config.end_rule,
                turn_profile=config.turn_profile,
            )
        if config.tts_provider is not None:
            tts_gateway = TTSGateway(
                providers.tts,
                provider=config.tts_provider,
                destination=providers.tts_destination,
                local_only=config.local_only,
                voices=providers.tts_voices,
                default_voice=providers.tts_default_voice,
            )
    elif tts_provider is not None:
        selected_tts = tts_provider
        mode = getattr(selected_tts, "destination", None)
        if hasattr(selected_tts, "destination") and mode not in {"local", "cloud"}:
            raise ValueError("unknown TTS destination")
        destination: Destination = "cloud" if mode == "cloud" else "local"
        provider_id = identifier(getattr(selected_tts, "provider_id", "injected"))
        tts_gateway = TTSGateway(
            lambda _: selected_tts,
            provider=provider_id,
            destination=destination if mode is not None else None,
            local_only=False,
            voices=getattr(selected_tts, "voices", ()),
            default_voice=getattr(selected_tts, "default_voice", None),
        )
    elif backend is not None:
        tts_gateway = TTSGateway(
            backend=backend,
            provider="legacy",
            local_only=False,
            voices=getattr(backend, "voices", ()),
            default_voice=getattr(backend, "default_voice", None),
        )
    if isinstance(store, SQLiteStore):
        store.record_transcripts = record_transcripts
    active_auth = 0
    auth_connections: dict[bytes, int] = {}
    active_audio_turns: set[str] = set()
    audio_store_errors_total = 0
    stt_input_stalls_total = 0
    counters_since_utc_ns = time.time_ns()

    @web.middleware
    async def connections(
        request: web.Request,
        handler: Callable[[web.Request], Awaitable[web.StreamResponse]],
    ) -> web.StreamResponse:
        nonlocal active_auth
        if request.path not in {"/v1/audio", "/v1/events"}:
            return await handler(request)
        allowed(request)
        key = hashlib.sha256(request.headers["Authorization"].encode()).digest()
        if (
            active_auth >= MAX_AUTH_CONNECTIONS
            or auth_connections.get(key, 0) >= MAX_AUTH_PER_TOKEN
        ):
            refused = web.HTTPServiceUnavailable(text="connection limit")
            refused.force_close()
            raise refused
        active_auth += 1
        auth_connections[key] = auth_connections.get(key, 0) + 1
        try:
            return await handler(request)
        finally:
            active_auth -= 1
            auth_connections[key] -= 1
            if not auth_connections[key]:
                del auth_connections[key]

    @web.middleware
    async def errors(
        request: web.Request,
        handler: Callable[[web.Request], Awaitable[web.StreamResponse]],
    ) -> web.StreamResponse:
        try:
            return await handler(request)
        except (IntegerRangeError, ConversationIdError) as error:
            return web.json_response({"error": str(error)}, status=400)
        except ValueError, TypeError, KeyError, TimeoutError:
            raise web.HTTPBadRequest(text="invalid request") from None

    app = web.Application(
        client_max_size=MAX_CONTROL, middlewares=[errors, connections]
    )
    version = os.environ.get("ASSIST_LIVE_VERSION", "")
    app[SERVER_VERSION] = (
        version
        if re.fullmatch(r"[0-9][A-Za-z0-9_.+-]{0,127}", version)
        else "0.0.0+local"
    )
    timing = ingress or TimingIngress(registry)
    if timing.registry is not registry:
        raise ValueError("ingress registry mismatch")
    gateway = EventGateway(store) if store is not None else None
    maintenance_deadline: float | None = None
    device_transport = WebSocketTransport(timing)
    if udp_address is not None and (
        store is None
        or (not isinstance(store, SQLiteStore) and registry.replay_store is None)
    ):
        raise ValueError("timing and replay stores required")

    async def lifecycle(application: web.Application) -> AsyncIterator[None]:
        nonlocal maintenance_deadline
        transport = None
        consumer = None
        maintenance = None
        if isinstance(store, SQLiteStore):
            await store.configure_registry(registry)
            maintenance_deadline = (
                asyncio.get_running_loop().time() + STORE_READY_SECONDS
            )

        async def maintain() -> None:
            nonlocal maintenance_deadline
            backoff = 0.1
            while True:
                try:
                    if isinstance(store, SQLiteStore):
                        await store.maintain()
                        if gateway is not None:
                            gateway.acceptance_failed = False
                        maintenance_deadline = (
                            asyncio.get_running_loop().time() + STORE_READY_SECONDS
                        )
                    backoff = 0.1
                except Exception:
                    maintenance_deadline = asyncio.get_running_loop().time()
                    LOGGER.error("timing maintenance failed")
                    if gateway is not None:
                        gateway.metrics.maintenance_errors_total += 1
                    backoff = min(backoff * 2, 5.0)
                await asyncio.sleep(backoff)

        try:
            if gateway is not None:
                consumer = asyncio.create_task(
                    gateway.run(timing), name="assist-live-timing"
                )
                maintenance = asyncio.create_task(
                    maintain(), name="assist-live-retention"
                )
            if udp_address is not None:
                (
                    transport,
                    _,
                ) = await asyncio.get_running_loop().create_datagram_endpoint(
                    lambda: UDPTransport(timing), local_addr=udp_address
                )
                address = transport.get_extra_info("sockname")
                application[UDP_ADDRESS] = (address[0], address[1])
            yield
        finally:
            timing.close()
            if transport is not None:
                transport.close()
            tasks = [task for task in (consumer, maintenance) if task is not None]
            tasks.extend(hint_tasks)
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)

    app.cleanup_ctx.append(lifecycle)

    def allowed(request: web.Request, satellite: str | None = None) -> frozenset[str]:
        header = request.headers.get("Authorization", "")
        satellites = (
            registry.authorize(header[7:]) if header.startswith("Bearer ") else None
        )
        if satellites is None:
            raise web.HTTPUnauthorized(text="unauthorized")
        selected = satellite or request.query.get("satellite")
        if selected is not None and selected not in satellites:
            raise web.HTTPForbidden(text="satellite refused")
        return satellites

    def storage() -> TurnStore:
        if store is None:
            raise web.HTTPServiceUnavailable(text="store unavailable")
        return store

    async def body(request: web.Request) -> dict[str, Any]:
        if request.content_length is not None and request.content_length > MAX_CONTROL:
            raise web.HTTPRequestEntityTooLarge(
                max_size=MAX_CONTROL, actual_size=request.content_length
            )
        raw = bytearray()
        async with asyncio.timeout(MESSAGE_DEADLINE):
            async for chunk in request.content.iter_chunked(1024):
                if len(raw) + len(chunk) > MAX_CONTROL:
                    raise ValueError("message too large")
                raw.extend(chunk)
        return parse_json(bytes(raw), MAX_CONTROL)

    async def health(request: web.Request) -> web.Response:
        satellites = allowed(request)
        if providers is not None:
            await providers.refresh_tts_voices()
        tts_voices = (
            providers.tts_voices
            if providers is not None
            else (tts_gateway.voices if tts_gateway is not None else ())
        )
        tts_default_voice = (
            providers.tts_default_voice
            if providers is not None
            else (tts_gateway.default_voice if tts_gateway is not None else None)
        )
        sequence_gaps_by_satellite: dict[str, dict[str, int | None]] = {
            satellite: {"boot_id": None, "missing": 0}
            for satellite in sorted(satellites)
        }
        for device, binding in registry.devices.items():
            satellite = binding["satellite"]
            if satellite in sequence_gaps_by_satellite:
                sequence_gaps_by_satellite[satellite] = {
                    "boot_id": registry.replay[device].boot,
                    "missing": registry.missing(device),
                }
        destinations: dict[str, str] = {}
        if audio_gateway is not None:
            destinations["stt"] = audio_gateway.declared_destination or "unknown"
        elif backend is not None:
            destinations["stt"] = "unknown"
        if tts_gateway is not None:
            destinations["tts"] = (
                tts_gateway.declared_destination
                if tts_gateway.provider_factory is not None
                and tts_gateway.declared_destination is not None
                else "unknown"
            )
        speaker = (
            providers.speaker
            if providers is not None
            else audio_gateway.speaker
            if audio_gateway is not None
            else None
        )
        if speaker is not None or (
            providers is not None and providers.config.speaker_url is not None
        ):
            destinations["speaker"] = (
                getattr(speaker, "checked_destination", None) or "unknown"
            )
        unavailable: dict[str, str] = {}
        if (
            providers is not None
            and providers.config.stt_provider is not None
            and providers.stt_unavailable is not None
        ):
            unavailable["stt"] = providers.stt_unavailable
        timing_store_failed = (
            (
                maintenance_deadline is not None
                and asyncio.get_running_loop().time() >= maintenance_deadline
            )
            or (gateway is not None and gateway.acceptance_failed)
            or (
                isinstance(store, SQLiteStore)
                and (store.device_write_failed or store.replay_write_failed)
            )
        )
        if timing_store_failed:
            unavailable["timing_store"] = "timing_store_failed"
        # Only a restart that resolves the device clears a blocked credential.
        # The store refuses a rotation of a blocked device.
        credentials_blocked = bool(registry.blocked_devices())
        if credentials_blocked:
            unavailable["credentials"] = "credential_blocked"
        body = {
            "version": 1,
            "server_version": app[SERVER_VERSION],
            "turn_profile": providers.config.turn_profile
            if providers is not None
            else audio_gateway.turn_profile
            if audio_gateway is not None
            else "safe",
            "healthy": store is not None
            and registry.replay_store is not None
            and not timing_store_failed
            and not credentials_blocked,
            "sequence_gaps_by_satellite": {},
            "counters_since_utc_ns": counters_since_utc_ns,
            "stt_hints_by_satellite": {},
            "capabilities": {
                "stt_hints": audio_gateway is not None
                and audio_gateway.hinted_factory is not None,
                "stt": backend is not None or audio_gateway is not None,
                "tts": backend is not None or tts_gateway is not None,
                "text_positions": tts_gateway is not None
                and tts_gateway.provider_factory is not None,
            },
            "local_only": providers.config.local_only
            if providers is not None
            else None,
            "destinations": destinations,
            **({"unavailable": unavailable} if unavailable else {}),
        }
        _add_health_details(
            body,
            sequence_gaps_by_satellite,
            satellite_hints,
            tts_voices if tts_gateway is not None else (),
            tts_default_voice,
        )
        return web.json_response(body, dumps=_health_json)

    async def bindings(request: web.Request) -> web.Response:
        satellites = allowed(request)
        return web.json_response([{"satellite": s} for s in sorted(satellites)])

    async def hints(request: web.Request) -> web.Response:
        satellite = request.match_info["satellite"]
        allowed(request, satellite)
        try:
            identifier(satellite)
            raw = bytearray()
            async with asyncio.timeout(MESSAGE_DEADLINE):
                async for chunk in request.content.iter_chunked(4096):
                    if len(raw) + len(chunk) > MAX_HINT_BYTES:
                        raise ValueError("invalid_hints")
                    raw.extend(chunk)
            names = validate_hints(parse_hint_json(raw))
        except ValueError, TypeError, UnicodeError, TimeoutError:
            return web.json_response({"error": "invalid_hints"}, status=400)
        candidate = HintList(names)
        satellite_hints[satellite] = candidate
        if providers is not None and providers.config.stt_provider == "parakeet":
            previous = hint_pending.get(satellite)
            if previous is not None:
                previous.cancel()
            task = asyncio.create_task(build_hints(satellite, candidate))
            hint_pending[satellite] = task
            hint_tasks.add(task)
            task.add_done_callback(hint_tasks.discard)
        return web.json_response(hint_summary(names))

    async def metrics(request: web.Request) -> web.Response:
        satellites = allowed(request)
        if not isinstance(store, SQLiteStore) or gateway is None:
            raise web.HTTPServiceUnavailable(text="metrics unavailable")
        await store.maintain()
        sequence_gaps = sum(
            registry.missing(device)
            for device in registry.devices
            if registry.devices[device]["satellite"] in satellites
        )
        return web.Response(
            text=gateway.metrics.render(
                {
                    **await store.diagnostics(satellites),
                    "sequence_gaps": sequence_gaps,
                    "counters_since_utc_ns": counters_since_utc_ns,
                    "device_accepted_total": timing.accepted,
                    "device_refused_total": timing.refused,
                    "device_dropped_total": timing.dropped,
                    "device_connections": device_transport.active,
                    "device_worker_errors_total": timing.worker_errors,
                    "authenticated_connections": active_auth,
                    "audio_store_errors_total": audio_store_errors_total,
                    "stt_input_stalls_total": stt_input_stalls_total,
                    "stt_final_replaced_total": (
                        audio_gateway.stt_final_replaced_total
                        if audio_gateway is not None
                        else 0
                    ),
                    "stt_partial_refusals_total": (
                        audio_gateway.stt_partial_refusals_total
                        if audio_gateway is not None
                        else 0
                    ),
                    "stt_hints_lookup_misses_total": (
                        audio_gateway.stt_hints_lookup_misses_total
                        if audio_gateway is not None
                        else 0
                    ),
                    "stt_hints_build_waits_total": hint_build_waits_total(),
                    "tts_invalid_voice_names_total": (
                        providers.tts_invalid_voice_names_total
                        if providers is not None
                        else 0
                    ),
                    "stt_final_admission_refusals_total": (
                        final_admission_refusals_total()
                    ),
                    "checkpoint_deadline_failures_total": (
                        audio_gateway.checkpoint_deadline_failures_total
                        if audio_gateway is not None
                        else 0
                    ),
                    "checkpoint_wall_limit_failures_total": (
                        audio_gateway.checkpoint_wall_limit_failures_total
                        if audio_gateway is not None
                        else 0
                    ),
                    **{
                        "speaker_name_dropped_" + reason + "_total": count
                        for reason, count in SPEAKER_NAME_DROPS.items()
                    },
                }
            )
            + (
                audio_gateway.end_decision_wait.render(audio_gateway.end_rule)
                if audio_gateway is not None
                else ""
            ),
            headers={"Content-Type": "text/plain; version=0.0.4; charset=utf-8"},
        )

    async def device(request: web.Request) -> web.WebSocketResponse:
        storage()
        if registry.replay_store is None:
            raise web.HTTPServiceUnavailable(text="replay store unavailable")
        return await device_transport.handle(request)

    async def open_turn(request: web.Request) -> web.Response:
        allowed(request)
        payload = await body(request)
        if payload.get("opened_utc_ns") is not None:
            stored_integer(payload["opened_utc_ns"])
        turn = TurnOpen(**payload)
        allowed(request, turn.satellite)
        try:
            await storage().open_turn(turn)
        except TurnExistsError:
            return web.json_response({"error": "turn_conflict"}, status=409)
        except ValueError as error:
            if str(error) in {"late_open_too_old", "late_open_in_future"}:
                return web.json_response({"error": str(error)}, status=400)
            raise
        return web.json_response({"version": 1})

    async def turn(request: web.Request) -> web.Response:
        satellites = allowed(request)
        value = await storage().get_turn(request.match_info["turn_id"])
        if value is None or value["satellite"] not in satellites:
            raise web.HTTPNotFound(text="turn not found")
        return web.json_response(value)

    async def append(request: web.Request) -> web.Response:
        allowed(request)
        payload = await body(request)
        stored_integer(payload.get("t_utc_ns"))
        event = TimingEvent(**payload)
        allowed(request, event.satellite)
        if event.source not in {"integration", "ha_state"}:
            raise web.HTTPForbidden(text="event source refused")
        if event.turn_id is None:
            return web.json_response({"error": "turn_required"}, status=403)
        turn_value = await storage().get_turn(event.turn_id) if event.turn_id else None
        if event.turn_id is not None and (
            turn_value is None or turn_value["satellite"] != event.satellite
        ):
            raise web.HTTPForbidden(text="turn refused")
        transcript = bool(
            record_transcripts
            and turn_value
            and turn_value.get("record_transcripts", False)
        )
        data = safe_data(event, transcript)
        try:
            await storage().append(replace(event, data=data))
        except WrongOwnerError:
            return web.json_response({"error": "wrong_owner"}, status=403)
        except TurnLimitError as error:
            return web.json_response({"error": str(error)}, status=403)
        return web.json_response({"version": 1})

    async def event_output(request: web.Request, write: Awaitable[object]) -> bool:
        try:
            async with asyncio.timeout(MESSAGE_DEADLINE):
                await write
        except TimeoutError:
            if request.transport is not None:
                request.transport.abort()
            return False
        return True

    async def export(request: web.Request) -> web.StreamResponse:
        satellite = identifier(request.query["satellite"])
        allowed(request, satellite)
        since = stored_integer(int(request.query.get("since_utc_ns", "0")))
        records = storage().export(satellite, since)
        response = web.StreamResponse(headers={"Content-Type": "application/x-ndjson"})
        if not await event_output(request, response.prepare(request)):
            return response
        try:
            async for row in records:
                if row["event"]["satellite"] != satellite:
                    raise ValueError("store isolation violation")
                raw = json.dumps(row, allow_nan=False, separators=(",", ":")).encode()
                if len(raw) > MAX_CONTROL:
                    raise ValueError("stored record too large")
                if not await event_output(request, response.write(raw + b"\n")):
                    return response
            await event_output(request, response.write_eof())
        finally:
            if hasattr(records, "aclose"):
                await records.aclose()
        return response

    async def events(request: web.Request) -> web.WebSocketResponse:
        satellites = allowed(request)
        target = storage()
        ws = web.WebSocketResponse(
            max_msg_size=MAX_CONTROL,
            compress=False,
            timeout=WS_CLOSE_TIMEOUT,
            autoclose=False,
        )
        if not await event_output(request, ws.prepare(request)):
            return ws
        try:
            first = await ws.receive(timeout=MESSAGE_DEADLINE)
            if first.type != WSMsgType.TEXT:
                raise ValueError("subscription required")
            value = parse_json(first.data, MAX_CONTROL)
            if value.keys() - {"stages"} != {
                "type",
                "version",
                "satellite",
                "after_event_id",
            }:
                raise ValueError("invalid subscription")
            wanted = value.get("stages", sorted(LEGACY_STAGES))
            if (
                not isinstance(wanted, list)
                or len(wanted) > len(STAGES)
                or any(
                    not isinstance(stage, str) or stage not in STAGES
                    for stage in wanted
                )
            ):
                raise ValueError("invalid subscription stages")
            if type(value["version"]) is not int or value["version"] != 1:
                raise ValueError("unsupported version")
            if value["type"] != "subscribe" or value["satellite"] not in satellites:
                raise ValueError("subscription refused")
            cursor = stored_integer(value["after_event_id"])
            closed = asyncio.create_task(
                ws.receive(), name="assist-live-subscription-close"
            )
            iterator = target.events(value["satellite"], cursor)

            async def next_record() -> dict[str, Any]:
                return await anext(iterator)

            try:
                while not ws.closed:
                    next_event = asyncio.create_task(
                        next_record(), name="assist-live-subscription-next"
                    )
                    try:
                        done, _ = await asyncio.wait(
                            {closed, next_event}, return_when=asyncio.FIRST_COMPLETED
                        )
                        if closed in done:
                            break
                        row = next_event.result()
                        if (
                            row["event"]["satellite"] != value["satellite"]
                            or row["event_id"] <= cursor
                        ):
                            raise ValueError("invalid store envelope")
                        raw = json.dumps(row, allow_nan=False)
                        if len(raw.encode()) > MAX_CONTROL:
                            raise ValueError("stored event too large")
                        cursor = row["event_id"]
                        if row["event"]["stage"] in wanted:
                            if not await event_output(request, ws.send_str(raw)):
                                return ws
                    finally:
                        next_event.cancel()
                        with contextlib.suppress(
                            asyncio.CancelledError, StopAsyncIteration
                        ):
                            await next_event
            finally:
                closed.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await closed
                if hasattr(iterator, "aclose"):
                    await iterator.aclose()
        except IntegerRangeError:
            await event_output(
                request,
                ws.close(code=1008, message=b"integer_out_of_range", drain=False),
            )
        except ValueError, KeyError, TypeError, TimeoutError, StopAsyncIteration:
            await event_output(
                request,
                ws.close(code=1008, message=b"subscription refused", drain=False),
            )
        else:
            await event_output(request, ws.close(drain=False))
        return ws

    async def audio(request: web.Request) -> web.WebSocketResponse:
        satellites = allowed(request)
        target = storage()
        if backend is None and audio_gateway is None and tts_gateway is None:
            raise web.HTTPServiceUnavailable(text="audio unavailable")
        # aiohttp refuses equality. The protocol maximum is inclusive.
        ws = AudioWebSocket(
            max_msg_size=MAX_AUDIO + 1, compress=False, timeout=WS_CLOSE_TIMEOUT
        )
        await ws.prepare(request)
        tasks: list[asyncio.Task[None]] = []
        claimed_turn: str | None = None
        stt = False
        input_end_cause = "none"
        input_ended_ns: int | None = None
        last_pcm_ns: int | None = None
        pcm_bytes_received = 0
        final_written = "no"

        async def close(*, code: int = 1000, message: bytes = b"") -> None:
            try:
                async with asyncio.timeout(WS_CLOSE_TIMEOUT):
                    await ws.close(code=code, message=message)
            except TimeoutError:
                if request.transport is not None:
                    request.transport.close()

        try:
            first = await ws.receive(timeout=MESSAGE_DEADLINE)
            if first.type != WSMsgType.TEXT:
                raise ValueError("negotiation required")
            negotiation = decode_control(first.data)
            if negotiation["type"] != "negotiate":
                raise ValueError("negotiation required")
            if negotiation["mode"] == "tts" and backend is None and tts_gateway is None:
                raise ValueError("TTS unavailable")
            if (
                negotiation["mode"] == "stt"
                and backend is None
                and audio_gateway is None
            ):
                raise ValueError("STT unavailable")
            turn_id = negotiation["turn_id"]
            turn_value = await target.get_turn(turn_id)
            if turn_value is None or turn_value["satellite"] not in satellites:
                raise ValueError("turn refused")
            if turn_id in active_audio_turns:
                await close(code=1008, message=b"audio turn active")
                return ws
            active_audio_turns.add(turn_id)
            claimed_turn = turn_id
            stt = negotiation["mode"] == "stt"
            async with asyncio.timeout(MESSAGE_DEADLINE):
                await ws.send_json(
                    encode_control(
                        "negotiated", turn_id, capabilities=negotiation["capabilities"]
                    )
                )
            queue: asyncio.Queue[bytes | None] = asyncio.Queue(
                maxsize=AUDIO_QUEUE_CHUNKS
            )
            tts_text: deque[str] = deque()
            tts_text_characters = 0
            tts_text_ready = asyncio.Event()
            tts_text_ended = False
            lock = asyncio.Lock()
            input_stopped = asyncio.Event()
            tts_enqueue_deadline = asyncio.timeout(None)
            tts_output_deadline = asyncio.timeout(None)
            loop = asyncio.get_running_loop()

            async def record(stage: str, data: dict[str, object]) -> None:
                nonlocal audio_store_errors_total, input_ended_ns, input_end_cause
                if stage == "end_decision":
                    input_stopped.set()
                    while not queue.empty():
                        queue.get_nowait()
                    input_ended_ns = time.monotonic_ns()
                    if data.get("reason") != "input_end":
                        input_end_cause = "none"
                stamp = data.get("t_utc_ns")
                event = TimingEvent(
                    turn_id,
                    turn_value["satellite"],
                    "server",
                    stage,
                    stamp if isinstance(stamp, int) else time.time_ns(),
                    "measured",
                    None,
                    data=data,
                )
                transcript = bool(
                    record_transcripts and turn_value["record_transcripts"]
                )
                try:
                    await target.append(
                        replace(event, data=safe_data(event, transcript))
                    )
                except Exception:
                    audio_store_errors_total += 1
                    LOGGER.error("audio timing write failed")
                    raise

            async def send(value: dict[str, Any]) -> None:
                async with asyncio.timeout(MESSAGE_DEADLINE):
                    async with lock:
                        await ws.send_json(decode_control(json.dumps(value), turn_id))

            async def heartbeat() -> None:
                while True:
                    await asyncio.sleep(HEARTBEAT_INTERVAL)
                    await send(encode_control("heartbeat", turn_id))

            async def receive() -> None:
                nonlocal tts_text_characters, tts_text_ended
                nonlocal input_end_cause, last_pcm_ns, pcm_bytes_received
                nonlocal stt_input_stalls_total
                expected_seq = 0
                ended = False
                tts = negotiation["mode"] == "tts"
                while True:
                    if tts:
                        timeout = None if ended else TEXT_IDLE_TIMEOUT
                    else:
                        timeout = (
                            TURN_TIMEOUT
                            if ended or input_stopped.is_set()
                            else MESSAGE_DEADLINE
                        )
                    try:
                        message = await ws.receive(timeout=timeout)
                    except TimeoutError:
                        if (
                            ended
                            or negotiation["mode"] != "stt"
                            or audio_gateway is None
                        ):
                            raise
                        ended = True
                        if not input_stopped.is_set():
                            input_end_cause = "stall"
                            stt_input_stalls_total += 1
                            await queue.put(None)
                        continue
                    if (ended or input_stopped.is_set()) and message.type in {
                        WSMsgType.BINARY,
                        WSMsgType.TEXT,
                    }:
                        continue
                    if ended:
                        raise ValueError("input already ended")
                    if (
                        message.type == WSMsgType.BINARY
                        and negotiation["mode"] == "stt"
                    ):
                        seq, pcm = decode_audio(message.data, turn_id)
                        if seq != expected_seq:
                            raise ValueError("audio sequence mismatch")
                        expected_seq += 1
                        last_pcm_ns = time.monotonic_ns()
                        pcm_bytes_received += len(pcm)
                        await queue.put(pcm)
                    elif message.type == WSMsgType.TEXT:
                        control = decode_control(message.data, turn_id)
                        if control["type"] == "end":
                            if ended:
                                raise ValueError("duplicate end")
                            ended = True
                            if tts:
                                tts_text_ended = True
                                tts_output_deadline.reschedule(
                                    loop.time() + TURN_TIMEOUT
                                )
                                tts_text_ready.set()
                            else:
                                input_end_cause = "client_end"
                                await queue.put(None)
                            continue
                        if control["type"] != "text" or not tts:
                            raise ValueError("unexpected control")
                        part = control["text"]
                        if not part:
                            continue
                        tts_text_characters += len(part)
                        if tts_text_characters > MAX_TEXT_CHARACTERS:
                            raise TTSTextLimitError
                        # Read ahead so a full queue does not hide end or peer close.
                        tts_text.append(part)
                        if len(tts_text) == AUDIO_QUEUE_CHUNKS + 1:
                            deadline = loop.time() + TEXT_IDLE_TIMEOUT
                            tts_enqueue_deadline.reschedule(deadline)
                        tts_text_ready.set()
                    else:
                        raise ValueError("audio stream closed")

            async def pcm_input() -> AsyncIterator[bytes]:
                while (value := await queue.get()) is not None:
                    yield value

            async def text_input() -> AsyncIterator[str]:
                while True:
                    if not tts_text:
                        if tts_text_ended:
                            return
                        tts_text_ready.clear()
                        await tts_text_ready.wait()
                        continue
                    value = tts_text.popleft()
                    if (
                        tts_enqueue_deadline.when() is not None
                        and not tts_enqueue_deadline.expired()
                    ):
                        tts_enqueue_deadline.reschedule(
                            loop.time() + TEXT_IDLE_TIMEOUT
                            if len(tts_text) > AUDIO_QUEUE_CHUNKS
                            else None
                        )
                    yield value

            async def produce() -> None:
                nonlocal final_written
                if negotiation["mode"] == "stt":
                    if audio_gateway is not None:
                        replies = audio_gateway.stt(turn_id, pcm_input(), record=record)
                    else:
                        assert backend is not None
                        replies = backend.stt(turn_id, pcm_input())
                    terminal = False
                    speaker = False
                    try:
                        async for reply in replies:
                            replaced = reply.pop("_final_replaced", False) is True
                            speaker_skipped = (
                                reply.pop("_speaker_skipped", False) is True
                            )
                            reply = decode_control(json.dumps(reply), turn_id)
                            kind = reply["type"]
                            if terminal and kind != "speaker_result":
                                continue
                            metadata: dict[str, object] = {}
                            if audio_gateway is not None:
                                metadata = {
                                    "part": "stt",
                                    "provider": audio_gateway.provider,
                                }
                                if audio_gateway.declared_destination is not None:
                                    metadata["destination"] = (
                                        audio_gateway.declared_destination
                                    )
                            try:
                                if kind in {"partial", "final"}:
                                    await record(
                                        "stt_final"
                                        if kind == "final"
                                        else "stt_partial",
                                        {
                                            **metadata,
                                            "transcript": reply["text"],
                                            **(
                                                {"replaced": True}
                                                if kind == "final" and replaced
                                                else {}
                                            ),
                                        },
                                    )
                                elif kind == "speaker_result":
                                    if speaker or not terminal:
                                        continue
                                    speaker = True
                                    await record(
                                        "speaker_result",
                                        {**reply, "reason": "no_command"}
                                        if speaker_skipped
                                        else reply,
                                    )
                                elif kind == "error":
                                    await record("stt_failed", metadata)
                            except Exception:
                                # A published final must stay the only terminal result.
                                if not terminal:
                                    with contextlib.suppress(Exception):
                                        await record("stt_failed", metadata)
                                    await send(
                                        encode_control(
                                            "error", turn_id, code="stt_failed"
                                        )
                                    )
                                    terminal = True
                                break
                            if kind == "final":
                                final_written = "unknown"
                            await send(reply)
                            if kind == "final":
                                final_written = "yes"
                            if kind in {"final", "error"}:
                                terminal = True
                            if kind == "error":
                                break
                        if not terminal:
                            with contextlib.suppress(Exception):
                                await record("stt_failed", {})
                            await send(
                                encode_control("error", turn_id, code="stt_failed")
                            )
                    finally:
                        if hasattr(replies, "aclose"):
                            await replies.aclose()
                else:
                    seq = 0
                    if tts_gateway is not None:
                        previous = turn_value.get("events", [])
                        requests = [
                            number
                            for row in previous
                            if row["source"] == "server"
                            and row["stage"].startswith("tts_")
                            and isinstance(number := row["data"].get("request"), int)
                        ]
                        tts_stream = tts_gateway.stream(
                            turn_id,
                            text_input(),
                            negotiation.get("voice", ""),
                            record=record,
                            text_positions=negotiation.get("text_positions", False),
                            request=max(requests, default=-1) + 1,
                            sentence_limit=max(
                                0,
                                256
                                - sum(
                                    row["stage"] == "tts_sentence" for row in previous
                                ),
                            ),
                        )
                        try:
                            async for item in tts_stream:
                                if isinstance(item, bytes):
                                    async with asyncio.timeout(MESSAGE_DEADLINE):
                                        async with lock:
                                            await ws.send_bytes(
                                                encode_audio(turn_id, seq, item)
                                            )
                                    seq += 1
                                else:
                                    await send(item)
                                if (
                                    (
                                        isinstance(item, bytes)
                                        or item["type"] == "sentence_end"
                                    )
                                    and tts_output_deadline.when() is not None
                                    and not tts_output_deadline.expired()
                                ):
                                    tts_output_deadline.reschedule(
                                        loop.time() + TURN_TIMEOUT
                                    )
                        finally:
                            if hasattr(tts_stream, "aclose"):
                                await tts_stream.aclose()
                await send(encode_control("end", turn_id))

            reader = asyncio.create_task(receive(), name="assist-live-audio-receive")
            producer = asyncio.create_task(produce(), name="assist-live-audio-produce")
            pulse = asyncio.create_task(heartbeat(), name="assist-live-heartbeat")
            tasks.extend([reader, producer, pulse])
            async with tts_enqueue_deadline, tts_output_deadline:
                done, _ = await asyncio.wait(
                    {reader, producer, pulse}, return_when=asyncio.FIRST_COMPLETED
                )
                for task in done:
                    task.result()
                if producer not in done:
                    await producer
        except TimeoutError:
            await close(code=1008, message=b"audio timeout")
        except TTSTextLimitError:
            await close(code=1008, message=b"TTS text limit exceeded")
        except ValueError, KeyError, TypeError, ConnectionError:
            await close(code=1008, message=b"audio refused")
        finally:
            ended_ns = (
                input_ended_ns if input_ended_ns is not None else time.monotonic_ns()
            )
            try:
                for task in tasks:
                    task.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)
                await close()
            finally:
                if claimed_turn is not None:
                    active_audio_turns.discard(claimed_turn)
                    if stt and STT_END_LOGGER.isEnabledFor(logging.INFO):
                        STT_END_LOGGER.info(
                            "%s",
                            json.dumps(
                                {
                                    "event": "stt_stream_end",
                                    "turn_id": claimed_turn,
                                    "input_end_cause": input_end_cause,
                                    "last_pcm_age_ms": (
                                        (ended_ns - last_pcm_ns) // 1_000_000
                                        if last_pcm_ns is not None
                                        else None
                                    ),
                                    "pcm_bytes_received": pcm_bytes_received,
                                    "final_written": final_written,
                                    "ws_close_code": ws.close_requested_code,
                                },
                                separators=(",", ":"),
                            ),
                        )
        return ws

    app.router.add_get("/health", health)
    app.router.add_get("/metrics", metrics)
    app.router.add_get("/v1/bindings", bindings)
    app.router.add_post("/v1/turns", open_turn)
    app.router.add_get("/v1/turns/{turn_id}", turn)
    app.router.add_post("/v1/event", append)
    app.router.add_get("/v1/export", export)
    app.router.add_get("/v1/events", events)
    app.router.add_get("/v1/audio", audio)
    app.router.add_get("/v1/device", device)
    app.router.add_put("/v1/satellites/{satellite}/hints", hints)
    return app
