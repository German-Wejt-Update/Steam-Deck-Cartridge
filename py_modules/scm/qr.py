"""0.3.9: QR-код для «Ввести ключ с телефона» — свой кодировщик без сторонних пакетов (ничего не ставим).

Байтовый режим, уровень коррекции M, версии 1–10 (адрес вида http://192.168.1.23:41234/abcd2345 — версия 3).
encode(text) → список строк матрицы [[0/1]] без рамки; рисует фронтенд (SVG). Проверено сверкой с qrencode
(tests/test_keyserver.py: та же маска → матрица бит в бит).
"""

# (всего кодовых слов, байт коррекции на блок, [(блоков, байт данных в блоке), …]) — уровень M
_M = {
    1: (26, 10, [(1, 16)]), 2: (44, 16, [(1, 28)]), 3: (70, 26, [(1, 44)]), 4: (100, 18, [(2, 32)]),
    5: (134, 24, [(2, 43)]), 6: (172, 16, [(4, 27)]), 7: (196, 18, [(4, 31)]),
    8: (242, 22, [(2, 38), (2, 39)]), 9: (292, 22, [(3, 36), (2, 37)]), 10: (346, 26, [(4, 43), (1, 44)]),
}
_ALIGN = {1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30], 6: [6, 34], 7: [6, 22, 38], 8: [6, 24, 42],
          9: [6, 26, 46], 10: [6, 28, 50]}
_REMAINDER = {1: 0, 2: 7, 3: 7, 4: 7, 5: 7, 6: 7, 7: 0, 8: 0, 9: 0, 10: 0}
_ECL_M = 0                                     # биты уровня в формате: L=1, M=0, Q=3, H=2

# GF(256), многочлен 0x11D
_EXP = [0] * 512
_LOG = [0] * 256
_x = 1
for _i in range(255):
    _EXP[_i] = _x
    _LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    _EXP[_i] = _EXP[_i - 255]


def _gmul(a, b):
    return 0 if a == 0 or b == 0 else _EXP[_LOG[a] + _LOG[b]]


def _rs_ec(data, n):
    gen = [1]
    for i in range(n):                         # ∏ (x − α^i)
        nxt = [0] * (len(gen) + 1)
        for j, c in enumerate(gen):
            nxt[j] ^= c
            nxt[j + 1] ^= _gmul(c, _EXP[i])
        gen = nxt
    rem = [0] * n
    for b in data:
        f = b ^ rem[0]
        rem = rem[1:] + [0]
        for j in range(n):
            rem[j] ^= _gmul(gen[j + 1], f)
    return rem


class TooLong(ValueError):
    pass


def _codewords(data: bytes):
    for ver in range(1, 11):
        total, ecn, groups = _M[ver]
        cap = sum(c * d for c, d in groups)
        cbits = 8 if ver < 10 else 16
        if 4 + cbits + 8 * len(data) <= cap * 8:
            break
    else:
        raise TooLong("qr_too_long")
    bits = []

    def put(v, n):
        bits.extend((v >> (n - 1 - i)) & 1 for i in range(n))
    put(0b0100, 4)
    put(len(data), cbits)
    for b in data:
        put(b, 8)
    put(0, min(4, cap * 8 - len(bits)))
    while len(bits) % 8:
        bits.append(0)
    cw = [int("".join(map(str, bits[i:i + 8])), 2) for i in range(0, len(bits), 8)]
    pad = 0xEC
    while len(cw) < cap:
        cw.append(pad)
        pad ^= 0xEC ^ 0x11
    blocks, k = [], 0
    for cnt, dn in groups:
        for _ in range(cnt):
            blocks.append(cw[k:k + dn])
            k += dn
    ecs = [_rs_ec(b, ecn) for b in blocks]
    out = []
    for i in range(max(len(b) for b in blocks)):
        out.extend(b[i] for b in blocks if i < len(b))
    for i in range(ecn):
        out.extend(e[i] for e in ecs)
    assert len(out) == total
    return ver, out


def _bit(v, i):
    return (v >> i) & 1


