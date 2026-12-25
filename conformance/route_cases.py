"""Write cases.json, the calls made from Rust and Python and the answer each must give:

    python3 -I conformance/route_cases.py

The answers are those of Python's own `unicodedata`, another implementation; every character used
was in Unicode by its version, 16.0, and Unicode promises such answers never change.

The long texts, about a million bytes each, go in files of their own beside cases.json.
"""
import hashlib
import json
import os
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from utf8_strings import broken  # noqa: E402 -- python3 -I leaves the script's own directory off the path

FORMS = ('nfc', 'nfd', 'nfkc', 'nfkd')
TEXTS = {
    'empty': '',
    'ascii': 'plain text',
    'composed': 'caf\u00e9 \u00c5ngstr\u00f6m',
    'decomposed': 'cafe\u0301 A\u030angstro\u0308m',
    'compatible': '\ufb01ne \u2460 \uff21\u3392',
    'marks-out-of-order': 'q\u0307\u0323 a\u05ae\u0300\u0301',
    'hangul': '\ud55c\uae00 \u1112\u1161\u11ab\u1100\u1173\u11af',
    'left-out-of-composition': '\u0958\u2adc\U0001d15e',
    'composed-begins-with-second': '\U000113c2\U000113c5',
    'many-marks': 'a' + '\u0301\u0323\u05b0' * 100,
    'longer-than-lent': '\ufdfa' * 100,
}
# Short characters that each decompose, three of the Latin letters and a Hangul syllable of two letters and one of three.
LETTERS = '\u00e9\u00f6\u00f1\uac00\ud55c'
# Marks of the classes 230, 220, 10 and 230, never in order.
MARKS = '\u0301\u0323\u05b0\u0308'
LONG = {
    'long-composed': LETTERS * 85_000,
    'long-decomposed': unicodedata.normalize('NFD', LETTERS) * 45_000,
    'long-marks-that-stay': 'x\u0301' * 340_000,
    'long-compatible': '\u00bc\u00b2' * 250_000,
    'long-run-of-marks': 'a' + MARKS * 125_000,
}
# Around each malformed string of utf8_strings.broken: before a letter and its mark, between them, after them.
PLACES = {'start': ('', 'e\u0301'), 'middle': ('e', '\u0301'), 'end': ('e\u0301', '')}


def in_order(text):
    """The text with each run of combining marks in the order of their classes, equal classes as they were (the
    standard's canonical ordering). unicodedata orders a run by insertion, too slow for the longest one here
    unless the run is in order already; normalizing gives the same answer either way."""
    out, run = [], []
    for c in text:
        if unicodedata.combining(c):
            run.append(c)
        else:
            out += sorted(run, key=unicodedata.combining) + [c]
            run = []
    return ''.join(out + sorted(run, key=unicodedata.combining))


def main():
    routes = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'routes')
    sample = 'a' + MARKS * 500
    assert all(unicodedata.normalize(f.upper(), t) == unicodedata.normalize(f.upper(), in_order(t))
               for f in FORMS for t in [sample, *TEXTS.values()])
    cases = []
    for name, text in (TEXTS | LONG).items():
        arg = [{'hex': text.encode().hex()}]
        if name in LONG:
            arg = [{'file': f'{name}.txt'}]
            with open(os.path.join(routes, f'{name}.txt'), 'wb') as f:
                f.write(text.encode())
        for form in FORMS:
            want = unicodedata.normalize(form.upper(), in_order(text) if name in LONG else text)
            cases.append({'name': f'{form}/{name}', 'export': form, 'args': arg, 'output_len': len(want.encode()),
                          'output_sha256': hashlib.sha256(want.encode()).hexdigest()})
            cases.append({'name': f'is-{form}/{name}', 'export': f'is_{form}', 'args': arg, 'returns': int(want == text)})
    for name, raw in broken.items():
        for place, (before, after) in PLACES.items():
            arg = [{'hex': before.encode().hex() + raw + after.encode().hex()}]
            for form in FORMS if place == 'middle' else FORMS[:1]:
                cases.append({'name': f'{form}/{name}-{place}', 'export': form, 'args': arg, 'error': 1})
                cases.append({'name': f'is-{form}/{name}-{place}', 'export': f'is_{form}', 'args': arg, 'returns': 0})
    with open(os.path.join(routes, 'cases.json'), 'w', encoding='utf-8') as f:
        f.write('{"answers_from": "conformance/route_cases.py: Python\'s unicodedata", "cases": [\n'
                + ',\n'.join('  ' + json.dumps(c) for c in cases) + '\n]}\n')
    print(f'{len(cases)} cases')


if __name__ == '__main__':
    main()
