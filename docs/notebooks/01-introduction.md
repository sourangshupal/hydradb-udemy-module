# 01 — Introduction to HydraDB

Sets up the client and creates the first database.

```mermaid
sequenceDiagram
    Student->>+HydraDB: create database
    HydraDB-->>-Student: provisioning accepted
    loop Poll status
        Student->>HydraDB: databases.status()
        HydraDB-->>Student: infra ready
    end
```

## Concepts covered

- Similarity is not relevance
- The 5 systems problem
- HydraDB as unified context infrastructure
