"""Adds Ultra Hard to a patched Track 21 in place: python ultra.py <Track21>  (build.py runs it)"""
import glob, os, shutil, subprocess, sys
ns={}; exec(open('mkpatch.py').read().split('os.makedirs(OUT')[0],ns)
# address: (old, new)
ULTRA={0x8C041DAA: ('2e8f','2ea0'),    # roll start: always take the 'no roll' branch
       0x8C03DF86: ('1f89','1fa0')}    # health drop: always the small medkit, never the big one
# area 3 gets area 2's boss: its phase routines, and the 'area 3 has no boss' tests made never true
for t in (0x8C1BF538,0x8C1BF554,0x8C1BF570,0x8C1BF58C,0x8C1BF5A8,0x8C1BF5C4,0x8C1BF5E0):
    from sh4 import u32
    if u32(t+4): ULTRA[t+8]=('00000000',u32(t+4).to_bytes(4,'little').hex())
for a in (0x8C033362,0x8C0342EC,0x8C035424,0x8C034212,0x8C034826,0x8C03592A,0x8C03F296,0x8C03F7B8,0x8C040FFE,0x8C0442E2,0x8C04433E):
    ULTRA[a]=('0288','ff88')               # cmp/eq #2,r0 -> cmp/eq #-1,r0

def apply(path):
    import turret2, speed, menu, struct
    from sh4 import d                     # original program
    base=ns['BASE']; SIZE=ns['SIZE']
    todo=[(a,bytes.fromhex(o),bytes.fromhex(n)) for a,(o,n) in ULTRA.items()]
    for a,new in turret2.patches(d,base): todo.append((a,bytes(d[a-base:a-base+len(new)]),new))
    for a,(o,n) in speed.patches().items(): todo.append((a,bytes.fromhex(o),bytes.fromhex(n)))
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
    image=menu.build(normal,ultra,0x8C187D14,0x8C187D34,code,extras.ORG)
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
