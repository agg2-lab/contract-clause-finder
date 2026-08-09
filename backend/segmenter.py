"""Split raw contract text into clause-sized segments.

Contracts are usually organized as numbered sections and paragraphs. We split
on blank lines and on common section-heading patterns, then merge fragments
that are too short to classify on their own.
"""

import re

# "1.", "1.2", "Section 4.", "ARTICLE IV", "(a)", "12.3(b)" at line start
_HEADING_RE = re.compile(
    r"""^\s*(?:
        (?:Section|SECTION|Article|ARTICLE)\s+[\dIVXLC]+[\.\:]?
        | \d+(?:\.\d+)*[\.\)]
        | \([a-z]\)
    )\s*""",
    re.VERBOSE,
)

MIN_CLAUSE_CHARS = 60


def _normalize(text: str) -> str:
    # Undo hard-wrapping inside paragraphs but preserve paragraph breaks.
    text = text.replace("\r\n", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    return text


def segment(text: str) -> list[str]:
    """Return clause candidates in document order."""
    text = _normalize(text)

    # First split on blank lines.
    blocks: list[str] = []
    for paragraph in re.split(r"\n\s*\n", text):
        paragraph = paragraph.strip()
        if not paragraph:
            continue
        # Then split further where a new numbered section starts mid-block.
        lines = paragraph.split("\n")
        current: list[str] = []
        for line in lines:
            if _HEADING_RE.match(line) and current:
                blocks.append(" ".join(current).strip())
                current = [line]
            else:
                current.append(line)
        if current:
            blocks.append(" ".join(current).strip())

    # Merge fragments that are too short (stray headings, page numbers)
    # into the following block so no text is lost.
    clauses: list[str] = []
    pending = ""
    for block in blocks:
        candidate = f"{pending} {block}".strip() if pending else block
        if len(candidate) < MIN_CLAUSE_CHARS:
            pending = candidate
            continue
        clauses.append(candidate)
        pending = ""
    if pending and clauses:
        clauses[-1] = f"{clauses[-1]} {pending}".strip()
    elif pending:
        clauses.append(pending)

    return clauses
