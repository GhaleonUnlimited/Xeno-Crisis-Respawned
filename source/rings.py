"""White warning circles: under the shadow of enemies dropping from the ceiling and around the base of enemies
rising from the floor.  The disc has them drawn into the sprite textures; the Options row takes them out again
by flipping those bytes in the program's copy and in video memory."""
import struct
from items import Asm
BASE = 0x8C010000
PAGES, STRIDE = 0x8C25BDFC + 16, 0x80040
VRAMPTR = 0x8C8F7F0C                                  # the game's texture pointer for page 0; 20 bytes per page

def tw(x, y): return sum(((y>>i)&1) << (2*i) | ((x>>i)&1) << (2*i+1) for i in range(10))

# (records, frame size, ellipse centre, radii)
EMERGE = [
    ((0x8C12FFC4, 0x8C12FFDC, 0x8C12FFF4, 0x8C13000C), (32, 32), (15.5, 24.5), (15.5, 7)),     # pods
    (tuple(range(0x8C12F82C, 0x8C12F964, 0x18)), (32, 32), (15.5, 24.5), (15.5, 7)),          # mound that bursts out of the ground
    (tuple(range(0x8C13072C, 0x8C130894, 0x18)), (32, 24), (15.5, 18.5), (15.5, 5)),             # floor hole, pod rising
    ((0x8C130B7C, 0x8C130B94, 0x8C130BAC, 0x8C130BC4), (32, 32), (15.5, 24.5), (15.5, 7)),     # tentacle pods
    ((0x8C130D5C, 0x8C130D74, 0x8C130D8C, 0x8C130DA4), (32, 32), (15.5, 24.5), (15.5, 7)),
]

def pixels(d):
    """{address: new byte}"""
    new = {}
    def rect(rec):
        u, v, du, dv, pg = struct.unpack_from('<ffffI', d, rec-BASE+4)
        x0, y0, w, h = (round(a*1024) for a in (u, v, du, dv))
        return x0, y0, w, h, PAGES + pg*STRIDE
    def get(base, x, y):
        n = tw(x, y); b = new.get(base + n//2, d[base-BASE+n//2]); return b >> 4 if n & 1 else b & 15
    def put(base, x, y):
        n = tw(x, y); a = base + n//2; b = new.get(a, d[a-BASE])
        new[a] = (b & 0x0F) | 0x10 if n & 1 else (b & 0xF0) | 0x01
    for rec in (0x8C12EEE4, 0x8C12EEFC, 0x8C12EF14, 0x8C12EF2C):        # rim of the ceiling-drop shadow
        x0, y0, w, h, base = rect(rec)
        solid = {(x, y) for x in range(x0, x0+w) for y in range(y0, y0+h) if get(base, x, y)}
        assert (w, h) == (16, 8)
        for x, y in solid:
            if not {(x-1, y), (x+1, y), (x, y-1), (x, y+1)} <= solid: put(base, x, y)
    for recs, size, (cx, cy), (rx, ry) in EMERGE:
        inside = lambda x, y: ((x-cx)/rx)**2 + ((y-cy)/ry)**2 <= 1
        for rec in recs:
            x0, y0, w, h, base = rect(rec)
            assert (w, h) == size, (hex(rec), w, h)
            for y in range(h):
                for x in range(w):
                    if not inside(x, y) or all(inside(x+a, y+b) for a, b in ((-1,0),(1,0),(0,-1),(0,1))): continue
                    if get(base, x0+x, y0+y) in (0, 15): put(base, x0+x, y0+y)        # keep the creature itself
    return {a: b for a, b in new.items() if b != d[a-BASE]}

def assemble(org, d):
    """'rings': adds or removes the circles (every call flips them).  Uses r0-r7."""
    entries = []
    for a, b in sorted(pixels(d).items()):
        pg, off = divmod(a - PAGES, STRIDE)
        entries.append((b ^ d[a-BASE]) << 24 | pg << 19 | off)
    a = Asm(org)
    def op(base): return lambda m, n: a.w(base | n << 8 | m << 4)
    shld, andr, xor, ldinc = op(0x400D), op(0x2009), op(0x200A), op(0x6006)
    a.L('rings'); a.li(6, org + 0x100); a.li(7, len(entries))
    a.L('rl')
    ldinc(6, 3)
    a.mr(3, 0); a.mi(1, -19); shld(1, 0); a.w(0xC900 | 15); a.mr(0, 4)        # r4 = page
    a.mr(3, 5); a.li(1, 0x7FFFF); andr(1, 5)                                   # r5 = byte in the page
    a.mr(4, 2); a.mi(1, 19); shld(1, 2); a.mr(4, 1); a.mi(0, 6); shld(0, 1); a.add(1, 2)
    a.add(5, 2); a.li(1, PAGES); a.add(1, 2)                                   # r2 -> the byte
    a.mr(3, 1); a.mi(0, -24); shld(0, 1)
    a.w(0x6020); xor(1, 0); a.w(0x2200)                                        # *r2 ^= r1
    a.mi(1, -4); andr(1, 2); a.ll(2, 0)                                        # r0 = the word holding it
    a.mr(4, 1); a.shll2(1); a.add(4, 1); a.shll2(1); a.li(3, VRAMPTR); a.add(3, 1); a.ll(1, 1)
    a.mi(3, -4); andr(3, 5); a.add(5, 1); a.sl(0, 1)
    a.w(0x4010 | 7 << 8); a.bf('rl')                                           # dt r7
    a.rts(); a.nop()
    code = a.finish(); assert len(code) <= 0x100
    return code + bytes(0x100 - len(code)) + b''.join(struct.pack('<I', e) for e in entries), a.lab
