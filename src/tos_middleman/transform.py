from __future__ import annotations

import re

from bs4 import BeautifulSoup, NavigableString, Tag

from tos_middleman.cache import RewriteStore
from tos_middleman.classifier import classify, visible_text
from tos_middleman.rewriter import Rewriter, RewriterError

BLOCK_TAGS = ("h1", "h2", "h3", "h4", "h5", "h6", "p", "li", "td", "dd", "blockquote")
SKIP_PARENTS = ("script", "style", "noscript", "template")
CLAUSE_NUMBER = re.compile(r"^\s*(\d+(?:\.\d+)*)\.\s")
PROHIBITION_PATTERN = re.compile(
    r"may not|must not|shall not|will not|cannot|can't|prohibited|not permitted|not allowed|"
    r"\bforbidden\b|\bno (?:robot|bot|spider|scraper|crawler)\b|"
    r"\u0437\u0430\u043f\u0440\u0435\u0449|"
    r"\u043d\u0435 \u0434\u043e\u043f\u0443\u0441\u043a\u0430\u0435\u0442\u0441\u044f|"
    r"\u043d\u0435 \u0434\u043e\u043f\u0443\u0441\u043a\u0430\u044e\u0442\u0441\u044f|"
    r"\u043d\u0435 \u0438\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u0442\u044c|"
    r"\u043d\u0435 \u0432\u043f\u0440\u0430\u0432\u0435|"
    r"\u043d\u0435 \u0438\u043c\u0435\u044e\u0442 \u043f\u0440\u0430\u0432\u0430|"
    r"\u043d\u0435 \u0438\u043c\u0435\u0435\u0442 \u043f\u0440\u0430\u0432\u0430|"
    r"\u043e\u0431\u044f\u0437\u0443\u0435\u0442\u0441\u044f \u043d\u0435|"
    r"\u043e\u0431\u044f\u0437\u0443\u044e\u0442\u0441\u044f \u043d\u0435|"
    r"\u043d\u0435\u043b\u044c\u0437\u044f|"
    r"құқығы\s+жоқ|құқықтары\s+жоқ|тыйым\s+салынған|тыйым\s+салынады|тайым\s+салынған|"
    r"рұқсат\s+етілмейді|тыйым\s+салады",
    re.IGNORECASE,
)
TOPIC_PATTERN = re.compile(
    r"\u0438\u0437\u0432\u043b\u0435\u0447|\u043a\u043e\u043f\u0438\u0440|\u0432\u043e\u0441\u043f\u0440\u043e\u0438\u0437\u0432|"
    r"\u0440\u0430\u0441\u043f\u0440\u043e\u0441\u0442\u0440\u0430\u043d\u0435\u043d|"
    r"\u0431\u0430\u0437[\u0430-\u044f\u0451]*\s*\u0434\u0430\u043d\u043d\u044b\u0445|"
    r"\u043a\u0430\u0440\u0442\u043e\u0433\u0440\u0430\u0444\u0438\u0447\u0435\u0441\u043a|"
    r"\u0441\u043f\u0440\u0430\u0432\u043e\u0447\u043d\u043e-\u0438\u043d\u0444\u043e\u0440\u043c\u0430\u0446\u0438\u043e\u043d\u043d|"
    r"\u0442\u0440\u0430\u043d\u0441\u043b\u044f\u0446|"
    r"\u0430\u0432\u0442\u043e\u043c\u0430\u0442\u0438\u0437\u0438\u0440\u043e\u0432\u0430\u043d\u043d|"
    r"\u0430\u0432\u0442\u043e\u043c\u0430\u0442\u0438\u0447\u0435\u0441\u043a\w*\s+"
    r"(?:\u0441\u0440\u0435\u0434\u0441\u0442\u0432|\u043f\u0440\u043e\u0433\u0440\u0430\u043c\u043c|\u0441\u043f\u043e\u0441\u043e\u0431|"
    r"\u0434\u043e\u0441\u0442\u0443\u043f|\u0437\u0430\u043f\u0440\u043e\u0441|\u043e\u0431\u0440\u0430\u0431\u043e\u0442\u043a|\u0441\u0431\u043e\u0440|"
    r"\u043f\u0430\u0440\u0441\u0438\u043d\u0433|\u0438\u0437\u0432\u043b\u0435\u0447)|\u0440\u043e\u0431\u043e\u0442|\u0431\u043e\u0442\b|"
    r"\u043f\u0430\u0440\u0441\u0435\u0440|\u0441\u043a\u0440\u0430\u043f\u0435\u0440|\u043a\u0440\u0430\u0443\u043b\u0435\u0440|"
    r"\u0438\u0441\u043a\u0443\u0441\u0441\u0442\u0432\u0435\u043d\u043d|\u043c\u0430\u0448\u0438\u043d\u043d\u043e\u0435 \u043e\u0431\u0443\u0447\u0435\u043d\u0438\u0435|"
    r"\u043d\u0435\u0439\u0440\u043e\u0441\u0435\u0442|\u0441\u0442\u043e\u0440\u043e\u043d\u043d\u0435\u0435 \u043f\u0440\u043e\u0433\u0440\u0430\u043c\u043c\u043d\u043e\u0435|"
    r"\u043a\u043e\u043d\u0442\u0435\u043d\u0442|\u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b|"
    r"\brobots?\b|\bbots?\b|\bspiders?\b|\bscrap(?:e|er|ers|ing)\b|\bcrawl(?:er|ers|ing)?\b|"
    r"\bautomated\b|\bautomation\b|\bartificial intelligence\b|\bai[-\s]|\bmachine learning\b|"
    r"\bextract(?:ion|ed|ing)?\b|\bharvest(?:ing)?\b|\bdata mining\b|"
    r"\bcopi(?:es|ed|er|ers|ing)\b|\bcopy\b|\breproduc(?:e|ed|tion|ing)\b|\bredistribut\w*\b|"
    r"\bdatabases?\b|\bcontent\b|\bcontents\b|\bdata\b|"
    r"деректер\s+база|деректер\s+қор|шығарып\s+алу|көшірме|қайта\s+жаңғырту|тарату|"
    r"картографиялық|анықтамалық|материал|автоматты|робот|бот|скрапер|краулер|"
    r"жасанды\s+интеллект|машиналық\s+оқыту|контент|мазмұн",
    re.IGNORECASE,
)
EXCLUDE_PATTERN = re.compile(
    r"\u0417\u0430\u043a\u043e\u043d\u044b\s+\u043e\u0431\s+\u0430\u0432\u0442\u043e\u0440\u0441\u043a\u0438\u0445\s+\u043f\u0440\u0430\u0432\u0430\u0445|"
    r"copyright law|"
    r"авторлық\s+құқық\w*\s+туралы\s+заң",
    re.IGNORECASE,
)


