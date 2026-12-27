"""Code that lives in the appended block above the program's variables (see menu.py): rescue dog tag,
music restart safety net, and the Options row that hides the rescue names."""
import struct
from items import Asm, W0
import filters
ORG = 0x8C907000
PLAYERS, OBJ = 0x8C8F8151, 0x8C8D2F56        # marine objects, 64 bytes apart: x at +2, y at +4, health at +40
SCORE, LOOPS, MPAUSED, DRIVE = 0x8C8F8142, 0x8C8F8558, 0x8C8F815A, 0xA05F708C
QUEUE, PLAYLOOP, STOP1, STOP2 = 0x8C08B0FC, 0x8C024DB4, 0x8C024DC0, 0x8C024DD4
STRLEN, MENUTEXT, SOUND, WAIT = 0x8C0A1CE8, 0x8C01C8DC, 0x8C03B77C, 0x8C01BC90
FRAMES = 96
COLOUR_AT = ORG + 0x400                       # the colour code has its own literal pool
# ---- marine colours. Choice per player: 0 green, 1 blue (the game's own two), 2 pink, 3 purple, 4 red, 5 yellow.
# The game has two colour "slots" (bit 0 of the selection byte): in play, palette bank 1 entries 5-8 (green) and 9-11 (blue).
# A new colour borrows one of the two slots and repaints it in palette RAM; the second player gets the other one.
PALRAM, SEL, PRESSED = 0xA05F9000, (0x8C8F8256, 0x8C8F825C), (0x8C8F88D6, 0x8C8F88C8)
COLOURS = (0xFD75, 0xD53F, 0xFC63, 0xFF82)
ROWS = [(21, 0xCB6D, 0), (22, 0xB649, 0), (23, 0xA5A0, 0), (24, 0x8124, 0),     # in play, slot 0
        (25, 0xB6DF, 1), (26, 0xA5B6, 1), (27, 0x912D, 1)]                      # in play, slot 1
ROWS += [(16 * (2 + p) + i, 0, 2 + p) for p in (0, 1) for i in (2, 3, 4, 6)]    # select portraits, player p
PORTRAIT = (0xA5A0, 0xB6C4, 0x9120, 0x9132, 0xA5B2, 0x9129, 0xA5B6, 0xB6DF, 0x912D)

