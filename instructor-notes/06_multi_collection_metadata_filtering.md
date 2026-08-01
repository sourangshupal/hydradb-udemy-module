# Instructor Notes: 06 — Multi-Collection RAG & Metadata Filtering

## Overview

- **Notebook:** `06_multi_collection_metadata_filtering.ipynb`
- **Video topic:** Build strictly isolated customer databases, scope retrieval with metadata filters, and use collections for per-user isolation inside a shared database.
- **Teaching time:** 20–25 minutes
- **Type:** hands-on
- **Prerequisites:** Students should have completed Notebooks 01–05 and understand the HydraDB query pipeline (`client.query`, `type`, `query_by`, `metadata_filters`). They should also be comfortable with environment variables and basic Python dictionaries.
- **Course connection:** This is the first notebook that treats HydraDB as a multi-tenant system. Up to now the course used a single demo database; here we split customer data into separate databases and use metadata for department-level scoping. It bridges the conceptual primitives (databases, collections, metadata) with a production security pattern. It then introduces collections as a B2C isolation primitive inside a shared database.

### Learning objectives

By the end of this session students should be able to:

1. Explain the difference between **database-level isolation** and **metadata-level scoping** and when to use each.
2. Choose between **one-database-per-customer (B2B)** and **one-database-many-collections (B2C)** isolation.
3. Create a HydraDB database with a `database_metadata_schema` and ingest knowledge with matching metadata.
4. Run a query with `metadata_filters` to deterministically restrict results to a department or project.
5. Verify tenant isolation by proving that data ingested into one database is invisible from another.
6. Verify collection isolation by proving that data ingested into one collection is invisible from another collection in the same database.
7. Apply the B2B security rule: **one database per customer, metadata for departments, never rely on a query-time flag alone for isolation**.
8. Recognize that every filterable metadata key must be declared in `database_metadata_schema` before ingestion.

---

## Conceptual narrative

### The “why”

Most production RAG failures are not retrieval-quality failures; they are **boundaries failures**. A support agent sees another company’s contracts, a sales rep pulls engineering-only architecture notes, or a user prompt-injects the system into ignoring its scoping rules. Students have already seen how HydraDB retrieves high-quality context. Now the question is: how do we make sure the *right* user sees the *right* context?

Use the analogy of an office building. A **database** is the whole building; swiping the wrong badge should not even get you through the front door. A **collection** is a floor; it separates large groups inside the building. **Metadata filters** are the signs on individual filing cabinets; they help you find the right drawer once you are already on the correct floor. You would never secure a filing cabinet by hoping everyone reads the sign; you lock the building and the floor first. HydraDB applies the same layering: database isolation is the lock, metadata filters are the filing-cabinet labels, and both are enforced server-side.

This notebook demonstrates two patterns:
- **B2B:** `customer_a` and `customer_b` each get their own database, and documents are tagged with a `department` metadata field so queries can be scoped to engineering, sales, legal, etc.
- **B2C:** Multiple users (`user_alice`, `user_bob`, `user_carol`) share a single database but live in separate collections. The same `department` metadata field scopes content inside each collection.

The goal is to make isolation verifiable, not assumed.

### Key definitions

- **Tenant:** A customer or organization whose data must be isolated from everyone else. In this notebook, `customer_a` and `customer_b` are tenants.
- **Database isolation:** A HydraDB database is an independent workspace. Querying `customer_b` can never return chunks indexed inside `customer_a`, because the database parameter is enforced by the server.
- **Collection isolation:** A HydraDB collection is a logical namespace inside a database. Querying `user_bob` will not return chunks indexed inside `user_alice`, even within the same database.
- **Metadata schema (`database_metadata_schema`):** A declaration of which metadata fields exist for a database and how they behave. Here we define `department` as a `VARCHAR` with `enable_match=True` so it can be used for exact filtering.
- **Metadata filters (`metadata_filters`):** Deterministic key-value constraints passed at query time (e.g. `{"department": "engineering"}`) that restrict which chunks are eligible for vector and keyword search.
- **B2B tenancy pattern:** One database per customer; collections or metadata represent departments, teams, or projects inside that customer.
- **B2C tenancy pattern:** One database for the whole organization; collections represent individual users, and metadata represents topics or permissions within a user’s data.
- **Query-time flag:** Any client-side value (for example, a string in the prompt like "only use customer_a docs") that tries to enforce scoping without server-side validation. This is not a security boundary.

