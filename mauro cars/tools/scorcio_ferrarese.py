"""Piazza del Ferrarese dalla foto 2: pareti, absidi, dehors e basolato in coordinate della pista."""
import math
import numpy as np

CAM = np.array((-348.32,430.90,2.29))
YAW, PITCH = np.radians((266.28,-1.55))
AVANTI = np.array((math.sin(YAW),math.cos(YAW)))
DESTRA = np.array((AVANTI[1],-AVANTI[0]))
FOCALE = 322.5/math.tan(math.radians(54.5/2))
INIZIO = np.array((-372.66,411.56))
ASSE = np.array((-2.72,41.90))/math.hypot(2.72,41.90)
NORMALE = np.array((ASSE[1],-ASSE[0]))
ABSIDI = [(-374.35,395.52),(-373.90,395.84),(-373.55,396.45),(-373.39,397.24),
          (-373.57,398.05),(-373.93,398.61),(-374.43,399.04),(-373.78,399.57),
          (-373.30,400.34),(-373.06,401.27),(-373.14,402.34),(-373.47,403.25),
          (-374.05,403.79),(-374.72,404.11),(-374.34,404.59),(-373.93,405.37),
          (-373.78,406.33),(-374.03,407.25),(-374.47,407.83),(-374.97,408.21)]


def coordinate(xy):
    d=np.asarray(xy)-INIZIO
    return d@ASSE,d@NORMALE


def nella_foto(xy,h):
    s,d=coordinate(xy)
    return ((-.6<s<42.6 and -9.5<d<1.6 and h<18)
            or (-16.7<s<-.5 and -8.0<d<1.6 and h<15))


def prepara(mappa,tmp):
    from PIL import Image,ImageDraw,ImageFilter
    with Image.open(mappa/"2.png") as im:
        src=im.convert("RGB")
    fac=src.crop((0,0,1553,360))
    def riporta(box,dest,misura=None):
        patch=src.crop(box)
        if misura:patch=patch.resize(misura,Image.Resampling.BICUBIC)
        mask=Image.new("L",patch.size)
        ImageDraw.Draw(mask).rectangle((1,1,patch.width-2,patch.height-2),fill=255)
        fac.paste(patch,dest,mask.filter(ImageFilter.GaussianBlur(1.3)))
    # Rimuove i due segnaposto della vista stradale. Mantiene insegna, inferriata e stipiti.
    riporta((383,266,405,294),(412,257),(40,32))
    riporta((539,299,592,323),(539,281),(53,18))
    riporta((779,259,845,282),(535,258),(62,25))
    # Dietro le strutture mobili continua la serranda o l'interno del locale attiguo.
    riporta((540,296,589,347),(662,277),(60,75))
    riporta((781,284,837,342),(783,279),(67,75))
    riporta((729,273,758,339),(625,277),(37,77))
    riporta((880,218,1010,251),(1009,252),(345,41))
    riporta((912,315,983,355),(1009,293),(154,63))
    riporta((915,315,979,355),(1163,293),(192,63))
    # Una campata del dehors visto di scorcio in 2.2, ripulita dai tavolini davanti.
    with Image.open(mappa/"2.2.png") as alt:
        infisso=alt.convert("RGB").crop((461,545,487,565))
        fac.paste(infisso.resize((64,45),Image.Resampling.BICUBIC),(1252,310))
    # Chiude la parte bassa dietro la persona e i pannelli in vetro.
    riporta((731,335,779,355),(616,336),(51,19))
    fac.save(tmp/"Ferrarese fronti.jpg",quality=95,subsampling=0,optimize=True)
    # Telo e bordo selezionati su una sola falda libera: le persone restano fuori dal modello.
    src.crop((1198,280,1235,295)).resize((96,64),Image.Resampling.BICUBIC).save(tmp/"Ferrarese tela.jpg",quality=87)
    # Il campione in primo piano dà grana e colore alle singole lastre del modulo ripetibile.
    stone=np.asarray(src.crop((991,540,1053,581)).resize((110,66),Image.Resampling.BICUBIC),float)
    stone=np.clip(stone-np.median(stone,axis=(0,1)), -15,15)
    rng=np.random.default_rng(202)
    w,h=768,512
    canvas=Image.new("RGB",(w,h),(104,104,101))
    pattern=[(125,130,110,150,131,122),(115,142,124,145,112,130),
             (147,110,120,128,134,129)]
    for row in range(8):
        widths=pattern[row%3]
        offset=(row%2)*61
        x=-offset
        for width in widths+widths[:1]:
            noise=np.asarray(Image.fromarray(np.uint8(stone+128)).resize((width-2,62),Image.Resampling.BICUBIC),float)-128
            base=np.array((156,153,146))+rng.uniform(-8,8)
            tile=Image.fromarray(np.uint8(np.clip(base+noise+rng.normal(0,2,noise.shape[:2])[:,:,None],0,255)))
            canvas.paste(tile,(x+1,row*64+1))
            x+=width
    canvas.save(tmp/"Ferrarese basolato.jpg",quality=90,optimize=True)


