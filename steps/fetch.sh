# Download Unicode's files at the version upstream.json pins into $PORT_SRC/unicode, from unicode.org, and
# the crates routes/crates/Cargo.lock names, from crates.io, running none of it (port.json, step "fetch"):
#   a. NormalizationTest.txt, which judges the four forms;
#   b. UnicodeData.txt, CompositionExclusions.txt and DerivedNormalizationProps.txt, which
#      tools/unicode_tables.py makes the table from;
#   c. Unicode's licence text, to compare LICENSE.unicode with;
#   d. the data and the tests of the parts still to come: IDNA, text segmentation, line breaking and bidi.
# Prints each file's SHA-256. A file upstream.json pins by hash is refused when it differs; one it does not
# pin yet is named, so that its hash can be written there.
set -eo pipefail
d="$PORT_SRC/unicode"; mkdir -p "$d"
pins=$(python3 -I -c 'import json
for u in json.load(open("upstream.json"))["upstreams"].values():
    if u.get("url", "").startswith("https://www.unicode.org/"): print(u["url"], u["sha256"])')
base=$(printf '%s\n' "$pins" | sed -n 's#^\(.*/ucd\)/NormalizationTest.txt .*#\1#p')
[ -n "$base" ] || { echo "upstream.json does not pin NormalizationTest.txt"; exit 1; }
for url in "$base"/{NormalizationTest,UnicodeData,CompositionExclusions,DerivedNormalizationProps}.txt https://www.unicode.org/license.txt \
    "${base%/ucd}"/idna/{IdnaMappingTable,IdnaTestV2}.txt \
    "$base"/auxiliary/{Grapheme,Word,Sentence}Break{Property,Test}.txt "$base"/{emoji/emoji-data,DerivedCoreProperties}.txt \
    "$base"/{LineBreak,EastAsianWidth,auxiliary/LineBreakTest}.txt \
    "$base"/{extracted/DerivedBidiClass,BidiBrackets,BidiMirroring,BidiTest,BidiCharacterTest}.txt; do
  f="$d/$(basename "$url")"
  curl -fsS --proto '=https' --retry 3 -o "$f.part" "$url"
  got=$(sha256sum "$f.part" | cut -d' ' -f1)
  want=$(printf '%s\n' "$pins" | awk -v u="$url" '$1 == u { print $2 }')
  if [ -n "$want" ] && [ "$want" != "$got" ]; then echo "REFUSED $url: $got, upstream.json pins $want"; rm "$f.part"; exit 1; fi
  mv "$f.part" "$f"
  echo "$got  $(stat -c %s "$f")  $url${want:+  as pinned}"
  [ -n "$want" ] || echo "  not pinned yet: write this hash in upstream.json"
done
cargo fetch --locked --quiet --manifest-path routes/crates/Cargo.toml
