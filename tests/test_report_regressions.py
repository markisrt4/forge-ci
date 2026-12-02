"""Regression tests for real-world workflow reporting failures."""

from unittest.mock import Mock

from forge_ci import clipboard
from forge_ci.run_report import failed_diagnostics


def test_nested_validation_never_reaches_clipboard(monkeypatch):
    """Nested tests must not overwrite the developer clipboard."""
    monkeypatch.setenv("PYTEST_CURRENT_TEST", "nested validation")
    backend = Mock()
    monkeypatch.setattr(clipboard, "clipboard_command", backend)
    assert not clipboard.copy(b"nested failure")
    assert not clipboard.copy_native(b"nested failure")
    backend.assert_not_called()


def test_explicit_clipboard_disable(monkeypatch):
    """Disable delivery even outside pytest."""
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    monkeypatch.setenv("FORGE_CLIPBOARD_DISABLED", "1")
    backend = Mock()
    monkeypatch.setattr(clipboard, "clipboard_command", backend)
    assert not clipboard.copy(b"diagnostics")
    backend.assert_not_called()


def test_failed_step_context_preserves_module_size():
    """Module-size diagnostics need not contain error keywords."""
    result = failed_diagnostics(
        "/source/application.py: 511 lines (limit 500)\n"
        "##[error]Process completed with exit code 1."
    )
    assert any("511 lines" in line for line in result)


def test_report_ignores_successful_test_and_echoed_error():
    """Do not mistake test names or shell source for actual failures."""
    result = failed_diagnostics(
        "test_error PASSED [ 82%]\n"
        'echo "::error::not a real failure"\n'
        "FAILED test_actual.py::test_failure"
    )
    assert result == ["FAILED test_actual.py::test_failure"]
