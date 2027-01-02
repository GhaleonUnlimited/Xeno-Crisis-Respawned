"""Code that lives in the appended block above the program's variables (see menu.py): rescue dog tag,
music restart safety net, and the Options row that hides the rescue names."""
import math, struct
from items import Asm, W0
import filters, rings, menu
ORG = 0x8C907200
RINGS_AT = ORG + 0x1200
PLAYERS, OBJ = 0x8C8F8151, 0x8C8D2F56        # marine objects, 64 bytes apart: x at +2, y at +4, health at +40
SCORE, LOOPS, MPAUSED, DRIVE = 0x8C8F8142, 0x8C8F8558, 0x8C8F815A, 0xA05F708C
QUEUE, PLAYLOOP, STOP1, STOP2 = 0x8C08B0FC, 0x8C024DB4, 0x8C024DC0, 0x8C024DD4
MENUTEXT, SOUND, WAIT = 0x8C01C8DC, 0x8C03B77C, 0x8C01BC90
FRAMES = 96
NAMEDRAW, NAMES1, NAMES2, BLANK_ENTRY = 0x8C025204, 0x8C1BB82C, 0x8C1BB1E8, 151
EMPTY_NAMES = (151, 167, 237, 257, 270, 274, 305, 343, 374)
COLOUR_AT = ORG + 0x600                       # the colour code has its own literal pool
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
    from sh4 import d
    rcode, rlab = rings.assemble(RINGS_AT, d)
    RLAB = rlab['rings']
    paint = colours(tick_orig)[1]['paint']
    VIDEO = filters.layout(ORG)[1]
    a = Asm(ORG)
    fcode, flab = filters.assemble(ORG)
    def ww(m, n): a.w(0x6001 | n << 8 | m << 4)          # mov.w @Rm,Rn (signed)
    def sw(m, n): a.w(0x2001 | n << 8 | m << 4)          # mov.w Rm,@Rn
    def goto(f, slot=None):
        a.li(1, f); a.jmp(1)
        slot() if slot else a.nop()
    a.L('flick'); a.w(0); a.w(0)                         # popup frames left, one halfword per marine
    a.L('mcount'); a.w(0)                                # frames the drive has been idle
    a.L('off'); a.w(0)                                   # names hidden (byte)
    a.L('norings'); a.w(0)                               # enemy circles removed (byte)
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
    # one time in 3 (easy), 5 (hard) or 10 (ultra hard) a marine who is hurt gets a small medkit instead of a tag
    a.li(1, 0xFFD80024); a.ll(1, 0); a.w(0xC900 | 255)          # the free-running timer as dice, 0..255
    a.li(1, menu.FLAG); a.lb(1, 2); a.tst(2, 2); a.mi(3, 26); a.bf('thr')
    a.li(1, 0x8C8F8123); a.lb(1, 2); a.tst(2, 2); a.mi(3, 85); a.bt('thr'); a.mi(3, 51)
    a.L('thr'); a.cmphs(3, 0); a.bt('dtag')
    a.li(1, OBJ + 40); a.tst(8, 8); a.bt('h1'); a.addi(1, 64); a.L('h1'); ww(1, 2)
    a.li(3, W0 + 16); a.tst(8, 8); a.bt('h2'); a.addi(3, 68); a.L('h2'); a.ll(3, 3); a.lb(3, 3)
    a.cmphs(3, 2); a.bt('dtag'); a.addi(2, 1); sw(2, 1); a.pop(8); a.poppr(); a.rts(); a.nop()
    a.L('dtag')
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
    a.L('every'); a.pushpr(); a.li(1, paint); a.jsr(1); a.nop(); a.poppr(); a.li(1, flab['overlay']); a.jmp(1); a.nop()
    # ---- the two 'stop the music' routines also forget that it was looping
    for name, f in (('stop1', STOP1), ('stop2', STOP2)):
        a.L(name); a.li(1, LOOPS); a.mi(2, 0); a.sb(2, 1); goto(f)
    # ---- name labels.  A zero-length name leaves the game without a sprite shape to use, so names that are hidden
    # (or empty in the game's own list) are drawn as a single space instead
    a.L('name'); a.li(1, 'off'); a.lb(1, 0); a.tst(0, 0); a.bt('n_on'); a.li(5, BLANK_ENTRY)
    a.L('n_on'); goto(NAMEDRAW)
    # ---- Options screen: rows 6 names (text row 21), 7 filter (23), 8 enemy circles (25); BACK is 9 (27)
    def text(label, col, row):
        a.li(4, label); a.mi(5, col); a.li(1, MENUTEXT); a.jsr(1); a.mi(6, row)
    def onoff(label, flag, row):
        a.L(label); a.pushpr()
        a.li(1, flag); a.lb(1, 0); a.li(4, 's_on'); a.tst(0, 0); a.bt(label + '_'); a.li(4, 's_off'); a.L(label + '_')
        a.mi(5, 33); a.li(1, MENUTEXT); a.jsr(1); a.mi(6, row)
        a.poppr(); a.rts(); a.nop()
    onoff('val', 'off', 21)
    onoff('val3', 'norings', 25)
    a.L('val2'); a.pushpr()                               # s_v0 + 12 * setting
    a.li(1, VIDEO); a.lb(1, 0); a.mr(0, 4); a.add(4, 4); a.add(0, 4); a.shll2(4); a.li(1, 's_v0'); a.add(1, 4)
    a.mi(5, 27); a.li(1, MENUTEXT); a.jsr(1); a.mi(6, 23)
    a.poppr(); a.rts(); a.nop()
    a.L('mdraw'); a.pushpr()
    text('s_name', 5, 21); text('s_video', 5, 23); text('s_ring', 5, 25)
    for v in ('val', 'val2', 'val3'):
        a.li(1, v); a.jsr(1); a.nop()
    a.poppr(); goto(WAIT)
    # confirm on rows 1-3 and 6-9, and left/right on the same rows, end up here with r0 = row, @r8 = buttons
    a.L('mdisp'); a.w(0x6081 | 1 << 8); a.li(2, 0xC0); a.tst(2, 1); a.bf('pressed')            # only left/right: just the three setting rows
    a.cmpi(6); a.bt('toggle'); a.cmpi(7); a.bt('video'); a.cmpi(8); a.bt('ring'); a.bra('ignore'); a.nop()
    a.L('pressed'); a.cmpi(6); a.bt('toggle'); a.cmpi(7); a.bt('video'); a.cmpi(8); a.bt('ring'); a.cmpi(9); a.bt('back')
    a.mi(5, 6); a.li(1, SOUND); a.jsr(1); a.mi(4, 111); goto(0x8C03B0E0)
    a.L('back'); a.mi(5, 6); a.li(1, SOUND); a.jsr(1); a.mi(4, 108); goto(0x8C03B0E0)
    a.L('click'); a.pushpr(); a.mi(5, 6); a.li(1, SOUND); a.jsr(1); a.mi(4, 111); a.poppr(); a.rts(); a.nop()
    a.L('toggle'); a.li(1, 'off'); a.lb(1, 0); a.mi(2, 1); a.w(0x220A); a.sb(2, 1)
    a.li(1, 'val'); a.jsr(1); a.nop(); a.bra('changed'); a.nop()
    a.L('ring'); a.li(1, 'norings'); a.lb(1, 0); a.mi(2, 1); a.w(0x220A); a.sb(2, 1)
    a.li(1, RLAB); a.jsr(1); a.nop(); a.li(1, 'val3'); a.jsr(1); a.nop(); a.bra('changed'); a.nop()
    a.L('video'); a.w(0x6081 | 1 << 8); a.mi(2, 4); a.tst(2, 1); a.mi(3, 1); a.bt('up'); a.mi(3, 2); a.L('up')   # left goes back
    a.li(1, VIDEO); a.lb(1, 0); a.add(3, 0); a.mi(2, 3); a.cmphs(2, 0); a.bf('v3'); a.addi(0, -3); a.L('v3'); a.sb(0, 1)
    a.li(1, 'val2'); a.jsr(1); a.nop()
    a.L('changed'); a.li(1, 'click'); a.jsr(1); a.nop()
    a.L('ignore'); goto(0x8C03ADB0)
    for name, t in (('s_blank', b' '), ('s_name', b'PATREON NAMES'), ('s_on', b'ON '), ('s_off', b'OFF'), ('s_video', b'VIDEO FILTER'), ('s_ring', b'ENEMY CIRCLES')):
        while len(a.b) % 4: a.w(9)
        a.L(name); t += bytes(4 - len(t) % 4); a.b += t
    while len(a.b) % 4: a.w(9)
    for name, t in (('s_frosty', b'THANK YOU FOR PLAYING! STAY FROSTY!'), ('s_hack', b'RESPAWNED HACK:'), ('s_hname', b'CHRIS HATALA "GHALEONUNLIMITED"')):
        while len(a.b) % 4: a.w(9)
        a.L(name); a.b += t + bytes(4 - len(t) % 4)
    while len(a.b) % 4: a.w(9)
    for i, t in enumerate((b'      OFF', b'SCANLINES', b'      CRT')):
        a.L('s_v%d' % i); a.b += t + bytes(12 - len(t))
    code = a.finish()
    extra, lab = colours(tick_orig)
    assert len(code) <= COLOUR_AT - ORG, len(code)
    fat = filters.layout(ORG)[0]
    assert len(extra) <= fat - COLOUR_AT, len(extra)
    both = code + bytes(COLOUR_AT - ORG - len(code)) + extra
    both += bytes(fat - ORG - len(both)) + fcode
    assert len(both) <= RINGS_AT - ORG
    both += bytes(RINGS_AT - ORG - len(both)) + rcode
    assert len(both) <= PUP_AT - ORG
    both += bytes(PUP_AT - ORG - len(both)) + pup()[0]
    assert len(both) <= BOSS_AT - ORG, len(both)
    bcode, blab = boss()
    return both + bytes(BOSS_AT - ORG - len(both)) + bcode, dict(a.lab, **lab, **flab, **blab)

