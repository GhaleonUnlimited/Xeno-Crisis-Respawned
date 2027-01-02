"""Each marine's starting perk (John: a held Vulcan; Sarah: one speed upgrade, not sold to her), its line on
the marine select screen, and Euro Extreme's melee on the grenade button."""
import struct
from items import Asm
import items, front, menu
AT = 0x8C90AC40                                     # after the boss block, below the heap (menu.HEAP_NEW)
PLAYERS, SEL, SHOPPER = 0x8C8F8151, (0x8C8F8256, 0x8C8F825C), 0x8C8F82EB   # choice bit 1: 0 John, 1 Sarah
LEVELS, SPEED = (0x8C8F82E4, 0x8C8F82DC), 2         # shop upgrade levels per player; item 2 = speed
NOWEAPON, KILL, TALL = 0, front.KILL, front.TALL
SWING = 34                                          # knife timer at the start (the game's 40 less the first frame)
# animation tables of the four marine sprites; entries 24..31 are the knife swing, one per facing
TABLES = (0x8C16A9A0, 0x8C16FB40, 0x8C174CE0, 0x8C179E80)
SETANIM, SOUNDXY = 0x8C01B6AC, 0x8C03B86C
PERKS = ('WITH VULCAN', 'SPEED BOOST')

def assemble(tick_next):
    il = items.assemble()[1]                        # shop code's labels: vul, cost, reset
    fl = front.assemble()[1]
    a = Asm(AT)
    a.L('hnd'); a.w(0); a.w(0); a.w(0); a.w(0)      # a sprite handle per player
    a.L('who'); a.w(0)                              # marine labelled for each player, +1
    for i, s in enumerate(PERKS):
        b = s.encode() + b'\0'; a.L('t%d' % i); a.b += b + bytes(len(b) % 2)
    # ---- r0 = 2 if player r3 (0/1) plays Sarah, else 0.  Uses r0-r2
    a.L('sarah')
    a.li(1, SEL[0]); a.tst(3, 3); a.bt('sa'); a.li(1, SEL[1]); a.L('sa'); a.lb(1, 0); a.mi(2, 2)
    a.w(0x2009 | 0 << 8 | 2 << 4); a.rts(); a.nop()                                     # and r2,r0
    # ---- marine select opens
    a.L('open')
    a.li(1, 'hnd'); a.mi(0, 0); a.sl(0, 1); a.addi(1, 4); a.sl(0, 1); a.li(1, 'who'); a.w(0x2001 | 1 << 8)
    a.li(1, fl['open']); a.jmp(1); a.nop()
    # ---- once per frame on marine select, then on to the names' routine
    a.L('tick')
    a.pushpr(); a.push(8); a.push(9); a.push(10)
    a.mi(8, 0)
    a.L('loop')
    a.mr(8, 3); a.li(1, 'sarah'); a.jsr(1); a.nop()
    a.mi(9, 1); a.tst(0, 0); a.bt('k_c'); a.mi(9, 2); a.L('k_c')                        # r9 = marine, 1 or 2
    a.li(1, 'who'); a.add(8, 1); a.lb(1, 0); a.cmpeq(9, 0); a.bt('k_next')
    a.mr(8, 10); a.shll2(10); a.li(1, 'hnd'); a.add(1, 10)
    a.ll(10, 4); a.tst(4, 4); a.bt('k_new'); a.call(KILL); a.nop()
    a.L('k_new')
    a.li(1, 'who'); a.add(8, 1); a.sb(9, 1)
    a.mr(9, 0); a.cmpi(1); a.li(4, 't0'); a.bt('k_n'); a.li(4, 't1'); a.L('k_n')
    # above the marine's name: alone = bottom left; two players = left and right
    a.li(1, PLAYERS); a.lb(1, 0); a.tst(0, 0); a.bf('k_two'); a.mi(5, 8); a.bra('k_draw'); a.nop()
    a.L('k_two'); a.tst(8, 8); a.bf('k_p2'); a.mi(5, 32); a.bra('k_draw'); a.nop()
    a.L('k_p2'); a.li(5, 288 - 8*len(PERKS[0]))
    a.L('k_draw')
    a.li(6, 186); a.li(7, 0xA000); a.call(TALL); a.nop(); a.sl(0, 10)
    a.L('k_next')
    a.addi(8, 1); a.mr(8, 0); a.cmpi(2); a.bt('k_done')
    a.li(1, PLAYERS); a.lb(1, 0); a.tst(0, 0); a.bf('loop')
    a.L('k_done')
    a.pop(10); a.pop(9); a.pop(8); a.poppr(); a.li(1, tick_next); a.jmp(1); a.nop()
    # ---- marine select returns: take the lines down
    a.L('leave')
    a.pushpr(); a.li(1, fl['leave']); a.jsr(1); a.nop()
    a.push(0); a.push(8); a.mi(8, 0)
    a.L('l_loop')
    a.li(1, 'hnd'); a.add(8, 1); a.ll(1, 4); a.tst(4, 4); a.bt('l_next'); a.call(KILL); a.nop()
    a.L('l_next')
    a.addi(8, 4); a.mr(8, 0); a.cmpi(8); a.bf('l_loop')
    a.pop(8); a.pop(0); a.poppr(); a.rts(); a.nop()
    a.flush()
    # ---- new game (upgrade levels are already at their defaults)
    a.L('newgame')
    a.pushpr(); a.li(1, il['reset']); a.jsr(1); a.nop()
    a.push(8); a.mi(8, 0)
    a.L('n_loop')
    a.mr(8, 3); a.li(1, 'sarah'); a.jsr(1); a.nop()
    a.tst(0, 0); a.bt('n_john')
    a.li(1, LEVELS[0]); a.tst(8, 8); a.bt('n_lv'); a.li(1, LEVELS[1]); a.L('n_lv')
    a.addi(1, SPEED); a.lb(1, 0); a.addi(0, 1); a.sb(0, 1); a.bra('n_next'); a.nop()
    a.L('n_john')
    a.li(1, il['vul']); a.add(8, 1); a.mi(0, 1); a.sb(0, 1)
    a.L('n_next')
    a.addi(8, 1); a.mr(8, 0); a.cmpi(2); a.bf('n_loop')
    a.pop(8); a.poppr(); a.rts(); a.nop()
    # ---- shop price of item r4: Sarah is never sold speed (r0-r3 only)
    a.L('cost')
    a.mr(4, 0); a.cmpi(SPEED); a.bf('c_go')
    a.li(1, SHOPPER); a.lb(1, 3); a.pushpr(); a.li(1, 'sarah'); a.jsr(1); a.nop(); a.poppr()
    a.tst(0, 0); a.bt('c_go'); a.rts(); a.mi(0, 0)
    a.L('c_go'); a.li(1, il['cost']); a.jmp(1); a.nop()
    a.flush()
    # ---- the game's grenade throw, entered with r1 = player struct index (r9).  Euro Extreme knifes instead
    a.L('grenade')
    a.add(10, 1); a.shll2(1); a.add(13, 1)                          # as the replaced code did
    a.li(3, menu.FLAG); a.lb(3, 0); a.cmpi(2); a.bt('knife')
    a.mr(1, 3); a.addi(3, 12); a.lb(3, 0); a.tst(0, 0); a.bf('g_no')      # cooldown
    a.addi(1, 27); a.w(0x6000 | 3 << 8 | 1 << 4); a.tst(3, 3); a.bt('g_no')       # grenades left
    a.w(0x600C | 2 << 8 | 3 << 4); a.li(3, 0x8C041D5E); a.jmp(3); a.nop()
    a.L('knife')
    a.mr(8, 3); a.add(11, 3); a.mr(3, 2); a.addi(3, 60); a.lb(3, 0); a.tst(0, 0); a.bf('g_no')   # rolling
    a.mr(2, 3); a.addi(3, 48); a.lb(3, 0); a.tst(0, 0); a.bf('g_no')                          # already knifing
    a.mi(0, SWING); a.sb(0, 3)
    a.addi(2, 18); a.lb(2, 5); a.addi(5, 24)                          # r5 = knife animation for this facing
    a.w(0x50F0 | 4 << 8 | 12)                                         # r4 = sprite, @(48,r15)
    a.w(0x8500 | 4 << 4 | 8); a.w(0x8100 | 1 << 4 | 1)                # keep its flags where the game does
    a.pushpr(); a.push(1); a.call(SETANIM); a.nop(); a.pop(1)
    a.addi(1, 14); a.lb(1, 6); a.mi(4, 117); a.mi(5, 7); a.call(SOUNDXY); a.nop()
    a.poppr()
    a.L('g_no'); a.mr(8, 1); a.li(3, 0x8C03F95A); a.jmp(3); a.nop()
    # ---- the game's other throw path (same checks, other pad layouts): entered with r1 = r9 too
    a.L('grenade2')
    a.add(10, 1); a.shll2(1); a.add(13, 1)
    a.li(3, menu.FLAG); a.lb(3, 0); a.cmpi(2); a.bt('knife')
    a.mr(1, 3); a.addi(3, 12); a.lb(3, 0); a.tst(0, 0); a.bf('g_no')
    a.addi(1, 27); a.w(0x6000 | 1 << 8 | 1 << 4); a.tst(1, 1); a.bt('g_no')
    a.w(0x600C | 2 << 8 | 1 << 4); a.li(1, 0x8C040C5A); a.jmp(1); a.nop()
    code = a.finish()
    assert AT + len(code) <= menu.HEAP_NEW, hex(AT + len(code))
    return code, a.lab, il, fl

