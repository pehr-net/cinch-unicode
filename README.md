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
  each counts references. Timed against the Rust crate unicode-normalization it takes 2.3 to 19.5 times as long in
  six of seven cases, and against Python's `unicodedata` 6.4 times as long or more in all seven ("Speed" below).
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

Code: we have it, for a program in Cinch; what Rust and Python can call is said elsewhere on this page. Tests: its answers were compared with the reference or an official test set. The three proofs of safety are counted apart: in bounds (every read and write by index stays inside its buffer), never to trap (running out of memory or stack is not counted as one), and always to end. All three hold of 21% (9 of 42), which is the one figure the results page gives. Proved right: that it gives the right answer is proved. A proof is of the port's own code: what that calls in the standard library is outside it, unless the claim says otherwise. A function with no read by index, or nothing that can trap, is ticked only where a claim covers it, and a type or a constant has nothing to prove and is not. Computed from the committed list and results, never typed in.

**Not written yet:** `UnicodeNormalization: the four forms of a char`, `UnicodeNormalization: the four forms of an iterator of chars`, `Decompositions and Recompositions: new_canonical, new_compatible and iterating`, `Decompositions and Recompositions: Display`, `UnicodeNormalization::stream_safe and StreamSafe`, `is_nfc_stream_safe`, `is_nfd_stream_safe`, `is_nfc_stream_safe_quick`, `is_nfd_stream_safe_quick`, `UnicodeNormalization::cjk_compat_variants and Replacements`, `char::decompose_canonical`, `char::decompose_compatible`, `char::decompose_cjk_compat_variants`, `char::compose`, `UNICODE_VERSION, and unicodedata.unidata_version`.

**Left out on purpose:**

- `is_nfc_quick`, `is_nfd_quick`, `is_nfkc_quick`, `is_nfkd_quick`, `IsNormalized: equality and Debug`: may answer Maybe; is-normalized makes the same quick pass and then settles it, so it always answers yes or no
- `char::is_combining_mark`, `char::is_public_assigned`: read from the general category, which Cinch's own data/unicode gives, at Unicode 17.0.0
- `unicodedata.name`, `unicodedata.lookup`, `unicodedata.decimal`, `unicodedata.digit`, `unicodedata.numeric`, `unicodedata.category`, `unicodedata.bidirectional`, `unicodedata.mirrored`, `unicodedata.east_asian_width`, `unicodedata.decomposition`: a property from the character database, not normalization
- `unicodedata.ucd_3_2_0`: the character database as of Unicode 3.2.0, kept for an older standard of domain names
<!-- coverage:end -->

## Speed

**Slower than the Rust crate in six of seven cases, by 2.3 to 19.5 times, and slower than Python's `unicodedata` in all
seven** (2026-12-25). The seventh, plain ASCII, takes a tenth of the crate's time. `unicodedata` answers that one without
reading the text, since a Python string already records that it is all ASCII; in the other six it is 6.4 to 26 times as
fast as this library. `compare` times the three on the same texts, in one process and on one clock (`compare.cinch`).

**The three do not check the same things, and what that is worth has not been measured** (`bench/checks.json`):

- **Text that is normal already.** This library and `unicodedata` look for it first and hand the text back. The crate's
  `nfc` has no such test and rebuilds every text, so our lead on ASCII is over a call that does more work. A Rust
  program can ask `is_nfc_quick` first.
- **UTF-8.** The crate's times hold a check of the text's UTF-8 that is not the crate's: the bridge from Cinch makes it
  on every call. Without it the crate would be faster than shown.
- **The answer.** Where this library changes a text, it checks that what it wrote is UTF-8. The other two do not.

Making each library's string from the text is outside the time for all three. `unicodedata`'s string has one width for
all its characters, where the other two read and write UTF-8.

<!-- portbench:begin -->
<!-- DO NOT CHANGE - Autogenerated by portbench render.py. Edit the records in bench/results/ (by a bench run) instead. -->

2026-12-25 on chatg: chatg, 12 cores (Intel(R) Core(TM) Ultra X7 358H, microcode 0x11a), a KVM guest on girdwood, kernel 7.0.0-56-generic, load 0.4, 0.8, 2.1 at the start; Cinch Stage 3 at upstream `dd48b4847` (2026-12-24), unpatched; `--opt 2`, LTO thin. Milliseconds, the median of 10 launches' medians, each over 20 rounds after a warm-up; the chart shows every round and each median's 95% interval. Every implementation gave the same answer. The full report, with every run so far: [bench/report/](bench/report/README.md).

![cinch-unicode against unicode-normalization: from 10x faster (nfc/ascii) to 19x slower (nfc/marks) (time per call, lower is faster): normalize Unicode text · unicode/compare/2026-12-25T1337-chatg](bench/report/2026-12-25T1337-chatg.svg)

Each round is a faint dot and each median a large one with its 95% interval; the axis is logarithmic.

**normalize Unicode text, `unicode/compare/2026-12-25T1337-chatg`: time per call in milliseconds, and Cinch's time over each other's.** Cinch is faster than unicode-normalization in 1 of 7 cases and slower in 6; faster than unicodedata in 0 of 7 cases and slower in 7. A time is the median of 10 launches' medians, each over 20 rounds; a ratio is each launch's median of its rounds paired, then the median over launches, and below 1 Cinch is faster.

