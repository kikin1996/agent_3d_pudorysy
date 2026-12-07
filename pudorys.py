"""3D pudorys bytu 3+1. Souradnice jsou v pixelech puvodniho planku, S = metry na pixel.
Spusteni: blender -b --factory-startup --python-exit-code 1 -P pudorys.py"""
import bpy, bmesh, math, os
from mathutils import Vector
ROOT = os.path.dirname(os.path.abspath(__file__))
S = 0.010476          # z plochy obyvaku 21,45 m2
H = 2.60              # svetla vyska (odhad)
DOOR_H = 2.02
SILL, HEAD = 0.85, 2.35   # parapet / nadprazi oken (odhad)
X = lambda x: (x-243)*S
Y = lambda y: (1116-y)*S

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def coll(n):
    c = bpy.data.collections.new(n); sc.collection.children.link(c); return c
C = {n: coll(n) for n in ["Steny","Preklady","Strop","Podlahy","Dvere","Okna","Vybaveni","Popisky","Svetla_kamery"]}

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
# tenke sklo: pro stinove paprsky pruhledne
nt = GLASS.node_tree; out = nt.nodes["Material Output"]; bs = nt.nodes["Principled BSDF"]
bs.inputs["IOR"].default_value = 1.02
mx = nt.nodes.new("ShaderNodeMixShader"); tr = nt.nodes.new("ShaderNodeBsdfTransparent"); lp = nt.nodes.new("ShaderNodeLightPath")
nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs[0]); nt.links.new(bs.outputs[0], mx.inputs[1])
nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
WOOD = pattern("Podlaha_drevo", (.46,.29,.16),(.38,.23,.12),(.22,.13,.07), 1.2,.19,.002,.37,.45)
TILE = pattern("Podlaha_dlazba",(.60,.59,.56),(.56,.55,.52),(.36,.35,.33), .33,.33,.003,0,.3)
CONC = pattern("Podlaha_lodzie",(.40,.40,.39),(.37,.37,.36),(.25,.25,.24), .30,.30,.003,0,.8)

# nazev: (obdelniky, podlaha, plocha z planku, stred popisku, velikost)
ROOMS = {
 "Pokoj 1": ([(555,74,825,540)], WOOD, "13,88", (690,300), .30),
 "Pokoj 2": ([(844,74,1228,473)], WOOD, "16,81", (1036,270), .30),
 "Obývací pokoj": ([(844,492,1228,1001)], WOOD, "21,45", (1050,760), .30),
 "Šatna": ([(555,559,825,703)], WOOD, "4,3", (690,632), .24),
 "Chodba": ([(262,722,825,814),(262,814,421,901)], TILE, "8,2", (490,768), .24),
 "Koupelna s WC": ([(262,920,503,1097),(440,833,503,920)], TILE, "5,2", (352,960), .165),
 "Kuchyň": ([(522,833,825,1097)], TILE, "8,95", (710,965), .26),
 "Lodžie": ([(844,1020,1242,1111)], CONC, "4,5", (1043,1066), .24),
}
WALLS = [(537,55,555,722),(537,55,1247,74),(1228,55,1247,1020),(825,55,844,1116),(825,473,1247,492),
 (825,1001,1247,1020),(537,540,844,559),(243,703,844,722),(243,703,262,1116),(243,1097,844,1116),
 (421,814,844,833),(421,814,440,920),(243,901,440,920),(503,814,522,1116)]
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
           "Obyvak":((994,1001,1190,1020),1093),"Kuchyn":((622,1097,718,1116),None)}

inside = lambda r,x,y: r[0]<x<r[2] and r[1]<y<r[3]
wmat = {n: mat("Stena_"+n.replace(" ","_"), (.84,.83,.80), .85) for n in ROOMS}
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
        if inside(d[0],x,y): return n=="Lodzie" and z>HEAD
    return not any(inside(w[0],x,y) and SILL<z<HEAD for w in WINDOWS.values())
