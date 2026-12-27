# 3D shape of the knob (body and 15 mm shaft), made from the numbers of the data sheet
import math
K=1/2.54; v='%.3f %.3f %.3f'
def solid(p,f,c): return "Shape { appearance Appearance { material Material { diffuseColor "+v%c+" specularColor .3 .3 .3 shininess .3 } } geometry IndexedFaceSet { solid FALSE coord Coordinate { point [ "+', '.join(v%tuple(q*K for q in a) for a in p)+" ] } coordIndex [ "+' '.join(' '.join(map(str,a))+' -1' for a in f)+" ] } }\n"
def box(x0,y0,z0,x1,y1,z1,c): return solid([(x,y,z) for z in(z0,z1) for x,y in((x0,y0),(x1,y0),(x1,y1),(x0,y1))],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],c)
def cyl(x,y,r,z0,z1,c,n=28): q=[(x+r*math.cos(2*math.pi*i/n),y+r*math.sin(2*math.pi*i/n)) for i in range(n)]; return solid([(*a,z0) for a in q]+[(*a,z1) for a in q],[tuple(range(n))[::-1],tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],c)
# the footprint has y down, the model y up
open('../lib/SignParts.3dshapes/Bourns_PTV09A-4015F.wrl','w').write('#VRML V2.0 utf8\n# RETRO SIGNATURE 30, (c) 2026 haruka_apps, MIT License\n'+box(1,-2.35,0,13,7.35,6.8,(.10,.10,.11))+cyl(7,2.5,3.5,6.8,8.0,(.7,.7,.72))+cyl(7,2.5,3,8.0,15,(.72,.72,.74))+''.join(box(-.4,y-.4,-2.2,1,y+.4,1.2,(.8,.8,.82)) for y in(0,2.5,5)))

S=(.62,.62,.64); BK=(.09,.09,.10)
open('../lib/SignParts.3dshapes/SW_Wuerth_430182095816.wrl','w').write('#VRML V2.0 utf8\n# RETRO SIGNATURE 30, (c) 2026 haruka_apps, MIT License\n'+box(-3.1,-3.1,.1,3.1,3.1,3.3,BK)+box(-2.8,-2.8,3.3,2.8,2.8,3.5,S)+cyl(0,0,1.75,3.5,4.2,BK)+cyl(0,0,1.5,4.2,9.5,BK)+''.join(box(x-.8,y-.35,0,x+.8,y+.35,.2,S) for x in(-3.8,3.8) for y in(-2.25,2.25)))
