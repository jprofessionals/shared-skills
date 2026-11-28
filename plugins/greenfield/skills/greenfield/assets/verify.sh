#!/usr/bin/env bash
# The one verify entry point. CI and agents run this and nothing else, so a
# local pass means the same as a CI pass. Greenfield writes the build and test
# steps; /guardrails owns what this script runs from then on.
set -euo pipefail
cd "$(dirname "$0")/.."

# Quinoa installs and builds the frontend during the Maven build. CI mode makes
# it install exactly what package-lock.json says, and fail if the lock is stale.
export QUARKUS_QUINOA_CI=true

# Tests need a container runtime for Quarkus Dev Services, or
# QUARKUS_DATASOURCE_JDBC_URL pointing at a database.
./mvnw --batch-mode verify
