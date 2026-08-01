"""Shared utilities for making the course notebooks interactive and readable.

Provides helpers for:
- Rendering Mermaid diagrams in Jupyter.
- Pretty-printing HydraDB responses with rich.
- Annotating notebook steps with styled panels and tables.
"""

from __future__ import annotations

import json
from typing import Any

from IPython.display import Markdown, display
from rich import box
from rich.console import Console
from rich.json import JSON as RichJSON
from rich.panel import Panel
from rich.table import Table
from rich.text import Text


console = Console()


def _to_dict(obj: Any) -> Any:
    """Best-effort convert SDK/Pydantic objects to plain dicts."""
    if isinstance(obj, dict):
        return obj
    if hasattr(obj, "model_dump"):
        dumped = obj.model_dump()
        if isinstance(dumped, dict):
            return dumped
        return obj
    if hasattr(obj, "__dict__"):
        return vars(obj)
    return obj


def mermaid(diagram: str) -> None:
    """Render a Mermaid diagram in a Jupyter notebook."""
    display(Markdown(f"```mermaid\n{diagram}\n```"))


def print_title(title: str, subtitle: str | None = None) -> None:
    """Print a large styled title."""
    text = Text(title, style="bold blue")
    if subtitle:
        text.append(f"\n{subtitle}", style="dim")
    console.print(Panel(text, expand=False))


def print_section(title: str) -> None:
    """Print a section header."""
    console.print(f"\n[bold cyan]▶ {title}[/bold cyan]\n")


def print_info(message: str) -> None:
    """Print an info panel."""
    console.print(Panel(message, title="Info", border_style="blue"))


def print_success(message: str) -> None:
    """Print a success panel."""
    console.print(Panel(message, title="Success", border_style="green"))


def print_warning(message: str) -> None:
    """Print a warning panel."""
    console.print(Panel(message, title="Note", border_style="yellow"))


def print_table(
    title: str,
    columns: list[str],
    rows: list[list[str]],
) -> None:
    """Print a rich table."""
    table = Table(title=Text(title), box=box.ROUNDED)
    for col in columns:
        table.add_column(Text(col), overflow="fold")
    for row in rows:
        table.add_row(*[Text(str(cell)) for cell in row])
    console.print(table)


def print_json(data: Any, title: str | None = None) -> None:
    """Pretty-print JSON/dict data with rich."""
    if title:
        console.print(f"[bold]{title}[/bold]")
    if hasattr(data, "model_dump"):
        payload = data.model_dump()
    elif hasattr(data, "__dict__"):
        payload = vars(data)
    else:
        payload = data
    console.print(RichJSON.from_data(payload))


def print_query_result_summary(result: Any, title: str = "Query Result Summary") -> None:
    """Print a compact summary of a HydraDB query result."""
    result_dict = _to_dict(result)
    data = result_dict.get("data", result_dict)
    chunks = data.get("chunks", []) or []
    sources = data.get("sources", []) or []
    graph_context = data.get("graph_context") or {}
    query_paths = graph_context.get("query_paths", []) if isinstance(graph_context, dict) else []

    rows = [
        ["Chunks returned", str(len(chunks))],
        ["Sources returned", str(len(sources))],
        ["Graph paths returned", str(len(query_paths))],
    ]
    print_table(title, ["Metric", "Value"], rows)


def print_side_by_side(left: str, right: str, left_title: str = "Left", right_title: str = "Right") -> None:
    """Print two blocks of text side-by-side in columns."""
    table = Table(box=box.ROUNDED)
    table.add_column(left_title, overflow="fold")
    table.add_column(right_title, overflow="fold")
    table.add_row(left, right)
    console.print(table)


def print_markdown(markdown_text: str) -> None:
    """Render markdown text in a Jupyter notebook."""
    display(Markdown(markdown_text))


def format_triplet(source: str, relation: str, target: str) -> str:
    """Format a graph triplet for display."""
    return f"[{source}] -> {relation} -> [{target}]"
