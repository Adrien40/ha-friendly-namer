# Security Policy

## Supported versions

Only the latest release receives fixes.

## Scope

This integration and its embedded Lovelace card run 100% locally inside Home Assistant with no outbound network requests. All domain services (`preview`, `apply`, `restore`) and WebSocket commands require Home Assistant administrator privileges. Friendly Namer only updates the `name` and optional `disabled_by` fields in the Entity Registry and stores backups locally in `.storage/friendly_namer.backups` (never altering `entity_id` or `unique_id`).

## Reporting a vulnerability

Please do not open a public issue for a security problem.

Use GitHub's private reporting instead: go to the **Security** tab of this repository and click **Report a vulnerability**
(direct link: <https://github.com/Adrien40/ha-friendly-namer/security/advisories/new>).

Include the integration version, the Home Assistant version, and steps to reproduce. You will get an answer as soon as possible, and the fix will be credited to you if you wish.
