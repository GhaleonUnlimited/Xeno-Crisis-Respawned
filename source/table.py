"""SH4 wrapper for the wall check: when the right stage-6 pod occupies slot B, check again shifted 64px left."""
import struct
ORG=0x8C187600; ORIG=0x8C0282CC
def assemble():
    code=[]; lit32=[]; lit16=[]; labels={}; fix=[]
    def e(w): code.append(w)
    def movl(v,n): fix.append(('L',len(code),v,n)); e(0)
    def movw(v,n): fix.append(('W',len(code),v,n)); e(0)
    def bf(lbl): fix.append(('bf',len(code),lbl,0)); e(0)
    def call(): movl(ORIG,1); e(0x410B); e(0x6483)          # jsr @r1 ; (slot) mov r8,r4
    def check(addr,val,byte=False):
        movl(addr,1); e(0x6110 if byte else 0x6111); movw(val,2); e(0x3120); bf('done')
    def shift(delta):
        for a in (0x8C8F81A0,0x8C8F8178,0x8C8F8198):
            movl(a,1); e(0x6211); movw(delta,3); e(0x323C); e(0x2121)
    for w in (0x2F86,0x2F96,0x4F22,0x6843): e(w)            # push r8,r9,pr ; r8=r4
    call(); e(0x6903)                                       # r9=result
    check(0x8C8F80E0,5,True); check(0x8C8F818E,6,True)      # stage, slot B type
    check(0x8C8F819A,68*64); check(0x8C8F8198,248*64); check(0x8C8F81BE,104*64)
    shift(-64*64); call(); e(0x290B); shift(64*64)          # or r0,r9
    labels['done']=len(code)
    for w in (0x6093,0x4F26,0x69F6,0x000B,0x68F6): e(w)     # r0=r9 ; pop ; rts
    for kind,i,v,n in fix:
        if kind=='W':
            if v not in lit16: lit16.append(v)
    w_at=len(code); code.extend(v&0xFFFF for v in lit16)
    if len(code)%2: code.append(0x0009)
    l_at=len(code)
    for kind,i,v,n in fix:
        if kind=='L' and v not in lit32: lit32.append(v)
    for v in lit32: code.extend([v&0xFFFF,v>>16])
    for kind,i,v,n in fix:
        pc=ORG+2*i
        if kind=='W': disp=(ORG+2*(w_at+lit16.index(v))-(pc+4))//2; assert 0<=disp<256; code[i]=0x9000|n<<8|disp
        elif kind=='L': disp=(ORG+2*l_at+4*lit32.index(v)-((pc&~3)+4))//4; assert 0<=disp<256; code[i]=0xD000|n<<8|disp
        else: disp=labels[v]-(i+2); assert -128<=disp<128; code[i]=0x8B00|disp&255
    return b''.join(struct.pack('<H',w) for w in code)
