# Security overview

- Encryption: TLS 1.2+ in transit; AES-256 at rest.
- Northwind is SOC 2 Type II audited annually. Report available under NDA.
- Access: employee access to customer data is least-privilege and logged. Production access
  requires approval and is reviewed quarterly.
- Secrets: customer API tokens are stored hashed. We never log full tokens.
- Vulnerability disclosure: security@northwind.com. We run a private bug bounty.

Incident response: customers affected by a confirmed breach are notified within 72 hours.
