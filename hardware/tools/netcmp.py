# KiCad が回路図から読み取ったネットリストと design.py を突き合わせる
import sys; from sexp import *; import design as d
n=parse(open('../'+d.NAME+'.net').read())[0]
got={}
for net in find(find1(n,'nets'),'net'):
    nm=find1(net,'name')[1]
    for nd in find(net,'node'): got[(find1(nd,'ref')[1],find1(nd,'pin')[1])]=nm.split('/')[-1]
want={(p['ref'],k):v for p in d.PARTS for k,v in p['pins'].items()}
bad=[]; 
for k,v in want.items():
    g=got.get(k)
    if v is None:
        if g and not g.startswith('unconnected'): bad.append((k,'未接続のはず',g))
    elif g!=v: bad.append((k,v,g))
extra=[k for k in got if k not in want and not k[0].startswith('#')]
comp={find1(c,'ref')[1]:(find1(c,'value')[1],find1(c,'footprint')[1]) for c in find(find1(n,'components'),'comp')}
print('回路図の部品',len(comp),'/ 設計',len(d.PARTS),' 端子',len(got),'/',len(want),' 食い違い',len(bad),bad[:8],' 余分',extra[:5]); 
print('値か足形の違い',[p['ref'] for p in d.PARTS if comp.get(p['ref'])!=(p['value'],p['fp'])][:8])
