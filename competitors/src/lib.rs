//! The unicode-normalization crate's side of compare.cinch. Its forms are iterators, which no route
//! can hold, so each is collected into a String here, one call through the route a case.
pub mod clocks;

use unicode_normalization::UnicodeNormalization;

/// The rounds a launch makes: `PORTBENCH_ROUNDS`, else `default`.
pub fn rounds(default: i64) -> i64 {
    clocks::portbench_rounds(default)
}

pub fn nfc(text: &str) -> String {
    text.nfc().collect()
}

pub fn nfd(text: &str) -> String {
    text.nfd().collect()
}

pub fn nfkc(text: &str) -> String {
    text.nfkc().collect()
}

pub fn is_nfc(text: &str) -> i64 {
    i64::from(unicode_normalization::is_nfc(text))
}
