"""Exercise trusted workflow safety without remote writes."""

import os
import subprocess
from pathlib import Path

import pytest

WORKFLOW = Path(__file__).resolve().parents[1] / ".github/workflows/ruff-quality.yml"


@pytest.mark.parametrize(
    ("branch", "default", "protected", "requested", "allowed"),
    [
        ("main", "main", "false", "true", False),
        ("master", "main", "false", "true", False),
        ("release/v1", "main", "false", "true", False),
        ("stable", "stable", "false", "true", False),
        ("feature/test", "main", "true", "true", False),
        ("feature/test", "main", "false", "false", False),
        ("feature/test", "main", "false", "true", True),
        ("feature/test", "main", "null", "true", False),
    ],
)
@pytest.mark.parametrize("repository", ["libNetworkForge", "libWeatherForge"])
def test_authorization(
    tmp_path, branch, default, protected, requested, allowed, repository
):
    """Execute the actual workflow policy with a mocked GitHub API."""
    workflow = WORKFLOW.read_text()
    policy = workflow.split("  authorize:\n", 1)[1].split("  quality:\n", 1)[0]
    script = policy.split("      - id: policy\n", 1)[1].split("        run: |\n", 1)[1]
    script = "\n".join(line[10:] for line in script.splitlines())
    gh = tmp_path / "gh"
    gh.write_text(
        '#!/bin/sh\ncase "$*" in\n'
        '*default_branch*) echo "$MOCK_DEFAULT";;\n'
        '*protected*) echo "$MOCK_PROTECTED";;\n'
        "*) exit 1;;\nesac\n"
    )
    gh.chmod(0o700)
    output = tmp_path / "output"
    env = {
        **os.environ,
        "PATH": f"{tmp_path}:{os.environ['PATH']}",
        "TARGET_REPO": repository,
        "GITHUB_REPOSITORY_OWNER": "example-org",
        "TARGET_BRANCH": branch,
        "REQUESTED": requested,
        "LANGUAGE": "python",
        "MOCK_DEFAULT": default,
        "MOCK_PROTECTED": protected,
        "GITHUB_OUTPUT": str(output),
    }
    subprocess.run(["bash", "-c", script], env=env, cwd=tmp_path, check=True)
    expected = allowed and repository == "libNetworkForge"
    assert output.read_text().splitlines()[-1] == f"apply={str(expected).lower()}"


def test_publish_requires_all_validation_jobs():
    """Guard the actual workflow dependency graph and success conditions."""
    workflow = WORKFLOW.read_text()
    publish = workflow.split("  publish:\n", 1)[1].split("    runs-on:", 1)[0]
    assert (
        "needs: [authorize, quality, static, types, unit, build, specialized]"
        in publish
    )
    for job in ("authorize", "quality", "static", "types", "unit", "specialized"):
        assert f"needs.{job}.result == 'success'" in publish
    assert "needs.build.result == 'success'" in publish
    assert (
        "inputs.repository == 'OpenRoadCode' && needs.build.result == 'skipped'"
        in publish
    )
    assert "needs.authorize.outputs.apply == 'true'" in publish
    assert "needs.quality.outputs.changed == 'true'" in publish
    assert "!cancelled()" in publish


@pytest.mark.parametrize("agent", ["true", "false"])
def test_agent_authorization_checks_out_exact_ancestor(tmp_path, agent):
    """Execute the workflow authorization against a branch that advanced."""
    branch = "feature/noaa-rf-weather-provider"
    source = tmp_path / "upstream"
    source.mkdir()
    subprocess.run(["git", "init", "-b", branch], cwd=source, check=True)
    config = source / "forge-ci.toml"
    config.write_text('schema_version = 1\nlanguage = "python"\n')
    subprocess.run(["git", "add", config.name], cwd=source, check=True)

    def commit(message):
        subprocess.run(
            [
                "git",
                "-c",
                "user.name=Test",
                "-c",
                "user.email=test@example.org",
                "commit",
                "-am",
                message,
            ],
            cwd=source,
            check=True,
        )
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=source, text=True
        ).strip()

    requested = commit("Initial policy")
    config.write_text('schema_version = 1\nlanguage = "cpp"\n')
    newer = commit("Update policy")
    assert newer != requested
    (tmp_path / "repositories.toml").write_text(
        (WORKFLOW.parents[2] / "repositories.toml")
        .read_text()
        .replace("agent_dispatch = false", "agent_dispatch = true")
    )
    script = WORKFLOW.read_text().split("      - id: language\n", 1)[1]
    script = script.split("      - id: policy\n", 1)[0].split("        run: |\n", 1)[1]
    script = "\n".join(line[10:] for line in script.splitlines())
    output = tmp_path / "output"
    env = {
        **os.environ,
        "PYTHONPATH": str(WORKFLOW.parents[2]),
        "GIT_CONFIG_COUNT": "1",
        "GIT_CONFIG_KEY_0": f"url.{source}.insteadOf",
        "GIT_CONFIG_VALUE_0": "https://github.com/markisrt4/OpenRoadCode.git",
        "GITHUB_REPOSITORY_OWNER": "markisrt4",
        "TARGET_REPO": "OpenRoadCode",
        "TARGET_BRANCH": branch,
        "AGENT_DISPATCH": agent,
        "EXPECTED_SHA": requested,
        "GITHUB_OUTPUT": str(output),
    }
    subprocess.run(["bash", "-c", script], env=env, cwd=tmp_path, check=True)
    assert output.read_text().splitlines() == [
        "language=python",
        f"revision={requested}",
    ]


