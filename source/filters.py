"""Video filter (Options row). Setting 0..5: off, scanlines, CRT, composite, scanlines+composite, CRT+composite.
'mask' turns it into bits: 1 = scanlines, 2 = vignette and rounded corners (both drawn over the finished
frame), 4 = composite (every picture drawn with bilinear filtering, which softens it)."""
import math, struct
from items import Asm

def layout(org):
    code_at, data_at = org + 0x850, org + 0xA50
    return code_at, data_at                    # byte at data_at is the setting

LIST_BEGIN, LIST_FINISH, PRIM, COMPILE = 0x8C087B70, 0x8C087AF8, 0x8C087CA4, 0x8C087530
F = lambda v: struct.unpack('<I', struct.pack('<f', v))[0]
VERT, LAST = 0xE0000000, 0xF0000000

def shapes():
    """(flags, x, y, argb) for the vignette and the rounded corners."""
    out = []
    dark, clear = 0x96000000, 0x00000000
    W, H, vx, vy = 640, 480, 90, 68
    def quad(x0, y0, x1, y1, tl, tr, bl, br):
        out.extend([(VERT, x0, y1, bl), (VERT, x0, y0, tl), (VERT, x1, y1, br), (LAST, x1, y0, tr)])
    quad(0, 0, vx, H, dark, clear, dark, clear)
    quad(W-vx, 0, W, H, clear, dark, clear, dark)
    quad(0, 0, W, vy, dark, dark, clear, clear)
    quad(0, H-vy, W, H, clear, clear, dark, dark)
    r, n = 22, 5
    for cx, cy, px, py, a0 in ((0, 0, r, r, 180), (W, 0, W-r, r, 270), (W, H, W-r, H-r, 0), (0, H, r, H-r, 90)):
        arc = [(px + r*math.cos(math.radians(a0 + 90*i/n)), py + r*math.sin(math.radians(a0 + 90*i/n)))
               for i in range(n+1)]
        for p, q in zip(arc, arc[1:]):
            out.extend([(VERT, cx, cy, 0xFF000000), (VERT, p[0], p[1], 0xFF000000), (LAST, q[0], q[1], 0xFF000000)])
    return out

