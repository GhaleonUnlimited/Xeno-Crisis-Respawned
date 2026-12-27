"""Ultra Hard: the area 6 boss summons two turrets. The second uses object slots 47-49 (turret, shot, muzzle flash),
which the fight leaves empty.  Code sits in the second licence block, after rescue.py."""
import struct
from items import Asm
ORG, END = 0x8C8AA190, 0x8C8AA3C0
PTR, DATA = 0x8C8D4F5C, 0x8C8D22D6
RAND, SPAWN, MAKE, FREE, LOCK, UNLOCK = 0x8C01151C, 0x8C062CAC, 0x8C01B384, 0x8C01B1C8, 0x8C01BC8C, 0x8C01BC90
BACK = 0x8C0662BE

def assemble():
    a = Asm(ORG)
    def sw(m, n): a.w(0x2001 | n << 8 | m << 4)
    def call(f): a.li(0, f); a.jsr(0); a.nop()
    def coord(table, out):
        call(RAND); a.w(0xC901); a.add(0, 0); a.li(1, table); a.w(0x000D | out << 8 | 1 << 4)
        a.w(0x4018 | out << 8); a.w(0x4009 | out << 8)
    def idle(slot, skip):                 # fall through only if the slot's object exists and has no update routine
        a.li(1, PTR + 4*slot); a.ll(1, 1); a.tst(1, 1); a.bt(skip); a.addi(1, 44); a.ll(1, 1); a.tst(1, 1); a.bf(skip)
    # ---- on a change of direction: one turret on each side (x 72 and 248), height picked at random as before
    a.L('spawn'); a.push(11); a.push(12)
    for n, (slot, x, skip) in enumerate(((43, 72, 's1'), (47, 248, 's2'))):
        if slot == 47:
            a.li(1, PTR + 4*47); a.ll(1, 1); a.tst(1, 1); a.bf('made')
            call(LOCK)
            for sl, sprite, attr, arg in ((47, 0x8C125580, 0x2401, 17152), (48, 0x8C1324F0, 0xE3E8, 17152), (49, 0x8C10BE30, 0xE3E4, 768)):
                a.li(1, DATA + 64*sl); a.mi(2, 32); a.mi(3, 0); a.L('z%d' % sl); sw(3, 1); a.addi(1, 2); a.w(0x4210); a.bf('z%d' % sl)
                a.addi(15, -8); a.li(0, arg); a.w(0x1F01); a.mi(0, 0); a.sl(0, 15)
                a.li(4, sprite); a.li(5, 400); a.li(6, 300); a.li(7, attr); call(MAKE); a.addi(15, 8)
                a.li(1, PTR + 4*sl); a.sl(0, 1)
            a.li(1, DATA + 64*48 + 20); a.li(2, 3840); sw(2, 1)
            call(UNLOCK)
            a.L('made')
        coord(0x8C1BF5FC, 10)
        idle(slot, skip); a.mi(4, slot); a.li(5, x*64); a.li(0, SPAWN); a.jsr(0); a.mr(10, 6); a.L(skip)
    a.pop(12); a.pop(11); a.li(1, BACK); a.jmp(1); a.nop()
    # ---- the turret's shot and muzzle flash: the second turret gets its own slots
    for name, reg, slot2, target in (('shot', 6, 48, 0x8C05DAB4), ('flash', 4, 49, 0x8C062E50)):
        a.L(name); a.li(1, 47*64); a.cmpeq(1, 10); a.bf(name + '1'); a.mi(reg, slot2)
        a.L(name + '1'); a.li(0, target); a.jmp(0); a.nop()
    # ---- fight starts: forget last fight's second turret
    a.L('intro'); a.mi(2, 0)
    for slot in (47, 48, 49): a.li(1, PTR + 4*slot); a.sl(2, 1)
    a.li(1, LOCK); a.jmp(1); a.nop()
    # ---- boss dies: remove the second turret with the first
    a.L('death'); a.pushpr(); a.push(4); a.push(5); a.push(6); a.push(7)
    for slot in (47, 48, 49):
        a.li(1, PTR + 4*slot); a.ll(1, 4); a.tst(4, 4); a.bt('d%d' % slot); call(FREE); a.mi(2, 0); a.li(1, PTR + 4*slot); a.sl(2, 1); a.L('d%d' % slot)
    a.pop(7); a.pop(6); a.pop(5); a.pop(4); a.poppr(); a.li(1, 0x8C03BA90); a.jmp(1); a.nop()
    code = a.finish()
    assert ORG + len(code) <= END, len(code)
    return code, a.lab

# (address of the instruction that loads the literal, original literal, label)
LITS = [(0x8C066288, 0x8C8D4FD8, 'spawn'), (0x8C0631D6, 0x8C05DAB4, 'shot'), (0x8C0631E4, 0x8C062E50, 'flash'),
        (0x8C06663C, 0x8C01BC8C, 'intro'), (0x8C066122, 0x8C03BA90, 'death')]
CODE = [(0x8C06628A, bytes.fromhex("2b410900"))]                 # jmp @r1; nop

def patches(d, base):
    """-> list of (address, new bytes); checks every literal is used by that one instruction only."""
    code, lab = assemble()
    u16 = lambda x: struct.unpack_from('<H', d, x - base)[0]
    where = lambda x: (x & ~3) + 4 + 4*(u16(x) & 255)
    out = [(ORG, code)]
    for insn, old, label in LITS:
        at = where(insn)
        assert u16(insn) >> 12 == 0xD and struct.unpack_from('<I', d, at - base)[0] == old, hex(insn)
        users = [x for x in range(at - 1024, at, 2) if u16(x) >> 12 == 0xD and where(x) == at]
        assert users == [insn], (hex(insn), [hex(x) for x in users])
        out.append((at, struct.pack('<I', lab[label])))
    out += CODE
    return out
