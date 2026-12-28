"""Build patched Xeno Crisis copy (same filenames). Source folder is only read."""
import glob, os, shutil, struct, zlib
SRC = r'C:\Everdr\DC\Xeno Crisis'
OUT = r'C:\Everdr\DC\Xeno Crisis patched'
BASE, LBA_SEC, SIZE = 0x8C010000, 96, 9048332
# address: (original bytes, new bytes)
PATCHES = {0x8C041CFA: (bytes.fromhex('ff71'), bytes.fromhex('0900')),  # ammo: add #-1 -> nop
           0x8C041644: (bytes.fromhex('20e2'), bytes.fromhex('10e2')),  # shotgun cooldown 32 -> 16 frames
           # default controls 6 BUTTON :1 (2) -> 6 BUTTON :2 (3), player 1 then player 2
           0x8C01045A: (bytes.fromhex('02e5'), bytes.fromhex('03e5')),
           0x8C0104BE: (bytes.fromhex('02e5'), bytes.fromhex('03e5')),
           # item type table: BFG (9) drops become Vulcan (8)
           0x8C10AAB9: (bytes.fromhex('09'), bytes.fromhex('08')),
           # shotgun (7) drops become the spread gun (3)
           0x8C10AAB7: (bytes.fromhex('07'), bytes.fromhex('03')),
           # roll cancel: was 'roll pressed again', now 'roll button not held' (same timer limit)
           0x8C03F932: (bytes.fromhex('fd51'), bytes.fromhex('fe51')),  # read held, not pressed
           0x8C03F938: (bytes.fromhex('078f'), bytes.fromhex('078d')),  # bf/s -> bt/s
           # wall: a roll ends only when no movement is left (straight in); diagonals slide.
           # Stub in an unused placeholder string; both roll-time wall checks call it.
           0x8C1875C0: (bytes.fromhex('41414141414141410a4141414141414141414141414141414141414141414141'), bytes.fromhex('862f224f06d00b404368082005898485036185851b2008202900264f0b00f668')),
           0x8C1875E0: (bytes.fromhex('41410a41'), bytes.fromhex('0076188c')),
           # co-op revive also works in boss rooms (skip the room-flag block)
           0x8C03F7CE: (bytes.fromhex('098d'), bytes.fromhex('09a0')),
           0x8C03F6C4: (bytes.fromhex('cc82028c'), bytes.fromhex('c075188c')),
           0x8C03FB9C: (bytes.fromhex('cc82028c'), bytes.fromhex('c075188c'))}
# shotgun pellet X/Y velocity tables (112 x s16 each) doubled
_V = {0x8C1BF1B8: (-1014, -1019, -1022), 0x8C1BF308: (-134, -89, -45)}
def velocity(d):
    for t, first in _V.items():
        vals = struct.unpack_from('<112h', d, t - BASE)
        assert vals[:3] == first and max(map(abs, vals)) == 1024
        for k, v in enumerate(vals):
            if v: PATCHES[t + 2*k] = (struct.pack('<h', v), struct.pack('<h', 2*v))
def add_table(d):
    """Left stage-6 pod: the wall check (via table.py) also tests it. d = original program."""
    import struct, table
    def put(a, new):
        while new:
            n = min(len(new), 32 - (a - BASE) % 32)
            PATCHES[a] = (bytes(d[a-BASE:a-BASE+n]), new[:n]); a += n; new = new[n:]
    code = table.assemble(); put(table.ORG, code)
    put(0x8C03486C, struct.pack('<I', table.ORG))          # third caller of the wall check
    assert struct.unpack_from('<I', d, 0x8C03486C-BASE)[0] == table.ORIG
    # backer-name placeholders that now hold code point at an untouched placeholder instead
    n = 0
    for o in range(0, len(d)-3, 4):
        p = struct.unpack_from('<I', d, o)[0]
        if 0x8C1875A0 <= p < 0x8C1875E4 or table.ORG - 40 <= p < table.ORG + len(code):
            put(BASE+o, struct.pack('<I', 0x8C1872BC)); n += 1
    print('table code', len(code), 'bytes,', n, 'name pointers moved')
