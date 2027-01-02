"""Shop: ammo item sells the Vulcan (15 tags); ninth item adds 10 s of gun time, twice (30 tags each)."""
import struct
ORG, END = 0x8C187328, 0x8C1875C0
TEXT, TEXT_END = 0x8C1872BC, 0x8C187300
LABEL = 0x8C1876C0
W0, CURSOR, SHOPPER, LANG, MODE = 0x8C8D674C, 0x8C8F82EA, 0x8C8F82EB, 0x8C8F813E, 0x8C8F80DF
SETW, COST, SOUND, DESC, DRAW, RESET = 0x8C03E8F8, 0x8C037060, 0x8C03B77C, 0x8C0370F4, 0x8C0372E0, 0x8C043358
NUMBER, ATTR, GREY, KILL = 0x8C0443C8, 0x8C01B8A8, 0x8C01B734, 0x8C01B1C8
SLOT9, OFFS, T14, T34 = 0x8C8A9AF0, 0x8C1BC640, 0x8C187D14, 0x8C187D34

class Asm:
    def __init__(s,org=ORG): s.org=org; s.b=bytearray(); s.lab={}; s.br=[]; s.lit=[]; s.fix=[]
    def pc(s): return s.org+len(s.b)
    def w(s,v): s.b+=struct.pack('<H',v&0xFFFF)
    def L(s,n): assert n not in s.lab; s.lab[n]=s.pc()
    def li(s,n,v): s.lit.append((len(s.b),n,v)); s.w(0)          # mov.l =v,Rn  (v: int or label)
    def mi(s,n,i): assert -128<=i<128; s.w(0xE000|n<<8|i&255)
    def mr(s,m,n): s.w(0x6003|n<<8|m<<4)
    def lb(s,m,n): s.w(0x6000|n<<8|m<<4); s.w(0x600C|n<<8|n<<4)  # load byte, zero extended
    def sb(s,m,n): s.w(0x2000|n<<8|m<<4)
    def ll(s,m,n): s.w(0x6002|n<<8|m<<4)
    def sl(s,m,n): s.w(0x2002|n<<8|m<<4)
    def push(s,m): s.w(0x2F06|m<<4)
    def pop(s,n): s.w(0x60F6|n<<8)
    def pushpr(s): s.w(0x4F22)
    def poppr(s): s.w(0x4F26)
    def jsr(s,n): s.w(0x400B|n<<8)
    def jmp(s,n): s.w(0x402B|n<<8)
    def rts(s): s.w(0x000B)
    def nop(s): s.w(0x0009)
    def cmpi(s,i): s.w(0x8800|i&255)
    def cmpeq(s,m,n): s.w(0x3000|n<<8|m<<4)
    def cmphs(s,m,n): s.w(0x3002|n<<8|m<<4)
    def tst(s,m,n): s.w(0x2008|n<<8|m<<4)
    def addi(s,n,i): s.w(0x7000|n<<8|i&255)
    def add(s,m,n): s.w(0x300C|n<<8|m<<4)
    def shll2(s,n): s.w(0x4008|n<<8)
    def bt(s,l): s.br.append((len(s.b),0x8900,l)); s.w(0)
    def bf(s,l): s.br.append((len(s.b),0x8B00,l)); s.w(0)
    def bra(s,l): s.br.append((len(s.b),0xA000,l)); s.w(0)
    def call(s,f,n=1): s.li(n,f); s.jsr(n)                       # caller supplies the delay slot
    def finish(s):
        for o,op,l in s.br:
            d=(s.lab[l]-(s.org+o+4))//2
            if op==0xA000: assert -2048<=d<2048; v=op|d&0xFFF
            else: assert -128<=d<128, l; v=op|d&255
            struct.pack_into('<H',s.b,o,v)
        s.flush()
        for o,v in s.fix: struct.pack_into('<I',s.b,o,s.lab[v])
        return bytes(s.b)
    def flush(s):
        """Put the pending literals here (only where code never runs on into them)."""
        while (s.org+len(s.b))%4: s.w(0x0009)
        pool={}
        for o,n,v in s.lit:
            if v not in pool:
                pool[v]=s.pc()
                if isinstance(v,str): s.fix.append((len(s.b),v)); s.b+=bytes(4)
                else: s.b+=struct.pack('<I',v)
            d=(pool[v]-((s.org+o&~3)+4))//4; assert 0<=d<256
            struct.pack_into('<H',s.b,o,0xD000|n<<8|d)
        s.lit=[]