| case: what it times | cinch-unicode, ms per call | unicode-normalization, ms per call | Cinch / unicode-normalization, time ratio, below 1 = Cinch faster | unicodedata, ms per call | Cinch / unicodedata, time ratio, below 1 = Cinch faster |
|---|---|---|---|---|---|
| 930,000 bytes of ASCII to NFC, which leaves it as it is (nfc/ascii) | 0.624 | 6.48 | 0.0960 | 0.000714 | 914 |
| 113,000 characters of seven scripts to NFC, which they are in already (nfc/composed) | 2.94 | 1.29 | 2.28 | 0.114 | 25.8 |
| the same text to NFC from its NFD (nfc/decomposed) | 18.1 | 1.34 | 13.4 | 2.60 | 6.94 |
| the same text to NFD (nfd/composed) | 12.8 | 0.903 | 14.2 | 0.520 | 24.6 |
| 56,000 ligatures, full-width letters and the like to NFKC (nfkc/compatible) | 7.25 | 0.640 | 11.3 | 1.13 | 6.41 |
| one letter with 30,000 combining marks, never in order, to NFC (nfc/marks) | 5.33 | 0.273 | 19.5 | 0.689 | 7.73 |
| ask whether 113,000 characters of seven scripts are in NFC (is-nfc/composed) | 2.94 | 0.368 | 8.00 | 0.120 | 24.4 |

Every difference is significant at p < 0.05 (Wilcoxon's signed-rank test on the paired ratios, and the 95% interval lies beyond 1 by more than 5%, the spread between separate runs).

Not like for like: in is-nfc/composed, unicode-normalization checks the text is UTF-8, which Cinch does not; in nfc/ascii, unicode-normalization checks the text is UTF-8, which Cinch does not, and Cinch checks the text is in the form already, which unicode-normalization does not; in nfc/composed, unicode-normalization checks the text is UTF-8, which Cinch does not, and Cinch checks the text is in the form already, which unicode-normalization does not; in nfc/decomposed, Cinch checks the answer is UTF-8, which unicodedata does not; in nfc/decomposed, unicode-normalization checks the text is UTF-8, which Cinch does not, and Cinch checks the text is in the form already and the answer is UTF-8, which unicode-normalization does not; in nfc/marks, Cinch checks the answer is UTF-8, which unicodedata does not; in nfc/marks, unicode-normalization checks the text is UTF-8, which Cinch does not, and Cinch checks the text is in the form already and the answer is UTF-8, which unicode-normalization does not; in nfd/composed, Cinch checks the answer is UTF-8, which unicodedata does not; in nfd/composed, unicode-normalization checks the text is UTF-8, which Cinch does not, and Cinch checks the text is in the form already and the answer is UTF-8, which unicode-normalization does not; in nfkc/compatible, Cinch checks the answer is UTF-8, which unicodedata does not; in nfkc/compatible, unicode-normalization checks the text is UTF-8, which Cinch does not, and Cinch checks the text is in the form already and the answer is UTF-8, which unicode-normalization does not.

What each checks of its input:

- every other case, cinch-unicode: the text is in the form already, the answer is UTF-8 (read in the source, unicode/normalization.cinch at bf2c11f, settled-until and from-start)
- every other case, unicode-normalization: the text is UTF-8 (read in the source, unicode-normalization 0.1.26, src/lib.rs, recompose.rs and decompose.rs; the UTF-8 check is the bridge's, cinch-bindings project/route/src/lib.rs at eff21d5)
- every other case, unicodedata: the text is in the form already (read in the source, CPython 3.14.4, Modules/unicodedata.c, is_normalized_quickcheck)
- `nfc/ascii`, cinch-unicode: the text is in the form already (read in the source, unicode/normalization.cinch at bf2c11f, settled-until)
- `nfc/ascii`, unicode-normalization: the text is UTF-8 (read in the source, unicode-normalization 0.1.26, src/lib.rs, recompose.rs and decompose.rs; the UTF-8 check is the bridge's, cinch-bindings project/route/src/lib.rs at eff21d5)
- `nfc/ascii`, unicodedata: the text is in the form already (read in the source, CPython 3.14.4, Modules/unicodedata.c, is_normalized_quickcheck)
- `nfc/composed`, cinch-unicode: the text is in the form already (read in the source, unicode/normalization.cinch at bf2c11f, settled-until)
- `nfc/composed`, unicode-normalization: the text is UTF-8 (read in the source, unicode-normalization 0.1.26, src/lib.rs, recompose.rs and decompose.rs; the UTF-8 check is the bridge's, cinch-bindings project/route/src/lib.rs at eff21d5)
- `nfc/composed`, unicodedata: the text is in the form already (read in the source, CPython 3.14.4, Modules/unicodedata.c, is_normalized_quickcheck)
- `is-nfc/`, cinch-unicode: the text is in the form already (read in the source, unicode/normalization.cinch at bf2c11f, settled-until)
- `is-nfc/`, unicode-normalization: the text is UTF-8, the text is in the form already (read in the source, unicode-normalization 0.1.26, src/quick_check.rs; the UTF-8 check is the bridge's, cinch-bindings project/route/src/lib.rs at eff21d5)
- `is-nfc/`, unicodedata: the text is in the form already (read in the source, CPython 3.14.4, Modules/unicodedata.c, is_normalized_quickcheck)
<!-- portbench:end -->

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
on seven texts, and stops if any answer differs. Its record is in `bench/results/`, and "Speed" above is made from it.

## Licence

Apache-2.0 for the code, Unicode-3.0 for the tables: `LICENSE`, `LICENSE.unicode`, `NOTICE`. Anything built
from this library carries all three.
