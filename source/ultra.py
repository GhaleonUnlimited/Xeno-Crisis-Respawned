"""Adds Ultra Hard to a patched Track 21 in place: python ultra.py <Track21>  (build.py runs it)"""
import glob, os, shutil, subprocess, sys
ns={}; exec(open('mkpatch.py').read().split('os.makedirs(OUT')[0],ns)
# address: (old, new)
ULTRA={0x8C03DF86: ('1f89','02a0'),    # no health drops: a roll for one only restarts the drop timer
       0x8C02599E: ('03e2','00e2'),    # no continues at all: a new game starts with none,
       0x8C0370CC: ('6388','0088')}    # and the shop will not sell one
# area 3 gets area 2's boss: its phase routines, and the 'area 3 has no boss' tests made never true
for t in (0x8C1BF538,0x8C1BF554,0x8C1BF570,0x8C1BF58C,0x8C1BF5A8,0x8C1BF5C4,0x8C1BF5E0):
    from sh4 import u32
    if u32(t+4): ULTRA[t+8]=('00000000',u32(t+4).to_bytes(4,'little').hex())
for a in (0x8C033362,0x8C0342EC,0x8C035424,0x8C034212,0x8C034826,0x8C03592A,0x8C03F296,0x8C03F7B8,0x8C040FFE,0x8C0442E2,0x8C04433E):
    ULTRA[a]=('0288','ff88')               # cmp/eq #2,r0 -> cmp/eq #-1,r0

def no_roll_shield():
    """A roll no longer protects: every 'is the roll timer above 4/5?' test answers no (cmp/hi -> clrt)."""
    from sh4 import u16
    sites=[0x8C03FA3E,0x8C03FA70]                                  # the marine's own hit handling
    for a in range(0x8C056000,0x8C05E500,2):                        # the bosses' contact tests
        w=u16(a)
        if w&0xF0FF==0xE005:
            m=(w>>8)&15
            for b in range(a+2,a+14,2):
                v=u16(b)
                if v&0xF00F==0x3006 and (v>>4)&15==m:
                    if any(u16(x)&0xFF0F==0x840C for x in range(b-14,b,2)): sites.append(b)
                    break
                if v&0xFF00==(0xE000|m<<8): break
    assert len(sites)==44, len(sites)
    return [(a,u16(a).to_bytes(2,'little'),b'\x08\x00') for a in sites]

def purple(base):
    """Title and Options background palette (16 colours, RGB555): red shades turn deep purple."""
    import struct
    from sh4 import d
    at=0x8C0ACC50; old=bytes(d[at-base:at-base+32]); new=[]
    assert old[2:8]==struct.pack('<3H',0x6D2D,0x7DB6,0x7EDF)
    for v in struct.unpack('<16H',old):
        r,g,b=v>>10&31,v>>5&31,v&31
        if r>g+2: r,g,b=r*11//20, g//3, min(31,max(b,r))
        new.append(r<<10|g<<5|b)
    return (at,old,struct.pack('<16H',*new))

def euro_gray(base):
    """Euro Extreme: the shades Extreme turns purple are gray instead. [(address, 4 bytes)] written over the purple."""
    import struct
    at, old, pur = purple(base); gray = bytearray(old)
    for i in range(0, 32, 2):
        v = struct.unpack_from('<H', old, i)[0]
        if old[i:i+2] != pur[i:i+2]:
            y = ((v >> 10 & 31)*2 + (v >> 5 & 31) + (v & 31)) // 4
            struct.pack_into('<H', gray, i, y << 10 | y << 5 | y)
    return [(at+i, bytes(gray[i:i+4])) for i in range(0, 32, 4) if old[i:i+4] != pur[i:i+4]]

def faster_fire(d, base):
    """Ultra: shield troopers and single-shot turrets fire 20% more often."""
    out=[]
    for at,old,new in ((0x8C071592,0xE25A,0xE24B),    # trooper reload 90 -> 75 frames (after a stagger)
                       (0x8C0716FA,0xE15A,0xE14B),    # trooper reload 90 -> 75 frames (after a shot)
                       (0x8C06FAE6,0x703C,0x702C),    # turret first delay (rnd&63)+60 -> +44
                       (0x8C06FCE2,0x703C,0x702C)):   # turret reload: average 91.5 -> 75.5 frames
        o=at-base
        assert bytes(d[o:o+2])==old.to_bytes(2,'little'),hex(at)
        out.append((at,bytes(d[o:o+2]),new.to_bytes(2,'little')))
    return out

def apply(path):
    import turret2, speed, menu, struct
    from sh4 import d                     # original program
    base=ns['BASE']; SIZE=ns['SIZE']
    todo=[(a,bytes.fromhex(o),bytes.fromhex(n)) for a,(o,n) in ULTRA.items()]
    for a,new in turret2.patches(d,base): todo.append((a,bytes(d[a-base:a-base+len(new)]),new))
    for a,(o,n) in speed.patches().items(): todo.append((a,bytes.fromhex(o),bytes.fromhex(n)))
    todo+=no_roll_shield()+[purple(base)]+faster_fire(d,base)
    raw=bytearray(open(path,'rb').read())
    normal=ns['read_exe'](raw); ultra=bytearray(normal)
    for addr,old,new in todo:
        o=addr-base
        assert ultra[o:o+len(old)]==old,hex(addr)
        ultra[o:o+len(new)]=new
        # code that is only reached through a hook is present in both
        if 0x8C8AA190<=addr<0x8C8AA3C0 or 0x8C8A9A90<=addr<0x8C8A9AE0: normal[o:o+len(new)]=new
    import extras
    code,hooks=extras.hooks(normal)
    for addr,old,new in hooks:
        o=addr-base
        for img in (normal,ultra):
            assert img[o:o+len(old)]==old,hex(addr)
            img[o:o+len(new)]=new
    for addr,old,new in extras.ULTRA_ONLY:
        o=addr-base; assert ultra[o:o+len(old)]==old,hex(addr); ultra[o:o+len(new)]=new
    image=menu.build(normal,ultra,0x8C187D14,0x8C187D34,code,extras.ORG,euro_gray(base))
    n=len(image)
    data=bytearray(b''.join(raw[i*2352+24:i*2352+2072] for i in range(len(raw)//2352)))
    start=96*2048
    for o,p in ns['blocks'](n).items():
        k=min(32,n-o); data[start+p:start+p+k]=image[o:o+k]
    # the file's length in the disc directory
    old=struct.pack('<I',SIZE)+struct.pack('>I',SIZE); at=data.find(old); hits=0
    while at>=0:                                          # both directories (ISO 9660 and Joliet)
        name=bytes(data[at+23:at+51])
        assert b'1ST_READ' in name or '1ST_READ'.encode('utf-16-be') in name
        data[at:at+8]=struct.pack('<I',n)+struct.pack('>I',n); hits+=1; at=data.find(old,at+8)
    assert hits==2, hits
    changed=0
    for i in range(len(raw)//2352):
        new=data[i*2048:(i+1)*2048]
        if raw[i*2352+24:i*2352+2072]!=new:
            raw[i*2352+24:i*2352+2072]=new; raw[i*2352:(i+1)*2352]=ns['fix'](raw[i*2352:(i+1)*2352]); changed+=1
    open(path,'wb').write(raw)
    print('ultra patches', len(todo), '| sectors rewritten', changed)
apply(sys.argv[1])
