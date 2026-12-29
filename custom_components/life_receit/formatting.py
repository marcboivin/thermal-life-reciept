"""Text formatting helpers (no Home Assistant imports so they are easy to test)."""

from __future__ import annotations

import textwrap


def wrap_text(text: str, columns: int) -> str:
    """Wrap text to the printer width, keeping blank lines and breaking long words."""
    lines: list[str] = []
    for line in text.replace("\r", "").split("\n"):
        if not line.strip():
            lines.append("")
            continue
        lines.extend(
            textwrap.wrap(
                line,
                width=columns,
                break_long_words=True,
                break_on_hyphens=False,
                replace_whitespace=False,
            )
            or [""]
        )
    return "\n".join(lines).rstrip()


def build_receipt(message: str, title: str | None, columns: int) -> str:
    """Return the wrapped receipt text, with an optional title block."""
    body = wrap_text(message, columns)
    if title and title.strip():
        return f"{wrap_text(title.strip(), columns)}\n\n{body}".rstrip()
    return body


def split_chunks(text: str, max_chars: int) -> list[str]:
    """Split already-wrapped text on line boundaries into chunks of at most max_chars."""
    chunks: list[str] = []
    current: list[str] = []
    size = 0
    for line in text.split("\n"):
        extra = len(line) + 1
        if current and size + extra > max_chars:
            chunks.append("\n".join(current))
            current, size = [], 0
        current.append(line)
        size += extra
    if current:
        chunks.append("\n".join(current))
    return [c for c in chunks if c.strip()]
