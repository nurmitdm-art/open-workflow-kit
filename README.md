# Open Workflow Kit
A small, provider-independent starter kit for a personal AI-assisted workflow. Version 0.1.0.

## The idea
Keep knowledge in Markdown (for example Obsidian), commitments in a task register (for example Notion), and reminders in the tool you actually use. Automate only where it reduces recurring work. Keep raw correspondence and personal data out of shared knowledge.

## Start in 10 minutes
1. Copy vault-inbox.md into a local Markdown vault and use it to capture one learning or decision. Review new notes at a chosen interval. Move only factual, reusable knowledge into permanent notes; put actionable commitments into the register.
2. Import followups.csv into a new private task database (or spreadsheet). Set the date column to a date type. A regular check should look only at unfinished entries whose due date has arrived. Explicitly approve any external action.
3. Copy routines.json and edit only your own routine names, effort estimates and frequency. Run `python3 effort.py routines.json` to see relative weekly effort. These units are assumptions, not measured tokens, costs, or model consumption.
4. Use review.md to decide which routines should stay, merge, change frequency, or stop. Test before replacing any important watcher.

## Scope and guardrails
No integrations, credentials, personal records, company content, proprietary automation definitions, or external calls are included. Examples are fictional. The script runs offline on local JSON with Python 3.10+ and standard library only. Nothing writes to a vault, Notion, email, calendar, or reminder system. Use this as a starting point, not a fully connected assistant.

## Verify
`python3 -m unittest discover -v`

## Status
Initial release. Licensed under MIT; see LICENSE. Contributions and feedback are welcome. This is a new, small starter project, not a fully connected automation platform.
