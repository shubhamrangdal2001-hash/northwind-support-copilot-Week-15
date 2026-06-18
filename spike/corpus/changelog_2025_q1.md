# Changelog - Q1 2025

## 2025-03-18
- Added SCIM 2.0 provisioning for Enterprise.
- API: new `GET /v1/orders` with cursor pagination. Offset pagination is deprecated and
  will be removed 2025-09-01.

## 2025-02-04
- Webhook signatures upgraded to HMAC SHA-256 (was SHA-1). SHA-1 disabled 2025-04-01.
- Audit log retention on Business increased from 30 to 90 days.

## 2025-01-15
- New "past due" read-only state replaces immediate suspension on failed payment.
