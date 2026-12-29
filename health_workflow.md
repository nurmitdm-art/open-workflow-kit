# Local-first personal measurement workflow

This reference extends the kit from tasks and agent coordination to a practical problem: how to turn overlapping wearable observations into useful, bounded context without turning a private assistant into a collection of unnecessary data. The example is provider-independent, offline and entirely fictional. It is not a copy of a personal dashboard or a production medical application.

## Run the reference

```sh
python3 health_workflow.py
python3 -m unittest test_health_workflow -v
```

The fictional example has two wearable sources reporting overlapping step totals and one duplicated walk. It chooses the preferred available observation instead of adding the totals, suppresses the overlap, shows a same-source reference in its provisional phase, and constructs a deliberately small optional agent summary. No API credentials, network requests, real measurements or private identifiers are required. The demo has no persistent storage.

## Data contract: decide before collecting

| Question | Contract |
| --- | --- |
| What can this measurement help decide? | Start with an explicit use case: a morning orientation, a voluntary movement goal, or a training review. No metric solely because it exists. |
| What exactly is measured? | Canonical metric, unit, local calendar day, source, measurement time, retrieval time, and coverage. Normalize in a source-specific adapter; distinguish a pulse sample from a daily average and a partial day from a complete day. |
| Is it safe to use? | Reject inappropriate units, non-finite numbers, future times, incomplete historical totals and stale live signals. A legitimate ongoing-day report is different from an incomplete API response. Missing means unknown, not zero. |
| Which source wins? | Define metric-specific priorities explicitly. Use the best eligible whole observation and a documented fallback. Never add duplicate day totals or average incompatible device algorithms. Conflicting same-source reports require review. |
| Is a workout duplicated? | Use a conservative interval match to select one source and count suppressed candidates. An overlap is evidence, not proof of identity. Never merge its calories, pace, etc. into invented totals. |
| What is the personal reference? | Build it from comparable completed days of the same source. The demo exposes sample count and illustrative collection progress (3 days for provisional, 20 for an established reference), not a validated clinical threshold. A device switch starts a new comparable reference. |
| What leaves the device? | A separately approved field allowlist, not the entire snapshot. The demo defaults to two daily totals, excludes timestamps, workouts and raw samples, and supports an empty allowlist. Production exports must also validate actual destination and authentication. |

## Reference architecture

```mermaid
flowchart LR
  A[Authorized wearable A] --> N[Normalize in memory]
  B[Authorized wearable B] --> N
  N --> Q[Quality + source selection]
  Q --> E[Encrypted local record]
  E --> U[Private live dashboard]
  E --> M[Approved field allowlist]
  M --> R[Optional authenticated encrypted relay]
  R --> C[Assistant context]
  C -. factual interpretation .-> P[Owner chooses next step]
```

Keep collection and presentation independent of the assistant's availability. A small scheduled local service can acquire observations even if the user's laptop is asleep. The UI should surface source, freshness, missing data and uncertainty, not silently recycle yesterday's value as today's. A context-aware assistant can combine approved measurements with the owner's explicit goals, self-reported well-being or calendar information only when those sources are separately authorized and relevant. A subjective description or a late event is context, not proof of causation. No autonomous clinical, medication or other high-stakes recommendations.

### Production security checklist (not implemented by the offline demo)

- Use only authorized, documented data-access methods with revocable least-privilege scopes. Check provider terms and retention requirements; avoid archiving raw API responses, opaque tokens or diagnostic dumps. Process raw input in memory and persist only necessary normalized fields. Redact logs, errors and example payloads.
- Treat every real wearable observation as sensitive. Encrypt data and OAuth/API credentials at rest using reviewed authenticated encryption and independent key management. A key next to its encrypted data is not protection against disk theft. Use the platform's supported secure store or hardware-backed sealing and a documented recovery plan; test encryption, decryption and restart before trusting them.
- Isolate the service, bind only necessary local paths, keep network exposure private and authenticated, use read-only mounts and minimum privileges. Verify that decrypted keys, credentials and temporary records cannot spill into persistent swap, crash dumps, backups or logs. Hardware-backed keys alone do not ensure protection against compromised running systems or theft of the complete device. Do not silently weaken other services or modify whole-disk settings.
- If an optional assistant relay is needed, authorize each field and destination. Encrypt the summary before it leaves the local service, use authenticated transport, validate schemas, cap size and retention, deny unexpected fields, and never broaden scope simply because a dashboard adds another metric.
- Stage a migration separately. Verify a known-good snapshot, encrypted round trip, offline boot, authenticated/unauthenticated requests, and a fresh collection with no laptop dependency. Keep the prior version for a clearly bounded rollback window; old plaintext copies, snapshots and backups are a separate disposal decision. Do not imply irreversible secure erasure on copy-on-write storage without evidence.
- Confirm health endpoints test the actual required result, not just whether a process is running. Distinguish an unavailable API from a valid zero. Monitor freshness and failures, not unnecessary routine data.

### Responsive private dashboard pattern

Render an honest static interface before waiting for live measurements. Show a loading or connection state, allow manual refresh without reloading the full application, honor reduced-motion preferences, and test at the actual mobile viewport. A device-local service worker can cache **only** the static HTML/CSS/JS shell after an authenticated visit. Explicitly exclude every health-data endpoint, restrict the cache to the same origin and known shell route, and verify responses by type/marker. Health API responses should use `no-store`; no raw measurements in Service Worker CacheStorage, localStorage or IndexedDB. On denied access, clear the static shell cache, never substitute cached health information. A first visit may still need the private network; test slow network, offline, refresh, failed authorization and version updates. Keep the privacy boundary even when optimizing speed.

## Limitations

The selection and overlap rules are demonstrative deterministic policies, not vendor-specific calibration or medical validation. Real adapters must distinguish local calendar boundaries, multi-day sleep sessions, changing device firmware, source coverage, and time-domain units. The sample's broad plausibility bounds are input sanity checks, not healthy ranges. A personal reference is not a readiness score or diagnosis. The default illustrative sample counts and step target are not universal health recommendations. No real API integration, encryption primitives, account configuration, service worker, cloud transport, dashboard deployment or secrets are included in this repository. Do not deploy the example as a production service. Refer to your platform's official security and provider documentation for those components.
