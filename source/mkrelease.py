# IPS and xdelta (VCDIFF) patches for Track 21: original -> patched
import glob, hashlib, zlib, os
SRC=r'C:\Everdr\DC\Xeno Crisis'; OUT=r'C:\Everdr\DC\Xeno Crisis patched'; REL=r'C:\Everdr\DC\Xeno Crisis release'
def one(folder):
    f=[p for p in glob.glob(folder+r'\*.bin') if p.endswith('(Track 21).bin')]; assert len(f)==1; return f[0]
a=open(one(SRC),'rb').read(); b=open(one(OUT),'rb').read(); assert len(a)==len(b)<0x1000000
runs=[]; i=0; n=len(a)
while i<n:
    if a[i]==b[i]: i+=1; continue
    j=i+1; last=i
    while j<n and j-last<=6:
        if a[j]!=b[j]: last=j
        j+=1
    runs.append((i,last+1)); i=last+1
ips=bytearray(b'PATCH')
for s,e in runs:
    while s<e:
        if s==0x454F46: s-=1          # offset spelling "EOF"
        l=min(e-s,0xffff); ips+=s.to_bytes(3,'big')+l.to_bytes(2,'big')+b[s:s+l]; s+=l
ips+=b'EOF'
def vi(v):
    r=[v&127]; v>>=7
    while v: r.append(128|(v&127)); v>>=7
    return bytes(reversed(r))
data=bytearray(); inst=bytearray(); addr=bytearray(); p=0
for s,e in runs+[(n,n)]:
    if s>p: inst+=b'\x13'+vi(s-p); addr+=vi(p)      # COPY from source
    if e>s: inst+=b'\x01'+vi(e-s); data+=b[s:e]     # ADD new bytes
    p=e
delta=vi(n)+b'\0'+vi(len(data))+vi(len(inst))+vi(len(addr))+data+inst+addr
xd=b'\xd6\xc3\xc4\x00\x00'+b'\x01'+vi(n)+vi(0)+vi(len(delta))+delta
# read both back and confirm they give the patched file
t=bytearray(a); k=5
while ips[k:k+3]!=b'EOF':
    o=int.from_bytes(ips[k:k+3],'big'); l=int.from_bytes(ips[k+3:k+5],'big'); t[o:o+l]=ips[k+5:k+5+l]; k+=5+l
assert bytes(t)==b
def rd(buf,k):
    v=0
    while True:
        c=buf[k]; k+=1; v=(v<<7)|(c&127)
        if c<128: return v,k
t=bytearray(); ik=ak=dk=0
while ik<len(inst):
    op=inst[ik]; l,ik=rd(inst,ik+1)
    if op==0x13: o,ak=rd(addr,ak); t+=a[o:o+l]
    else: t+=data[dk:dk+l]; dk+=l
assert bytes(t)==b
os.makedirs(REL,exist_ok=True)
open(REL+r'\XenoCrisisRespawned-Track21.ips','wb').write(ips)
open(REL+r'\XenoCrisisRespawned-Track21.xdelta','wb').write(xd)
h=lambda d:(len(d),'%08X'%zlib.crc32(d),hashlib.md5(d).hexdigest())
print('runs',len(runs),'ips',len(ips),'xdelta',len(xd)); print('orig',h(a)); print('patched',h(b))
