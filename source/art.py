"""'RESPAWNED' in the title logo's style: italic chrome letters, blue above, red below, silver rim.
Drawn as 176x24 pixels of title palette 1 (also the logo's and the menu text's palette)."""
from PIL import Image, ImageDraw
W, H = 176, 24
PAL = [0x7c1f,0x112d,0x365f,0x25b6,0x4adf,0x3400,0x3489,0x4884,0x2400,0x5884,0x2529,0x35ad,0x4a52,0x7fff,0x0000,0x4a52]
# letters on a 15x18 grid: polygons; a negative entry (hole) is cut out afterwards
def R(x0,y0,x1,y1): return [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
L = {
 'R': ([[(0,0),(12,0),(15,3),(15,8),(12,11),(15,18),(10,18),(7,11),(5,11),(5,18),(0,18)]], [R(5,4,10,7)]),
 'E': ([[(0,0),(15,0),(14,4),(5,4),(5,7),(12,7),(11,11),(5,11),(5,14),(15,14),(14,18),(0,18)]], []),
 'S': ([[(3,0),(15,0),(14,4),(5,4),(5,7),(12,7),(15,10),(15,15),(12,18),(0,18),(1,14),(10,14),(10,11),(3,11),(0,8),(0,3)]], []),
 'P': ([[(0,0),(12,0),(15,3),(15,9),(12,12),(5,12),(5,18),(0,18)]], [R(5,4,10,8)]),
 'A': ([[(0,18),(0,4),(4,0),(11,0),(15,4),(15,18),(10,18),(10,13),(5,13),(5,18)]], [R(5,4,10,9)]),
 'W': ([[(0,0),(4,0),(4,12),(6,9),(6,4),(10,4),(10,9),(12,12),(12,0),(16,0),(16,18),(11,18),(8,14),(5,18),(0,18)]], []),
 'N': ([[(0,0),(5,0),(10,8),(10,0),(15,0),(15,18),(10,18),(5,10),(5,18),(0,18)]], []),
 'D': ([[(0,0),(11,0),(15,4),(15,14),(11,18),(0,18)]], [R(5,4,10,14)]),
}
def mask():
    m = Image.new('1', (W, H), 0); d = ImageDraw.Draw(m); x = 3
    for ch in 'RESPAWNED':
        polys, holes = L[ch]
        sh = Image.new('1', (18, 19), 0); s = ImageDraw.Draw(sh)
        for p in polys: s.polygon([(a, b) for a, b in p], fill=1)
        for p in holes:
            (x0,y0),_,(x1,y1),_ = p; s.rectangle((x0, y0+1, x1, y1-1), fill=0)
        for y in range(19):                                   # lean right like the logo
            off = (18 - y) // 4
            for i in range(18):
                if sh.getpixel((i, y)) and x+i+off < W: m.putpixel((x+i+off, y+1), 1)
        x += max(a for p in polys for a, b in p) + 3
    d.polygon([(1, 22), (4, 20), (x+1, 20), (x-1, 22)], fill=1)   # underline bar
    return m
def pixels():
    m = mask()
    on = lambda x, y: 0 <= x < W and 0 <= y < H and m.getpixel((x, y))
    BAND = [13,4,4,4,2,2,2,3,1,13,8,5,7,7,9,9,9,7,5,5]          # rows 1..20: sky blue, horizon glint, red
    px = [[0]*W for _ in range(H)]
    for y in range(H):
        for x in range(W):
            if on(x, y):
                c = BAND[min(max(y-1, 0), len(BAND)-1)]
                if y >= 20: c = 13 if y == 20 else 11
                elif not on(x-1, y) or not on(x, y-1): c = 13     # lit rim
                elif not on(x+1, y) or not on(x, y+1): c = 12     # shaded rim
                px[y][x] = c
            elif on(x-1, y) or on(x, y-1) or on(x+1, y) or on(x, y+1) or on(x-1, y-1) or on(x-2, y-2):
                px[y][x] = 14                                     # black outline and drop shadow
    return px
def preview(path):
    im = Image.new('RGB', (W, H), (40, 0, 20))
    for y, row in enumerate(pixels()):
        for x, c in enumerate(row):
            v = PAL[c]
            if c: im.putpixel((x, y), ((v>>10&31)*8, (v>>5&31)*8, (v&31)*8))
    im.resize((W*6, H*6), 0).save(path)
if __name__ == '__main__': preview('art.png')
