# Looking up an order

Support agents and customers can look up orders by order ID or email.

- Order IDs look like `NW-` followed by 8 digits, e.g. NW-10482911.
- In the agent console, open Orders and search by ID, customer email, or PO number.
- Order states: created, paid, fulfilled, shipped, delivered, cancelled, refunded.
- An order can only be cancelled before it reaches the `shipped` state. After shipping,
  use the returns flow instead.

The order-lookup API endpoint is GET /v1/orders/{id}. It returns status, line items, and
the tracking number once shipped.
