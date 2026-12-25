# The four normalization forms on a Stage 3 build, judged by conformance/judge.py, which says what is
# judged (port.json, step "conformance"). Argument: the optimisation level (2). Reads
# $PORT_SRC/unicode/NormalizationTest.txt and refuses one whose hash is not upstream.json's.
set -eo pipefail
python3 -I tools/unicode_tables.py --form
test="$PORT_SRC/unicode/NormalizationTest.txt"
want=$(python3 -I -c 'import json; print(json.load(open("upstream.json"))["upstreams"]["normalization-test"]["sha256"])')
echo "$want  $test" | sha256sum --check --quiet
CINCH_SHARED_CACHE="$CINCH_STAGE3_CACHE" "$CINCH_PROJECT" --stage "$CINCH_STAGE3" --root . \
  --out "$PORT_CACHE/programs" --opt "${1:-2}" conformance.cinch 2>&1 | tail -8
python3 -I conformance/judge.py "$PORT_CACHE/programs/conformance" "$test" "$PORT_CACHE/judged" "$PORT_OUT/result.json"
