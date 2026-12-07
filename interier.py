"""3D pudorys bytu 3+1. Souradnice jsou v pixelech puvodniho planku, S = metry na pixel.
Spusteni: blender -b --factory-startup --python-exit-code 1 -P interier.py [-- nahled kuchyn_1 ...]
Vyska stropu, okna, sachta a linka jsou odectene z fotek ve slozce fotky/."""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector
ROOT = os.path.dirname(os.path.abspath(__file__))
S = 0.010476          # z plochy obyvaku 21,45 m2
H = 2.52              # podle rad obkladu 30 cm
DOOR_H = 2.02
SILL, HEAD = 0.93, 2.44   # parapet / nadprazi oken (odhad)
X = lambda x: (x-243)*S
Y = lambda y: (1116-y)*S

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def coll(n):
    c = bpy.data.collections.new(n); sc.collection.children.link(c); return c
C = {n: coll(n) for n in ["Steny","Preklady","Strop","Podlahy","Dvere","Okna","Vybaveni","Popisky","Svitidla","Svetla_kamery"]}

def mat(name, col, rough=.6, metal=0, trans=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; m.diffuse_color = (*col,1)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col,1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Transmission Weight"].default_value = trans
    return m
def pattern(name, c1, c2, mortar, w, h, gap, offset, rough):
    m = mat(name, c1, rough); nt = m.node_tree
    g = nt.nodes.new("ShaderNodeNewGeometry"); b = nt.nodes.new("ShaderNodeTexBrick")
    b.offset = offset
    for k, v in {"Color1":(*c1,1),"Color2":(*c2,1),"Mortar":(*mortar,1),"Scale":1,"Mortar Size":gap,
                 "Brick Width":w,"Row Height":h}.items(): b.inputs[k].default_value = v
    nt.links.new(g.outputs["Position"], b.inputs["Vector"])
    nt.links.new(b.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    return m
WHITE = mat("Bila", (.85,.85,.84), .35)
CAP   = mat("Stena_rez", (.035,.038,.042), .9)
FAC   = mat("Fasada", (.62,.61,.58), .9)
REV   = mat("Osteni", (.84,.83,.80), .8)
DOOR  = mat("Dvere", (.80,.78,.74), .4)
ENTRY = mat("Dvere_vchod", (.22,.12,.065), .4)
METAL = mat("Kov", (.6,.6,.6), .25, 1)
DARK  = mat("Popisek", (.03,.03,.03), .8)
GREY  = mat("Deska", (.22,.21,.20), .35)
GLASS = mat("Sklo", (.9,.96,1), .02, 0, 1)
# tenke sklo: pruhledne + odlesk podle uhlu
nt = GLASS.node_tree; out = nt.nodes["Material Output"]
mx = nt.nodes.new("ShaderNodeMixShader"); tr = nt.nodes.new("ShaderNodeBsdfTransparent"); gl = nt.nodes.new("ShaderNodeBsdfGlossy"); fr = nt.nodes.new("ShaderNodeLayerWeight")
fr.inputs["Blend"].default_value = .12; tr.inputs[0].default_value = (.97,.985,.977,1); gl.inputs["Roughness"].default_value = 0
ge = nt.nodes.new("ShaderNodeNewGeometry"); mm = nt.nodes.new("ShaderNodeMath"); mm.operation = 'MULTIPLY'; m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = 'SUBTRACT'; m1.inputs[0].default_value = 1
nt.links.new(ge.outputs["Backfacing"], m1.inputs[1]); nt.links.new(m1.outputs[0], mm.inputs[0]); nt.links.new(fr.outputs["Fresnel"], mm.inputs[1]); nt.links.new(mm.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
WOOD = pattern("Podlaha_drevo", (.46,.29,.16),(.38,.23,.12),(.22,.13,.07), 1.2,.19,.002,.37,.45)
TILE = pattern("Podlaha_dlazba",(.60,.59,.56),(.56,.55,.52),(.36,.35,.33), .33,.33,.003,0,.3)
CONC = pattern("Podlaha_lodzie",(.40,.40,.39),(.37,.37,.36),(.25,.25,.24), .30,.30,.003,0,.8)

def nodes(m):
    nt = m.node_tree
    def N(t,inp={},**kw):
        n = nt.nodes.new(t)
        for k,v in kw.items(): setattr(n,k,v)
        for k,v in inp.items():
            if isinstance(v,bpy.types.NodeSocket): nt.links.new(v,n.inputs[k])
            else: n.inputs[k].default_value = v
        return n
    M = lambda op,a,b=0: N("ShaderNodeMath",{0:a,1:b},operation=op).outputs[0]
    return nt,N,M
def oak(name, swap=False, planks=True, rough=.42, c=((.25,.155,.085),(.40,.265,.155),(.50,.35,.215))):
    m = mat(name,(.5,.3,.15),rough); nt,N,M = nodes(m); b = nt.nodes["Principled BSDF"]
    s = N("ShaderNodeSeparateXYZ",{0:N("ShaderNodeNewGeometry").outputs["Position"]}); x,y,z = s.outputs
    if swap: x,y = y,x
    if not planks: y = M('ADD',y,z)
    W,L = .21,1.25
    if planks:
        row = M('FLOOR',M('DIVIDE',y,W)); r = N("ShaderNodeTexWhiteNoise",{"W":row},noise_dimensions='1D').outputs["Value"]
        xs = M('ADD',x,M('MULTIPLY',r,L)); col = M('FLOOR',M('DIVIDE',xs,L))
        rnd = N("ShaderNodeTexWhiteNoise",{"W":M('ADD',M('MULTIPLY',row,17.3),M('MULTIPLY',col,5.7))},noise_dimensions='1D').outputs["Value"]
        fy,fx = M('FRACT',M('DIVIDE',y,W)),M('FRACT',M('DIVIDE',xs,L))
        gap = M('MAXIMUM',M('LESS_THAN',fy,.006),M('LESS_THAN',fx,.0012))
    else: rnd = M('ADD',.4,0); gap = M('ADD',0,0)
    def grain(sx,sy,det,dist):
        v = N("ShaderNodeCombineXYZ",{0:M('MULTIPLY',x,sx),1:M('MULTIPLY',y,sy)}).outputs[0]
        return N("ShaderNodeTexNoise",{"Vector":v,"W":M('MULTIPLY',rnd,40),"Scale":1,"Detail":det,"Distortion":dist},noise_dimensions='4D').outputs["Fac"]
    f = M('ADD',M('ADD',M('MULTIPLY',grain(1.3,13,4,.6),.55),M('MULTIPLY',grain(5,170,3,0),.30)),M('MULTIPLY',rnd,.15))
    cr = N("ShaderNodeValToRGB",{0:f}); e = cr.color_ramp.elements
    e[0].position,e[0].color = .33,(*c[0],1); e[1].position,e[1].color = .66,(*c[2],1)
    q = e.new(.47); q.color = (*c[1],1)
    mx = N("ShaderNodeMix",{0:M('MULTIPLY',gap,.45),6:cr.outputs[0],7:(.12,.07,.035,1)},data_type='RGBA')
    nt.links.new(mx.outputs[2],b.inputs["Base Color"])
    return m
def photo(name,file,n,w,hh,kind,gapw,gapc,rough,bump):
    """Textura z fotky: n ruznych lamel/dlazdic pod sebou, kazdy kus podlahy si nahodne vybere (a otoci) jednu."""
    m = mat(name,(.5,.4,.3),rough); nt,N,M = nodes(m); b = nt.nodes["Principled BSDF"]; g = N("ShaderNodeNewGeometry")
    x,y,z = N("ShaderNodeSeparateXYZ",{0:g.outputs["Position"]}).outputs
    if kind=="stena":
        nx,ny,nz = N("ShaderNodeSeparateXYZ",{0:g.outputs["Normal"]}).outputs
        x,y = M('ADD',M('MULTIPLY',M('ABSOLUTE',ny),x),M('MULTIPLY',M('ABSOLUTE',nx),y)),z
    tv = M('ADD',M('DIVIDE',y,hh),50 if kind!="dlazba" else 50.35); row = M('FLOOR',tv); tu = M('ADD',M('DIVIDE',x,w),50.05)
    if kind=="lamely": tu = M('ADD',tu,N("ShaderNodeTexWhiteNoise",{"W":row},noise_dimensions='1D').outputs["Value"])
    key = M('ADD',M('MULTIPLY',row,13.37),M('MULTIPLY',M('FLOOR',tu),5.71)); rn = lambda k: N("ShaderNodeTexWhiteNoise",{"W":M('ADD',key,k)},noise_dimensions='1D').outputs["Value"]
    fu,fv = M('FRACT',tu),M('FRACT',tv)
    def flip(f,r): s = M('GREATER_THAN',r,.5); return M('ABSOLUTE',M('SUBTRACT',s,f))
    u,v = flip(fu,rn(.3)),flip(fv,rn(.6)); r3 = rn(.9)
    v = M('DIVIDE',M('ADD',M('FLOOR',M('MULTIPLY',r3,n-.001)),M('ADD',M('MULTIPLY',v,.97),.015)),n)
    im = bpy.data.images.load(os.path.join(ROOT,"textury",file)); im.pack()
    tex = N("ShaderNodeTexImage",{0:N("ShaderNodeCombineXYZ",{0:M('ADD',M('MULTIPLY',u,.99),.005),1:v}).outputs[0]},image=im,interpolation='Cubic',extension='EXTEND')
    val = M('ADD',M('MULTIPLY',rn(1.7),.10),.95); hs = N("ShaderNodeHueSaturation",{"Value":val,"Color":tex.outputs[0]})
    gap = M('MAXIMUM',M('LESS_THAN',fu,gapw/w),M('LESS_THAN',fv,gapw/hh))
    mx = N("ShaderNodeMix",{0:M('MULTIPLY',gap,.75),6:hs.outputs[0],7:(*gapc,1)},data_type='RGBA'); nt.links.new(mx.outputs[2],b.inputs["Base Color"])
    bw = N("ShaderNodeRGBToBW",{0:tex.outputs[0]}).outputs[0]
    bp = N("ShaderNodeBump",{"Strength":bump,"Distance":.002,"Height":M('SUBTRACT',bw,gap)}); nt.links.new(bp.outputs[0],b.inputs["Normal"])
    return m
OAK = photo("Dub_podlaha","dub.png",10,1.22,.18,"lamely",.0012,(.20,.125,.07),.42,.12); OAKX = oak("Dub_lista_x",False,False); OAKY = oak("Dub_lista_y",True,False); OAKY1 = oak("Dub_deska",True,False,.5)
TILEW = photo("Obklad_bezovy","obklad.png",5,.6,.3,"stena",.003,(.27,.25,.225),.38,.1); TILEF = photo("Dlazba_seda","dlazba.png",2,.6,.6,"dlazba",.003,(.50,.49,.47),.36,.1)
LACK = mat("Dvere_bile",(.84,.84,.83),.3); PVC = mat("PVC",(.86,.87,.88),.25); CEIL = mat("Strop_bily",(.82,.80,.76),.9)
CREAM = mat("Linka_kasmir",(.72,.645,.54),.45); NIKL = mat("Nikl",(.55,.52,.48),.35,1); STEEL = mat("Nerez",(.58,.58,.58),.3,1); CHROME = mat("Chrom",(.85,.85,.86),.06,1)
BLACK = mat("Cerne_sklo",(.008,.008,.009),.06); COPPER = mat("Med",(.70,.33,.20),.3,1); BRASS = mat("Mosaz",(.65,.45,.18),.25,1); MIRROR = mat("Zrcadlo",(.93,.94,.94),.0,1)

for m_,sc_,st_ in ((TOWEL_ := mat("Rucnik",(.60,.52,.43),1),260,1.0),):
    nt,N,M = nodes(m_); nt.links.new(N("ShaderNodeBump",{"Strength":st_,"Distance":.004,"Height":N("ShaderNodeTexNoise",{"Vector":N("ShaderNodeNewGeometry").outputs["Position"],"Scale":sc_}).outputs["Fac"]}).outputs[0],nt.nodes["Principled BSDF"].inputs["Normal"])
GREEN = mat("Listy",(.07,.19,.03),.6); WICKER = mat("Proutek",(.45,.27,.12),.8); WALNUT = oak("Orech",True,False,.5,((.07,.035,.018),(.17,.09,.045),(.27,.16,.085))); BEECH = mat("Buk",(.55,.38,.21),.55); AMBER = mat("Jantar",(.45,.20,.05),.1); EDGE = mat("Hrana_skla",(.02,.07,.055),.1); RING = mat("Obrys",(.42,.42,.43),.5); GRAPE = mat("Hrozny",(.30,.42,.08),.25); GRAPE2 = mat("Hrozny_2",(.22,.04,.06),.25); TOWEL = TOWEL_
FROST = mat("Sklo_matne",(.70,.76,.72),.35)
nt = FROST.node_tree; mx = nt.nodes.new("ShaderNodeMixShader"); tl = nt.nodes.new("ShaderNodeBsdfTranslucent"); tl.inputs[0].default_value = (.80,.87,.83,1)
nt.links.new(nt.nodes["Principled BSDF"].outputs[0],mx.inputs[1]); nt.links.new(tl.outputs[0],mx.inputs[2]); nt.links.new(mx.outputs[0],nt.nodes["Material Output"].inputs[0])
def emit(n,s,c=(1,.95,.88)):
    m = mat(n,c); b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Emission Color"].default_value = (*c,1); b.inputs["Emission Strength"].default_value = s; return m
LAMP = emit("Svitidlo",6); LED = emit("LED",15)
SHAFT = (419,1040,503,1097)   # instalacni sachta podle fotek

# nazev: (obdelniky, podlaha, plocha z planku, stred popisku, velikost)
ROOMS = {
 "Pokoj 1": ([(555,74,825,540)], OAK, "13,88", (690,300), .30),
 "Pokoj 2": ([(844,74,1228,473)], OAK, "16,81", (1036,270), .30),
 "Obývací pokoj": ([(844,492,1228,1001)], OAK, "21,45", (1050,760), .30),
 "Šatna": ([(555,559,825,703)], OAK, "4,3", (690,632), .24),
 "Chodba": ([(262,722,825,814),(262,814,421,901)], OAK, "8,2", (490,768), .24),
 "Koupelna s WC": ([(262,920,503,1097),(440,833,503,920)], TILEF, "5,2", (352,960), .165),
 "Kuchyň": ([(522,833,825,1097)], OAK, "8,95", (710,965), .26),
 "Lodžie": ([(844,1020,1242,1111)], CONC, "4,5", (1043,1066), .24),
}
WALLS = [(537,55,555,722),(537,55,1247,74),(1228,55,1247,1020),(825,55,844,1116),(825,473,1247,492),
 (825,1001,1247,1020),(537,540,844,559),(243,703,844,722),(243,703,262,1116),(243,1097,844,1116),
 (421,814,844,833),(421,814,440,920),(243,901,440,920),(503,814,522,1116),SHAFT]
PASS = [(647,703,723,722),(647,814,723,833)]
# otvor, hrana pantu, smer krizdla ve zdi, smer otevreni (v pixelech planku), druh
DOORS = {
 "Vchod":       ((243,756,262,833),(262,833),(0,-1),(1,0),ENTRY),
 "Koupelna":    ((337,901,404,920),(404,901),(-1,0),(0,-1),DOOR),
 "Pokoj_1":     ((642,540,718,559),(642,540),(1,0),(0,-1),DOOR),
 "Pokoj_2":     ((879,473,956,492),(879,473),(1,0),(0,-1),DOOR),
 "Obyvak":      ((825,729,844,806),(844,729),(0,1),(1,0),DOOR),
 "Lodzie":      ((918,1001,994,1020),(918,1001),(1,0),(0,-1),None),
}
WINDOWS = {"Pokoj_1":((603,55,768,74),699),"Pokoj_2":((940,55,1132,74),1036),
           "Obyvak":((994,1001,1190,1020),1093),"Kuchyn":((636,1097,744,1116),None)}

inside = lambda r,x,y: r[0]<x<r[2] and r[1]<y<r[3]
wmat = {n: mat("Stena_"+n.replace(" ","_"), (.83,.81,.77), .9) for n in ROOMS}; wmat["Koupelna s WC"] = TILEW
def room_at(x,y):
    for n,v in ROOMS.items():
        if any(inside(r,x,y) for r in v[0]): return n

def link(me, name, c):
    o = bpy.data.objects.new(name, me); C[c].objects.link(o); return o

def voxel_mesh(name, c, solid, zs):
    """Jedna cista sit bez booleanu; kazda mistnost ma na stenach vlastni material."""
    rects = WALLS+PASS+[d[0] for d in DOORS.values()]+[w[0] for w in WINDOWS.values()]+[r for v in ROOMS.values() for r in v[0]]
    xs = sorted({v for r in rects for v in (r[0],r[2])}); ys = sorted({v for r in rects for v in (r[1],r[3])})
    xs = [xs[0]-50]+xs+[xs[-1]+50]; ys = [ys[0]-50]+ys+[ys[-1]+50]; zs = [-1]+zs+[H+1]
    mid = lambda a,i: (a[i]+a[i+1])/2
    I,J,K = len(xs)-1,len(ys)-1,len(zs)-1
    s = {(i,j,k) for i in range(1,I-1) for j in range(1,J-1) for k in range(1,K-1) if solid(mid(xs,i),mid(ys,j),mid(zs,k))}
    mats = [CAP,FAC,REV]+list(wmat.values()); bm = bmesh.new(); vs = {}
    def v(i,j,k):
        if (i,j,k) not in vs: vs[i,j,k] = bm.verts.new((X(xs[i]),Y(ys[j]),zs[k]))
        return vs[i,j,k]
    for i,j,k in s:
        for d,q in (((1,0,0),[(1,0,0),(1,1,0),(1,1,1),(1,0,1)]),((-1,0,0),[(0,0,0),(0,1,0),(0,1,1),(0,0,1)]),
                    ((0,1,0),[(0,1,0),(1,1,0),(1,1,1),(0,1,1)]),((0,-1,0),[(0,0,0),(1,0,0),(1,0,1),(0,0,1)]),
                    ((0,0,1),[(0,0,1),(1,0,1),(1,1,1),(0,1,1)]),((0,0,-1),[(0,0,0),(1,0,0),(1,1,0),(0,1,0)])):
            n = (i+d[0],j+d[1],k+d[2])
            if n in s: continue
            f = bm.faces.new([v(i+a,j+b,k+e) for a,b,e in q]); f.normal_update()
            if f.normal.dot(Vector((d[0],-d[1],d[2]))) < 0: f.normal_flip()
            if d[2]: m = CAP if d[2]>0 and zs[k+1]>=H else REV
            else:
                x,y = mid(xs,n[0]),mid(ys,n[1]); r = room_at(x,y)
                m = wmat[r] if r and r!="Lodžie" else (REV if any(inside(w,x,y) for w in WALLS) else FAC)
            f.material_index = mats.index(m)
    bmesh.ops.dissolve_limit(bm, angle_limit=.01, verts=bm.verts, edges=bm.edges, delimit={'MATERIAL'})
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    return link(me, name, c)

def walls(x,y,z):
    if not any(inside(w,x,y) for w in WALLS) or any(inside(p,x,y) for p in PASS): return False
    for n,d in DOORS.items():
        if inside(d[0],x,y): return n=="Lodzie" and (z>HEAD or z<.12)
    return not any(inside(w[0],x,y) and SILL<z<HEAD for w in WINDOWS.values())
voxel_mesh("Steny","Steny",walls,[0,.12,SILL,HEAD,H])
LINT = PASS+[d[0] for n,d in DOORS.items() if n!="Lodzie"]
voxel_mesh("Preklady_nad_dvermi","Preklady",lambda x,y,z: z>DOOR_H and any(inside(r,x,y) for r in LINT),[0,DOOR_H,H])

# ---------- INTERIER PODLE FOTEK ----------
def boxes(name, c, items, origin=(0,0,0), bevel=0):
    """items: (x0,y0,z0,x1,y1,z1,material) v metrech"""
    bm = bmesh.new(); mats = []; o = Vector(origin)
    for x0,y0,z0,x1,y1,z1,m in items:
        if m not in mats: mats.append(m)
        x0,x1 = sorted((x0,x1)); y0,y1 = sorted((y0,y1))
        p = [bm.verts.new(Vector(q)-o) for q in [(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]]
        for q in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
            bm.faces.new([p[a] for a in q]).material_index = mats.index(m)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    ob = link(me,name,c); ob.location = o
    if bevel: b = ob.modifiers.new("Hrany","BEVEL"); b.width = bevel; b.segments = 2
    return ob
def P(r,z0,z1,m): return (X(r[0]),Y(r[1]),z0,X(r[2]),Y(r[3]),z1,m)
def loft(name,c,rings,m,smooth=True):
    """rings: seznam prstencu bodu (x,y,z); konce se uzavrou"""
    bm = bmesh.new(); R = [[bm.verts.new(p) for p in r] for r in rings]; n = len(R[0])
    for a,b in zip(R,R[1:]):
        for i in range(n): bm.faces.new((a[i],a[(i+1)%n],b[(i+1)%n],b[i]))
    bm.faces.new(R[0][::-1]); bm.faces.new(R[-1]); bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    if smooth:
        for f in bm.faces: f.smooth = len(f.verts)==4
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m)
    if smooth: me.set_sharp_from_angle(angle=.75)
    return link(me,name,c)
def cyl(name,c,p,q,r,m,n=16):
    p,q = Vector(p),Vector(q); z = (q-p).normalized(); u = z.orthogonal().normalized(); v = z.cross(u)
    ring = lambda o: [o+(u*math.cos(2*math.pi*i/n)+v*math.sin(2*math.pi*i/n))*r for i in range(n)]
    return loft(name,c,[ring(p),ring(q)],m)
def tube(name,c,pts,r,m):
    cu = bpy.data.curves.new(name,"CURVE"); cu.dimensions='3D'; cu.bevel_depth = r; cu.bevel_resolution = 4; cu.use_fill_caps = True
    s = cu.splines.new('BEZIER'); s.bezier_points.add(len(pts)-1)
    for b,p in zip(s.bezier_points,pts): b.co = p; b.handle_left_type = b.handle_right_type = 'AUTO'
    cu.materials.append(m); return link(cu,name,c)
def rrect(cx,cy,w,d,r,z,n=6):
    o = []
    for sx,sy,a0 in ((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
        for i in range(n+1):
            a = math.radians(a0+90*i/n); o.append((cx+sx*(w/2-r)+r*math.cos(a),cy+sy*(d/2-r)+r*math.sin(a),z))
    return o

# podlahy
for n,v in ROOMS.items(): boxes("Podlaha_"+n,"Podlahy",[P(r,-.04,0,v[1]) for r in v[0]])
boxes("Prahy","Podlahy",[P(r,-.04,0,OAK) for r in LINT])
boxes("Prechodova_lista","Podlahy",[P((337,916,404,920),0,.004,METAL)])
FP = [(537,55,1247,703),(243,703,1247,1116)]
boxes("Deska","Podlahy",[P(r,-.24,-.041,FAC) for r in FP])
boxes("Strop","Strop",[P(r,H,H+.15,CEIL) for r in FP])
it = []; brk = WALLS+LINT+[DOORS["Lodzie"][0]]
for n,v in ROOMS.items():
    if n in ("Koupelna s WC","Lodžie"): continue
    for x0,y0,x1,y1 in v[0]:
        bx = sorted({q for r in brk for q in (r[0],r[2]) if x0<q<x1}|{x0,x1})
        by = sorted({q for r in brk for q in (r[1],r[3]) if y0<q<y1}|{y0,y1})
        for a,b in zip(bx,bx[1:]):
            for yy,s in ((y0,1),(y1,-1)):
                if walls((a+b)/2,yy-s,.3): it.append((X(a),Y(yy),0,X(b),Y(yy)-s*.012,.055,OAKX))
        for a,b in zip(by,by[1:]):
            for xx,s in ((x0,1),(x1,-1)):
                if walls(xx-s,(a+b)/2,.3): it.append((X(xx),Y(a),0,X(xx)+s*.012,Y(b),.055,OAKY))
boxes("Soklove_listy","Podlahy",it)

# oblozkove zarubne
def casing(name,r,hor,top):
    x0,x1 = sorted((X(r[0]),X(r[2]))); y0,y1 = sorted((Y(r[1]),Y(r[3]))); t,w,e = .02,.065,.015; it = []
    a0,a1,d0,d1 = (x0,x1,y0,y1) if hor else (y0,y1,x0,x1)
    def bx(a,b,c,d,z0,z1): it.append((a,c,z0,b,d,z1,LACK) if hor else (c,a,z0,d,b,z1,LACK))
    bx(a0,a0+t,d0,d1,0,top); bx(a1-t,a1,d0,d1,0,top); bx(a0+t,a1-t,d0,d1,top-t,top)
    for c,d in ((d0-e,d0),(d1,d1+e)):
        bx(a0-w+t,a0+t,c,d,0,top+w-t); bx(a1-t,a1+w-t,c,d,0,top+w-t); bx(a0+t,a1-t,c,d,top-t,top+w-t)
    boxes("Zaruben_"+name,"Dvere",it)
casing("pruchod_satna",PASS[0],True,DOOR_H); casing("pruchod_kuchyn",PASS[1],True,DOOR_H)
CLOSED = ("Vchod","Lodzie")
for n,(r,h,a,s,m) in DOORS.items():
    bal = n=="Lodzie"; hor = a[0]!=0; t = .022; top = HEAD if bal else DOOR_H
    if not bal: casing(n,r,hor,top)
    A = Vector((a[0],-a[1],0)); D = Vector((s[0],-s[1],0))
    L = abs(X(r[2])-X(r[0])) if hor else abs(Y(r[3])-Y(r[1])); w = L-2*t-.004
    O = Vector((X(h[0]),Y(h[1]),0))+A*(t+.002)+D*(-.095 if bal else .017)
    def lb(u0,u1,d0,d1,z0,z1,m):
        p,q = O+A*u0+D*d0, O+A*u1+D*d1; return (p.x,p.y,z0,q.x,q.y,z1,m)
    z0,z1 = (.12,top) if bal else (.008,top-t-.004)
    if bal:
        f = .09; zm = .80
        it = [lb(0,.07,-t,f,z0,z1,PVC),lb(0,.07,w-f,w+t,z0,z1,PVC),lb(0,.07,f,w-f,z0,z0+f,PVC),lb(0,.07,f,w-f,z1-f,z1,PVC),
              lb(0,.07,f,w-f,zm,zm+f,PVC),lb(.03,.04,f,w-f,z0+f,zm,GLASS),lb(.03,.04,f,w-f,zm+f,z1-f,GLASS)]
    else:
        T,g = .04,.003; zs = [z0+(z1-z0)*i/5 for i in range(6)]
        glz = n=="Obyvak"; g0,g1 = .34*w,.62*w; gb,gt = .34,z1-.17
        it = []
        if glz:
            it += [lb(g,T-g,0,g0,z0,z1,LACK),lb(g,T-g,g1,w,z0,z1,LACK),lb(g,T-g,g0,g1,z0,gb,LACK),lb(g,T-g,g0,g1,gt,z1,LACK),lb(.017,.023,g0,g1,gb,gt,FROST)]
            b = .018
            for q in ((g0-b,g0,gb-b,gt+b),(g1,g1+b,gb-b,gt+b),(g0,g1,gb-b,gb),(g0,g1,gt,gt+b)): it.append(lb(-.003,T+.003,*q,LACK))
        else: it.append(lb(g,T-g,0,w,z0,z1,LACK))
        for q0,q1 in zip(zs,zs[1:]):
            q0,q1 = q0+(.002 if q0>z0 else 0),q1-(.002 if q1<z1 else 0)
            for u in ((0,g),(T-g,T)):
                if glz:
                    it += [lb(*u,0,g0,q0,q1,LACK),lb(*u,g1,w,q0,q1,LACK)]
                    if q0<gb: it.append(lb(*u,g0,g1,q0,min(q1,gb),LACK))
                    if q1>gt: it.append(lb(*u,g0,g1,max(q0,gt),q1,LACK))
                else: it.append(lb(*u,0,w,q0,q1,LACK))
        for u,v_ in ((0,-1),(T,1)):
            it += [lb(u,u+v_*.008,w-.085,w-.033,1.0,1.052,NIKL),lb(u,u+v_*.008,w-.085,w-.033,.91,.962,NIKL),
                   lb(u,u+v_*.05,w-.068,w-.05,1.017,1.035,NIKL),lb(u+v_*.04,u+v_*.055,w-.18,w-.05,1.015,1.037,NIKL)]
        it.append(lb(.01,.03,w-.001,w+.001,.88,1.1,METAL))
    o = boxes("Kridlo_"+n,"Dvere",it,origin=O)
    if n in CLOSED: o.rotation_euler.z = math.radians(90 if D.cross(A).z>0 else -90)

# okna, parapety, radiatory
def radiator(name,x0,x1,yw,d,z0=.13,z1=.73):
    it = [(x0,yw+d*.04,z0,x1,yw+d*.10,z1,WHITE)]; k = int((x1-x0)/.04); s = (x1-x0)/k
    it += [(x0+s*(i+.2),yw+d*.10,z0+.03,x0+s*(i+.75),yw+d*.112,z1-.03,WHITE) for i in range(k)]
    it += [(x0+.1,yw,z0+.1,x0+.14,yw+d*.04,z1-.1,WHITE),(x1-.14,yw,z0+.1,x1-.1,yw+d*.04,z1-.1,WHITE)]
    boxes("Radiator_"+name,"Vybaveni",it,bevel=.002)
for n,(r,sp) in WINDOWS.items():
    north = r[1]<100; d = -1 if north else 1; yi = Y(r[3]) if north else Y(r[1]); yc = yi-d*.13
    e = [X(r[0])]+([X(sp)] if sp else [])+[X(r[2])]; it = []; t = .09
    for a,b in zip(e,e[1:]):
        it += [(a,yc-.035,SILL,a+t,yc+.035,HEAD,PVC),(b-t,yc-.035,SILL,b,yc+.035,HEAD,PVC),(a+t,yc-.035,SILL,b-t,yc+.035,SILL+t,PVC),
               (a+t,yc-.035,HEAD-t,b-t,yc+.035,HEAD,PVC),(a+t,yc-.006,SILL+t,b-t,yc+.006,HEAD-t,GLASS)]
        hx = a+.05; zc = (SILL+HEAD)/2
        it += [(hx-.012,yc+d*.035,zc-.04,hx+.012,yc+d*.045,zc+.04,WHITE),(hx-.009,yc+d*.045,zc-.12,hx+.009,yc+d*.07,zc+.01,WHITE)]
    boxes("Okno_"+n,"Okna",it,bevel=.003)
    boxes("Parapet_"+n,"Okna",[(e[0]-(0 if n=="Obyvak" else .05),yi+d*.06,SILL-.03,e[-1]+.05,yi,SILL,WHITE),(e[0],yi,SILL-.03,e[-1],yi-d*.095,SILL+.001,WHITE)],bevel=.004)
    c = (e[0]+e[-1])/2; rw = .42 if n=="Kuchyn" else .6
    radiator(n,c-rw,c+rw,yi,d)
RED = mat("Zabradli_ram",(.20,.035,.03),.4); PAN = mat("Zabradli_vypln",(.30,.32,.35),.5)
yb,xb = Y(1113),X(1244)
it = [(X(844),yb-.02,1.05,xb,yb+.02,1.1,RED),(X(844),yb-.02,.08,xb,yb+.02,.12,RED)]
for i in range(5): q = X(844)+(xb-X(844)-.04)*i/4; it.append((q,yb-.02,-.04,q+.04,yb+.02,1.1,RED))
it += [(X(844),yb-.006,.15,xb,yb+.006,1.0,PAN),P((1242,1020,1247,1116),-.04,H,FAC)]
boxes("Zabradli_lodzie","Steny",it)

# ---------- kuchyn (linka na zapadni stene, od okna k pruchodu) ----------
kx,ks,kn = X(522),Y(1097),Y(833); K = "Vybaveni"
wid = [.15,.6,.6,.6]; wid.append(kn-ks-sum(wid)-.02); e = [ks]
for q in wid: e.append(e[-1]+q)
GAP = mat("Spara",(.05,.045,.04),.9)
it = [(kx,ks,.12,kx+.56,kn-.001,.86,GAP),(kx,ks,0,kx+.51,kn-.001,.12,CREAM),(kx,ks,0,kx+.58,e[1]-.002,.86,CREAM),(kx,e[-1]+.002,0,kx+.58,kn-.001,.86,CREAM)]
def front(y0,y1,z0,z1,handle=True):
    it.append((kx+.561,y0+.002,z0,kx+.58,y1-.002,z1,CREAM))
    if handle: it.append((kx+.565,y0+.02,z1,kx+.60,y1-.02,z1+.004,NIKL))
front(e[2],e[3],.13,.845); front(e[3],e[4],.13,.845)
for a,b in ((.13,.43),(.437,.69),(.697,.845)): front(e[4],e[5],a,b)
front(e[1],e[2],.13,.255,False)
it += [(kx+.561,e[1]+.003,.26,kx+.582,e[2]-.003,.75,BLACK),(kx+.561,e[1]+.003,.752,kx+.584,e[2]-.003,.855,STEEL),
       (kx+.584,e[1]+.21,.78,kx+.585,e[2]-.21,.83,BLACK),(kx+.60,e[1]+.06,.69,kx+.615,e[2]-.06,.71,STEEL),
       (kx+.58,e[1]+.08,.69,kx+.60,e[1]+.1,.71,STEEL),(kx+.58,e[2]-.1,.69,kx+.60,e[2]-.08,.71,STEEL)]
boxes("Linka_spodni",K,it)
for q in (e[1]+.16,e[2]-.16): cyl("Knoflik",K,(kx+.584,q,.805),(kx+.605,q,.805),.018,STEEL)
# deska s vyrezem pro drez
s0,s1,sx0,sx1 = e[2]+.06,e[3]-.06,kx+.10,kx+.50
boxes("Pracovni_deska",K,[(kx,ks,.86,kx+.61,s0,.90,OAKY1),(kx,s1,.86,kx+.61,kn-.001,.90,OAKY1),(kx,s0,.86,sx0,s1,.90,OAKY1),(sx1,s0,.86,kx+.61,s1,.90,OAKY1)])
scx,scy = (sx0+sx1)/2,(s0+s1)/2; sw,sd = sx1-sx0,s1-s0
loft("Drez",K,[rrect(scx,scy,sw-.01,sd-.01,.03,.862),rrect(scx,scy,sw-.01,sd-.01,.03,.895),rrect(scx,scy,sw+.03,sd+.05,.03,.901),rrect(scx,scy,sw+.03,sd+.05,.03,.909),
  rrect(scx,scy,sw-.03,sd-.03,.04,.909),rrect(scx,scy,sw-.06,sd-.06,.05,.866)],WHITE,False)
bx_,by_ = kx+.06,scy+.12
tube("Baterie_kuchyn",K,[(bx_,by_,.90),(bx_,by_,1.14),(bx_+.085,by_,1.225),(bx_+.17,by_,1.14),(bx_+.172,by_,1.11)],.012,WHITE)
cyl("Baterie_pata",K,(bx_,by_,.90),(bx_,by_,.98),.022,WHITE); cyl("Baterie_paka",K,(bx_,by_,.955),(bx_,by_+.08,.975),.007,WHITE)
boxes("Varna_deska",K,[(kx+.05,e[1]+.01,.90,kx+.56,e[2]-.01,.906,BLACK)])
boxes("Zadni_deska",K,[(kx,ks,.90,kx+.008,kn,1.42,CREAM)])
ue = [ks,ks+.13]+[ks+.13+q for q in (.6,1.2,1.8,2.2,2.6)]+[kn-.001]
it = [(kx,ks,1.42,kx+.325,kn-.001,2.14,CREAM),(kx+.325,ks+.002,1.421,kx+.33,kn-.003,2.139,GAP)]+[(kx+.331,a+.002,1.415,kx+.35,b-.002,2.14,CREAM) for a,b in zip(ue,ue[1:])]
it += [(kx+.06,ue[1]+.03,1.408,kx+.31,ue[2]-.03,1.42,STEEL),(kx+.04,ks+.1,1.410,kx+.05,kn-.08,1.42,LED)]
boxes("Linka_horni",K,it)
boxes("Zasuvka_kuchyn",K,[(kx+.008,e[3]+.38+i*.072,1.14,kx+.018,e[3]+.45+i*.072,1.21,WHITE) for i in range(3)],bevel=.003)
def board(yc,x,w,hh,m):
    o = boxes("Prkenko",K,[(x,yc-w/2,.0,x+.018,yc+w/2,hh,m),(x+.001,yc-.028,hh-.01,x+.017,yc+.028,hh+.075,m)],bevel=.007); o.location.z = .903; return o
board(e[3]+.50,kx+.022,.23,.27,BEECH); board(e[3]+.56,kx+.045,.19,.20,WALNUT)
disc = lambda x,y,r,z,n=32: [(x+r*math.cos(2*math.pi*i/n),y+r*math.sin(2*math.pi*i/n),z) for i in range(n)]
def turn(name,x,y,z,prof,m): return loft(name,K,[disc(x,y,r,z+q) for r,q in prof],m)
tx,ty = kx+.30,e[3]+.20
turn("Tacek",tx,ty,.90,((.12,0),(.135,.014),(.128,.014),(.12,.006)),WALNUT)
turn("Karafa",tx-.03,ty-.03,.907,((.042,0),(.045,.01),(.045,.11),(.018,.16),(.016,.21)),GLASS); turn("Karafa_zatka",tx-.03,ty-.03,1.112,((.017,0),(.019,.022)),BEECH)
turn("Sklenice",tx+.05,ty+.05,.907,((.028,0),(.038,.03),(.032,.085)),GLASS)
turn("Stojanek",kx+.20,ks+.10,.90,((.038,0),(.04,.13),(.034,.13),(.034,.10)),BEECH)
for i,(q,r) in enumerate(((-.05,-.02),(.0,.035),(.045,-.01))):
    cyl("Varecka",K,(kx+.20,ks+.10,.95),(kx+.20+r,ks+.10+q*.8,1.13),.005,BEECH); o = turn("Varecka_hlava",0,0,0,((.006,-.035),(.022,-.015),(.025,.01),(.012,.034)),BEECH)
    o.scale = (.35,1,1); o.location = (kx+.20+r*1.15,ks+.10+q*.92,1.15)
fx,fy = kx+.30,e[5]-.30
turn("Miska",fx,fy,.90,((.05,0),(.06,.01),(.12,.06),(.115,.062),(.055,.02)),WHITE)
gr = random.Random(4)
for i in range(34):
    a,q = gr.uniform(0,6.28),gr.uniform(0,.075); bpy_m = GRAPE if gr.random()<.65 else GRAPE2
    turn("Hrozen",fx+q*math.cos(a),fy+q*math.sin(a),.955+gr.uniform(0,.018),((.004,-.011),(.0095,-.006),(.012,0),(.0095,.006),(.004,.011)),bpy_m)
px = X(647)
boxes("Vypinac_kuchyn",K,[(px-.20,kn-.012,1.12,px-.12,kn,1.20,WHITE),(px-.19,kn-.016,1.13,px-.13,kn-.012,1.19,WHITE)],bevel=.003)
def plant(name,x,y,z,r,h,m):
    ring = lambda q,zz: [(x+q*math.cos(i*math.pi/12),y+q*math.sin(i*math.pi/12),zz) for i in range(24)]
    loft(name+"_kvetinac",K,[ring(r*.78,z),ring(r,z+h),ring(r*.9,z+h),ring(r*.85,z+h*.85)],m)
    rnd = random.Random(1); bm = bmesh.new()
    for _ in range(420):
        a,b,q = rnd.uniform(0,6.283),rnd.uniform(0,1.45),rnd.uniform(.3,1)*r*1.35
        c = Vector((x+q*math.cos(a)*math.cos(b)*1.1,y+q*math.sin(a)*math.cos(b)*1.1,z+h+q*math.sin(b)*1.05))
        u = Vector((rnd.uniform(-1,1),rnd.uniform(-1,1),rnd.uniform(-1,1))).normalized()*r*.17; w = u.orthogonal().normalized()*r*.09
        bm.faces.new([bm.verts.new(c+q_) for q_ in (-u,w,u,-w)])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(GREEN); link(me,name,K)
plant("Bylinka",kx+.33,ks+.13,.90,.06,.10,WICKER)
rx = X((WINDOWS["Kuchyn"][0][0]+WINDOWS["Kuchyn"][0][2])/2)-.42
for z in (.66,.2): cyl("Trubka_topeni",K,(kx+.58,ks+.04,z),(rx,ks+.04,z),.008,COPPER)

# ---------- koupelna ----------
bw,be,bs = X(262),X(503),Y(1097); shx,shy = X(SHAFT[0]),Y(SHAFT[1])
pd,pl = .16,.755; BT = "Koupelna_"
boxes(BT+"predstena",K,[(be-pd,shy,0,be,shy+pl,1.18,TILEW)])
boxes(BT+"listy",K,[(be-pd-.002,shy,1.175,be-pd+.008,shy+pl,1.184,METAL),(be-pd-.002,shy+pl-.008,0,be-pd+.008,shy+pl+.002,1.184,METAL),
      (shx-.002,shy-.008,0,shx+.008,shy+.002,H,METAL)])
wy = shy+.42; wx = be-pd
boxes(BT+"splachovadlo",K,[(wx-.012,wy-.123,.93,wx,wy+.123,1.094,WHITE)],bevel=.002)
for q,r_ in ((.035,.062),(-.06,.038)): cyl(BT+"obrys",K,(wx-.0135,wy+q,1.012),(wx-.010,wy+q,1.012),r_+.0025,RING,48); cyl(BT+"tlacitko",K,(wx-.0155,wy+q,1.012),(wx-.010,wy+q,1.012),r_,WHITE,48)
def dshape(l,w,z,n=24):   # tvar D, rovna strana u steny
    o = [(wx-.001,wy-w/2,z)]
    for i in range(n+1):
        a = -math.pi/2+math.pi*i/n; s_ = l*.45; o.append((wx-(l-s_)-s_*math.cos(a),wy+w/2*math.sin(a),z))
    return o+[(wx-.001,wy+w/2,z)]
loft(BT+"WC",K,[dshape(.26,.20,.085),dshape(.34,.26,.10),dshape(.42,.31,.17),dshape(.48,.345,.27),dshape(.51,.36,.37),dshape(.51,.36,.40)],WHITE)
for a,b in ((.403,.413),(.416,.436)): loft(BT+"WC_prkenko",K,[dshape(.505,.35,a),dshape(.515,.36,a+.003),dshape(.515,.36,b-.003),dshape(.505,.35,b)],WHITE)
boxes(BT+"revizni_dvirka",K,[(shx+.10,shy,1.20,shx+.70,shy+.02,1.62,WHITE)],bevel=.004)
boxes(BT+"dvirka_drazky",K,[(shx+.105,shy+.02,z,shx+.695,shy+.0206,z+.003,PAN) for z in (1.35,1.47)])
it = [(shx+.28,shy,2.17,shx+.44,shy+.035,2.36,WHITE)]+[(shx+.30,shy+.035,2.20+i*.014,shx+.42,shy+.042,2.207+i*.014,WHITE) for i in range(9)]
boxes(BT+"ventilator",K,it,bevel=.002)
# zebrik na zapadni strane sachty
ry0,ry1 = shy-.52,shy-.07
for q in (ry0,ry1): cyl(BT+"zebrik_stojka",K,(shx-.07,q,1.32),(shx-.07,q,2.28),.016,WHITE); cyl(BT+"zebrik_drzak",K,(shx-.07,q,2.1),(shx,q,2.1),.01,WHITE)
z = 1.36
for grp in (7,6,5):
    for _ in range(grp): cyl(BT+"zebrik_pricka",K,(shx-.075,ry0,z),(shx-.075,ry1,z),.010,WHITE,12); z += .042
    z += .07
boxes(BT+"rucnik",K,[(shx-.10,ry0+.1,1.33,shx-.088,ry1-.06,1.66,TOWEL),(shx-.10,ry0+.1,1.655,shx-.055,ry1-.06,1.667,TOWEL),(shx-.066,ry0+.1,1.40,shx-.055,ry1-.06,1.66,TOWEL)],bevel=.004)
boxes(BT+"zasuvky",K,[(shx-.012,shy-.24,1.12,shx,shy-.09,1.20,WHITE)],bevel=.003)
for q in (.128,.202): cyl(BT+"zasuvka_obrys",K,(shx-.0125,shy-q,1.16),(shx-.011,shy-q,1.16),.022,RING,32); cyl(BT+"zasuvka_stred",K,(shx-.013,shy-q,1.16),(shx-.011,shy-q,1.16),.0205,WHITE,32)
# umyvadlo, zrcadlo, sprcha
gx = X(352); ux = (gx+shx)/2; uw,ud = .58,.44; uy = bs+ud/2
loft(BT+"umyvadlo",K,[rrect(ux,uy-.03,uw-.22,ud-.14,.03,.725),rrect(ux,uy-.02,uw-.15,ud-.07,.03,.782),rrect(ux,uy,uw-.04,ud-.022,.03,.788),rrect(ux,uy,uw-.028,ud-.014,.03,.80),rrect(ux,uy,uw,ud-.002,.028,.878),
  rrect(ux,uy,uw-.008,ud-.010,.026,.885),rrect(ux,uy+.045,uw-.07,ud-.15,.035,.884),rrect(ux,uy+.045,uw-.08,ud-.16,.035,.875),rrect(ux,uy+.045,uw-.16,ud-.22,.04,.80)],WHITE)
cyl(BT+"baterie",K,(ux,bs+.065,.885),(ux,bs+.065,1.02),.021,CHROME,24); cyl(BT+"baterie_vytok",K,(ux,bs+.065,.985),(ux,bs+.185,.965),.012,CHROME)
boxes(BT+"baterie_paka",K,[(ux-.015,bs+.05,1.022,ux+.015,bs+.16,1.034,CHROME)],bevel=.003)
cyl(BT+"davkovac",K,(ux-.17,bs+.07,.885),(ux-.17,bs+.07,1.01),.035,WHITE,32); cyl(BT+"davkovac_pumpa",K,(ux-.17,bs+.07,1.01),(ux-.17,bs+.07,1.055),.01,BRASS)
boxes(BT+"davkovac_hubice",K,[(ux-.176,bs+.06,1.05,ux-.164,bs+.12,1.06,BRASS)])
tube(BT+"sifon",K,[(ux,uy,.74),(ux,uy,.56),(ux,uy-.04,.51),(ux,uy-.08,.56),(ux,uy-.09,.62),(ux,bs,.63)],.02,WHITE)
for q in (-.05,.05): cyl(BT+"ventil",K,(ux+.10+q,bs,.60),(ux+.10+q,bs+.05,.60),.013,CHROME); cyl(BT+"ventil_rozeta",K,(ux+.10+q,bs,.60),(ux+.10+q,bs+.006,.60),.027,CHROME,24); cyl(BT+"hadicka",K,(ux+.10+q,bs+.045,.60),(ux+.02+q*.3,bs+.07,.79),.005,STEEL)
cyl(BT+"sifon_matka",K,(ux,uy,.69),(ux,uy,.73),.03,CHROME,24); cyl(BT+"sifon_rozeta",K,(ux,bs,.63),(ux,bs+.012,.63),.04,WHITE,24)
turn(BT+"svicka",ux+.13,bs+.07,.885,((.028,0),(.03,.005),(.03,.04),(.026,.045)),AMBER); turn(BT+"svicka_vicko",ux+.13,bs+.07,.93,((.028,0),(.028,.014)),BEECH)
turn(BT+"difuzer",be-.08,shy+.50,1.18,((.027,0),(.027,.06),(.013,.068),(.013,.085)),BLACK)
for q in (-.05,-.02,.015,.05): cyl(BT+"difuzer_tycinka",K,(be-.08,shy+.50,1.25),(be-.08+q*.3,shy+.50+q,1.40),.0018,BEECH,8)
boxes(BT+"zrcadlo",K,[(ux-.29,bs,1.15,ux+.29,bs+.006,1.93,MIRROR)])
boxes(BT+"sklo_sprcha",K,[(gx-.004,bs+.012,.005,gx+.004,bs+1.0,2.05,GLASS)])
boxes(BT+"sklo_profil",K,[(gx-.004,bs+1.0,.005,gx+.004,bs+1.0015,2.05,EDGE),(gx-.008,bs,0,gx+.008,bs+.015,2.05,CHROME),(bw,bs+.96,2.05,gx+.012,bs+.985,2.07,CHROME)])
boxes(BT+"zlab",K,[(bw+.05,bs+.05,0,gx-.05,bs+.11,.002,STEEL)]+[(bw+.06+i*.02,bs+.06,.002,bw+.07+i*.02,bs+.10,.0025,BLACK) for i in range(int((gx-bw-.12)/.02))])
sx = (bw+gx)/2-.02
cyl(BT+"sprcha_tyc",K,(sx,bs+.05,1.22),(sx,bs+.05,1.95),.011,CHROME)
for z in (1.24,1.93): cyl(BT+"sprcha_drzak",K,(sx,bs,z),(sx,bs+.055,z),.016,CHROME)
boxes(BT+"sprcha_jezdec",K,[(sx-.06,bs+.035,1.69,sx+.07,bs+.065,1.71,CHROME)],bevel=.004)
cyl(BT+"sprcha_rucka",K,(sx-.05,bs+.07,1.68),(sx-.09,bs+.11,1.88),.011,CHROME); cyl(BT+"sprcha_hlavice",K,(sx-.09,bs+.10,1.895),(sx-.095,bs+.125,1.88),.045,CHROME,32)
cyl(BT+"sprcha_baterie",K,(sx-.08,bs+.06,1.05),(sx+.08,bs+.06,1.05),.022,CHROME,24)
for q in (-.075,.075): cyl(BT+"sprcha_rozeta",K,(sx+q,bs,1.05),(sx+q,bs+.06,1.05),.028,CHROME,24)
boxes(BT+"sprcha_paka",K,[(sx-.012,bs+.05,1.075,sx+.012,bs+.15,1.087,CHROME)],bevel=.003)
tube(BT+"sprcha_hadice",K,[(sx-.02,bs+.06,1.03),(sx-.05,bs+.08,.72),(sx-.07,bs+.08,.66),(sx-.08,bs+.08,.75),(sx-.065,bs+.08,1.3),(sx-.05,bs+.07,1.68)],.006,CHROME)
plant("Rostlina",be-.08,shy+.27,1.18,.055,.09,WHITE)

# ---------- svetla ----------
LAMPS = {"Pokoj 1":(690,307,38),"Pokoj 2":(1036,273,42),"Obyvak":(1036,745,55),"Satna":(690,632,16),"Chodba":(600,768,15),"Predsin":(335,800,13),"Kuchyn":(690,960,26),"Koupelna":(352,968,38)}
for n,(x,y,pw) in LAMPS.items():
    x,y = X(x),Y(y)
    rings = [[(x+q*math.cos(i*math.pi/20),y+q*math.sin(i*math.pi/20),H-z) for i in range(40)] for q,z in ((.17,.001),(.17,.03),(.155,.055),(.12,.075),(.06,.087),(.01,.09))]
    o = loft("Svitidlo_"+n,"Svitidla",rings,LAMP); o.visible_shadow = False; o.visible_diffuse = False
    l = bpy.data.lights.new("Svetlo_"+n,"POINT"); l.energy = pw; l.shadow_soft_size = .12; l.color = (1,.965,.91)
    o = link(l,"Svetlo_"+n,"Svitidla"); o.location = (x,y,H-.22); o.visible_camera = o.visible_glossy = False
l = bpy.data.lights.new("LED_linka","AREA"); l.shape='RECTANGLE'; l.size,l.size_y = .02,2.5; l.energy = 9; l.color = (1,.95,.88)
o = link(l,"LED_linka","Svitidla"); o.location = (kx+.05,(ks+kn)/2,1.404); o.visible_camera = False
w = bpy.data.worlds.new("Svet"); sc.world = w; w.use_nodes = True; BG = w.node_tree.nodes["Background"]
BG.inputs[0].default_value = (.80,.89,1,1)
l = bpy.data.lights.new("Slunce","SUN"); l.energy = 2.2; l.angle = .25; l.color = (1,.95,.87)
SUN = link(l,"Slunce","Svetla_kamery"); SUN.rotation_euler = (math.radians(28),math.radians(-16),0)

for n,v in ROOMS.items():
    cu = bpy.data.curves.new("Popisek_"+n,"FONT"); cu.body = f"{n}\n{v[2]} m²"; cu.size = v[4]
    cu.align_x = cu.align_y = 'CENTER'; cu.materials.append(DARK); o = link(cu,"Popisek_"+n,"Popisky"); o.location = (X(v[3][0]),Y(v[3][1]),.006)

def cam(n,loc,tgt,lens=None,ortho=None):
    c = bpy.data.cameras.new(n); o = link(c,n,"Svetla_kamery"); o.location = loc; c.clip_start = .03
    o.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    if ortho: c.type='ORTHO'; c.ortho_scale = ortho
    else: c.lens = lens
    return o
def icam(n,x,y,z,ang,lens):   # ang: 0 = vychod, -90 = jih
    p = Vector((X(x),Y(y),z)); a = math.radians(ang); return cam("Kamera_"+n,p,p+Vector((math.cos(a),math.sin(a),0)),lens)
INT = {"kuchyn_1":icam("kuchyn_1",795,964,1.04,180,16),"kuchyn_2":icam("kuchyn_2",660,780,1.02,-90,16),
 "koupelna_1":icam("koupelna_1",386,880,.97,-90,16),"koupelna_2":icam("koupelna_2",277,1028,.93,0,16),
 "chodba":icam("chodba",275,770,1.03,-31,16),"obyvak":icam("obyvak",990,985,1.0,90,16),"pokoj_2":icam("pokoj_2",1205,95,1.0,-118,16)}
INT["kuchyn_2"].data.clip_start = .60; INT["koupelna_1"].data.clip_start = .45
mid = Vector((X(745),Y(585),0))
top = cam("Kamera_shora",mid+Vector((0,0,20)),mid,ortho=12.2); top.rotation_euler = (0,0,0)
persp = cam("Kamera_3D",mid+Vector((-2.2,-8.5,18)),mid+Vector((0,-.35,.6)),44)

sc.render.engine = 'CYCLES'; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 10; sc.cycles.diffuse_bounces = 6
sc.cycles.transparent_max_bounces = 12; sc.cycles.sample_clamp_indirect = 4; sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
sc.view_settings.view_transform = 'AgX'; sc.unit_settings.system = 'METRIC'
p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'CUDA'; p.get_devices()
for d in p.devices: d.use = d.type=='CUDA'
if any(d.type=='CUDA' for d in p.devices): sc.cycles.device = 'GPU'
def mode(interior):
    for c in ("Strop","Preklady","Svitidla"): C[c].hide_render = C[c].hide_viewport = not interior
    C["Popisky"].hide_render = C["Popisky"].hide_viewport = interior; SUN.hide_render = interior; HL = bpy.data.objects["Linka_horni"]; HL.hide_render = HL.hide_viewport = not interior
    BG.inputs[1].default_value = .9 if interior else .75
    sc.view_settings.exposure = .55 if interior else .2
    sc.view_settings.look = 'AgX - Medium High Contrast'
args = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
fast = "nahled" in args; only = [a for a in args if a!="nahled"]
out = os.environ.get("OUT",bpy.app.tempdir) if fast else os.path.join(ROOT,"rendery","interier")
sc.cycles.samples = 256; sc.render.resolution_x,sc.render.resolution_y = 1500,1500
mode(False); sc.camera = persp
if not fast: bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT,"byt_3+1_interier.blend"))
for n,c in {**INT,"3d_pohled":persp,"shora":top}.items():
    if only and n not in only: continue
    i = n in INT; mode(i); sc.camera = c; k = .4 if fast else 1
    sc.render.resolution_x,sc.render.resolution_y = (int(1500*k),int((1000 if i else 1500)*k))
    sc.cycles.samples = (48 if fast else 110) if i else (24 if fast else 96)
    sc.render.filepath = os.path.join(out,n+".png"); bpy.ops.render.render(write_still=True)
