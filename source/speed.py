"""Ultra Hard: area 3's boss (area 2's) updates 30% more often, and takes area 2's boss name.
The routine lives in what was left of the first licence-text header (the full licence ships with the release)."""
import struct
from sh4 import d, BASE, u16, u32
CODE, ACC, END = 0x8C8A9A94, 0x8C8A9A91, 0x8C8A9AE0
UPDATE, STAGE, SLOT42 = 0x8C06AB50, 0x8C8F80E0, 0x8C8D5004

def assemble():
    lits = [UPDATE, STAGE, SLOT42, CODE, ACC]
    base = CODE + 28*2
    def L(i, reg, lit): return 0xD000 | reg << 8 | (base + 4*lits.index(lit) - ((CODE + 2*i) & ~3) - 4) // 4
    def br(op, i): return op << 8 | (25 - i - 2)             # to the exit at instruction 25
    w = [0x4F22, L(1, 0, UPDATE), 0x400B, 0x0009,            # run the boss once
         L(4, 1, STAGE), 0x6010, 0x8802, br(0x8B, 7),        # only in area 3
         L(8, 1, SLOT42), 0x6112, 0x511B, L(11, 0, CODE), 0x3100, br(0x8B, 13),   # and only if it is still alive
         L(14, 1, ACC), 0x6010, 0x704D, 0x2100, 0x600C, 0xE24D, 0x3022, br(0x89, 21),  # 77 times in 256 ...
         L(22, 0, UPDATE), 0x400B, 0xE42A,                   # ... run it a second time (it lives in slot 42)
         0x4F26, 0x000B, 0x0009]
    assert len(w) == 28
    code = struct.pack('<28H', *w) + struct.pack('<5I', *lits)
    assert CODE + len(code) == END
    return code

def patches():
    """{address: (old hex, new hex)}"""
    old = lambda a, n: d[a-BASE:a-BASE+n].hex()
    assert d[0x8C8A9A90-BASE:0x8C8A9A90-BASE+9] == b'Copyright'
    cur = bytearray(d[0x8C8A9A90-BASE:END-BASE]); cur[0x8C8A9AD8 - 0x8C8A9A90] = 0   # already cut there by the release
    new = bytes([0, 0]) + cur[2:4] + assemble()
    p = {0x8C8A9A90: (cur.hex(), new.hex())}
    # the boss intro installs UPDATE through one literal
    i = u16(0x8C06B6FE); assert i >> 12 == 0xD
    lit = (0x8C06B6FE & ~3) + 4 + 4*(i & 255); assert u32(lit) == UPDATE
    p[lit] = (old(lit, 4), struct.pack('<I', CODE).hex())
    # every language's boss-name table: entry 2 (area 3, blank) gets area 2's
    viper, shima = (BASE + d.find(s) for s in (b'DEATH VIPER\0', b'SHIMA\0'))
    at = d.find(struct.pack('<2I', shima, viper)); n = 0
    while at >= 0:
        e = BASE + at + 8; assert d[u32(e)-BASE:u32(e)-BASE+5] == b'NONE\0', hex(e)
        p[e] = (old(e, 4), struct.pack('<I', viper).hex()); n += 1
        at = d.find(struct.pack('<2I', shima, viper), at + 1)
    assert n == 8, n
    for k in range(8):                                        # the same tables' name lengths, used to centre the text
        t = u32(0x8C187D34 + 4*k)
        assert d[t+33-BASE] == 4, (k, d[t+33-BASE])
        p[t+33] = ('04', d[t+32-BASE:t+33-BASE].hex())
    return p
