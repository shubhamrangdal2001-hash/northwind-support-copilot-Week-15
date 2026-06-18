#!/usr/bin/env python3
"""Assemble a realistic, slightly-messy Northwind support corpus (18 docs).

These stand in for exported help-center articles, changelogs, and policy PDFs.
For a real submission, swap these for genuinely exported docs; the structure and
the spike both work unchanged.
"""
import os
import textwrap

ROOT = os.path.dirname(os.path.abspath(__file__))
CORPUS = os.path.join(ROOT, "spike", "corpus")
os.makedirs(CORPUS, exist_ok=True)

DOCS = {}

DOCS["help_password_reset.md"] = """# Resetting your Northwind password

If you cannot sign in, you can reset your password from the login screen.

1. Go to app.northwind.com/login and click **Forgot password**.
2. Enter the email address on your Northwind account.
3. We send a reset link that is valid for 30 minutes. If it expires, request a new one.
4. Choose a new password with at least 12 characters, one number, and one symbol.

Note: SSO (SAML / Okta) accounts cannot reset a password here. Password is managed by
your identity provider. Contact your workspace admin instead.

If you do not receive the email within 5 minutes, check spam and confirm the address is
the one your admin invited. Reset emails come from no-reply@northwind.com.
"""

DOCS["help_sso_setup.md"] = """# Configuring SSO (SAML 2.0)

Northwind supports SAML 2.0 single sign-on on Business and Enterprise plans.

Setup (admin only):
- Open Settings > Security > SSO.
- Paste your IdP metadata URL or upload the XML.
- Set the ACS (Assertion Consumer Service) URL we provide into your IdP.
- Map the email and displayName attributes.
- Enable **Just-in-time provisioning** if you want users created on first login.

Enforcement: once you toggle "Require SSO", password login is disabled for all
non-admin members. Admins keep a break-glass password login in case the IdP is down.

SCIM provisioning is separate and documented in the SCIM guide. SSO alone does not
deprovision users; use SCIM for automatic offboarding.
"""

DOCS["help_billing_invoices.md"] = """# Invoices and billing

Northwind bills monthly or annually. Invoices are generated on the first of the month.

- Find invoices under Settings > Billing > Invoices. Download as PDF.
- Only Billing Admins can view invoices and update payment methods.
- We accept credit card and ACH. Wire transfer is available on annual Enterprise contracts.
- Failed payments are retried after 3 and 7 days. After 14 days the workspace moves to a
  read-only "past due" state until payment succeeds.

Tax: VAT / GST is added based on your billing address. Add your VAT ID under
Settings > Billing > Tax to have it shown on the invoice.
"""

DOCS["help_refund_policy.md"] = """# Refund policy

Northwind subscriptions are billed in advance and are generally non-refundable.

Exceptions:
- Annual plans cancelled within 14 days of the initial purchase are eligible for a full refund.
- Duplicate charges are always refunded.
- Downgrades take effect at the next renewal; we do not prorate refunds for downgrades mid-cycle.

To request a refund, the Billing Admin should contact support with the invoice number.
Refunds are issued to the original payment method within 5 to 10 business days.
"""

DOCS["help_seats_and_plans.md"] = """# Seats, plans, and limits

Plans: Starter, Business, Enterprise.

| Plan       | Seats        | API rate limit | SSO | Audit log |
|------------|--------------|----------------|-----|-----------|
| Starter    | up to 10     | 60 req/min     | no  | 7 days    |
| Business   | up to 200    | 600 req/min    | yes | 90 days   |
| Enterprise | custom       | custom         | yes | 1 year    |

Adding a seat mid-cycle is prorated for the remainder of the billing period. Removing a
seat frees it at the next renewal. You cannot drop below the number of currently active
members; deactivate members first.
"""

DOCS["help_api_authentication.md"] = """# API authentication

The Northwind REST API uses bearer tokens.

- Create a token under Settings > Developers > API tokens. Tokens are shown once.
- Send it as `Authorization: Bearer <token>`.
- Tokens inherit the permissions of the creating user. Use a service account for automations.
- Rotating: create a new token, deploy it, then revoke the old one. Revocation is immediate.

Rate limits are per workspace, not per token (see Seats and plans). A 429 response includes
a `Retry-After` header in seconds. Back off and retry; do not hammer.
"""

DOCS["help_webhooks.md"] = """# Webhooks

Webhooks notify your server when events happen (order.created, ticket.updated, etc.).

- Register an endpoint under Settings > Developers > Webhooks.
- We sign every payload with an HMAC SHA-256 signature in the `X-Northwind-Signature` header.
  Verify it using your endpoint's signing secret before trusting the body.
- We retry failed deliveries (non-2xx) with exponential backoff for up to 24 hours.
- Delivery is at-least-once. Make your handler idempotent using the `event_id`.

Common mistake: returning a 200 only after slow processing. Acknowledge fast (return 2xx),
then process asynchronously, or you will hit timeouts and trigger retries.
"""

DOCS["help_order_lookup.md"] = """# Looking up an order

Support agents and customers can look up orders by order ID or email.

- Order IDs look like `NW-` followed by 8 digits, e.g. NW-10482911.
- In the agent console, open Orders and search by ID, customer email, or PO number.
- Order states: created, paid, fulfilled, shipped, delivered, cancelled, refunded.
- An order can only be cancelled before it reaches the `shipped` state. After shipping,
  use the returns flow instead.

The order-lookup API endpoint is GET /v1/orders/{id}. It returns status, line items, and
the tracking number once shipped.
"""

