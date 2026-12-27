# the two wires inside the left side plate (back of the board), from the slot of the lever tab to the switch. (y, z) of the side plate
def sway(n,l,w,*p):
    p=[Y.at('sideL',*q) for q in p]
    for a,c in zip(p,p[1:]): track(n,l,*a,*c,w)
def svia(n,y,z): v=pcbnew.PCB_VIA(b); v.SetPosition(V(*Y.at('sideL',y,z))); v.SetDrill(MM(.3)); v.SetWidth(MM(.6)); v.SetNet(net(n)); b.Add(v)
sy,sz=d.LSW; yl,yr=sy-3.975,sy+3.975; z1,z2=sz+2.25,sz-2.25; ca,sa=math.cos(math.radians(d.SLOTL[2])),math.sin(math.radians(d.SLOTL[2])); e=d.SLOTL[3]/2+1; g0=(d.SLOTL[0]-e*ca,d.SLOTL[1]-e*sa); l0=(d.SLOTL[0]+e*ca,d.SLOTL[1]+e*sa)
sway('LEVER_SIDE',2,.4,l0,(94.22,39.6),(94.22,56.6),(91.9,58.9),(91.9,75.95),(91.0,z1)); svia('LEVER_SIDE',91.0,z1); sway('LEVER_SIDE',0,.4,(91.0,z1),(yl,z1))
sway('GND_SIDE',2,.4,g0,(g0[0],36.6),(87.0,46.1),(89.55,48.7),(89.55,56.6),(88.98,57.2),(88.98,70.6)); svia('GND_SIDE',88.98,70.6); sway('GND_SIDE',0,.4,(88.98,70.6),(yr,z2),(yl,z2))