def proietta(p):
    d=np.asarray(p)-CAM
    avanti=d[:2]@AVANTI
    depth=avanti*math.cos(PITCH)+d[2]*math.sin(PITCH)
    up=d[2]*math.cos(PITCH)-avanti*math.sin(PITCH)
    return np.array((776.5+FOCALE*d[:2]@DESTRA/depth,322.5-FOCALE*up/depth))


def sul_piano(uv,a,b):
    u,v=uv
    vert=(322.5-v)/FOCALE
    ray=np.r_[DESTRA*((u-776.5)/FOCALE)+AVANTI*(math.cos(PITCH)-vert*math.sin(PITCH)),
              math.sin(PITCH)+vert*math.cos(PITCH)]
    t=np.linalg.solve(np.column_stack((ray[:2],np.subtract(a,b))),np.subtract(a,CAM[:2]))[0]
    return CAM+ray*t


def costruisci(tmp,quota,libero,settore):
    from mathutils import Vector
    from scorcio_vallisa import fotografico
    verts,faces,uvs=[],[],[]
    def quad(corners,pixels=None):
        pts=np.asarray(corners)
        # Coordinate proiettate per ogni vertice: evita la diagonale visibile sui muri obliqui.
        nx=max(1,math.ceil(np.linalg.norm(pts[1]-pts[0])/2.0))
        ny=max(1,math.ceil(np.linalg.norm(pts[3]-pts[0])/2.0))
        base=len(verts)
        for y in np.linspace(0,1,ny+1):
            for x in np.linspace(0,1,nx+1):
                verts.append((1-y)*((1-x)*pts[0]+x*pts[1])+y*((1-x)*pts[3]+x*pts[2]))
        for y in range(ny):
            for x in range(nx):
                i=base+y*(nx+1)+x
                face=(i,i+1,i+nx+2,i+nx+1)
                faces.append(face)
                for k,dx,dy in zip(face,(0,1,1,0),(0,0,1,1)):
                    if pixels is None:
                        u,v=proietta(verts[k])
                    else:
                        px,py=(x+dx)/nx,(y+dy)/ny
                        a,b,c,d=np.asarray(pixels)
                        u,v=(1-py)*((1-px)*a+px*b)+py*((1-px)*d+px*c)
                    uvs.append((np.clip(u,1,1551)/1553,1-np.clip(v,1,358)/360))
    def facciata(piano,pixel):
        p=np.array([sul_piano(uv,*piano) for uv in pixel])
        quad(p)
        return p
    # Il fronte delle botteghe segue tutti i 42 m del fabbricato OSM.
    esterno=INIZIO+NORMALE*.17
    xy=[esterno,esterno+ASSE*41.99]
    front=[np.r_[xy[0],.13],np.r_[xy[1],.13],np.r_[xy[1],6.55],np.r_[xy[0],6.72]]
    quad(front,[(342,353),(1361,355),(1361,203),(342,191)])
    # Le tre case sono arretrate rispetto al commercio, ognuna sul proprio prospetto.
    case=[
        (((-379.94,411.26),(-382.16,428.61)),[(434,195),(774,199),(774,26),(434,0)]),
        (((-380.93,431.24),(-379.86,441.6)),[(817,202),(1015,203),(1015,71),(817,80)]),
        (((-379.35,441.4),(-377.10,454.12)),[(1013,201),(1324,203),(1324,48),(1013,68)])]
    s=settore("Ferrarese rilievi della terrazza")
    z=Vector((0,0,1))
    for piano,pixel in case:
        p=facciata(piano,pixel)
        # Risvolti e coronamento in calce (visibili anche dalla seconda angolazione).
        bordo=-np.r_[NORMALE,0]*.85
        for i,k in ((0,3),(3,2),(2,1)):
            s.faccia([Vector(p[i]),Vector(p[k]),Vector(p[k]+bordo),Vector(p[i]+bordo)],1)
    # Il piccolo prospetto sul lato destro della piazza continua sul suo vero muro obliquo.
    fondo=((-397.25,469.14),(-396.55,484.04))
    quad([sul_piano(uv,*fondo) for uv in [(1359,337),(1570,336),(1570,111),(1359,119)]],
         [(1362,295),(1551,282),(1551,165),(1362,181)])
    # Le absidi seguono la curvatura della pianta reale. Le conche sono facce inclinate.
    for i,(start,end) in enumerate(((0,6),(6,13),(13,19))):
        outline=np.array(ABSIDI[start:end+1])+NORMALE*.18
        mid=(outline[0]+outline[-1])/2
        eave=(5.9,7.35,5.95)[i]
        apex=np.r_[mid, eave+(1.08,1.42,1.03)[i]]
        for a,b in zip(outline,outline[1:]):
            quad([np.r_[a,.08],np.r_[b,.08],np.r_[b,eave],np.r_[a,eave]])
            tri=[np.r_[a,eave],np.r_[b,eave],apex]
            faces.append(tuple(range(len(verts),len(verts)+3)))
            verts.extend(tri)
            for pt in tri:
                u,v=proietta(pt)
                uvs.append((np.clip(u,1,1551)/1553,1-np.clip(v,1,358)/360))
    # Testata e fianco della navata, su un piano dietro le tre calotte.
    piano=((-375.04,394),(-375.58,408.65))
    for l,r,lt,rt in ((0,49,38,43),(49,121,96,55),(121,204,55,98),(204,307,98,137)):
        facciata(piano,[(l,343),(r,343),(r,rt),(l,lt)])
    facciata(((-375.68,408.63),(-379.25,408.1)),[(301,345),(347,346),(347,144),(301,133)])
    fotografico("Ferrarese prospetti",tmp/"Ferrarese fronti.jpg",verts,faces,uvs)

    # Balconi, ringhierine, piante pensili e pergole ancorati alle rispettive aperture.
    for u,v,w in [(489,88,42),(603,98,44),(683,101,44),(864,183,54),(970,182,57),(1161,163,50)]:
        piano=case[0 if u<776 else 1 if u<1013 else 2][0]
        left=Vector(sul_piano((u-w/2,v),*piano))
        right=Vector(sul_piano((u+w/2,v),*piano))
        outward=Vector((*NORMALE,0))*.32
        s.anelli([[left+z*h,right+z*h,right+outward+z*h,left+outward+z*h] for h in (-.075,0)],12)
        s.tubo(left+outward+z*.73,right+outward+z*.73,.016,0)
        for t in (0,.25,.5,.75,1):
            q=left.lerp(right,t)+outward
            s.tubo(q,q+z*.73,.014,0,4)
    piedi=[]
    for u in (640,716,812,902):
        foot=Vector(sul_piano((u,353),*xy))+Vector((*NORMALE,0))*1.15
        foot.z=quota(foot.x,foot.y)
        s.tubo(foot,foot+z*3.86,.035,0)
        s.tubo(foot+z*3.86,foot+z*4.12-Vector((*NORMALE,0))*1.15,.027,0)
        piedi.append(foot)
    for left,right in ((piedi[0],piedi[1]),(piedi[2],piedi[3])):
        for h in (.18,1.04,3.86):
            s.tubo(left+z*h,right+z*h,.036,0)
        mid=left.lerp(right,.5)
        s.tubo(mid+z*.18,mid+z*1.04,.02,0)
    s.salva()

    # Tre grandi ombrelloni in tela, separati dal fondo del negozio e dal muro.
    tela_v,tela_f,tela_uv=[],[],[]
    mobili=settore("Ferrarese dehors e sedute")
    for along in (28.4,33.8,39.2):
        sp=1.88
        q=INIZIO+ASSE*along+NORMALE*sp
        origin=Vector((*q,quota(*q)))
        # L'estremità del dehors confina con la pista. Sostegno a sbalzo per lasciare libero il passaggio.
        n3=Vector((*NORMALE,0))
        mobili.tubo(origin-n3*1.83+z*3.03,origin+z*3.67,.045,0)
        mobili.tubo(origin-n3*1.83+z*3.65,origin+z*3.67,.032,0)
        def tela(poly,uv):
            tela_f.append(tuple(range(len(tela_v),len(tela_v)+len(poly))))
            tela_v.extend(poly);tela_uv.extend(uv)
        ring=[origin+Vector((*(ASSE*math.cos(k*math.pi/4)*2.85+NORMALE*math.sin(k*math.pi/4)*1.75),2.88)) for k in range(8)]
        for k,r in enumerate(ring):
            prox=ring[(k+1)%8]
            tela([origin+z*3.67,r,prox],[(.5,1),(0,0),(1,0)])
            tela([r,prox,prox-z*.13,r-z*.13],[(0,1),(1,1),(1,0),(0,0)])
        for off in (-.97,.97):
            table=origin+Vector((*ASSE,0))*off-n3*1.1
            if not libero(table.x,table.y,.76):
                continue
            mobili.tubo(table,table+z*.74,.055,0)
            mobili.profilo(table,[(.72,.44),(.78,.44)],7)
            for d in (-.58,.58):
                sed=table+Vector((*NORMALE,0))*d
                mobili.profilo(sed,[(.04,.12),(.39,.14),(.43,.21)],0,5)
                mobili.tubo(sed+z*.42,sed+z*.78+Vector((*NORMALE,0))*.12,.07,7,5)
    if tela_f:
        fotografico("Ferrarese ombrelloni",tmp/"Ferrarese tela.jpg",tela_v,tela_f,tela_uv)
        mobili.salva()
    print("Ombrelloni fotografici al Ferrarese:",len(tela_f)//16)

    # Tombini a raso nelle posizioni ricavate dalla foto sul piano della piazza.
    ghisa=settore("Ferrarese chiusini")
    for u,v,r in ((303,444,.27),(745,444,.30),(1132,436,.28),(205,405,.27)):
        d=(322.5-v)/FOCALE
        ray=np.r_[DESTRA*((u-776.5)/FOCALE)+AVANTI*(math.cos(PITCH)-d*math.sin(PITCH)),
                  math.sin(PITCH)+d*math.cos(PITCH)]
        h=.3
        for _ in range(3):
            q=CAM+(h-CAM[2])/ray[2]*ray
            h=quota(*q[:2])
        center=Vector((*q[:2],h+.031))
        ghisa.profilo(center,[(0,r),(.008,r)],0,16)
        for t in (-.35,0,.35):
            a=center+Vector((*ASSE,0))*r*t+z*.01
            ghisa.tubo(a-Vector((*NORMALE,0))*r*.75,a+Vector((*NORMALE,0))*r*.75,.007,13,4)
    ghisa.salva()
    # La quota di ogni vertice viene misurata sul suolo della mappa da gara.
    vv,ff,uv=[],[],[]
    for depth in np.linspace(.2,35.6,25):
        for along in np.linspace(-14,50,45):
            q=INIZIO+ASSE*along+NORMALE*depth
            vv.append((*q,quota(*q)+.024))
    for i in range(24):
        for j in range(44):
            k=i*45+j
            face=(k,k+1,k+46,k+45)
            ff.append(face)
            for n in face:
                along,depth=coordinate(vv[n][:2])
                uv.append(((along*.94+depth*.342)/4.7,(depth*.94-along*.342)/2.4))
    fotografico("Ferrarese basolato",tmp/"Ferrarese basolato.jpg",vv,ff,uv)