def boss():
    """Ultra Hard boss tweaks, a block of their own after the shop row."""
    a = Asm(BOSS_AT)
    # ---- Ultra Hard, DEATH VIPER (areas 2 and 3, slot 42).  Area 2: three-bullet mouth shot all fight and 68
    # frames in 256 update twice (26.5% faster); area 3: 77 in 256 (30%)
    import speed
    def stage_is(n): a.li(1, 0x8C8F80E0); a.lb(1, 0); a.cmpi(n)
    # Area 3 also: triple shots all fight, a fourth bullet, 128 frames in 256 update twice (50%), 10% more health
    HP, S42 = 0x8C8D22D6 + 64*42 + 40, 0x8C8D22D6 + 64*42
    def lw(m, n): a.w(0x6001 | n << 8 | m << 4)                       # mov.w @Rm,Rn (sign extended)
    def sw(m, n): a.w(0x2001 | n << 8 | m << 4)
    def sub(m, n): a.w(0x3008 | n << 8 | m << 4)
    a.L('boss2'); a.pushpr()
    a.li(1, S42 + 54); a.li(2, 0x7FFF); sw(2, 1)                          # "hurt enough for triple shots" below this
    a.li(1, 'b2step'); a.jsr(1); a.nop()
    a.mi(3, -128); a.w(0x633C); stage_is(2); a.bt('b2rate'); a.mi(3, 68); stage_is(1); a.bf('b2out')
    a.L('b2rate')
    a.li(1, 0x8C8D4F5C + 4*42); a.ll(1, 1); a.tst(1, 1); a.bt('b2out'); a.addi(1, 44); a.ll(1, 1)
    a.li(2, 'boss2'); a.cmpeq(2, 1); a.bf('b2out')                        # still alive
    a.li(1, 'b2acc'); a.lb(1, 0); a.add(3, 0); a.sb(0, 1)
    a.w(0x600C); a.cmphs(3, 0); a.bt('b2out')                             # carried past 255: run it again
    a.li(1, 'b2step'); a.jsr(1); a.nop()
    a.L('b2out')
    # area 3: give back 1 point of every 11 lost, so the same bar holds 10% more health
    stage_is(2); a.bf('b2end')
    a.li(1, HP); lw(1, 3); a.w(0x4015 | 3 << 8); a.bf('b2end')              # dead: leave it
    a.li(1, 'b2hp'); lw(1, 2); sub(3, 2)                                 # r2 = lost since last frame
    a.w(0x4015 | 2 << 8); a.bf('b2keep'); a.li(0, 1000); a.cmphs(0, 2); a.bt('b2keep')   # a new fight: just remember
    a.li(1, 'b2frac'); lw(1, 0); a.add(2, 0); a.mi(2, 11)
    a.L('b2loop'); a.w(0x3003 | 0 << 8 | 2 << 4); a.bf('b2rest'); sub(2, 0); a.addi(3, 1); a.bra('b2loop'); a.nop()
    a.L('b2rest'); sw(0, 1); a.li(1, HP); sw(3, 1)
    a.L('b2keep'); a.li(1, 'b2hp'); sw(3, 1)
    a.L('b2end'); a.poppr(); a.rts(); a.nop()
    # one run of the boss; in area 3 a volley of three gets a fourth bullet, wide to one side and then the other
    a.L('b2step'); a.pushpr(); a.li(1, 0x8C8F8134); a.lb(1, 0); a.push(0)
    a.li(1, speed.UPDATE); a.jsr(1); a.mi(4, 42); a.pop(2)
    stage_is(2); a.bf('b2no')
    a.li(1, 0x8C8F8134); a.lb(1, 0); a.cmpeq(2, 0); a.bt('b2no')           # nothing was fired
    a.li(1, S42 + 39); a.lb(1, 0); a.cmpi(60); a.bf('b2no')                # and it was the volley
    a.li(1, 'b2side'); a.lb(1, 0); a.w(0xCA01); a.sb(0, 1); a.tst(0, 0); a.mi(3, 40); a.bt('b2ang'); a.mi(3, -40)
    a.L('b2ang'); a.li(1, S42 + 18); a.lb(1, 0); a.add(0, 3); a.w(0x633C)   # r3 = its angle
    a.mr(3, 0); a.w(0xC820); a.w(0x0729); a.mr(3, 1); a.mi(5, -5); a.w(0x415D); a.add(1, 7)
    a.mr(3, 0); a.add(0, 0)
    a.li(1, 0x8C1BE784); a.w(0x021D); a.shll2(2); a.shll2(2); a.push(2)
    a.li(1, 0x8C1BE984); a.w(0x021D); a.shll2(2); a.shll2(2); a.push(2)
    a.li(1, S42 + 4); lw(1, 2); a.li(1, 640); sub(1, 2); a.push(2)
    a.li(1, S42 + 2); lw(1, 2); a.li(1, 256); sub(1, 2); a.push(2)
    a.li(1, 0x8C8F8134); a.lb(1, 6); a.addi(6, 17); a.li(4, 0x8C1324F0); a.li(5, 1058)
    a.li(1, 0x8C05DAB4); a.jsr(1); a.nop(); a.addi(15, 16)
    a.li(1, 0x8C8F8134); a.lb(1, 0); a.addi(0, 1); a.w(0xC907); a.sb(0, 1)
    a.L('b2no'); a.poppr(); a.rts(); a.nop()
    for n in ('b2acc', 'b2side', 'b2hp', 'b2frac'): a.L(n); a.w(0)
    a.flush()                                                             # literals within reach
    # ---- Ultra Hard, area 1 boss: a third alien (slot 47) whenever its two (slots 43, 44) are both out
    PTR, ALIEN = 0x8C8D4F5C, 47
    def upd(n): a.li(1, PTR + 4*n); a.ll(1, 1); a.addi(1, 44); a.ll(1, 1); a.tst(1, 1)
    def clear(name): a.li(1, name); a.mi(0, 0); a.sb(0, 1)
    a.L('intro1'); clear('b1made'); clear('b1dead'); clear('b1cnt'); a.li(1, 0x8C06750C); a.jmp(1); a.nop()
    a.L('boss1'); a.pushpr(); a.li(1, 0x8C0668AC); a.jsr(1); a.nop(); a.push(0)
    a.li(1, 'b1dead'); a.lb(1, 0); a.tst(0, 0); a.bf('b1out')
    a.li(1, 0x8C8F8D48); a.w(0x6001 | 1 << 8 | 1 << 4); a.mi(2, 3); a.cmphs(2, 1); a.bf('b1no')   # as for the first two
    upd(43); a.bt('b1no'); upd(44); a.bt('b1no')
    a.li(1, 'b1made'); a.lb(1, 0); a.tst(0, 0); a.bt('b1wait'); upd(ALIEN); a.bf('b1no')
    a.L('b1wait'); a.li(1, 'b1cnt'); a.lb(1, 0); a.addi(0, 1); a.sb(0, 1); a.cmpi(32); a.bf('b1out')
    clear('b1cnt')
    a.li(1, 'b1made'); a.lb(1, 0); a.tst(0, 0); a.bf('b1go')
    a.li(0, 768); a.push(0); a.mi(0, 0); a.push(0)                        # its sprite, made as the other two are
    a.li(4, 0x8C11C090); a.li(5, 400); a.li(6, 300); a.li(7, 25876); a.li(1, 0x8C01B384); a.jsr(1); a.nop(); a.addi(15, 8)
    a.li(1, PTR + 4*ALIEN); a.sl(0, 1); a.mr(0, 4); a.li(1, 0x8C01B734); a.jsr(1); a.mi(5, 1)
    a.li(1, 'b1made'); a.mi(0, 1); a.sb(0, 1)
    a.L('b1go'); a.li(1, 0x8C01151C); a.jsr(1); a.nop()                    # random x, as the game does
    a.w(0xC97F); a.w(0x4018); a.w(0x4009); a.li(5, 6144); a.add(0, 5); a.li(6, 5888); a.li(1, 0x8C067C28); a.jsr(1); a.mi(4, ALIEN)
    a.bra('b1out'); a.nop()
    a.L('b1no'); clear('b1cnt')
    a.L('b1out'); a.pop(0); a.poppr(); a.rts(); a.nop()
    a.L('die1'); a.li(1, 'b1dead'); a.mi(0, 1); a.sb(0, 1)                 # the boss dies: take the third alien too
    a.li(1, 'b1made'); a.lb(1, 0); a.tst(0, 0); a.bt('d1'); upd(ALIEN); a.bt('d1')
    a.li(2, 0x8C8D22D6 + 64*ALIEN + 20); a.w(0x6001 | 0 << 8 | 2 << 4); a.w(0xCB20); a.w(0x2001 | 2 << 8 | 0 << 4)
    a.L('d1'); a.li(1, 0x8C043450); a.jmp(1); a.nop()
    for n in ('b1made', 'b1dead', 'b1cnt'): a.L(n); a.w(0)
    # ---- Ultra Hard, area 4 boss (slot 42; state 5 = circle orbs, state 6 = big head; phase number at +36)
    # the diagonal round aliens (slots 47-49) also come out in the 2nd and 3rd orb phases (phase byte 2 and 4), one per 120 frames
    while len(a.b) % 4: a.w(0x0009)
    a.L('boss4'); a.pushpr(); a.li(1, 0x8C06397C); a.jsr(1); a.nop(); a.push(0)
    a.li(1, 0x8C8F8D48); a.w(0x6001 | 0 << 8 | 1 << 4); a.cmpi(5); a.bf('b4out')
    # its three spheres circle 20% faster: an extra step (same way, angle 0-254) on 51 frames in 256
    a.li(1, 'b4rot'); a.lb(1, 0); a.addi(0, 51); a.sb(0, 1); a.w(0x600C); a.mi(2, 51); a.cmphs(2, 0); a.bt('b4ph')
    a.li(1, 0x8C8D22D6 + 64*42 + 61); a.w(0x6000 | 2 << 8 | 1 << 4)      # which way they turn
    a.li(1, 0x8C8D22D6 + 64*42 + 18); a.lb(1, 3); a.add(2, 3); a.li(2, 255); a.cmphs(2, 3); a.bt('b4ph'); a.sb(3, 1)
    a.L('b4ph')
    a.li(1, 0x8C8D22D6 + 64*42 + 36); a.lb(1, 1); a.mi(2, 2); a.cmphs(2, 1); a.bf('b4out')                # crystal forms are phase 0, 2, 4
    a.li(1, 'b4cnt'); a.lb(1, 0); a.addi(0, 1); a.sb(0, 1); a.cmpi(120); a.bf('b4out')
    a.mi(0, 0); a.sb(0, 1)
    for n in (47, 48, 49):
        upd(n); a.bf('b4n%d' % n); a.mi(4, n); a.bra('b4go'); a.nop(); a.L('b4n%d' % n)
    a.bra('b4out'); a.nop()
    a.L('b4go'); a.li(5, 10240); a.li(6, 5888); a.li(1, 0x8C068C38); a.jsr(1); a.nop()
    a.L('b4out'); a.pop(0); a.poppr(); a.rts(); a.nop()
    # big head: the next green orb comes 90 frames after one is fired, not 180
    a.L('orb4'); a.li(1, 0x8C8D22D6 + 64*42 + 39); a.mi(0, 90); a.sb(0, 1); a.li(1, 0x8C06BC90); a.jmp(1); a.nop()
    a.L('b4cnt'); a.w(0); a.w(0)
    a.L('b4rot'); a.w(0); a.w(0)
    # ---- Ultra Hard, area 6 boss: its turret (slot 43) gets a third one (slot 41), under or over the first
    TURRETS = (41,)           # turret2.py already brings the second one (slot 47, shots 48, flash 49): add only the third
    a.flush()                                                             # literals within reach
    a.L('intro6'); a.mi(0, 0); a.li(1, 'b6spr47'); a.sl(0, 1); a.li(1, 'b6spr41'); a.sl(0, 1); a.li(1, 0x8C06662C); a.jmp(1); a.nop()
    a.L('boss6'); a.pushpr(); a.li(1, PTR + 4*43); a.ll(1, 1); a.addi(1, 44); a.ll(1, 1); a.push(1)
    a.li(1, 0x8C065D2C); a.jsr(1); a.nop(); a.pop(2); a.push(0); a.push(2)
    a.li(1, 0x8C8F8D48); a.w(0x6001 | 0 << 8 | 1 << 4); a.cmpi(7); a.bf('b6live'); a.bra('b6die'); a.nop()
    a.L('b6live'); a.pop(2); a.tst(2, 2); a.bf('b6out1'); upd(43); a.bf('b6new')   # only the frame the turret appears
    a.L('b6out1'); a.bra('b6out'); a.nop()
    a.L('b6new')
    for n in TURRETS:
        a.li(1, 'b6spr%d' % n); a.ll(1, 0); a.tst(0, 0); a.bf('b6have%d' % n)
        a.li(0, 768); a.push(0); a.mi(0, 0); a.push(0)
        a.li(4, 0x8C125580); a.li(5, 400); a.li(6, 300); a.li(7, 9223); a.li(1, 0x8C01B384); a.jsr(1); a.nop(); a.addi(15, 8)
        a.li(1, 'b6spr%d' % n); a.sl(0, 1); a.mr(0, 4); a.li(1, 0x8C01B734); a.jsr(1); a.mi(5, 1)
        a.L('b6have%d' % n); a.li(1, 'b6spr%d' % n); a.ll(1, 0); a.li(1, PTR + 4*n); a.sl(0, 1)
    for k, n in enumerate(TURRETS):
        a.li(1, 0x8C8D22D6 + 64*43 + 2); a.w(0x6001 | 5 << 8 | 1 << 4)     # the first turret's x and y ...
        a.li(1, 0x8C8D22D6 + 64*43 + 4); a.w(0x6001 | 6 << 8 | 1 << 4)
        a.mi(0, 76); a.w(0x4018); a.w(0x3068); a.mr(0, 6)                 # mirrored up/down: never on turret 2's side
        a.mi(4, n); a.li(1, 0x8C062CAC); a.jsr(1); a.nop()
        if n < 42: a.li(1, PTR + 4*n); a.ll(1, 1); a.addi(1, 44); a.li(0, 'tur3'); a.sl(0, 1)
        a.L('b6n%d' % n)
    a.bra('b6out'); a.nop()
    a.L('b6die'); a.pop(2)
    for n in TURRETS:
        a.li(1, 'b6spr%d' % n); a.ll(1, 4); a.tst(4, 4); a.bt('b6gone%d' % n)
        a.mi(0, 0); a.mr(4, 1); a.addi(1, 44); a.sl(0, 1)
        a.li(1, 0x8C01B734); a.jsr(1); a.mi(5, 1); a.li(1, 0x8C8D22D6 + 64*n); a.mi(0, 0); a.sb(0, 1)
        a.L('b6gone%d' % n)
    a.L('b6out')
    for n in (43, 47) + TURRETS:                                         # a destroyed turret leaves nothing behind
        a.li(1, PTR + 4*n); a.ll(1, 4); a.tst(4, 4); a.bt('b6w%d' % n)
        a.mr(4, 1); a.addi(1, 44); a.ll(1, 0); a.tst(0, 0); a.bf('b6w%d' % n)
        a.li(1, 0x8C01B734); a.jsr(1); a.mi(5, 1); a.L('b6w%d' % n)
    a.pop(0); a.poppr(); a.rts(); a.nop()
    if a.pc() % 4: a.nop()
    a.L('b6spr47'); a.w(0); a.w(0)
    a.L('b6spr41'); a.w(0); a.w(0)
    # slot 41 is below the slots bullets mark as "hit turret": they set bit 0 (which the turret reads as
    # "still appearing", so it froze). Once it has appeared, turn that bit into the turret's hit bit.
    a.L('tur3'); a.li(1, 0x8C8D22D6 + 64*41 + 62); a.w(0x6001 | 0 << 8 | 1 << 4); a.w(0x4015); a.bt('t3go')
    a.li(1, 0x8C8D22D6 + 64*41 + 20); a.w(0x6001 | 0 << 8 | 1 << 4); a.mi(3, 1); a.tst(3, 0); a.bt('t3go')
    a.w(0xCB02); a.addi(0, -1); a.w(0x2001 | 1 << 8 | 0 << 4)
    a.L('t3go'); a.li(1, 0x8C062F0C); a.jmp(1); a.nop()
    # ---- Ultra Hard, area 5 boss (slot 42): the target starts at 75% health instead of 50%
    while len(a.b) % 4: a.w(0x0009)
    a.L('intro5'); a.pushpr(); a.li(1, 0x8C064C88); a.jsr(1); a.nop()
    a.li(1, 0x8C8D22D6 + 64*42 + 40); a.w(0x6001 | 0 << 8 | 1 << 4); a.mr(0, 2); a.w(0x4009 | 2 << 8); a.w(0x3008 | 0 << 8 | 2 << 4)
    a.li(1, 0x8C8D22D6 + 64*42 + 54); a.w(0x2001 | 1 << 8 | 0 << 4); a.poppr(); a.rts(); a.nop()
    # its target (slot 43) flies at 128 a frame each way: make that 154 (20% faster)
    a.L('boss5'); a.pushpr(); a.li(1, 0x8C065034); a.jsr(1); a.nop(); a.push(0)
    for k, at in enumerate((0x8C8D22D6 + 64*43 + 8, 0x8C8D22D6 + 64*43 + 10)):
        a.li(1, at); a.w(0x6001 | 0 << 8 | 1 << 4)
        a.mi(2, -128); a.cmpeq(2, 0); a.bf('t%dp' % k); a.li(0, 0x100000000 - 154); a.bra('t%ds' % k); a.nop()
        a.L('t%dp' % k); a.li(2, 128); a.cmpeq(2, 0); a.bf('t%dn' % k); a.li(0, 154)
        a.L('t%ds' % k); a.w(0x2001 | 1 << 8 | 0 << 4)
        a.L('t%dn' % k)
    a.pop(0); a.poppr(); a.rts(); a.nop()
    # area 1 boss: direction tables four times as fine as the game's (which hold -16..16, so angles landed on
    # steps of about 4 degrees and the gaps in its fan came out uneven)
    a.flush()
    for name, f in (('cos64', math.cos), ('sin64', math.sin)):
        a.L(name)
        for k in range(256): a.w(round(64 * f((k - 64) * math.pi / 128)))
    code = a.finish()
    return code, a.lab

