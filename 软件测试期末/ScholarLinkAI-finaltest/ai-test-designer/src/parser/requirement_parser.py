from __future__ import annotations

import re
import time

from llm.client import QwenLLMClient
from llm.prompts import build_requirement_prompt
from parser.validator import requirement_from_payload
from schemas import RequirementItem


def _normalize_req_id(parsed: dict) -> None:
    """确保 parsed_json 包含合法 req_id（符合 ^R-[A-Z0-9-]+$），原地修改。"""
    req_id = parsed.get("req_id")
    # 已经是合法格式，直接用
    if isinstance(req_id, str) and re.match(r"^R-[A-Z0-9-]+$", req_id.strip()):
        parsed["req_id"] = req_id.strip()
        return
    # 自动生成：从 title 派生，退而用时间戳
    title = parsed.get("title", "")
    if isinstance(title, str) and title.strip():
        words = re.sub(r"[^A-Za-z0-9]+", "-", title).strip("-").upper()
        if words and re.match(r"^[A-Z0-9-]+$", words):
            candidate = f"R-{words}"
            if len(candidate) <= 64:
                parsed["req_id"] = candidate
                return
    # 兜底：用时间戳保证唯一
    parsed["req_id"] = f"R-REQ-{int(time.time())}"


def parse_requirement(raw_text: str, llm_client: QwenLLMClient) -> RequirementItem:
    prompt = build_requirement_prompt(raw_text)
    llm_result = llm_client.chat_json(prompt)
    _normalize_req_id(llm_result.parsed_json)
    return requirement_from_payload(
        payload=llm_result.parsed_json,
        llm_raw=llm_result.raw_text,
        llm_usage=llm_result.usage,
    )