voxel_mesh("Steny","Steny",walls,[0,SILL,HEAD,H])
LINT = PASS+[d[0] for n,d in DOORS.items() if n!="Lodzie"]
voxel_mesh("Preklady_nad_dvermi","Preklady",lambda x,y,z: z>DOOR_H and any(inside(r,x,y) for r in LINT),[0,DOOR_H,H])

def boxes(name, c, items, origin=(0,0,0), bevel=0):
    """items: (x0,y0,z0,x1,y1,z1,material) v metrech"""
    bm = bmesh.new(); mats = []
    for x0,y0,z0,x1,y1,z1,m in items:
        if m not in mats: mats.append(m)
        x0,x1 = sorted((x0,x1)); y0,y1 = sorted((y0,y1)); o = Vector(origin)
        p = [bm.verts.new(Vector(q)-o) for q in [(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]]
        for q in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
            bm.faces.new([p[a] for a in q]).material_index = mats.index(m)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    ob = link(me,name,c); ob.location = origin
    if bevel:
        b = ob.modifiers.new("Hrany","BEVEL"); b.width = bevel; b.segments = 2
    return ob
def P(r,z0,z1,m): return (X(r[0]),Y(r[1]),z0,X(r[2]),Y(r[3]),z1,m)

# podlahy, prahy, deska, strop
for n,v in ROOMS.items(): boxes("Podlaha_"+n,"Podlahy",[P(r,-.04,0,v[1]) for r in v[0]])
boxes("Prahy","Podlahy",[P(r,-.04,0,TILE if r in (PASS[1],DOORS["Koupelna"][0],DOORS["Vchod"][0]) else WOOD) for r in LINT+[DOORS["Lodzie"][0]]])
FP = [(537,55,1247,703),(243,703,1247,1116)]
boxes("Deska","Podlahy",[P(r,-.24,-.041,FAC) for r in FP])
boxes("Strop","Strop",[P(r,H,H+.15,WHITE) for r in FP])
boxes("Zabradli_lodzie","Steny",[P((844,1111,1247,1116),-.04,1.1,FAC),P((1242,1020,1247,1111),-.04,1.1,FAC)])

# dvere (pocatek kridla = pant, zavreni = otoceni kolem Z)
for n,(r,h,a,s,m) in DOORS.items():
    bal = m is None; top = HEAD if bal else DOOR_H; fm = WHITE if bal else m
    hor = a[0]!=0; x0,x1 = sorted((X(r[0]),X(r[2]))); y0,y1 = sorted((Y(r[1]),Y(r[3]))); t,e = .04,(0 if bal else .012)
    if hor: fr = [(x0,y0-e,0,x0+t,y1+e,top,fm),(x1-t,y0-e,0,x1,y1+e,top,fm),(x0+t,y0-e,top-t,x1-t,y1+e,top,fm)]
    else:   fr = [(x0-e,y0,0,x1+e,y0+t,top,fm),(x0-e,y1-t,0,x1+e,y1,top,fm),(x0-e,y0+t,top-t,x1+e,y1-t,top,fm)]
    boxes("Zaruben_"+n,"Dvere",fr)
    A = Vector((a[0],-a[1],0)); D = Vector((s[0],-s[1],0)); w = (x1-x0 if hor else y1-y0)-2*t-.01
    O = Vector((X(h[0]),Y(h[1]),0))+A*t+D*.015
    def lb(u0,u1,d0,d1,z0,z1,m):
        p,q = O+A*u0+D*d0, O+A*u1+D*d1; return (p.x,p.y,z0,q.x,q.y,z1,m)
    zt = top-t-.005
    if bal: it = [lb(0,.05,0,.08,.01,zt,WHITE),lb(0,.05,w-.08,w,.01,zt,WHITE),lb(0,.05,.08,w-.08,.01,.12,WHITE),
                  lb(0,.05,.08,w-.08,zt-.08,zt,WHITE),lb(.02,.03,.08,w-.08,.12,zt-.08,GLASS)]
    else: it = [lb(0,.04,0,w,.008,zt,m)]
    it += [lb(-.045,-.03,w-.17,w-.04,1.03,1.05,METAL),lb(-.045,0,w-.06,w-.04,1.03,1.05,METAL),
           lb(.07,.085,w-.17,w-.04,1.03,1.05,METAL),lb(.04,.085,w-.06,w-.04,1.03,1.05,METAL)]
    boxes("Kridlo_"+n,"Dvere",it,origin=O)

# okna
for n,(r,sp) in WINDOWS.items():
    yc = (Y(r[1])+Y(r[3]))/2; e = [X(r[0])]+([X(sp)] if sp else [])+[X(r[2])]; it = []; t = .07
    for a,b in zip(e,e[1:]):
        it += [(a,yc-.035,SILL,a+t,yc+.035,HEAD,WHITE),(b-t,yc-.035,SILL,b,yc+.035,HEAD,WHITE),
               (a+t,yc-.035,SILL,b-t,yc+.035,SILL+t,WHITE),(a+t,yc-.035,HEAD-t,b-t,yc+.035,HEAD,WHITE),
               (a+t,yc-.006,SILL+t,b-t,yc+.006,HEAD-t,GLASS)]
    boxes("Okno_"+n,"Okna",it)
    d = -1 if r[1]<100 else 1; yi = Y(r[3]) if d<0 else Y(r[1])
    x_l = e[0] if n=="Obyvak" else e[0]-.04
    boxes("Parapet_"+n,"Okna",[(x_l,yi,SILL-.025,e[-1]+.04,yi+d*.15,SILL,WHITE)])

# vybaveni zakreslene v planku
sx0,sx1,sy0,sy1 = 537,575,858,918
boxes("Linka","Vybaveni",[P((522,833,587,1097),.1,.86,WHITE),P((522,833,582,1097),0,.1,GREY),
  P((522,833,592,sy0),.86,.90,GREY),P((522,sy1,592,1097),.86,.90,GREY),P((522,sy0,sx0,sy1),.86,.90,GREY),P((sx1,sy0,592,sy1),.86,.90,GREY)])
boxes("Drez","Vybaveni",[P((sx0,sy0,sx1,sy1),.861,.866,METAL),P((528,886,531,889),.9,1.15,METAL),P((528,886,548,889),1.13,1.15,METAL)])
boxes("Pracka","Vybaveni",[P((446,1025,501,1095),0,.85,WHITE)],bevel=.015)
boxes("Umyvadlo","Vybaveni",[P((382,1069,420,1097),.72,.76,WHITE),P((382,1069,385,1097),.76,.86,WHITE),P((417,1069,420,1097),.76,.86,WHITE),
  P((385,1069,417,1072),.76,.86,WHITE),P((385,1090,417,1097),.76,.86,WHITE),P((396,1078,406,1097),0,.72,WHITE),P((400,1080,402,1094),.95,.97,METAL),P((400,1092,402,1094),.86,.97,METAL)])
def prism(name,pts,z0,z1,m,bevel=0):
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new((x,y,z0)) for x,y in pts])
    g = bmesh.ops.extrude_face_region(bm,geom=[f]); bmesh.ops.translate(bm,vec=(0,0,z1-z0),verts=[q for q in g["geom"] if isinstance(q,bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m); o = link(me,name,"Vybaveni")
    if bevel: b = o.modifiers.new("Hrany","BEVEL"); b.width=bevel; b.segments=3; b.limit_method='ANGLE'
    return o
# sprchovy kout (ctvrtkruh v levem dolnim rohu)
cx,cy,R = X(262),Y(1097),.96
arc = lambda r: [(cx+r*math.cos(i*math.pi/48),cy+r*math.sin(i*math.pi/48)) for i in range(25)]
prism("Sprcha_vanicka",[(cx,cy)]+arc(R),0,.12,WHITE,.01)
prism("Sprcha_sklo",arc(R-.02)+arc(R-.028)[::-1],.12,1.95,GLASS)
prism("Sprcha_profil",arc(R-.01)+arc(R-.04)[::-1],1.95,1.98,METAL)
# WC
wx,wy = X(503),Y(970)
def oval(a,b,ox): return [(ox+a*math.cos(i*math.pi/20),wy+b*math.sin(i*math.pi/20)) for i in range(40)]
prism("WC_misa",oval(.22,.17,wx-.38),0,.38,WHITE,.03); prism("WC_prkenko",oval(.235,.185,wx-.38),.385,.42,WHITE,.012)
boxes("WC_nadrzka","Vybaveni",[(wx-.17,wy-.19,.38,wx,wy+.19,.78,WHITE),(wx-.2,wy-.1,0,wx,wy+.1,.38,WHITE)],bevel=.015)

# popisky
for n,v in ROOMS.items():
    cu = bpy.data.curves.new("Popisek_"+n,"FONT"); cu.body = f"{n}\n{v[2]} m²"; cu.size = v[4]
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.materials.append(DARK if v[1] is not WOOD else WHITE)
    o = link(cu,"Popisek_"+n,"Popisky"); o.location = (X(v[3][0]),Y(v[3][1]),.006)

# svetlo, kamery, render
w = bpy.data.worlds.new("Svet"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (.93,.96,1,1); w.node_tree.nodes["Background"].inputs[1].default_value = .75
l = bpy.data.lights.new("Slunce","SUN"); l.energy = 2.4; l.angle = .2; l.color = (1,.95,.87)
o = link(l,"Slunce","Svetla_kamery"); o.rotation_euler = (math.radians(32),math.radians(-18),0)
mid = Vector((X(745),Y(585),0))
def cam(n,loc,tgt,lens=None,ortho=None):
    c = bpy.data.cameras.new(n); o = link(c,n,"Svetla_kamery"); o.location = loc
    o.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    if ortho: c.type='ORTHO'; c.ortho_scale = ortho
    else: c.lens = lens
    return o
top = cam("Kamera_shora",mid+Vector((0,0,20)),mid,ortho=12.2); top.rotation_euler = (0,0,0)
persp = cam("Kamera_3D",mid+Vector((-2.2,-8.5,18)),mid+Vector((0,-.35,.6)),46)
C["Strop"].hide_render = C["Strop"].hide_viewport = True
C["Preklady"].hide_render = C["Preklady"].hide_viewport = True
sc.render.engine = 'CYCLES'; sc.cycles.samples = 96; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 8
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = -.25
sc.render.resolution_x, sc.render.resolution_y = 1500,1500
sc.unit_settings.system = 'METRIC'
try:
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'CUDA'; p.get_devices()
    g = [d for d in p.devices if d.type=='CUDA']
    for d in p.devices: d.use = d.type=='CUDA'
    if g: sc.cycles.device = 'GPU'
    print("GPU:",[d.name for d in g])
except Exception as e: print("GPU nedostupna:",e)
for n,v in ROOMS.items(): print(f"PLOCHA {n}: model {sum((r[2]-r[0])*(r[3]-r[1]) for r in v[0])*S*S:.2f}  planek {v[2]}")
bm = bmesh.new(); bm.from_mesh(bpy.data.objects["Steny"].data); print("NEMANIFOLD hran:",sum(not e.is_manifold for e in bm.edges)); bm.free()
sc.camera = persp
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT,"byt_3+1.blend"))
for c,f in ((persp,"3d_pohled.png"),(top,"shora.png")):
    sc.camera = c; sc.render.filepath = os.path.join(ROOT,"rendery",f); bpy.ops.render.render(write_still=True)