### Relevant HydraDB docs

The notebook links to [Multi-tenant support](https://docs.hydradb.com/essentials/multi-tenant-support) for the official explanation of how HydraDB models tenants via databases and collections. Mention this early so students know where to look for deeper reference material.

---

## Mermaid workflow diagrams

### B2B vs B2C architecture

The notebook renders this diagram first to set up the two patterns students will implement.

```mermaid
graph TB
    subgraph B2B["B2B: one database per customer"]
        direction TB
        custA[Customer A Database] --> deptA1[department: engineering]
        custA --> deptA2[department: billing]
        custB[Customer B Database] --> deptB1[department: engineering]
        custB --> deptB2[department: billing]
    end

    subgraph B2C["B2C: one database, multiple user collections"]
        direction TB
        app[Shared App Database] --> alice[user_alice collection]
        app --> bob[user_bob collection]
        app --> carol[user_carol collection]
    end
```

### High-level architecture

```mermaid
flowchart TB
    subgraph HydraDB_Cloud [HydraDB Cloud]
        subgraph DB_A [customer_a database]
            A_K[Knowledge: product docs]
            A_M[Metadata: department=engineering]
            A_C[user_alice / user_bob / user_carol collections]
        end
        subgraph DB_B [customer_b database]
            B_K[Knowledge: empty / other docs]
            B_M[Metadata: department=...]
        end
    end

    Instructor[Instructor notebook] -->|create| DB_A
    Instructor -->|create| DB_B
    Instructor -->|ingest + metadata| A_K
    Instructor -->|ingest per-user collections| A_C
    A_K --> A_M

    Student_Query_A[Query customer_a with metadata_filters] -->|scoped to engineering| A_K
    Student_Query_B[Query customer_b for Acme Cloud] -->|zero results| B_K
    Student_Query_C[Query user_bob with Alice's filter] -->|zero results| A_C
```

### Step-by-step data flow

```mermaid
flowchart LR
    A[Create customer_a with metadata schema] --> B[Create customer_b with same schema]
    B --> C[Ingest product_docs into customer_a with department=engineering]
    C --> C2[Create user_alice, user_bob, user_carol inside customer_a]
    C2 --> D{Is data visible across tenants?}
    D -->|Query customer_b for Acme Cloud| E[Zero chunks returned]
    D -->|Query user_bob with Alice's filter| E2[Zero chunks returned]
    D -->|Query customer_a for billing| F[Chunks returned]
    F --> G[Add metadata_filters department=engineering]
    G --> H[Smaller, deterministic result set]
    E --> I[Isolation proven]
    E2 --> I
    H --> I
```

### Decision tree: when to use database vs collection vs metadata vs prompt

```mermaid
flowchart TD
    A[Need to scope retrieval] --> B{Is it a separate customer/organization?}
    B -->|Yes| C[Create a separate database]
    B -->|No| D{Is it per-user data in a consumer app?}
    D -->|Yes| G[Use collections inside one organization database]
    D -->|No| D2{Is it a team, department, or project within the same customer?}
    D2 -->|Yes| E[Use metadata_filters on a shared database]
    D2 -->|No| H[Use metadata and type filters; never rely on prompt text alone]
    C --> I[Server-side isolation guaranteed]
    E --> I
    G --> I
    H --> J[High risk of leakage or over-retrieval]
```

---

## Code walkthrough

### Setup / imports

```python
import os
import sys
from pathlib import Path

project_root = Path.cwd()
if project_root.name == "notebooks":
    project_root = project_root.parent
sys.path.insert(0, str(project_root))

from dotenv import load_dotenv
load_dotenv(override=True)

required = {"HYDRA_DB_API_KEY", "OPENAI_API_KEY"}
missing = required - set(os.environ)
if missing:
    raise ValueError(f"Missing environment variables: {missing}. Copy .env.example to .env and fill it in.")

from hydra_db import HydraDB
from openai import OpenAI

from src.notebook_utils import (
    mermaid,
    print_title,
    print_section,
    print_info,
    print_success,
    print_warning,
    print_table,
    print_json,
    print_query_result_summary,
    print_side_by_side,
)

client = HydraDB(token=os.environ["HYDRA_DB_API_KEY"])
openai_client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
print_success("Clients ready and notebook utilities imported.")
```

**Talking points:**
- Emphasize that the API key is read from the environment, not pasted into the notebook. This is a security habit we want students to carry into production.
- Mention that `OPENAI_API_KEY` is imported here for consistency with earlier notebooks, even though this notebook does not call OpenAI directly.
- The rich printing helpers (`print_section`, `print_success`, `print_query_result_summary`, etc.) make the notebook output easier to read during live teaching. They are not required by HydraDB itself.

**Anticipated student question:** *Why do we need to add `src/` to `sys.path`?*  
**Answer:** So the notebook can import course helpers such as `create_and_wait_for_database` and `notebook_utils` without installing the project as a package. In a real application you would install the helpers or import them from a proper package.

### Core operation 1: create isolated customer databases

```python
from src.hydradb_helpers import create_and_wait_for_database

print_section("Creating B2B customer databases")

for db in ["customer_a", "customer_b"]:
    create_and_wait_for_database(
        client,
        database=db,
        database_metadata_schema=[
            {"name": "department", "data_type": "VARCHAR", "enable_match": True}
        ],
    )
    print_success(f"Database '{db}' is ready.")

print_info("Each customer database has its own scheduler, graph, and vector stores.")
```

**Talking points:**
- The `database_metadata_schema` is created once per database. It tells HydraDB that every document in this database may carry a `department` field and that we want to filter on exact matches.
- We are using the exact names `customer_a` and `customer_b` from the notebook. These names are arbitrary, but the isolation they produce is real: the server treats them as separate namespaces.
- The helper polls `client.databases.status` until the vector store, graph store, and scheduler are all ready. Explain that this is the same ingestion-loop pattern students have seen before: create → poll → ingest → poll → query.

**Anticipated student question:** *What happens if `customer_a` already exists from a previous run?*  
**Answer:** The helper catches `ConflictError` and treats the existing database as idempotent, so re-running the cell is safe. This is a useful pattern for notebooks and CI jobs.

### Core operation 2: ingest isolated content with metadata

```python
from src.hydradb_helpers import ingest_directory

print_section("Ingesting product docs into customer_a")

ingest_directory(
    client,
    database="customer_a",
    path=project_root / "data" / "knowledge" / "product_docs",
    type_="knowledge",
    metadata_fn=lambda p: {"metadata": {"department": "engineering"}},
)
print_success("Ingested into customer_a only.")
```

**Talking points:**
- `ingest_directory` is a convenience wrapper that opens every file in `data/knowledge/product_docs`, assigns content types (PDF, markdown, text), and passes them to `client.context.ingest`.
- The `metadata_fn` is the key line. It tags every file with `{"metadata": {"department": "engineering"}}`. If the schema did not declare `department` with `enable_match=True`, this filter could not be used deterministically at query time.
- Stress that ingestion only targets `customer_a`. Nothing is written to `customer_b` in this cell.

**Anticipated student question:** *Can I tag different files with different departments in the same ingestion call?*  
**Answer:** Yes. The `metadata_fn` receives each file path, so you can return different metadata per file. In this notebook we tag the whole directory as engineering for simplicity, but production code often uses the file path or folder name to decide the department.

### Core operation 3: prove strict isolation across databases

```python
print_section("Isolation proof #1: cross-database query")

result_b = client.query(
    database="customer_b",
    query="Acme Cloud",
    type="knowledge",
    query_by="hybrid",
)
print_query_result_summary(result_b, title="Query customer_b for 'Acme Cloud'")
print_warning("Expected: 0 chunks. customer_b should not see customer_a's data.")
```

**Talking points:**
- This is the “smoke test” for multi-tenancy. We deliberately query `customer_b` for a term that exists in documents we uploaded only to `customer_a`.
- The expected result is `0` chunks. If any number greater than zero appears, it means the isolation assumption is broken and the student should stop and investigate.
- This is not a prompt-level instruction like “only return customer_b docs”; the `database="customer_b"` parameter is enforced server-side.

**Anticipated student question:** *What if a student accidentally queries `customer_a` here instead of `customer_b`?*  
**Answer:** They would see results and think the test passed, but they would not have proven isolation. Instructors should ask students to read the `database=` argument aloud before running the cell.

### Core operation 4: use metadata filters for deterministic scoping

```python
print_section("Metadata filter: department = engineering")

result_a = client.query(
    database="customer_a",
    query="billing",
    type="knowledge",
    query_by="hybrid",
    metadata_filters={"department": "engineering"},
)
print_query_result_summary(result_a, title="Query customer_a with department filter")
print_info("Even though the query term is 'billing', the filter restricts results to the engineering department.")
```

**Talking points:**
- Metadata filters run *before* vector search and BM25 keyword search, so they shrink the candidate pool deterministically. This is different from asking the LLM to ignore irrelevant context.
- In this notebook the query term is “billing” but the filter is `department=engineering`. Students may get zero results depending on the data, and that is fine: the lesson is that the filter is respected.
- Remind students that the same query pipeline from earlier notebooks still applies: metadata filter → vector search + BM25 → graph traversal → ranking → chunks + graph_context.

**Anticipated student question:** *What is the difference between `metadata` at ingest time and `metadata_filters` at query time?*  
**Answer:** `metadata` attaches labels to chunks. `metadata_filters` uses those labels to restrict which chunks are eligible for retrieval. The values must match exactly for deterministic filtering.

### Core operation 5: create per-user collections for B2C isolation

```python
print_section("Creating per-user collections inside customer_a")

for user, department in [
    ("user_alice", "engineering"),
    ("user_bob", "sales"),
]:
    ingest_directory(
        client,
        database="customer_a",
        collection=user,
        path=project_root / "data" / "knowledge" / "product_docs",
        type_="knowledge",
        metadata_fn=lambda p, dept=department: {
            "metadata": {"department": dept}
        },
    )
    print_success(f"Ingested into collection '{user}' (department={department}).")

print_info("Collections isolate Alice's and Bob's chunks inside the same database.")
```

**Talking points:**
- Collections add a second isolation layer. Inside `customer_a` we create `user_alice` and `user_bob` as separate namespaces.
- The same `ingest_directory` helper accepts a `collection=` argument. If omitted, HydraDB uses the database-level default collection.
- We reuse `customer_a` as the shared B2C database so the example stays focused on collections without creating another database. In a real app the B2B and B2C patterns might live in separate databases.

**Anticipated student question:** *Can I create collections without creating a database first?*  
**Answer:** No. Collections live inside a database, so the database must exist first (and its metadata schema must be declared there).

### Core operation 6: ingest per-document metadata

```python
print_section("Ingesting with per-document metadata into user_carol")


def carol_metadata(file_path: Path) -> dict:
    mapping = {
        "acme_cloud_overview": {"department": "engineering"},
        "api_reference": {"department": "engineering"},
        "billing_and_payments": {"department": "sales"},
        "security_compliance": {"department": "security"},
    }
    return {"metadata": mapping.get(file_path.stem, {})}


ingest_directory(
    client,
    database="customer_a",
    collection="user_carol",
    path=project_root / "data" / "knowledge" / "product_docs",
    type_="knowledge",
    metadata_fn=carol_metadata,
)
print_success("Ingested into user_carol with per-document metadata.")

print_table(
    title="Per-document metadata for user_carol",
    columns=["Document", "Department"],
    rows=[
        ["acme_cloud_overview", "engineering"],
        ["api_reference", "engineering"],
        ["billing_and_payments", "sales"],
        ["security_compliance", "security"],
    ],
)
```

**Talking points:**
- This is the notebook’s most detailed metadata example. Each file in the same ingestion batch gets a different `department` value based on its filename stem.
- The `print_table` helper renders the mapping so students can see exactly which document received which label before running any queries.
- Note that `security` is used here even though it was not declared as a department value in the schema declaration. That is fine: the schema only declares the *key* `department`; the *values* are whatever you ingest.

**Anticipated student question:** *What if a file is not in the mapping?*  
**Answer:** `mapping.get(file_path.stem, {})` returns an empty metadata dict, so the chunk will not match any `department` filter. That is usually the safest default.

### Core operation 7: prove isolation across collections

```python
print_section("Isolation proof #2: cross-collection queries")

result_bob_eng = client.query(
    database="customer_a",
    collection="user_bob",
    query="Acme Cloud API",
    type="knowledge",
    query_by="hybrid",
    metadata_filters={"department": "engineering"},
)

result_alice_sales = client.query(
    database="customer_a",
    collection="user_alice",
    query="billing",
    type="knowledge",
    query_by="hybrid",
    metadata_filters={"department": "sales"},
)

result_bob_security = client.query(
    database="customer_a",
    collection="user_bob",
    query="security compliance",
    type="knowledge",
    query_by="hybrid",
    metadata_filters={"department": "security"},
)

print_table(
    title="Cross-collection isolation results",
    columns=["Query", "Database", "Collection", "Filter", "Chunks returned"],
    rows=[
        ["Bob's collection + Alice's filter", "customer_a", "user_bob", "department=engineering", str(len(result_bob_eng.data.chunks))],
        ["Alice's collection + Bob's filter", "customer_a", "user_alice", "department=sales", str(len(result_alice_sales.data.chunks))],
        ["Bob's collection + Carol's filter", "customer_a", "user_bob", "department=security", str(len(result_bob_security.data.chunks))],
    ],
)
print_warning("Expected: 0 chunks for all three queries if collection + metadata isolation is working.")
```

**Talking points:**
- These three queries are deliberately mismatched: each one asks a collection for content whose metadata belongs to a *different* collection.
- The expected result is `0` chunks for all three. This proves both collection isolation and metadata filtering at the same time.
- This is a good moment to re-emphasize that `collection=` is a server-side parameter, just like `database=`.

**Anticipated student question:** *If collections already isolate users, why do we still need metadata filters?*  
**Answer:** Collections separate users, but within one user’s collection we may still want to scope by department, version, or tag. Metadata filters provide that inner boundary.

### Core operation 8: run multiple metadata-filter examples

```python
print_section("Metadata filter examples on user_carol")

filters = [
    {"department": "engineering"},
    {"department": "sales"},
    {"department": "security"},
]

rows = []
for flt in filters:
    res = client.query(
        database="customer_a",
        collection="user_carol",
        query="billing",
        type="knowledge",
        query_by="hybrid",
        metadata_filters=flt,
    )
    rows.append([str(flt), str(len(res.data.chunks))])

print_table(
    title="Metadata-filtered query results",
    columns=["Metadata filter", "Chunks returned"],
    rows=rows,
)

print_info("Expected counts: department=engineering → 2, department=sales → 1, department=security → 1.")
```

**Talking points:**
- This table shows deterministic scoping in action. The same query term (`billing`) returns different chunk counts depending on the filter.
- The exact expected counts depend on how `product_docs` was chunked. Use them as a guideline, not a hard assertion, unless you have run the notebook against the current dataset.
- Mention that the same pattern generalizes to `version`, `tag`, `project_id`, or any other key declared in `database_metadata_schema`.

---

## Interactive moments

### Pause point 1

**Question:** Before running the isolation cell, ask students to predict the output of `len(result_b.data.chunks)` when querying `customer_b` for “Acme Cloud” after ingesting only into `customer_a`. Then run the cell and confirm.

**Why it works:** This forces students to commit to an expectation. The correct answer is `0`, and seeing it reinforces that database isolation is server-side and automatic.

### Pause point 2

**Question:** Before adding `metadata_filters={"department": "engineering"}`, ask students to predict what will happen if the query term is “billing” but the filtered department is “engineering”. Will results increase, decrease, or stay the same?

**Why it works:** It highlights that metadata filters are *restrictive*, not *expansive*. They cannot retrieve chunks that do not match the filter, even if the query term matches semantically.

### Pause point 3

**Question:** After seeing the B2B isolation proof, show the B2B vs B2C Mermaid diagram and ask: *If you were building a consumer app with millions of users, would you create one database per user? Why or why not?*

**Why it works:** It surfaces the operational cost of database-per-tenant and motivates collections as the right B2C primitive. The answer should be that collections keep users logically separated while sharing infrastructure.

### Pause point 4

**Question:** Before running the cross-collection isolation queries, ask students to predict the chunk count for each of the three mismatched queries (Bob’s collection + engineering filter, Alice’s collection + sales filter, Bob’s collection + security filter).

**Why it works:** It makes the collection boundary concrete. Students must reason about two layers at once: the collection namespace and the metadata filter.

### Live-coding prompt 1

**Idea:** After the metadata-filter query, change the filter to `{"department": "sales"}` and run the cell. Ask students to explain why the result set changes (or is empty), then restore `engineering`.

**Extension:** Show how to tag one file as `sales` by modifying the `metadata_fn` based on the file path, re-ingesting, and then querying with `metadata_filters={"department": "sales"}`.

### Live-coding prompt 2

**Idea:** Add a new `version` field to the `database_metadata_schema`, re-ingest a document with `{"metadata": {"department": "engineering", "version": "2.0"}}`, and query with both `metadata_filters={"department": "engineering", "version": "2.0"}`.

**Why it works:** It demonstrates that multiple metadata keys can be combined and that each key must be declared in the schema.

### Discussion question 1

**Question:** Why is database isolation not enough for department-level scoping? Why do we still need metadata filters?

**Answer to guide toward:** A database isolates tenants, but within one tenant we still need to restrict which documents are eligible for a given query. Metadata filters provide that inner boundary without spinning up a new database for every department.

### Discussion question 2

**Question:** A teammate suggests using a system prompt like “Only use documents from the engineering department” instead of `metadata_filters`. What could go wrong?

**Answer to guide toward:** LLMs do not enforce hard boundaries; they can be jailbroken, hallucinate scope, or retrieve leaked context that should have been filtered at the database layer. Security belongs in infrastructure, not in prompt text.

### Discussion question 3

**Question:** When would you use collections instead of separate databases?

**Answer to guide toward:** Collections are for logical grouping inside a single tenant or app (e.g. users in a consumer app). Databases are for hard isolation between customers or organizations. The choice is a trade-off between isolation strength and operational overhead.

---

## Common pitfalls & misconceptions

1. **Believing a query-time prompt can enforce isolation** — Some students assume a system instruction like “only use customer_a data” is sufficient. Catch this by asking what happens if the prompt is adversarial or the LLM misinterprets it. Correct by showing that `database=`, `collection=`, and `metadata_filters=` are server-side parameters evaluated before retrieval.

2. **Forgetting to declare the metadata schema before ingesting** — If `database_metadata_schema` does not include `department` with `enable_match=True`, the query may silently ignore `metadata_filters`. Catch this by checking the schema with `client.databases.status(database="customer_a")` and confirming `database_metadata_schema` is present.

3. **Assuming metadata filters are semantic** — Students sometimes think `metadata_filters={"department": "engineering"}` will also match “software engineering” or related terms. Catch this by changing the filter value to a near-miss (e.g. `"engineering_team"`) and showing zero results. Metadata filtering is exact-value matching, not semantic similarity.

4. **Forgetting that collections are not declared up-front** — Unlike metadata schema keys, collections are created implicitly on first ingest. Students may look for a `create_collection` call. Explain that passing `collection="user_alice"` to `ingest_directory` (or `client.context.ingest`) creates it automatically.

5. **Mixing B2B and B2C patterns without clear ownership** — A team might create one database per customer but then store multiple customers’ users inside the same collection. Catch this by drawing the diagram: database = building, collection = floor, metadata = filing cabinet. Never put two customers on the same floor.

6. **Declaring schema keys but not ingesting matching metadata** — If `database_metadata_schema` declares `version` but no chunk ever carries `{"metadata": {"version": ...}}`, queries with `metadata_filters={"version": "2.0"}` will naturally return zero results. Remind students that schema declaration and metadata tagging are both required.

---

## Wrap-up & next steps

- **What we built:** We created two isolated HydraDB databases (`customer_a` and `customer_b`), ingested product documentation with a `department` metadata field, proved cross-database isolation by querying the empty tenant, and then used `metadata_filters` to deterministically scope retrieval inside a single tenant. We then added per-user collections inside `customer_a`, ingested per-document metadata, and proved cross-collection isolation with mismatched queries. The pattern generalizes to any B2B product where each customer needs its own database and to any B2C product where users can share a database but must stay in separate collections.
- **Key takeaway:** Multi-tenant RAG security is layered. Database isolation is the outer lock, collections are the floor, metadata filters are the filing cabinet, and prompt text is never a substitute for any of them.
- **Next notebook:** [`07_langchain_langgraph_integration.md`](07_langchain_langgraph_integration.md) — we will wrap HydraDB queries in `src/hydradb_retriever.HydraDBRetriever` and use the results inside LangChain and LangGraph pipelines.
