"""Tests for unused ignore correction."""

from forge_ci.mypy_ignore import preview_unused_ignores


def test_remove_reported_ignore() -> None:
    source = "value = 1  # type: ignore[assignment]\n"
    assert preview_unused_ignores(source, {1}) == ("value = 1\n", 1)


def test_preserve_unreported_and_mixed_comments() -> None:
    source = "value = 1  # type: ignore[assignment]  # explanation\n"
    assert preview_unused_ignores(source, {1}) == (source, 0)
    source = "value = 1  # type: ignore\n"
    assert preview_unused_ignores(source, {2}) == (source, 0)


def test_preserve_string_literals() -> None:
    source = 'value = "# type: ignore"\n'
    assert preview_unused_ignores(source, {1}) == (source, 0)
