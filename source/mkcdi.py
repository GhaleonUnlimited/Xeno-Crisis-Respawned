# DiscJuggler 3.5 CDI from the patched BIN/CUE: session 1 = audio tracks, session 2 = data track
import glob, os, struct
import sys
OUT=sys.argv[1] if len(sys.argv)>1 else r'C:\Everdr\DC\Xeno Crisis patched'
DST=os.path.join(OUT, sys.argv[2] if len(sys.argv)>2 else 'Xeno Crisis Respawned.cdi')
bins={}
for p in glob.glob(OUT+r'\*.bin'):
    if p.endswith(').bin') and 'shotgun' not in p:
        bins[int(p[p.rindex('(Track ')+7:-5])]=p
assert sorted(bins)==list(range(1,22))
tracks=[]; lba=0
for n in range(1,22):
    sectors=os.path.getsize(bins[n])//2352
    if n==21: lba+=11400-150            # lead-out, lead-in and pregap between sessions
    extra=150 if n in (1,21) else 0     # pregap not stored in the bin; other bins include it
    total=sectors+extra
    tracks.append(dict(n=n,path=bins[n],extra=extra,pre=150,length=total-150,total=total,lba=lba,data=n==21))
    lba+=total
assert tracks[-1]['lba']==240613, tracks[-1]['lba']
end=tracks[-1]['lba']+tracks[-1]['total']
name=b'XenoCrisisRespawned.cdi'; vol=b'XENOCRISIS'
MARK=bytes.fromhex('00000100 0000ffffffff'.replace(' ',''))
def prefix():
    h=bytearray(31)
    for o,v in ((0x0b,2),(0x16,0x80),(0x17,0x40),(0x18,0x7e),(0x19,5),(0x1d,0x98)): h[o]=v
    return MARK*2+bytes.fromhex('ab001002')+bytes([len(name)])+name+bytes(h)
def body(t):
    b=bytearray(176)
    b[0]=2
    struct.pack_into('<II',b,2,t['pre'],t['length'])
    b[0x10]=2 if t['data'] else 0
    b[0x18]=t['n']-1
    struct.pack_into('<II',b,0x20,t['lba'],t['total'])
    b[0x38]=2                           # 2352 bytes per sector
    b[0x3c]=4 if t['data'] else 0
    struct.pack_into('<I',b,0x41,t['total'])
    b[0x5a:0x62]=b'\xff'*8; b[0xa0:0xa4]=b'\xff'*4
    for o,v in ((0x62,1),(0x66,0x80),(0x6a,2),(0x6e,0x10),(0x72,0x44),(0x73,0xac)): b[o]=v
    return bytes(b)
sessions=[tracks[:20],tracks[20:]]
hdr=bytearray(struct.pack('<H',2))
for k,s in enumerate(sessions):
    hdr+=struct.pack('<H',len(s))
    for t in s: hdr+=bytes(4)+prefix()+body(t)
    trail=bytearray(13)
    if k==1: trail[0]=2; struct.pack_into('<I',trail,8,s[-1]['lba'])
    hdr+=trail
hdr+=struct.pack('<H',0)+bytes(4)+prefix()
tail=bytearray(42); tail[1]=1; tail[5]=1; tail[38:42]=struct.pack('<I',0x80000006)
hdr+=struct.pack('<I',end)+bytes([len(vol)])+vol+tail
hdr+=struct.pack('<I',len(hdr)+4)
def bcd(v): return (v//10)*16+v%10
def empty(lba):                          # blank mode 2 sector for the data pregap
    f=lba+150
    return b'\0'+b'\xff'*10+b'\0'+bytes([bcd(f//4500),bcd(f//75%60),bcd(f%75),2])+bytes.fromhex('0000200000002000')+bytes(2328)
with open(DST,'wb') as out:
    for t in tracks:
        if t['extra']:
            out.write(b''.join(empty(t['lba']-150+i) for i in range(150)) if t['data'] else bytes(150*2352))
        out.write(open(t['path'],'rb').read())
    out.write(hdr)
# read it back the way cdirip does and compare every track with its source
f=open(DST,'rb'); size=os.path.getsize(DST)
f.seek(size-8); ver,off=struct.unpack('<II',f.read(8)); assert ver==0x80000006
f.seek(size-off)
rd=lambda n:f.read(n); u16=lambda:struct.unpack('<H',rd(2))[0]; u32=lambda:struct.unpack('<I',rd(4))[0]
pos=0; got=[]
for s in range(u16()):
    for i in range(u16()):
        if u32()!=0: rd(8)
        assert rd(10)==MARK and rd(10)==MARK
        rd(4); rd(rd(1)[0]); rd(11); rd(4); rd(4)
        if u32()==0x80000000: rd(8)
        rd(2); pre=u32(); ln=u32(); rd(6); mode=u32(); rd(12); start=u32(); total=u32(); rd(16); ss=u32(); rd(29); rd(5)
        if u32()==0xffffffff: rd(78)
        got.append((pre,ln,mode,start,total,ss))
    rd(4); rd(8); rd(1)
assert got==[(t['pre'],t['length'],2 if t['data'] else 0,t['lba'],t['total'],2) for t in tracks]
for t,g in zip(tracks,got):
    f.seek(pos+t['extra']*2352); src=open(t['path'],'rb').read(); assert f.read(len(src))==src
    pos+=g[4]*2352
assert pos+len(hdr)==size
print('ok',size,'bytes, data track at LBA',tracks[-1]['lba'])