def hooks(get, tick_next):
    """get(address, n) reads the patched program. Returns (code, labels, [(address, old, new)])."""
    code, L, il, fl = assemble(tick_next)
    p = lambda v: struct.pack('<I', v)
    out = []
    def lit_of(at):
        w = struct.unpack('<H', get(at, 2))[0]; assert w >> 12 == 0xD
        return (at & ~3) + 4 + 4*(w & 255)
    for at, old, new in [(0x8C0373D0, il['cost'], L['cost']), (0x8C03786C, il['cost'], L['cost']),
                         (lit_of(0x8C025AA6), il['reset'], L['newgame']),
                         (lit_of(0x8C0310D4), fl['open'], L['open']), (front.SELECT_AT, fl['leave'], L['leave'])]:
        assert get(at, 4) == p(old), (hex(at), get(at, 4).hex(), hex(old))
        out.append((at, p(old), p(L and new)))
    # both grenade throws: mov.l @(lit),r2; jmp @r2; nop; nop; .long ours
    for at, name in ((0x8C041D40, 'grenade'), (0x8C040C44, 'grenade2')):
        old = get(at, 12)
        assert old[:2] == struct.pack('<H', 0x31AC), old.hex()
        out.append((at, old, struct.pack('<4HI', 0xD201, 0x422B, 0x0009, 0x0009, L[name])))
    # the knife swing skips its wind-up frame (button and automatic alike): frames 1,2 instead of 0,1,2
    for t in TABLES:
        for k in range(24, 32):
            rec = struct.unpack('<I', get(t + 4*k, 4))[0]
            seq = struct.unpack('<I', get(rec + 4, 4))[0]
            assert get(seq, 4) == b'\0\1\2\3' or get(seq, 3) == b'\0\1\2', (hex(rec), get(seq, 4).hex())
            assert get(rec + 8, 8) == struct.pack('<4H', 3, 3, 2, 0), hex(rec)
            out.append((seq, get(seq, 4), b'\1\2' + get(seq + 2, 2)))
            out.append((rec + 8, get(rec + 8, 8), struct.pack('<4H', 2, 2, 1, 0)))
    assert get(0x8C03FFFA, 2) == struct.pack('<H', 0xE328)                  # mov #40,r3
    out.append((0x8C03FFFA, get(0x8C03FFFA, 2), struct.pack('<H', 0xE300 | SWING)))
    return code, L, out
