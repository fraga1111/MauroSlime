"""Dettagli dai punti di map/plan1 dettagli.png. Eseguire con Python (Pillow, NumPy) e Blender 5."""
from pathlib import Path
import math
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "gioco/mappa/bari_vecchia_dettagli.glb"


def atlante(path):
    from PIL import Image, ImageDraw, ImageFont
    import numpy as np
    # Ogni elemento usa una cella con margine per i mipmap, anche i materiali pieni.
    colori = [(67,66,61),(225,215,191),(149,90,64),(75,96,60),
              (104,122,71),(161,59,68),(207,183,135),(115,94,71),
              (228,218,191),(228,218,191),(228,218,191),(53,53,50),
              (184,164,128),(114,123,128),(170,159,140),(68,86,75)]
    rng = np.random.default_rng(42)
    img = Image.new("RGB",(1024,512))
    colori += [(108,99,89),(100,87,74),(120,107,95),(109,104,96)]
    for k, rgb in enumerate(colori):
        noise = rng.normal(0, 3.5,(64,256,1))
        tile = Image.fromarray(np.uint8(np.clip(noise + rgb,0,255)))
        if k == 13:
            # Finestra con persiane, architrave e davanzale dal prospetto del punto 5.
            with Image.open(ROOT/"map/5.png") as foto:
                tile = foto.convert("RGB").transform((256,64), Image.Transform.QUAD,
                        (686,63,680,222,819,222,818,64), Image.Resampling.BICUBIC)
        if k in (16,17):
            with Image.open(ROOT/"map/5.png") as foto:
                # Battente in legno e seconda finestra, rettificati sul piano della facciata.
                quad = ((977,468,988,593,1098,590,1085,465) if k==16
                        else (444,84,446,202,561,202,556,81))
                tile = foto.convert("RGB").transform((256,64),Image.Transform.QUAD,quad,Image.Resampling.BICUBIC)
        if k == 18:
            d=ImageDraw.Draw(tile)
            for h in range(3,62,3):
                d.line((2,h,253,h),fill=(83,82,75))
                d.line((3,h+1,252,h+1),fill=(147,142,132))
            d.rectangle((119,54,136,56),fill=(65,61,55))
        if k in (8,9,10,11):
            label = {8:"STRADA VALLISA",9:"STRADA SAN BENEDETTO",10:"PIAZZA DEL FERRARESE",11:"TABACCHI"}[k]
            d = ImageDraw.Draw(tile)
            ink = (224,218,195) if k == 11 else (67,62,54)
            d.rectangle((5,5,250,58),outline=ink,width=1)
            font = ImageFont.truetype("times.ttf",21 if k in (9,10) else 26)
            d.text((128,32),label,font=font,anchor="mm",fill=ink)
        img.paste(tile,((k%4)*256,(k//4)*64))
    img.save(path)


if __name__ == "__main__" and "--" not in sys.argv:
    import subprocess
    import shutil
    blender = shutil.which("blender") or r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
    with tempfile.TemporaryDirectory() as tmp:
        from finiture_bari import prepara_texture
        from scorcio_vallisa import prepara as prepara_scorcio
        from scorcio_ferrarese import prepara as prepara_ferrarese
        atlas = Path(tmp)/"Materiali Bari Vecchia.png"
        atlante(atlas)
        prepara_texture(ROOT/"map",Path(tmp)/"Intonaci Bari.jpg")
        prepara_scorcio(ROOT/"map/5.png",Path(tmp))
        prepara_ferrarese(ROOT/"map",Path(tmp))
        from scorcio_texture import prepara as prepara_scorci      # foto 6 e 7 (e le prossime): map/scorci
        prepara_scorci(Path(tmp))
        subprocess.run([blender,"-b","--factory-startup","--python-exit-code","1","--python",__file__,"--",str(atlas)],check=True)
    sys.exit()

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(ROOT/"tools"))
from ritaglia_mappa import leggi_glb, leggi_accessor, matrice, pezzi_staccati, USCITA, PISTA, Pista
import json

Z = Vector((0,0,1))
X = Vector((1,0,0))
Y = Vector((0,1,0))
bpy.ops.wm.read_factory_settings(use_empty=True)
pista = Pista(json.loads(PISTA.read_text(encoding="utf-8")))
material = bpy.data.materials.new("Bari | pietra, tela, ferro e targhe")
material.use_nodes = True
im = bpy.data.images.load(sys.argv[-1])
im.pack()
tex = material.node_tree.nodes.new("ShaderNodeTexImage")
tex.image = im
shader = material.node_tree.nodes.get("Principled BSDF")
material.node_tree.links.new(tex.outputs["Color"],shader.inputs["Base Color"])
shader.inputs["Roughness"].default_value = .88


def superfici():
    """Legge solo i triangoli circostanti dalla mappa già adattata alle auto."""
    j, binary = leggi_glb(USCITA)
    gruppi = {s:([],[]) for s in ("muro","suolo","balcone")}
    def visita(i,parent):
        n = j["nodes"][i]
        m = parent @ matrice(n)
        nome = n.get("name","")
        tipo = ("muro" if nome.startswith("facciata") else "balcone" if nome.startswith("ferro_")
                else "suolo" if nome.startswith(("strada","piazza","marciapiede","terreno","verde")) else None)
        if tipo and "mesh" in n:
            vert,tri = gruppi[tipo]
            for p in j["meshes"][n["mesh"]]["primitives"]:
                pos = leggi_accessor(j,binary,p["attributes"]["POSITION"]) @ m[:3,:3].T + m[:3,3]
                xyz = np.column_stack((pos[:,0],-pos[:,2],pos[:,1]))
                idx = leggi_accessor(j,binary,p["indices"]).reshape(-1,3)
                pts = xyz[idx]
                keep = ((pts[:,:,0].min(1)<-280)&(pts[:,:,0].max(1)>-460)&
                        (pts[:,:,1].min(1)<505)&(pts[:,:,1].max(1)>310))
                if keep.any():
                    used, indices = np.unique(idx[keep],return_inverse=True)
                    tri.extend((indices.reshape(-1,3)+len(vert)).tolist())
                    vert.extend(xyz[used].tolist())
        for child in n.get("children",[]):
            visita(child,m)
    for i in j["scenes"][j.get("scene",0)]["nodes"]:
        visita(i,np.eye(4))
    return {k:BVHTree.FromPolygons(v,f,all_triangles=True) for k,(v,f) in gruppi.items()}

bvh = superfici()


class Settore:
    def __init__(self,nome):
        self.nome = nome
        self.v, self.f, self.tiles = [],[],[]

    def faccia(self,pts,col):
        self.f.append(tuple(range(len(self.v),len(self.v)+len(pts))))
        self.v.extend(pts)
        self.tiles.append(col)

    def anelli(self, rings, col):
        for low,high in zip(rings,rings[1:]):
            for i,a in enumerate(low):
                k=(i+1)%len(low)
                self.faccia([a,low[k],high[k],high[i]],col)
        self.faccia(list(reversed(rings[0])),col)
        self.faccia(rings[-1],col)

    def tubo(self,a,b,r,col,n=5):
        d=(b-a).normalized()
        u=d.cross(Y if abs(d.y)<.8 else X).normalized()*r
        v=d.cross(u)
        ring=[u*math.cos(i*math.tau/n)+v*math.sin(i*math.tau/n) for i in range(n)]
        self.anelli([[p+q for q in ring] for p in (a,b)],col)

    def profilo(self,p,radii,col,n=8):
        ring=[X*math.cos(i*math.tau/n)+Y*math.sin(i*math.tau/n) for i in range(n)]
        self.anelli([[p+Z*h+q*r for q in ring] for h,r in radii],col)

    def salva(self):
        if not self.f:
            raise ValueError(self.nome)
        mesh=bpy.data.meshes.new(self.nome)
        mesh.from_pydata(self.v,[],self.f)
        uv=mesh.uv_layers.new(name="Atlante")
        for poly,col in zip(mesh.polygons,self.tiles):
            for i,loop in enumerate(poly.loop_indices):
                u,v=((0,0),(1,0),(1,1),(0,1))[i%4]
                uv.data[loop].uv=((col%4+.012+.976*u)/4,(7-col//4+.045+.91*v)/8)
        obj=bpy.data.objects.new(self.nome,mesh)
        bpy.context.collection.objects.link(obj)
        mesh.materials.append(material)
        print(self.nome,len(self.f),"facce")


def quota(x,y):
    hit=bvh["suolo"].ray_cast(Vector((x,y,28)),-Z,60)[0]
    if hit is None:
        raise ValueError((x,y))
    return hit.z


def parete(x,y,h,dx,dy):
    p=Vector((x,y,quota(x,y)+h))
    direction=Vector((dx,dy,0)).normalized()
    hit,normal,_,_=bvh["muro"].ray_cast(p,direction,48)
    if hit is None or abs(normal.z)>.15:
        return None
    if normal.dot(direction)>0:
        normal=-normal
    normal.z=0
    return hit,normal.normalized()


def targa(s,wall,tile,w,h):
    p,n=wall
    u=Z.cross(n)*w/2
    p=p+n*.095
    s.faccia([p-u-Z*h/2,p+u-Z*h/2,p+u+Z*h/2,p-u+Z*h/2],tile)


def lanterna(s,wall):
    p,n=wall
    s.tubo(p,p+n*.67,.035,0)
    s.tubo(p-Z*.33,p+n*.52,.025,0)
    q=p+n*.62
    s.profilo(q,[(-.60,.045),(-.52,.12),(-.24,.17)],6,4)
    s.profilo(q,[(-.25,.20),(-.11,.055),(-.055,.028)],0,4)
    s.tubo(q-Z*.06,q,.022,0)
    for a in (X,-X,Y,-Y):
        s.tubo(q-Z*.52+a*.12,q-Z*.24+a*.17,.014,0)


def fioriera(s,p,n):
    t=Z.cross(n)
    q=p+n*.12
    rings=[[q+Z*h+t*a*w+n*b*d for a,b in ((-1,-1),(1,-1),(1,1),(-1,1))]
           for h,w,d in ((0,.45,.10),(.19,.52,.15),(.22,.53,.16))]
    s.anelli(rings,2)
    for i in range(7):
        a=q+t*((i-3)*.143)+Z*(.23+.03*(i%2))
        s.profilo(a,[(-.04,.04),(.03,.12),(.12,.05)],3+i%2,5)
        if i%2==0:
            s.profilo(a+Z*.12,[(0,.045),(.035,.06),(.065,.027)],5,5)


def balconcino(s,wall):
    p,n=wall
    t=Z.cross(n)
    targa(s,(p+Z*.83,n),13,1.30,1.87)
    s.anelli([[p+t*a*.92+n*b*.65+Z*h for a,b in ((-1,0),(1,0),(1,1),(-1,1))]
              for h in (-.15,0)],12)
    for sign in (-1,1):
        foot=p+t*sign*.81
        s.tubo(foot-Z*.46,foot+n*.55-Z*.12,.07,12,4)
        s.tubo(foot+Z*.85,foot+n*.6+Z*.85,.025,0)
    a=p+n*.6-t*.81
    for h in (.09,.77,.85):
        s.tubo(a+Z*h,a+t*1.62+Z*h,.022,0)
    for i in range(5):
        foot=a+t*(i*.405)
        s.tubo(foot,foot+Z*.85,.021,0)
        if i<4:
            s.tubo(foot+Z*.12,foot+t*.405+Z*.75,.013,0,4)
            s.tubo(foot+Z*.75,foot+t*.405+Z*.12,.013,0,4)
    fioriera(s,p+n*.58+Z*.69,n)


def vicolo(nome,x,y,dx,dy,tile=None):
    s=Settore(nome)
    for lato in (-1,1):
        wall=parete(x,y,3.55,lato*dx,lato*dy)
        if wall:
            lanterna(s,wall)
            if tile is not None and lato==1:
                targa(s,parete(x,y,2.7,lato*dx,lato*dy) or wall,tile,1.05,.44)
        # Cerca parapetti reali in ferro, anche quando il balcone aggetta sulla strada.
        trovato=False
        for along in (-4,0,4):
            px,py=x-dy*along,y+dx*along
            ground=quota(px,py)
            direction=Vector((lato*dx,lato*dy,0)).normalized()
            for h in np.arange(4.5,7.8,.12):
                a=Vector((px,py,ground+h))
                hit=bvh["balcone"].ray_cast(a,direction,6)[0]
                if hit is not None:
                    fioriera(s,hit,-direction)
                    trovato=True
                    break
        if not trovato and lato==1:
            wall=parete(x-dy*1.9,y+dx*1.9,4.7,dx,dy)
            if wall:
                balconcino(s,wall)
    a=parete(x,y,7.4,dx,dy)
    b=parete(x-dy*1.7,y+dx*1.7,7.1,-dx,-dy)
    if a and b:
        last=a[0]
        for i in range(1,7):
            t=i/6
            q=a[0].lerp(b[0],t)-Z*(1.15*t*(1-t))
            s.tubo(last,q,.018,0,4)
            last=q
    s.salva()


def libero(x,y,r):
    return not any(pista.in_pista(np.array(x+r*math.cos(a)),np.array(y+r*math.sin(a)))
                   for a in np.arange(0,math.tau,math.pi/8)) and not pista.in_pista(np.array(x),np.array(y))


def ombrellone(s,p):
    s.profilo(p,[(0,.32),(.10,.30)],14)
    s.tubo(p,p+Z*2.9,.045,7)
    s.profilo(p,[(2.26,1.50),(2.38,1.52),(2.87,.22),(2.94,.04)],1)
    s.profilo(p,[(.71,.56),(.77,.57)],7)
    for a in (0,2.1,4.2):
        v=X*math.cos(a)+Y*math.sin(a)
        q=p+v*.80
        s.profilo(q,[(.02,.16),(.38,.12),(.43,.23)],15,5)
        s.tubo(q+v*.16+Z*.40,q+v*.23+Z*.76,.06,15)


def aperture():
    from scorcio_ferrarese import nella_foto
    # Usa i quattro spigoli dei vani della mappa per non cambiare ritmo o misura delle aperture.
    settori=[Settore("Infissi "+nome) for nome in ("Ferrarese","Vallisa","San Benedetto")]
    j,binary=leggi_glb(USCITA)
    tratti=[((-343,404),(-380,465)),((-394,470),(-400,372)),((-400,372),(-432,355)),
            ((-432,355),(-434,335))]
    for node in j["nodes"]:
        name=node["name"]
        if not name.startswith(("finestra_","portone_","serranda_")) or not any(
                suffix in name for suffix in ("_-5_4","_-5_5","_-6_4","_-6_5")):
            continue
        m=matrice(node)
        for prim in j["meshes"][node["mesh"]]["primitives"]:
            pos=leggi_accessor(j,binary,prim["attributes"]["POSITION"])@m[:3,:3].T+m[:3,3]
            pts=np.column_stack((pos[:,0],-pos[:,2],pos[:,1]))
            tri=leggi_accessor(j,binary,prim["indices"]).reshape(-1,3)
            lab=pezzi_staccati(pts,tri)
            for k in np.unique(lab):
                corners=pts[lab==k]
                center=corners.mean(0)
                if nella_foto(center[:2],center[2]):
                    continue
                # I vani del gomito sono già presenti nei tre rivestimenti fotografici.
                if (-408.9<center[0]<-393 and abs(center[1]-(363.57+(center[0]+409.19)*.0246))<1.1
                    or 371.45<center[1]<380.6 and center[2]<10 and
                    min(abs(center[0]-(-397.04+(center[1]-371.70)*.126)),
                        abs(center[0]-(-402.59+(center[1]-371.45)*.069)))<1):
                    continue
                if center[2]>17:
                    continue
                distances=[]
                for a,b in tratti:
                    v=np.subtract(b,a)
                    near=a+v*np.clip((center[:2]-a)@v/(v@v),0,1)
                    distances.append((np.linalg.norm(near-center[:2]),near))
                idx=min(range(4),key=lambda i:distances[i][0])
                distance,near=distances[idx]
                if distance>(25 if idx==0 else 8):
                    continue
                # Usa l'asse maggiore dell'apertura anche sui prospetti obliqui.
                _,vec=np.linalg.eigh(np.cov(corners[:,:2].T))
                tangent=Vector((*vec[:,-1],0))
                n=tangent.cross(Z)
                if n.x*(near[0]-center[0])+n.y*(near[1]-center[1])<0:
                    n=-n
                widths=corners[:,:2]@np.array(tangent[:2])
                depths=corners[:,:2]@np.array(n[:2])
                w=np.ptp(widths)
                h=np.ptp(corners[:,2])
                if not (.45<w<6.5 and .65<h<4.2 and np.ptp(depths)<.55):
                    continue
                p=tangent*((min(widths)+max(widths))*.5)+n*(max(depths)+.016)+Z*((min(corners[:,2])+max(corners[:,2]))*.5)
                tile=(18 if name.startswith("serranda") else 16 if name.startswith("portone")
                      else (13 if int(center[0])%3 else 17))
                targa(settori[min(idx,2)],(p-n*.095,n),tile,w*.99,h*.99)
    for settore in settori:
        settore.salva()


def piazza():
    s=Settore("01 Ferrarese - dissuasori in pietra")
    for x,y in [(-327,396),(-330,401),(-333,406),(-336,411),(-339,416),(-342,421),(-345,426)]:
        # Trova sul lato giardino il primo punto libero dal cordone di gara.
        for offset in range(0,19):
            px,py=x+offset*.85,y+offset*.53
            if libero(px,py,1):
                p=Vector((px,py,quota(px,py)))
                s.profilo(p,[(0,.23),(.08,.24),(.48,.16),(.58,.16),(.63,.09)],14)
                break
    s.salva()

piazza()
aperture()
vicolo("03 Vallisa - imbocco", -394,470,1,.05)
vicolo("04 Vallisa - archi e lumi", -401,441,1,-.08)
vicolo("05 Vallisa - balconi e targa", -399,396,1,0)
vicolo("06 Roberto il Guiscardo - lanterne", -427,363,.12,-1)
vicolo("07 San Benedetto - balconi e targa", -433,347,1,-.08,9)
from finiture_bari import rivesti
rivesti(USCITA,Settore,Path(sys.argv[-1]).with_name("Intonaci Bari.jpg"),parete)
from scorcio_vallisa import costruisci as costruisci_scorcio
costruisci_scorcio(Path(sys.argv[-1]).parent,quota,Settore)
from scorcio_ferrarese import costruisci as costruisci_ferrarese
costruisci_ferrarese(Path(sys.argv[-1]).parent,quota,libero,Settore)
from scorcio_texture import costruisci as costruisci_scorci
costruisci_scorci(Path(sys.argv[-1]).parent)

# In Blender la vista iniziale inquadra direttamente il quartiere.
for area in bpy.context.screen.areas:
    if area.type=="VIEW_3D":
        area.spaces.active.region_3d.view_location=(-385,411,4)
        area.spaces.active.region_3d.view_distance=148
        area.spaces.active.shading.color_type="TEXTURE"
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"map/Bari Vecchia - dettagli.blend"),compress=True)
bpy.ops.export_scene.gltf(filepath=str(MODEL),export_materials="EXPORT",export_cameras=False,export_lights=False)
