# WhatsApp Messaging implementation progress

18 October 2026. Local work authorized after the review. Branch: `codex/secure-send-foundation`.

Project folder: `/Users/samireddynani/projects/whatsapp_messaging`.

The [review and inbox design](reviews/2026-10-18/REVIEW-AND-INBOX-DESIGN.md) is the baseline backlog at revision `d55395fe92f576287c3a1a1778e135bf3e21f9d5`; it is not a claim that every listed issue remains unchanged after this work.

## First implementation slice

- Manual-send routes require POST, a permitted role, readable template/account/source records, matching source DocType, enabled template, matching manual/bulk mode and source filter eligibility. Bulk is limited to System Manager/Whatsapp Admin and uses permission-filtered source queries. Permission failures reach the caller instead of being swallowed at the RPC boundary.
- Message rendering no longer loads linked template documents or resolves arbitrary object attributes. Only administrator-approved source field names and two safe template label fields can be substituted. Record/field read permissions, sensitive field names/types, hidden fields, missing values and unresolved placeholders are checked before sending.
- New `Allowed Source Fields (JSON)` is permission level 1. Only System Manager/Whatsapp Admin receive read/write permissions at that level. Existing templates default to no approved source fields: a template using placeholders must be reviewed and explicitly configured. No automatic approval/migration of old mappings is performed.
- Template discovery uses user permissions and enabled manual templates, without the previous site-wide cache. The field picker is authenticated and shows only the approved template/source groups; account credential fields are never offered.
- Static recipients use their linked record names; recipient lists are no longer written to Error Log. Stored filter envelopes are decoded before document-event evaluation. Update Field handles missing prior-document snapshots.
- Disabled templates are skipped at query and dispatch boundaries. Document-event/media jobs publish after transaction commit. URL media no longer starts an empty-file upload job.
- Graph requests require the configured base URL to be exactly the HTTPS Graph host. Send/upload requests have explicit network timeouts. The default Graph version for new settings is v26.0; existing stored settings are not silently changed.
- The template field-selector JS argument now matches the backend parameter name.

## Behavior and compatibility notes

This is a security foundation slice, not the full phase-1 exit gate or a production-ready inbox. Until account memberships and secret separation are implemented, manual sending requires read access to the current phone-account DocType. Under the existing standard roles that means System Manager. Tokens now use encrypted Password storage, but account membership and agent-readable metadata separation still need implementation; this slice does not expand account permissions.

Existing placeholders referencing linked account/media/job objects are intentionally rejected. Allowed business fields must be configured by an administrator. The new schema must be migrated on a disposable test site before any deployment. Existing scheduled/cron templates continue to require the scheduler redesign in the review; new naming/one-shot completion flaws are not fixed in this slice.

## Encryption, dispatch gate, and integration validation

- Access Token is now a Password field at permission level 1, with System Manager access. A pre-model-sync patch explicitly migrates legacy Data credentials into Frappe's encrypted store and masks the old column in the same transaction. It can be rerun safely and refuses to turn an orphaned mask into a credential. Header construction uses `get_password`.
- `Enable Outbound Requests` defaults off and is writable only at permission level 1 by System Manager. Message dispatch and media upload check it before network/file activity; the central template path checks it before rendering or decrypting account credentials. Each check reads fresh state rather than reusing a cached enabled value.
- API URLs accept only the HTTPS Graph host, numeric phone IDs, valid version segments, and the two supported resource paths. Existing version settings remain unchanged until deliberately configured.
- Added a reproducible isolated Docker harness in `tests/integration/`. It uses read-only framework/app/dependency mounts, an internal-only network, no published ports, and separate database/Redis/bench volumes. It never mounts an existing site's configuration or credentials.

Validation completed on Frappe **16.52.0**, Python **3.14.8**, MariaDB **11.8** and Redis **7.2**:

- **20 local regression tests pass** (`python3 -m unittest discover -s tests -v`).
- **23 real Frappe integration tests pass** after a fresh app installation/migration. These cover encrypted storage and masked API responses, migration idempotency/rollback, default-off/fresh-read dispatch gates, actual record and field permissions, protected configuration through generic APIs, authenticated HTTP method/role checks, filters, and after-commit publication versus rollback.
- A second disposable stack installed the reviewed old revision, seeded one dummy plaintext token, and ran the actual pre-model-sync upgrade. The credential survived in encrypted storage, the patch was recorded as executed, and outbound requests stayed disabled. The same **23 integration tests passed after upgrade**; these are the same tests repeated on the upgrade path, not 23 additional distinct cases.
- Application and test Python syntax, DocType JSON, changed JavaScript syntax, shell syntax and `git diff --check` pass.

The test results are summarized in `docs/validation/security-foundation-2026-10-18.json`. Test credentials are fictional. Disposable test containers, networks and volumes are removed after validation. Browser form interaction, end-to-end RQ worker execution, provider contracts and real send/receive are not yet verified.

No live server changes, production credentials read, real messages, deployments, commits or pushes occurred.

## Next work

1. Add account memberships and separate agent-readable account metadata from integration administration. Cover list/detail/file/realtime authorization consistently.
2. Replace synchronous legacy bulk/manual transport with canonical message/outbox/attempt records, idempotency, structured results, safe timeout/Unknown handling and a database sweeper. No automatic retry of uncertain sends.
3. Add the approved-template catalogue and window policy, then signed durable webhooks and the inbox MVP described in the review. Current code still lacks delivery/read callbacks, inbound messages, approved Meta template payloads and a durable outbox; it must not be presented as a complete WhatsApp integration.
4. Verify the actual browser form and background-worker flows as they are implemented. Rebuild scheduler/run state before enabling scheduled or bulk automation.

## Codex project organization

The app and review materials are in the dedicated local app folder. The user chose to continue in the current chat for now; separate sidebar project registration and moving the chat are deferred. All app changes use the app checkout, leaving the home-server repository unchanged.
