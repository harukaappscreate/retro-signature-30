# The pictures on the 3D machine are the files for the factory: red = open gold, green = white print, blue = copper under the solder mask
# usage: python3 make_textures.py GERBER_FOLDER OUT_FOLDER     (needs gerbv, opencv, numpy)
import subprocess, sys, os, glob, cv2, numpy as np
I,O=sys.argv[1:3]; K=float(sys.argv[3]) if len(sys.argv)>3 else 8; W,H=250.0,421.51; os.makedirs(O,exist_ok=True)
def lay(n,k):
    f=glob.glob(f'{I}/*{n}')[0]; d=25.4*k
    subprocess.run(['gerbv','-x','png','-D',f'{d:.3f}','-O','0.0000x0.0000','-W',f'{W/25.4:.5f}x{H/25.4:.5f}','-B','0','-b#000000','-f#FFFFFF','-o',O+'/_l.png',f],capture_output=True); i=cv2.imread(O+'/_l.png',0); return cv2.convertScaleAbs(i,alpha=255.0/i.max())     # gerbv paints half transparent
def side(s,ext,k,ss):
    cu,mk,sk=(lay(f'{s}_{n}.{e}',k*ss) for n,e in(('Cu',ext[0]),('Mask',ext[1]),('Silkscreen',ext[2]))); gold=cv2.min(cu,mk); sk=cv2.min(sk,255-mk); under=cv2.min(cu,255-mk)
    size=(int(round(W*k)),int(round(H*k))); r=lambda i:(cv2.resize(i,size,interpolation=cv2.INTER_AREA)//17)*17; return cv2.merge([r(under),r(sk),r(gold)])
for s,ext,k in(('F',('gtl','gts','gto'),K),('B',('gbl','gbs','gbo'),K*5/8)):
    im=side(s,ext,k,3); p=f'{O}/{s.lower()}.webp'; cv2.imwrite(p,im,[cv2.IMWRITE_WEBP_QUALITY,101]); print(p,im.shape,os.path.getsize(p)//1024,'KB')