def add_emerge(d):
    """Pod enemy rising from the floor (first 4 frames): white ground ring (colour 1) around its base."""
    def tw(x, y):
        r = 0
        for i in range(10): r |= ((y >> i) & 1) << (2*i) | ((x >> i) & 1) << (2*i+1)
        return r
    new = {}
    for rec in (0x8C12FFC4, 0x8C12FFDC, 0x8C12FFF4, 0x8C13000C):
        u, v, du, dv, pg = struct.unpack_from('<ffffI', d, rec-BASE+4)
        x0, y0, w, h = (round(a*1024) for a in (u, v, du, dv))
        assert (w, h, pg) == (32, 32, 6)
        base = 0x8C25BDFC + pg*0x80040 + 16
        inside = lambda x, y: ((x-15.5)/15.5)**2 + ((y-24.5)/7)**2 <= 1
        for y in range(h):
            for x in range(w):
                if not inside(x, y) or all(inside(x+a, y+b) for a, b in ((-1,0),(1,0),(0,-1),(0,1))): continue
                n = tw(x0+x, y0+y); a = base + n//2
                b = new.get(a, d[a-BASE])
                if ((b >> 4) if n & 1 else (b & 15)) not in (0, 15): continue      # keep the creature itself
                new[a] = (b & 0x0F) | 0x10 if n & 1 else (b & 0xF0) | 1
    for a, b in new.items():
        assert a not in PATCHES
        PATCHES[a] = (bytes([d[a-BASE]]), bytes([b]))

