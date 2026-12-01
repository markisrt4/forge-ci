"""Remove standalone type-ignore directives explicitly reported as unused."""

from __future__ import annotations

import io
import re
import tokenize

_IGNORE = re.compile(r"# type: ignore(?:\[[\w, -]+\])?\s*\Z")


def preview_unused_ignores(source: str, lines: set[int]) -> tuple[str, int]:
    """Preserve mixed comments and partially unused ignore directives."""
    offsets = [0]
    for line in source.splitlines(keepends=True):
        offsets.append(offsets[-1] + len(line))
    edits: list[tuple[int, int]] = []
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if (
            token.type != tokenize.COMMENT
            or token.start[0] not in lines
            or not _IGNORE.fullmatch(token.string)
        ):
            continue
        start = offsets[token.start[0] - 1] + token.start[1]
        end = offsets[token.end[0] - 1] + token.end[1]
        while start > offsets[token.start[0] - 1] and source[start - 1] in " \t":
            start -= 1
        edits.append((start, end))
    for start, end in reversed(edits):
        source = source[:start] + source[end:]
    return source, len(edits)
