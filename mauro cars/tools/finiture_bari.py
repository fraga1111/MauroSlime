"""Finiture per i prospetti della pista. Colori, targhe e abrasioni provengono dai riferimenti in map/."""
import zlib

import numpy as np

LATO = 512
COLONNE = 4


def prepara_texture(cartella, uscita):
    from PIL import Image, ImageDraw, ImageFilter

    def campione(nome, quad, size):
        with Image.open(cartella / (nome + ".png")) as foto:
            return foto.convert("RGB").transform(size, Image.Transform.QUAD, quad, Image.Resampling.BICUBIC)

    # Porzioni di muro prive di aperture, misurate sugli screenshot originali.
    campioni = [
        ("7", (214,94,197,200,253,196,274,84)),      # ocra spento del cantonale
        ("3", (337,266,328,400,374,408,379,265)),    # intonaco rosato
        ("5", (42,267,36,380,151,391,155,309)),      # giallo consumato
        ("2", (521,28,522,70,565,72,564,33)),        # calce del Ferrarese
        ("2.1",(297,280,296,297,330,297,329,278)),   # grigio caldo del palazzo
        ("5", (558,275,558,356,606,356,606,274)),    # pietra a vista
        ("6", (1191,117,1208,184,1270,147,1252,78)), # tufo ambrato
        ("7", (43,749,32,866,126,846,141,733)),      # zoccolo calcareo
    ]
    palette = [(183,171,145),(202,182,174),(196,186,154),(228,228,225),
               (187,186,183),(176,175,166),(185,172,151),(158,161,165)]
    atlas = Image.new("RGB",(4*LATO,4*LATO))
    yy,xx=np.mgrid[0:LATO,0:LATO]
    for k,(nome,quad) in enumerate(campioni):
        rng=np.random.default_rng(430+k)
        def rumore(w,h):
            small=Image.fromarray(rng.integers(0,256,(h,w),dtype=np.uint8))
            return (np.asarray(small.resize((LATO,LATO),Image.Resampling.BICUBIC),float)-128)/65
        largo=rumore(6,7)
        medio=rumore(27,30)
        fino=rumore(110,95)
        pori=rng.normal(0,2.4,(LATO,LATO))
        foto=np.asarray(campione(nome,quad,(LATO,LATO)),float)
        grana=foto.mean(2)
        grana=np.clip(grana-np.median(grana),-24,24)
        quota=1-yy/LATO
        # I ristagni schiariscono il calcare e scuriscono l'intonaco a quota marciapiede.
        umido=np.maximum(0,(.24-quota+.052*largo)/.24)
        scolo=np.maximum(0,rumore(85,3)-.45)*np.exp(-quota*5)
        tono=largo*4.8+medio*2.9+fino*1.6+pori+grana*.38-umido*19-scolo*5
        col=np.array(palette[k])+tono[:,:,None]
        # Fughe sfalsate, con conci in parte visibili sotto la pittura sfogliata.
        blocchi=Image.new("L",(LATO,LATO),138)
        d=ImageDraw.Draw(blocchi)
        altezza=24 if k!=7 else 85
        for row,y in enumerate(range(-1,LATO,altezza)):
            sx=-int(rng.integers(10,65))
            while sx<LATO:
                dx=sx+int(rng.integers(altezza*1.5,altezza*3.1))
                d.rectangle((sx+1,y+1,dx-1,y+altezza-1),fill=int(rng.integers(103,134)))
                d.line((sx+1,y+2,dx-2,y+2),fill=140)
                sx=dx
        pietra=(np.array(blocchi,dtype=float)-118)+medio*4+pori
        abrasione=largo*.42+medio*.27+fino*.16+umido*.75
        sfoglio=np.clip((abrasione-.65)*2,0,1)
        if k>=5:
            col+=pietra[:,:,None]*.82
        else:
            fondo=np.array([170,162,143])+(pietra+tono*.65)[:,:,None]
            col=col*(1-sfoglio[:,:,None])+fondo*sfoglio[:,:,None]
        tile=Image.fromarray(np.uint8(np.clip(col,0,255)))
        if k<5:
            draw=ImageDraw.Draw(tile)
            for i in range(3):
                x=int(rng.integers(20,480)); y=int(rng.integers(20,420))
                for step in range(int(rng.integers(4,12))):
                    b=(x+int(rng.integers(-4,5)),y+int(rng.integers(2,7)))
                    draw.line((x,y,*b),fill=tuple(max(0,c-30) for c in tile.getpixel((x,y))))
                    x,y=b
                    if not (4<x<507 and 4<y<507):break
        atlas.paste(tile,(k%4*LATO,k//4*LATO))

    # Rettifica prospettica dei dettagli leggibili, senza etichette della vista stradale.
    dettagli=[
        ("5",(46,96,34,182,201,263,219,174)),       # targa lapidea Strada Vallisa
        ("5",(4,414,3,601,222,552,233,381)),        # tag giallo e margine dell'intonaco
        ("5",(1100,366,1123,442,1195,421,1178,349)),# cartelli sovrapposti sul cantonale
        ("7",(119,605,104,642,143,661,157,621)),    # avviso incollato storto
        ("2",(889,260,890,285,972,285,971,260)),    # insegna Tabacchi
        ("3",(412,585,411,651,439,648,440,582)),    # locandina incorniciata
        ("5",(955,520,960,575,997,575,993,520)),    # piccolo sportello
        ("7",(85,677,79,700,118,698,124,676)),      # cartiglio chiaro sullo spigolo
    ]
    for k,(nome,quad) in enumerate(dettagli,8):
        tile=campione(nome,quad,(LATO,LATO))
        if k==9:
            # Isola la vernice gialla: fra le pennellate deve vedersi l'intonaco del gioco.
            rgb=np.asarray(tile,dtype=float)
            giallo=np.minimum(rgb[:,:,0],rgb[:,:,1])-rgb[:,:,2]
            mask=Image.fromarray(np.uint8(np.clip((giallo-20)*13,0,255)))
            tile_rgba=tile.copy()
            tile_rgba.putalpha(mask.filter(ImageFilter.MedianFilter(3)))
            tile_rgba.resize((256,256),Image.Resampling.LANCZOS).save(uscita.with_name("Vernice Vallisa.png"))
        atlas.paste(tile,(k%4*LATO,k//4*LATO))
    atlas.save(uscita,"JPEG",quality=86,optimize=True)


def rivesti(mappa, settore, atlas_path, radice):
    from scorcio_ferrarese import nella_foto
    import bpy
    from mathutils import Vector
    from ritaglia_mappa import leggi_glb,leggi_accessor,matrice

    mat=bpy.data.materials.new("Bari | calce, tufo e intonaci vissuti")
    mat.use_nodes=True
    img=bpy.data.images.load(str(atlas_path))
    img.pack()
    tree=mat.node_tree
    tex=tree.nodes.new("ShaderNodeTexImage")
    tex.image=img
    bs=tree.nodes["Principled BSDF"]
    bs.inputs["Roughness"].default_value=.94
    tree.links.new(tex.outputs["Color"],bs.inputs["Base Color"])

    tratti=[
        ((-340,402),(-380,465),34),((-380,465),(-394,470),12),
        ((-394,470),(-401,441),10),((-401,441),(-399,372),10),
        ((-399,372),(-431,358),10),((-431,358),(-434,336),10)]
    j,binario=leggi_glb(mappa)
    pezzi=[([],[],[]) for _ in tratti]
    def visita(index,padre):
        node=j["nodes"][index]
        nome=node.get("name","")
        m=padre@matrice(node)
        for child in node.get("children",[]):
            visita(child,m)
        if "mesh" not in node or not nome.startswith(("facciata","zoccolo")):return
        for prim in j["meshes"][node["mesh"]]["primitives"]:
            pos=leggi_accessor(j,binario,prim["attributes"]["POSITION"])@m[:3,:3].T+m[:3,3]
            pos=np.column_stack((pos[:,0],-pos[:,2],pos[:,1]))
            ix=leggi_accessor(j,binario,prim["indices"]).reshape(-1,3)
            tris=pos[ix]
            ctr=(tris.min(axis=1)+tris.max(axis=1))*.5
            ok=(abs(ctr[:,0]+386)<73)&(abs(ctr[:,1]-403)<88)
            for tri,c in zip(tris[ok],ctr[ok]):
                if nella_foto(c[:2],c[2]):
                    continue
                norm=np.cross(tri[1]-tri[0],tri[2]-tri[0])
                lung=np.linalg.norm(norm)
                if lung<.035 or abs(norm[2])>.12*lung:continue
                norm/=lung
                dist=[]
                for a,b,r in tratti:
                    d=np.subtract(b,a)
                    near=a+np.clip((c[:2]-a)@d/(d@d),0,1)*d
                    dist.append((np.linalg.norm(near-c[:2]),near,r))
                idx=min(range(len(dist)),key=lambda i:dist[i][0])
                delta,near,r=dist[idx]
                if delta>r or delta<.3:continue
                if norm[:2]@(near-c[:2])<0:norm=-norm
                axis=np.array([-norm[1],norm[0]])
                p=tri[:,:2]@axis
                h=np.ptp(tri[:,2])
                if h<.22 or np.ptp(p)<.12:continue
                # Le due metà dello stesso prospetto condividono la proiezione anche sui palazzi allargati.
                seed=zlib.crc32(nome.encode())
                if nome.startswith("zoccolo"): tile=7
                elif idx==0: tile=3 if c[0]<near[0] else (3,4)[seed%2]
                elif idx==2: tile=(1,2,6,0)[seed%4]
                elif idx==3: tile=(0,2,5,1)[seed%4]
                else: tile=(2,0,1)[seed%3] if near[0]>c[0] else (5,6)[seed%2]
                verts,faces,uvs=pezzi[idx]
                # Misure in metri: niente conci o colature stirati sui muri lunghi.
                width,height=(3.6,2.1) if tile==7 else (7.2,8.5)
                st=np.column_stack((p/width+(seed%13)*.11,tri[:,2]/height))
                polygon=np.column_stack((tri+norm*.014,st))
                for a in range(int(np.floor(min(st[:,0]))),int(np.floor(max(st[:,0])))+1):
                    for b in range(int(np.floor(min(st[:,1]))),int(np.floor(max(st[:,1])))+1):
                        clipped=polygon
                        for dim,lim,sign in ((3,a,1),(3,a+1,-1),(4,b,1),(4,b+1,-1)):
                            if len(clipped)<3:break
                            result=[]
                            prev=clipped[-1]
                            for curr in clipped:
                                d0=(prev[dim]-lim)*sign
                                d1=(curr[dim]-lim)*sign
                                if (d0>0)!=(d1>0):
                                    result.append(prev+(curr-prev)*(d0/(d0-d1)))
                                if d1>0:result.append(curr)
                                prev=curr
                            clipped=result
                        if len(clipped)<3:continue
                        clipped=np.asarray(clipped)
                        u=clipped[:,3]-a
                        v=clipped[:,4]-b
                        if a%2:u=1-u
                        if b%2:v=1-v
                        faces.append(tuple(range(len(verts),len(verts)+len(clipped))))
                        verts.extend(clipped[:,:3])
                        uvs.extend(zip((tile%4+.004+.992*u)/4,(3-tile//4+.004+.992*v)/4))
    for root in j["scenes"][j.get("scene",0)]["nodes"]:visita(root,np.eye(4))
    for idx,(verts,faces,uvs) in enumerate(pezzi):
        if not faces:continue
        nome="Finiture %02d - prospetti"%(idx+1)
        mesh=bpy.data.meshes.new(nome)
        mesh.from_pydata(verts,[],faces)
        layer=mesh.uv_layers.new(name="Prospetto")
        for loop,uv in zip(layer.data,uvs):loop.uv=uv
        obj=bpy.data.objects.new(nome,mesh)
        bpy.context.collection.objects.link(obj)
        mesh.materials.append(mat)
        print(nome,len(faces),"facce")

    # Il fregio e il tag si leggono a dimensione reale. Le decalcomanie sono indipendenti dagli infissi.
    placche=settore("Bari Vecchia - segni sui muri")
    punti=[(-399,395.5,-1,0,2.7,.76,.36,8),(-399,395.1,-1,0,1.31,1.16,.63,9),
           (-399,393.6,1,0,1.78,.44,.28,10),(-433,347,-1,0,1.56,.24,.22,11),
           (-394,469,1,.05,1.66,.35,.55,13),
           (-427,364,.12,-1,.86,.27,.39,14),(-433,345,-1,0,1.08,.32,.18,15)]
    for x,y,dx,dy,h,w,altezza,tile in punti:
        wall=radice(x,y,h,dx,dy)
        if not wall:continue
        p,n=wall
        u=Vector((0,0,1)).cross(n)*w*.5
        z=Vector((0,0,altezza*.5))
        p+=n*.115
        placche.faccia([p-u-z,p+u-z,p+u+z,p-u+z],tile)
    placche.salva()
    obj=bpy.data.objects[placche.nome]
    mesh=obj.data
    mesh.materials[0]=mat
    vernice=mat.copy()
    vernice.name="Traccia di vernice gialla"
    nodes=vernice.node_tree.nodes
    pigmento=nodes.get(tex.name)
    pigmento.image=bpy.data.images.load(str(atlas_path.with_name("Vernice Vallisa.png")))
    pigmento.image.pack()
    vernice.node_tree.links.new(pigmento.outputs["Alpha"],nodes["Principled BSDF"].inputs["Alpha"])
    mesh.materials.append(vernice)
    for face,tile in zip(mesh.polygons,placche.tiles):
        if tile==9:face.material_index=1
        for loop,(u,v) in zip(face.loop_indices,((0,0),(1,0),(1,1),(0,1))):
            mesh.uv_layers.active.data[loop].uv=(u,v) if tile==9 else ((tile%4+.004+.992*u)/4,(3-tile//4+.004+.992*v)/4)
