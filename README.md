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
| Stream-safe text, normalizing a stream in pieces | not written yet |

## From Rust and Python

`cinch-unicode.cinch` exports `nfc`, `nfd`, `nfkc`, `nfkd` and `is_nfc`, `is_nfd`, `is_nfkc`, `is_nfkd`, over UTF-8
bytes; [docs/package-readme.md](docs/package-readme.md) is the page a user of the packages reads.
`python3 ../cinch-ports/run.py exports` builds the wheel and the crate and runs `conformance/routes` from both.

## Feature coverage

Of normalization alone. IDNA, text segmentation, line breaking and bidirectional text get lists of their own
when they are written.

<!-- coverage:begin -->
Counted by function, against the Rust crate unicode-normalization 0.1.26, and Python 3.14's unicodedata where it has more: 42 public functions, of which 24 are planned here.

| | of all functions | of the planned ones |
|---|---|---|
| Code | 21% (9 of 42) | 37% (9 of 24) |
| Tests | 19% (8 of 42) | 33% (8 of 24) |
| Proved in bounds | 21% (9 of 42) | 37% (9 of 24) |
| Proved never to trap | 21% (9 of 42) | 37% (9 of 24) |
| Proved to end | 21% (9 of 42) | 37% (9 of 24) |
| Proved right | 0% (0 of 42) | 0% (0 of 24) |

Code: we have it, for a program in Cinch; what Rust and Python can call is said elsewhere on this page. Tests: its answers were compared with the reference or an official test set. The three proofs of safety are counted apart: in bounds (every read and write by index stays inside its buffer), never to trap, and always to end. All three hold of 21% (9 of 42), which is the one figure the results page gives. Proved right: that it gives the right answer is proved. A function with no read by index, or nothing that can trap, is ticked only where a claim covers it, and a type or a constant has nothing to prove and is not. Computed from the committed list and results, never typed in.

**Not written yet:** `UnicodeNormalization: the four forms of a char`, `UnicodeNormalization: the four forms of an iterator of chars`, `Decompositions and Recompositions: new_canonical, new_compatible and iterating`, `Decompositions and Recompositions: Display`, `UnicodeNormalization::stream_safe and StreamSafe`, `is_nfc_stream_safe`, `is_nfd_stream_safe`, `is_nfc_stream_safe_quick`, `is_nfd_stream_safe_quick`, `UnicodeNormalization::cjk_compat_variants and Replacements`, `char::decompose_canonical`, `char::decompose_compatible`, `char::decompose_cjk_compat_variants`, `char::compose`, `UNICODE_VERSION, and unicodedata.unidata_version`.

**Left out on purpose:**

- `is_nfc_quick`, `is_nfd_quick`, `is_nfkc_quick`, `is_nfkd_quick`, `IsNormalized: equality and Debug`: may answer Maybe; is-normalized makes the same quick pass and then settles it, so it always answers yes or no
- `char::is_combining_mark`, `char::is_public_assigned`: read from the general category, which Cinch's own data/unicode gives, at Unicode 17.0.0
- `unicodedata.name`, `unicodedata.lookup`, `unicodedata.decimal`, `unicodedata.digit`, `unicodedata.numeric`, `unicodedata.category`, `unicodedata.bidirectional`, `unicodedata.mirrored`, `unicodedata.east_asian_width`, `unicodedata.decomposition`: a property from the character database, not normalization
- `unicodedata.ucd_3_2_0`: the character database as of Unicode 3.2.0, kept for an older standard of domain names
<!-- coverage:end -->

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
