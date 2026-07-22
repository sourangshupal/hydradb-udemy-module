# Databases & Collections

## B2B pattern

One database per customer; collections represent departments.

```mermaid
flowchart LR
    subgraph CustomerA [customer_a database]
        A1[engineering collection]
        A2[sales collection]
    end
    subgraph CustomerB [customer_b database]
        B1[engineering collection]
        B2[sales collection]
    end
    CustomerA -.->|no cross-read| CustomerB
```

## B2C pattern

One database for the organization; collections represent users.

```mermaid
flowchart LR
    subgraph Acme [acme_corp database]
        U1[user_alice]
        U2[user_bob]
    end
```

A database is fully isolated. A collection scopes queries and memories within a database.
