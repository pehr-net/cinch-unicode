//! The unicode-normalization crate's side of compare.cinch. Its forms are iterators, which no route
//! can hold, so each is collected into a String here, one call through the route a case.
//!
//! The text is a [`Text`], made before the clock starts: a `&str` argument would have its UTF-8 checked
//! by the route inside every timed call. Each form asks the crate's quick check first, as the
//! crate offers it for and as the other two libraries do; a text that is in the form is then copied, where
//! the others hand back the one they were given.
pub mod clocks;

use unicode_normalization::{IsNormalized, UnicodeNormalization, is_nfc_quick, is_nfd_quick, is_nfkc_quick};

/// The rounds a launch makes: `PORTBENCH_ROUNDS`, else `default`.
pub fn rounds(default: i64) -> i64 {
    clocks::portbench_rounds(default)
}

/// A text the crate reads, known to be UTF-8.
pub struct Text(String);

pub fn text(text: &str) -> Text {
    Text(text.to_owned())
}

pub fn nfc(text: &Text) -> String {
    let s = text.0.as_str();
    if is_nfc_quick(s.chars()) == IsNormalized::Yes { s.to_owned() } else { s.nfc().collect() }
}

pub fn nfd(text: &Text) -> String {
    let s = text.0.as_str();
    if is_nfd_quick(s.chars()) == IsNormalized::Yes { s.to_owned() } else { s.nfd().collect() }
}

pub fn nfkc(text: &Text) -> String {
    let s = text.0.as_str();
    if is_nfkc_quick(s.chars()) == IsNormalized::Yes { s.to_owned() } else { s.nfkc().collect() }
}

pub fn is_nfc(text: &Text) -> i64 {
    i64::from(unicode_normalization::is_nfc(&text.0))
}