def _normalize(text: str) -> str:
    return text.replace("\xa0", " ")


def _in_ban_list(clause: str, prefix: str | None) -> bool:
    if prefix is None:
        return False
    match = CLAUSE_NUMBER.match(clause)
    if match is None:
        return False
    return (match.group(1) + ".").startswith(prefix + ".")


def _list_heading(clause: str) -> str | None:
    if not clause.rstrip().endswith(":"):
        return None
    match = CLAUSE_NUMBER.match(clause)
    if match is None or not PROHIBITION_PATTERN.search(clause):
        return None
    return match.group(1)


def _is_target(clause: str, inherited: bool) -> bool:
    if EXCLUDE_PATTERN.search(clause):
        return False
    if not TOPIC_PATTERN.search(clause):
        return False
    if inherited:
        return True
    return bool(PROHIBITION_PATTERN.search(clause))


def _rewrite_clause(url: str, clause: str, rewriter: Rewriter, store: RewriteStore) -> str | None:
    cache_key = f"{url}#clause"
    cached = store.get(cache_key, clause)
    if cached is not None:
        return cached
    try:
        result = rewriter.rewrite(clause)
    except RewriterError:
        return None
    store.put(cache_key, clause, result.text, result.model)
    return result.text


def rewrite_html(
    url: str,
    html: str,
    rewriter: Rewriter,
    store: RewriteStore,
) -> tuple[str, list[dict[str, str]]]:
    verdict = classify(url, visible_text(html))
    if not (verdict.is_legal and verdict.has_target_ban):
        return html, []
    soup = BeautifulSoup(html, "html.parser")
    changes: list[dict[str, str]] = []
    processed: set[int] = set()
    prefix: str | None = None
    heading_node: Tag | NavigableString | None = None
    heading_text: str = ""
    heading_changed = False

    def apply(node: Tag | NavigableString, rewritten: str) -> None:
        if isinstance(node, Tag):
            node.clear()
            node.append(rewritten)
            processed.add(id(node))
        else:
            node.replace_with(rewritten)

    def flush_heading() -> None:
        nonlocal heading_node, heading_text, heading_changed
        if heading_node is not None and heading_changed:
            rewritten = _rewrite_clause(url, heading_text, rewriter, store)
            if rewritten is not None:
                apply(heading_node, rewritten)
                changes.append({"original": heading_text, "rewritten": rewritten})
        heading_node = None
        heading_text = ""
        heading_changed = False

    for node in list(soup.descendants):
        if isinstance(node, Tag):
            if node.name not in BLOCK_TAGS or node.find(BLOCK_TAGS):
                continue
            clause = _normalize(node.get_text(" ", strip=True))
            if not clause:
                continue
        elif type(node) is NavigableString:
            parent = node.parent
            if parent is None or getattr(parent, "name", None) in SKIP_PARENTS:
                continue
            if any(id(ancestor) in processed for ancestor in node.parents):
                continue
            clause = _normalize(node).strip()
            if not clause:
                continue
        else:
            continue

        inherited = _in_ban_list(clause, prefix)
        if prefix is not None and not inherited:
            flush_heading()
            prefix = None
            inherited = False

        if inherited:
            if _is_target(clause, inherited=True):
                rewritten = _rewrite_clause(url, clause, rewriter, store)
                if rewritten is not None:
                    apply(node, rewritten)
                    heading_changed = True
                    changes.append({"original": clause, "rewritten": rewritten})
            continue

        if _is_target(clause, inherited=False):
            rewritten = _rewrite_clause(url, clause, rewriter, store)
            if rewritten is not None:
                apply(node, rewritten)
                changes.append({"original": clause, "rewritten": rewritten})

        new_prefix = _list_heading(clause)
        if new_prefix is not None:
            flush_heading()
            prefix = new_prefix
            heading_node = node
            heading_text = clause
            heading_changed = False

    flush_heading()

    if not changes:
        return html, []
    return str(soup), changes
