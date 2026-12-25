# cinch-unicode

Unicode text algorithms for Cinch, each with its own table. An independent work by Pehr Anderson, not
affiliated with or endorsed by Unicode, Inc. or the Cinch project.

```cinch
import unicode/normalization (nfc)

same: String -> String -> Bool
same a b = nfc a == nfc b        -- "e\u{301}" and "\u{E9}" are the same letter
```

**Status: normalization compiles and passes its own test suite of 25 checks. It has not been judged by Unicode's
conformance file yet.** This is work in progress and not a release.

- **Written:** normalization, its test suite, a conformance judge, and the functions called from Rust and Python.
- **Checked outside Cinch only:** the table is made from Unicode's own files and agrees with their derived
  properties, and a Python model of the method, its early check included, passes all 20,171 lines of `NormalizationTest.txt` 18.0.0. That
  tests the table and the method, not the Cinch code; the Cinch code's own conformance run is next.
- **Claimed, not proved yet:** that every access is in bounds, no input reaches a trap, every loop ends, and
  nothing has an effect (`port.json`, `proofs/`). The prover has not run.
- **Not done:** the calls from Rust and Python have not run, and nothing is timed.

## What works

| Part | State |
| --- | --- |
| Normalization: NFC, NFD, NFKC, NFKD, `is-normalized` (UAX 15) | passes its test suite; conformance not run |
| IDNA (UTS 46) | next |
| Grapheme, word and sentence boundaries (UAX 29) | next |
| Line breaking (UAX 14) | next |
| Bidirectional text (UAX 9) | next |
| Stream-safe text, normalizing a stream in pieces | not planned |

## From Rust and Python

`cinch-unicode.cinch` exports `nfc`, `nfd`, `nfkc`, `nfkd` and `is_nfc`, `is_nfd`, `is_nfkc`, `is_nfkd`, over UTF-8
bytes; [docs/package-readme.md](docs/package-readme.md) is the page a user of the packages reads.
`python3 ../cinch-ports/run.py exports` builds the wheel and the crate and runs `conformance/routes` from both.
Not run yet.

## Unicode versions

This library is at Unicode **18.0.0**. Cinch's own `data/unicode` (general category, scripts, case) is at
**17.0.0**. The two are separate: nothing here reads Cinch's tables. A character added in 18.0 is known
here and unassigned there.

## The tables

A table is a string constant. Cinch keeps it once in the program, read-only, and reads it in place, so a
table costs its size and nothing at start-up. Normalization's is 80,386 bytes.
`unicode/normalization-data.cinch` is written by `tools/unicode_tables.py`, which describes the
layout, holds what it reads to Unicode's derived properties, and refuses a data module that
contains anything but named string constants.

```bash
python3 -I tools/unicode_tables.py UCD_DIR --check
```

## Running it

Through [cinch-ports](../cinch-ports/README.md): `python3 ../cinch-ports/run.py stage3` runs the tests, and
`conformance` judges the four forms, against other people's answers:

- **Unicode's own test**, `NormalizationTest.txt`, and every code point it does not name. All of it is well-formed
  and short.
- **Random text**, against Python's `unicodedata`.
- **Bytes that may not be UTF-8:** 1.26 million short strings, most malformed, alone and next to combining marks.
- **Hostile lengths:** 100,000 and 200,000 characters of marks in the worst order for sorting, and of the characters
  that grow most. The instructions are counted, and must not grow faster than the text.

## Licence

Apache-2.0 for the code, Unicode-3.0 for the tables: `LICENSE`, `LICENSE.unicode`, `NOTICE`. Anything built
from this library carries all three.