def add_shadow(d):
    """Ceiling-drop shadow (4 growing frames): white rim (colour 1) around the black (15) ellipse."""
    import struct
    def tw(x, y): return sum(((y>>i)&1) << (2*i) | ((x>>i)&1) << (2*i+1) for i in range(10))
    new = {}
    for rec in (0x8C12EEE4, 0x8C12EEFC, 0x8C12EF14, 0x8C12EF2C):
        u, v, du, dv, pg = struct.unpack_from('<ffffI', d, rec-BASE+4)
        x0, y0, w, h = (round(a*1024) for a in (u, v, du, dv))
        base = 0x8C25BDFC + pg*0x80040 + 16
        def get(x, y):
            n = tw(x, y); b = d[base-BASE+n//2]; return b >> 4 if n & 1 else b & 15
        solid = {(x, y) for x in range(x0, x0+w) for y in range(y0, y0+h) if get(x, y)}
        assert (w, h) == (16, 8) and {get(x, y) for x, y in solid} == {15}
        for x, y in solid:
            if not {(x-1, y), (x+1, y), (x, y-1), (x, y+1)} <= solid:
                n = tw(x, y); a = base + n//2
                b = new.get(a, d[a-BASE])
                new[a] = (b & 0x0F) | 0x10 if n & 1 else (b & 0xF0) | 0x01
    for a, b in new.items():
        assert a not in PATCHES
        PATCHES[a] = (bytes([d[a-BASE]]), bytes([b]))
    print('shadow bytes', len(new))
def add_music(d):
    """Title song is the last track of session 1: play it by sector range so the drive knows where it ends."""
    import struct, glob, os
    size = {int(p[p.rindex('(Track ')+7:-5]): os.path.getsize(p)//2352 for p in glob.glob(SRC+r'\*.bin')}
    start = 150 + sum(size[n] for n in range(1, 20)) + 150
    end = 150 + sum(size[n] for n in range(1, 21)) - 1
    ORG, PLAY = 0x8C187300, 0x8C079124
    code = struct.pack('<12H', 0x6073, 0x8801, 0x8B05, 0x6043, 0x8814, 0x8B02, 0xD402, 0xD503, 0xE702,
                       0xD003, 0x402B, 0x0009) + struct.pack('<3I', start, end, PLAY)
    def put(a, new):
        while new:
            n = min(len(new), 32 - (a - BASE) % 32)
            assert a not in PATCHES
            PATCHES[a] = (bytes(d[a-BASE:a-BASE+n]), new[:n]); a += n; new = new[n:]
    put(ORG, code)
    calls = moved = 0
    for o in range(0, len(d)-3, 4):
        p = struct.unpack_from('<I', d, o)[0]
        if p == PLAY: put(BASE+o, struct.pack('<I', ORG)); calls += 1
        elif ORG - 40 <= p < ORG + len(code): put(BASE+o, struct.pack('<I', 0x8C1872BC)); moved += 1
    print('music: track 20 sectors', start, end, '| callers', calls, '| name pointers moved', moved)
def add_items(d):
    """Shop changes; see items.py."""
    import struct, items
    code, lab, blob, dead = items.assemble()
    def put(a, new):
        while new:
            n = min(len(new), 32 - (a - BASE) % 32)
            PATCHES[a] = (bytes(d[a-BASE:a-BASE+n]), new[:n]); a += n; new = new[n:]
    put(items.ORG, code); put(items.TEXT, blob)
    for a, v in dead.items(): put(a, v)
    import glyphs
    px = glyphs.patch(d, BASE)
    run = []
    for a in sorted(a for a in px if px[a] != d[a-BASE]) + [0]:
        if run and a != run[-1] + 1: put(run[0], bytes(px[x] for x in run)); run = []
        run.append(a)
    def repoint(at, old, new):
        assert struct.unpack_from('<I', d, at-BASE)[0] == old, hex(at); assert at not in PATCHES; put(at, struct.pack('<I', new))
    repoint(0x8C042B3C, items.SETW, lab['pickup'])
    U = [a for a in range(0x8C03ECD0 & ~3, 0x8C03F200, 4) if struct.unpack_from('<I', d, a-BASE)[0] == items.SETW]
    i = struct.unpack_from('<H', d, 0x8C03ECD0-BASE)[0]; assert i >> 12 == 0xD
    repoint((0x8C03ECD0 & ~3) + 4 + 4*(i & 255), items.SETW, lab['stage'])
    for at in (0x8C0373D0, 0x8C03786C): repoint(at, items.COST, lab['cost'])
    repoint(0x8C037894, items.SOUND, lab['bought'])
    for at in (0x8C0378A8, 0x8C037B00): repoint(at, items.DESC, lab['desc'])
    i = struct.unpack_from('<H', d, 0x8C037A2A-BASE)[0]; assert i >> 12 == 0xD
    repoint((0x8C037A2A & ~3) + 4 + 4*(i & 255), items.DRAW, lab['draw'])
    i = struct.unpack_from('<H', d, 0x8C025AA6-BASE)[0]; assert i >> 12 == 0xD
    repoint((0x8C025AA6 & ~3) + 4 + 4*(i & 255), items.RESET, lab['reset'])
    def ins(at, old, new):
        assert struct.unpack_from('<H', d, at-BASE)[0] == old, (hex(at), hex(struct.unpack_from('<H', d, at-BASE)[0])); put(at, struct.pack('<H', new))
    ins(0x8C0428D8, struct.unpack_from('<H', d, 0x8C0428D8-BASE)[0], 0x0009)   # pickup no longer writes 20 itself
    ins(0x8C037588, 0xE107, 0xE108); ins(0x8C0375FC, 0xE107, 0xE109)           # cursor can reach slot 9
    ins(0x8C03734C, 0xE406, 0xE40F); ins(0x8C037348, 0xE551, 0xE549)           # ammo price 6 -> 15
    import pausevul
    pc, pl = pausevul.assemble(lab['draw'])
    assert d[0x8C8A9A90-BASE:0x8C8A9A90-BASE+9] == b'Copyright' and pausevul.VARS + len(pc) < 0x8C8AA000
    put(pausevul.CUT, b'\0'); put(pausevul.VARS, pc)
    repoint(0x8C03CB50, pausevul.PRINT, pl['print'])
    repoint(0x8C032BF0, pausevul.PADS, pl['frame'])
    repoint(0x8C033270, pausevul.UNPAUSE, pl['unpause'])
    repoint(0x8C037878, pausevul.PIP, pl['pips'])
    repoint(0x8C037F74, items.DRAW, pl['first'])               # first draw when the shop opens
    w = struct.unpack_from('<H', d, 0x8C0377BE-BASE)[0]; assert w >> 12 == 0xD
    at = (0x8C0377BE & ~3) + 4 + 4*(w & 255)
    users = [a for a in range(at-1024, at, 2) if struct.unpack_from('<H', d, a-BASE)[0] >> 12 == 0xD and (a & ~3) + 4 + 4*(struct.unpack_from('<H', d, a-BASE)[0] & 255) == at]
    print('shop close literal users', [hex(a) for a in users])
    repoint(at, pausevul.CLOSE, pl['close'])
    w = struct.unpack_from('<H', d, 0x8C0377FC-BASE)[0]; assert w >> 12 == 0xD
    repoint((0x8C0377FC & ~3) + 4 + 4*(w & 255), pausevul.GREY, pl['grey'])
    w = struct.unpack_from('<H', d, 0x8C06C902-BASE)[0]; assert w >> 12 == 0xD
    at = (0x8C06C902 & ~3) + 4 + 4*(w & 255)
    users = [a for a in range(at-1024, at, 2) if struct.unpack_from('<H', d, a-BASE)[0] >> 12 == 0xD and (a & ~3) + 4 + 4*(struct.unpack_from('<H', d, a-BASE)[0] & 255) == at]
    assert users == [0x8C06C902], users
    repoint(at, pausevul.BULLET, pl['turret'])
    ins(0x8C041B56, 0xE206, 0xE203)                                           # homing gun cooldown 6 -> 3 frames
    ins(0x8C037434, 0xE406, 0xE40F); ins(0x8C037430, 0xE551, 0xE549)          # second place that draws the Vulcan price
    import rescue
    rc, rl = rescue.assemble()
    assert d[rescue.CUT-BASE:rescue.CUT-BASE+9] == b'Copyright'
    put(rescue.CUT, b'\0')       # (the rescue code itself is now in extras.py)
    def literal1(at, old, new):
        assert struct.unpack_from('<I', d, at-BASE)[0] == old, hex(at); assert at not in PATCHES; put(at, struct.pack('<I', new))
    import front
    fc, fl = front.assemble()
    assert pausevul.VARS + len(pc) <= front.ORG
    put(front.ORG, fc)
    px = front.pixels(d, BASE)
    run = []
    for a in sorted(a for a in px if px[a] != d[a-BASE]) + [0]:
        if run and a != run[-1] + 1: put(run[0], bytes(px[x] for x in run)); run = []
        run.append(a)
    def literal(at, old, new, also=()):
        w = struct.unpack_from('<H', d, at-BASE)[0]; assert w >> 12 == 0xD
        lit = (at & ~3) + 4 + 4*(w & 255)
        users = [a for a in range(lit-1024, lit, 2) if struct.unpack_from('<H', d, a-BASE)[0] >> 12 == 0xD and (a & ~3) + 4 + 4*(struct.unpack_from('<H', d, a-BASE)[0] & 255) == lit]
        assert users == sorted([at, *also]), [hex(a) for a in users]
        repoint(lit, old, new)
    literal(0x8C02DF90, front.MENUTEXT, fl['title'], (0x8C02DF38, 0x8C02DF58, 0x8C02DF6C))
    literal(0x8C02E47A, front.MENUTEXT, fl['title'], (0x8C02E434, 0x8C02E44C, 0x8C02E464))     # title redrawn after Options
    literal(0x8C0310D4, front.TALL, fl['open'])
    literal(0x8C030354, front.SYNC, fl['tick'])
    repoint(front.SELECT_AT, front.SELECT, fl['leave'])
    print('title and select code', len(fc), 'bytes, ends', hex(front.ORG + len(fc)))
    print('pause code', len(pc), 'bytes')
    moved = 0
    for o in range(0, len(d)-3, 4):
        p = struct.unpack_from('<I', d, o)[0]
        if items.TEXT + 4 <= p < items.ORG + len(code) and BASE+o not in PATCHES and not (items.TEXT <= BASE+o < items.END):
            put(BASE+o, struct.pack('<I', items.TEXT)); moved += 1
    print('shop code', len(code), 'bytes | name pointers moved', moved)
def read_exe(raw):
    data = b''.join(raw[i*2352+24:i*2352+2072] for i in range(len(raw)//2352))[LBA_SEC*2048:LBA_SEC*2048+SIZE]
    out = bytearray(SIZE)
    for o, p in blocks(SIZE).items():
        n = min(32, SIZE-o); out[o:o+n] = data[p:p+n]
    return out

def blocks(n):
    """Source offset -> descrambled offset for each 32-byte block (Dreamcast scramble)."""
    seed = n & 0xffff; pos = 0; left = n; c = 0x200000; m = {}
    while c >= 32:
        while left >= c:
            k = c // 32; idx = list(range(k))
            for i in range(k-1, -1, -1):
                seed = (seed*2109 + 9273) & 0x7fff
                x = (((seed + 0xc000) & 0xffff) * i) >> 16
                idx[i], idx[x] = idx[x], idx[i]
                m[pos + 32*idx[i]] = n - left; left -= 32
            pos += c
        c >>= 1
    for o in range(pos, n, 32): m[o] = n - left; left -= 32
    return m

# CD sector EDC / ECC (mode 2 form 1)
F = [(i << 1) ^ (0x11D if i & 0x80 else 0) for i in range(256)]
B = [0]*256
for i in range(256): B[i ^ F[i]] = i
E = []
for i in range(256):
    e = i
    for _ in range(8): e = (e >> 1) ^ (0xD8018001 if e & 1 else 0)
    E.append(e)
def ecc(src, major, minor, mmult, minc):
    size = major*minor; out = bytearray(major*2)
    for a in range(major):
        i = (a >> 1)*mmult + (a & 1); x = y = 0
        for _ in range(minor):
            t = src[i]; i += minc
            if i >= size: i -= size
            x ^= t; y ^= t; x = F[x]
        x = B[F[x] ^ y]; out[a] = x; out[a+major] = x ^ y
    return out
def fix(sec):
    s = bytearray(sec); assert s[15] == 2 and not s[18] & 0x20
    edc = 0
    for v in s[16:2072]: edc = (edc >> 8) ^ E[(edc ^ v) & 0xff]
    s[2072:2076] = struct.pack('<I', edc)
    hdr = s[12:16]; s[12:16] = bytes(4)
    s[2076:2248] = ecc(s[12:2076], 86, 24, 2, 86)
    s[2248:2352] = ecc(s[12:2248], 52, 43, 86, 88)
    s[12:16] = hdr
    return bytes(s)

os.makedirs(OUT, exist_ok=True)
def out_name(f): return 'Xeno Crisis Respawned.cue' if f.endswith('.cue') else f  # track names unchanged
for f in os.listdir(SRC): shutil.copyfile(os.path.join(SRC, f), os.path.join(OUT, out_name(f)))
t21 = glob.glob(glob.escape(OUT) + r'\*(Track 21).bin')[0]
raw = bytearray(open(t21, 'rb').read())
assert zlib.crc32(raw) == 0x53A24F83
velocity(read_exe(raw)); add_table(read_exe(raw)); add_shadow(read_exe(raw)); add_emerge(read_exe(raw)); add_music(read_exe(raw)); add_items(read_exe(raw))
m = blocks(SIZE); dirty = set()
for addr, (old, new) in PATCHES.items():
    off = addr - BASE; blk = off & ~31; assert off % 32 + len(old) <= 32
    p = m[blk] + off % 32
    for k in range(len(old)):
        sec, o = LBA_SEC + (p+k)//2048, (p+k) % 2048
        i = sec*2352 + 24 + o
        assert raw[i] == old[k], (hex(addr), raw[i], old[k])
        if sec not in dirty:
            s = bytes(raw[sec*2352:(sec+1)*2352]); assert fix(s) == s, 'EDC/ECC check failed'; dirty.add(sec)
        raw[i] = new[k]
for sec in dirty: raw[sec*2352:(sec+1)*2352] = fix(raw[sec*2352:(sec+1)*2352])
open(t21, 'wb').write(raw)
orig = open(glob.glob(glob.escape(SRC) + r'\*(Track 21).bin')[0], 'rb').read()
want = read_exe(orig)
for addr, (o_, n_) in PATCHES.items(): want[addr-BASE:addr-BASE+len(n_)] = n_
assert read_exe(raw) == want, 'unexpected program bytes'
assert all(fix(bytes(raw[s*2352:(s+1)*2352])) == raw[s*2352:(s+1)*2352] for s in dirty)
print('program verified,', len(PATCHES), 'patches')
print('sectors changed', sorted(dirty), 'bytes differing', sum(a != b for a, b in zip(orig, raw)))
others = [f for f in os.listdir(SRC) if '(Track 21)' not in f]
print('other files identical', all(open(os.path.join(SRC,f),'rb').read() == open(os.path.join(OUT,out_name(f)),'rb').read() for f in others), len(others))

# Testing aid only: second cue in the same folder that starts with the shotgun (set-weapon arg 0 -> 7)
test = bytearray(raw)
addr, old, new = 0x8C03ECD2, bytes.fromhex('00e6'), bytes.fromhex('07e6')
off = addr - BASE; p = m[off & ~31] + off % 32; touched = set()
for k in range(2):
    sec, o = LBA_SEC + (p+k)//2048, (p+k) % 2048
    assert test[sec*2352+24+o] == old[k]; test[sec*2352+24+o] = new[k]; touched.add(sec)
for sec in touched: test[sec*2352:(sec+1)*2352] = fix(test[sec*2352:(sec+1)*2352])
a, b = read_exe(raw), read_exe(test)
assert [i for i in range(SIZE) if a[i] != b[i]] == [off], 'unexpected test bytes'
name = os.path.basename(t21); tname = name.replace('(Track 21)', '(Track 21 shotgun test)')
open(os.path.join(OUT, tname), 'wb').write(test)
cue = open(os.path.join(OUT, 'Xeno Crisis Respawned.cue'), 'rb').read()
assert cue.count(name.encode()) == 1
open(os.path.join(OUT, 'Xeno Crisis Shotgun Test.cue'), 'wb').write(cue.replace(name.encode(), tname.encode()))
print('shotgun test cue written and verified')
