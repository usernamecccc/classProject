from __future__ import annotations

import csv
import io
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from parser.requirement_splitter import split_requirements_from_text


def build_input_package(
    source_type: str,
    content: str,
    source_name: str,
    uploaded_by: str = "user",
) -> Dict[str, Any]:
    normalized_type = source_type.strip().lower()
    if normalized_type not in {"csv", "text", "manual"}:
        raise ValueError("source_type must be one of csv|text|manual")
    if not content.strip():
        raise ValueError("input content is empty")

    batch_id = datetime.now(timezone.utc).astimezone().isoformat()
    if normalized_type == "csv":
        items = _build_csv_items(content, source_name=source_name, uploaded_by=uploaded_by)
    else:
        items = _build_text_items(
            content=content,
            source_name=source_name,
            raw_format="markdown" if source_name.lower().endswith(".md") else "plain",
            uploaded_by=uploaded_by,
        )
    return {
        "batch_id": batch_id,
        "source_type": normalized_type,
        "items": items,
    }


def build_input_package_from_file(path: str, uploaded_by: str = "user") -> Dict[str, Any]:
    source_path = Path(path)
    if not source_path.exists():
        raise FileNotFoundError(f"Input file not found: {path}")
    text = source_path.read_text(encoding="utf-8")
    source_type = "csv" if source_path.suffix.lower() == ".csv" else "text"
    return build_input_package(
        source_type=source_type,
        content=text,
        source_name=source_path.name,
        uploaded_by=uploaded_by,
    )


def list_package_items_as_chunks(input_package: Dict[str, Any]) -> List[Dict[str, str]]:
    chunks: List[Dict[str, str]] = []
    source_type = str(input_package.get("source_type", "unknown"))
    for item in input_package.get("items", []):
        raw_text = str(item.get("raw_text", "")).strip()
        if not raw_text:
            continue
        chunks.append(
            {
                "source": f"{source_type}:{item.get('source_name', 'inline')}#{item.get('item_id', 'item')}",
                "content": raw_text,
            }
        )
    return chunks


def _build_csv_items(content: str, source_name: str, uploaded_by: str) -> List[Dict[str, Any]]:
    rows = list(csv.DictReader(io.StringIO(content)))
    if not rows:
        raise ValueError("CSV has no data rows")

    items: List[Dict[str, Any]] = []
    for idx, row in enumerate(rows, start=1):
        raw_text = _row_to_requirement_text(row)
        if not raw_text:
            continue
        items.append(
            {
                "item_id": f"item-{idx:03d}",
                "source_name": source_name,
                "raw_text": raw_text,
                "raw_format": "csv_row",
                "line_range": [idx + 1, idx + 1],
                "metadata": _build_metadata(uploaded_by=uploaded_by),
            }
        )
    if not items:
        raise ValueError("CSV rows do not contain usable requirement text")
    return items


def _build_text_items(content: str, source_name: str, raw_format: str, uploaded_by: str) -> List[Dict[str, Any]]:
    chunks = split_requirements_from_text(content)
    if not chunks:
        raise ValueError("Text input does not contain requirement content")
    items: List[Dict[str, Any]] = []
    for idx, chunk in enumerate(chunks, start=1):
        items.append(
            {
                "item_id": f"item-{idx:03d}",
                "source_name": source_name or f"manual-{uuid.uuid4().hex[:8]}",
                "raw_text": str(chunk.get("content", "")).strip(),
                "raw_format": raw_format,
                "line_range": chunk.get("line_range", [1, 1]),
                "metadata": _build_metadata(uploaded_by=uploaded_by),
            }
        )
    return items


def _row_to_requirement_text(row: Dict[str, Any]) -> str:
    preferred = ["raw_text", "requirement", "requirement_text", "text", "content", "description"]
    for key in preferred:
        value = row.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()

    joined = []
    for key, value in row.items():
        value_text = "" if value is None else str(value).strip()
        if value_text:
            joined.append(f"{key}: {value_text}")
    return "\n".join(joined).strip()


def _build_metadata(uploaded_by: str) -> Dict[str, str]:
    return {
        "encoding": "utf-8",
        "uploaded_by": uploaded_by,
        "uploaded_at": datetime.now(timezone.utc).astimezone().isoformat(),
    }
