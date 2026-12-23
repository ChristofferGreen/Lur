#!/bin/sh
# Runs Lur's verification pipeline across unit tests, optional lint, integration tests, headless scenarios, and (on
# macOS) the AppKit build.
#
#   tools/check.sh [--with-lint]   (PRIMESTRUCT=path/to/PrimeStruct, PRIMESTRUCT_BUILD=path/to/build-release)
set -e

WITH_LINT=0
for arg in "$@"; do
  case "$arg" in
    --with-lint)
      WITH_LINT=1
      ;;
    -h|--help)
      echo "usage: tools/check.sh [--with-lint]"
      exit 0
      ;;
    *)
      echo "unknown option: $arg" >&2
      echo "usage: tools/check.sh [--with-lint]" >&2
      exit 1
      ;;
  esac
done

ROOT=$(cd "$(dirname "$0")/.." && pwd)
PRIMESTRUCT=${PRIMESTRUCT:-$ROOT/external/PrimeStruct}
BUILD=${PRIMESTRUCT_BUILD:-$PRIMESTRUCT/build-release}
cd "$ROOT"

echo "=== Stage 1: Unit tests (primec --test) ==="
UNIT_COUNT=0
for test_file in tests/unit/*_test.prime; do
  [ -f "$test_file" ] || continue
  echo "--- $test_file"
  "$BUILD/primec" --test "$test_file"
  UNIT_COUNT=$((UNIT_COUNT + 1))
done
if [ "$UNIT_COUNT" -eq 0 ]; then
  echo "no unit test files found under tests/unit/*_test.prime" >&2
  exit 1
fi
echo "Stage 1 passed ($UNIT_COUNT test file(s))."

echo "=== Stage 2: Lint (primec --lint=raise) ==="
if [ "$WITH_LINT" -eq 1 ]; then
  "$BUILD/primec" --lint=raise src/main.prime
  echo "Stage 2 passed."
else
  echo "Skipping lint (pass --with-lint to enable; primec --lint=raise currently hangs/times out in this PrimeStruct build)."
fi

echo "=== Stage 3: Integration tests (unittest) ==="
python3 -m unittest discover -s tests/integration -v
echo "Stage 3 passed."

echo "=== Stage 4: Headless scenario suite ==="
PRIMESTRUCT="$PRIMESTRUCT" PRIMESTRUCT_BUILD="$BUILD" python3 tests/headless/run_scenarios.py
echo "Stage 4 passed."

echo "=== Stage 5: AppKit build ==="
if [ "$(uname -s)" = "Darwin" ]; then
  "$BUILD/primec" build . --option backend=appkit --option primestruct="$PRIMESTRUCT" --option build_dir="$BUILD"
  echo "Stage 5 passed."
else
  echo "Skipping AppKit build (host OS is $(uname -s), not Darwin)."
fi

echo "=== All checks passed ==="