def colours(tick_orig):
    a = Asm(COLOUR_AT)
    op = lambda base: lambda m, n: a.w(base | n << 8 | m << 4)
    mull, shld, sub, cmphi, extu, orr, ldw, stw, mov = (op(0x0007), op(0x400D), op(0x3008), op(0x3006),
        op(0x600D), op(0x200B), op(0x6001), op(0x2001), op(0x6003))
    macl = lambda n: a.w(0x001A | n << 8)
    disp = lambda n, d: a.w(0x8500 | n << 4 | d)                       # mov.w @(2*d,Rn),r0
    wdisp = lambda n, d: a.w(0x8100 | n << 4 | d)                      # mov.w r0,@(2*d,Rn)
    def chan(src, out, shift):                                          # out = (src >> shift) & 31
        mov(src, 0)
        if shift: a.mi(1, -shift); shld(1, 0)
        a.w(0xC900 | 31); mov(0, out)
    def pad():
        while len(a.b) % 4: a.w(9)
    # ---- data
    a.L('ch'); a.w(0x0100)                       # choice of player 1 (0 green) and 2 (1 blue)
    a.L('ex'); a.w(0x0100)                       # colour bit we last left in each selection byte
    a.L('insel'); a.w(0)                         # frames left in which the select screen counts as open
    a.L('col'); [a.w(0) for i in range(4)]       # paint for: slot 0, slot 1, portrait 1, portrait 2 (0 = leave)
    a.L('state'); [a.w(0) for i in range(2 * len(ROWS))]      # per row: the game's value, the value we left
    a.L('rows')
    for r in ROWS:
        for v in r: a.w(v)
    a.L('paints'); [a.w(v) for v in COLOURS]
    a.L('pset'); [a.w(v) for v in PORTRAIT]; a.w(0)
    pad()
    # ---- r4 = 1555 colour -> r0 = its brightest channel (uses r1, r2)
    a.L('maxc')
    chan(4, 2, 10); chan(4, 0, 5); a.cmphs(2, 0); a.bt('m1'); mov(2, 0); a.L('m1')
    mov(0, 2); chan(4, 0, 0); a.cmphs(2, 0); a.bt('m2'); mov(2, 0); a.L('m2'); a.rts(); a.nop()
    # ---- paint every row (called once per game frame)
    a.L('paint'); a.pushpr()
    for r in range(8, 15): a.push(r)
    a.li(8, 'rows'); a.li(9, 'state'); a.mi(10, len(ROWS))
    a.li(14, 'insel'); a.lb(14, 0); a.tst(0, 0); a.bt('row')
    a.addi(0, -1); a.sb(0, 14)
    a.L('row')
    disp(8, 0); mov(0, 11); a.shll2(11); a.li(1, PALRAM); a.add(1, 11)     # r11 -> palette entry
    a.ll(11, 12); extu(12, 12)                                             # r12 = what is there
    disp(9, 1); extu(0, 0); a.cmpeq(12, 0); a.bt('same'); mov(12, 0); wdisp(9, 0); a.L('same')
    disp(9, 0); extu(0, 13); mov(13, 3)                                    # r13 = game's colour, r3 = wanted
    disp(8, 2); a.cmpi(2); a.bt('isport'); a.cmpi(3); a.bf('notport')
    a.L('isport'); a.push(0); a.lb(14, 0); mov(0, 2); a.pop(0); a.tst(2, 2); a.bt('skip_far')
    a.L('notport')
    a.mr(0, 1); a.add(1, 1); a.li(2, 'col'); a.add(2, 1); ldw(1, 7); extu(7, 7)   # r7 = paint
    a.tst(7, 7); a.bt('put_far')
    disp(8, 1); extu(0, 0); a.tst(0, 0); a.bf('ratio')
    # portrait rows: exact match against the portrait shades
    a.li(1, 'pset')
    a.L('ps'); a.w(0x6005 | 2 << 8 | 1 << 4); extu(2, 2); a.tst(2, 2); a.bt('put_far')
    a.cmpeq(2, 13); a.bf('ps'); a.li(1, 'shade'); a.jmp(1); a.nop()
    a.L('skip_far'); a.li(1, 'next'); a.jmp(1); a.nop()
    a.L('put_far'); a.li(1, 'put'); a.jmp(1); a.nop()
    # in-play rows: same hue as the reference at any brightness (the game fades its palettes)
    a.L('ratio')
    mov(0, 6)                                                              # r6 = reference
    mov(13, 4); a.li(1, 'maxc'); a.jsr(1); a.nop(); mov(0, 5)              # r5 = m
    a.mi(1, 3); a.cmphs(1, 5); a.bf('put_far')
    mov(6, 4); a.li(1, 'maxc'); a.jsr(1); a.nop(); mov(0, 4)               # r4 = M
    for i, sh in enumerate((10, 5, 0)):
        chan(13, 2, sh); mull(4, 2); macl(2)                               # r2 = o_c * M
        chan(6, 0, sh); mull(5, 0); macl(0); sub(0, 2)                     # - ref_c * m
        a.w(0x4011 | 2 << 8); a.bt('a%d' % i); a.w(0x600B | 2 << 8 | 2 << 4); a.L('a%d' % i)
        mov(4, 0); a.add(0, 0); cmphi(0, 2); a.bt('put_far')               # |d| > 2M: another colour
    # repaint: brightest channel of the original scales the chosen colour
    pad()
    a.L('shade')
    mov(13, 4); a.li(1, 'maxc'); a.jsr(1); a.nop(); mov(0, 5)
    mov(5, 0); a.w(0x4009); a.add(0, 5); a.mi(0, 31); a.cmphs(5, 0); a.bt('g'); mov(0, 5); a.L('g')   # a quarter brighter
    a.li(3, 0x8000)
    for sh in (10, 5, 0):
        chan(7, 2, sh); mull(5, 2); macl(2); a.addi(2, 15); a.mi(1, -5); shld(1, 2)
        if sh: a.mi(1, sh); shld(1, 2)
        orr(2, 3)
    a.L('put')
    a.cmpeq(12, 3); a.bt('kept'); a.sl(3, 11); a.L('kept')
    mov(3, 0); wdisp(9, 1)
    a.L('next')
    a.addi(8, 6); a.addi(9, 4); a.addi(10, -1); a.tst(10, 10); a.bt('painted')
    a.li(1, 'row'); a.jmp(1); a.nop()
    a.L('painted')
    for r in range(14, 7, -1): a.pop(r)
    a.poppr(); a.rts(); a.nop()
    # ---- once per frame on marine select, ahead of the name labels
    a.L('select'); a.pushpr()
    for r in range(8, 13): a.push(r)
    a.li(8, 'ch'); a.li(9, 'ex')
    a.li(1, PLAYERS); a.lb(1, 0); a.mi(10, 1); a.tst(0, 0); a.bt('one'); a.mi(10, 2); a.L('one')   # r10 = players
    a.mi(11, 0)
    a.L('each')                                                            # did the game flip a colour bit?
    a.li(1, SEL[0]); a.tst(11, 11); a.bt('e1'); a.li(1, SEL[1]); a.L('e1'); a.lb(1, 0); a.w(0xC900 | 1); mov(0, 2)
    mov(9, 1); a.add(11, 1); a.lb(1, 0); a.cmpeq(2, 0); a.bt('en')
    a.li(1, 'insel'); a.lb(1, 0); a.tst(0, 0); a.bt('en')                  # first frame: nothing was pressed
    a.li(1, PRESSED[0]); a.tst(11, 11); a.bt('e2'); a.li(1, PRESSED[1]); a.L('e2'); ldw(1, 0)
    a.mi(2, 1); a.w(0xC900 | 2); a.tst(0, 0); a.bf('e3')       # newly pressed, as the game reads it: 2 = down
    a.bra('e4'); a.nop()
    a.L('e3'); a.mi(2, 5)
    a.L('e4'); mov(8, 1); a.add(11, 1); a.lb(1, 0); a.add(2, 0); a.mi(2, 6); a.cmphs(2, 0); a.bf('e5'); a.addi(0, -6)
    a.L('e5'); a.sb(0, 1)
    a.L('en'); a.addi(11, 1); a.cmpeq(10, 11); a.bf('each')
    # r4, r5 = choices; r6, r7 = slots
    a.lb(8, 4); mov(8, 1); a.addi(1, 1); a.lb(1, 5)
    mov(4, 6); a.mi(0, 2); a.cmphs(0, 4); a.bf('s0'); a.mi(6, 0); a.L('s0')
    mov(5, 7); a.cmphs(0, 5); a.bf('s1')                                   # player 2 has a new colour:
    a.cmphs(0, 4); a.bf('s2'); a.mi(7, 1); a.bra('s3'); a.nop()            #   both new -> slots 0 and 1
    a.L('s2'); a.mi(7, 1); sub(4, 7); a.bra('s3'); a.nop()                 #   else the one player 1 is not on
    a.L('s1'); a.cmphs(0, 4); a.bf('s3'); a.mi(1, 1); a.cmpeq(1, 10); a.bt('s3'); a.mi(6, 1); sub(5, 6)
    a.L('s3')
    # store slot bits, paints
    a.li(1, 'col'); a.mi(0, 0)
    for i in range(4): stw(0, 1); a.addi(1, 2)
    a.mi(11, 0)
    a.L('st')
    mov(6, 2); mov(4, 3); a.tst(11, 11); a.bt('t1'); mov(7, 2); mov(5, 3); a.L('t1')       # r2 slot, r3 choice
    a.li(1, SEL[0]); a.tst(11, 11); a.bt('t2'); a.li(1, SEL[1]); a.L('t2')
    a.lb(1, 0); a.w(0xC900 | 2); orr(2, 0); a.sb(0, 1)
    mov(9, 1); a.add(11, 1); a.sb(2, 1)
    a.mi(0, 2); a.cmphs(0, 3); a.bf('t3')
    a.addi(3, -2); a.add(3, 3); a.li(1, 'paints'); a.add(1, 3); ldw(3, 3)
    a.li(1, 'col'); a.add(2, 1); a.add(2, 1); stw(3, 1)
    a.li(1, 'col'); a.addi(1, 4); a.add(11, 1); a.add(11, 1); stw(3, 1)
    a.L('t3'); a.addi(11, 1); a.cmpeq(10, 11); a.bf('st')
    a.li(1, 'insel'); a.mi(0, 3); a.sb(0, 1)
    a.li(1, 'paint'); a.jsr(1); a.nop()                # the frame hook does not run on this screen
    for r in range(12, 7, -1): a.pop(r)
    a.poppr(); a.li(1, tick_orig); a.jmp(1); a.nop()
    return a.finish(), a.lab

