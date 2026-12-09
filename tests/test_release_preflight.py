"""Exercise release preflight against mocked consumer configuration."""

import base64
import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    ("interfaces", "unavailable"),
    [(True, False), (False, False), (True, True)],
)
def test_release_preflight(
    tmp_path: Path, interfaces: bool, unavailable: bool
) -> None:
    """Accept matching policy and reject missing independent interface checks."""
    registry = tmp_path / "registry.toml"
    extra = ""
    if unavailable:
        extra = """
[repositories.unavailable]
release = { branch = "main", pins = "installer" }
static = { root = "src", docs = "docstrings", size_exceptions = false }
documentation = { doxygen_docstrings = true, interface_contracts = true }
"""
    registry.write_text(
        """schema_version = 1
[repositories.example]
release = { branch = "main", pins = "installer" }
static = { root = "src", docs = "docstrings", size_exceptions = false }
documentation = { doxygen_docstrings = true, interface_contracts = true }
"""
        + extra
    )
    config = f"""schema_version = 1
language = "python"
[quality]
module_root = "src"
stages = ["docs", "size"]
[documentation]
doxygen_docstrings = true
interface_contracts = {str(interfaces).lower()}
markdown_links = true
mermaid_legends = true
mermaid_legend_class = "forge-diagram-legend"
"""
    gh = tmp_path / "gh"
    gh.write_text(
        """#!/bin/sh
case "$2" in
  */unavailable/commits/main) exit 1;;
  */commits/main) printf '%s\\n' "$MOCK_SHA";;
  */contents/forge-ci.toml?ref=*)
    test "$2" = "repos/example-org/example/contents/forge-ci.toml?ref=$MOCK_SHA" || exit 2
    printf '%s\\n' "$MOCK_CONFIG";;
  *) exit 2;;
esac
"""
    )
    gh.chmod(0o700)
    jq = tmp_path / "jq"
    jq.write_text("#!/bin/sh\nprintf 'main\\n'\n")
    jq.chmod(0o700)
    sleep = tmp_path / "sleep"
    sleep.write_text("#!/bin/sh\nexit 0\n")
    sleep.chmod(0o700)
    result = subprocess.run(
        ["bash", str(ROOT / "development/preflight_release_consumers.sh")],
        cwd=tmp_path,
        env={
            **os.environ,
            "PATH": f"{tmp_path}:{os.environ['PATH']}",
            "FORGE_CI_OWNER": "example-org",
            "FORGE_CI_REGISTRY": str(registry),
            "MOCK_SHA": "a" * 40,
            "MOCK_CONFIG": base64.b64encode(config.encode()).decode(),
        },
        capture_output=True,
        text=True,
        check=False,
        timeout=10,
    )
    assert result.returncode == int(not interfaces or unavailable)
    if interfaces:
        assert "example: static policy matches" in result.stdout
    else:
        assert "Static policy mismatch: interface_contracts" in result.stderr
    if unavailable:
        assert "unavailable: unable to resolve registered branch main" in result.stderr
