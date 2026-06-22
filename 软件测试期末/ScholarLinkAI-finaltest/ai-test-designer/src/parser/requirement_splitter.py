from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List


def split_requirements_from_text(text: str) -> List[Dict[str, Any]]:
    """
    Split a text blob into requirement chunks by headings like R-XXX.
    Returns list of {"source": "...", "content": "..."}.
    """
    normalized = text.replace("\r\n", "\n")
    pattern = re.compile(r"(?m)^#{0,3}\s*(R-[A-Z0-9-]+)\b")
    matches = list(pattern.finditer(normalized))
    if not matches:
        stripped = normalized.strip()
        if not stripped:
            return []
        total_lines = len(normalized.split("\n"))
        return [{"source": "inline", "content": stripped, "line_range": [1, total_lines]}]

    chunks: List[Dict[str, Any]] = []
    for idx, match in enumerate(matches):
        start = match.start()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(normalized)
        content = normalized[start:end].strip()
        if content:
            start_line = normalized[:start].count("\n") + 1
            end_line = normalized[:end].count("\n") + 1
            chunks.append({"source": match.group(1), "content": content, "line_range": [start_line, end_line]})
    return chunks


def collect_requirement_chunks(req_file: str | None = None, req_dir: str | None = None) -> List[Dict[str, Any]]:
    chunks: List[Dict[str, Any]] = []
    if req_file:
        path = Path(req_file)
        text = path.read_text(encoding="utf-8")
        for item in split_requirements_from_text(text):
            chunks.append(
                {
                    "source": str(path),
                    "content": item["content"],
                    "line_range": item.get("line_range", [1, 1]),
                }
            )

    if req_dir:
        base = Path(req_dir)
        for path in sorted(base.rglob("*")):
            if not path.is_file():
                continue
            if path.suffix.lower() not in {".md", ".txt"}:
                continue
            text = path.read_text(encoding="utf-8")
            for item in split_requirements_from_text(text):
                chunks.append(
                    {
                        "source": str(path),
                        "content": item["content"],
                        "line_range": item.get("line_range", [1, 1]),
                    }
                )
    return chunks

