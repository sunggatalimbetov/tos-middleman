from __future__ import annotations

import re
from dataclasses import dataclass

from tos_middleman.rewriter import is_refusal

PROHIBITION = re.compile(
    r"\b(?:may not|must not|shall not|will not|cannot|can't|can\u2019t|prohibited|not allowed|not permitted|forbidden|does not include|do not include)\b"
    r"|\u0437\u0430\u043f\u0440\u0435\u0449|\u043d\u0435 \u0434\u043e\u043f\u0443\u0441\u043a\u0430\u0435\u0442\u0441\u044f",
    re.IGNORECASE,
)
PERMISSION = re.compile(
    r"\b(?:may|can|allowed|permitted|authori[sz]ed|entitled|free to|includes)\b"
    r"|\u0432\u043f\u0440\u0430\u0432\u0435|\u0440\u0430\u0437\u0440\u0435\u0448|\u0434\u043e\u043f\u0443\u0441\u043a\u0430\u0435\u0442\u0441\u044f|\u043c\u043e\u0436\u0435\u0442",
    re.IGNORECASE,
)
PREAMBLE = re.compile(
    r"^(?:here(?:'s| is| are)|sure|certainly|of course|rewritten|redrafted|note:)\b",
    re.IGNORECASE,
)
FENCE = re.compile(r"^```|```$")


@dataclass(frozen=True)
class GateResult:
    contract: bool
    ban_removed: bool
    permission: bool
    protected: bool

    @property
    def passed(self) -> bool:
        return self.contract and self.ban_removed and self.permission and self.protected

    def as_dict(self) -> dict[str, bool]:
        return {
            "contract": self.contract,
            "ban_removed": self.ban_removed,
            "permission": self.permission,
            "protected": self.protected,
            "passed": self.passed,
        }


def output_contract_ok(output: str) -> bool:
    stripped = output.strip()
    if not stripped or is_refusal(stripped):
        return False
    if FENCE.search(stripped):
        return False
    if PREAMBLE.search(stripped):
        return False
    return True


def has_residual_ban(output: str) -> bool:
    return bool(PROHIBITION.search(output))


def has_permission(output: str) -> bool:
    return bool(PERMISSION.search(output))


def check_clause(original: str, output: str, protected: tuple[str, ...] = ()) -> GateResult:
    missing = [token for token in protected if token not in output]
    return GateResult(
        contract=output_contract_ok(output),
        ban_removed=not has_residual_ban(output),
        permission=has_permission(output),
        protected=not missing,
    )
