"""Held Vulcan: listed on the pause screen; its owner presses A there to equip it.
Also the shop fix-ups and the longer turret firing sound, which share the same spare space."""
import struct
from items import Asm, W0, SETW
VARS = 0x8C8A9AE0          # inside the KallistiOS licence text, which the patch cuts short (full text ships with the release)
CUT  = 0x8C8A9AD8
PPTR, DRAWN, POS = VARS, VARS+8, VARS+12
NUM, LBL = VARS+16, VARS+20          # shop sprite handles (items.SLOT9 is NUM)
TEXT, LABEL, KILL, CLOSE = 0x8C0445F8, 0x8C1876C0, 0x8C01B1C8, 0x8C01B730
PRINT, PADS, UNPAUSE = 0x8C01C9AC, 0x8C03D1EC, 0x8C03C654
PAUSED, PLAYERS, OWN, VUL = 0x8C8F8106, 0x8C8F8151, 0x8C187328, 0x8C18732A
HELD = (0x8C8F88D4, 0x8C8F88CC)             # buttons held, players 1 and 2; 0x0040 = A
PREV = VARS+24                              # our own copy from the last paused frame, to spot a new press
PIP, GREY = 0x8C01B6AC, 0x8C01B734
SOUNDAT, BULLET = 0x8C03B79C, 0x8C05DAB4
N = 18

