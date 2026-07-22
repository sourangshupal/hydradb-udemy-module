# Multi-Customer Security Workflow

```mermaid
flowchart TB
    subgraph CustomerA [customer_a database]
        A1[engineering docs]
        A2[sales docs]
    end
    subgraph CustomerB [customer_b database]
        B1[engineering docs]
    end
    Q1[Query customer_a engineering] --> A1
    Q2[Query customer_b engineering] --> B1
    Q3[Query customer_b for customer_a data] -->|zero results| X[No leakage]
```

## Rules

- One database per customer.
- Use metadata for department-level scoping within a customer.
- Never rely on a query-time flag alone for isolation.
