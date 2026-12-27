"""Title screen: 'RESPAWNED' under the logo and a GhaleonUnlimited credit. Marine select: names."""
import struct
from items import Asm
import art
ORG, LIMIT = 0x8C8A9E70, 0x8C8AA060          # rest of the licence-text space after pausevul
COPYRIGHT = 0x8C17DE50
SELECT, SELECT_AT = 0x8C030308, 0x8C1BC420
MENUTEXT, TALL, KILL, SYNC = 0x8C01C8DC, 0x8C0446F8, 0x8C01B1C8, 0x8C01EE8C
COLS, PLANE = 0x8C8D7900, 0x8C8D7904
PLAYERS, SEL = 0x8C8F8151, (0x8C8F8256, 0x8C8F825C)      # choice: bit 1 = which marine, bit 0 = colour
PAGE9, TX, TY = 0x8C25BDFC + 9*0x80040 + 16, 768, 896    # blank corner of texture page 9
NAMES = ('JOHN MARSH', 'SARAH RIDLEY')

def pixels(d, base):
    """{address: new byte} for the lettering."""
    def tw(x, y): return sum(((y>>i)&1) << (2*i) | ((x>>i)&1) << (2*i+1) for i in range(10))
    new = {}
    for y, row in enumerate(art.pixels()):
        for x, c in enumerate(row):
            n = tw(TX+x, TY+y); a = PAGE9 + n//2
            b = new.get(a, d[a-base]); assert d[a-base] == 0, 'art area not blank'
            new[a] = (b & 0x0F) | c << 4 if n & 1 else (b & 0xF0) | c
    return new

def assemble():
    a = Asm(ORG)
    a.L('hnd'); a.w(0); a.w(0); a.w(0); a.w(0)          # two sprite handles
    a.L('who'); a.w(0)                                  # marine shown for each player, +1
    a.w(0)
    a.L('rec'); a.b += struct.pack('<4fI', TX/1024, TY/1024, art.W/1024, art.H/1024, 9)
    def string(label, s):
        a.L(label); a.b += s.encode() + b'\0'
        while len(a.b) % 2: a.b += b'\0'
    string('credit_s', '` 2026 GHALEONUNLIMITED'); string('blank', ' ')
    string('n0', NAMES[0]); string('n1', NAMES[1])
    def text(label, col, row):
        a.li(4, label); a.mi(5, col); a.li(1, MENUTEXT); a.jsr(1); a.mi(6, row)
    # ---- the menu's text routine: after the copyright line (the last one either title path draws) add ours
    a.L('title')
    a.li(1, COPYRIGHT); a.cmpeq(1, 4); a.bt('t_us'); a.li(1, MENUTEXT); a.jmp(1); a.nop()
    a.L('t_us')
    a.pushpr(); a.li(1, MENUTEXT); a.jsr(1); a.nop()
    text('credit_s', 8, 26)
    text('blank', 9, 8)                                 # one tile, then stretch it over the lettering
    # entry of that tile in the plane list: {picture, x, y, size, ...}, 16 bytes each
    a.li(1, COLS); a.w(0x6001 | 1 << 4)                 # r0 = columns
    a.shll2(0); a.w(0x4000); a.addi(0, 9); a.shll2(0); a.shll2(0)
    a.li(1, PLANE); a.add(0, 1); a.li(2, 'rec'); a.sl(2, 1)
    a.addi(1, 8); a.li(2, art.H << 16 | art.W); a.sl(2, 1)
    a.addi(1, 4); a.mi(2, 1); a.w(0x2001 | 1 << 8 | 2 << 4)   # title palette 1 (the logo's), not the text's
    a.poppr(); a.rts(); a.nop()
    # ---- marine select opens (its heading is drawn through here): forget last visit's sprites
    a.L('open')
    a.li(1, 'hnd'); a.mi(0, 0); a.sl(0, 1); a.addi(1, 4); a.sl(0, 1); a.li(1, 'who'); a.sl(0, 1)
    a.li(1, TALL); a.jmp(1); a.nop()
    # ---- once per frame on marine select (stands in for the frame wait)
    a.L('tick')
    a.pushpr(); a.push(8); a.push(9); a.push(10)
    a.mi(8, 0)                                          # player
    a.L('loop')
    a.li(1, SEL[0]); a.tst(8, 8); a.bt('k_s'); a.li(1, SEL[1]); a.L('k_s')
    a.lb(1, 0); a.mi(9, 1); a.mi(1, 2); a.tst(1, 0); a.bt('k_c'); a.mi(9, 2); a.L('k_c')   # r9 = marine, 1 or 2
    a.li(1, 'who'); a.add(8, 1); a.lb(1, 0); a.cmpeq(9, 0); a.bt('k_next')
    a.mr(8, 10); a.shll2(10); a.li(1, 'hnd'); a.add(1, 10)        # r10 -> handle
    a.ll(10, 4); a.tst(4, 4); a.bt('k_new'); a.call(KILL); a.nop()
    a.L('k_new')
    a.li(1, 'who'); a.add(8, 1); a.sb(9, 1)
    a.mr(9, 0); a.cmpi(1); a.li(4, 'n0'); a.bt('k_n'); a.li(4, 'n1'); a.L('k_n')
    # column: alone = bottom left; two players = beside the P1 label / ending before the P2 label
    a.li(1, PLAYERS); a.lb(1, 0); a.tst(0, 0); a.bf('k_two'); a.mi(5, 8); a.bra('k_draw'); a.nop()
    a.L('k_two'); a.tst(8, 8); a.bf('k_p2'); a.mi(5, 32); a.bra('k_draw'); a.nop()
    a.L('k_p2'); a.mr(9, 0); a.cmpi(1); a.li(5, 288 - 8*len(NAMES[0])); a.bt('k_draw'); a.li(5, 288 - 8*len(NAMES[1]))
    a.L('k_draw')
    a.li(6, 204); a.li(7, 0xA000); a.call(TALL); a.nop(); a.sl(0, 10)
    a.L('k_next')
    a.addi(8, 1); a.mr(8, 0); a.cmpi(2); a.bt('k_done')
    a.li(1, PLAYERS); a.lb(1, 0); a.tst(0, 0); a.bf('loop')
    a.L('k_done')
    a.pop(10); a.pop(9); a.pop(8); a.poppr(); a.li(1, SYNC); a.jmp(1); a.nop()
    # ---- the marine-select routine has returned (any way out): take the names down
    a.L('leave')
    a.pushpr(); a.li(1, SELECT); a.jsr(1); a.nop()
    a.push(0); a.push(8); a.mi(8, 0)
    a.L('l_loop')
    a.li(1, 'hnd'); a.add(8, 1); a.ll(1, 4); a.tst(4, 4); a.bt('l_next'); a.call(KILL); a.nop()
    a.L('l_next')
    a.addi(8, 4); a.mr(8, 0); a.cmpi(8); a.bf('l_loop')
    a.pop(8); a.pop(0); a.poppr(); a.rts(); a.nop()
    code = a.finish()
    assert ORG + len(code) <= LIMIT, len(code)
    return code, a.lab
