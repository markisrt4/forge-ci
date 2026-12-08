"""Guard shared provisioning modes and downstream validation contracts."""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1] / ".github"


def test_provisioning_defaults_to_full_project():
    """Install project dependencies before checking their revisions."""
    action = (ROOT / "actions/provision-quality/action.yml").read_text()
    assert "default: 'true'" in action
    assert action.index("pip install -e") < action.index("Verify dependency revisions")
    assert "steps.project.outputs.extras" in action


def test_tool_only_provisioning_skips_project_verification():
    """Do not require project dependencies in a tool-only environment."""
    action = (ROOT / "actions/provision-quality/action.yml").read_text()
    assert action.count("if: inputs.install-project == 'true'") == 2
    assert (
        "Verify dependency revisions\n      if: inputs.install-project == 'true'"
        in action
    )


@pytest.mark.parametrize("name", ["build", "types", "unit", "specialized"])
def test_consumer_jobs_use_full_provisioning(name):
    """Every consumer validation job requires project dependencies."""
    workflow = (ROOT / f"workflows/{name}-validation.yml").read_text()
    assert "uses: ./.github/actions/provision-quality" in workflow
    assert "install-project: 'false'" not in workflow
