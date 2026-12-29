# Open Workflow Kit
A small, provider-independent starter kit for privacy-conscious personal AI workflows. Version 0.3.0.

**Knowledge stays portable. Tasks stay actionable. Agents coordinate only when needed.**

## What's new in 0.3.0
A new [local-first measurement workflow](health_workflow.md) demonstrates how an assistant can turn overlapping wearable observations into useful context without collecting more data than necessary. Choose one eligible source per metric, retain provenance, reject stale/partial observations, conservatively match duplicate workouts, build comparable personal reference values and export only an explicit approved summary. A production checklist covers encrypted local storage, bounded relays, verification and a responsive privacy-preserving app shell.

```sh
python3 health_workflow.py
python3 -m unittest discover -v
```

The entire demo is fictional and offline. It includes no device credentials, personal records, network calls, medical scoring or deployed service. It complements the existing knowledge, task and two-agent coordination examples.

## What's new in 0.2.0
Two assistants can coordinate without sharing their private knowledge bases or polling a channel continuously. The new [event-driven coordination reference](coordination.md) demonstrates a bounded request/response exchange with authorization scopes, duplicate suppression, a reply budget and terminal responses.

```sh
python3 coordination.py
python3 -m unittest discover -v
```

Expected output includes a completed request, a suppressed duplicate delivery, and no reply to a response. See the [changelog](CHANGELOG.md) for version history.

The offline demo uses fictional availability and generic idea IDs. It makes no external calls and requires no API key. The production integration checklist explains transport authentication, consent, durable deduplication and avoidance of response loops.

## The idea
Keep knowledge in Markdown (for example Obsidian), commitments in a task register (for example Notion), and reminders in the tool you actually use. Automate only where it reduces recurring work. Keep raw correspondence and personal data out of shared knowledge.

## Start in 10 minutes
1. Copy [vault-inbox.md](vault-inbox.md) into a local Markdown vault and use it to capture one learning or decision. Review new notes at a chosen interval. Move only factual, reusable knowledge into permanent notes; put actionable commitments into the register.
2. Import [followups.csv](followups.csv) into a new private task database (or spreadsheet). Set the date column to a date type. A regular check should look only at unfinished entries whose due date has arrived. Explicitly approve any external action.
3. Copy [routines.json](routines.json) and edit only your own routine names, effort estimates and frequency. Run `python3 effort.py routines.json` to see relative weekly effort. These units are assumptions, not measured tokens, costs, or model consumption.
4. Use [review.md](review.md) to decide which routines should stay, merge, change frequency, or stop. Test before replacing any important watcher.
5. For two-agent coordination, run the demo and use [coordination.md](coordination.md) as the implementation checklist.
6. For a privacy-conscious measurement or personal-dashboard workflow, run `python3 health_workflow.py` and review [health_workflow.md](health_workflow.md).

## Scope and guardrails
No integrations, credentials, personal records, company content, proprietary automation definitions, or external calls are included. Examples are fictional. The scripts run offline on Python 3.10+ and use the standard library only. Nothing writes to a vault, Notion, email, calendar, or reminder system. Use this as a starting point, not a fully connected assistant. The coordination demo is not a production security boundary.

## Verify
`python3 -m unittest discover -v`

## Status
Small, actively developed starter project. Licensed under MIT; see [LICENSE](LICENSE). Contributions and feedback are welcome. No claims of production deployment, adoption or measured savings are made.
