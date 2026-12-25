"""The normalization tables, made from the Unicode Character Database's own files.

    python3 -I tools/unicode_tables.py UCD_DIR            write unicode/normalization-data.cinch
    python3 -I tools/unicode_tables.py UCD_DIR --check    compare it with what would be written
    python3 -I tools/unicode_tables.py --form             check only that the file is data (below)

--origin TEXT states another origin in the module's header, and is needed whenever UCD_DIR does not hold
Unicode's own files. UCD_DIR holds UnicodeData.txt, CompositionExclusions.txt and DerivedNormalizationProps.txt of the
version upstream.json pins. The module written holds named string constants and nothing else: no
function, no type but String. `form` refuses any other line, whoever wrote it.

A string must be UTF-8, so numbers are kept 7 bits to a byte, least significant first. The layout,
which unicode/lookup.cinch and unicode/normalization.cinch read:

    top      1 byte for each 256 code points: a block of `mid`. Code points past its end have block 0.
    mid      blocks of 32 entries of 2 bytes, one for each 8 code points: a block of `leaf`. Block 0 is
             all 0.
    leaf     blocks of 8 entries of 2 bytes, one for each code point: a record. Block 0 is all 0.
    records  8 bytes each: combining class and flags (2), canonical text offset (2) and length (1),
             compatibility text offset (2) and length (1). Record 0 is a character nothing happens to.
             A length of 0 means the character stands for itself.
             Flags: 1 (bit 8) the character is in no NFC text; 2 (bit 9) it, or the first
             character of its decomposition, may compose with one before it.
    pool     the full decompositions as UTF-8 text, a text found inside another kept once.
    pairs    9 bytes each: second character (3), first (3), what they compose to (3), sorted by the
             first six bytes read as one little-endian number.

`mid`, `leaf` and `pool` end in SPARE bytes of 0, so that eight bytes can be read at once from any entry.

Hangul syllables are arithmetic, and are not in the tables.
"""
import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'unicode', 'normalization-data.cinch')
N = 0x110000
LEAF, MID, SPARE = 3, 5, 7
S_BASE, S_END, L_BASE, V_BASE, T_BASE = 0xAC00, 0xD7A4, 0x1100, 0x1161, 0x11A7
NAMES = ('top', 'mid', 'leaf', 'records', 'pool', 'pairs')


def rows(path):
    """The fields of each line of a UCD file, comments and blank lines left out."""
    with open(path, encoding='utf-8') as f:
        for line in f:
            line = line.split('#')[0].strip()
            if line:
                yield [x.strip() for x in line.split(';')]


def span(field):
    a, _, b = field.partition('..')
    return range(int(a, 16), int(b or a, 16) + 1)


def version_of(path, name):
    """The version a UCD file's first line states: `# NAME-18.0.0.txt`."""
    with open(path, encoding='utf-8') as f:
        first = f.readline()
    m = re.match(r'# ' + re.escape(name) + r'-(\d+\.\d+\.\d+)\.txt', first)
    if not m:
        sys.exit(f'{path}: its first line does not name its version: {first!r}')
    return m[1]


def read(ucd, want):
    """Combining classes, one-step decompositions, and the composition pairs. UnicodeData.txt states
    no version of its own; the other two must state `want`."""
    for name in ('CompositionExclusions', 'DerivedNormalizationProps'):
        got = version_of(f'{ucd}/{name}.txt', name)
        if got != want:
            sys.exit(f'{name}.txt is Unicode {got}; upstream.json pins {want}')
    ccc, canon, compat = {}, {}, {}
    for f in rows(f'{ucd}/UnicodeData.txt'):
        cp = int(f[0], 16)
        if f[3] != '0':
            ccc[cp] = int(f[3])
        if f[5]:
            tag, _, rest = f[5].rpartition('> ')
            (compat if tag else canon)[cp] = tuple(int(x, 16) for x in rest.split())
    excluded = {cp for f in rows(f'{ucd}/CompositionExclusions.txt') for cp in span(f[0])}
    props = {}
    for f in rows(f'{ucd}/DerivedNormalizationProps.txt'):
        props.setdefault('_'.join(f[1:]) if f[1].endswith('_QC') else f[1], set()).update(span(f[0]))
    return ccc, canon, compat, excluded, props


