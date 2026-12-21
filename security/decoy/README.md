# CortexPay Decoy Defense (experimental)

Grid Relay is an optional, isolated honeypot prototype. It must never receive real payment requests, credentials, wallet data or transaction details. Keep disabled in production. The original local ZIP passed four unit tests; repository integration and CI are not yet verified.

Deployment prerequisites: separate process and origin, no secrets, no access to internal services or outbound network, bounded resources and request timeouts, privacy-preserving event logs. Decoy interactions are signals, not proof of malicious intent or AI identity. Do not automatically block users or redirect legitimate payment requests. No changes to payment authorization or transaction logic are required.

Status: documentation only until implementation and tests are committed and reviewed.
