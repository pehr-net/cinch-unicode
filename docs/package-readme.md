# cinch-unicode

Unicode normalization at Unicode 18.0.0, from a library written in [Cinch](https://github.com/iand675/cinch)
and called from Python or Rust as an ordinary package. The package carries the compiled library, so
calling it needs no Cinch compiler. It runs on Linux on x86-64.

The same letter can be written more than one way: `é` is one character, or `e` and an accent. Normalize
both texts to one form before you compare them, use one as a key or store it.

## Python

```python
import cinch_unicode

cinch_unicode.nfc('e\u0301'.encode()).decode()   # 'é', one character
cinch_unicode.is_nfc('é'.encode())               # 1
```

## Rust

```rust
let text: Vec<u8> = cinch_unicode::nfc("e\u{301}".as_bytes())?;
```

## Functions

| function | gives |
| --- | --- |
| `nfc(text)` | the text composed: `é`. The form most text is stored in |
| `nfd(text)` | the text decomposed: `e` and its accent |
| `nfkc(text)` | as `nfc`, with characters kept only for compatibility replaced: `ﬁ` becomes `fi` |
| `nfkd(text)` | as `nfd`, with the same replacements |
| `is_nfc(text)`, `is_nfd`, `is_nfkc`, `is_nfkd` | 1 when the text is in that form, else 0 |

A text goes in and comes back as its UTF-8 bytes. `nfkc` and `nfkd` lose information: use them to search or
compare, not to store.

## Limits

- An answer can be up to 11 times as long as the text for `nfkc` and `nfkd`, and 3 times for `nfc` and `nfd`.
- While it works it can hold 4 bytes for each byte of the decomposed text, so set a limit on the size of text
  you do not trust. A text already in the form needs only copies of itself.
- The time taken grows in step with the length of the text, whatever it holds.

## Codes

| code | why the text was refused |
| --- | --- |
| 1 | it is not UTF-8 |

A refusal raises `cinch_unicode.CinchError` in Python and is `Err(Error { code })` in Rust. The `is_` functions
refuse nothing: bytes that are not UTF-8 are in no form, so they give 0.

## Licence

Apache-2.0 for the code and Unicode-3.0 for the table made from Unicode's data files. Both texts are in the
package. Not affiliated with or endorsed by Unicode, Inc. or the Cinch project.
