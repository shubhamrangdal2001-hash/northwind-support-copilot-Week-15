# Webhooks

Webhooks notify your server when events happen (order.created, ticket.updated, etc.).

- Register an endpoint under Settings > Developers > Webhooks.
- We sign every payload with an HMAC SHA-256 signature in the `X-Northwind-Signature` header.
  Verify it using your endpoint's signing secret before trusting the body.
- We retry failed deliveries (non-2xx) with exponential backoff for up to 24 hours.
- Delivery is at-least-once. Make your handler idempotent using the `event_id`.

Common mistake: returning a 200 only after slow processing. Acknowledge fast (return 2xx),
then process asynchronously, or you will hit timeouts and trigger retries.
