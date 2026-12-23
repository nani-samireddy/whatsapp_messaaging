# WhatsApp Messaging (active Frappe app): recovery context

Recorded 23 December 2026 for restoring work after a laptop reset. Read this first in a new assistant session, then consult the current repository and linked documents. Historical chat statements can be stale; repository state and dated validation take precedence.

## Project and checkout

Frappe shared WhatsApp inbox, templates, campaigns, durable outbox/webhooks, private media and automatic document delivery.

- Repository: https://github.com/nani-samireddy/whatsapp_messaaging
- Restore branch: `feature/production-readiness`
- Original checkout: `/Users/samireddynani/projects/frappe/development/frappe-bench/apps/whatsapp_messaging`
- Starting point before the recovery commit: `b268950`
- Stack: Frappe 16.52.0, Python and Desk JavaScript, MariaDB/Redis/RQ; tests use isolated/mock provider transport.

## Current work and decisions

This is the active checkout. The top-level projects/whatsapp_messaging directory is an older recovery copy on codex/secure-send-foundation at a9d8996 and must not be mistaken for the latest implementation.
The active local branch is feature/production-readiness. Its pre-recovery source b268950 is already recorded on remote main/develop. Current work includes existing Frappe roles, shared inbox, canonical conversation/history, durable delivery, signed webhooks, campaign schedules, Meta catalogue, private media and document-delivery guides.
Saving content/uploading media does not send it. Outbound, inbound and automation switches default off independently. Provider acceptance is distinct from delivery. Media cloud uploads use the dedicated whatsapp_media queue.
apps.json in frappe-deployment selects remote main; publishing this feature branch does not deploy it or change that selection.

## Development and verification

```sh
python3 -m unittest discover -s tests -v
# In a restored disposable/new Frappe bench:
# bench --site YOUR_SITE install-app whatsapp_messaging
# bench --site YOUR_SITE migrate
# bench build --app whatsapp_messaging
```

23 December 2026: active source was clean before this documentation addition. Historical latest completion record reports 26 local and 176 isolated integration checks; current local checks are recorded in the recovery manifest.

## Read next

- [README.md](README.md)
- [docs/APP-COMPLETION.md](docs/APP-COMPLETION.md)
- [docs/PRODUCTION-READINESS.md](docs/PRODUCTION-READINESS.md)
- [docs/IMPLEMENTATION-PROGRESS.md](docs/IMPLEMENTATION-PROGRESS.md)
- [docs/WORKSPACES-AND-INBOX.md](docs/WORKSPACES-AND-INBOX.md)
- [docs/ROLE-PERMISSIONS.md](docs/ROLE-PERMISSIONS.md)
- [docs/DOCUMENT-DELIVERY.md](docs/DOCUMENT-DELIVERY.md)
- [docs/MEDIA-LIBRARY-REVIEW.md](docs/MEDIA-LIBRARY-REVIEW.md)
- [tests/integration/README.md](tests/integration/README.md)

## Next steps

Check the current completion/production-readiness documents before launch. Live Meta acceptance, public HTTPS webhook delivery and actual account capabilities need separate verification. Restore the correct app alongside HMS, migrate/build only on an intended site, and configure media workers deliberately.

## Data outside Git

Keep Frappe site_config encryption keys, encrypted credential/database backups, private media and Meta/Cloudflare credentials separately. Source alone cannot reconstruct site secrets or live delivery state.

## Resume prompt

> Read PROJECT_CONTEXT.md, README.md and the linked status/architecture documents. Inspect git status and the current branch. Use the private recovery pack's matching chat transcripts for earlier user decisions. Report what is preserved and what remains unverified before continuing the next requested change. Preserve existing user data and distinguish local development from production.
