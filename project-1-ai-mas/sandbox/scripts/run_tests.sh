#!/usr/bin/env bash
set -euo pipefail

CMD_ID="${1:-maven_test}"

case "$CMD_ID" in
  maven_test)
    if [ -x "./mvnw" ]; then
      ./mvnw -B -q test
    else
      mvn -B -q test
    fi
    ;;
  maven_compile)
    if [ -x "./mvnw" ]; then
      ./mvnw -B -q test-compile
    else
      mvn -B -q test-compile
    fi
    ;;
  pytest)
    python3 -m pytest -q --junitxml=/tmp/junit-report.xml
    ;;
  *)
    echo "Disallowed command_id: $CMD_ID" >&2
    exit 126
    ;;
esac
