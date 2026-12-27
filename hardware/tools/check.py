# design.py のつながりを点検する
import sys; from collections import defaultdict
import libinfo, design as d, pcbnew
from sexp import *
_nl=parse(open('../lib/SignParts.kicad_sym').read())[0]
def sym(l,n):
    if l=='SignParts': return next(s for s in find(_nl,'symbol') if s[1]==n)
    return libinfo.resolve(l,n)
def fpt(name):
    l,n=name.split(':'); p='../lib/SignParts.pretty' if l=='SignParts' else f'/usr/share/kicad/footprints/{l}.pretty'
    return pcbnew.FootprintLoad(p,n)
err=[];warn=[]
nets=defaultdict(list); fc={}
for p in d.PARTS:
    try: ps=libinfo.pins(sym(p['lib'],p['sym']))
    except Exception as e: err.append((p['ref'],'記号が無い',p['lib'],p['sym'])); continue
    nums={q['num'] for q in ps}
    for k in p['pins']:
        if k not in nums: err.append((p['ref'],'記号に無い端子',k))
    for q in ps:
        if q['num'] not in p['pins'] and q['type']!='no_connect': err.append((p['ref'],p['sym'],'つなぎ先を決めていない端子',q['num'],q['name']))
    if p['fp'] not in fc: fc[p['fp']]=fpt(p['fp'])
    f=fc[p['fp']]
    if f is None: err.append((p['ref'],'足形が無い',p['fp'])); continue
    pads={q.GetNumber() for q in f.Pads() if q.GetNumber()}
    for k,n in p['pins'].items():
        if k not in pads: err.append((p['ref'],p['fp'],'足形に無い端子',k,n))
        if n: nets[n].append((p['ref'],k))
    for k in pads-set(p['pins']): warn.append((p['ref'],'使っていないパッド',k))
for n,v in sorted(nets.items()):
    if len({r for r,_ in v})<2: err.append(('NET',n,'相手がいない',v))
refs=[p['ref'] for p in d.PARTS]; assert len(refs)==len(set(refs))
used=[g for g in d.GPIO.values() if g]; assert len(used)==len(set(used)),'GPIO 重複'
assert sorted(d.S3PIN)==[k for k in range(4,40)],'S3 の端子が足りない'
print('部品',len(d.PARTS),'ネット',len(nets),'端子',sum(map(len,nets.values()))); 
from collections import Counter
print('誤り',len(err)); [print('  ',e) for e in err]; print('注意',Counter((w[1],w[2]) for w in warn)); print([w for w in warn][:12])
