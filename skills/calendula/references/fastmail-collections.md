# Fastmail collection constraints

Observed local Fastmail behaviors; apply before a Fastmail collection write or cross-collection move.

- New VTODO-bearing lists needed explicit component support at creation:

```bash
~/.local/bin/calendula caldav create <LIST-ID> -d "<Name>" --component VTODO --component VEVENT --json
```

- Check `caldav list --json` for `VTODO` in the target's `components` before writing todos there (an empty `components` array means the server declares no restriction). The shared `calendar create` command at v0.2.0 has no `--component` selector.
- Historical Fastmail tests rejected a UID already stored in another collection with HTTP 403. Give every newly created or scratch item a fresh UID. For a cross-collection move, you MUST handle source deletion and destination creation separately and reconcile both collections by UID if interrupted, because Fastmail can reject a duplicate UID with HTTP 403.
- HTTP 403 can also signal permissions, unsupported components, or malformed input; inspect the actual response and target before concluding UID collision.