def assemble(org):
    code_at, data_at = layout(org)
    S = shapes()
    # data: setting, then a translucent untextured polygon header, a working vertex, the shape table
    hdr_at, vtx_at, tab_at = data_at + 4, data_at + 36, data_at + 68
    data = struct.pack('<I', 0)
    data += struct.pack('<8I', 0x82840002, 0xE4800000, 0x94900000, 0, 0, 0, 0, 0)
    data += struct.pack('<8I', VERT, 0, 0, F(1.0), 0, 0, 0, 0)
    for fl, x, y, c in S: data += struct.pack('<4I', fl, F(x), F(y), c)
    a = Asm(code_at)
    def st(m, n, d=0): a.w(0x1000 | n << 8 | m << 4 | d)          # mov.l Rm,@(4*d,Rn)
    def ld(m, n, d=0): a.w(0x5000 | n << 8 | m << 4 | d)          # mov.l @(4*d,Rm),Rn
    def prim(at): a.li(4, at); a.li(1, PRIM); a.jsr(1); a.mi(5, 32)
    def fy(reg):                                                   # vertex.y = (float)reg
        a.w(0x405A | reg << 8); a.w(0xF02D); a.li(1, vtx_at + 8); a.w(0xF00A | 1 << 8)
    # ---- stands in for the last pvr_list_finish of a frame
    a.L('overlay'); a.pushpr()
    for r in (8, 9, 10): a.push(r)
    a.li(1, LIST_FINISH); a.jsr(1); a.nop()
    a.li(3, 'mask'); a.jsr(3); a.nop(); a.w(0xC900 | 1); a.tst(0, 0); a.bf('on')
    a.bra('done'); a.nop()
    a.L('on')
    a.li(1, LIST_BEGIN); a.jsr(1); a.mi(4, 2)
    prim(hdr_at)
    a.li(1, vtx_at + 24); a.li(2, 0x90000000); st(2, 1)            # scanline darkness
    a.mi(8, 1); a.li(9, 240)
    a.L('line')                                                    # one line high, every other line
    for x, dy, fl in ((0, 1, VERT), (0, 0, VERT), (640, 1, VERT), (640, 0, LAST)):
        a.li(1, vtx_at); a.li(2, fl); st(2, 1); a.li(2, F(x)); st(2, 1, 1)
        a.mr(8, 3); a.addi(3, dy); fy(3)
        prim(vtx_at)
    a.addi(8, 2); a.w(0x4010 | 9 << 8); a.bf('line')               # dt r9
    a.li(3, 'mask'); a.jsr(3); a.nop(); a.w(0xC900 | 2); a.tst(0, 0); a.bt('flat')
    a.li(8, tab_at); a.li(9, len(S))
    a.L('shape')
    a.li(1, vtx_at); ld(8, 2, 0); st(2, 1, 0); ld(8, 2, 1); st(2, 1, 1); ld(8, 2, 2); st(2, 1, 2)
    ld(8, 2, 3); st(2, 1, 6)
    prim(vtx_at)
    a.addi(8, 16); a.w(0x4010 | 9 << 8); a.bf('shape')
    a.L('flat')
    a.li(1, LIST_FINISH); a.jsr(1); a.nop()
    a.L('done')
    for r in (10, 9, 8): a.pop(r)
    a.poppr(); a.rts(); a.nop()
    # ---- stands in for pvr_poly_compile(header, context)
    a.L('compile'); a.pushpr(); a.push(4); a.li(1, COMPILE); a.jsr(1); a.nop()
    a.pop(4); a.li(3, 'mask'); a.jsr(3); a.nop(); a.w(0xC900 | 4); a.tst(0, 0); a.bt('asis')
    ld(4, 1, 2); a.li(2, 0x2000); a.w(0x200B | 1 << 8 | 2 << 4); st(1, 4, 2)   # TSP filter = bilinear
    a.L('asis'); a.poppr(); a.rts(); a.nop()
    # ---- r0 = the setting's bits (uses r1)
    a.L('mask'); a.li(1, data_at); a.lb(1, 0); a.shll2(0); a.w(0x600B | 1 << 8)      # r1 = -4 * setting
    a.li(0, 0x754310); a.w(0x400D | 1 << 4); a.rts(); a.w(0xC900 | 15)
    code = a.finish()
    assert len(code) <= data_at - code_at, len(code)
    return code + bytes(data_at - code_at - len(code)) + data, a.lab

def hooks(image, lab):
    base = 0x8C010000
    u32 = lambda a: struct.unpack_from('<I', image, a - base)[0]
    p = lambda v: struct.pack('<I', v)
    def users(at): return [a for a in range(at-1024, at, 2) if image[a-base+1] >> 4 == 0xD
                           and (a & ~3) + 4 + 4*image[a-base] == at]
    out = []
    at = 0x8C0214D8
    assert u32(at) == LIST_FINISH and users(at) == [0x8C021434]
    out.append((at, p(LIST_FINISH), p(lab['overlay'])))
    sites = [a for a in range(0x8C01D000, 0x8C023000, 4) if u32(a) == COMPILE and users(a)]
    assert len(sites) == 12, len(sites)
    out += [(a, p(COMPILE), p(lab['compile'])) for a in sites]
    # pvr_init: give the translucent list bins (the game had none) and 64 KiB more vertex room
    old = bytes(image[0x8C01DDAE-base:0x8C01DDB6-base])
    assert old == struct.pack('<4H', 0x64F3, struct.unpack_from('<H', old, 2)[0], 0x1F11, 0x1F12), old.hex()
    i2 = struct.unpack_from('<H', old, 2)[0]
    assert i2 >> 8 == 0xD2
    new = struct.pack('<4H', 0x1F22, i2, 0x1F11, 0x64F3)          # TR bins = 16 (r2), then mov r15,r4
    out.append((0x8C01DDAE, old, new))
    assert u32(0x8C01DE00) == 0x20000 and users(0x8C01DE00) == [0x8C01DDB0]
    out.append((0x8C01DE00, p(0x20000), p(0x30000)))
    return out
