# API authentication

The Northwind REST API uses bearer tokens.

- Create a token under Settings > Developers > API tokens. Tokens are shown once.
- Send it as `Authorization: Bearer <token>`.
- Tokens inherit the permissions of the creating user. Use a service account for automations.
- Rotating: create a new token, deploy it, then revoke the old one. Revocation is immediate.

Rate limits are per workspace, not per token (see Seats and plans). A 429 response includes
a `Retry-After` header in seconds. Back off and retry; do not hammer.
