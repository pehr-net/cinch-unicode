"""Write cases.json, the calls made from Rust and Python and the answer each must give:

    python3 -I conformance/route_cases.py

The answers are those of Python's own `unicodedata`, another implementation; every character used
was in Unicode by its version, 16.0, and Unicode promises such answers never change.
"""
import hashlib
import json
import os
import unicodedata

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
NOT_UTF8 = {'cut-short': 'e282', 'surrogate': 'eda080', 'overlong': 'c0af', 'stray': '61ff'}


def main():
    cases = []
    for name, text in TEXTS.items():
        arg = [{'hex': text.encode().hex()}]
        for form in FORMS:
            want = unicodedata.normalize(form.upper(), text)
            cases.append({'name': f'{form}/{name}', 'export': form, 'args': arg, 'output_len': len(want.encode()),
                          'output_sha256': hashlib.sha256(want.encode()).hexdigest()})
            cases.append({'name': f'is-{form}/{name}', 'export': f'is_{form}', 'args': arg, 'returns': int(want == text)})
    for name, raw in NOT_UTF8.items():
        for form in FORMS:
            cases.append({'name': f'{form}/{name}', 'export': form, 'args': [{'hex': raw}], 'error': 1})
            cases.append({'name': f'is-{form}/{name}', 'export': f'is_{form}', 'args': [{'hex': raw}], 'returns': 0})
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'routes', 'cases.json')
    with open(out, 'w', encoding='utf-8') as f:
        f.write('{"answers_from": "conformance/route_cases.py: Python\'s unicodedata", "cases": [\n'
                + ',\n'.join('  ' + json.dumps(c) for c in cases) + '\n]}\n')
    print(f'{len(cases)} cases')


if __name__ == '__main__':
    main()