def assemble(frame_orig, tick_orig):
    paint = colours(tick_orig)[1]['paint']
    VIDEO = filters.layout(ORG)[1]
    a = Asm(ORG)
    def ww(m, n): a.w(0x6001 | n << 8 | m << 4)          # mov.w @Rm,Rn (signed)
    def sw(m, n): a.w(0x2001 | n << 8 | m << 4)          # mov.w Rm,@Rn
    def goto(f, slot=None):
        a.li(1, f); a.jmp(1)
        slot() if slot else a.nop()
    a.L('flick'); a.w(0); a.w(0)                         # popup frames left, one halfword per marine
    a.L('mcount'); a.w(0)                                # frames the drive has been idle
    a.L('off'); a.w(0)                                   # names hidden (byte)
    # ---- hostage rescued (stands in for the +1000 score): r9 = the hostage object, or its offset from r11
    def dist(obj, out):                                  # out = |r4 - x| + |r5 - y|
        a.li(1, obj + 2); ww(1, 2); a.addi(1, 2); ww(1, 3)
        for r, s in ((2, 4), (3, 5)):
            a.w(0x3008 | r << 8 | s << 4)                # r -= position
            a.w(0x4011 | r << 8); a.w(0x8900); a.w(0x600B | r << 8 | r << 4)   # if negative: neg
        a.mr(2, out); a.add(3, out)
    a.L('rescued'); a.pushpr(); a.push(8)
    a.li(1, SCORE); ww(1, 2); a.li(3, 1000); a.add(3, 2); sw(2, 1)
    a.w(0x4911); a.mr(9, 1); a.bf('abs'); a.add(11, 1); a.L('abs')
    a.addi(1, 2); ww(1, 4); a.addi(1, 2); ww(1, 5)
    a.mi(8, 0)                                           # r8 = marine
    a.li(1, PLAYERS); a.lb(1, 0); a.tst(0, 0); a.bt('who')
    a.li(1, OBJ + 40); ww(1, 2); a.tst(2, 2); a.bt('two')        # marine 1 is dead
    a.li(1, OBJ + 64 + 40); ww(1, 2); a.tst(2, 2); a.bt('who')   # marine 2 is dead
    dist(OBJ, 6); dist(OBJ + 64, 7)
    a.w(0x3007 | 6 << 8 | 7 << 4); a.bf('who')           # cmp/gt r7,r6 : marine 2 nearer
    a.L('two'); a.mi(8, 1)
    a.L('who')
    a.li(1, W0 + 28); a.mr(8, 0); a.tst(0, 0); a.bt('tag'); a.addi(1, 68)
    a.L('tag'); ww(1, 2); a.li(3, 999); a.cmphs(3, 2); a.bt('full'); a.addi(2, 1); sw(2, 1)
    a.L('full')
    a.li(1, 'flick'); a.add(0, 1); a.add(0, 1); a.mi(2, FRAMES); sw(2, 1)
    a.pop(8); a.poppr(); a.rts(); a.nop()
    # ---- every game frame, in front of the pad routine: popup flicker, then the music safety net
    a.L('frame'); a.pushpr()
    for r in (4, 5, 6, 7): a.push(r)
    a.li(1, paint); a.jsr(1); a.nop()
    for r in (7, 6, 5, 4): a.pop(r)
    a.poppr()
    for i in (0, 1):
        a.li(1, ORG + 2 * i); ww(1, 2); a.tst(2, 2); a.bt('n%d' % i)
        a.addi(2, -1); sw(2, 1)
        a.mr(2, 0); a.w(0xC900 | 4); a.mr(0, 2)                  # and #4 : on 4 frames, off 4
        a.tst(2, 2); a.mi(2, 1); a.bt('o%d' % i); a.mi(2, 2); a.L('o%d' % i)   # 1: the game counts it to 0 and hides
        a.li(1, W0 + 68 * i + 23); a.sb(2, 1); a.addi(1, 1); a.mi(2, 1); a.sb(2, 1)
        a.L('n%d' % i)
    # looping track wanted, not paused by the game, drive neither playing nor seeking for 3 s: play it again
    a.li(1, LOOPS); a.lb(1, 0); a.cmpi(15); a.bf('busy')
    a.li(1, MPAUSED); a.lb(1, 0); a.tst(0, 0); a.bf('busy')
    a.li(1, DRIVE); a.lb(1, 0); a.w(0xC900 | 15); a.addi(0, -1); a.mi(2, 2); a.cmphs(2, 0); a.bt('busy')
    a.li(1, 'mcount'); ww(1, 2); a.addi(2, 1); sw(2, 1); a.li(3, 180); a.cmphs(3, 2); a.bf('go')
    a.mi(2, 0); sw(2, 1)
    a.pushpr()
    for r in (4, 5, 6, 7): a.push(r)
    a.mi(4, 1); a.li(5, PLAYLOOP); a.li(1, QUEUE); a.jsr(1); a.mi(6, 0)
    for r in (7, 6, 5, 4): a.pop(r)
    a.poppr(); a.bra('go'); a.nop()
    a.L('busy'); a.li(1, 'mcount'); a.mi(2, 0); sw(2, 1)
    a.L('go'); goto(frame_orig)
    # ---- the two 'stop the music' routines also forget that it was looping
    for name, f in (('stop1', STOP1), ('stop2', STOP2)):
        a.L(name); a.li(1, LOOPS); a.mi(2, 0); a.sb(2, 1); goto(f)
    # ---- name labels: length 0 makes the game draw nothing
    a.L('namelen'); a.li(1, 'off'); a.lb(1, 0); a.tst(0, 0); a.bt('len'); a.rts(); a.mi(0, 0)
    a.L('len'); goto(STRLEN)
    # ---- Options screen: the new row (text row 21; BACK moves to 23)
    a.L('val'); a.pushpr()
    a.li(1, 'off'); a.lb(1, 0); a.li(4, 's_on'); a.tst(0, 0); a.bt('v'); a.li(4, 's_off'); a.L('v')
    a.mi(5, 32); a.li(1, MENUTEXT); a.jsr(1); a.mi(6, 21)
    a.poppr(); a.rts(); a.nop()
    a.L('val2'); a.pushpr()                               # s_v0 + 12 * setting
    a.li(1, VIDEO); a.lb(1, 0); a.mr(0, 4); a.add(4, 4); a.add(0, 4); a.shll2(4); a.li(1, 's_v0'); a.add(1, 4)
    a.mi(5, 27); a.li(1, MENUTEXT); a.jsr(1); a.mi(6, 23)
    a.poppr(); a.rts(); a.nop()
    a.L('mdraw'); a.pushpr()
    a.li(4, 's_name'); a.mi(5, 5); a.li(1, MENUTEXT); a.jsr(1); a.mi(6, 21)
    a.li(4, 's_video'); a.mi(5, 5); a.li(1, MENUTEXT); a.jsr(1); a.mi(6, 23)
    a.li(1, 'val'); a.jsr(1); a.nop()
    a.li(1, 'val2'); a.jsr(1); a.nop()
    a.poppr(); goto(WAIT)
    # confirm on rows 1-3 and 6-8 ends up here with r0 = row
    a.L('mdisp'); a.cmpi(6); a.bt('toggle'); a.cmpi(7); a.bt('video'); a.cmpi(8); a.bt('back')
    a.mi(5, 6); a.li(1, SOUND); a.jsr(1); a.mi(4, 111); goto(0x8C03B0E0)
    a.L('back'); a.mi(5, 6); a.li(1, SOUND); a.jsr(1); a.mi(4, 108); goto(0x8C03B0E0)
    a.L('toggle'); a.li(1, 'off'); a.lb(1, 0); a.mi(2, 1); a.w(0x220A); a.sb(2, 1)
    a.mi(5, 6); a.li(1, SOUND); a.jsr(1); a.mi(4, 111)
    a.li(1, 'val'); a.jsr(1); a.nop()
    goto(0x8C03ADB0)
    a.L('video'); a.li(1, VIDEO); a.lb(1, 0); a.addi(0, 1); a.cmpi(6); a.bf('v6'); a.mi(0, 0); a.L('v6'); a.sb(0, 1)
    a.mi(5, 6); a.li(1, SOUND); a.jsr(1); a.mi(4, 111)
    a.li(1, 'val2'); a.jsr(1); a.nop()
    goto(0x8C03ADB0)
    for name, t in (('s_name', b'PATREON NAMES'), ('s_on', b' ON'), ('s_off', b'OFF'), ('s_video', b'VIDEO FILTER')):
        while len(a.b) % 4: a.w(9)
        a.L(name); t += bytes(4 - len(t) % 4); a.b += t
    while len(a.b) % 4: a.w(9)
    for i, t in enumerate((b'      OFF', b'SCANLINES', b'      CRT', b'COMPOSITE', b'SCAN+COMP', b' CRT+COMP')):
        a.L('s_v%d' % i); a.b += t + bytes(12 - len(t))
    code = a.finish()
    extra, lab = colours(tick_orig)
    assert len(code) <= COLOUR_AT - ORG, len(code)
    fcode, flab = filters.assemble(ORG)
    fat = filters.layout(ORG)[0]
    assert len(extra) <= fat - COLOUR_AT, len(extra)
    both = code + bytes(COLOUR_AT - ORG - len(code)) + extra
    return both + bytes(fat - ORG - len(both)) + fcode, dict(a.lab, **lab, **flab)

