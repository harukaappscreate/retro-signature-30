# KiCad 7 の .kicad_mod を読んで、パッド・穴・外形の箱を取り出す（置き場所の下書き用）
import re, math, functools
L='/usr/share/kicad/footprints/'; NP='../lib/SignParts.pretty'
def parse(s):
    out=[];st=[out]
    for t in re.findall(r'"(?:[^"\\]|\\.)*"|\(|\)|[^\s()]+',s):
        if t=='(': n=[];st[-1].append(n);st.append(n)
        elif t==')': st.pop()
        else: st[-1].append(t.strip('"'))
    return out[0]
def get(n,k): return [x for x in n if isinstance(x,list) and x and x[0]==k]
@functools.lru_cache(None)
def load(lib,name):
    r=parse(open((NP if lib=='SignParts' else L+lib+'.pretty')+f'/{name}.kicad_mod').read()); pads=[];crt=[];fab=[]
    for p in get(r,'pad'):
        at=[float(v) for v in get(p,'at')[0][1:]]; sz=[float(v) for v in get(p,'size')[0][1:3]]
        dr=get(p,'drill'); d=None
        if dr: v=[x for x in dr[0][1:] if not isinstance(x,list) and x!='oval']; d=[float(v[0]),float(v[1]) if len(v)>1 else float(v[0])] if v else None
        rot=at[2] if len(at)>2 else 0
        if rot%180==90: sz=sz[::-1]; d=d[::-1] if d else None; rot=0
        if rot%180==0: rot=0
        pads.append(dict(n=p[1],t=p[2],s=p[3],x=at[0],y=at[1],w=sz[0],h=sz[1],d=d,a=rot))
    def pts(n):
        o=[]
        for k in('start','end','mid','center'): 
            for q in get(n,k): o.append((float(q[1]),float(q[2])))
        for q in get(n,'pts'): o+= [(float(a[1]),float(a[2])) for a in get(q,'xy')]
        if n[0]=='fp_circle': c,e=o[-1] if get(n,'center') else o[0],o[0]; c=(float(get(n,'center')[0][1]),float(get(n,'center')[0][2])); e=(float(get(n,'end')[0][1]),float(get(n,'end')[0][2])); R=math.hypot(c[0]-e[0],c[1]-e[1]); o=[(c[0]-R,c[1]-R),(c[0]+R,c[1]+R)]
        return o
    for n in r:
        if isinstance(n,list) and n and str(n[0]).startswith('fp_') and n[0]!='fp_text':
            ly=get(n,'layer'); 
            if not ly: continue
            if 'CrtYd' in ly[0][1]: crt+=pts(n)
            if 'Fab' in ly[0][1]: fab+=pts(n)
    bb=lambda o:(min(a for a,_ in o),min(b for _,b in o),max(a for a,_ in o),max(b for _,b in o))
    allp=[(p['x']-p['w']/2,p['y']-p['h']/2) for p in pads]+[(p['x']+p['w']/2,p['y']+p['h']/2) for p in pads]
    pb=bb(allp or crt); return dict(pads=pads,crt=bb(crt) if crt else pb,fab=bb(fab) if fab else pb,pb=pb)
def fp(name):
    c=load(*name.split(':'))
    if 'SK6812' in name and not any(p['n']=='' for p in c['pads']): c['pads'].append(dict(n='',t='np_thru_hole',s='rect',x=0,y=0,w=3.6,h=3.2,d=[3.6,3.2]))
    return c