@pytest.mark.parametrize(
    "name",
    ["static", "types", "unit", "build", "specialized"],
)
def test_downstream_validation_pins_revision(name):
    """Prevent downstream jobs from reverting to branch-head validation."""
    workflow = WORKFLOW.with_name(f"{name}-validation.yml").read_text()
    depth = 2 if name == "static" else 1
    assert f'fetch --depth {depth} --no-tags origin "$REVISION"' in workflow
    assert "checkout --detach FETCH_HEAD" in workflow
    assert "rev-parse HEAD" in workflow


@pytest.mark.parametrize("name", ["build", "types", "unit", "specialized"])
def test_legacy_installers_inherit_distribution_repository(name):
    """Provide the release bootstrap configuration to every job step."""
    workflow = WORKFLOW.with_name(f"{name}-validation.yml").read_text()
    assert (
        "    env:\n"
        "      FORGE_CI_DIST_REPOSITORY: ${{ vars.FORGE_CI_DIST_REPOSITORY }}\n"
        in workflow
    )


def test_hosted_quality_extras(tmp_path):
    """Use registry extras and reject malformed dependency selectors."""
    from forge_ci.registry import quality_extras

    registry = WORKFLOW.parents[2] / "repositories.toml"
    assert quality_extras(registry, "libWeatherForge") == "dev,quality,api,moon,radar"
    assert quality_extras(registry, "libSDRForge") == "dev,quality"
    invalid = tmp_path / "repositories.toml"
    invalid.write_text(
        'schema_version = 1\n[repositories.example]\nquality_extras = ["bad]"]\n'
    )
    with pytest.raises(ValueError, match="Invalid quality extras"):
        quality_extras(invalid, "example")


@pytest.mark.parametrize("name", ["static", "types", "unit", "build", "specialized"])
def test_child_registry_authorization(name):
    """Require trusted registry authorization before consumer checkout."""
    workflow = (WORKFLOW.parent / f"{name}-validation.yml").read_text()
    assert "permits_validation" in workflow
    assert workflow.index("actions/checkout@") < workflow.index("permits_validation")
    assert workflow.index("permits_validation") < workflow.index("git init")
    assert 'case "$TARGET_REPO/$TARGET_BRANCH" in' not in workflow


@pytest.mark.parametrize("language", ["python", "cpp", "c", "mixed"])
@pytest.mark.parametrize("failure", ["none", "native", "specialized"])
def test_combined_gate(tmp_path, language, failure):
    """Require both pipelines for mixed repositories and preserve pure modes."""
    workflow = WORKFLOW.read_text()
    gate = workflow.split("  gate:\n", 1)[1].split("  report:\n", 1)[0]
    script = gate.split("        run: |\n", 1)[1]
    script = "\n".join(line[10:] for line in script.splitlines())
    python = language in {"python", "mixed"}
    native = language != "python"
    env = {
        **os.environ,
        "AUTHORIZATION": "success",
        "TARGET_REPO": "OpenRoadCode",
        "TARGET_BRANCH": "feature/test",
        "REVISION": "a" * 40,
        "LANGUAGE": language,
        "NATIVE": "success" if native else "skipped",
        "QUALITY": "success" if python else "skipped",
        "STATIC": "success" if python else "skipped",
        "TYPES": "success" if python else "skipped",
        "UNIT": "success" if python else "skipped",
        "SPECIALIZED": "success" if python else "skipped",
        "BUILD": "skipped",
        "PUBLISH": "skipped",
        "CHANGED": "false",
    }
    if failure != "none":
        env[failure.upper()] = "failure"
    result = subprocess.run(
        ["bash", "-c", script], env=env, cwd=tmp_path, check=False
    )
    assert (result.returncode == 0) is (failure == "none")


def test_mixed_dispatch_preserves_python_jobs():
    """Mixed validation must not bypass any downstream Python gate."""
    workflow = WORKFLOW.read_text()
    for name in ("static", "types", "unit", "build", "specialized"):
        job = workflow.split(f"  {name}:\n", 1)[1].split("    uses:", 1)[0]
        assert "needs: [authorize, quality]" in job
        assert "needs.authorize.outputs.language == 'mixed'" in job
    native = WORKFLOW.with_name("native-validation.yml").read_text()
    assert "native_container hosted" in native
    assert "native_container python" not in native
