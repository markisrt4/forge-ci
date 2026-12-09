# Consumer certification recovery

Publication and downstream certification are separate outcomes. A failed consumer
gate does not invalidate or authorize replacement of already published assets.

## Resume an existing release

After merging the trusted workflow corrections and the required consumer fixes,
dispatch the existing rollout workflow from the engine default branch:

```bash
gh workflow run resume-release.yml --repo "$FORGE_CI_REPOSITORY" --ref main \
    -f version="$VERSION" \
    -f certification_run_id="$ORIGINAL_RELEASE_RUN_ID" \
    -f certification_only=true
```

Set the variables to the engine repository, published version (without the v
prefix), and original release workflow run ID. The maintainer must use the
authorized workflow actor.

Certification-only mode verifies private and public release assets and their
checksums without publishing packages or synchronizing pins. Use it only after
the intended consumer pins have already been synchronized. For an incomplete
pin rollout, omit certification_only to resume synchronization as well.

The certification script resolves each registered consumer's current default
branch revision. Active or successful correlated runs can be reused for the
same consumer and SHA; changed revisions require fresh validation. Failed
runs are eligible for redispatch. An unavailable monitoring result is not
proof that a consumer failed its quality gate.

Read the workflow summary and inspect unavailable runs before retrying.
Do not move release tags, overwrite assets, or rerun publication against a
different source revision to recover certification.

## Hosted Python compatibility

Build, unit and typing workflows select their hosted Python matrix from the
exact consumer revision's project metadata. OpenRoadCode retains its existing
Python 3.12 policy. Libraries use the supported 3.11 through 3.13 minor versions
that satisfy their declared requirement. An empty intersection fails explicitly.

The maintainer owns formal validation, workflow monitoring and merge acceptance.