def full(cp, canon, compat):
    """The whole decomposition of a character, by the one-step mappings given."""
    step = canon.get(cp) or compat.get(cp)
    return [cp] if step is None else [d for c in step for d in full(c, canon, compat)]


def hangul(*spans):
    return {cp for a, b in spans for cp in range(a, b)}


def compose(ccc, canon, compat, excluded, props):
    """The pairs that compose (UAX 15, D114 to D117), held to DerivedNormalizationProps.txt."""
    pairs = {}
    for cp, d in canon.items():
        if len(d) == 2 and cp not in excluded and not ccc.get(cp) and not ccc.get(d[0]):
            if d in pairs:
                sys.exit(f'{d} composes to two characters')
            pairs[d] = cp
    out = set(canon) - set(pairs.values())
    if out != props['Full_Composition_Exclusion'] or out != props['NFC_QC_N']:
        sys.exit('the characters left out of composition are not DerivedNormalizationProps.txt\'s')
    second = {b for _, b in pairs} | hangul((V_BASE, V_BASE + 21), (T_BASE + 1, T_BASE + 28))
    # A composed character whose decomposition begins with such a character may change what is before it too.
    grown = 0
    while grown != len(second):
        grown = len(second)
        second |= {cp for (a, _), cp in pairs.items() if a in second}
    if second != props['NFC_QC_M'] or second != props['NFKC_QC_M']:
        sys.exit('the characters that may compose with one before them are not DerivedNormalizationProps.txt\'s')
    mapped = {cp for cp in set(canon) | set(compat) if full(cp, canon, compat) != full(cp, canon, {})}
    if out | mapped != props['NFKC_QC_N']:
        sys.exit('the characters in no NFKC text are not DerivedNormalizationProps.txt\'s')
    syllables = hangul((S_BASE, S_END))
    if set(canon) | syllables != props['NFD_QC_N'] or set(canon) | syllables | set(compat) != props['NFKD_QC_N']:
        sys.exit('the characters that decompose are not DerivedNormalizationProps.txt\'s')
    return pairs, out, second


def le(value, width):
    if value >> (7 * width):
        sys.exit(f'{value} does not fit {width} bytes of 7 bits')
    return bytes((value >> (7 * i)) & 127 for i in range(width))


def blocks(values, shift):
    """Each distinct block of 2^shift values once, the block of zeros first and the others in order of
    appearance, and the block of each."""
    size = 1 << shift
    zeros = (0,) * size
    seen, index, kept = {zeros: 0}, [], [zeros]
    values = values + [0] * (-len(values) % size)
    for i in range(0, len(values), size):
        b = tuple(values[i:i + size])
        if b not in seen:
            seen[b] = len(kept)
            kept.append(b)
        index.append(seen[b])
    return index, kept


def tables(ccc, canon, compat, pairs, out, second):
    def text(cp, how):
        d = full(cp, canon, how)
        return b'' if d == [cp] else ''.join(map(chr, d)).encode()

    touched = sorted(set(ccc) | set(canon) | set(compat) | second)
    texts = {cp: (text(cp, {}), text(cp, compat)) for cp in touched}
    pool, at = b'', {}
    for t in sorted({t for pair in texts.values() for t in pair}, key=lambda b: (-len(b), b)):
        at[t] = pool.find(t)
        if at[t] < 0:
            at[t] = len(pool)
            pool += t
    records, number, value = [le(0, 8)], {}, [0] * N
    for cp in touched:
        c, k = texts[cp]
        flags = (cp in out) | (cp in second) << 1
        r = le(ccc.get(cp, 0) | flags << 8, 2)
        r += le(at[c] if c else 0, 2) + le(len(c), 1) + le(at[k] if k else 0, 2) + le(len(k), 1)
        if r not in number:
            number[r] = len(records)
            records.append(r)
        value[cp] = number[r]
    index, leaf = blocks(value, LEAF)
    top, mid = blocks(index, MID)
    while top[-1] == 0:
        top.pop()
    keyed = sorted((int.from_bytes(le(b, 3) + le(a, 3), 'little'), le(b, 3) + le(a, 3) + le(c, 3))
                   for (a, b), c in pairs.items())
    spare = bytes(SPARE)
    parts = (b''.join(le(x, 1) for x in top), b''.join(le(x, 2) for b in mid for x in b) + spare,
             b''.join(le(x, 2) for b in leaf for x in b) + spare, b''.join(records), pool + spare, b''.join(r for _, r in keyed))
    return dict(zip(NAMES, (p.decode() for p in parts)))


