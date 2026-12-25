"""Judge the port's four normalization forms (conformance.cinch):

    python3 -I conformance/judge.py PROGRAM NormalizationTest.txt WORK_DIR

  a. every line of Unicode's NormalizationTest.txt, all 20 of the equalities its header states;
  b. every other code point, which its header says no form may change;
  c. lines of random characters, against Python's own `unicodedata`, which is another implementation.
     Only characters its Unicode version has are used: Unicode promises those never change.

  d. bytes that may not be UTF-8: each of utf8_strings' short strings alone, and those of up to two bytes and
     the named ones before, between and after a letter and its mark, and at 130 places in a longer text, against
     Python's own decoder;
  e. hostile texts, of 100,000 and 200,000 characters: marks in the worst order for sorting, runs just past the
     length at which the sort changes, one mark repeated, and the characters that grow most. The answers are
     judged, and so are the instructions, by callgrind: twice the text may take 2.2 times as many at most, so
     work that grows with the square of the length fails.

a to c are judged line by line, and once more with all lines as one string. Prints a count for each and the
first failures; exits 0 when nothing failed. Given a fourth argument, writes the counts there as
conformance/result.json holds them: a case is one text in one form, and passes when the answer and what
`is-normalized` says of the text are both right.
"""
import datetime
import json
import os
import random
import re
import subprocess
import sys
import unicodedata
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from utf8_strings import broken, short_strings  # noqa: E402 -- python3 -I leaves the script's own directory off the path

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


def byte_cases():
    """(form number, bytes), as the program's `bytes` takes them."""
    around = (('', 'e\u0301'), ('e', '\u0301'), ('e\u0301', ''))
    for s in short_strings():
        yield 0, s
    for s in (*short_strings(2), *map(bytes.fromhex, broken.values())):
        for a, b in around:
            for form in range(4):
                yield form, a.encode() + s + b.encode()
    # Every place in a block of up to 64 bytes, and across the edge of the next, as a vector reader meets them.
    whole = [c.encode() for c in ('\u0301', '\u00e9', '\uac01', '\ufdfa', '\U0001d160')]
    for s in (*map(bytes.fromhex, broken.values()), *whole):
        for before in range(130):
            for after in (0, 70):
                yield 0, b'a' * before + s + b'a' * after


def judge_bytes(program, work):
    cases = list(byte_cases())
    path, out = f'{work}/bytes', f'{work}/bytes.out'
    with open(path, 'wb') as f:
        f.writelines(bytes([form]) + len(b).to_bytes(3, 'little') + b for form, b in cases)
    subprocess.run([program, 'bytes', path, out], check=True, timeout=600)
    with open(out, 'rb') as f:
        got = f.read()
    at, wrong, refused, newer = 0, [], 0, 0
    for form, b in cases:
        said, n = got[at] if at < len(got) else None, int.from_bytes(got[at + 1:at + 4], 'little')
        answer = got[at + 4:at + 4 + n]
        at += 4 + n
        try:
            text = b.decode('utf-8')
        except UnicodeDecodeError:
            refused += 1
            ok = said == 0 and not answer
        else:
            if any(unicodedata.category(c) == 'Cn' for c in text):
                newer += 1     # perhaps a character of a later Unicode: only that it is accepted is judged
                ok = said in (1, 2)
            else:
                want = unicodedata.normalize(FORMS[form].upper(), text)
                ok = answer == want.encode() and said == (2 if want == text else 1)
        if not ok:
            wrong.append((form, b, said, answer))
    print(f'bytes: {len(cases) - len(wrong)} of {len(cases)} right; {refused} are not UTF-8, {newer} are judged on that alone')
    for form, b, said, answer in wrong[:5]:
        print('  ', FORMS[form], b.hex(' '), '-> said', said, answer.hex(' '))
    whole = at == len(got)
    return {'passed': (len(cases) - len(wrong)) if whole else 0, 'total': len(cases)}


