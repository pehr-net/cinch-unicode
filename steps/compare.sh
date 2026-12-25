# The comparison: compare.cinch built by Stage 3 at --opt 2 with its crates and pypi imports bridged from
# routes/crates (cinch-bindings' project/README.md, "Calling Rust and Python"), run under
# bench/compare.py, which writes the run's record to PORT_OUT for the driver to bring back into
# bench/results/ (port.json, step "compare"). Python's unicodedata is the machine's own python3's.
# Arguments go to compare.py: `--launches N` and `--rounds N` make a shorter trial.
set -eo pipefail
out="$PORT_CACHE/programs"
CINCH_SHARED_CACHE="$CINCH_STAGE3_CACHE" "$CINCH_PROJECT" --stage "$CINCH_STAGE3" --root . \
  --out "$out" --opt 2 --route imports --crates routes/crates compare.cinch 2>&1 | tail -20
PYTHONDONTWRITEBYTECODE=1 python3 -I bench/compare.py "$out/compare" --record "$PORT_OUT/record.json" \
  --machine "$PORT_MACHINE" ${PORT_HOST:+--host "$PORT_HOST"} --compiler-tree "$CINCH_STAGE3_TREE" --patches "$CINCH_PATCHES" \
  --port-commit "$PORT_COMMIT" --opt 2 --lto thin "$@"
