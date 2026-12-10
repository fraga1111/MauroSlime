"""Rivestimenti fotografici dell'imbocco di Vallisa, dal riferimento map/5.png."""
import math

import numpy as np


# Est, nord, quota assoluta; posa calibrata sui due spigoli e sulla soglia di fronte.
CAMERA = np.array((-399.32, 375.26, 2.16))
PITCH = math.radians(12.37)
FOCALE = 384 / math.tan(math.radians(68/2))
FRONTE = ((-409.19,363.57),(-383.59,364.20))
SINISTRA = ((-397.04,371.70),(-395.95,380.32))
DESTRA = ((-402.59,371.45),(-401.95,380.76))


def proietta(x,y,z):
    avanti = CAMERA[1]-y
    alto = z-CAMERA[2]
    profondita = avanti*math.cos(PITCH)+alto*math.sin(PITCH)
    return (647.5 + FOCALE*(CAMERA[0]-x)/np.maximum(.05,profondita),
            384 - FOCALE*(alto*math.cos(PITCH)-avanti*math.sin(PITCH))/np.maximum(.05,profondita),
            profondita)


def prepara(foto, cartella):
    from PIL import Image, ImageDraw, ImageFilter
    from cantonali_vallisa import genera as genera_cantonali
    from prospetto_vallisa import genera as genera_fronte

    genera_fronte(foto,cartella/"Vallisa prospetto.jpg")
    genera_cantonali(foto,cartella/"Vallisa ocra.jpg",cartella/"Vallisa marmo.jpg")
    with Image.open(foto) as im:
        src=im.convert("RGB")
    # Proiezione sulla parete vera: la targa resta leggibile anche guardando lo spigolo di lato.
    for left,(nome,piano,contorno) in enumerate((
        ("Vallisa marmo",DESTRA,[(1087,202),(1294,37),(1294,764),(1190,764),(1156,579),(1131,427)]),
        ("Vallisa ocra",SINISTRA,[(0,0),(366,0),(297,237),(236,767),(0,767)]))):
        path=cartella/(nome+".jpg")
        with Image.open(path) as patch:
            campione=patch.convert("RGB")
        rng=np.random.default_rng(42+left)
        w,h=1024,1024
        v,u=np.mgrid[0:h,0:w]
        z=10*(1-v/(h-1))
        a,b=np.array(piano)
        t=u/(w-1)
        if left:t=1-t
        x=a[0]+t*(b[0]-a[0])
        y=a[1]+t*(b[1]-a[1])
        axis=(b-a)/np.linalg.norm(b-a)
        normal=np.array((-axis[1],axis[0]))
        if np.dot(CAMERA[:2]-a,normal)<0:normal=-normal
        x+=normal[0]*.19
        y+=normal[1]*.19
        sx,sy,depth=proietta(x,y,z)
        contour=Image.new("L",src.size)
        ImageDraw.Draw(contour).polygon(contorno,fill=255)
        mask=np.asarray(contour.filter(ImageFilter.GaussianBlur(1.0)))
        xi=np.clip(np.rint(sx).astype(int),0,1294)
        yi=np.clip(np.rint(sy).astype(int),0,767)
        # Prolunga di pochi pixel il bordo della pittura fino allo spigolo del modello.
        has_row=np.any(mask>250,axis=1)
        first=np.argmax(mask>250,axis=1)
        last=1294-np.argmax((mask>250)[:,::-1],axis=1)
        sample=np.clip(xi,first[yi],last[yi])
        alpha=(mask[yi,sample]/255)*np.clip(1-abs(sample-xi)/44,0,1)*has_row[yi]
        alpha*=((sx>=0)&(sx<=1294)&(sy>=0)&(sy<=767)&(depth>.15))
        # Continua i materiali nei tratti nascosti, senza ripetere targhe e manifesti.
        base=np.array((173,151,117) if left else (171,175,182))
        tono=np.asarray(Image.fromarray(rng.integers(0,255,(25,25),dtype=np.uint8)).resize((w,h),Image.Resampling.BICUBIC),float)
        sotto=base+(tono-128)[:,:,None]*.085+rng.normal(0,1.3,(h,w,1))
        if left:
            pietra=campione.crop((16,660,385,748)).resize((220,94),Image.Resampling.BICUBIC)
            sotto=np.where((z<1.10)[:,:,None],np.asarray(pietra)[v%94,u%220],sotto)
        else:
            sotto-=np.where(((v%58)<2)|(((u+(v//58%2)*59)%119)<2),16,0)[:,:,None]
        # Feathering al bordo dell'immagine, evitando aloni dalla strada o dagli infissi.
        edge=np.minimum.reduce((sx,1294-sx,sy,767-sy))
        alpha*=np.clip(edge/15,0,1)
        out=sotto*(1-alpha[:,:,None])+np.asarray(src)[yi,sample]*alpha[:,:,None]
        Image.fromarray(np.uint8(np.clip(out,0,255))).save(path,quality=91,optimize=True)
    lastra=src.transform((384,320),Image.Transform.QUAD,(663,638,600,755,1006,755,935,638),Image.Resampling.BICUBIC)
    # Bordo specchiato per ripetere le basole senza discontinuità nella fuga.
    pav=Image.new("RGB",(768,640))
    pav.paste(lastra,(0,0))
    pav.paste(lastra.transpose(Image.Transpose.FLIP_LEFT_RIGHT),(384,0))
    pav.paste(pav.crop((0,0,768,320)).transpose(Image.Transpose.FLIP_TOP_BOTTOM),(0,320))
    pav.save(cartella/"Vallisa basole.jpg",quality=88,optimize=True)
    intradosso=src.transform((256,128),Image.Transform.QUAD,(1010,31,972,100,1072,91,1154,18),Image.Resampling.BICUBIC)
    intradosso.save(cartella/"Vallisa intradosso.jpg",quality=89)


def fotografico(nome,path,verts,faces,uvs):
    import bpy
    mesh=bpy.data.meshes.new(nome)
    mesh.from_pydata(verts,[],faces)
    layer=mesh.uv_layers.new(name="Fotografia rettificata")
    for loop,uv in zip(layer.data,uvs):loop.uv=uv
    mat=bpy.data.materials.new(nome)
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    im=nodes.new("ShaderNodeTexImage")
    im.image=bpy.data.images.load(str(path))
    im.image.pack()
    # La luce e le ombre nelle tre foto sono già impresse nel colore.
    bg=nodes.new("ShaderNodeBackground")
    mat.node_tree.links.new(im.outputs["Color"],bg.inputs["Color"])
    mat.node_tree.links.new(bg.outputs[0],nodes["Material Output"].inputs[0])
    mesh.materials.append(mat)
    obj=bpy.data.objects.new(nome,mesh)
    bpy.context.collection.objects.link(obj)


def costruisci(cartella,quota,settore):
    import bpy
    from mathutils import Vector
    uv=[(0,0),(1,0),(1,1),(0,1)]
    def parete(nome,piano,sx,dx,base,cima,stacco):
        a,b=np.array(piano)
        t=(b-a)/np.linalg.norm(b-a)
        n=np.array([-t[1],t[0]])
        if np.dot(CAMERA[:2]-a,n)<0:n=-n
        verts=[(*((a+u*t)+n*stacco),z) for u,z in ((sx,base),(dx,base),(dx,cima),(sx,cima))]
        fotografico(nome,cartella/(nome+".jpg"),verts,[(0,1,2,3)],uv)
        return a,t,n

    # Foto centrale orientata est -> ovest, davanti agli intonaci del modello base.
    a,t,n=parete("Vallisa prospetto",FRONTE,16.1,.48,.32,14.12,.18)
    for nome,piano,inversa in (("Vallisa ocra",SINISTRA,True),("Vallisa marmo",DESTRA,False)):
        lung=np.linalg.norm(np.subtract(*piano))
        parete(nome,piano,lung if inversa else 0,0 if inversa else lung,.0,10,.19)
    s=settore("Vallisa balconi e grondaie")
    up=Vector((0,0,1))
    # Ascisse e quote vengono dai vani nella foto rettificata.
    def punto(u,v,sporgenza):
        return Vector((*(a+t*(16.1-15.62*u)+n*(.18+sporgenza)),.32+13.8*v))
    for u0,u1,v,depth in ((.058,.694,.235,.62),(.128,.276,.58,.34),(.475,.627,.58,.34),(.824,.976,.58,.34)):
        rings=[[punto(u,v,sp)+up*z for u,sp in ((u0,0),(u1,0),(u1,depth),(u0,depth))]
               for z in (-.11,0)]
        s.anelli(rings,14)
        h=.84
        for z in (.08,h):
            s.tubo(punto(u0,v,depth)+up*z,punto(u1,v,depth)+up*z,.019,0,5)
        for u in np.linspace(u0,u1,1+round((u1-u0)*15.62/.44)):
            s.tubo(punto(u,v,depth),punto(u,v,depth)+up*h,.013,0,4)
        for u in (u0,u1):
            s.tubo(punto(u,v,0)+up*h,punto(u,v,depth)+up*h,.019,0)
    s.tubo(punto(.372,0,.03),punto(.372,.93,.03),.043,0)
    # Il balcone sul cantonale destro entra nella parte alta della foto.
    a2,b2=np.array(DESTRA)
    tang=(b2-a2)/np.linalg.norm(b2-a2)
    nn=np.array((tang[1],-tang[0]))
    def destro(d,sp,z):return Vector((*(a2+tang*d+nn*sp),z))
    s.anelli([[destro(d,sp,z) for d,sp in ((0,0),(3.8,0),(3.8,1.22),(0,1.22))] for z in (4.88,5.05)],14)
    fondo=[destro(d,sp,4.876) for d,sp in ((0,0),(3.8,0),(3.8,1.22),(0,1.22))]
    fotografico("Vallisa intradosso",cartella/"Vallisa intradosso.jpg",fondo,[(0,1,2,3)],uv)
    for z in (5.13,5.95):s.tubo(destro(0,1.21,z),destro(3.8,1.21,z),.023,0)
    for d in np.arange(0,3.8,.16):s.tubo(destro(d,1.21,5.05),destro(d,1.21,5.95),.015,0,4)
    s.salva()

    # Due superfici seguono lo sbocco a T.
    verts,faces,uvs=[],[],[]
    for xmin,xmax,ymin,ymax in ((-409.3,-387.2,364.22,371.5),(-402.55,-396.98,371.5,380.4)):
        nx,ny=math.ceil((xmax-xmin)/.85),math.ceil((ymax-ymin)/.85)
        offset=len(verts)
        for y in np.linspace(ymin,ymax,ny+1):
            for x in np.linspace(xmin,xmax,nx+1):verts.append((x,y,quota(x,y)+.026))
        for iy in range(ny):
            for ix in range(nx):
                i=offset+iy*(nx+1)+ix
                f=(i,i+1,i+nx+2,i+nx+1)
                faces.append(f)
                uvs.extend([((verts[k][0]+399)/4.3,(verts[k][1]-371)/3.2) for k in f])
    fotografico("Vallisa basole",cartella/"Vallisa basole.jpg",verts,faces,uvs)
