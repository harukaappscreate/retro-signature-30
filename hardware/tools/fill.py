# ベタを塗り、ルール検査（KiCad 7 の Python から）をかける
import pcbnew,re,collections
p='../'+__import__('design').NAME+'.kicad_pcb'; b=pcbnew.LoadBoard(p); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(p)
b=pcbnew.LoadBoard(p); pcbnew.WriteDRCReport(b,'/tmp/drc.txt',pcbnew.EDA_UNITS_MILLIMETRES,True)
s=open('/tmp/drc.txt').read(); c=collections.Counter(re.findall(r'^\[(\w+)\]',s,re.M)); print(dict(c)); print(re.findall(r'\*\* Found.*',s))
