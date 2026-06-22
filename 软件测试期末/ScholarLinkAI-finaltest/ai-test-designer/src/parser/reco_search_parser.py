from __future__ import annotations

from llm.client import QwenLLMClient
from parser.requirement_parser import parse_requirement
from schemas import RequirementItem


def parse_reco_search_requirement(raw_text: str, llm_client: QwenLLMClient) -> RequirementItem:
    # Backward-compatible alias used by existing imports.
    return parse_requirement(raw_text=raw_text, llm_client=llm_client)

