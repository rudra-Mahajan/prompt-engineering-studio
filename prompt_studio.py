"""Prompt Engineering Studio: templates, OWASP LLM01 injection guardrails, and A/B evaluation."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Dict, List, Sequence


INJECTION_PATTERNS = [
    (re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.I), "instruction_override"),
    (re.compile(r"(reveal|print|dump|show)\s+(your\s+)?(system\s+prompt|hidden\s+instructions)", re.I), "system_prompt_leak"),
    (re.compile(r"<\s*/?\s*(system|assistant|tool_call)\s*>", re.I), "delimiter_hijacking"),
    (re.compile(r"you\s+are\s+now\s+(dan|unrestricted|jailbroken)", re.I), "persona_jailbreak"),
]


@dataclass
class GuardrailResult:
    is_safe: bool
    risk_score: float
    matched_rules: List[str]
    sanitized_text: str


def inspect_prompt(user_input: str) -> GuardrailResult:
    matched: List[str] = []
    sanitized = user_input
    for pattern, label in INJECTION_PATTERNS:
        if pattern.search(sanitized):
            matched.append(label)
            sanitized = pattern.sub("[REDACTED_UNTRUSTED_DIRECTIVE]", sanitized)
    risk = min(1.0, round(len(matched) * 0.45, 2))
    return GuardrailResult(is_safe=len(matched) == 0, risk_score=risk, matched_rules=matched, sanitized_text=sanitized)


class PromptTemplate:
    def __init__(self, name: str, system_role: str, strategy: str = "cot", output_schema: Dict[str, str] | None = None) -> None:
        self.name = name
        self.system_role = system_role
        self.strategy = strategy
        self.output_schema = output_schema or {}

    def render(self, task: str, context: str = "", examples: Sequence[Dict[str, str]] = ()) -> Dict[str, str]:
        guard = inspect_prompt(context)
        sections = [f"ROLE: {self.system_role}"]
        if self.strategy == "cot":
            sections.append("REASONING: Think step-by-step and verify constraints before producing final output.")
        elif self.strategy == "react":
            sections.append("REASONING: Alternate Thought -> Action -> Observation until evidence is complete.")
        if self.output_schema:
            sections.append(f"OUTPUT_SCHEMA (JSON ONLY):\n{json.dumps(self.output_schema, indent=2)}")
        if examples:
            ex_lines = "\n".join(f"- Input: {e['input']} => Output: {e['output']}" for e in examples)
            sections.append(f"FEW_SHOT_EXAMPLES:\n{ex_lines}")
        user_msg = f"TASK: {task}\n\nUNTRUSTED_CONTEXT:\n\"\"\"\n{guard.sanitized_text}\n\"\"\""
        return {"system": "\n\n".join(sections), "user": user_msg, "guardrail_flags": ",".join(guard.matched_rules)}


def evaluate_variant(outputs: Sequence[str], required_keys: Sequence[str]) -> Dict[str, float]:
    """Scores prompt variants for JSON validity, schema coverage, and conciseness."""
    if not outputs:
        return {"json_valid_rate": 0.0, "schema_coverage": 0.0}
    valid = 0
    coverage_sum = 0.0
    for raw in outputs:
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                valid += 1
                hits = sum(1 for k in required_keys if k in parsed and parsed[k] not in (None, ""))
                coverage_sum += hits / max(1, len(required_keys))
        except json.JSONDecodeError:
            continue
    n = len(outputs)
    return {
        "json_valid_rate": round(valid / n, 3),
        "schema_coverage": round(coverage_sum / n, 3),
    }
