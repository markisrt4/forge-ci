#!/usr/bin/env bash
set -euo pipefail
exec /srv/forge-ci/venvs/quality/bin/python /opt/forge-ci-runner/runner_job_lock.py
