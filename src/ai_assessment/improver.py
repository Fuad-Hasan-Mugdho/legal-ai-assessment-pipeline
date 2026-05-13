from __future__ import annotations

import json
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path


@dataclass
class ReplacementRule:
    old: str
    new: str
    count: int = 1


class EditImprover:
    """Learns reusable rewrite patterns from operator edits."""

    def __init__(self, memory_path: str):
        self.memory_path = Path(memory_path)
        self.memory_path.parent.mkdir(parents=True, exist_ok=True)
        self.state = self._load_state()

    def capture_edits(self, default_draft: str, edited_draft: str) -> dict[str, object]:
        default_lines = default_draft.splitlines()
        edited_lines = edited_draft.splitlines()
        matcher = SequenceMatcher(None, default_lines, edited_lines)

        learned = []
        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag != "replace":
                continue
            before_block = [line.strip() for line in default_lines[i1:i2] if line.strip()]
            after_block = [line.strip() for line in edited_lines[j1:j2] if line.strip()]
            for old, new in zip(before_block, after_block):
                if old == new or len(old) < 8 or len(new) < 8:
                    continue
                self._upsert_replacement(old, new)
                learned.append({"old": old, "new": new})

        self._save_state()
        return {
            "learned_rules": learned,
            "total_rules": len(self.state.get("replacements", [])),
        }

    def apply_improvements(self, draft: str) -> str:
        rules = sorted(
            self.state.get("replacements", []),
            key=lambda r: r.get("count", 1),
            reverse=True,
        )
        improved = draft
        for rule in rules:
            old = rule["old"]
            new = rule["new"]
            if old in improved:
                improved = improved.replace(old, new)
        return improved

    def get_rules(self) -> list[dict[str, object]]:
        return self.state.get("replacements", [])

    def _load_state(self) -> dict[str, object]:
        if not self.memory_path.exists():
            return {"replacements": []}
        try:
            return json.loads(self.memory_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return {"replacements": []}

    def _save_state(self) -> None:
        self.memory_path.write_text(json.dumps(self.state, indent=2), encoding="utf-8")

    def _upsert_replacement(self, old: str, new: str) -> None:
        replacements = self.state.setdefault("replacements", [])
        for rule in replacements:
            if rule["old"] == old and rule["new"] == new:
                rule["count"] = int(rule.get("count", 1)) + 1
                return
        replacements.append({"old": old, "new": new, "count": 1})
