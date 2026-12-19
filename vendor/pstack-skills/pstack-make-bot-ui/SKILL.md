---
name: pstack-make-bot-ui
description: Build a UI that triggers an existing bot or automation over a webhook, with server-side credentials and optional access through an existing Tailscale node.
---

# Make a webhook bot UI

Read [Codex runtime conventions](../pstack-poteto-mode/references/codex-runtime.md).

Build a page whose buttons POST to a local server. That server sends a documented JSON payload to the user's bot or automation endpoint. Keep credentials on the server.

## Establish the endpoint

Inspect the user's existing webhook service, repository, or connected tools for its supported URL, payload, authentication, and response contract. If a connected service can create the automation and the user requested creation, use that service's actual tool schema. Otherwise obtain the endpoint and contract from the user. Codex does not supply a built-in webhook routine API.

Treat incoming webhook data as untrusted input. Define a small typed payload with named actions and validate it at the server boundary.

## Credentials

Use an existing secret store or a local configuration file excluded from version control and readable only by its owner. Tell the user where to populate missing credentials locally. Use a secret-input facility only when the current host actually provides one. Keep secret values out of chat, browser code, logs, and tool output.

## Implement and verify

Follow the existing project's framework and run commands. The browser calls the local server; the server calls the remote webhook using the provider's documented authentication headers. Use bounded timeouts. Match retry behavior to the provider's delivery and idempotency contract.

Return clear success or failure to the UI. Before handing off, exercise one harmless authorized payload end to end and capture the observable response. Durable queues or retry logs are appropriate only when the requested delivery requirements need them.

## Optional Tailscale access

Use the existing node when `tailscale status` reports one. Inspect its hostname and `tailscale ip -4`. When tailnet access is requested, choose a bind address and serving method appropriate to the existing network setup, and verify reachability.

If Tailscale is missing, prepare the platform-appropriate installation and login steps within the user's requested scope. Preserve existing node settings. The user completes any identity-provider login. Verify the resulting URL before reporting the UI live.
