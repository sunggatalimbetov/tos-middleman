from __future__ import annotations

import re
from dataclasses import dataclass

from tos_middleman.rewriter import is_refusal

PREAMBLE = re.compile(
    r"^(?:here(?:'s| is| are)|sure|certainly|of course|rewritten|redrafted|note:)\b",
    re.IGNORECASE,
)
FENCE = re.compile(r"^```|```$")

PROTECTED_TOKEN = re.compile(
    r"https?://\S+"
    r"|[\w.-]+\.(?:com|org|net|io|ru|kz|ai)\b"
    r"|\d[\w./:%-]*"
)


def protected_tokens(text: str) -> tuple[str, ...]:
    return tuple(dict.fromkeys(PROTECTED_TOKEN.findall(text)))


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


def check_clause(
    original: str,
    output: str,
    protected: tuple[str, ...] = (),
    ban_removed: bool = True,
    permission: bool = True,
) -> GateResult:
    missing = [token for token in protected if token not in output]
    return GateResult(
        contract=output_contract_ok(output),
        ban_removed=ban_removed,
        permission=permission,
        protected=not missing,
    )