def hooks(image):
    """image: the patched program. Returns (block for ORG, [(address, old bytes, new bytes)])."""
    base = 0x8C010000
    get = lambda a, n=4: bytes(image[a-base:a-base+n])
    p = lambda v: struct.pack('<I', v)
    h = lambda *w: struct.pack('<%dH' % len(w), *w)
    frame_orig = struct.unpack('<I', get(0x8C032BF0))[0]
    i = struct.unpack('<H', get(0x8C030354, 2))[0]; assert i >> 12 == 0xD
    tick_at = (0x8C030354 & ~3) + 4 + 4 * (i & 255)
    tick_orig = struct.unpack('<I', get(tick_at))[0]
    code, L = assemble(frame_orig, tick_orig)
    out = []
    def lit(at, old, new, users):
        found = [a for a in range(at-1024, at, 2) if image[a-base+1] >> 4 == 0xD and (a & ~3) + 4 + 4*image[a-base] == at]
        assert found == users and get(at) == p(old), (hex(at), [hex(x) for x in found], get(at).hex())
        out.append((at, p(old), p(new)))
    def ins(at, old, new):
        assert get(at, len(old)) == old, (hex(at), get(at, len(old)).hex())
        out.append((at, old, new))
    lit(0x8C0250FC, SCORE, L['rescued'], [0x8C024F38])
    ins(0x8C024F3A, get(0x8C024F3A, 8), h(0x420B, 9, 9, 9))
    lit(0x8C032BF0, frame_orig, L['frame'], [a for a in range(0x8C032BF0-1024, 0x8C032BF0, 2)
                                            if image[a-base+1] >> 4 == 0xD and (a & ~3) + 4 + 4*image[a-base] == 0x8C032BF0])
    lit(tick_at, tick_orig, L['select'], [a for a in range(tick_at-1024, tick_at, 2)
                                          if image[a-base+1] >> 4 == 0xD and (a & ~3) + 4 + 4*image[a-base] == tick_at])
    lit(0x8C03BAB0, STOP1, L['stop1'], [0x8C03BAA0])
    lit(0x8C03BAC4, STOP2, L['stop2'], [0x8C03BAB8])
    lit(0x8C025400, STRLEN, L['namelen'], [0x8C025222])
    ins(0x8C03AE5A, h(0xE105), h(0xE107))                  # cursor can go two rows further
    ins(0x8C03B298, h(0xE615), h(0xE619))                  # BACK: row 21 -> 25
    i = struct.unpack('<H', get(0x8C03B2AA, 2))[0]; assert i >> 8 == 0xD1
    at = (0x8C03B2AA & ~3) + 4 + 4*(i & 255)
    lit(at, WAIT, L['mdraw'], [0x8C03B2AA])
    ins(0x8C03B0D4, get(0x8C03B0D4, 6), h(0xD108, 0x412B, 0x0009))
    assert get(0x8C03B0F8) == p(SOUND)                     # both its users are bypassed by the hook above
    out.append((0x8C03B0F8, p(SOUND), p(L['mdisp'])))
    out += filters.hooks(image, L)
    return code, out