DOCS["help_shipping_tracking.md"] = """# Shipping and tracking

Once an order ships, a tracking number is attached and the customer is emailed.

- Standard shipping is 3 to 5 business days; expedited is 1 to 2.
- Tracking numbers appear on the order detail and via the API once status is `shipped`.
- Carriers: UPS and DHL depending on region. We do not ship to PO boxes for expedited.
- If tracking shows no movement for 5 business days, open a carrier trace from the order.
"""

DOCS["help_returns_rma.md"] = """# Returns and RMA

Returns require an RMA (Return Merchandise Authorization) number.

1. From the delivered order, click **Start a return** and pick the items.
2. We issue an RMA number and a prepaid label (for defective items only).
3. Customer ships the item back within 30 days of delivery.
4. On receipt and inspection, a refund or replacement is issued within 5 business days.

Non-defective returns: the customer pays return shipping and a 10% restocking fee may apply.
Opened consumable items cannot be returned.
"""

DOCS["help_data_export.md"] = """# Exporting your data

You can export workspace data at any time.

- Settings > Data > Export creates a downloadable archive (JSON + CSV) within a few hours.
- Admins receive an email with a link valid for 72 hours.
- Exports include records and metadata but not deleted items past the 30-day trash window.
- For programmatic export, use the API list endpoints with pagination.

Data residency: workspaces are created in US or EU regions. Exports are generated in-region.
"""

DOCS["help_account_deletion.md"] = """# Deleting your account or workspace

Deleting is permanent after a grace period.

- A member can leave a workspace from their profile; this does not delete workspace data.
- A workspace Owner can delete the entire workspace under Settings > Danger Zone.
- Deletion is soft for 30 days (recoverable by contacting support), then hard-deleted.
- Active paid subscriptions must be cancelled before workspace deletion.

GDPR / CCPA data subject deletion requests are handled within 30 days; see the Privacy policy.
"""

DOCS["policy_privacy.md"] = """# Privacy policy (excerpt)

Northwind processes personal data as a data processor on behalf of customers.

- Data categories: account identifiers, content you store, usage logs.
- Sub-processors are listed at northwind.com/subprocessors and updated with 30 days notice.
- Data residency: choose US or EU at workspace creation. Data does not leave the chosen region
  except for sub-processors explicitly listed.
- Retention: deleted data is purged from primary stores within 30 days and from backups within 90 days.
- Data subject requests (access, deletion, portability) are fulfilled within 30 days.

Contact the Data Protection Officer at dpo@northwind.com.
"""

DOCS["policy_security.md"] = """# Security overview

- Encryption: TLS 1.2+ in transit; AES-256 at rest.
- Northwind is SOC 2 Type II audited annually. Report available under NDA.
- Access: employee access to customer data is least-privilege and logged. Production access
  requires approval and is reviewed quarterly.
- Secrets: customer API tokens are stored hashed. We never log full tokens.
- Vulnerability disclosure: security@northwind.com. We run a private bug bounty.

Incident response: customers affected by a confirmed breach are notified within 72 hours.
"""

DOCS["policy_sla.md"] = """# Service Level Agreement (SLA)

Applies to Enterprise plans.

- Uptime commitment: 99.9% monthly for the core API and app.
- Measurement excludes scheduled maintenance announced 48 hours in advance.
- Credits: 99.0-99.9% = 10% credit; 95-99% = 25%; below 95% = 50% of monthly fee.
- Support response targets: P1 (down) 1 hour, P2 (degraded) 4 hours, P3 (question) 1 business day.
- Credits must be requested within 30 days of the incident.
"""

DOCS["policy_acceptable_use.md"] = """# Acceptable use policy

Do not use Northwind to:
- Store or transmit unlawful content or malware.
- Send unsolicited bulk messages (spam) via our APIs or email features.
- Attempt to bypass rate limits, probe, or load-test without written permission.
- Resell the service without a partner agreement.

Violations may result in throttling, suspension, or termination. We notify the workspace
Owner before suspension except where immediate action is needed to protect the platform.
"""

DOCS["changelog_2025_q1.md"] = """# Changelog - Q1 2025

## 2025-03-18
- Added SCIM 2.0 provisioning for Enterprise.
- API: new `GET /v1/orders` with cursor pagination. Offset pagination is deprecated and
  will be removed 2025-09-01.

## 2025-02-04
- Webhook signatures upgraded to HMAC SHA-256 (was SHA-1). SHA-1 disabled 2025-04-01.
- Audit log retention on Business increased from 30 to 90 days.

## 2025-01-15
- New "past due" read-only state replaces immediate suspension on failed payment.
"""

DOCS["changelog_2025_q2.md"] = """# Changelog - Q2 2025

## 2025-06-10
- Data residency: EU region now available at workspace creation.
- Expedited shipping no longer available to PO boxes.

## 2025-05-02
- Rate limits raised: Business 300 -> 600 req/min.
- 429 responses now include a `Retry-After` header.

## 2025-04-20
- Returns: prepaid labels now issued automatically for defective items.
- Refund window for annual plans clarified to 14 days from initial purchase.
"""

def main():
    for name, body in DOCS.items():
        with open(os.path.join(CORPUS, name), "w") as f:
            f.write(textwrap.dedent(body).strip() + "\n")
    print(f"Wrote {len(DOCS)} docs to {CORPUS}")

if __name__ == "__main__":
    main()
