# Troubleshooting

Common problems when running the notebooks and how to fix them.

## `ModuleNotFoundError: No module named 'src'`

**Cause:** The notebook cannot find the `src/` package because the folder that contains `src/` is not on `sys.path`.

**What the notebook does:** every notebook computes the project root and inserts it:

```python
import os
import sys
from pathlib import Path

project_root = Path.cwd()
if project_root.name == "notebooks":
    project_root = project_root.parent
sys.path.insert(0, str(project_root))
```

This works whether you start Jupyter Lab from the project root or from inside `notebooks/`.

**Verify the path manually:**

```python
import sys
from pathlib import Path

project_root = Path.cwd()
if project_root.name == "notebooks":
    project_root = project_root.parent

print("Current working directory:", Path.cwd())
print("Project root:", project_root)
print("src folder exists?:", (project_root / "src").exists())
print("src in sys.path?:", str(project_root) in sys.path)
```

You should see `src folder exists?: True` and `src in sys.path?: True`.

**Hardcode the path if needed:**

Replace the dynamic logic with your absolute path:

```python
import sys
sys.path.insert(0, "/Users/sourangshupal/Downloads/Hydradb-course/hydradb-udemy-module")
```

Use the path printed by `Path.cwd()` in the cell above, not the `src/` subdirectory.

---

## `FileNotFoundError: No files matched ...`

**Cause:** The notebook is looking for data relative to the kernel's current working directory instead of the project root.

**Fix:** the notebooks use `project_root / "data" / ...` instead of `Path.cwd() / "data" / ...`. Make sure you are using the `project_root` variable set in the first cell.

To check where the notebook thinks the data is:

```python
from pathlib import Path
project_root = Path.cwd()
if project_root.name == "notebooks":
    project_root = project_root.parent
print("Looking for data at:", project_root / "data")
print("Exists?:", (project_root / "data").exists())
```

---

## Missing environment variables

**Error:** `ValueError: Missing environment variables: {'HYDRA_DB_API_KEY', 'OPENAI_API_KEY'}`

**Fix:**

1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
2. Add your keys to `.env`.
3. Restart the Jupyter kernel so `load_dotenv()` reads the new file.

---

## HydraDB operations time out or return empty results

**Cause:** databases and ingestion are asynchronous. If you run cells too quickly, the backend may not be ready.

**Fix:** use the helpers `create_and_wait_for_database` and `ingest_directory` / `ingest_and_wait`. They poll HydraDB until the operation is complete.

If you still see empty results, check processing status:

```python
status = client.context.status(database="your_db", ids=[source_id])
print(status.data.statuses[0].indexing_status)
```

---

## `TimeoutError: Indexing not completed for ids: [...]`

**Cause:** HydraDB indexes content asynchronously. The default helper timeout is 10 minutes (`300 retries × 2 seconds`). If ingestion is still running when the timeout expires, the helper raises `TimeoutError`. The documents are usually still being processed on the server side.

**Verify the actual status:**

```python
status = client.context.status(database="your_db", ids=["id_1", "id_2"])
for s in status.data.statuses:
    print(s.id, s.indexing_status)
```

**Fix:**

1. Wait a minute and re-run the cell. The documents may already be `completed`.
2. If the backend is consistently slow, pass a higher `max_retries` to `ingest_directory`:

```python
ids = ingest_directory(
    client,
    database="udemy_demo_db",
    path=project_root / "data" / "knowledge" / "product_docs",
    type_="knowledge",
    max_retries=600,  # wait up to 20 minutes
)
```

---

## Still stuck?

1. Run the connection check: `uv run python check_db_connection.py`
2. Confirm the kernel is using the project virtual environment (`uv run jupyter lab`).
3. Restart the kernel and run all cells from the top.
