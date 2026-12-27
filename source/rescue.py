"""Rescuing a hostage: one extra dog tag for the nearest living marine, with the dog tag popup flickering.
Lives in the second KallistiOS licence text (full text ships with the release)."""
from items import Asm, W0
CUT, ORG, END = 0x8C8AA064, 0x8C8AA068, 0x8C8AA3C0
PLAYERS, OBJ = 0x8C8F8151, 0x8C8D2F56           # marine objects, 64 bytes apart: x at +2, y at +4, health at +40
DROP, SPRITE = 0x8C03E094, 0x8C01B840
FRAMES = 96

def assemble():
    a = Asm(ORG)
    a.L('flick'); a.w(0); a.w(0)                # frames left, one halfword per marine
    def ww(m, n): a.w(0x6001 | n << 8 | m << 4)          # mov.w @Rm,Rn (signed)
    def sw(m, n): a.w(0x2001 | n << 8 | m << 4)          # mov.w Rm,@Rn
    def dist(obj, out):                                  # out = |r4 - x| + |r5 - y|
        a.li(1, obj + 2); ww(1, 2); a.addi(1, 2); ww(1, 3)
        for r, s in ((2, 4), (3, 5)):
            a.w(0x3008 | r << 8 | s << 4)                # r -= position
            a.w(0x4011 | r << 8); a.w(0x8900); a.w(0x600B | r << 8 | r << 4)   # if negative: neg
        a.mr(2, out); a.add(3, out)
    a.L('rescued')                                       # stands in for the drop call: r4,r5 = hostage x,y
    a.pushpr(); a.push(4); a.push(5); a.push(6); a.push(7); a.push(8)
    a.w(0x600F | 4 << 8 | 4 << 4); a.w(0x600F | 5 << 8 | 5 << 4)   # exts.w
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
    a.pop(8); a.pop(7); a.pop(6); a.pop(5); a.pop(4); a.poppr(); a.li(1, DROP); a.jmp(1); a.nop()
    # ---- every frame the rescued hostage is on screen (stands in for its sprite call)
    a.L('tick')
    for i in (0, 1):
        a.li(1, ORG + 2 * i); ww(1, 2); a.tst(2, 2); a.bt('n%d' % i)
        a.addi(2, -1); sw(2, 1)
        a.mr(2, 0); a.w(0xC900 | 4); a.mr(0, 2)                  # and #4 : on 4 frames, off 4
        a.tst(2, 2); a.mi(2, 1); a.bt('o%d' % i); a.mi(2, 2); a.L('o%d' % i)   # 1: the game counts it to 0 and hides
        a.li(1, W0 + 68 * i + 23); a.sb(2, 1); a.addi(1, 1); a.mi(2, 1); a.sb(2, 1)
        a.L('n%d' % i)
    a.li(1, SPRITE); a.jmp(1); a.nop()
    code = a.finish()
    assert ORG + len(code) <= END, len(code)
    return code, a.lab
