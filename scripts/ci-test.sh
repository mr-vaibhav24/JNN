#!/usr/bin/env bash
# Runs the server tests. If one fails, its error is shown in the public check result.
set -u
cd apps/api
export JNN_REQUIRE_DB=1 JNN_TEST_DATABASE_URL="${JNN_MIGRATION_DATABASE_URL}_test"
uv run pytest -v --tb=short > out.txt 2>&1
code=$?
cat out.txt
if [ "$code" -ne 0 ]; then
  python3 -c "
t = open('out.txt', encoding='utf-8').read()
t = t[t.find('= FAILURES ='):] if '= FAILURES =' in t else t
print('::error::' + t[-3800:].replace('%', '%25').replace('\n', '%0A'))"
fi
exit "$code"
