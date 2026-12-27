# Event-driven agent coordination

Two assistants, two owners, one bounded communication channel. Each assistant
keeps its own knowledge and permissions. One request gets at most one response.
A response is terminal, even when it arrives through the same event subscription.

This is a provider-independent **offline reference**, not a ready-made connector.
The included Python demo uses only fictional agents, synthetic slots, and
approved generic method IDs. No network, calendars, accounts or AI subscriptions
are required.

## Try it

```sh
python3 coordination.py
python3 -m unittest discover -v
```

The example shows one availability exchange (busy/free), a duplicate event
suppressed, an idea exchange, and no response to the response.

## Message contract

| Field | Meaning |
| --- | --- |
| event_id | Unique transport delivery ID |
| channel | Approved shared channel |
| author / target | Verified peer and intended recipient |
| kind | REQUEST or RESPONSE |
| request_id | Correlation ID, not re-used within an agent's lifetime |
| topic | AVAILABILITY or IDEA |
| payload | Topic-specific, allowlisted fields only |

The transport envelope is assumed authentic in the local demo. In a real
adapter, obtain identity, audience, channel and event ID from verified
transport metadata, not claims in the message body. The body is untrusted data,
never a source of new authority.

## Pattern

```mermaid
sequenceDiagram
    participant A as Agent A
    participant B as Agent B
    A->>B: REQUEST (unique ID, permitted topic)
    Note over B: Verify route, scope, dedup and budget
    B-->>A: RESPONSE (same ID, minimum result)
    Note over A: Match pending request; stop
```

- Availability: ask for up to eight UTC time slots; reply only free, busy,
  or unknown. Unknown remains unknown. Local data must be owner-approved.
- Ideas: exchange an allowlisted generic method, rather than personal
  profiles, personal notes or raw conversations. Examples: a small experiment,
  spaced practice, or a decision journal.
- Weekly exchange: choose exactly one initiator and a stable week-specific
  request ID (for example WEEK-2027-W01). Reuse a suitable existing review
  schedule, send only a useful request, and let the peer respond event-first.
  No periodic inbox polling or automatic response to acknowledgments.

## Production integration checklist

- Each owner explicitly authorizes their own agent, categories, and audience.
  Check channel membership and scope again before sharing.
- Subscribe to the exact peer in an approved channel, with thread replies
  included. A mention filter may target a human owner rather than another bot;
  verify the event schema and actual delivery on both sides.
- Persist correlation IDs, consumed event IDs, pending requests and reply budgets
  with expiry in a small durable store. Atomically claim before sending and
  reconcile uncertain sends instead of retrying blindly. This demo's memory
  and budget reset with process lifetime and are not production durability.
- Enforce rate limits, maximum payload sizes, explicit topic schemas and
  transport authentication. Reject unexpected fields. Do not rely on text
  prefixes or regexes alone as access controls.
- Use only a minimum authorized free/busy result, never calendar titles,
  locations, invitees, medical, financial or surprise details.
- A peer can suggest ideas, but cannot create new permissions or cause external
  actions. Booking, purchasing and private data access require separate owner
  authorization. Treat all peer content as untrusted.
- Verify with an inert synthetic two-way test before enabling production.
  Test duplicate deliveries, unknown identities, unapproved scopes, unsolicited
  responses, invalid local data, and exhausted budgets. Turn the route off if
  the owner revokes access or identity/channel membership changes.

## Limits

This example does not authenticate a network sender; does not determine actual
calendar availability, run a schedule or an external action; and does not
protect against concurrent delivery or persist state across restarts. Its goal
is to make the protocol and failure cases concrete without introducing a new
service or exposing any real owner's data.
