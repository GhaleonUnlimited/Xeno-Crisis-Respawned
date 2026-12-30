"""Art changes. 1) Draw a '+' and a small 's' into two font characters no text uses ('^' and '\\').
2) Give the ninth shop slot the same gray box as the others: the shop's lower image (192x64 at 327,587
on page 3) holds boxes at (0,0), (48,0), (0,32) and nothing at (48,32)."""
import struct
FONT, PAGE3, STRIDE = 0x8C163680, 0x8C3DBECC, 0x80040
ART = {
    '^': ['........','..##....','..##....','######..','######..','..##....','..##....','........'],
    '\\': ['........','........','.#####..','##......','.####...','....##..','#####...','........'],
    '{': ['........','.#####..','.#####..','.#####..','.#####..','.#####..','........','........'],
    '}': ['........','.#####..','.#...#..','.#...#..','.#...#..','.#####..','........','........'],
}
def tw(x, y):
    r = 0
    for i in range(10): r |= ((y >> i) & 1) << (2*i) | ((x >> i) & 1) << (2*i+1)
    return r
def patch(d, base):
    """Return {address: new byte} for both characters."""
    new = {}
    for ch, art in ART.items():
        p = struct.unpack_from('<I', d, FONT-base+4*(ord(ch)-32))[0]
        u, v, w, h, page = struct.unpack_from('<4fI', d, p-base)
        u, v = round(u*1024), round(v*1024); assert page in (3, 4) and (round(w*1024), round(h*1024)) == (8, 8), (ch, page)
        pg = PAGE3 + (page-3)*STRIDE
        for y in range(8):
            for x in range(8):
                fill = art[y][x] == '#'
                shadow = x and y and art[y-1][x-1] == '#'
                c = 1 if fill else 15 if shadow else 0
                n = tw(u+x, v+y); a = pg + n//2
                b = new.get(a, d[a-base])
                new[a] = (b & 0x0F) | c << 4 if n & 1 else (b & 0xF0) | c
    pg = PAGE3
    def get(x, y):
        n = tw(x, y); b = d[pg-base+n//2]; return b >> 4 if n & 1 else b & 15
    for y in range(32):
        for x in range(48):
            assert get(327+48+x, 587+32+y) == 0, 'slot 9 area is not blank'
            c = get(327+x, 587+32+y); n = tw(327+48+x, 587+32+y); a = pg + n//2
            b = new.get(a, d[a-base])
            new[a] = (b & 0x0F) | c << 4 if n & 1 else (b & 0xF0) | c
    # EXIT: clear the gray fill (colour 13), keep the frame. Two layouts of the shop have their own exit box.
    for page, x0, y0 in ((3, 327, 619), (5, 3, 547)):
        pg = PAGE3 + (page-3)*STRIDE; cleared = 0
        for y in range(32):
            for x in range(48):
                if get(x0+x, y0+y) != 13: continue
                n = tw(x0+x, y0+y); a = pg + n//2; b = new.get(a, d[a-base])
                new[a] = b & 0x0F if n & 1 else b & 0xF0; cleared += 1
        assert 800 < cleared < 1200, cleared
    # Ammo slot picture (icon frame 21) -> the Vulcan (weapon icon frame 8), both 24x24 on page 8
    pg = PAGE3 + 5*STRIDE
    for y in range(24):
        for x in range(24):
            c = get(87+x, 3+y); n = tw(3+x, 731+y); a = pg + n//2
            b = new.get(a, d[a-base])
            new[a] = (b & 0x0F) | c << 4 if n & 1 else (b & 0xF0) | c
    return new