class _Matrix:
    def __init__(self, ver):
        self.ver = ver
        self.n = 17 + 4 * ver
        self.m = [[0] * self.n for _ in range(self.n)]
        self.fn = [[False] * self.n for _ in range(self.n)]

    def set(self, x, y, v):                    # x — столбец, y — строка
        self.m[y][x] = 1 if v else 0
        self.fn[y][x] = True

    def functions(self):
        n = self.n
        for i in range(n):
            self.set(6, i, i % 2 == 0)
            self.set(i, 6, i % 2 == 0)
        for cx, cy in ((3, 3), (n - 4, 3), (3, n - 4)):
            for dy in range(-4, 5):
                for dx in range(-4, 5):
                    x, y = cx + dx, cy + dy
                    if 0 <= x < n and 0 <= y < n:
                        d = max(abs(dx), abs(dy))
                        self.set(x, y, d not in (2, 4))
        al = _ALIGN[self.ver]
        for i, a in enumerate(al):
            for j, b in enumerate(al):
                if (i == 0 and j == 0) or (i == 0 and j == len(al) - 1) or (i == len(al) - 1 and j == 0):
                    continue
                for dy in range(-2, 3):
                    for dx in range(-2, 3):
                        self.set(a + dx, b + dy, max(abs(dx), abs(dy)) != 1)
        self.format(0)                           # резерв мест формата (значения перепишутся)
        if self.ver >= 7:
            rem = self.ver
            for _ in range(12):
                rem = (rem << 1) ^ ((rem >> 11) * 0x1F25)
            bits = self.ver << 12 | rem
            for i in range(18):
                a, b = n - 11 + i % 3, i // 3
                self.set(a, b, _bit(bits, i))
                self.set(b, a, _bit(bits, i))

    def format(self, mask):
        n = self.n
        data = _ECL_M << 3 | mask
        rem = data
        for _ in range(10):
            rem = (rem << 1) ^ ((rem >> 9) * 0x537)
        bits = (data << 10 | rem) ^ 0x5412
        for i in range(6):
            self.set(8, i, _bit(bits, i))
        self.set(8, 7, _bit(bits, 6))
        self.set(8, 8, _bit(bits, 7))
        self.set(7, 8, _bit(bits, 8))
        for i in range(9, 15):
            self.set(14 - i, 8, _bit(bits, i))
        for i in range(8):
            self.set(n - 1 - i, 8, _bit(bits, i))
        for i in range(8, 15):
            self.set(8, n - 15 + i, _bit(bits, i))
        self.set(8, n - 8, 1)                    # «тёмный модуль»

    def place(self, cw):
        n, i, total = self.n, 0, len(cw) * 8
        right = n - 1
        while right >= 1:
            if right == 6:
                right = 5
            for vert in range(n):
                for j in range(2):
                    x = right - j
                    up = ((right + 1) & 2) == 0
                    y = n - 1 - vert if up else vert
                    if not self.fn[y][x] and i < total:
                        self.m[y][x] = _bit(cw[i >> 3], 7 - (i & 7))
                        i += 1
            right -= 2


_MASKS = [
    lambda i, j: (i + j) % 2 == 0,
    lambda i, j: i % 2 == 0,
    lambda i, j: j % 3 == 0,
    lambda i, j: (i + j) % 3 == 0,
    lambda i, j: (i // 2 + j // 3) % 2 == 0,
    lambda i, j: (i * j) % 2 + (i * j) % 3 == 0,
    lambda i, j: ((i * j) % 2 + (i * j) % 3) % 2 == 0,
    lambda i, j: ((i + j) % 2 + (i * j) % 3) % 2 == 0,
]
_P1 = [1, 0, 1, 1, 1, 0, 1, 0, 0, 0, 0]
_P2 = _P1[::-1]


def _penalty(m):
    n = len(m)
    s = 0
    lines = m + [list(c) for c in zip(*m)]
    for ln in lines:
        run, prev = 0, None
        for v in ln:
            if v == prev:
                run += 1
            else:
                if run >= 5:
                    s += 3 + run - 5
                run, prev = 1, v
        if run >= 5:
            s += 3 + run - 5
        for k in range(n - 10):
            w = ln[k:k + 11]
            if w == _P1 or w == _P2:
                s += 40
    for y in range(n - 1):
        for x in range(n - 1):
            if m[y][x] == m[y][x + 1] == m[y + 1][x] == m[y + 1][x + 1]:
                s += 3
    dark = sum(map(sum, m))
    k = abs(dark * 20 - n * n * 10) // (n * n)
    return s + k * 10


def encode(text: str, mask=None):
    """→ (матрица строк 0/1, маска). mask=None — лучшая по штрафам (как в стандарте)."""
    ver, cw = _codewords(text.encode("utf-8"))
    best = None
    for mk in (range(8) if mask is None else [mask]):
        q = _Matrix(ver)
        q.functions()
        q.place(cw)
        f = _MASKS[mk]
        for y in range(q.n):
            for x in range(q.n):
                if not q.fn[y][x] and f(y, x):
                    q.m[y][x] ^= 1
        q.format(mk)
        p = _penalty(q.m)
        if best is None or p < best[0]:
            best = (p, q.m, mk)
    return best[1], best[2]
