"""Judge the port's four normalization forms (conformance.cinch):

    python3 -I conformance/judge.py PROGRAM NormalizationTest.txt WORK_DIR

  a. every line of Unicode's NormalizationTest.txt, all 20 of the equalities its header states;
  b. every other code point, which its header says no form may change;
  c. lines of random characters, against Python's own `unicodedata`, which is another implementation.
     Only characters its Unicode version has are used: Unicode promises those never change.

Each is judged line by line, and once more with all lines as one string. Prints a count for each
and the first failures; exits 0 when nothing failed.
"""
import os
import random
import subprocess
import sys
import unicodedata

FORMS = ('nfc', 'nfd', 'nfkc', 'nfkd')
# The columns each form of columns 1 to 5 must equal, by the file's header.
EXPECT = {'nfc': (2, 2, 2, 4, 4), 'nfd': (3, 3, 3, 5, 5), 'nfkc': (4,) * 5, 'nfkd': (5,) * 5}


def test_lines(path):
    """(column, {form: expected}) of each of the five columns of each line, and Part 1's characters."""
    part, part1, out, count = '', set(), [], 0
    with open(path, encoding='utf-8') as f:
        for line in f:
            if line.startswith('@'):
                part = line.split()[0]
            elif line.strip() and not line.startswith('#'):
                c = [''.join(chr(int(x, 16)) for x in q.split()) for q in line.split(';')[:5]]
                count += 1
                if part == '@Part1':
                    part1.add(c[0])
                out += [(c[i], {f: c[EXPECT[f][i] - 1] for f in FORMS}) for i in range(5)]
    return out, part1, count


def random_lines(rng, n):
    """Lines that mix marks of many classes, characters that decompose and compose, Hangul and others;
    one in fifty carries a run of 17 to 400 marks."""
    known = [chr(c) for c in range(0xA0, 0x110000) if unicodedata.category(chr(c)) not in ('Cn', 'Cs', 'Co')]
    marks = [c for c in known if unicodedata.combining(c)]
    moved = [c for c in known if unicodedata.decomposition(c)]
    letters = [chr(c) for c in (*range(0x20, 0x7F), *range(0x1100, 0x1113), *range(0x1161, 0x1176), *range(0x11A8, 0x11C3))]
    syllables = [chr(c) for c in range(0xAC00, 0xD7A4)]
    pools = (marks, marks, marks, moved, moved, letters, letters, syllables, known)
    out = []
    for i in range(n):
        s = [rng.choice(rng.choice(pools)) for _ in range(rng.randint(1, 24))]
        if i % 50 == 0:
            s += [rng.choice(marks) for _ in range(rng.randint(17, 400))]
        out.append(''.join(s))
    return [(s, {f: unicodedata.normalize(f.upper(), s) for f in FORMS}) for s in out]


def main():
    program, test, work = sys.argv[1:4]
    os.makedirs(work, exist_ok=True)
    listed, part1, count = test_lines(test)
    others = [chr(c) for c in range(0x110000) if not 0xD800 <= c < 0xE000 and c != 10 and chr(c) not in part1]
    seed = 20261225
    groups = [(f'NormalizationTest, {count} lines of 5 columns', listed),
              ('every other code point', [(c, dict.fromkeys(FORMS, c)) for c in others]),
              (f'random lines against unicodedata {unicodedata.unidata_version}, seed {seed}',
               random_lines(random.Random(seed), 20000))]
    bad = 0
    for g, (name, cases) in enumerate(groups):
        path, out = f'{work}/in{g}', f'{work}/out{g}'
        with open(path, 'w', encoding='utf-8', newline='') as f:
            f.write('\n'.join(c for c, _ in cases))
        subprocess.run([program, path, out], check=True, timeout=600)
        for form in FORMS:
            want = [w[form] for _, w in cases]
            got = {}
            for kind in ('lines', 'whole', 'is'):
                with open(f'{out}.{form}.{kind}', encoding='utf-8', newline='') as f:
                    got[kind] = f.read()
            lines = got['lines'].split('\n')
            wrong = [i for i, w in enumerate(want) if i >= len(lines) or lines[i] != w]
            said = ''.join('1' if c == w else '0' for (c, _), w in zip(cases, want))
            misjudged = sum(a != b for a, b in zip(said, got['is'])) + abs(len(said) - len(got['is']))
            whole = got['whole'] == '\n'.join(want)
            extra = len(lines) - len(want)
            print(f'{name}, {form}: {len(want) - len(wrong)} of {len(want)} right, is-normalized wrong {misjudged}, '
                  f'as one string {"right" if whole else "WRONG"}' + (f', {extra} lines too many' if extra else ''))
            for i in wrong[:3]:
                print('  ', *(' '.join(f'{ord(c):04X}' for c in s) for s in (cases[i][0], '->', lines[i] if i < len(lines) else '', 'want', want[i])))
            bad += len(wrong) + misjudged + (not whole) + abs(extra)
    print('conformance: ' + ('all right' if not bad else f'{bad} failures'))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
