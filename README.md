# cinch-unicode

Unicode text algorithms for Cinch, each with its own table. An independent work by Pehr Anderson, not
affiliated with or endorsed by Unicode, Inc. or the Cinch project.

```cinch
import unicode/normalization (nfc)

same: String -> String -> Bool
same a b = nfc a == nfc b        -- "e\u{301}" and "\u{E9}" are the same letter
```

**Status: normalization works and is slow.** It gives the right answer on all of Unicode's own test file. This is
work in progress and not a release.

- **Tested:** `NormalizationTest.txt` 18.0.0, 20,171 lines of 5 columns, in the four forms; the other 1,094,909 code
  points; random text; 1.27 million short byte strings, most of them not UTF-8; and texts of 200,000 characters made
  to be hard. All are right, and the work grows in step with the text ("Running it" below).
- **Proved by Cinch's checker:** every access is in bounds, no input reaches a trap, every loop ends, and nothing has
  an effect or calls C (`proofs/result.json`). That the answers are Unicode's is tested, not proved.
- **Slow:** telling that a text is in NFC already takes about 1,000 instructions for each Hangul or Greek
  character, and decomposing takes several thousand. Cinch does not inline its standard library's string reads, and
  each counts references. Nothing has been timed, or compared with another library.
- **Called from Rust and Python:** the built crate and wheel give the right answer in 380 cases each, 252 of them
  with bytes that are not UTF-8 and 40 of about a million bytes, and leak nothing (`conformance/routes/result.json`). Built on Linux x86-64 only.

## What works

| Part | State |
| --- | --- |
| Normalization: NFC, NFD, NFKC, NFKD, `is-normalized` (UAX 15) | works; slow |
| IDNA (UTS 46) | next |
| Grapheme, word and sentence boundaries (UAX 29) | next |
| Line breaking (UAX 14) | next |
| Bidirectional text (UAX 9) | next |
| Stream-safe text, normalizing a stream in pieces | not planned |

## From Rust and Python

`cinch-unicode.cinch` exports `nfc`, `nfd`, `nfkc`, `nfkd` and `is_nfc`, `is_nfd`, `is_nfkc`, `is_nfkd`, over UTF-8
bytes; [docs/package-readme.md](docs/package-readme.md) is the page a user of the packages reads.
`python3 ../cinch-ports/run.py exports` builds the wheel and the crate and runs `conformance/routes` from both.

## Unicode versions

This library is at Unicode **18.0.0**. Cinch's own `data/unicode` (general category, scripts, case) is at
**17.0.0**. The two are separate: nothing here reads Cinch's tables. A character added in 18.0 is known
here and unassigned there.

## The tables

A table is a string constant. Cinch keeps it once in the program, read-only, and reads it in place, so a
table costs its size and nothing at start-up. Normalization's is 76,459 bytes.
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

Who judges, and what each shares with this library:

- **Unicode's test file** gives its own answers. The table is made from other files of the same release.
- **Python's `unicodedata`** is another implementation, in C, with a table of its own made from Unicode 16.0's files. It
  judges the random text and every route case, a letter with 500,000 combining marks among them. Those texts keep to
  characters Unicode 16.0 has, and Unicode promises that their answers never change.

`compare` times this library beside the Rust crate unicode-normalization and Python's `unicodedata`, in one process and
on seven texts, and stops if any answer differs. No record of it is published yet.

## Licence

Apache-2.0 for the code, Unicode-3.0 for the tables: `LICENSE`, `LICENSE.unicode`, `NOTICE`. Anything built
from this library carries all three.
