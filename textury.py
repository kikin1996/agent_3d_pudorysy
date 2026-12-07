"""Vytahne textury (dub, obklad, dlazba) z fotek ve slozce fotky/ do textury/. Spusteni: python textury.py"""
import os, numpy as np
from PIL import Image, ImageFilter
R = os.path.dirname(os.path.abspath(__file__)); os.makedirs(R+'/textury',exist_ok=True)
op = lambda n: Image.open(f'{R}/fotky/{n}.jpg').convert('RGB')
def quad(im,q,w,h):
    """q: rohy LH, PH, PD, LD ve fotce -> obdelnik w x h"""
    A,B = [],[]
    for (u,v),(x,y) in zip(q,((0,0),(w,0),(w,h),(0,h))):
        A += [[x,y,1,0,0,0,-u*x,-u*y],[0,0,0,x,y,1,-v*x,-v*y]]; B += [u,v]
    return im.transform((w,h),Image.PERSPECTIVE,tuple(np.linalg.solve(np.array(A,float),np.array(B,float))),Image.BICUBIC)
lin = lambda a: np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
srgb = lambda a: np.where(a<=.0031308,a*12.92,1.055*np.clip(a,1e-6,1)**(1/2.4)-.055)
arr = lambda im: lin(np.asarray(im,float)/255)
def img(a): return Image.fromarray((np.clip(srgb(np.clip(a,0,1)),0,1)*255+.5).astype('uint8'))
def plane(a):
    """odstrani plynuly prechod osvetleni (rovina v log. prostoru, kazdy kanal zvlast)"""
    h,w = a.shape[:2]; y,x = np.mgrid[0:h,0:w]; G = np.c_[x.ravel()/w-.5,y.ravel()/h-.5,np.ones(h*w)]; o = a.copy()
    for c in range(3):
        k = np.linalg.lstsq(G,np.log(a[...,c].ravel()+1e-4),rcond=None)[0]; o[...,c] = a[...,c]/np.exp((G[:,:2]@k[:2]).reshape(h,w))
    return o
def contrast(a,mean,k):
    return np.array(mean)*(a/a.mean((0,1)))**k

# --- dub: podlaha v kuchyni shora (600 px/m), kamera ve vysce 1,023 m, f = 853 px
f,hc,ppm = 853,1.023,600; pt = lambda X,d: (960+X*f/d,640+hc*f/d)
fl = arr(quad(op('kuchyne-podlaha-2'),[pt(-1.5,2.9),pt(1.3,2.9),pt(1.3,1.38),pt(-1.5,1.38)],1680,912))
L,Rr = fl[:,770:822].mean((0,1)),fl[:,842:894].mean((0,1))       # ostry stin od linky
t = np.clip((np.arange(1680)-824)/16,0,1)[None,:,None]; fl = fl*((1-t)+t*(L/Rr))
PL = [(435,80),(26,191),(730,191),(426,302),(14,412),(725,412),(438,524),(14,636),(723,636),(309,750)]
tone = []; rows = []
for x,y in PL:
    p = fl[y+3:y+108,x+3:min(x+709,1418)]; tone.append(p.mean()); rows.append(plane(p))
tone = np.array(tone)/np.mean(tone); out = []
for p,k in zip(rows,tone):
    p = contrast(p,(.45,.30,.172),1.15)*np.clip(k,.86,1.14)
    out.append(np.asarray(img(p).resize((1464,216),Image.LANCZOS).filter(ImageFilter.UnsharpMask(2,70,0))))
Image.fromarray(np.vstack(out)).save(R+'/textury/dub.png')

# --- obklad 60x30
k1,k2 = op('koupelna-1'),op('koupelna-2'); T = []
for x0,y0,x1,y1 in ((472,694,746,828),(472,846,746,965)):
    T.append((k1,[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]))
T += [(k2,q) for q in ([(38,446),(294,474),(292,606),(35,600)],[(34,613),(292,618),(288,752),(31,767)],[(31,781),(288,765),(286,897),(28,933)])]
out = [np.asarray(img(contrast(plane(arr(quad(i,q,600,300))),(.58,.535,.475),1.2)).filter(ImageFilter.UnsharpMask(2,50,0))) for i,q in T]
Image.fromarray(np.vstack(out)).save(R+'/textury/obklad.png')

# --- dlazba 60x60
hc = .97; fl = quad(k1,[pt(-.6,2.2),pt(.9,2.2),pt(.9,1.29),pt(-.6,1.29)],900,546)
out = [np.asarray(img(contrast(plane(arr(quad(fl,q,600,600))),(.31,.305,.29),1.35)).filter(ImageFilter.UnsharpMask(2,50,0)))
       for q in ([(208,154),(538,184),(524,522),(188,508)],[(632,206),(885,222),(880,528),(632,528)])]
Image.fromarray(np.vstack(out)).save(R+'/textury/dlazba.png')
