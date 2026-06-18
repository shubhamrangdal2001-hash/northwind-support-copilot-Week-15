# Seats, plans, and limits

Plans: Starter, Business, Enterprise.

| Plan       | Seats        | API rate limit | SSO | Audit log |
|------------|--------------|----------------|-----|-----------|
| Starter    | up to 10     | 60 req/min     | no  | 7 days    |
| Business   | up to 200    | 600 req/min    | yes | 90 days   |
| Enterprise | custom       | custom         | yes | 1 year    |

Adding a seat mid-cycle is prorated for the remainder of the billing period. Removing a
seat frees it at the next renewal. You cannot drop below the number of currently active
members; deactivate members first.