ULTRA_ONLY = []                              # hooks() fills this: patches for the Ultra Hard image alone

def cstr_ok(image, a, text):
    o = a - 0x8C010000
    return 0 <= o < len(image) - 64 and image[o+1:o+1+len(text)] == text and image[o+1+len(text)] == 0

PUP_AT = ORG + 0x2E00                        # fixed: items.draw9 calls it
BOSS_AT = PUP_AT + 0x200
CLOSE = 0x8C01B730

def pup():
    """Shop: a seventh status row, POWER UP TIME, one filled block plus one more for every +10s bought."""
    a = Asm(PUP_AT)
    TEXT, KILL, OWN, SHOPPER = 0x8C0445F8, 0x8C01B1C8, 0x8C187328, 0x8C8F82EB
    def draw(y, slot):
        a.mi(5, 101); a.mi(6, y); a.mi(7, 64); a.w(0x4018 | 7 << 8); a.li(1, TEXT); a.jsr(1); a.nop()
        a.li(1, slot); a.sl(0, 1)
    a.L('pup'); a.pushpr(); a.li(1, 'kill'); a.jsr(1); a.nop()
    a.li(4, 'label'); draw(110, 'h0')
    a.li(1, SHOPPER); a.lb(1, 1); a.li(2, OWN); a.add(1, 2); a.lb(2, 0); a.shll2(0); a.add(0, 0); a.li(4, 'b0'); a.add(0, 4)
    draw(119, 'h1')
    a.poppr(); a.rts(); a.nop()
    a.L('kill'); a.pushpr()
    for h in ('h0', 'h1'):
        a.li(1, h); a.ll(1, 4); a.tst(4, 4); a.bt('k' + h); a.mi(2, 0); a.sl(2, 1); a.li(1, KILL); a.jsr(1); a.nop(); a.L('k' + h)
    a.poppr(); a.rts(); a.nop()
    a.L('close'); a.pushpr(); a.li(1, 'kill'); a.jsr(1); a.nop(); a.poppr(); a.li(1, CLOSE); a.jmp(1); a.nop()
    while len(a.b) % 4: a.w(9)
    a.L('h0'); a.b += bytes(4)
    a.L('h1'); a.b += bytes(4)
    a.L('label'); a.b += b'POWER UP TIME\0\0\0'
    for i in range(4):
        a.L('b%d' % i); a.b += b'{' * (1 + i) + b'}' * (3 - i) + bytes(4)
    code = a.finish()
    return code, a.lab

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
    import perks
    pcode, PL, pout = perks.hooks(get, tick_orig)
    code, L = assemble(frame_orig, PL['tick'])
    assert len(code) <= perks.AT - ORG, hex(ORG + len(code))
    code += bytes(perks.AT - ORG - len(code)) + pcode
    out = list(pout)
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
    users = [a for a in range(0x8C0257FC-1024, 0x8C0257FC, 2)
             if image[a-base+1] >> 4 == 0xD and (a & ~3) + 4 + 4*image[a-base] == 0x8C0257FC]
    assert users
    lit(0x8C0257FC, NAMEDRAW, L['name'], users)
    for k in EMPTY_NAMES:
        for t in (NAMES1, NAMES2):
            at = struct.unpack('<I', get(t + 4*k))[0]
            assert image[at-base] == 0, k
        out.append((NAMES1 + 4*k, get(NAMES1 + 4*k), p(L['s_blank'])))
    ins(0x8C03AE5A, h(0xE105), h(0xE108))                  # cursor can go three rows further
    ins(0x8C03B298, h(0xE615), h(0xE61B))                  # BACK: row 21 -> 27
    i = struct.unpack('<H', get(0x8C03B2AA, 2))[0]; assert i >> 8 == 0xD1
    at = (0x8C03B2AA & ~3) + 4 + 4*(i & 255)
    lit(at, WAIT, L['mdraw'], [0x8C03B2AA])
    ins(0x8C03ADA8, h(0xC8C0), h(0xC8CC))                  # left/right also reach the rows (see mdisp)
    ins(0x8C03B0D4, get(0x8C03B0D4, 6), h(0xD108, 0x412B, 0x0009))
    assert get(0x8C03B0F8) == p(SOUND)                     # both its users are bypassed by the hook above
    out.append((0x8C03B0F8, p(SOUND), p(L['mdisp'])))
    # ---- credits: close up the gap under BITMAP BUREAU by three lines and put the hack credit above the backers
    u32 = lambda a: struct.unpack('<I', get(a))[0]
    cstr = lambda a: bytes(image[a-base:image.index(b'\0', a-base)])
    bases = [a - 0x18C for a in range(0x8C17E000, 0x8C188000, 4) if cstr_ok(image, u32(a), b' 2019 BITMAP BUREAU LTD')]
    assert len(bases) == 8, len(bases)
    for b in bases:
        line = [u32(b + 0x238 + o) for o in range(0, 0xBC, 4)]        # 0x00 'DISCONNECTED' .. 0xB8 blank
        assert cstr(line[0xC//4]) == b'BITMAP BUREAU' and cstr(line[0x24//4]) == b'MATTHEW COPE', hex(b)
        blank = line[0x10//4]
        new = line[:0x14//4] + line[0x20//4:0xB0//4] + [blank, L['s_hack'], L['s_hname'], blank, line[0xB4//4], line[0xB8//4]]
        assert len(new) == len(line)
        for k, (x, y) in enumerate(zip(line, new)):
            if x != y: out.append((b + 0x238 + 4*k, p(x), p(y)))
    # ---- Ultra Hard only: the credits sign off differently
    ULTRA_ONLY[:] = [(b + 0x484, p(u32(b + 0x484)), p(L['s_frosty'])) for b in (bases[0], bases[-1])]   # English (table space)
    assert all(cstr(u32(b + 0x484)).endswith((b'!', b'PLAYING')) for b in bases)
    import speed
    i = struct.unpack('<H', get(0x8C06B6FE, 2))[0]; assert i >> 12 == 0xD; lit_at = (0x8C06B6FE & ~3) + 4 + 4*(i & 255)       # the boss intro's update routine literal
    ULTRA_ONLY.append((lit_at, p(speed.CODE), p(L['boss2'])))
    for old, name, want in ((0x8C06750C, 'intro1', None), (0x8C0668AC, 'boss1', None), (0x8C043450, 'die1', 0x8C066D54)):
        if want:                                                       # only the boss's death path
            i = struct.unpack('<H', get(want, 2))[0]; assert i >> 12 == 0xD; ats = [(want & ~3) + 4 + 4*(i & 255)]
            assert [a for a in range(ats[0]-1024, ats[0], 2) if image[a-base+1] >> 4 == 0xD and (a & ~3) + 4 + 4*image[a-base] == ats[0]] == [want]
        else:
            ats = [base + i for i in range(0, len(image) - 3, 4) if image[i:i+4] == p(old)]
        assert 1 <= len(ats) <= 3, (name, ats)
        ULTRA_ONLY.extend((at, p(old), p(L[name])) for at in ats)
    ats = [base + i for i in range(0, len(image) - 3, 4) if image[i:i+4] == p(0x8C064C88)]
    assert 1 <= len(ats) <= 3, ats
    ULTRA_ONLY.extend((at, p(0x8C064C88), p(L['intro5'])) for at in ats)
    ats = [base + i for i in range(0, len(image) - 3, 4) if image[i:i+4] == p(0x8C065034)]
    assert 1 <= len(ats) <= 3, ats
    ULTRA_ONLY.extend((at, p(0x8C065034), p(L['boss5'])) for at in ats)
    ats = [base + i for i in range(0, len(image) - 3, 4) if image[i:i+4] == p(0x8C06397C)]
    assert 1 <= len(ats) <= 3, ats
    ULTRA_ONLY.extend((at, p(0x8C06397C), p(L['boss4'])) for at in ats)
    i = struct.unpack('<H', get(0x8C064A6A, 2))[0]; assert i >> 12 == 0xD; at = (0x8C064A6A & ~3) + 4 + 4*(i & 255)
    assert [a for a in range(at-1024, at, 2) if image[a-base+1] >> 4 == 0xD and (a & ~3) + 4 + 4*image[a-base] == at] == [0x8C064A6A]
    ULTRA_ONLY.append((at, p(0x8C06BC90), p(L['orb4'])))
    for old, name in ((0x8C06662C, 'intro6'), (0x8C065D2C, 'boss6')):
        ats = [base + i for i in range(0, len(image) - 3, 4) if image[i:i+4] == p(old)]
        assert 1 <= len(ats) <= 3, (name, ats)
        ULTRA_ONLY.extend((at, p(old), p(L[name])) for at in ats)
    # circle orbs at the fastest pace (every 30 frames) in all three phases; first green orb after 90 frames
    for at, old, new in ((0x8C063D26, None, 0x0009), (0x8C06405E, None, 0xE25A)):
        word = bytearray(get(at & ~3)); k = at & 3
        was = struct.unpack_from('<H', word, k)[0]; assert was >> 8 == (0x89 if at == 0x8C063D26 else 0x92), (hex(at), hex(was))
        struct.pack_into('<H', word, k, new)
        ULTRA_ONLY.append((at & ~3, get(at & ~3), bytes(word)))
    # area 1 boss: wider gaps in its fan (the four side shots sit 1 and 2 gaps either side of the aimed one).
    # A gap was 8/256 of a turn (11 deg): now 14 (20 deg) on Hard and 11 (15 deg) on Ultra Hard
    for at, was, gap in ((0x8C067086, b'\xf8\x70', -1), (0x8C0670F4, b'\x08\x70', 1),
                         (0x8C067162, b'\xf0\x70', -2), (0x8C0671CA, b'\x10\x73', 2)):
        a4 = at & ~3; k = at & 3
        assert get(at, 2) == was, hex(at)
        words = []
        for units in (14, 11):
            word = bytearray(get(a4)); word[k] = gap * units & 255; words.append(bytes(word))
        out.append((a4, get(a4), words[0]))
        ULTRA_ONLY.append((a4, words[0], words[1]))
    # every side shot also had its own random nudge, added on top of the last one's, so gaps came out uneven:
    # drop it (the whole fan still wobbles around the marine with the aimed shot)
    for at in (0x8C06707E, 0x8C0670EC, 0x8C06715A):
        ins(at, h(0x337C), h(0x0009))                        # add r7,r3 -> nop
    ins(0x8C0671C4, get(0x8C0671C4), h(0xE700))              # the last one: nudge = 0 instead of a random sign
    # the finer tables (64 instead of 16), and the x4 after the x3 goes, so the speed is the same
    for lits, old, name in (((0x8C066B44, 0x8C066E20, 0x8C067040, 0x8C0671FC), 0x8C1BE984, 'cos64'),
                            ((0x8C066B3C, 0x8C066E18, 0x8C067044, 0x8C0671F8), 0x8C1BE784, 'sin64')):
        for at in lits: ins(at, p(old), p(L[name]))
    for at, reg in ((0x8C066A92, 5), (0x8C066AA0, 5), (0x8C066B06, 5), (0x8C066B1A, 5), (0x8C066BB0, 3),
                    (0x8C066BBC, 3), (0x8C066FBC, 7), (0x8C066FCA, 3), (0x8C0670A0, 5), (0x8C0670B4, 5),
                    (0x8C06710E, 5), (0x8C067122, 5), (0x8C06717C, 5), (0x8C067190, 5)):
        ins(at, h(0x4008 | reg << 8), h(0x0009))             # shll2 -> nop
    # Death Viper's room in area 3 plays area 2's boss music
    a4 = 0x8C1BC550; assert get(a4) == b'\x08\x09\x03\x0a'
    ULTRA_ONLY.append((a4, get(a4), b'\x08\x09\x09\x0a'))
    # area 5 boss shoots more: 9 shots to a burst instead of 8, and 9 bullets to a ring instead of 8
    for at, old, new in ((0x8C0654B6, 0xE308, 0xE309), (0x8C065976, 0xE908, 0xE909), (0x8C0659D8, 0x7020, 0x701C)):
        word = bytearray(get(at & ~3)); k = at & 3
        assert struct.unpack_from('<H', word, k)[0] == old, hex(at)
        struct.pack_into('<H', word, k, new)
        ULTRA_ONLY.append((at & ~3, get(at & ~3), bytes(word)))
    # ---- shop status: six rows move up to make room for the seventh (labels at y 6..106, blocks 9 below)
    for k, (lab_at, pip_at) in enumerate(zip((0x8C037E40, 0x8C037E54, 0x8C037E68, 0x8C037E7C, 0x8C037E90, 0x8C037EA4),
                                             (0x8C037DA8, 0x8C037DC6, 0x8C037DDE, 0x8C037DF6, 0x8C037E0E, 0x8C037E26))):
        ins(lab_at, h(0xE600 | 6 + 20*k), h(0xE600 | 2 + 18*k))
        ins(pip_at, h(0xE600 | 15 + 20*k), h(0xE600 | 11 + 18*k))
    found = [a for a in range(0x8C8A9AE0, 0x8C8A9E70, 4) if get(a) == p(CLOSE)]
    assert len(found) == 1, found
    out.append((found[0], p(CLOSE), p(pup()[1]['close'])))
    out += filters.hooks(image, dict(L, overlay=L['every']))
    return code, out
