"""Regression tests for conservative mypy annotation previews."""

from forge_ci.mypy_fix import preview


def test_preview_preserves_comments_and_multiline_signature() -> None:
    source = "def run(\n    value: int,  # keep\n):\n    print(value)\n"
    expected = source.replace("):", ") -> None:")
    assert preview(source, {1}) == (expected, 1)
    assert preview(expected, {1}) == (expected, 0)


def test_preview_skips_value_returns_and_generators() -> None:
    for body in ("return 1", "yield 1", "pass", "..."):
        source = f"def run():\n    {body}\n"
        assert preview(source, {1}) == (source, 0)


def test_preview_skips_decorated_functions() -> None:
    source = "@decorator\ndef run():\n    print('hello')\n"
    assert preview(source, {2}) == (source, 0)


def test_preview_handles_async_and_explicit_none() -> None:
    source = "async def run():\n    return None\n"
    assert preview(source, {1}) == (source.replace("():", "() -> None:"), 1)


def test_preview_requires_matching_diagnostic_line() -> None:
    source = "def run():\n    print('hello')\n"
    assert preview(source, {2}) == (source, 0)
