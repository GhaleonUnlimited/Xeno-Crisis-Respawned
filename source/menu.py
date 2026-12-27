"""Ultra Hard as a third choice on Options > Difficulty.  The hooks that make up Ultra Hard are written to RAM when
it is chosen and restored when it is not.  Room for this: a block appended to the program, which a boot stub moves
above the program's variables (into what was the bottom of the heap) before those variables are cleared."""
import struct
from items import Asm
BASE, SIZE = 0x8C010000, 9048332
SRC = BASE + SIZE                                  # where the appended block is loaded: the start of BSS
DEST, FLAG, TABLE = 0x8C906800, 0x8C90697C, 0x8C906980
HEAP_OLD, HEAP_NEW = 0x8C9067FC, 0x8C908000
MEMSET, MEMSET_LIT, HEAP_LIT = 0x8C0A13A4, 0x8C07B02C, 0x8C07D5C8
MODE, TOGGLE = 0x8C8F8123, 0x8C03AC30               # 0 easy, 1 hard; the code that steps it in Options

def code(words):
    a = Asm(DEST)
    # ---- boot: called where the program clears its variables; r4-r6 and pr belong to that call
    a.li(1, SRC); a.li(2, DEST); a.li(3, words)
    a.L('copy'); a.w(0x6016); a.w(0x2202); a.w(0x02B3); a.addi(2, 4); a.w(0x4310); a.bf('copy')
    a.li(1, 'resume'); a.jmp(1); a.nop()
    a.L('resume'); a.li(1, MEMSET); a.jmp(1); a.nop()
    # ---- the Difficulty row was stepped: easy -> hard -> ultra hard -> easy.  Returns r2 = &MODE
    a.L('cycle'); a.pushpr()
    a.li(2, MODE); a.li(3, FLAG); a.w(0x6120); a.w(0x6430); a.mi(5, 1)           # r1 = mode, r4 = ultra
    a.tst(1, 1); a.bf('hard'); a.mi(1, 1); a.mi(4, 0); a.bra('set'); a.nop()
    a.L('hard'); a.tst(4, 4); a.bf('wrap'); a.mi(4, 1); a.bra('set'); a.nop()
    a.L('wrap'); a.mi(1, 0); a.mi(4, 0)
    a.L('set'); a.sb(1, 2); a.sb(4, 3); a.push(2)
    # ---- write the chosen words (r4: 0 = normal, 1 = ultra), then make the instruction cache see them
    a.li(1, TABLE); a.ll(1, 2); a.addi(1, 4)
    a.L('next'); a.w(0x6016); a.w(0x6316); a.w(0x6516); a.tst(4, 4); a.bt('put'); a.mr(5, 3)
    a.L('put'); a.sl(3, 0); a.w(0x00B3); a.w(0x4210); a.bf('next')
    a.li(1, 'p2'); a.jsr(1); a.nop()
    a.pop(2); a.poppr(); a.rts(); a.nop()
    # ---- must run uncached: invalidate the instruction cache
    a.L('flush'); a.li(1, 0xFF00001C); a.ll(1, 0); a.li(2, 0x800); a.w(0x200B | 0 << 8 | 2 << 4); a.sl(0, 1)
    for _ in range(8): a.nop()
    a.rts(); a.nop()
    flush = a.lab['flush']
    a.lab['p2'] = flush | 0x20000000
    b = a.finish()
    assert DEST + len(b) <= FLAG, len(b)
    return b, a.lab

