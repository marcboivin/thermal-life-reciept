"""Tests for the text formatting helpers (run: python -m pytest tests)."""

import importlib.util
from pathlib import Path

_path = Path(__file__).parents[1] / "custom_components" / "life_receit" / "formatting.py"
_spec = importlib.util.spec_from_file_location("formatting", _path)
formatting = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(formatting)


def test_wraps_to_width_and_keeps_blank_lines():
    out = formatting.wrap_text("one two three four five six seven eight nine ten eleven\n\nend", 20)
    assert all(len(line) <= 20 for line in out.split("\n"))
    assert "\n\n" in out


def test_breaks_long_words():
    out = formatting.wrap_text("x" * 70, 32)
    assert [len(line) for line in out.split("\n")] == [32, 32, 6]


def test_title_block():
    assert formatting.build_receipt("body", "Title", 32) == "Title\n\nbody"


def test_split_chunks_respects_limit():
    text = "\n".join(["a" * 30] * 200)
    chunks = formatting.split_chunks(text, 1900)
    assert len(chunks) > 1
    assert all(len(c) <= 1900 for c in chunks)
    assert "\n".join(chunks) == text
