"""Load the original Xeno Crisis 1ST_READ and disassemble. usage: python -I sh4.py START END"""
import glob, re, struct, sys, os
BASE = 0x8C010000
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mkpatch.py')).read()
ns = {}; exec(src.split('os.makedirs(OUT')[0], ns)
raw = open(glob.glob(ns['SRC'] + r'\*(Track 21).bin')[0], 'rb').read()
data = b''.join(raw[i*2352+24:i*2352+2072] for i in range(len(raw)//2352))[96*2048:96*2048+ns['SIZE']]
d = bytearray(len(data))
for o, s in ns['blocks'](len(data)).items():
    n = min(32, len(data)-o); d[o:o+n] = data[s:s+n]
u16 = lambda a: struct.unpack_from('<H', d, a-BASE)[0]
u32 = lambda a: struct.unpack_from('<I', d, a-BASE)[0]
def s8(v): return v-256 if v > 127 else v
def dis(a):
    w = u16(a); t = w >> 12; n = 'r%d' % (w >> 8 & 15); m = 'r%d' % (w >> 4 & 15); i = w & 255; lo = w & 15
    fix = {0x000B: 'rts', 0x0009: 'nop'}
    if w in fix: return fix[w]
    if t == 0:
        if lo in (4, 5, 6): return 'mov.%s %s,@(r0,%s)' % ('bwl'[lo-4], m, n)
        if lo in (12, 13, 14): return 'mov.%s @(r0,%s),%s' % ('bwl'[lo-12], m, n)
        if lo == 7: return 'mul.l %s,%s' % (m, n)
        if i == 0x1A: return 'sts macl,' + n
    if t == 1: return 'mov.l %s,@(%d,%s)' % (m, lo*4, n)
    if t == 5: return 'mov.l @(%d,%s),%s' % (lo*4, m, n)
    T = {2: 'mov.b %m,@%n|mov.w %m,@%n|mov.l %m,@%n||mov.b %m,@-%n|mov.w %m,@-%n|mov.l %m,@-%n||tst %m,%n|and %m,%n|xor %m,%n|or %m,%n||||',
         3: 'cmp/eq %m,%n||cmp/hs %m,%n|cmp/ge %m,%n|||cmp/hi %m,%n|cmp/gt %m,%n|sub %m,%n||||add %m,%n|||',
         6: 'mov.b @%m,%n|mov.w @%m,%n|mov.l @%m,%n|mov %m,%n|mov.b @%m+,%n|mov.w @%m+,%n|mov.l @%m+,%n|not %m,%n|swap.b %m,%n|swap.w %m,%n||neg %m,%n|extu.b %m,%n|extu.w %m,%n|exts.b %m,%n|exts.w %m,%n'}
    if t in T and T[t].split('|')[lo]: return T[t].split('|')[lo].replace('%m', m).replace('%n', n)
    if t == 4:
        k = {0x00:'shll',0x01:'shlr',0x08:'shll2',0x09:'shlr2',0x10:'dt',0x11:'cmp/pz',0x15:'cmp/pl',0x0B:'jsr @',0x2B:'jmp @',0x22:'sts.l pr,@-',0x26:'lds.l @+,pr'}
        if i in k: return '%s %s' % (k[i], n)
    if t == 7: return 'add #%d,%s' % (s8(i), n)
    if t == 8:
        k = w >> 8 & 15
        if k == 0: return 'mov.b r0,@(%d,%s)' % (lo, m)
        if k == 1: return 'mov.w r0,@(%d,%s)' % (lo*2, m)
        if k == 4: return 'mov.b @(%d,%s),r0' % (lo, m)
        if k == 5: return 'mov.w @(%d,%s),r0' % (lo*2, m)
        if k == 8: return 'cmp/eq #%d,r0' % s8(i)
        b = {9:'bt',11:'bf',13:'bt/s',15:'bf/s'}
        if k in b: return '%s %08x' % (b[k], a+4+s8(i)*2)
    if t == 9: return 'mov.w =%d,%s' % (struct.unpack('<h', struct.pack('<H', u16(a+4+i*2)))[0], n)
    if t in (10, 11):
        x = w & 0xFFF; x = x-4096 if x > 2047 else x
        return '%s %08x' % ('bra' if t == 10 else 'bsr', a+4+x*2)
    if t == 13: return 'mov.l =%08x,%s' % (u32((a & ~3)+4+i*4), n)
    if t == 14: return 'mov #%d,%s' % (s8(i), n)
    return '.word %04x' % w
def show(x, y):
    for a in range(x, y, 2): print('%08x  %s' % (a, dis(a)))
if __name__ == '__main__': show(int(sys.argv[1], 16), int(sys.argv[2], 16))