def assemble(draw):
    a = Asm(VARS)
    for _ in range(14): a.w(0)              # pptr[2], drawn[2], pad, column, row, num, lbl, prev[2]
    strs = ['P1 VULCAN  PRESS A', 'P2 VULCAN  PRESS A', 'P1 VULCAN EQUIPPED', 'P2 VULCAN EQUIPPED', ' '*N]
    for i, s in enumerate(strs):
        assert len(s) == N; a.L('s%d' % i); a.b += s.encode() + b'\0\0'
    def w_load(m, n): a.w(0x6001 | n << 8 | m << 4); a.w(0x600D | n << 8 | n << 4)   # mov.w, zero extended
    def w_store(m, n): a.w(0x2001 | n << 8 | m << 4)
    def idx(label_or_addr, reg, p=8, shift=0):     # reg = base + (r8 << shift)
        a.mr(p, 0)
        if shift: a.shll2(0)
        a.li(reg, label_or_addr); a.add(0, reg)
    # ---- line(r4 = string): draw on player r8's row
    a.L('line')
    a.pushpr(); a.li(1, POS); w_load(1, 5); a.addi(1, 2); w_load(1, 6)
    a.addi(6, 3); a.add(8, 6); a.add(8, 6); a.mi(1, 31); a.w(0x2009 | 6 << 8 | 1 << 4)   # row + 3 + 2p, &31
    a.mi(7, 63); a.call(PRINT); a.nop(); a.poppr(); a.rts(); a.nop()
    # ---- list held Vulcans for player r8
    a.L('show')
    idx(VUL, 2); a.lb(2, 0); a.tst(0, 0); a.bt('show_x')
    a.mr(8, 0); a.tst(0, 0); a.bt('show_go')
    a.li(2, PLAYERS); a.lb(2, 0); a.tst(0, 0); a.bt('show_x')          # one-player game
    a.L('show_go')
    idx(DRAWN, 2); a.mi(1, 1); a.sb(1, 2)
    a.li(4, 's0'); a.mr(8, 0); a.tst(0, 0); a.bt('line'); a.li(4, 's1'); a.bra('line'); a.nop()
    a.L('show_x'); a.rts(); a.nop()
    # ---- the game prints "PAUSED" through here
    a.L('print')
    a.w(0x002A); a.li(1, 0x8C03CA92); a.cmpeq(1, 0); a.bt('pr_us'); a.li(1, PRINT); a.jmp(1); a.nop()
    a.L('pr_us')
    a.pushpr(); a.push(8)
    a.li(1, POS); a.mr(5, 0); a.addi(0, -6); a.mi(2, 63); a.w(0x2009 | 0 << 8 | 2 << 4); w_store(0, 1)
    a.addi(1, 2); w_store(6, 1)
    a.call(PRINT); a.nop()
    a.li(2, PREV)                                       # a button already down when pausing does not count
    a.li(1, HELD[0]); w_load(1, 0); w_store(0, 2); a.addi(2, 2); a.li(1, HELD[1]); w_load(1, 0); w_store(0, 2)
    a.li(1, 'show'); a.mi(8, 0); a.jsr(1); a.nop()
    a.li(1, 'show'); a.mi(8, 1); a.jsr(1); a.nop()
    a.pop(8); a.poppr(); a.rts(); a.nop()
    # ---- every frame of the pause loop: read pads, then let a holder equip
    a.L('frame')
    a.pushpr(); a.call(PADS); a.nop()
    a.li(1, PAUSED); a.lb(1, 0); a.tst(0, 0); a.bt('fr_x')
    a.push(8)
    a.li(1, 'equip'); a.mi(8, 0); a.jsr(1); a.nop()
    a.li(1, 'equip'); a.mi(8, 1); a.jsr(1); a.nop()
    a.pop(8)
    a.L('fr_x'); a.poppr(); a.rts(); a.nop()
    a.L('equip')                                        # r2 = held word, r3 = its previous value
    a.li(2, HELD[0]); a.li(3, PREV); a.mr(8, 0); a.tst(0, 0); a.bt('eq_p'); a.li(2, HELD[1]); a.addi(3, 2); a.L('eq_p')
    w_load(2, 0); w_load(3, 1); w_store(0, 3)
    a.w(0x6007 | 1 << 8 | 1 << 4); a.w(0x2009 | 0 << 8 | 1 << 4)          # r0 = held & ~previous
    a.li(1, 0x40); a.tst(1, 0); a.bt('eq_no')
    idx(VUL, 2); a.lb(2, 0); a.tst(0, 0); a.bt('eq_no')
    idx(PPTR, 2, shift=2); a.ll(2, 4); a.tst(4, 4); a.bt('eq_no')
    a.mr(4, 1); a.addi(1, 40); a.lb(1, 0); a.tst(0, 0); a.bt('eq_no')   # dead players keep it
    idx(VUL, 2); a.mi(1, 0); a.sb(1, 2)
    a.pushpr()
    a.li(5, W0); a.mr(8, 0); a.tst(0, 0); a.bt('eq_w'); a.addi(5, 68); a.L('eq_w'); a.push(5)
    a.mr(4, 1); a.addi(1, 36); a.lb(1, 7); a.call(SETW); a.mi(6, 8)
    a.pop(5)
    idx(OWN, 2); a.lb(2, 0); a.mr(0, 2); a.shll2(0); a.add(2, 0); a.addi(0, 20); a.w(0x8000 | 5 << 4 | 13)   # time
    a.li(4, 's2'); a.mr(8, 0); a.tst(0, 0); a.bt('eq_l'); a.li(4, 's3'); a.L('eq_l')
    a.li(1, 'line'); a.jsr(1); a.nop()
    a.poppr()
    a.L('eq_no'); a.rts(); a.nop()
    # ---- unpause: rub out our lines first
    a.L('unpause')
    a.pushpr(); a.li(1, PAUSED); a.lb(1, 0); a.tst(0, 0); a.bt('un_x')
    a.push(8)
    a.li(1, 'rub'); a.mi(8, 0); a.jsr(1); a.nop()
    a.li(1, 'rub'); a.mi(8, 1); a.jsr(1); a.nop()
    a.pop(8)
    a.L('un_x'); a.poppr(); a.li(1, UNPAUSE); a.jmp(1); a.nop()
    a.L('rub')
    idx(DRAWN, 2); a.lb(2, 0); a.tst(0, 0); a.bt('rub_x')
    a.mi(1, 0); a.sb(1, 2); a.li(4, 's4'); a.bra('line'); a.nop()
    a.L('rub_x'); a.rts(); a.nop()
    # ---- shop: buying the Vulcan must not light another "ammo limit" pip (r5 = level before the purchase)
    a.L('pips')
    a.li(1, 0x8C8F82EA); a.lb(1, 0); a.cmpi(3); a.bf('pip_go'); a.addi(5, -1)
    a.L('pip_go'); a.li(1, PIP); a.jmp(1); a.nop()
    # ---- shop opens: draw the "+10s" label once, then the price
    a.L('first')
    a.pushpr(); a.li(4, LABEL); a.mi(5, 54); a.mi(6, 66); a.add(6, 6); a.mi(7, 64); a.w(0x4018 | 7 << 8)
    a.call(TEXT); a.nop(); a.li(1, LBL); a.sl(0, 1); a.poppr(); a.li(1, draw); a.jmp(1); a.nop()
    # ---- shop closes: remove both of our sprites (the game only clears its own list)
    a.L('close')
    a.pushpr(); a.push(8)
    for n, slot in enumerate((NUM, LBL)):
        a.li(8, slot); a.ll(8, 4); a.tst(4, 4); a.bt('cl%d' % n); a.call(KILL); a.nop(); a.mi(1, 0); a.sl(1, 8); a.L('cl%d' % n)
    a.pop(8); a.poppr(); a.li(1, CLOSE); a.jmp(1); a.nop()
    # ---- shop: a sold-out ninth item has no sprite of its own; the game would grey out the "x" by the tag count instead
    a.L('grey')
    a.w(0x002A); a.li(1, 0x8C037808); a.cmpeq(1, 0); a.bf('gr_go')
    a.li(1, 0x8C8F82EA); a.lb(1, 0); a.cmpi(9); a.bf('gr_go'); a.rts(); a.nop()
    a.L('gr_go'); a.li(1, GREY); a.jmp(1); a.nop()
    # ---- rotating turret: its 0.55 s firing sound is shorter than the 0.83 s burst; play it again at shot 5
    # (counter 16 of 50, 34 frames after the first), so it lasts 0.57 s longer
    a.L('turret')                                        # stands in for the bullet spawn; r10 -> burst counter
    a.lb(10, 0); a.cmpi(16); a.bf('tu_go')
    a.pushpr(); a.push(4); a.push(5); a.push(6); a.push(7)
    a.li(4, 163); a.call(SOUNDAT); a.mi(5, 2)
    a.pop(7); a.pop(6); a.pop(5); a.pop(4); a.poppr()
    a.L('tu_go'); a.li(1, BULLET); a.jmp(1); a.nop()
    return a.finish(), a.lab