def literal(text):
    r"""A Cinch string literal: printable ASCII as it is, everything else as \u{...}. `$`, `#` and braces
    are escaped too, so nothing in a table can be read as anything but text."""
    return '"' + ''.join(c if ' ' <= c <= '~' and c not in '"\\{}$#' else f'\\u{{{ord(c):X}}}' for c in text) + '"'


def module(made, version, origin):
    head = [
        '-- DO NOT CHANGE - Autogenerated by tools/unicode_tables.py. Edit upstream.json (the Unicode version) instead.',
        f'-- Unicode {version}, from {origin}.',
        '-- Copyright Unicode, Inc. Used under the Unicode License V3 (LICENSE.unicode).',
        '-- The layout is described in tools/unicode_tables.py.', '',
        'import data/string (String)', '', 'export ' + ', '.join(NAMES), '']
    return '\n'.join(head + [f'{n}: String\n{n} = {literal(made[n])}\n' for n in NAMES])


CONSTANT = re.compile(r'([a-z][a-z0-9-]*) = "(?:[ !%-\[\]-z|~]|\\u\{[0-9A-F]{1,6}\})*"')


def form(path):
    """Refuse a data module with a line that is not a comment, the String import, the export list, or a
    named string constant and its type."""
    typed = None
    with open(path, encoding='utf-8') as f:
        for number, line in enumerate(f.read().split('\n'), 1):
            m = CONSTANT.fullmatch(line)
            if m and m[1] == typed:
                typed = None
            elif typed is None and re.fullmatch(r'[a-z][a-z0-9-]*: String', line):
                typed = line.split(':')[0]
            elif typed is not None or not (line == '' or line.startswith('-- ') or line == 'import data/string (String)'
                                           or re.fullmatch(r'export [a-z0-9-]+(, [a-z0-9-]+)*', line)):
                sys.exit(f'{path}:{number}: not a named string constant: {line[:80]!r}')
    if typed:
        sys.exit(f'{path}: {typed} has a type and no value')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('ucd', nargs='?', help='directory of the UCD files')
    ap.add_argument('--check', action='store_true', help='write nothing; fail unless the module is what would be written')
    ap.add_argument('--form', action='store_true', help='check only that the module holds string constants')
    ap.add_argument('--origin', default='UnicodeData.txt, CompositionExclusions.txt and DerivedNormalizationProps.txt',
                    help="what the header says the data came from, when UCD_DIR does not hold Unicode's own files")
    ap.add_argument('--out', default=OUT)
    args = ap.parse_args()
    if args.form:
        form(args.out)
        return
    if not args.ucd:
        ap.error('UCD_DIR is needed')
    with open(os.path.join(ROOT, 'upstream.json'), encoding='utf-8') as f:
        urls = [u['url'] for u in json.load(f)['upstreams'].values() if 'unicode.org/Public/' in u.get('url', '')]
    versions = {re.search(r'/Public/([0-9.]+)/', u)[1] for u in urls}
    if len(versions) != 1:
        sys.exit(f'upstream.json pins {len(versions)} Unicode versions; the tables are of one')
    version = versions.pop()
    ccc, canon, compat, excluded, props = read(args.ucd, version)
    pairs, out, second = compose(ccc, canon, compat, excluded, props)
    made = tables(ccc, canon, compat, pairs, out, second)
    text = module(made, version, args.origin)
    if args.check:
        form(args.out)
        with open(args.out, encoding='utf-8') as f:
            if f.read() != text:
                sys.exit(f'{args.out} is not what {args.ucd} makes')
    else:
        with open(args.out, 'w', encoding='utf-8') as f:
            f.write(text)
        form(args.out)
    print(f'{"checked" if args.check else "wrote"} {args.out}: ' + ', '.join(f'{n} {len(made[n].encode())}' for n in NAMES)
          + f', {sum(len(t.encode()) for t in made.values())} bytes in all')


if __name__ == '__main__':
    main()
