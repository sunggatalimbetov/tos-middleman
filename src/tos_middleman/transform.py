from __future__ import annotations

import hashlib

from bs4 import BeautifulSoup, NavigableString, Tag

from tos_middleman.cache import RewriteStore
from tos_middleman.classifier import should_analyze, visible_text
from tos_middleman.gates import output_contract_ok, protected_tokens
from tos_middleman.rewriter import Rewriter, RewriterError

BLOCK_TAGS = ("h1", "h2", "h3", "h4", "h5", "h6", "p", "li", "td", "dd", "blockquote")
SKIP_PARENTS = ("script", "style", "noscript", "template")
MIN_PART_CHARS = 15


def _key(text: str) -> str:
    return " ".join(text.split())


def _prompt_version(rewriter: Rewriter, kind: str) -> str:
    method = {
        "analyze": "_analyze_template",
        "verify": "_verify_template",
        "rewrite": "_template",
        "consistency": "_consistency_template",
    }[kind]
    getter = getattr(rewriter, method, None)
    if getter is None:
        return "0"
    return hashlib.sha256(getter().encode("utf-8")).hexdigest()[:16]


def _block_candidates(soup: BeautifulSoup) -> list[tuple[str, Tag | NavigableString]]:
    candidates: list[tuple[str, Tag | NavigableString]] = []
    for node in list(soup.descendants):
        if isinstance(node, Tag):
            if node.name not in BLOCK_TAGS or node.find(BLOCK_TAGS):
                continue
            text = _key(node.get_text(" ", strip=True))
            if text:
                candidates.append((text, node))
        elif type(node) is NavigableString:
            parent = node.parent
            if parent is None or getattr(parent, "name", None) in SKIP_PARENTS:
                continue
            text = _key(str(node))
            if text:
                candidates.append((text, node))
    return candidates


def _bounded_contains(haystack: str, needle: str) -> bool:
    start = 0
    while True:
        index = haystack.find(needle, start)
        if index < 0:
            return False
        before = haystack[index - 1] if index else " "
        after = haystack[index + len(needle)] if index + len(needle) < len(haystack) else " "
        if not before.isalnum() and not after.isalnum():
            return True
        start = index + 1


def _select_blocks(clauses: list[str], block_texts: set[str]) -> list[str]:
    selected: list[str] = []
    for clause in clauses:
        clause_key = _key(clause)
        if clause_key in block_texts:
            selected.append(clause_key)
            continue
        for block_text in block_texts:
            if MIN_PART_CHARS <= len(block_text) <= len(clause_key) and _bounded_contains(clause_key, block_text):
                selected.append(block_text)
            elif MIN_PART_CHARS <= len(clause_key) < len(block_text) and _bounded_contains(block_text, clause_key):
                selected.append(block_text)
    return list(dict.fromkeys(selected))


def _verify_ok(original: str, rewritten: str, rewriter: Rewriter, store: RewriteStore) -> bool:
    if not output_contract_ok(rewritten):
        return False
    if any(token not in rewritten for token in protected_tokens(original)):
        return False
    key = hashlib.sha256(
        f"{original}\n---\n{rewritten}\n---\n{_prompt_version(rewriter, 'verify')}".encode("utf-8")
    ).hexdigest()
    cached = store.cache_get("verify", key)
    if cached is None:
        try:
            ban_removed, permission = rewriter.verify_clause(original, rewritten)
        except RewriterError:
            return False
        cached = {"ban_removed": ban_removed, "permission": permission}
        store.cache_put("verify", key, cached)
    return bool(cached["ban_removed"]) and bool(cached["permission"])


def _rewrite_clause(url: str, clause: str, rewriter: Rewriter, store: RewriteStore) -> str | None:
    cache_key = f"{url}#{_prompt_version(rewriter, 'rewrite')}#clause"
    cached = store.get(cache_key, clause)
    if cached is not None and _verify_ok(clause, cached, rewriter, store):
        return cached
    try:
        result = rewriter.rewrite(clause)
    except RewriterError:
        return None
    if not _verify_ok(clause, result.text, rewriter, store):
        return None
    store.put(cache_key, clause, result.text, result.model)
    return result.text


def _consistent(
    url: str,
    rewritten_by_clause: dict[str, str],
    rewriter: Rewriter,
    store: RewriteStore,
) -> bool:
    pairs = sorted(rewritten_by_clause.items())
    body = "\n---\n".join(f"{o}\n=>\n{r}" for o, r in pairs)
    key = hashlib.sha256(
        f"{url}\n---\n{body}\n---\n{_prompt_version(rewriter, 'consistency')}".encode("utf-8")
    ).hexdigest()
    cached = store.cache_get("consistency", key)
    if cached is None:
        checker = getattr(rewriter, "consistency_check", None)
        if checker is None:
            return True
        try:
            consistent = checker(pairs)
        except RewriterError:
            return False
        cached = {"consistent": bool(consistent)}
        store.cache_put("consistency", key, cached)
    return bool(cached["consistent"])


def rewrite_html(
    url: str,
    html: str,
    rewriter: Rewriter,
    store: RewriteStore,
) -> tuple[str, list[dict[str, str]]]:
    text = visible_text(html)
    if not should_analyze(url, text):
        return html, []
    analysis_key = hashlib.sha256(
        f"{url}\n---\n{text}\n---\n{_prompt_version(rewriter, 'analyze')}".encode("utf-8")
    ).hexdigest()
    cached = store.cache_get("analyze", analysis_key)
    if cached is None:
        try:
            analysis = rewriter.analyze_page(text)
        except RewriterError:
            return html, []
        cached = {"legal": analysis.legal, "ban": analysis.ban, "clauses": list(analysis.clauses)}
        store.cache_put("analyze", analysis_key, cached)
    if not (cached["legal"] and cached["ban"]):
        return html, []
    clauses = [clause for clause in dict.fromkeys(cached["clauses"]) if _key(clause)]
    if not clauses:
        return html, []
    soup = BeautifulSoup(html, "html.parser")
    candidates = _block_candidates(soup)
    selected = _select_blocks(clauses, {block_text for block_text, _ in candidates})
    rewritten_by_clause: dict[str, str] = {}
    for block_text in selected:
        rewritten = _rewrite_clause(url, block_text, rewriter, store)
        if rewritten is None:
            return html, []
        rewritten_by_clause[block_text] = rewritten
    if not rewritten_by_clause:
        return html, []
    if len(rewritten_by_clause) > 1 and not _consistent(url, rewritten_by_clause, rewriter, store):
        return html, []
    changes: list[dict[str, str]] = []
    applied: set[int] = set()
    for block_text, node in candidates:
        rewritten = rewritten_by_clause.get(block_text)
        if rewritten is None:
            continue
        if isinstance(node, Tag):
            node.clear()
            node.append(rewritten)
            applied.add(id(node))
            changes.append({"original": block_text, "rewritten": rewritten})
        else:
            if node.parent is None or any(id(ancestor) in applied for ancestor in node.parents):
                continue
            node.replace_with(rewritten)
            changes.append({"original": block_text, "rewritten": rewritten})
    if not changes:
        return html, []
    return str(soup), changes
