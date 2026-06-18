# Shipping and tracking

Once an order ships, a tracking number is attached and the customer is emailed.

- Standard shipping is 3 to 5 business days; expedited is 1 to 2.
- Tracking numbers appear on the order detail and via the API once status is `shipped`.
- Carriers: UPS and DHL depending on region. We do not ship to PO boxes for expedited.
- If tracking shows no movement for 5 business days, open a carrier trace from the order.