def hostile(n):
    """Texts of about n characters, by name, each with the same characters in the order normalizing puts them."""
    one = {}
    for c in range(0x300, 0x20000):
        if unicodedata.combining(chr(c)) and not unicodedata.decomposition(chr(c)):
            one.setdefault(unicodedata.combining(chr(c)), chr(c))
    down = [one[k] for k in sorted(one, reverse=True)]
    order = lambda marks: ''.join(sorted(marks, key=unicodedata.combining))
    each = n // len(down)
    reverse = ''.join(m * each for m in down)
    cycle = ''.join(down) * each
    run = ''.join(down[:17])
    runs = n // 18
    texts = {'marks, classes falling': ('a' + reverse, 'a' + order(reverse)),
             'marks, classes falling again and again': ('a' + cycle, 'a' + order(cycle)),
             'runs of 17 marks': (('a' + run) * runs, ('a' + order(run)) * runs),
             'one mark repeated': ('a' + '\u0301' * n,) * 2}
    for name, c in (('U+FDFA', '\ufdfa'), ('U+1D160', '\U0001d160'), ('U+1F82', '\u1f82'), ('U+0390', '\u0390'), ('U+AC01', '\uac01')):
        texts[f'{name} repeated'] = (c * n,) * 2
    texts['U+1D160 and marks'] = ('\U0001d160\u0323\u0301' * (n // 3),) * 2
    return texts


def instructions(cmd):
    r = subprocess.run(['valgrind', '--tool=callgrind', '--callgrind-out-file=/dev/null', *cmd],
                       capture_output=True, text=True, timeout=900, check=False)
    found = re.search(r'Collected : (\d+)', r.stderr)
    if r.returncode or not found:
        sys.exit(f'{cmd}: exit {r.returncode}\n{r.stderr[-2000:]}')
    return int(found[1])


def judge_hostile_one(program, work, start, number, name, sizes):
    """One text's row and how many of the forms pass; `sizes` holds each length's text and its right order."""
    path, out, said, passed = f'{work}/hostile.{number}', f'{work}/hostile.{number}.out', [], 0
    for form in FORMS:
        took, ok = [], True
        for text, ordered in sizes:
            with open(path, 'w', encoding='utf-8', newline='') as f:
                f.write(text)
            took.append(instructions([program, form, path, out]) - start)
            with open(out, encoding='utf-8', newline='') as f:
                right = f.read() == unicodedata.normalize(form.upper(), ordered)
            if not right:
                said.append(f'{form} WRONG at {len(text)} characters')
                ok = False
        grew = took[1] / took[0]
        said.append(f'{form} {took[1] / len(sizes[1][0]):.0f} a character, {grew:.2f} times for twice the text')
        if grew > 2.2:
            said[-1] += ' TOO MANY'
            ok = False
        passed += ok
    return f'hostile, {name}: ' + '; '.join(said), passed


def judge_hostile(program, work):
    path = f'{work}/hostile'
    with open(path, 'w', encoding='utf-8'):
        pass
    start = instructions([program, 'nfc', path, f'{path}.out'])
    small, large = hostile(100_000), hostile(200_000)
    with ThreadPoolExecutor(len(os.sched_getaffinity(0))) as pool:
        rows = list(pool.map(lambda job: judge_hostile_one(program, work, start, *job),
                             [(i, k, (small[k], large[k])) for i, k in enumerate(small)]))
    for row, _ in rows:
        print(row)
    return {'passed': sum(n for _, n in rows), 'total': len(rows) * len(FORMS)}


def main():
    program, test, work = sys.argv[1:4]
    os.makedirs(work, exist_ok=True)
    listed, part1, count = test_lines(test)
    others = [chr(c) for c in range(0x110000) if not 0xD800 <= c < 0xE000 and c != 10 and chr(c) not in part1]
    seed = 20261225
    with open(test, encoding='utf-8') as f:
        version = f.readline().strip('# \n')     # its first line names the file and its version
    sections, whole_right = {}, 0
    groups = [(f'NormalizationTest, {count} lines of 5 columns', listed),
              ('every other code point', [(c, dict.fromkeys(FORMS, c)) for c in others]),
              (f'random lines against unicodedata {unicodedata.unidata_version}, seed {seed}',
               random_lines(random.Random(seed), 20000))]
    for g, (name, cases) in enumerate(groups):
        passed = 0
        path, out = f'{work}/in{g}', f'{work}/out{g}'
        with open(path, 'w', encoding='utf-8', newline='') as f:
            f.write('\n'.join(c for c, _ in cases))
        subprocess.run([program, 'lines', path, out], check=True, timeout=600)
        for form in FORMS:
            want = [w[form] for _, w in cases]
            got = {}
            for kind in ('lines', 'whole', 'is'):
                with open(f'{out}.{form}.{kind}', encoding='utf-8', newline='') as f:
                    got[kind] = f.read()
            lines = got['lines'].split('\n')
            wrong = [i for i, w in enumerate(want) if i >= len(lines) or lines[i] != w]
            said = ''.join('1' if c == w else '0' for (c, _), w in zip(cases, want))
            misjudged = {i for i, c in enumerate(said) if got['is'][i:i + 1] != c}
            whole = got['whole'] == '\n'.join(want)
            extra = len(lines) - len(want)
            print(f'{name}, {form}: {len(want) - len(wrong)} of {len(want)} right, is-normalized wrong {len(misjudged)}, '
                  f'as one string {"right" if whole else "WRONG"}' + (f', {extra} lines too many' if extra else ''))
            for i in wrong[:3]:
                print('  ', *(' '.join(f'{ord(c):04X}' for c in s) for s in (cases[i][0], '->', lines[i] if i < len(lines) else '', 'want', want[i])))
            passed += len(want) - len(misjudged.union(wrong))
            whole_right += whole and not extra and len(got['is']) == len(want)
        sections[name] = {'passed': passed, 'total': len(cases) * len(FORMS)}
    sections['the same texts, all lines as one string'] = {'passed': whole_right, 'total': len(groups) * len(FORMS)}
    sections['short byte strings, most of them not UTF-8, against Python'] = judge_bytes(program, work)
    sections['hostile texts: the answer, and instructions that grow no faster than the text'] = judge_hostile(program, work)
    passed, total = (sum(x[k] for x in sections.values()) for k in ('passed', 'total'))
    if len(sys.argv) > 4:
        made = {'suite': f"Unicode's {version}, and Python's unicodedata", 'passed': passed, 'total': total,
                'date': datetime.datetime.now(datetime.UTC).date().isoformat(), 'sections': sections}
        if os.environ.get('PORT_COMMIT'):
            made['port_commit'] = os.environ['PORT_COMMIT']
        with open(sys.argv[4], 'w', encoding='utf-8') as f:
            f.write(json.dumps(made, indent=1) + '\n')
    bad = total - passed
    print('conformance: ' + ('all right' if not bad else f'{bad} failures'))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
