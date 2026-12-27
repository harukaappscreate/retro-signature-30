# Special Elite (Astigmatic, Apache 2.0) as small pictures with 16 shades, only the letters and sizes that the paper needs
# usage: python3 make_font.py FONT.ttf   -> ../src/font.bin, ../src/font.rs
import sys, io
from fontTools.ttLib import TTFont
from PIL import ImageFont, Image, ImageDraw
t=TTFont(sys.argv[1]); t.flavor=None; b=io.BytesIO(); t.save(b)
CAPS='ABCDEFGHIJKLMNOPQRSTUVWXYZ._- '; SETS=[(30,CAPS),(27,CAPS),(23,CAPS),(19,CAPS),(17,'TYPEANM '),(11,'ABCDEFGbmajorin0123456789= ')]
data=bytearray(); gl=[]; sizes=[]
for px,chars in SETS:
    b.seek(0); f=ImageFont.truetype(b,px); asc,desc=f.getmetrics(); first=len(gl)
    for c in sorted(set(chars)):
        x0,y0,x1,y1=f.getbbox(c,anchor='ls'); w,h=max(0,x1-x0),max(0,y1-y0); at=len(data)
        if c!=' ':
            im=Image.new('L',(w,h),0); ImageDraw.Draw(im).text((-x0,-y0),c,font=f,fill=255,anchor='ls'); v=[min(15,(p*15+127)//255) for p in im.tobytes()]
            if len(v)%2: v.append(0)
            data+=bytes(a|q<<4 for a,q in zip(v[::2],v[1::2]))
        else: w=h=0
        gl.append((ord(c),at,w,h,x0 if w else 0,y0 if w else 0,round(f.getlength(c)*16)))
    sizes.append((px,first,len(gl)-first,round((asc-desc)/2)))
open('../src/font.bin','wb').write(data)
with open('../src/font.rs','w') as o:
    o.write('//! Made by font/make_font.py from the font Special Elite (c) Astigmatic, Apache License 2.0.\n\n/// Two pixels in a byte, 0 to 15.\npub static DOTS: &[u8] = include_bytes!("font.bin");\n\npub struct Glyph {\n    pub letter: u8,\n    pub at: u16,\n    pub w: u8,\n    pub h: u8,\n    pub x: i8,\n    pub y: i8,\n    /// In sixteenths of a pixel.\n    pub step: u16,\n}\npub struct Size {\n    pub first: u8,\n    pub count: u8,\n    /// From the middle of a line down to its base.\n    pub base: i8,\n}\n#[rustfmt::skip]\npub static SIZES: [Size; %d] = [\n'%len(sizes))
    for s in sizes: o.write('    Size { first: %d, count: %d, base: %d }, // %d px\n'%(*s[1:],s[0]))
    o.write('];\n#[rustfmt::skip]\npub static GLYPHS: [Glyph; %d] = [\n'%len(gl))
    for g in gl: o.write("    Glyph { letter: %d, at: %d, w: %d, h: %d, x: %d, y: %d, step: %d },\n"%g)
    o.write('];\n')
print(len(data),'bytes',len(gl),'letters',sizes)
