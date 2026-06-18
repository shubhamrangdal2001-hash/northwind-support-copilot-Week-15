# Configuring SSO (SAML 2.0)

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
