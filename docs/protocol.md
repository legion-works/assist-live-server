# Protocol version 1

UDP and WebSocket are the two candidates for device timing.
The transport selection stays open until a device trial supplies sufficient data.
The two transports have no preferred status.

The public [design record](https://github.com/legion-works/assist-live/blob/92cd8f85cd3f84ca3fe34efee8dc7e2ecde985f2/docs/design.md) states:
"A new boot ID starts a new sequence and clock window."
It also states: "The first message selects the protocol version and functions."

## Health functions

### Client session and DNS recovery

HTTP requests use the caller's session if the caller supplies one.
The client does not close that session or change its resolver.

The two WebSocket upgrades use only the supplied session's connector, default headers, and timeout.
They do not use the session's middleware, default proxy, or cookie jar.
The client uses a different session for upgrades because aiohttp has no option to disable redirects on one upgrade.
The client refuses redirects before it sends a request to the new location.

On `ClientConnectorDNSError`, the client resolves the server name with the system resolver and tries the connection one more time.
This resolution does not use the supplied session's DNS cache.
The client uses the first address for the connector's address family through the session that made the initial request.
Numeric server addresses and other connection errors do not cause this retry.

The retry keeps the initial `Host` header, non-default port, and authorization header.
For TLS, it keeps the initial name for SNI and the certificate check.
The resolution and retry use the remaining time from the initial deadline.
HTTP response reads keep that deadline. WebSocket streams keep their different message deadlines.

Cancellation stops the pending connection or resolution without a new background task.
If recovery is not satisfactory, the client gives its usual error so the integration can use its fallback engine.

### Health response

Authenticated `GET /health` gives this body:

```json
{
  "version": 1,
  "server_version": "0.0.0+local",
  "healthy": true,
  "turn_profile": "safe",
  "capabilities": {
    "stt": true,
    "tts": true,
    "text_positions": true,
    "tts_voices": [
      {"id": "en_US-lessac-medium", "name": "Lessac (medium)", "language": "en-US"}
    ],
    "tts_default_voice": "en_US-lessac-medium"
  },
  "local_only": true,
  "destinations": {"stt": "local", "tts": "local"}
}
```

`version` is the protocol version. `server_version` is the service version.
Release images set `ASSIST_LIVE_VERSION` to the release version at build time.
The server logs this version at startup. If the value is missing or invalid, the server uses `0.0.0+local`.

`healthy` is `true` only when the store and replay storage are available.
This value shows liveness and store readiness.

Health does not wait for a timing-store operation. It uses the result of background maintenance and device event writes.
If maintenance gives an error or does not complete for 10 seconds, health gives `healthy: false` and `unavailable.timing_store: timing_store_failed`.

A device event write failure gives the same result. A SQLite write or maintenance transaction that completes without an error clears the general device write fault.
A replay write failure stays active until a signed device event write succeeds. Maintenance does not clear the replay fault.
A refused device credential gives `healthy: false` and `unavailable.credentials: credential_blocked`. Maintenance and device event writes do not clear it.

Audio provider selection does not change `healthy`. A server with no audio functions can be healthy.

`turn_profile` gives the server setting for turn detection: the string `safe` or `fast`.
The response gives this setting also when the server cannot use STT.

`capabilities.stt` is `true` when an audio gateway or legacy backend is available.

With configured providers, the turn detector models must also be in the model cache.
If startup does not find them, `capabilities.stt` is `false` and `destinations` has no `stt` key.
The top-level `unavailable` object then gives `{"stt": "turn_models_missing"}` or `{"stt": "turn_models_invalid"}`.
Health sends `unavailable` only to identify a fault.
The server sets this status at startup. After a change to the model cache, restart the server.

`capabilities.tts` is `true` when a TTS gateway, TTS provider, or legacy backend is available.

The client `health(timeout=0.2)` method keeps its boolean result: protocol version 1 and `healthy=true`.
`health_capabilities(timeout=0.2)` gives `HealthCapabilities`, with the function flags, policy, destinations, and TTS voices.
From client `0.1.0a3`, `health()` stops with `ProtocolError(kind="unauthorized")` on HTTP 401. Other failures, such as HTTP 503 and timeouts, give `False`.
Missing function flags default to `false` without an error.
Three positional constructor arguments keep `text_positions=false`.

`local_only` reports the server configuration flag, not the current provider destinations.
A server without `ServerConfig` reports `null`, because embedding code owns its policy.

`destinations` maps each configured part (`stt`, `tts`, or `speaker`) to `local`, `cloud`, or `unknown`.
The server includes only configured parts. An empty object means the server has no configured parts.
Provider destinations come from the selected gateways and their provider registries.
A legacy backend without destination information reports `unknown`.
A TTS provider or STT gateway supplied without a declared destination also reports `unknown`.

The speaker destination reports a checked class only when the configured URL uses a literal IP address.
A hostname always reports `unknown`. Health does not resolve the speaker hostname or contact the speaker provider.
The constructor's `mode` is a request guard, not a completed address check.

Each speaker request clears the reported class before its address check starts.
The class stays `unknown` during that check and after a resolution failure with no class.
Only the newest request can publish its checked class. An older check cannot replace it.

A policy refusal completes the class check, so a refused literal cloud address reports `cloud`.
Startup also publishes its completed literal-address check. A turn result reports only its connected address class.

The server always sends these fields after authentication. No request parameter is necessary.
Without a correct token, the route gives `401 unauthorized`, without configuration or destination information.
The client ignores unknown top-level keys and unknown keys in `capabilities`.
It keeps only `stt`, `tts`, and `speaker` keys in `destinations`.
It drops other keys without an error for all values.

Health also gives `sequence_gaps_by_satellite` for the token's satellites only.
Each value has `boot_id` (an unsigned 64-bit JSON integer or `null`) and `missing` (a non-negative integer).
Before the first event from that satellite, the value has `boot_id: null` and `missing: 0`.

The count belongs to that device boot. A late event can decrease it. A new boot starts the count again.
Replay storage keeps this state through server restarts.

The `counters_since_utc_ns` field gives the server instance's start time in UTC nanoseconds.
This time applies to in-process counters, not to the device count for each boot.
The metrics route keeps the aggregate sequence-gap value and adds `assist_live_counters_since_utc_ns` without satellite `labels`.

An older server can have no policy or destination fields. The client then gives `None`, not `False` or invented destinations.
An explicit `null` also gives `None`. The client refuses an invalid field type or a destination value for a known key with `ProtocolError`.
See [server configuration](configuration.md) for the local-only option and integration rule.

`capabilities.text_positions` is `true` for a factory TTS provider through the gateway.
It is `false` for a legacy backend or a server without TTS.
When this flag is `true`, callers can use `text_positions=True` with the two client TTS methods.
The default is `False`. Only `True` adds `text_positions: true` to the TTS `negotiate` message.

### TTS voices

`capabilities.tts_voices` gives the configured provider's voices as objects with nonempty `id`, `name`, and `language` strings.
`capabilities.tts_default_voice` identifies the default voice in that list.
The `stt`, `tts`, and `text_positions` fields stay booleans.

The health body is less than 16,384 bytes.
The server reserves space for the default voice, then adds satellite status entries in satellite ID order.
It uses the space left for other voices in provider order.
A caller can request a voice by ID even if the response does not list it.
If a satellite does not fit, the server does not add it to the two status maps.
If no voice and its metadata fit, the response does not contain the two voice fields.

Piper reports one voice: `en_US-lessac-medium`, with name `Lessac (medium)` and language `en-US`.
The pinned voice configuration gives language code `en_US`. The health response uses BCP-47 syntax.
Health does not download Piper models or contact Piper.
For OpenAI-compatible TTS, a health request can refresh the remote voice list when its cache expires.

ElevenLabs reports its configured voice and uses it as the default.
Set `ELEVENLABS_VOICE_ID` and `ELEVENLABS_VOICE_LANGUAGE` for the provider factory.
The optional `ELEVENLABS_VOICE_NAME` supplies a display name. Without it, the identifier is the name.
The app options are `elevenlabs_voice_id`, `elevenlabs_voice_language`, and `elevenlabs_voice_name`.
The constructor accepts the same values as `voice`, `voice_language`, and `voice_name`.

Without a configured voice, this adapter keeps its earlier request-selected behavior and reports no list.

A backend without voice metadata does not send the two health fields. Older servers can also have no fields.
The client then gives `tts_voices=()` and `tts_default_voice=None`.
Each decoded voice is a `TTSVoice(id, name, language)`.
Malformed entries, duplicate identifiers, and an unlisted default give `ProtocolError`.
The client ignores unknown entry fields.

An integration must not copy voices from its fallback engine when the server gives no list.
It must show no voices and send no voice.

### STT name hints

The [public design](https://github.com/legion-works/assist-live/blob/main/docs/design.md#stt-name-hints) specifies satellite-specific names for local STT.
`PUT /v1/satellites/{satellite}/hints` replaces that satellite's complete list.
The bearer token must give access to that satellite. Invalid tokens give `401`. Other satellites give `403`.

The JSON body is a list of at most 500 strings, in the caller's stable order.
Each string has 1 to 64 Unicode characters and a minimum of one letter (`str.isalpha()`).
Each string must equal its `lower()` and `strip()` values. Duplicate strings are invalid.
The server validates the names but does not change them.

Invalid JSON, invalid names, or a body above 386002 bytes gives `400` with `{"error":"invalid_hints"}`.
This route has its own body bound and uses the same JSON depth limit as the control routes.

The response is `{"count": N, "digest": "SHA256"}`.
The digest is SHA-256 of `json.dumps(names, ensure_ascii=False, separators=(",", ":"))` encoded as UTF-8, with names in the submitted order.
There is no byte-order mark, outer whitespace, or last newline in these canonical bytes.
For an empty list, the bytes are `[]` and the digest is `4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945`.

Health adds `capabilities.stt_hints` and the top-level `stt_hints_by_satellite` object.
The flag is `true` only for a configured Parakeet hint path. Cloud STT providers do not get the list.
The object maps only the token's satellites to their accepted list's `count` and `digest`.
Names stay in memory only. Logs and the turn store do not get the list.

After restart, each list is empty. A previous nonempty list then has a different digest.

The client adds `set_hints(satellite, names)` and the new health fields without changes to earlier public method signatures.
Older servers give `stt_hints=False` and `stt_hints_by_satellite=None`.
Older clients ignore the new health fields.

The server starts a background prefix-graph build when it accepts a Parakeet list.
The health digest identifies the accepted list before that build finishes.
A turn that starts before the build finishes uses the previous prepared list, or no hints if the server has no prepared list.
Only the newest accepted list can replace the prepared list after its build finishes.

Builds use the same serial executor as decodes, after queued `final` and `partial` decodes.
The four decode-admission slots are for decodes, not builds.
A queued build runs after a queued `final` decode. A build that runs can finish before the `final` decode.

A list update removes its previous queued build. Shutdown removes all queued builds without a wait for the decoder.
Each satellite has at most one queued build.
The process-local metric `assist_live_stt_hints_build_waits_total` counts each build that queues behind active executor work. Canceled builds also count.

The STT session gets its satellite's prepared snapshot at session creation, through one turn-store read.
A missing turn, a store error, or no prepared list gives no hints without a lookup retry.
The metric `assist_live_stt_hints_lookup_misses_total` counts missing turns and store or lookup errors. Logs give only the error class.
A satellite without a prepared list uses empty hints without a metric increment or an error log.

Other store checks apply. The store refuses timing writes for a removed turn.

A list update does not change an active session. Server shutdown cancels pending build tasks and waits for them to stop.

## Credentials and identity

Each satellite has an anonymous `satellite_key`.
The registry maps an anonymous firmware `device` key to that satellite key.
The device and satellite keys can be different. Each device and satellite has one mapping only.

HA entity names stay in a local mapping. An entity rename does not change the key.
The registry refuses duplicate mappings and unknown devices.
It does not use arrival order or display names to select a satellite.

An integration token gives access to health, audio, events, queries, and exports for its listed satellites only.
Send it in the `Authorization: Bearer <token>` header, not in a URL.
Device HMAC secrets give access to signed telemetry only.
They cannot open audio or read records. Integration tokens cannot sign device telemetry.

No response includes a device secret. Bindings contain only anonymous satellite keys.


The local provisioning command writes a credential file with mode `0600` and prints nothing:

```sh
uv run python -m assist_live_server.provision --store "$CREDENTIAL_FILE" --satellite "$SATELLITE_KEY"
```

The command saves the device mapping and its integration token in one file replacement.
If the replacement does not occur, the command can run again with the same satellite key.

Keep that file external to the repository.
Copy the device secret to external ESPHome `secrets.yaml` through a local procedure with access control.
The integration receives only its different access token.

Use `await store.rotate(registry, device, secret)` on `SQLiteStore` to revoke the previous device secret before the new secret becomes active.
Keep replay state until that revocation. Do not copy credentials into logs.
Use TLS or an isolated network. HMAC authenticates events but does not encrypt them.

## Device events

Each UDP datagram or WebSocket message contains one UTF-8 JSON object.
The WebSocket route is `/v1/device`.
The two adapters call the same `TimingIngress.accept` path.

The device WebSocket has a global limit of 64 concurrent connections for each server instance, across all source addresses.
The server refuses a connection above this limit with HTTP `503`, before the WebSocket upgrade.
That refusal also closes the HTTP transport. The HTTP connection does not stay open.

Each connection must send its first authenticated device event in less than two seconds.
If it does not, the server sends a close frame with code `1008` and `reason` `event timeout`.
An authenticated connection does not use that first-event deadline for subsequent events.

Each authenticated device can hold a maximum of four slots. A connection cannot change its device identity.
A device connection above that limit closes with code `1008` and `reason` `event refused` after its first authenticated event.
Each event has a two-second acceptance-result deadline.
A timeout sends a close frame with code `1008` and `reason` `event timeout`.

Ping and pong frames do not restart the authentication deadline.
The server gives a peer 100 ms to reply to a close frame, then closes the transport and releases its connection slot.

One refused event closes `/v1/device` with code `1008` and `reason` `event refused`.
A slot-cap refusal and a bad-event refusal send the same close frame.
A frame above 4,096 bytes closes it with code `1009`.
The firmware must make a new connection for subsequent events after a close.
UDP has no connection close or error reply. The listener drops a refused or oversized datagram and continues with subsequent datagrams.

`create_app(..., udp_address=None)` opens no UDP listener by default.
Set `udp_address` to an explicit address and port to enable the UDP adapter.
The server gives the bound address through the typed `UDP_ADDRESS` key.
Tests use a loopback address and port `0` for an isolated trial.
Transport selection stays open. The WebSocket route and configured UDP listener use the same acceptance task.

Necessary fields:

| Field | Type |
|---|---|
| `version` | Integer `1` |
| `device` | Anonymous firmware device key, 1 to 128 ASCII bytes |
| `boot` | Random unsigned 64-bit integer |
| `seq` | Unsigned 64-bit integer, starts at 0 for each boot |
| `device_ms` | Unsigned 64-bit monotonic milliseconds |
| `stage` | `wake_detected`, `mic_open`, `playback_start`, `playback_end`, or `barge_in` |
| `data` | JSON object |
| `tag` | Lowercase hexadecimal HMAC-SHA256, 64 characters |

Identifiers contain only ASCII letters, digits, hyphens, and underscores.
The gateway refuses unknown fields, duplicate JSON keys, non-finite numbers, and incorrect tags.
If the event has `data.satellite`, it must equal the provisioned satellite.

The firmware does not supply a turn identifier.
The timing store then attaches events to the correct satellite.

The optional `data.pre_roll_ms` field gives the length of audio history in the turn, in milliseconds.
It is correct only on `mic_open`, as an integer from 0 to 1000 inclusive.
Use `0` for a turn without history. Older firmware can send no field.

The server refuses booleans and all other non-integer types through its event refusal path.
It also refuses values less than 0 or more than 1000, and this field on other `stage` values.
The timing store and turn query keep this field in the event data.
The field is part of the HMAC input in `data`. Events without it keep the same canonical bytes.

The tag signs these fields, in this order:

1. `version`: one unsigned byte.
2. `device`: unsigned 32-bit byte length, then UTF-8 bytes.
3. `boot`: unsigned 64-bit integer.
4. `seq`: unsigned 64-bit integer.
5. `device_ms`: unsigned 64-bit integer.
6. `stage`: unsigned 32-bit byte length, then UTF-8 bytes.
7. `data`: unsigned 32-bit byte length, then canonical JSON bytes.

All integers use network byte order, high byte first.
Canonical JSON sorts object keys, uses compact separators, keeps UTF-8 characters, and refuses NaN or infinity.
The `tag` field is not part of the signed bytes.
Do not use pipe-separated fields, comma-separated data, hexadecimal boot strings, or native integer byte order.

### Canonical JSON bytes for firmware

The canonical `data` encoding is the UTF-8 output of Python `json.dumps` with these options:
`sort_keys=True`, `separators=(",", ":")`, `ensure_ascii=False`, and `allow_nan=False`.
This encoding is not RFC 8785. Do not use a different JSON canonicalization algorithm.

- Object keys sort by Unicode code point. Array elements keep their order. Duplicate keys are not permitted.
- The output has no spaces between values and no byte-order mark. Input whitespace does not change the signed canonical bytes.
- Strings keep their Unicode values without normalization. Non-ASCII characters use UTF-8, not `\u` encoding.
- A quotation mark uses `\"`. A backslash uses `\\`. A slash stays `/`.
- Control characters use `\b`, `\t`, `\n`, `\f`, and `\r` for `U+0008`, `U+0009`, `U+000A`, `U+000C`, and `U+000D`.
- Other characters from `U+0000` to `U+001F` use `\u00xx` with lowercase hexadecimal digits. UTF-8 cannot encode lone Unicode surrogates.
- Booleans and null use `true`, `false`, and `null`.
- Integers use decimal digits, with no positive sign or padding. Integer `-0` becomes `0`.
- Numbers with a decimal point or exponent use IEEE-754 binary64 and the shortest `repr()` value from Python.
  Finite floats keep `.0` when the fixed-point value is an integer.
- The exponent encoding uses lowercase `e`, a sign, and a minimum of two digits. Floating-point `0.0` and `-0.0` stay unchanged.

Examples of canonical numeric values are `[0,1.0,-0.0,1e-07,1e+20]`.
Firmware must use integers or strings for timing metadata if it does not use the same float encoding.
The canonical-vector tests and the string/number test supply byte-level examples.

The server uses HMAC and `hmac.compare_digest` for known and unknown device keys.
An unknown key uses the constant `DUMMY_DEVICE_SECRET`. A dummy-key tag cannot authenticate an unknown device.

All device, control, and HTTP JSON paths have a maximum nesting depth of 32, with the root object or list at depth 1.
Delimiters in strings do not increase the depth. Byte-size limits also apply.

### Replay acceptance

The adapter captures UTC arrival time, then checks size, JSON, tag, mapping, and queue capacity.
It does not wait for queue space. A full queue drops the event and increases a counter.
Queue admission is not replay acceptance.

One task consumes the bounded queue and sends each replay check to one dedicated SQLite writer.
The writer checks and updates the replay window before it releases the event.
It accepts an unseen reordered sequence in the current boot's replay window.
It records missing sequences independently from duplicates.
A new boot retires the previous boot.
The gateway also refuses unseen sequences from a retired boot.

The clock window and missing-sequence counts change only after the writer commits the event.

An unexpected acceptance error refuses the current event, increases an error counter, and makes a credential-free log entry.
The acceptance task continues after an interval, from 100 ms to a maximum of five seconds if errors continue.
The maintenance task also counts and logs errors and continues with a bounded interval.
Shutdown refuses new queue entries, counts discarded events, and resolves pending acceptance results as `false`.

The clock consumer starts a new window when the event's `boot` ID changes.
The queue record includes `arrival_ns`, the UTC nanoseconds when the adapter receives the event, before the queue wait.

`REPLAY_WINDOW=4096` sets the anti-replay window width.
The algorithm follows the sliding-window rule in [RFC 4303 section 3.4.3](https://www.rfc-editor.org/rfc/rfc4303#section-3.4.3).
[RFC 6479](https://www.rfc-editor.org/rfc/rfc6479) specifies the window and bitmap model.
Each active boot keeps the highest accepted sequence and a 4,096-bit bitmap.

A new high sequence moves the window forward. A large jump clears the bitmap without a large allocation.

There is no event-count limit. Sequential traffic can continue for the full secret lifetime.

In the window, the gateway accepts an unseen sequence and a set bit identifies a duplicate.
Below the window, an event has the `stale` class, not the `duplicate` class.
The two counters operate independently. Missing-sequence counts use arithmetic, not an allocation for each missing number.

The device also keeps a set of all boot identifiers seen with the current secret.
The set increases only on a new boot, not on each event.
`MAX_BOOT_IDS=65536` limits that set.
This equals about 179 years at one reboot each day.
At this limit, the gateway refuses new boots and makes a credential-free error log.

The operator must change the secret to clear the set.
The active-boot traffic can continue at this limit.

`ReplayStore` supplies the synchronous `load_replay`, `save_replay`, and `clear_replay` hooks in the SQLite writer.
The server loads replay state before it starts the acceptance task.
Without a replay store, the device WebSocket refuses the upgrade with HTTP `503` and health is `false`.
For a configured UDP listener, replay hooks are necessary before startup. `SQLiteStore` supplies these hooks automatically.

The writer commits the replay update and its device-event row in one SQLite transaction.
An unsuccessful transaction refuses the event and keeps the previous in-memory window.
The unique `(device, boot, seq)` key supplies a second duplicate check.

The writer owns the only SQLite write connection. SQLite uses WAL with `synchronous=NORMAL`.
Checkpoints also run in the SQLite writer, not in the audio event loop.
An electrical supply failure can remove the last transactions.
Each transaction keeps or removes its replay update and event together.

If SQLite removes the two rows, acceptance of that event again adds the removed row. It does not duplicate a row that SQLite keeps.
Use `await store.rotate(registry, device, secret)` to change credentials in an active service.
The `rotate` method refuses a secret that a different device uses.

The SQLite store is the only authority for the active credential of each device. It keeps a credential epoch and a SHA-256 fingerprint of the active key. It does not keep the key.
The rotation has these steps:

1. The method writes the new key to the credential file as a `pending` entry with the next epoch. The previous key stays active. The server does not accept the pending key.
2. One SQLite transaction with `synchronous=FULL` clears the replay state, deletes the device-event rows, and records the new epoch and fingerprint.
3. After the commit, the server replaces the key, the epoch, and the replay state in memory together. Then it writes the credential file with the pending key as the active key.

If step 1 or step 2 has an error before the commit, the previous key stays active. The server or the next start removes the pending entry.

A COMMIT error does not show if SQLite kept the transaction. The server then opens the database again and reads the committed epoch. If the epoch is new, the rotation continues with step 3. If the epoch is the previous epoch, the server removes the pending entry. If the server cannot read the epoch, it refuses events from both keys of that device and reports that it is not healthy. Restart the server.

Each device event has the epoch of the key that authenticated it. The store refuses an event whose epoch is not the committed epoch.

`Registry.rotate` refuses all calls. Only `SQLiteStore.rotate` can change a device secret.
The registry must use that store's replay connection.

If the process stops during a rotation, the next start completes or removes the rotation.
For each pending entry, the start compares the pending epoch and fingerprint with the store. If they agree, the pending key becomes active. If the store has the previous epoch, the start removes the pending entry.

If the start cannot write the credential file after this decision, the pending entry stays on disk. The server then refuses events from both keys of that device and logs `credential_file_write_failed`.
If the file and the store do not agree in a different way, the server refuses events from that device and logs `credential_state_mismatch`.

A device without a store row is correct only at file epoch 0. This is the state of a device that never rotated, also after an update from an earlier version.
File epoch 0 without a store row is the legacy state. It does not prove that no rotation with an earlier version occurred.
A nonzero file epoch without a store row can come from a database that you restored from an older backup. The server refuses events from that device and logs `credential_state_mismatch`.

The server cannot find an older backup for a device at epoch 0. Do not put a credential file or a database from a backup into service.
Do not delete the database or clear replay state with the active secret.

A refused device makes health give `healthy: false` and `unavailable.credentials: credential_blocked`. Maintenance and later writes do not clear this state. A rotation of a refused device gives an error and does not clear the state. Only a restart that resolves the device clears it.

To repair a refused device, find the cause in the log:

- `credential_file_write_failed`: the start did not write the credential file. Repair the cause, for example the free space or the permissions of the data directory. Then restart the server. The start completes or removes the pending entry.
- `credential_state_unknown` or `credential_publish_failed`: a rotation had an error. Restart the server. The start resolves the device from the committed epoch.
- `credential_state_mismatch`: the credential file and the database do not agree. Do not start the server with these files. Do the recovery with a new data directory below. Isolate the server from all network hosts during the recovery.

The backup must have a complete SQLite database. Make it from a database that the server closed correctly. You can also make a copy of one point in time that includes the committed data in the `-wal` file. A copy of only the main file can be without committed rows.

In this release, it is not correct to put a backup into service as a recovery. A restore moves the replay window and the device-event rows back to the time of the backup. The server can then accept again an event that a device sent after that time. This occurs also when the keys of the backup stay secret. The server accepts the keys of the backup until a rotation of each key is complete.

This release has no operator command that rotates a device key or removes a binding. `store.rotate` is an internal method of the server process. The command line and the HTTP routes do not use it. A new key also makes a firmware update of the device necessary, because ESPHome writes the key into the firmware when it builds it.

The server authenticates a device message with its HMAC key. The server does not compare the message with the address of the host that sent it. Thus, a satellite that you disconnect does not prevent a replay. A different host can send previous messages of that satellite again. During each recovery, isolate the server from all network hosts, not only from the satellites. No host can then send data to a TCP or UDP listener of the server.

This is the only correct recovery in this release. It uses new keys and a new data directory:

1. Stop the server and isolate it from all network hosts.
2. Keep the previous data directory offline. Do not start a server with the previous database or with a database from a backup.
3. Make a new, empty data directory.
4. For each satellite, run the provisioning command with the credential file of the new data directory. Use the device ID that the firmware of that satellite sends as the satellite name. The command makes a new device key and a new access token for that satellite. Do not copy a binding from the previous credential file into the new file.
5. Use the local procedure with access control to set the new key of each device. Put it in `assist_live_hmac_key` in the external ESPHome `secrets.yaml` of that device. Then build the firmware again and install it on the device.
6. Start the server with the new data directory. Let only the Home Assistant host connect to the server. The satellites stay disconnected.
7. In Home Assistant, use reauthentication to replace the token for the assist-live entry on the same endpoint.
   The replacement token must give access to all configured satellite keys. A different entry on that endpoint must not use the token.
   If these conditions do not apply, remove the previous entry. Add an entry for each new access token and its satellite. Setup reads the bindings from the server.
8. Connect the satellites to the server again.

The new database has no device-event rows and no replay state. The previous keys are not in the new credential file, so the server refuses each message that has a previous key. The records of the previous data directory are not in the new data directory.

A file without a `pending` entry has the format that earlier server versions read. Earlier versions ignore the `pending` and `epoch` fields and use the `secret` field.
Thus an earlier version uses the previous key while a pending entry exists, also when the store has committed the rotation. A rotation with an earlier version changes the `secret` field. It does not change the `epoch` field or the store row.

If a pending entry agrees with the committed state, the next start of this version first makes that pending entry the active key. A device can have a store row that no pending entry agrees with. If the active key also does not agree with the row, the next start of this version refuses that device. If the device has file epoch 0 and no store row, the next start of this version accepts the new key of the file. This is the same as for a device without a rotation.

Before you install an earlier version, stop the server and run `assist-live-server --check-credentials` with the same `ASSIST_LIVE_DATA` directory. Keep the server stopped until the earlier version starts.
From the check until the earlier version starts, only you can use the data directory, and its files must not change. No other process can write, checkpoint, move, or remove the credential file, the database, its symbolic link, or its journal files in this time. The check copies the files one at a time. It does not make one snapshot of all the files.

The command reads the credential file and the `credential_state` rows of the database. It copies the database and its `-wal`, `-shm`, and `-journal` files to a private temporary directory. Then it opens the copy with the usual SQLite recovery and removes the copy. If the database path is a symbolic link, the command uses the files at the destination of the symbolic link, as the server does. The command does not change the files in the data directory.
A database without the `credential_state` table has no rows.

A database file that is not there has no rows. A different read error, for example a directory without access permission, gives exit code 1 and `FAIL credentials: credential file or database unreadable`. A journal file that is not there is not copied. A different read error of a journal file gives the same result.

For each device, the command makes the same decision as a start. It gives exit code 0 and `PASS credentials: no pending entry or credential state mismatch` only when the start does not change or refuse a device.
If the start changes or refuses a device, the command gives exit code 1. For each satellite that has a problem, it gives the identifier and the cause, `pending` or `credential_state_mismatch`. It gives no more than 20 satellites and then the number of the other satellites. It does not show keys.

A satellite name in the credential file that is not a correct identifier also gives exit code 1. The command then shows `device N` and `invalid satellite id`, where N is the position of the device in the credential file.
Some names contain a key, a token, or a fingerprint from the credential file or the database. For these names, the command also shows `device N` and not the name.

Install the earlier version only after the command gives exit code 0. For `pending`, start this version again: the start completes or removes the pending entry. For `credential_state_mismatch`, repair the device as specified above. After each repair, stop the server and run the command again.
Keep credentials out of logs and command arguments.

Queue entries keep an immutable credential-generation snapshot. The writer refuses an entry from a revoked generation.
The [SQLite WAL documentation](https://sqlite.org/wal.html) gives the checkpoint and `synchronous` rules.

The credential file keeps credentials only. It does not supply replay persistence.
An in-memory replay store is for isolated tests only.

`protocol/device-vectors.json` has SHA-256:

```text
c75ff4fee73ce8e2f5528583b6e1ebd2699c31cedf42eb77d470c2dfbbbe0487
```

The firmware copy must have this same digest.
The keys in this file are public test values, not usable credentials.
The `mic_open` vectors include data without `pre_roll_ms`, with `pre_roll_ms: 0`, and with `pre_roll_ms: 500`.

## Control and audio

The `/v1/audio` WebSocket checks the integration token.
The `/v1/audio` and `/v1/events` routes share 64 connection slots, with a maximum of 16 for each integration token.
The server refuses upgrades above these limits with HTTP `503`. A closed connection releases its slot.

Only one active audio stream can use a turn ID. This rule applies to STT and TTS.
A second active stream closes with code `1008` and `reason` `audio turn active`. It writes no timing rows.
The first stream keeps its slot until its handler exits, also on error and disconnect paths.

After that handler exits, a different stream can use the same stored turn ID if the token can access it.
The audio route checks turn existence and satellite access, not turn status or previous STT records.
Sequential streams can add different STT records to that ID. This rule does not keep a permanent stream lock.

### Turn open

Open a turn first with `POST /v1/turns` and a complete `TurnOpen` record.
The public [design record, "Background timing events"](https://github.com/legion-works/assist-live/blob/7c9eeda/docs/design.md#background-timing-events) specifies a turn open that is safe to send again.

For a turn identifier in the store, the server compares these values:

- Satellite, turn type, and parent identifier.
- Conversation identifier and transcript permission.
- Open time, with an omitted value.

Equal values give HTTP `200` with `{"version": 1}`, as for a new turn.
The retry changes no row, status, `late_open` mark, counter, or event. It sends no store notification.
A different value gives HTTP `409` with `{"error": "turn_conflict"}`.
The client keeps `ProtocolError(kind="refused")` for this conflict, without a different server-code field.

The server compares the received parent. Parent removal because of a missing parent or a different satellite does not change this value.
An omitted open time is different from the server-assigned time.
Private stored fields keep these received values and do not occur in public records.
The old-row rule reads an invalid conversation identifier as `null` before the server compares requests.

Rows stored before this rule use their stored parent and open time because the received values are unavailable.
A retry can get `turn_conflict` if the server had cleared its parent or supplied its open time.
Two equal concurrent opens give one stored turn and two success responses.
Concurrent opens with a different value give one success and one `turn_conflict`.
SQLite uses the `turns_satellite_opened` index to check for a subsequent turn for the same satellite.

### Initial audio control

The initial control message selects version `1`, mode `stt` or `tts`, and functions.
The `capabilities` functions are `stt`, `tts`, `events`, and `speaker_result`.
The selected mode must occur in the `capabilities` list.

TTS can also supply `voice`.
A missing or empty `voice` selects the provider's default voice when one is available.
The two client TTS methods accept `voice: str | None = None`.
With `None`, the client sends no field. An explicit string, also `""`, stays unchanged in the request.
The server replies with `negotiated` before it accepts audio.

```json
{"type":"negotiate","version":1,"turn_id":"01900000-0000-7000-8000-000000000001","mode":"stt","capabilities":["stt","speaker_result"]}
```

`protocol/control.schema.json` specifies the control messages.
Each control message has `type`, `version`, and `turn_id`.
The version is an integer. The turn identifier is a UUIDv7.

The parser refuses unknown fields and mismatched turn identifiers.
`partial` and `final` contain `text`.

`end_decision`, `heartbeat`, and `end` have no more fields.
`error` contains `code`, without private error information.
The client sends `end` after its audio or text input ends.

The server uses these close frames for control refusals:

| Path | Code | `reason` |
|---|---:|---|
| `/v1/audio`, malformed input or refused turn | `1008` | `audio refused` |
| `/v1/audio`, TTS text above the turn limit | `1008` | `TTS text limit exceeded` |
| `/v1/audio`, send or receive deadline | `1008` | `audio timeout` |
| `/v1/audio`, a stream holds the turn | `1008` | `audio turn active` |
| `/v1/events`, refused subscription | `1008` | `subscription refused` |
| `/v1/device`, refused event or slot | `1008` | `event refused` |
| `/v1/device`, authentication or acceptance deadline | `1008` | `event timeout` |

All three WebSocket routes use one close timeout of 100 ms.
If the peer does not reply to a close frame, the server closes the transport and releases its slot after that timeout.

Each `/v1/audio` send has a 600 ms limit, with the wait for the send lock.
This limit applies to negotiation, heartbeats, control messages, and TTS audio frames.
It stops a stalled transport. It is not a network latency promise.
After STT input ends or the detector ends the turn, each read has a 15 s limit while the server prepares the last results.
An earlier live-input read can expire one time before the reader starts that 15 s wait.

On expiry, the server tries the `audio timeout` close, cancels the turn tasks, and releases the connection and turn slots.
The audio route limits the complete close operation to 100 ms: the frame write, drain, and peer reply wait.
If that operation stalls, it closes the transport without a peer reply.

Each audio frame has a constant 21-byte header:

```text
Offset  Bytes        Content
0       1            Version 1
1       16           Turn UUID bytes
17      4            Unsigned sequence, network byte order
21      2 to 32,000  PCM bytes, length divisible by 2
```

STT audio is mono signed 16-bit little-endian PCM at 16 kHz.
TTS audio uses the sample rate from its `format` control.
Sequences start at 0 in each direction.
The receiver refuses missing sequences, duplicates, and out-of-order audio sequences.
Device telemetry has different sequence rules because events can come out of order.

TTS sends one `format` message before audio, with `codec=pcm_s16le`, `rate=16000` or `22050`, `channels=1`, and `width=2`.
The selected local Piper voice uses `rate=22050`. A consumer must read the format control before it plays audio.
The sample rate does not change in one stream. PCM chunks have no WAV header.

After all audio for each sentence, the server sends `sentence_end` with an unsigned `sentence` index.
Sentence indices start at `0` and increase by one. The last text fragment also gets a sentence index.
This index identifies the last complete sentence. It is not a text position.

With `text_positions: true` in TTS negotiation, each provider marker also gives an optional non-negative integer `text_end`.

`text_end` must be a JSON integer without a decimal point or exponent, such as `1`, not `1.0` or `1e0`.
The schema cannot express this difference. The decoder applies this stricter rule.

This value counts Unicode code points in the concatenation of all request `text` messages, not UTF-8 bytes or graphemes.
The count starts at the start of the request and ends at the end of that sentence.
For a sentence that ends at whitespace, the count does not include that whitespace.
It includes attached quotation marks and brackets.

For the last fragment at input end, the count includes all input characters, with the last whitespace.
The gateway's last added marker also gives the total input count.
The values do not decrease. Equal values and `0` are correct.

Piper uses request sentence positions, before the spoken-text changes below.
ElevenLabs compares `alignment` with the changed sentence after whitespace normalization, then uses that sentence's request position.
It compares the text of each sentence, not sentence counts.
After the first mismatch, that marker and each subsequent marker have no position.

A message with only `normalizedAlignment` also stops positions for the remaining part of that stream.
When a message has the two keys, the provider uses `alignment` and ignores `normalizedAlignment`.
Provider sentences without a request sentence have no position. Their audio and markers continue without a turn failure.

Without the request option, the server sends no `text_end`.
Without this option, the client ignores an incoming `text_end` and gives `None`, in the two TTS methods.

Legacy backend markers have no position, with or without the request option.
The client gives a missing position as `None`. A fallback consumer must not guess a position from the sentence index.
The two client TTS methods refuse negative, boolean, non-integer, decreasing, or not-yet-sent positions with `ProtocolError`.
The last position lets the fallback continue from `full_text[text_end:]` when the audio formats agree.

Older peers reject unknown keys in the two directions. Thus callers must read the health flag before they request positions.
At `8f3d60a`, `client/assist_live_client/protocol.py:70,81,92-93` limits request and marker fields.
At `eb35c61`, the same checks are at `client/assist_live_client/protocol.py:73,84,95-96`.
The two server revisions call that decoder for negotiation at `server/assist_live_server/app.py:436`.
The default client request and default server markers keep the earlier fields unchanged.

If a provider ends with audio after its last marker, the gateway adds one last `sentence_end` for that audio.
The gateway adds no marker while the stream runs. The provider's own markers stay unchanged.
For nonempty text, a stream without audio ends with `tts_failed`, not a sentence marker.
Empty or whitespace-only text can end cleanly with a format control and no sentence controls or audio.

```json
{"type":"format","version":1,"turn_id":"01900000-0000-7000-8000-000000000001","codec":"pcm_s16le","rate":22050,"channels":1,"width":2}
{"type":"sentence_end","version":1,"turn_id":"01900000-0000-7000-8000-000000000001","sentence":0}
```

`AssistLiveClient.tts_stream()` yields `TTSFormat`, `TTSAudio(data)`, and `TTSSentenceEnd(sentence, text_end=None)` items in message order.
It refuses duplicate formats, missing formats, incorrect sentence indices, and audio without a last sentence control.
Heartbeats stay internal to the client.

The `tts()` method continues to yield only bytes for 16 kHz, 16-bit, mono PCM.
For other declared formats, it gives `ProtocolError("audio format needs the typed TTS stream")` before it yields audio.
This refusal prevents a legacy consumer from using a constant 16 kHz WAV header with 22050 Hz audio.
Use the typed API for native Piper audio.

The two client TTS methods divide input parts into `text` messages at code-point boundaries.
Each complete encoded message fits the 16384-byte control limit, with its JSON envelope and JSON-escaped text.
The receiver gets the complete input text without added or removed characters.

### Spoken text

Before synthesis, the server removes Markdown marks through one shared normalizer for Piper, ElevenLabs, and the legacy backend.
The public [design record, "Spoken text"](https://github.com/legion-works/assist-live/blob/311f984/docs/design.md#spoken-text) gives the rules.

The normalizer removes heading, quotation, and list marks at line starts.
It removes horizontal-rule lines, code-fence lines, HTML tags, and table separator rows.
It keeps the text from `[text](address)` and `![text](address)` without the address. A pipe between table cells becomes a comma.
It removes emphasis marks and inline-code backticks only when a word touches one side, not the two sides.
Thus arithmetic, `snake_case`, and URLs without Markdown stay unchanged.

A heading or list line ends a sentence, also without end punctuation.
The server holds streamed `[text](address)` text for a maximum of 2048 characters.
If no closing mark is available at that limit, the held text goes through unchanged.
HTML tag candidates use the same limit. The text `x < 5 and y > 3` stays unchanged.
The normalizer processes text in linear time.

Sentence markers and sentence timing events count request characters before normalization, not the changed text.
The server sends no sentence without letters or digits to the provider. The next marker includes those skipped characters.
A nonempty reply with only marks keeps the no-audio `tts_failed` result, so HA can use its fallback.
No protocol or client field changes.

`create_app(..., tts_provider=provider)` connects a sentence-level provider to this route.
The provider registry selects `PiperProvider.load(cache)` for `piper`. Loading uses the two hash-checked voice files in the external cache.

A nonempty unlisted voice gets `error` with `code=unknown_tts_voice`, not a default voice.
The client reports this code as `ProtocolError("unknown_tts_voice")`.
The gateway refuses the voice before the provider consumes text. Piper also keeps its own voice guard.

The legacy `AudioBackend` route stays available for embedding code.
It uses the same TTS gateway, not a different audio path.
The backend must declare `audio_format: TTSFormat`. The gateway uses the declared sample rate.
The backend supplies PCM and one `sentence_end` control after each sentence, with indices from `0`.
The gateway refuses missing formats, invalid PCM, incorrect indices, or a missing last sentence control with `tts_failed`.

`speaker_result` and `final.text` are different messages. The speaker message can follow the transcript before stream close:

```json
{"type":"speaker_result","version":1,"turn_id":"01900000-0000-7000-8000-000000000001","name":"test-speaker","distance":0.25,"destination":"local"}
```

This message does not change transcript bytes.
Destinations are `local` or `cloud`.
Without a speaker plug-in, the streaming STT gateway sends an empty `name`, distance `0.0`, and destination `local`.
This result does not identify a speaker.

Timing records for STT, TTS, fallback, and speaker ID use `data.part`, `data.provider`, and `data.destination` for the actual used service.
STT and TTS timing records do not include `data.destination` when the source has no declared destination.
They do not use the request guard's default as destination information.
The packaged Parakeet and Piper paths keep `data.destination: local`.

The backend supplies these records.
The protocol does not select a provider or tune the `safe` and `fast` settings.

### Streaming STT

`create_app(..., audio_gateway=AudioGateway(provider_factory))` selects the streaming STT path.
The factory receives the configured provider ID and makes one `STTSession` before the first audio frame.
The default ID is `parakeet`. Configuration can select a different ID without a second audio path.
Load a local provider before the service starts, then supply its `session` method through the factory.

Each turn has its own detector and session. Detection and STT decode run at the same time.

The detector's command start calls `STTSession.speech_started()` one time. There is no second VAD.

With the default `partial` end rule, the gateway flushes received detector samples at a stream stall without adding audio time.
It stops input at the endpoint, at 15 seconds of audio, or 15 seconds after input starts.
With `ASSIST_LIVE_END_RULE=checkpoint`, stream stalls do not flush detector windows.
The detector waits for the 400 ms checkpoint text at or before each early-end position.
A checkpoint deadline or a wall limit before the audio-based end sends `stt_failed`, not a shorter satisfactory turn.
See [end-rule settings and metrics](configuration.md#end-rule) and `docs/design.md` in the integration repository.

With a command start, it calls `finish()` one time after input stops.
Without a command start, it cancels the provider session and sends an empty `final` without a `final` decode.
Cloud sessions close without a commit or a request for a last transcript.
This rule applies to each provider and each type of turn end (see `docs/design.md`).

The gateway puts audio in each provider session buffer only to the end sample of the turn detector.
The session's `push()` method receives no audio after that sample, also when the message contains that audio.
With the same end sample, different message sizes give the same audio prefix to the `final` decode.
If the client stops audio before the detector ends the turn, the end sample is the last received sample.
Checkpoint decodes can use accepted audio after the detector's current position. They do not extend the session's `final` audio buffer.

The speaker plug-in receives the same accepted audio prefix as the `final` decode with each end rule.
It receives no samples after the detector's end sample.

With `partial`, a hard end gives pending detector work and its flush a 0.5 s grace period.
After that period, the gateway cancels the pending task without a wait for active detector work.
If detector work completes before cancellation ends, the gateway pushes its unsent samples before `finish()`.
This catch-up push has its own 0.5 s deadline and no retry.

The gateway does not retry a provider push that started before cancellation.
Thus the speaker audio can be one push shorter than the `final` audio.
If detector work continues or the catch-up deadline expires, `finish()` uses the accepted audio prefix.
A provider failure gives `stt_failed`.
The audio deadline does not cancel publication of the end decision.

The server publishes checkpoint `partial` text only after command start and after the detector processes that checkpoint position.
It publishes none after the end decision or from a position after the end sample.
It cancels queued checkpoint work for positions after that sample before it requests the `final` decode.

Checkpoint decodes can hold at most three of the four shared decode admission slots.
The fourth slot stays available for a `final` unless other `final` requests fill the pool.
The metric `assist_live_stt_final_admission_refusals_total` counts refused `final` admission requests in the two modes.
This metric does not add a control-message field or change the current `stt_failed` error.

With the `partial` end rule, a refused optional decode keeps the last published `partial` and does not stop the turn.
The next audio change requests a `partial` again. The metric `assist_live_stt_partial_refusals_total` counts these refusals without transcript text.
The `final` decode keeps its admission and failure rules.
A provider's own `TimeoutError` gives `stt_failed`, not a hard end or a checkpoint wall-limit count.
Only expiry of the turn's wall timer gives that wall-limit cause.

The server sends `end_decision`, one `final`, then `speaker_result` before `end` and stream close.
Without a command start, the server does not call the speaker plug-in.
It sends the same `speaker_result` as when no plug-in is set: `name=""`, `distance=0.0`, and `destination="local"`.
This lets the client distinguish no identification from a missing message.

The server does not wait for pending checkpoints at the end sample or before it to send `end_decision`.
It waits for those checkpoints before it sends a `final`.
If the server cannot publish `end_decision`, it does not send `final`.
A provider failure sends one terminal `error` with code `stt_failed`, not a `final`.
The server does not retry or use fallback after a `final`.

After a command start, the gateway checks sessions with `final_redecodes=True`.
With `partial`, it compares the `final` with the last `partial` sent in that turn.
With `checkpoint`, it uses the checkpoint text at the end sample.
Without a command start, the gateway does not use a `partial` as the `final`.

Parakeet declares this function because `finish()` decodes all accepted audio again.
Deepgram puts `final` stream segments together. Its `final` stays unchanged.
Sessions without this optional attribute also keep their `final` unchanged.

The gateway uses the same word tokenizer as the transcript guard.
It applies Unicode `casefold`, removes punctuation separators, and keeps internal straight or curly apostrophes.
Thus `don't` counts as one word. The count includes each word occurrence.
The gateway uses this replacement text only when it has two or more words and the two conditions below agree:

- The `final` has fewer words than the replacement text. An empty `final` after a command start has 0 words. A `final` with only punctuation also has 0 words.
- No word occurs in the `final` and the replacement text.

In all other conditions, the `final` stays unchanged. A shorter `final` that removes `not` but keeps other words stays unchanged.
With `partial`, replacement adds no decode or audio wait and does not use an unsent decode.
With `checkpoint`, replacement can wait for its necessary checkpoint before that checkpoint's 1 s deadline.
The two rules do not use text from a different turn.
The transcript control fields stay unchanged.

The transcript limit is 16000 JSON-escaped bytes, without the two outer quotation marks.
This budget fits the two control envelopes in the 16384-byte limit.
It applies to local and cloud providers. Parakeet uses the same limit.
A transcript above this limit gives one terminal `error` with code `stt_failed`.
The gateway does not truncate text or send an oversized `final` or `partial`.

The store receives `speech_start`, `end_candidate`, `end_decision`, `stt_partial`, `stt_final`, and `speaker_result` timing events.
These events use server UTC time and `quality=measured` at the server observation, not a device sample timestamp.
A candidate starts when the received time without voice is at the detector profile's minimum.
New voice starts a new candidate interval.

The store keeps `stt_partial` timing events without transcript text. The two transcript settings control `stt_final` text only.

Only a replaced `final` adds `data.replaced: true` to `stt_final`.
This boolean does not store text. Transcript-storage permission is not necessary for this field.
Other timing events and other values do not keep this field. Older clients can read it without negotiation.

If the server does not call the configured speaker plug-in because no command starts, the one `speaker_result` timing event has `data.reason: "no_command"`.
The event also has the destination `local` and the distance 0.0 of the empty message.
The `speaker_result` message does not have this field.

Disconnect cancels the session and awaits the gateway tasks.
CPU work can finish in its `thread` after cancellation, but it cannot write a socket or store event.

Before the server sends `final`, a timing-store failure sends one terminal `error`.
The server tries to write a `stt_failed` record. If it cannot write that record, it sends the error without a timing row.
After `final`, a speaker-write error does not send a second terminal message or add `stt_failed`.

The server does not send that speaker result. It sends `end`. The complete transcript stays correct.

The metrics endpoint counts audio timing write errors in `assist_live_audio_store_errors_total`.
Each error makes an `audio timing write failed` log entry. The entry contains no error text or transcript text.

## Heartbeats and limits

Each open audio turn has one heartbeat task, with an interval of 100 ms.
The task also runs while the backend waits for a result.
The client stops after 600 ms without a message.

The streaming STT gateway stops input after 600 ms without input and finishes recognition.
Before input ends, only the `partial` rule flushes detector samples during short stream stalls.
Input end flushes remaining samples in the two modes.

These waits do not add audio samples. The heartbeat continues during input and result waits.
After input ends, the receiver drops late audio and control frames while STT finishes.
The legacy backend path closes after 600 ms without input until it gets `end`.

Before the TTS `end` control, the server waits a maximum of 30 seconds for the first text frame or the next text frame.

The server starts a 30-second stall timer when the queue first holds more than 16 text frames.
When the provider gets a frame, the timer restarts if the queue still holds more than 16 frames. At 16 or fewer frames, the timer stops.
New text frames do not restart the timer. The server can receive `end` or a peer close while the queue is full.

Each TTS turn has a limit of 16,384 Unicode code points of input text on its WebSocket stream.
The server counts the text across all frames. Text that the provider gets from the queue stays in the total.
An empty text frame does not use a queue slot. If the text goes above the limit, the server closes with `1008 TTS text limit exceeded`.

At maximum fragmentation, the queue can hold 16,384 single-code-point strings.
On CPython 3.14, the deque and strings use about 1.13 MiB in a synthetic measurement with non-BMP code points.
This measurement does not include allocator overhead, network buffers, or provider memory.

If the input deadline or the stall timer expires, the server closes with `1008 audio timeout`.
Heartbeats continue during these waits. The client's 600 ms server-message deadline does not change.

When the server receives the TTS `end` control, the input receive deadline stops. The stall timer continues while the queue has more than 16 frames.
The server starts a 15-second output deadline at `end`, not when the queue becomes empty.
Each audio or `sentence_end` frame that the server sends restarts the output deadline. Heartbeats do not restart it.
If the output deadline expires, the server closes with `1008 audio timeout`.

The server stops the stream if the peer closes the connection, without waiting for a queue slot or a deadline.

Close cancels and awaits the heartbeat, input, output, and client sender tasks.

| Path | Maximum message or record | Queue |
|---|---|---|
| Device UDP or WebSocket | 4,096 bytes | 128 events by default, at most 4,096 |
| Audio WebSocket | 32,021 bytes | 16 input chunks, plus TTS frames that wait for a slot |
| JSON control or HTTP body | 16,384 bytes | Bounded read, no queue |
| Subscription or export record | 16,384 bytes | One record at a time |

The name-hint HTTP route has a different body limit of 386002 bytes. Turn queries use the larger response bound below.

WebSocket compression is off. The frame parser has a set message limit before JSON decoding.
The audio maximum is inclusive. The server and client accept a correct 32,021-byte frame.
A 32,022-byte frame closes with code `1009`.

The UDP stack supplies one bounded datagram. The adapter checks its length before JSON decoding or queue allocation.

HTTP and export readers check each bounded chunk before they extend a buffer.
Full device queues refuse new events without a new replay entry.
Socket writes wait for flow control. No route makes an unbounded queue.

Each export or subscription write has a 600 ms limit. If a write does not complete in time, the server stops the connection.
Do not use an export that stops during a write as a complete export.

## Records and read routes

### Client errors

`ProtocolError.kind` gives the error class without a message-text check:

| `kind` | Condition |
| --- | --- |
| `unauthorized` | An HTTP request or a WebSocket upgrade gets HTTP 401. Available from client `0.1.0a3`. |
| `refused` | The client stops on a redirect, a non-200 HTTP response other than 401, or a negotiation or audio refusal. |
| `closed` | A transport error, a closed stream, or an HTTP error from the session stops the operation. |
| `timeout` | An operation does not complete before its deadline. |
| `malformed` | A request, response, or stream has invalid data. |

The server gives HTTP 401 for an incorrect token and HTTP 403 for a satellite, turn, or owner refusal. Server responses do not change for client `0.1.0a2`.

The client gives `closed` for an HTTP error other than 401 if the supplied HTTP session uses `raise_for_status`. A WebSocket upgrade failure other than HTTP 401 or a redirect also gives `closed`.
If the supplied HTTP session uses a proxy and the proxy gives HTTP 401 for `CONNECT`, the client also gives `unauthorized`.

From client `0.1.0a2`, a refused WebSocket redirect gives the message `redirect refused`, and a closed supplied session gives `session closed`. Use `kind`, not the message text, to select the next step.
`ProtocolError(*args)` keeps its arguments and defaults to `kind=None`.
For callers, `None` means an unclassified error. All client error sites set `kind`.

The client does not follow redirects for HTTP requests. This rule also applies to the client `0.1.0a1`.
From client `0.1.0a2`, the client also does not follow redirects for WebSocket handshakes, also when the scheme, host, and port do not change. The client `0.1.0a1` does not have this rule.
From client `0.1.0a2`, a WebSocket handshake uses the connector, timeout, and default headers of the supplied session. It does not use the cookies, proxy settings, request hooks, or middlewares of that session.

### Turn records

`TurnOpen` contains `turn_id`, `satellite`, `turn_type`, `parent_turn_id`, `conversation_id`, and `record_transcripts`.
The last field defaults to `false`.

An identifier in `conversation_id` has 1 to 64 characters from `[A-Za-z0-9_-]`.
The usual integration value is `null`. An empty string is invalid.
The client and server refuse an invalid identifier with `invalid_conversation_id`. The HTTP response uses `400` and an `error` field.

The current integration and archived clients `b3b1e16`, `c3aadd3`, `5ac300b`, and `0f5241f` keep a missing identifier as `null`.
None of these clients changes `null` to an empty string.

The new identifier rule refuses writes, not historical turn reads.
The shared turn decoder replaces a nonconforming stored conversation ID with `null` in its output.
It does not change the stored row or log the stored identifier.
The `assist_live_conversation_id_removed_total` metric counts each read that replaces a value, not stored rows.
Maintenance reads can increase the count. The metric includes only the token's satellites and starts again with the process.

Exports and subscriptions contain events without conversation metadata.
They continue to read events for a historical turn without its conversation identifier.

The optional `opened_utc_ns` gives the initial open time in UTC nanoseconds.
Without it, the server uses its receipt time.
The server uses the initial time for turn expiry and retention.

The server sets `late_open: true` if the store has a newer turn for the same satellite.
It also sets the flag if the store has events with the same satellite and turn ID.
Transit time and pending events without a turn ID do not set `late_open`. An equal retry does not change the flag.
The previous rule used transit time. The flag does not change on older records.

If the store contains a turn for the same satellite with a newer open time, the server records the earlier turn as `incomplete`.
The server does not change the newer turn or give pending device events to the earlier turn.

The open times come from the HA clock.
The HA clock can move back, for example on a host that starts before its time synchronization.
Then each turn of that satellite that opens before the clock gets back to the earlier time is `incomplete`.
The server accepts the audio and events of these turns, but the turns do not get their earlier device events.
An equal retry gives HTTP `200` and makes no changes.

It refuses a time older than its retention with `late_open_too_old`.
It refuses a time more than one second after receipt with `late_open_in_future`.
The two errors use HTTP `400` and an `error` field with the named code.

The server does not refuse a turn because its parent is missing or belongs to a different satellite.
It opens that turn with `parent_turn_id=null`. The stored turn and its events keep no parent identifier.
A missing parent can follow a fallback-only turn, store retention, or a new store.
The server keeps a parent only when the store contains the parent with the same satellite.
All other turn-open checks stay unchanged.

`TimingEvent` contains `turn_id`, `satellite`, `source`, `stage`, `t_utc_ns`, `quality`, and `uncertainty_ms`.
Optional fields are `t_device_ms`, `seq`, and `data`.
Quality stays `measured`, `proxy`, or `estimate`. Estimates must have a non-negative uncertainty.

The server limits `t_utc_ns`, `opened_utc_ns`, `since_utc_ns`, and `after_event_id` to integers from `0` through `2**63 - 1`.
These fields become SQLite INTEGER values or query filters.
An out-of-range HTTP value gives `400` with `{"error": "integer_out_of_range"}`, not a storage error.
An out-of-range subscription cursor closes with code `1008` and `reason` value `integer_out_of_range`.
Device boot and sequence values and JSON-only timing data keep their unsigned 64-bit limits.

An integration-token request to `POST /v1/event` must have a non-null `turn_id`, also for source `ha_state`.
A null turn gives HTTP `403` with `{"error": "turn_required"}`.
The signed device route does not use this rule. Device events without a turn and server-generated unmatched records keep their current behavior.

### Measurement rules

See the public [design record](https://github.com/legion-works/assist-live/blob/main/docs/design.md), sections "Measurement rules" and "TTS sentence timing".
The shared `assist_live_client.models.STAGE_OWNERS` table gives the owner for each `stage` value and path.

| Stages | Server path | Fallback path |
|---|---|---|
| `wake_detected`, `mic_open`, `playback_start`, `playback_end`, `barge_in` | device | device |
| `speech_start`, `end_candidate`, `end_decision`, `stt_partial`, `stt_final`, `stt_failed`, `tts_failed` | server | integration |
| `tts_first_text`, `fallback_used`, `turn_superseded` | integration | integration |
| `satellite_state` | integration with source `ha_state` | integration with source `ha_state` |
| `tts_first_byte` | server | integration |
| `tts_sentence`, `tts_last_byte` | server | none |
| `stt_final_received`, `tts_audio_received` | integration | integration |
| `speaker_result`, `tts_text_received`, `unmatched` | server | server |
| `late_result_queued`, `late_result_delivering`, `late_result_spoken`, `late_result_cancelled`, `late_result_uncertain`, `late_result_notify_sent`, `late_result_notify_failed`, `late_result_expired` | integration | integration |

A stored `fallback_used` with `part: stt` selects the fallback owner for STT `stage` values.
The same rule with `part: tts` selects the fallback owner for TTS `stage` values.
A marker for a different part or turn does not select that path.
Send each marker before its fallback `stage` values. Earlier events without the optional fields also validate.

The server refuses a different source with HTTP `403` and `{"error": "wrong_owner"}`.
The `assist_live_wrong_owner_total` metric counts these refusals for the token's satellites.
The client gives `ProtocolError(kind="refused")`. The sender must remove and count that event, then continue with the next event.
Connection errors and timeouts do not remove pending events.

The server keeps these optional data fields:

| Stage | Fields and valid values |
|---|---|
| `fallback_used` | `part`: `stt` or `tts`. `reason`: one code below. |
| `end_decision` | `reason`: `early`, `hard`, `max_silence`, or `input_end`. `decision_source`: `server` or `ha_audio_end`. `end_sample`: non-negative integer for a server decision only. |
| `satellite_state` | `state`: `idle`, `listening`, `processing`, or `responding`. |
| `speech_start` | `onset_ms`: non-negative integer, from the start of the turn audio to the first voice sample. |
| Each `tts_` value | `request`: non-negative integer, from 0 for each turn. |
| `tts_sentence` | `index`, `text_ms`, `first_byte_ms`, `audio_ms`: non-negative integers. `text_end`: non-negative integer or `null`. |
| `tts_last_byte` | `sentences`, `audio_ms`: non-negative integers. |

All these integers are less than `2**64`. Booleans are not integers for these fields.
Unknown codes, negative numbers, and incorrect types give HTTP `400`.
The 14 fallback `reason` values are `health_timeout`, `health_error`, `server_unhealthy`, `stt_unsupported`, `tts_unsupported`, `not_local_only`, and `destination_not_local`.
The other values are `open_refused`, `open_error`, `stream_refused`, `stream_closed`, `stream_error`, `message_timeout`, and `fallback_unavailable`.

The server's `tts_text_received` marks its first text. The integration owns `tts_first_text`.
The integration uses `stt_final_received` and `tts_audio_received` for its receipt boundaries, not copies of the server's `stage` values.
The `speech_start` event keeps the detector's confirmation time. Its `onset_ms` gives the earlier audio position, not a second host timestamp.

The server's `end_decision` keeps its detector rule and `decision_source: server`.
Its `end_sample` is the number of 16 kHz mono samples in the turn audio prefix for `final`.
The integration's proxy `end_decision` does not have `end_sample`.
The audio control message `end_decision` does not have this field.

### TTS sentence timing

The server records `tts_first_byte` and one `tts_sentence` for each sentence, with a maximum of 256 events for each turn across all streams.
The sentence event time is the time when the server sends the sentence's last audio byte.
Its `index` starts at 0 in each stream. Its `text_end` equals the provider's marker position, or `null` without a position.
The server measures `text_ms` and `first_byte_ms` from `tts_text_received` with its monotonic clock.

The first value marks full sentence text. The second value marks the first audio byte of that sentence.

The `audio_ms` value gives PCM audio time in full milliseconds.
At stream end, `tts_last_byte` gives the full sentence count and audio time, also after the 256-event limit.
These two event data objects contain only integers or `null`, without provider text.
All server TTS events keep their `request` number. The next stream in the same turn increments that number.

### Turn size limits

Each turn keeps a maximum of 1024 events and 1,048,576 bytes of encoded event data.
The byte count sums the compact stored JSON, not PCM or transport bytes.
The next event must fit the two limits. A refused large event does not prevent a smaller event that fits.
The named errors are `turn_event_limit` and `turn_size_limit`, with HTTP `403` and client `kind` value `refused`.
The metrics `assist_live_turn_event_limit_total` and `assist_live_turn_size_limit_total` count these refusals.

The current client's `turn()` method has a different response bound of 1,095,680 bytes.
This equals 1,048,576 stored bytes, 1024 times 42 bytes for JSON spaces and separators, and 4096 bytes for turn metadata.
Other control messages keep the 16,384-byte bound.

The device clock consumer uses a different clock window for each boot.
Its minimum arrival offset comes from the last 60 seconds or 50 events.
Uncertainty is the median offset minus the minimum. The timing store calculates these values.
The protocol does not change a playback proxy to a measured sample time.

The turn query keeps the `TurnOpen` fields and adds status and event data.
The client `TurnRecord` type makes these fields optional for older stores.
The SQLite server supplies `status` and `events`. `events` contains the timing objects in stored `event_id` order.
These objects equal the `event` values in subscriptions and exports. Quality and uncertainty do not change.

#### Turn status

- `open`: the server waits for a playback pair or for more timing events after playback.
- `complete`: the store has a playback pair and all necessary events.
- `incomplete`: the turn ended without all the necessary events. This status does not mean that the user heard no reply.

A satellite with standard firmware sends no device events. Thus, the server gets no playback pair, and each turn of such a satellite ends as `incomplete`.

For a voice turn, the server uses the earliest available reply marker by event time.
This marker is `stt_final_received`, an integration fallback `stt_final`, HA state `responding`, or a `tts_*` event.
`playback_start` must be after the marker. It cannot be before the turn opens.
`playback_end` must be at or after that start.
For `tts_only`, STT events are not necessary. The playback start can have an event time a maximum of five seconds before the turn opens.

A playback end alone does not close the turn. The server waits a maximum of five seconds for a late start or reply marker.
The server keeps at most 16 pending playback events for each turn. When the buffer is full, it records the oldest entry as `unmatched` to make space for the new event.
It also records unpaired ends and playback events outside the time limits as `unmatched`. These records have no turn ID.

After a playback pair, the server waits five seconds for missing timing events. The query gives `open` until the server records a terminal status.
A newer open or `turn_superseded` ends a turn that waits for playback. The five-second interval does not change after a pair.

A device event without a turn ID goes to an eligible successor if its event time is at or after the successor's open time.
The five-second device buffer also bounds wake pre-roll. A wake can precede its turn's open by a maximum of five seconds.
A microphone event in that interval after the wake goes with it. An earlier turn does not get these events.
This rule also applies during the five seconds after playback if the turn does not have that event.

Other device events can go to the turn with the playback pair during its grace interval. They must have stages that the turn does not have.
Playback events do not use this rule. The event time must be from open through playback end.

Wake timing uses playback start as its limit. Microphone timing also uses playback start if the event time is in a successor's pre-roll interval.
If the selected turn has the device stage, the server records the duplicate as `unmatched`.
The server uses event times to select a turn for a `mic_open` with no turn ID.
It can attach a `mic_open` before the wake and then record the correct event as a duplicate.

For voice turns, `mic_open`, `speech_start`, `end_decision`, and `stt_final` are necessary.
The open request does not say how the turn started, so `wake_detected` is also necessary.
For `tts_only` turns and voice turns with a `tts_*` event, `tts_first_text` and `tts_first_byte` are necessary.
TTS is not necessary if the voice turn has no `tts_*` events when the five seconds end.

`tts_coverage` is `not_observed` for this result. It shows what the store had at the deadline. It does not prove a cache hit.
If the store gets TTS timing after such a turn completes, the value stays `not_observed`.
For other turns, `tts_coverage` is `observed` if the store has TTS timing and `not_observed` if it does not.

New terminal records have `status_reason` and `status_changed_utc_ns` (server UTC time in nanoseconds).
For `complete`, the reason is `required_stages` or `playback_without_tts`.
For `incomplete`, the reason can be `superseded_marker`, `newer_open`, `startup`, or `stale_admission`.
Other reasons are `timeout`, `missing_stages`, and `invalid_turn`.
`timeout` means 120 seconds with no playback pair. `missing_stages` means missing events five seconds after the pair. `invalid_turn` means the server cannot read the stored turn.
A terminal status and its time do not change. Older terminal records can omit these fields.

The server keeps unattached device events for five seconds from arrival, for the same satellite only.
When a turn opens, the server can attach pending events up to its count and byte limits. The time rules above also apply to playback.
An event that does not fit does not prevent the turn from opening. The server counts it in the limit metric and stores pending events that do not fit as `unmatched`.

Expired pending events also get `stage=unmatched`. Unmatched events keep their quality, uncertainty, and `data.original_stage`.

Known limits of these rules:

- Device playback events have no turn or playback identifier. The server gives them to a turn by event time only. Thus overlapping playback (for example a chime near the reply) can go to an incorrect turn.
- If an open turn has a wake or microphone event, the server records the wake and microphone events of the next command as `unmatched` when they come before its open. The next turn can then end as `incomplete` with `missing_stages`.
- The integration closes its own copy of a turn with a similar but separate playback rule. In rare timing, the integration can leave a turn open that the server completed, and a follow-up turn then has no parent ID.
- Server images before `1d3559d` can change completed turns to `incomplete` when Home Assistant loads its saved IDs for open turns. Later images change only `open` turns this way.
- At startup, the server marks turns that wait in their five-second `closing` interval as `incomplete` with reason `startup`, also when their playback ended. Wait at least five seconds after the last playback before you change the server image.
- The device reports one playback state for media and announcements. When an announcement plays during music, the device sends no playback events for it, and the turn ends at its time limit. A reply that does not start within the device's 15 s playback limit also has no playback events.

These limits affect turn records and measurements only. They do not change audio, transcripts, or replies.
They do not keep `data.pre_roll_ms`, because an unmatched record has no turn audio.

| Route | Contract |
|---|---|
| `GET /health` | Authenticated. `version` gives the protocol version and `server_version` gives the service version. `healthy` shows store readiness, and `capabilities` shows audio paths. |
| `GET /v1/bindings` | List of approved anonymous satellite mappings |
| `POST /v1/turns` | Open a turn in the store |
| `POST /v1/event` | Append an integration or HA-state timing event |
| `GET /v1/turns/{turn_id}` | Complete turn for an approved satellite |
| `GET /v1/export?satellite=...&since_utc_ns=...` | JSON Lines, inclusive UTC-nanosecond filter |
| WebSocket `/v1/events` | Stored event subscription |

The first subscription message is `subscribe`, with `version`, `satellite`, and `after_event_id`.
An optional `stages` list selects `stage` values. The current client sends all values that it knows.
Without this list, the server sends only the values from before sentence timing and receipt events.
This default keeps archived clients' timing and speaker subscriptions available.

Archived clients can read turn records and health with new fields.
They can export earlier `stage` values, but cannot parse exports with unknown values. Export tools must use the current client.

The server sends only event identifiers greater than that cursor.
Each envelope has `version`, a monotonically increasing stored `event_id`, and a complete `event` object.
Reconnect with the last consumed identifier. The client does not change that cursor automatically.

Each subscriber checks for new events independently. A different subscriber cannot remove its notification.
The subscription does not send an end message. From client `0.1.0a3`, a WebSocket close gives `ProtocolError(kind="closed")`.
Client `0.1.0a2` can end the iteration without an error on a WebSocket close.
Subscriptions, queries, exports, audio, and event writes apply the same satellite authorization.

`TurnStore` specifies the store interface. `SQLiteStore` supplies the SQLite implementation with 30-day retention by default.
Event rows expire based on server storage time (`stored_ns`), not the device timestamp.
Turn rows expire based on the turn's open time (`opened_ns`). Replay state stays for the secret lifetime.
The maintenance task checks retention each minute, not in event-acceptance transactions.

`GET /metrics` supplies Prometheus text with the integration token's satellite access checks.
Ordinary diagnostics contain counts only, without audio or transcripts.

The counter `assist_live_parent_turn_id_removed_total` counts parent values that the store removes when it opens turns.
It starts at 0 with each store instance and uses the token's satellite access checks.
A correct parent or no parent does not increase this counter.
Each removal logs only `absent` or `other_satellite`, without event data or parent identifiers.

The counter `assist_live_stt_final_replaced_total` counts `final` replacements for the audio gateway instance.
Its initial value is 0. It has no `labels` and contains no transcript text or turn identifiers.
Unchanged `final` results do not increase this counter.

The counter `assist_live_stt_input_stalls_total` counts live STT read deadlines that cause the server to end input.
It starts at 0 for each server instance and has no `labels`.
An `end` control or a timeout after the end decision does not increase this counter.

The histogram `assist_live_end_decision_wait_seconds` measures end-sample arrival to end decision in each mode.
Its `end_rule` Prometheus `label` is `partial` or `checkpoint`.
The counters `assist_live_checkpoint_deadline_failures_total` and `assist_live_checkpoint_wall_limit_failures_total` count checkpoint-mode failures.
These metrics contain no transcript text or turn identifiers.

Invalid stored rows do not stop maintenance, turn opening, queries, exports, or subscriptions.
The server deletes invalid pending rows. It skips invalid event and turn rows on read, but does not delete them because of these read errors.

A turn payload that is JSON but not an object is an invalid turn row.
A query for an invalid turn gives no turn. An invalid closing turn gets `status=incomplete`.
The server refuses new event writes to an invalid stored turn.

The counters `assist_live_invalid_pending_rows_total`, `assist_live_invalid_event_rows_total`, and `assist_live_invalid_turn_rows_total` count these refusals.
They count each read that refuses a row, not unique rows. They start at 0 with each store instance and use the token's satellite access checks.
Each refusal logs only the row type and error class, without row data or error text.

Without a store, record routes give a service-unavailable response.

### STT stream end log

The service queues one `stt_stream_end` INFO JSON line for each accepted STT stream during cleanup, also after a peer close or cancellation.
The service writes the lines to standard error. The service can discard lines if the log queue is full or it cannot complete a write at shutdown.
The log does not change the timing events, and it does not contain audio, transcripts, satellite keys, or tokens.

| Field | Meaning |
|---|---|
| `event` | `stt_stream_end`. |
| `turn_id` | The accepted turn ID. |
| `input_end_cause` | `client_end` for an `end` control, `stall` for a live read deadline that ends input, or `none` for other ends. |
| `last_pcm_age_ms` | Milliseconds from the last accepted PCM frame to the server's end decision. If there is no decision, the interval ends at the start of cleanup. The value is `null` if the server accepted no PCM. |
| `pcm_bytes_received` | Total accepted PCM bytes, without frame headers. |
| `final_written` | `yes` if the `final` write completed. `no` if the server did not try it. `unknown` if it did not complete. `yes` does not prove client receipt. |
| `ws_close_code` | The first close code the server requests, also for an automatic reply to a peer close. The value is `null` if there is no server close request. |

The event store uses `reason: input_end` for a client end or a stall if the detector does not select a different cause.
Without an audio path, audio gives a service-unavailable response. Store readiness controls `healthy`.

Transcript storage is on only when server policy and `TurnOpen.record_transcripts` are the two `true` values.
The two settings default to `false`.
Only the optional `data.transcript` field can keep selected transcript text.
Do not put audio or transcript text in other timing-data fields or ordinary diagnostics.

## Dependency sources

Access date: 2026-10-25 (UTC).

The server pins `aiohttp==3.14.5`. The client declares `aiohttp>=3.14.4,<4`.
The workspace lock selects `aiohttp==3.14.5` for the two packages.
[PyPI metadata](https://pypi.org/pypi/aiohttp/3.14.5/json) declares Python `>=3.10`.
Its file list includes CPython 3.14 manylinux wheels for the two server architectures:

```text
aiohttp-3.14.5-cp314-cp314-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl
SHA-256 94684b879ac1d71e4238850c99b62dc1b28d9086b156a2555f082010b85a865c
aiohttp-3.14.5-cp314-cp314-manylinux2014_aarch64.manylinux_2_17_aarch64.manylinux_2_28_aarch64.whl
SHA-256 1eb8167961ec4dfcc8cb9dd50bd0ee72519f7ef496be95203e49e27b01618382
```

The [aiohttp server source](https://docs.aiohttp.org/en/stable/_modules/aiohttp/web_ws.html) documents `max_msg_size`, compression control, and bounded socket writes.
The [client documentation](https://docs.aiohttp.org/en/stable/client_reference.html) specifies session ownership and WebSocket message limits.