def assemble():
    a=Asm()
    # ---- data (zeroed again on every new game)
    a.L('own'); a.w(0)            # purchases of the time item, one byte per player
    a.L('vul'); a.w(0)            # Vulcan held until used on the pause screen, one byte per player
    text={}; dead={}; blob=bytearray(b'AAA\0')     # moved name pointers show "AAA"
    # the Italian ammo description is unused once the pointers move: it holds the two names
    for k,v,at in (('n3','TEMPORARY VULCAN.',0x8C1811A0),('n9','GUN TIME',0x8C1811B4)):
        dead[at]=v.encode()+b'\0'; text[k]=(at,len(v))
    v='PAUSE TO USE.\nREPURCHASABLE.'; b=v.encode()+b'\0'
    text['d3']=(TEXT+len(blob),len(v)); blob+=b+b'\0'*(len(b)%2)
    for k,v,at,room in (('d9','10 MORE SECONDS\nPER GUN',0x8C17FBD0,30),):
        b=v.encode()+b'\0'; assert len(b)<=room; dead[at]=b; text[k]=(at,len(v))
    # ---- r3 = 0/1 : which player owns the weapon struct in r5
    def player_from_r5():
        a.li(2,W0); a.mi(3,0); a.cmpeq(2,5); l='p%x'%a.pc(); a.bt(l); a.mi(3,1); a.L(l)
    # ---- r3 = 0/1 : who is shopping (the byte is already 0 or 1)
    def shopper():
        a.li(2,SHOPPER); a.w(0x6000|3<<8|2<<4)
    def byte_addr(label,reg=2): a.li(reg,label); a.add(3,reg)
    # ---- set weapon for a picked-up gun (other callers of this literal pass straight through)
    a.L('pickup')
    a.w(0x002A)                                                 # sts pr,r0
    a.li(1,0x8C0428CC); a.cmpeq(1,0); a.bf('setw_tail')
    a.L('give'); a.pushpr(); a.push(5); a.call(SETW); a.nop()   # then start the timer
    a.pop(5); player_from_r5(); byte_addr('own'); a.lb(2,0); a.mr(0,2); a.shll2(0); a.add(2,0); a.addi(0,20)
    a.w(0x8000|5<<4|13); a.poppr(); a.rts(); a.nop()            # mov.b r0,@(13,r5): 20 + 5 * owned (1 unit = 2 s)
    a.L('setw_tail'); a.li(1,SETW); a.jmp(1); a.nop()
    # ---- set weapon at stage start
    a.L('stage')                                                # remember each player's struct for the pause screen
    player_from_r5(); a.shll2(3); a.li(2,0x8C8A9AE0); a.add(3,2); a.sl(4,2); a.bra('setw_tail'); a.nop()
    # ---- price of item r4 (0 = cannot buy); uses r0-r3 only
    a.L('cost')
    a.mr(4,0); a.cmpi(3); a.bt('c3'); a.cmpi(9); a.bt('c9')
    a.cmpi(5); a.bf('cgo'); a.li(1,0x8C90697C); a.lb(1,2); a.tst(2,2); a.bf('c0'); a.L('cgo')   # Ultra Hard: no grenade power
    a.li(1,COST); a.jmp(1); a.nop()
    a.L('c3'); shopper(); byte_addr('vul'); a.lb(2,1); a.tst(1,1); a.bf('c0'); a.rts(); a.mi(0,15)
    a.L('c9'); shopper(); byte_addr('own'); a.lb(2,1); a.mr(1,0); a.cmpi(3); a.bt('c0'); a.rts(); a.mi(0,30)
    a.L('c0'); a.rts(); a.mi(0,0)
    # ---- price number of the ninth slot (only on the normal shop)
    a.L('draw9')
    a.li(2,MODE); a.lb(2,3); a.tst(3,3); a.bf('d_no')
    a.pushpr(); a.push(8)
    a.li(1,SLOT9); a.ll(1,4); a.tst(4,4); a.bt('d_new'); a.call(KILL); a.nop(); a.L('d_new')
    shopper(); byte_addr('own'); a.lb(2,8); a.mi(4,30)
    a.mi(5,73); a.mi(6,143-256); a.w(0x600C|6<<8|6<<4)          # extu.b r6 -> 143
    a.li(7,0x4000); a.call(NUMBER); a.nop()
    a.li(1,SLOT9); a.sl(0,1); a.mr(0,4); a.li(5,0xFFFF8000); a.call(ATTR); a.nop()
    a.mr(8,0); a.cmpi(3); a.bf('d_end')
    a.li(1,SLOT9); a.ll(1,4); a.call(GREY); a.mi(5,1)
    a.L('d_end'); a.li(1,0x8C90A000); a.jsr(1); a.nop(); a.pop(8); a.poppr(); a.L('d_no'); a.rts(); a.nop()   # 8C90A000 = extras.pup
    a.L('draw')
    a.pushpr(); a.call(DRAW); a.nop(); a.poppr(); a.bra('draw9'); a.nop()
    # ---- sound after a successful purchase (r4 = 165): apply the two new items
    a.L('bought')
    a.mr(4,0); a.li(1,165); a.cmpeq(1,0); a.bf('snd')
    a.li(1,CURSOR); a.lb(1,0); a.cmpi(3); a.bt('b3'); a.cmpi(9); a.bf('snd')
    shopper(); byte_addr('own'); a.lb(2,1); a.addi(1,1); a.sb(1,2)
    a.pushpr(); a.push(4); a.push(5)
    a.li(1,'draw9'); a.jsr(1); a.nop()
    a.pop(5); a.pop(4); a.poppr(); a.bra('snd'); a.nop()
    a.L('b3'); shopper(); byte_addr('vul'); a.mi(1,1); a.sb(1,2)
    # undo the game's own "ammo level + 1" (player 1 levels at ..82E4, player 2 at ..82DC)
    a.li(2,0x8C8F82E4+3); a.tst(3,3); a.bt('b_lv'); a.li(2,0x8C8F82DC+3); a.L('b_lv')
    a.lb(2,1); a.addi(1,-1); a.sb(1,2)
    a.L('snd'); a.li(1,SOUND); a.jmp(1); a.nop()
    # ---- name and description: borrow item 0 and point the text tables at our strings
    a.L('desc')
    a.li(1,CURSOR); a.lb(1,0); a.li(5,'txt3'); a.li(6,'len3'); a.cmpi(3); a.bt('t_go')
    a.li(5,'txt9'); a.li(6,'len9'); a.cmpi(9); a.bt('t_go')
    a.li(1,DESC); a.jmp(1); a.nop()
    a.L('t_go'); a.pushpr()
    a.push(8); a.push(9); a.push(10); a.push(11); a.push(12); a.push(13)
    a.mr(0,8)                                                   # r8 = real cursor
    a.li(1,CURSOR); a.mi(2,0); a.sb(2,1)
    a.li(9,OFFS); a.lb(9,10); a.sb(2,9)                         # r10 = saved offset byte 0
    a.li(1,LANG); a.lb(1,1); a.shll2(1)
    a.li(11,T14); a.add(1,11); a.ll(11,12); a.sl(5,11)          # r12 = saved name table
    a.li(13,T34); a.add(1,13); a.ll(13,0); a.push(0); a.sl(6,13)
    a.call(DESC); a.nop()
    a.pop(0); a.sl(0,13); a.sl(12,11); a.sb(10,9); a.li(1,CURSOR); a.sb(8,1)
    a.pop(13); a.pop(12); a.pop(11); a.pop(10); a.pop(9); a.pop(8); a.poppr(); a.rts(); a.nop()
    # ---- new game
    a.L('reset')
    a.li(1,'own'); a.mi(2,0); a.sl(2,1); a.li(1,RESET); a.jmp(1); a.nop()
    # ---- name and description pointers
    while len(a.b)%4: a.w(0)
    for k in '39':
        a.L('txt'+k); a.b+=struct.pack('<II',text['n'+k][0],text['d'+k][0])
    for k in '39':
        a.L('len'+k); a.b+=bytes([0,text['d'+k][1]])
    code=a.finish()
    lab=dict(a.lab); dead[LABEL]=b'^10\\\0'      # glyphs.py: '^' is drawn as '+', '\\' as a small 's'
    assert TEXT+len(blob)<=TEXT_END, len(blob)
    assert ORG+len(code)<=END, hex(ORG+len(code))
    return code, lab, bytes(blob), dead
