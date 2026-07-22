# The 5 Primitives

HydraDB unifies context infrastructure into five primitives.

```mermaid
flowchart TB
    subgraph Ingestion
        K[Knowledge]
        M[Memories]
    end
    subgraph Organization
        D[Databases]
        C[Collections]
        Meta[Metadata]
    end
    subgraph Retrieval
        Q[Query]
    end
    K --> Q
    M --> Q
    D --> K
    D --> M
    C --> M
    Meta --> Q
```

## 1. Knowledge
Shared, database-wide context such as product docs, PDFs, and Slack exports.

## 2. Memories
Per-collection/user context such as preferences, conversation history, and inferred traits. The `infer` flag lets HydraDB derive structured preferences from raw text.

## 3. Query
A single endpoint that runs metadata filtering, vector search, BM25 keyword search, and graph traversal in one call.

## 4. Databases & Collections
A `database` is an isolated workspace. A `collection` is a logical partition inside it, typically a user, team, or customer.

## 5. Metadata
Deterministic scoping through schema-aligned `metadata` and free-form `additional_metadata`.