def build(normal, ultra, t14, t34, extra=b'', extra_at=0):
    """normal, ultra: program images (bytearray, SIZE long).  Returns the new image to put on the disc."""
    u32 = lambda d, a: struct.unpack_from('<I', d, a-BASE)[0]
    entries = {}
    for o in range(0, SIZE - 3, 4):
        if normal[o:o+4] != ultra[o:o+4]: entries[BASE+o] = [bytes(normal[o:o+4]), bytes(ultra[o:o+4])]
    def change(a, data, which):                      # which: 0 = the normal value, 1 = the ultra value
        for k, byte in enumerate(data):
            w = (a+k) & ~3
            e = entries.setdefault(w, [bytes(normal[w-BASE:w-BASE+4]), bytes(ultra[w-BASE:w-BASE+4])])
            v = bytearray(e[which]); v[(a+k) & 3] = byte; e[which] = bytes(v)
    # ---- EASY / HARD / ULTRA HARD in all eight languages.  The screen is not cleared when the choice changes,
    # so every one is padded on the left to ten characters and overwrites the last.
    text, patches = [], []
    for k in range(8):
        t, n = u32(normal, t14 + 4*k), u32(normal, t34 + 4*k)
        for i, off in enumerate((0x14C, 0x150)):
            at = u32(normal, t + off) - BASE
            word = bytes(normal[at:normal.index(0, at)])
            assert len(word) <= 10 and normal[n+83+i-BASE] == len(word), (k, word, normal[n+83+i-BASE])
            pad = b' '*(10-len(word)) + word
            patches.append((t+off, pad, b'ULTRA HARD' if i else pad, n+83+i))
    for _, a, b, _ in patches:
        for x in (a, b):
            if x not in text: text.append(x)
    count = len(set(entries) | {p[0] for p in patches} | {p[3] & ~3 for p in patches})
    strat = TABLE + 4 + 12*count
    addr = {x: strat + 11*i for i, x in enumerate(text)}
    for at, a, b, length in patches:
        for which, x in ((0, a), (1, b)):
            change(at, struct.pack('<I', addr[x]), which); change(length, bytes([10]), which)
    assert len(entries) == count
    table = struct.pack('<I', count) + b''.join(struct.pack('<I', a) + n + u for a, (n, u) in sorted(entries.items()))
    name = b''.join(x + b'\0' for x in text)
    name += bytes(-len(name) % 4)
    assert strat + len(name) <= extra_at
    extra += bytes(-len(extra) % 4)
    words = (extra_at + len(extra) - DEST) // 4
    b, lab = code(words)
    blob = b + bytes(FLAG - DEST - len(b)) + bytes(4) + table + name
    blob += bytes(extra_at - DEST - len(blob)) + extra
    assert DEST + len(blob) <= HEAP_NEW
    assert len(blob) == words*4 and len(blob) <= 0x10000, len(blob)
    for a, (n, u) in entries.items():                # the program starts in the normal state
        normal[a-BASE:a-BASE+4] = n
    image = bytearray(normal)
    def put(a, old, new):
        assert image[a-BASE:a-BASE+len(old)] == old, (hex(a), image[a-BASE:a-BASE+len(old)].hex())
        image[a-BASE:a-BASE+len(new)] = new
    p = lambda v: struct.pack('<I', v)
    put(MEMSET_LIT, p(MEMSET), p(SRC))
    put(HEAP_LIT, p(HEAP_OLD), p(HEAP_NEW))
    i = struct.unpack_from('<H', image, TOGGLE-BASE)[0]; assert i >> 8 == 0xD2
    lit = (TOGGLE & ~3) + 4 + 4*(i & 255)
    users = [a for a in range(lit-1024, lit, 2) if struct.unpack_from('<H', image, a-BASE)[0] >> 12 == 0xD
             and (a & ~3) + 4 + 4*(image[a-BASE]) == lit]
    assert users == [TOGGLE], [hex(a) for a in users]
    put(lit, p(MODE), p(lab['cycle']))
    put(TOGGLE+2, bytes(image[TOGGLE+2-BASE:TOGGLE+12-BASE]),     # jsr @r2; nop; bra 8C03AC46; nop
        struct.pack('<5H', 0x420B, 0x0009, 0x0009, 0xA000 | (0x8C03AC46 - (TOGGLE+8) - 4) // 2, 0x0009))
    print('menu block', len(blob), 'bytes,', count, 'switched words')
    # grow by exactly 64 KiB: the Dreamcast scramble is seeded with the low 16 bits of the size, so this keeps
    # all but the last few KiB of the program where they were on the disc (small IPS/xdelta patches)
    return image + blob + bytes(0x10000 - len(blob))
