"""Short byte strings that find mistakes in a UTF-8 reader, for every port that reads UTF-8.

    from utf8_strings import short_strings, broken

`short_strings()`: every string of up to two bytes, and every string of three and four over EDGES, the bytes
at which UTF-8's rules change. The choice of edges is cinch-encoding's. Most are malformed; which are is for the
reader's judge to say.
`broken`: one malformed string of each kind, by name.
"""
import itertools

EDGES = bytes([0x00, 0x41, 0x7F, 0x80, 0x8F, 0x90, 0x9F, 0xA0, 0xBF, 0xC0, 0xC1, 0xC2, 0xDF, 0xE0, 0xE1, 0xEC,
               0xED, 0xEE, 0xEF, 0xF0, 0xF1, 0xF3, 0xF4, 0xF5, 0xFF])

broken = {
    'cut-1-of-2': 'c3', 'cut-1-of-3': 'e2', 'cut-2-of-3': 'e282', 'cut-1-of-4': 'f0', 'cut-2-of-4': 'f09f',
    'cut-3-of-4': 'f09f98', 'cut-mark': 'cc', 'stray-80': '80', 'stray-bf': 'bf', 'never-fe': 'fe', 'never-ff': 'ff',
    'overlong-nul': 'c080', 'overlong-2': 'c1bf', 'overlong-3': 'e09fbf', 'overlong-4': 'f08fbfbf',
    'surrogate-first': 'eda080', 'surrogate-last': 'edbfbf', 'surrogate-pair': 'eda0bdedb880',
    'above-10ffff': 'f4908080', 'above-13ffff': 'f5808080', 'five-bytes': 'f888808080',
}


def short_strings(longest=4):
    for k in range(longest + 1):
        for t in itertools.product(range(256) if k <= 2 else EDGES, repeat=k):
            yield bytes(t)
