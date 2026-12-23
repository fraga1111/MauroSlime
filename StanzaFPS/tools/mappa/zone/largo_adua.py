# IMPOSTAZIONI DELLA ZONA "largo_adua" (Bari, lungomare Araldo di Crollalanza).
# Qui ci sono i numeri che si cambiano spesso: per "meno macchine", "palme più fitte"... si tocca SOLO questo file.
# Coordinate in metri locali: x = est, y = nord, origine = punto scelto in tools/mappa_osm.py.
# Per trovare le coordinate di una via, un locale o un palazzo:  python tools/mappa_cerca.py Abbrescia
# La LUCE del gioco (giorno/sera) NON è qui: è in StanzaFPS/mappe/largo_adua/atmosfera.json (niente Blender).

# AREA GIOCABILE: poligono (x, y) = la linea gialla disegnata dall'utente sulla mappa (24/11/2026):
# Bari Vecchia e Piazza del Ferrarese a nord, Corso Cavour a ovest, Via Cognetti e Via Imbriani a sud,
# rotonda di Piazza Diaz a est, il porticciolo e il Molo San Nicola in mare. Muri invisibili sui lati.
# I dati (osm.json) devono coprirla tutta più ~150 m intorno: BOX in tools/mappa_osm.py.
# 25/11/2026: allargata a BARI VECCHIA (Castello Svevo, Cattedrale, San Nicola, Piazza Mercantile, Fortino).
BORDO = [(-355, -20), (-355, 296), (-566, 278), (-528, -232), (-546, -233), (-584, 280), (-586, 300), (-560, 335), (-760, 370), (-905, 430), (-905, 600), (-770, 645),
         (-720, 805), (-430, 815), (-395, 770), (-345, 690), (-295, 640), (-195, 555), (-225, 465), (-200, 430),
         (-150, 420), (-95, 425), (-40, 420), (-5, 390), (-5, 340), (-40, 300), (-95, 250), (-110, 200),
         (-90, 160), (0, 95), (100, 45), (170, 22), (240, 12), (280, -20), (275, -70), (200, -95),
         (160, -118), (-105, -112), (-105, -20)]
PIAZZA = (10, 30)                  # centro di Largo Adua: qui si aggiungono alberi, siepi, palme
MARGINE_DETTAGLI = 30              # finestre, auto... solo dentro l'area giocabile o a meno di N metri (oltre non si vede)

# ------------------------------------------------------------------ lungomare
LUNGOMARE = {
    "nome_strada": "Lungomare Araldo",   # la retta della costa si calcola da questa strada di OSM (nome che comincia così)
    "tratto": ((-75, 135), (150, -20)),  # tratto DRITTO con passeggiata, ringhiera e ciclabile (Molo S. Nicola -> Piazza Diaz)
    "riva": 17.0,                  # metri dal centro della strada al muretto sul mare
    "ciclabile": 23.2,             # metri dalla riva della corsia rossa (foto 11)
    "passo_pilastri": 10,          # un pilastrino di pietra ogni N metri
    "lampione_ogni": 2,            # lampione classico ogni N pilastrini
}
PALME = {"distanza_riva": 27.5, "raggio": 45, "passo": 12}   # file di palme davanti alla piazza (foto 01, 10)

# ------------------------------------------------------------------ giardini e auto
GIARDINO_MIN_AREA = 1000           # verde più grande di così = piazza lastricata con aiuole (foto 05, 06)
AIUOLE_PASSO = 15                  # griglia delle aiuole inventate nei giardini lastricati
AUTO_PROB = 0.8                    # probabilità che un posto lungo la strada abbia un'auto (0 = nessuna auto)
AUTO_PASSO = 5.0                   # metri tra un'auto e la successiva
AUTO_TENUTE = 0.1                  # 26/11/2026: delle auto se ne tiene 1 su 10 (all'utente non interessano)

# ------------------------------------------------------------------ palazzi rifatti dalle foto
# un file per palazzo in tools/mappa/speciali/ (copia angolo_piccolo_bar_josa.py per farne uno nuovo)
SPECIALI = ["angolo_piccolo_bar_josa", "liberty_cognetti_largo_adua", "teatro_margherita", "molo_san_nicola", "sala_murat", "palazzo_colonna", "petruzzelli", "banca_italia", "camera_commercio",
            "palazzo_motta", "liberty_piccinni", "circolo_barion", "kursaal_santalucia", "palazzo_moresco",
            "piazza_mercantile", "fortino_muraglia", "cattedrale_san_sabino", "basilica_san_nicola", "castello_svevo",
            "palazzo_mincuzzi", "san_ferdinando", "spazio_murat", "chiringuito"]

# RITOCCHI dei palazzi OSM dalle foto dell'utente (mappe/dettagli/<N>/: planimetria con le frecce + foto numerate).
# Ogni voce vale per i palazzi che contengono uno dei "punti" (x est, y nord in metri: tools/mappa_cerca.py).
#   colore = tinta della facciata (moltiplica la texture del tufo)   h = altezza in metri
#   mat = materiale al posto della facciata (es. "legno")            salta = non farlo: lo rifà un modulo in speciali/
#   persiane = colore delle persiane                                 vetro = (z0, z1) fascia di vetrate tutto intorno
#   moderno = palazzo del dopoguerra (finestre larghe, tapparelle)   coppi = tetto a padiglione di coppi
PALAZZI_RITOCCHI = [
    {"nota": "Palazzo della Banca d'Italia (P19, Google Earth 3D): speciali/banca_italia.py", "salta": True,
     "punti": [(-268.2, 91.3)]},
    {"nota": "Camera di Commercio (P112, Google Earth 3D): speciali/camera_commercio.py", "salta": True,
     "punti": [(-273.8, 164.0)]},
    {"nota": "Teatro Petruzzelli (dettagli/4 + Google Earth 3D): speciali/petruzzelli.py", "salta": True,
     "punti": [(-254.6, 17.0)]},
    {"nota": "Teatro Margherita (dettagli/1, foto 1 2 4): speciali/teatro_margherita.py", "salta": True,
     "punti": [(-280.9, 322.3), (-276.9, 314.9), (-278.4, 337.8), (-280.0, 355.3)]},
    {"nota": "pergolato del pesce 'N Ddèrr'a La Lanze (dettagli/1, foto 1): speciali/molo_san_nicola.py",
     "salta": True, "punti": [(-192.1, 250.7)]},
    {"nota": "El Chiringuito e chioschi sul molo (dettagli/1, foto 4): baracche di legno basse",
     "h": 3.2, "mat": "legno", "punti": [(-157.2, 282.4), (-155.4, 284.1)]},
    {"nota": "El Chiringuito, chiosco-bar in testa al pergolato (dettagli/1 foto 4 + Google Earth 3D): speciali/chiringuito.py",
     "salta": True, "punti": [(-164.3, 275.8)]},
    {"nota": "palazzo crema all'angolo Piazza Eroi del Mare / lungomare (dettagli/1, foto 3)",
     "colore": (0.98, 0.96, 0.90), "persiane": (0.36, 0.42, 0.40), "punti": [(-128.2, 105.4)]},
    {"nota": "Palazzo Colonna, Largo Adua / Piazza Diaz (dettagli/3, foto 1 2 4): speciali/palazzo_colonna.py",
     "salta": True, "punti": [(64.0, -10.0)]},
    {"nota": "casetta gialla col murale del pesce, Piazza Diaz (dettagli/3, foto 2)",
     "colore": (1.0, 0.86, 0.50), "h": 7.5, "punti": [(94.9, -73.6)]},
    {"nota": "Istituto Vivante, Piazza Diaz (dettagli/3, foto 2): rosa chiaro",
     "colore": (0.96, 0.84, 0.84), "punti": [(52.6, -69.4)]},
    {"nota": "Sala Murat, ex Mercato del Pesce (dettagli/2, foto 2): speciali/sala_murat.py", "salta": True,
     "punti": [(-333.4, 347.0)]},
    {"nota": "P71, Spazio Murat: edificio basso con le arcate e il giardino pensile col muretto (Google Earth 3D): speciali/spazio_murat.py",
     "salta": True, "punti": [(-376.2, 339.4)]},
    {"nota": "P131, casotto basso nei Giardini della Muraglia (Google Earth 3D): non una torre",
     "h": 3.0, "colore": (0.86, 0.83, 0.76), "punti": [(-329.4, 423.7)]},
    {"nota": "P35, ex Palazzo della Motta (Google Earth 3D): speciali/palazzo_motta.py", "salta": True,
     "punti": [(-396.0, 279.0)]},
    {"nota": "P121 P127 P139, circolo in punta al Molo San Nicola + capannone (Google Earth 3D): speciali/circolo_barion.py",
     "salta": True, "punti": [(-72.2, 337.2), (-75.0, 361.3), (-76.1, 369.3), (-49.6, 335.8), (-54.3, 348.6), (-109.3, 319.9)]},
    {"nota": "P145, palazzo Liberty Cavour / Piccinni (Google Earth 3D): speciali/liberty_piccinni.py", "salta": True,
     "punti": [(-370.4, 211.8)]},
    {"nota": "P37, palazzo bianco del dopoguerra all'angolo Cavour / Piccinni (Google Earth 3D): 8 piani",
     "colore": (1.15, 1.13, 1.12), "h": 27.0, "moderno": True, "punti": [(-377.6, 247.0)]},
    {"nota": "palazzetto beige a tre piani col tetto di coppi tra P37 e P35, Corso Cavour (Google Earth 3D)",
     "colore": (0.86, 0.72, 0.52), "h": 12.5, "coppi": True, "punti": [(-371.4, 265.6)]},
    {"nota": "P34 Teatro Kursaal Santalucia + resto dell'isolato (P6/P162: facciata rossa e rosa su Via de Nicolò), "
             "Google Earth 3D: speciali/kursaal_santalucia.py", "salta": True, "punti": [(-48.0, 36.0), (-80.0, 40.0)]},
    {"nota": "P1, edificio neomoresco rosso di Via Abbrescia (Google Earth 3D): speciali/palazzo_moresco.py",
     "salta": True, "punti": [(9.0, -65.0)]},
    {"nota": "Parrocchia della Beata Vergine Immacolata, Via Abbrescia (Google Earth 3D): bassa, non 19 m", "h": 10.5,
     "punti": [(-35.7, -59.1)]},
    {"nota": "P52, Palazzo Amoruso-Manzari, Via Cognetti (Google Earth 3D): salmone", "colore": (0.86, 0.60, 0.54),
     "punti": [(-81.7, 7.5)]},
    {"nota": "P85 + palazzetto del Caffè, lato ovest di Piazza del Ferrarese (Google Earth 3D): giallo crema, 4 piani",
     "colore": (1.04, 0.94, 0.74), "persiane": (0.24, 0.30, 0.28), "h": 14.0,
     "punti": [(-390.2, 381.1), (-375.3, 386.1)]},
    {"nota": "Auditorium Vallisa (Google Earth 3D): pietra chiara, basso", "colore": (1.02, 0.96, 0.84), "h": 12.0,
     "punti": [(-385.0, 402.0)]},
    {"nota": "P82 e case di Strada San Benedetto / Vallisa (Google Earth 3D): bianche a calce, 3 piani",
     "colore": (1.14, 1.12, 1.08), "persiane": (0.28, 0.34, 0.36), "h": 11.0,
     "punti": [(-394.8, 440.5), (-385.5, 448.7), (-384.7, 435.4)]},
    {"nota": "P137, banchina bassa sul porticciolo a nord del Teatro Margherita (Google Earth 3D): non 19 m",
     "colore": (1.10, 1.08, 1.04), "h": 2.6, "punti": [(-282.9, 389.1)]},
    {"nota": "P131, chioschetto bianco al bordo del giardino di Piazza del Ferrarese (Google Earth 3D)",
     "colore": (1.12, 1.10, 1.06), "h": 2.8, "punti": [(-329.4, 423.7)]},
    {"nota": "Bari Vecchia (Google Earth 3D): Palazzo del Sedile + Colonna Infame: speciali/piazza_mercantile.py",
     "salta": True, "punti": [(-365.0, 485.0)]},
    {"nota": "Fortino Sant'Antonio + Muraglia: speciali/fortino_muraglia.py", "salta": True, "punti": [(-205.0, 538.0)]},
    {"nota": "Cattedrale di San Sabino: speciali/cattedrale_san_sabino.py", "salta": True, "punti": [(-605.0, 570.0)]},
    {"nota": "Basilica di San Nicola: speciali/basilica_san_nicola.py", "salta": True, "punti": [(-500.0, 765.0)]},
    {"nota": "Castello Normanno-Svevo: speciali/castello_svevo.py", "salta": True, "punti": [(-800.0, 560.0)]},
    {"nota": "Palazzo Mincuzzi (Via Sparano, Google Earth 3D): speciali/palazzo_mincuzzi.py", "salta": True,
     "punti": [(-575.0, -22.0), (-564.1, -17.2), (-583.0, -13.5), (-558.5, -22.0)]},
    {"nota": "Chiesa di San Ferdinando (Via Sparano): speciali/san_ferdinando.py", "salta": True, "punti": [(-590.0, 103.0)]},
    {"nota": "casottino della Polizia Municipale in Piazza del Ferrarese (Google Earth 3D): non 19 m",
     "colore": (1.12, 1.10, 1.06), "h": 3.0, "punti": [(-346.4, 386.4)]},
]

# ------------------------------------------------------------------ colori (presi dalle foto)
# Liberty color crema/bianco, pietra chiara, ferro scuro. Il NOME è anche il nome dell'oggetto nel .glb:
# cosa è solido nel gioco lo decide SOLIDI in StanzaFPS/scripts/world/mappa_reale.gd.
COL = {
    "terreno": (0.55, 0.53, 0.50), "strada": (0.13, 0.13, 0.14), "ciclabile": (0.42, 0.16, 0.13),
    "marciapiede": (0.68, 0.66, 0.62), "pietra": (0.80, 0.77, 0.70), "piazza": (0.74, 0.72, 0.68),
    "verde": (0.20, 0.30, 0.12), "giochi": (0.75, 0.45, 0.25), "parcheggio": (0.20, 0.20, 0.21),
    "scogli": (0.45, 0.43, 0.40), "mare": (0.04, 0.20, 0.28),
    "tetto": (0.55, 0.53, 0.50), "finestra": (0.10, 0.09, 0.08), "persiana": (0.30, 0.20, 0.16),
    "serranda": (0.50, 0.50, 0.50), "portone": (0.33, 0.22, 0.13), "cornice": (0.80, 0.77, 0.70),
    "siepe": (0.10, 0.25, 0.07), "chioma": (0.16, 0.33, 0.10), "tronco": (0.30, 0.24, 0.18),
    "palma": (0.22, 0.36, 0.12), "tronco_palma": (0.42, 0.36, 0.28),
    "legno": (0.40, 0.26, 0.15), "ferro": (0.07, 0.08, 0.08), "palo": (0.55, 0.56, 0.57),
    "luce": (1.0, 0.95, 0.85), "bordo": (1.0, 0.05, 0.05), "gomma": (0.03, 0.03, 0.03),
    "vetro_auto": (0.08, 0.10, 0.12),
}
# TEXTURE VERE (mappe/largo_adua/texture/<png>.png): Unione -> (png, metri per ripetizione, tinta col colore?)
# "facciata*" = tutte le facciate. Se il png non c'è, resta il colore di COL.
TEXTURE = {
    "strada": ("asfalto", 4.0, False),
    "piazza": ("marciapiede", 2.0, False),           # marciapiedi e piazze
    "pietra": ("chianche", 3.0, False),              # passeggiata del lungomare, giardini lastricati, moli
    "piazza_basolato": ("basolato_chiaro", 3.0, False),   # 26/11/2026: pietra calcarea chiara di Bari (Earth 98, 116)
    "strada_basolato": ("basolato_chiaro", 3.0, False),
    "facciata*": ("tufo", 3.0, True),
    "zoccolo": ("pietra_blocchi", 2.0, True),        # 27/11/2026: Poly Haven white_sandstone_blocks_02 (CC0)
    "facciata_bv*": ("intonaco", 3.0, True),        # Bari Vecchia: calce e pietra grigio-bianca (dopo il tufo: vince)
}
# MATERIALI A TINTA UNITA: nome (comincia così, vince il primo) -> (texture neutra, metri per ripetizione); il colore
# resta quello di COL. I png li fa tools/mappa_materiali.py. ("", 0) = lascia la tinta unita.
TEXTURE_TINTE = {
    "persiana": ("stecche", 1.0), "tapparella": ("stecche", 0.8), "infisso": ("stecche", 1.0),
    "serranda": ("lamiera", 2.0), "portone": ("assi", 1.2), "legno": ("assi", 1.2),
    "chioma": ("foglie", 2.2), "siepe": ("foglie", 1.2), "palma": ("foglie", 1.5), "tronco": ("corteccia", 1.5),
    "verde": ("prato", 3.0),
    "cornice": ("pietra_liscia", 2.5), "facciata": ("pietra_liscia", 4.0), "pietra": ("pietra_liscia", 2.5),
    "cordolo": ("guaina", 1.5), "fioriera": ("guaina", 1.5), "tetto": ("guaina", 5.0), "ciclabile": ("guaina", 4.0),
}
# zona col BASOLATO al posto di asfalto e marciapiedi: Bari Vecchia e Piazza del Ferrarese (strade strette)
BASOLATO_ZONA = [(-800, 385), (-560, 375), (-245, 380), (-215, 430), (-215, 680), (-400, 840), (-720, 840),
                 (-715, 620), (-720, 520), (-790, 470)]
# BARI VECCHIA: le case qui sono "case vecchie" (palazzi.casa_vecchia: calce bianca e pietra, porte ad arco,
# persiane verdi, balconcini, edicole votive, panni stesi, terrazze) e nei vicoli ci sono gli archi (bari_vecchia.py)
# VIA SPARANO (25/11/2026): solo la via, come un corridoio dell'area giocabile (BORDO) da Corso Vittorio Emanuele
# a Piazza Umberto. Dei palazzi di questa zona si fanno SOLO i muri che guardano la via (o l'inizio delle traverse):
# il dietro resta un blocco liscio. SPARANO_ASSE = linea in mezzo alla via (nord -> sud), SPARANO_LARGA = da una
# facciata all'altra. SOLO_FACCIATA_ZONA = palazzi col trattamento "solo facciata" (centro dentro il poligono).
SPARANO_ASSE = [(-575.5, 286.8), (-537.7, -221.6)]
SPARANO_LARGA = 13.5
SOLO_FACCIATA_ZONA = [(-680, -240), (-440, -240), (-440, 200), (-356, 200), (-356, 296), (-680, 286)]
SOLO_FACCIATA_TRAVERSE = 30        # sulle traverse le facciate si fanno fino a N metri dall'area giocabile
# GIRO DI MAURO CARS (04/12/2026, il gioco di corse in "mauro cars/"): dove la pista esce dall'area giocabile
# (Piazza della Libertà, Via Calefati) i palazzi erano blocchi lisci. Lì fanno come Via Sparano ("solo facciata",
# un loro generatore): facciata solo sui muri che si vedono dalla pista (niente palazzi di mezzo).
# Linee = centro della pista (mauro cars/gioco/pista/percorso.json, semplificato).
# Dopo l'esportazione: python "mauro cars/tools/ritaglia_mappa.py" (mappa di Mauro Cars).
CORRIDOI_FACCIATA = [
    [(-556.7, 317.4), (-568.6, 318.4), (-573.8, 321.2), (-577.0, 326.2), (-581.4, 341.6), (-586.1, 344.9),
     (-635.9, 342.8), (-681.7, 345.9), (-685.5, 345.0), (-688.0, 342.0), (-690.6, 322.2), (-695.1, 315.8),
     (-704.0, 311.4), (-725.6, 307.1), (-731.8, 302.5), (-731.9, 296.6), (-727.3, 290.2), (-720.7, 285.8),
     (-711.0, 283.2), (-591.3, 290.0), (-581.6, 288.1), (-578.6, 285.4), (-576.3, 280.0)],   # Piazza della Libertà
    [(-560.5, 84.7), (-556.0, 76.0), (-546.5, 73.6), (-488.5, 76.0), (-343.0, 87.2)],        # Via Calefati
]
CORRIDOI_FACCIATA_LARGO = 45       # entro N metri dalla linea: tutti i dettagli (vetrine, tende, insegne)
CORRIDOI_FACCIATA_VISTA = 130      # più lontano, fino a N metri, se si vede (fondo delle vie): finestre e balconi

BARI_VECCHIA = [(-800, 385), (-395, 375), (-395, 440), (-300, 470), (-215, 520), (-300, 640), (-400, 840),
                (-720, 840), (-715, 620), (-720, 520), (-790, 470)]
# tinte delle case di Bari Vecchia (moltiplicano il tufo x 1.25, poi oltre 1 si taglia: tenerle sotto 0.8):
# calce bianca, crema, pietra, giallino, rosa pallido, grigio pietra
# (Google Earth 3D: quasi tutto bianco-grigio, il tufo è beige: i bianchi tirano all'azzurro per compensare)
# (texture "intonaco" = il tufo in grigio, mappe/largo_adua/texture/intonaco.png)
# 26/11/2026 (Earth 3D dai tetti): più CALDE, crema e pietra chiara, una gialla; prima tiravano all'azzurro
FACCIATE_BV = [(0.80, 0.74, 0.58), (0.80, 0.72, 0.54), (0.78, 0.70, 0.52), (0.76, 0.68, 0.54), (0.74, 0.70, 0.60),
               (0.80, 0.70, 0.50), (0.78, 0.68, 0.56), (0.80, 0.76, 0.64), (0.80, 0.68, 0.40)]
# tavolini delle orecchiette fatte a mano davanti alle porte: lungo questa strada (bari_vecchia.py)
ORECCHIETTE_STRADA = "Strada Arco Basso"
ARCHI_PASSO = 16                    # un punto ogni N metri lungo i vicoli dove provare a mettere un arco tra le case
ARCHI_PROB = 0.3
# PORTICCIOLO (tra Teatro Margherita e Molo San Nicola): barche ormeggiate e lampioni a tre lanterne (banchine.py)
PORTO_ZONA = [(-330, 190), (-150, 190), (-150, 300), (-200, 400), (-330, 400)]
# banchina dei pescatori lungo il pergolato e il chiosco del Molo San Nicola (dettagli/1 foto 1, Earth 92): niente
# ringhiera, cordolo bianco, bitte, scivoli a gradini coi gozzi tirati in secco (banchine.py)
BANCHINA_PESCATORI = [(-215.2, 234.6), (-151.6, 292.5), (-166.4, 308.8), (-230.0, 250.9)]   # fino in punta ai moletti
# MOLETTI della banchina dei pescatori (Google Earth 3D, vista 105): piazzole quadrate di pietra che entrano in mare
# dal bordo della banchina; tra un moletto e l'altro il bordo è pieno di scivoli a gradini (banchine.py).
# Asse = (spigolo, lungo la banchina, verso il mare); ogni moletto = (s centro lungo la banchina, largo, t0, t1 dal
# lato del parcheggio: il bordo vero è a t ~12,5)
MOLETTI_ASSE = ((-215.2, 234.6), (0.740, 0.673), (-0.673, 0.740))
MOLETTI = [(12.0, 6.0, 12.0, 20.0), (39.0, 6.0, 12.0, 20.0), (70.0, 6.0, 12.0, 20.0)]
# RIENTRANZE della banchina (Earth 92, 105): tra un moletto e l'altro il bordo è SCAVATO da scivoli a gradini che
# scendono in acqua, larghi 3,6 m e separati da muretti di 1 m. (s0, s1) lungo MOLETTI_ASSE: base.py taglia la costa
# (TERRA) a RIENTRANZE_T dal lato del parcheggio, profonda RIENTRANZE_PROF; banchine.py ci mette i gradini.
RIENTRANZE_T = 12.5
RIENTRANZE_PROF = 4.0
RIENTRANZE = [(a, a + 3.6) for a0, n in ((2.0, 1), (17.0, 4), (44.0, 5), (75.0, 2)) for a in (a0 + 4.6 * k for k in range(n))]
# VIALI DI PALME (viali.py): piazza OSM più vicina a "centro" -> palme in file, aiuole, chioschi-bar sul lato nord
VIALI = [{"centro": (-515.8, 330.2), "chioschi": True},        # Corso Vittorio Emanuele (Earth 103, 104)
         {"centro": (-390.9, 295.5)}]                          # il pezzo stretto verso Piazza del Ferrarese
# ARREDO messo a mano dalle foto (strade_dettagli.extra()): (tipo, x, y[, gradi]). Tipi: "lampione_alto",
# "totem" (cartellone digitale), "cassonetti" (fila di 5), "campana_vetro", "pensilina" (fermata del bus).
ARREDO_EXTRA = [
    # Piazza Diaz / Largo Giannella verso il mare (dettagli/3 foto 3)
    ("lampione_alto", 172, -42), ("lampione_alto", 190, -36), ("lampione_alto", 208, -44),
    ("lampione_alto", 218, -62), ("lampione_alto", 186, -54), ("lampione_alto", 200, -72),
    ("totem", 163, -50, 30), ("cassonetti", 194, -46, 25),
    # Largo Adua, marciapiede del giardino (dettagli/3 foto 4)
    ("campana_vetro", 14, 42),
    # Piazza del Ferrarese: scavi della Via Traiana (OSM + Google Earth 3D): centro, gradi, lungo, largo
    ("scavo", -361.4, 387.5, 94.2, 12.2, 5.0),
    # zona Piccolo Bar (dettagli/5, 01/12/2026). Tipi in strade_dettagli.py (DEHORS)
    ("veranda", -107.6, 113.5, 94, 10.0, 3.4),                # La Battigia: dehors a vetri (foto 1)
    ("fioriera_pietra", -104.4, 103.0, 94, 5, 3.7),           # fioriere ovali di pietra rosata (foto 1)
    ("motorini", -105.9, 119.6, 94, 3), ("motorini", -105.9, 98.0, 94, 2),
    ("dehors", -30.6, 49.5, 95, 4),                           # Via Abbrescia: ombrelloni del ristorante (foto 5, 5.2)
    ("fioriera_quadra", -27.6, 47.5, 95, 5, 3.1),             # fioriere bianche quadrate (foto 5, 5.2)
    ("fioriera_pietra", -28.7, 64.2, 95, 2, 2.8),             # vasi di pietra all'angolo col lungomare (foto 5)
    ("lampione_ghisa", -25.0, 20.0), ("lampione_ghisa", -25.4, 34.0),   # giardino di Largo Adua (foto 7)
    ("panchina_pietra", -21.1, 27.5, 95), ("panchina_pietra", -20.6, 33.5, 95),   # panchine di pietra (foto 7)
]
# AUTO più fitte nelle zone del deathmatch (servono da riparo): (poligono, quota tenuta). Altrove Z.AUTO_TENUTE.
AUTO_ZONE = [
    ([(-108, 144), (-68, 127), (-11, 78), (19, 59), (57, 39), (58, 32), (54, 16), (41, -3), (30, -14), (2, -29),
      (-19, -33), (-52, -30), (-63, -11), (-70, 10), (-75, 35), (-79, 62), (-81, 74), (-101, 77), (-106, 97)], 0.6),
]
# TEXTURE su un muro messe a mano: (png di insegne/, punto A, punto B del muro, z da terra, altezza)
QUADRI_EXTRA = [
    ("murale_pesce", (102.0, -61.4), (90.2, -62.9), 1.0, 5.6),     # casetta gialla, lato nord (dettagli/3 foto 2)
]
# ALTEZZE dei palazzi senza altezza vera (OSM/Overture non la sanno: in mappa.json "h_stimata"):
# piani da..a per zona (la prima zona che contiene il palazzo vince), altrimenti ALTEZZE_ALTROVE.
# Il numero di piani dipende dalla posizione del palazzo: sempre lo stesso. Casupole (< 50 m²): 1-2 piani.
ALTEZZE_ZONE = [
    (BASOLATO_ZONA, 2, 4),          # Bari Vecchia: case basse
]
ALTEZZE_ALTROVE = (4, 6)            # Murattiano e lungomare: 4-6 piani
# tinte delle facciate (moltiplicano la texture del tufo, che è già beige: i grigi/bianchi tirano un po' all'azzurro).
# Ogni palazzo ne pesca una a caso, sempre la stessa. Per correggere un palazzo vero: palazzo speciale o elenco a parte.
FACCIATE = [            # 26/11/2026 (Earth 111-114): tinte più calde e sature, il render le slava
    (0.92, 0.88, 0.78),   # beige chiaro
    (0.95, 0.96, 1.00),   # bianco sporco
    (0.88, 0.78, 0.60),   # sabbia
    (0.86, 0.90, 0.98),   # grigio pietra
    (0.94, 0.74, 0.46),   # ocra
    (0.92, 0.66, 0.60),   # rosa antico
    (0.98, 0.88, 0.58),   # giallino
    (0.88, 0.58, 0.46),   # salmone
    (0.70, 0.44, 0.34),   # mattone chiaro
    (0.78, 0.80, 0.84),   # grigio scuro (anni '60-'70)
    (0.62, 0.30, 0.24),   # rosso pompeiano (con le cornici bianche, Earth 114)
    (0.94, 0.72, 0.66),   # rosa
]
# TIPI D'INTONACO delle facciate (27/11/2026, texture CC0 di Poly Haven portate al tono medio del tufo, così le
# tinte di FACCIATE restano giuste): ogni palazzo ne prende uno dalla posizione. (png, metri per ripetizione);
# la prima è quella di TEXTURE["facciata*"]. Per aggiungerne uno: png in mappe/largo_adua/texture/ e una riga qui.
FACCIATE_TEXTURE = [
    ("tufo", 3.0),                 # blocchi di tufo a vista
    ("intonaco_liscio", 4.0),      # painted_plaster_wall: intonaco dipinto con leggere macchie
    ("intonaco_pannelli", 5.0),    # plastered_wall_02: intonaco a riquadri
    ("intonaco_vecchio", 8.0),     # concrete_wall_003: intonaco vecchio con macchie di umido (leggere)
]
# CATALOGO STILI dei palazzi normali (palazzi.py, in cima a "CATALOGO STILI"): quanto è probabile ogni stile.
# "basso" = palazzi sotto 22 m (il Murattiano dell'Ottocento), "alto" = da 22 m (quasi tutti del dopoguerra).
# Per forzare lo stile di UN palazzo: "stile": "liberty" (o "ottocento", "moderno", "anni70") nel suo ritocco.
STILI_PESI = {
    "basso": {"ottocento": 45, "liberty": 25, "moderno": 15, "anni70": 15},
    "alto": {"moderno": 45, "anni70": 30, "ottocento": 15, "liberty": 10},
}
AUTO = [(0.92, 0.92, 0.92), (0.92, 0.92, 0.92), (0.55, 0.56, 0.58), (0.08, 0.08, 0.09), (0.60, 0.08, 0.08),
        (0.12, 0.18, 0.40), (0.30, 0.30, 0.32)]

# ------------------------------------------------------------------ viste uguali alle foto di Street View
# numero foto (mappe/largo_adua/streetview/NN_*.jpg) -> (x, y, direzione bussola in gradi[, campo visivo])
CONFRONTI = {
    "01": (-3.4, -1.3, 40), "04": (-3.4, -1.3, 310),
    "05": (-25.0, 34.1, 40), "06": (-25.0, 34.1, 130), "08": (-25.0, 34.1, 310),
    "09": (22.3, 39.9, 135), "10": (22.3, 39.9, 225), "11": (22.3, 39.9, 315),
    "12": (77.0, -36.6, 330), "13": (77.0, -36.6, 60),
    # foto mandate a mano (zoom diverso: 4° numero = campo visivo orizzontale in gradi)
    "18": (-38.0, -1.0, 168, 70), "19": (-16.0, -24.0, 285, 70), "20": (-15.0, 3.0, 226, 80),
    "21": (-16.0, -5.0, 318, 100),   # palazzo Liberty d'angolo Cognetti / Largo Adua (spigolo -30, 2.9)
    # foto dell'utente, mappe/dettagli/1 (posizioni stimate dalle frecce sulla sua planimetria)
    "22": (-224.0, 221.0, 5, 120), "23": (-273.0, 243.0, 355, 80),
    "24": (-120.0, 160.0, 155, 80), "25": (-142.5, 266.0, 290, 55),
    "26": (-357.0, 312.0, 230, 75), "27": (-357.0, 312.0, 55, 95),      # dettagli/2
    "28": (78.7, 14.4, 215, 85), "29": (134.8, -28.0, 245, 95), "30": (154.5, -59.8, 15, 95),   # dettagli/3
    "31": (18.0, 55.0, 180, 85), "32": (-21.0, -0.8, 215, 75),
    # dettagli/4: viste di Google Earth 3D prese da Claude (x, y, direzione, campo visivo, quota, inclinazione)
    "33": (-431.7, 16.6, 90, 34, 104.4, -28.0), "34": (-254.9, 192.3, 180, 34, 139.3, -28.0),
    "35": (-254.9, -159.1, 0, 34, 112.9, -28.0), "36": (-78.2, 16.6, 270, 34, 133.5, -28.0),
    "37": (-379.7, 16.0, 90, 34, 31.0, -10.0), "38": (-335.5, -36.6, 15, 34, 38.8, -12.0),
    "39": (-307.8, -130.5, 20, 34, 81.6, -35.1),
    # /dettagli P19 P112 P32: viste di Google Earth 3D (Banca d'Italia, Camera di Commercio, Palazzo Colonna)
    "40": (-268.0, 238.2, 180, 34, 92.0, -30.0),
    "41": (-268.0, -55.5, 0, 34, 108.9, -30.0),
    "42": (-120.6, 91.0, 270, 34, 131.8, -30.0),
    "43": (-421.4, 164.0, 90, 34, 98.8, -30.0),
    "44": (-274.0, 310.5, 180, 34, 94.7, -30.0),
    "45": (-146.4, 90.8, 300, 34, 104.1, -30.0),
    "46": (-376.3, 177.6, 100, 34, 35.1, -12.0),
    "47": (26.0, 118.5, 180, 34, 123.9, -30.0),
    "48": (-121.4, -28.0, 90, 34, 108.8, -30.0),
    # /dettagli P35 P145 P37 (Google Earth 3D): Palazzo della Motta, Liberty di Via Piccinni, Corso Cavour
    "49": (-380.0, 65.5, 0, 34, 150.8, -30.0),
    "50": (-380.0, 470.3, 180, 34, 142.0, -30.0),
    "51": (-163.3, 255.0, 270, 34, 133.7, -30.0),
    "52": (-596.6, 255.0, 90, 34, 160.9, -30.0),
    "53": (-234.5, 291.7, 240, 34, 95.4, -25.0),
    "54": (-330.0, 452.3, 200, 34, 91.5, -25.0),
    # /dettagli P121 P127 P139 P110 P111 P153 P155 (Google Earth 3D): circolo sul molo, Teatro Margherita, pergolato
    "55": (-80.0, 150.5, 0, 34, 130.3, -30.0),
    "56": (-83.2, 538.4, 180, 34, 115.7, -30.0),
    "57": (110.5, 340.0, 270, 34, 117.0, -30.0),
    "58": (-78.7, 335.0, 270, 34, 126.7, -30.0),
    "59": (-450.7, 434.1, 120, 34, 147.8, -30.0),
    "60": (-72.8, 143.9, 320, 34, 129.1, -28.0),
    "61": (-60.0, -109.3, 0, 34, 62.4, -18.0),       # Earth 3D: Via de Nicolò, facciate rossa e rosa
    "62": (90.6, 38.0, 270, 34, 72.3, -18.0),        # Earth 3D: Kursaal dal lungomare
    "63": (-65.0, 194.2, 180, 34, 51.5, -20.0),      # Earth 3D: Kursaal da Largo Giordano Bruno
    "64": (-138.6, -68.0, 90, 34, 47.2, -18.0),      # Earth 3D: P1 neomoresco su Via Abbrescia
    "65": (-82.0, -104.6, 0, 34, 41.0, -18.0),       # Earth 3D: Amoruso-Manzari e Via de Nicolò
    # /dettagli P85 P82 P119 P153 P137 P131 (Google Earth 3D): Piazza del Ferrarese, Sala Murat, Teatro Margherita
    "66": (-529.2, 390.0, 90, 34, 110.3, -28.0),     # Earth 3D: Ferrarese, Sala Murat e Margherita da ovest
    "67": (-335.0, 476.3, 180, 34, 35.5, -15.0),     # Earth 3D: Sala Murat, fronte nord sulla piazza
    "68": (-294.2, 440.9, 170, 34, 31.7, -18.0),     # Earth 3D: Teatro Margherita da nord, sull'acqua
    "69": (-310.4, 393.9, 265, 34, 23.9, -14.0),     # Earth 3D: P85 e scavi della Via Traiana
    "70": (-254.1, 469.5, 200, 34, 37.8, -20.0),     # Earth 3D: P137, banchina e Margherita
    # Bari Vecchia (Google Earth 3D)
    "71": (-560.0, 314.2, 0, 34, 172.0, -30.0),      # Bari Vecchia da sud
    "72": (-560.0, 885.8, 180, 34, 172.0, -30.0),    # Bari Vecchia da nord
    "73": (-763.7, 698.5, 200, 34, 97.1, -32.0),     # Castello Svevo da nord-est
    "74": (-695.7, 563.2, 80, 34, 80.8, -28.0),      # Cattedrale di San Sabino da ovest
    "75": (-612.2, 765.0, 90, 34, 73.7, -28.0),      # Basilica di San Nicola da ovest
    "76": (-393.9, 410.5, 20, 34, 37.8, -20.0),      # Piazza Mercantile da sud
    "77": (-118.7, 651.1, 250, 34, 120.6, -28.0),    # Fortino Sant'Antonio e Muraglia
    "78": (-668.5, 420.2, 30, 34, 31.9, -18.0),      # tetti e vicoli
    "79": (-296.7, 782.3, 240, 34, 37.8, -20.0),     # Muraglia dal mare
    "80": (-549.7, -67.6, 356, 34, 66.9, -22.0),      # Via Sparano verso nord (Mincuzzi in basso a sinistra)
    "81": (-552.3, -2.4, 176, 34, 67.0, -22.0),       # Via Sparano verso sud e Piazza Umberto
    "82": (-481.2, -8.1, 262, 34, 49.8, -18.0),       # Palazzo Mincuzzi e la cupola
    "83": (-553.0, -80.0, 356, 75),                   # (solo render) Via Sparano ad altezza d'uomo verso nord
    "84": (-572.0, 250.0, 176, 75),                   # (solo render) Via Sparano dal Corso verso sud
    "85": (-434.1, 281.4, 60, 34, 53.6, -28.0),       # Earth 3D: Spazio Murat (giardino pensile col muretto) e Sala Murat
    "86": (-375.0, 342.0, 0, 34, 144.3, -89.9),       # Earth 3D: Spazio Murat dall'alto
    "87": (-350.0, 337.0, 255, 75),                   # (solo render) dalla piazza verso lo Spazio Murat
    "88": (-184.7, 497.2, 250, 34, 88.0, -30.0),      # Earth 3D: Giardini della Muraglia dall'alto, verso il Ferrarese
    "89": (-266.9, 483.6, 235, 34, 18.2, -12.0),      # Earth 3D: prato e gradone della Muraglia dal lungomare
    "90": (-292.0, 440.0, 290, 75),                   # (solo render) dal marciapiede del lungomare verso le mura
    "91": (-123.0, 251.7, 305, 34, 24.5, -18.0),      # Earth 3D: chiosco del molo e pergolato dal parcheggio
    "92": (-203.0, 324.1, 140, 34, 22.5, -22.0),      # Earth 3D: pergolato e chiosco dal mare, scivoli e barche
    "93": (-154.9, 267.9, 318, 75),                   # (solo render) davanti all'ingresso del chiosco, ad altezza d'uomo
    "94": (-170.5, 270.2, 48, 75),                    # (solo render) dal pergolato verso la parte aperta del chiosco
    "95": (-185.1, 272.8, 20, 75),                    # (solo render) sulla banchina dei pescatori: scivoli e gozzi
    # Muraglia, Piazza Mercantile, P30, P171 (Google Earth 3D)
    "96": (31.8, 918.1, 230, 34, 419.8, -40.0),       # Earth 3D: Muraglia, Fortino e lungomare dall'alto
    "97": (-258.3, 645.7, 225, 34, 52.6, -35.0),      # Earth 3D: Muraglia alta, case sopra e campetti sotto
    "98": (-327.2, 615.2, 200, 34, 75.0, -32.0),      # Earth 3D: Piazza Mercantile da nord, dehors e Sedile
    "100": (-352.0, 292.0, 18, 34, 72.0, -34.0),     # foto dell'utente: Piazza Mercantile che sale verso le mura
    "99": (-263.5, 551.6, 280, 75, 9.1, -6.0),        # (solo render) su Via Venezia, sopra la Muraglia
    # Bari Vecchia, tetti e terrazze (Google Earth 3D, 26/11/2026)
    "101": (-658.0, 502.0, 45, 34, 87.0, -30.0),     # Earth 3D: Cattedrale e tetti dietro, da sud-ovest
    "102": (-522.4, 490.5, 300, 34, 91.5, -28.0),    # Earth 3D: dalla Cattedrale verso il Castello
    # Corso Vittorio Emanuele e banchina del Chiringuito (Google Earth 3D, 26/11/2026)
    "103": (-384.1, 359.9, 250, 34, 48.2, -22.0),    # Earth 3D: viale di palme di C.so Vittorio Emanuele, verso ovest
    "104": (-470.0, 151.0, 0, 34, 220.0, -55.0),     # Earth 3D: C.so Vittorio Emanuele dall'alto, da sud
    "105": (-130.4, 170.4, 330, 34, 137.2, -50.0),   # Earth 3D: pergolato, chiosco e banchina coi moletti dall'alto
    "106": (-505.0, 306.0, 335, 75),                  # (solo render) sul viale di C.so Vittorio Emanuele, verso i chioschi
    # giardini di Corso Cavour davanti al Petruzzelli (Google Earth 3D, 26/11/2026)
    "107": (-318.0, -60.0, 0, 34, 266.8, -60.0),     # Earth 3D: Largo Candida, fontana e Largo Gimma dall'alto
    "108": (-305.8, 18.2, 351, 34, 102.1, -30.0),    # Earth 3D: Largo Madre Teresa Gimma da sud
    "109": (-319.6, 21.5, 0, 34, 52.9, -35.0),       # Earth 3D: la fontana in mezzo a Corso Cavour
    "110": (-314.0, -51.4, 0, 34, 105.0, -40.0),     # Earth 3D: giardino di Largo Candida e Ave Maria Stella
    # campione di zone (26/11/2026)
    "111": (277.9, 143.2, 200, 34, 132.0, -30.0),    # Earth 3D: rotonda di Piazza Diaz dal mare
    "112": (510.7, -230.7, 300, 34, 207.8, -35.0),   # Earth 3D: Largo Giannella e lungomare Nazario Sauro
    "113": (-502.0, -525.7, 0, 34, 179.0, -35.0),    # Earth 3D: giardini di Piazza Umberto I da sud
    "114": (-379.7, 219.5, 265, 34, 34.8, -18.0),    # Earth 3D: tetti murattiani vicino a Via Piccinni
    "115": (-112.0, -9.5, 255, 75, 2.5, -14.0),      # (solo render) motorini parcheggiati sul bordo della strada
    "116": (-371.8, 419.8, 10, 34, 90.0, -28.0),     # Earth 3D: Piazza Mercantile da sud, dehors e Sedile
    "117": (-232.4, 205.6, 40, 34, 58.6, -28.0),     # Earth 3D: pergolato del Ciringhito e moletti dal parcheggio
    # zona Piccolo Bar, foto dell'utente (dettagli/5, 01/12/2026)
    "120": (-102.0, 130.0, 185, 95),                  # dettagli/5 foto 1: lungomare, dehors a vetri e fioriere
    "121": (-92.0, 73.6, 87, 85),                     # dettagli/5 foto 2: Largo Giordano Bruno verso il mare
    "122": (-58.0, 84.0, 195, 75, 2.5, 12.0),         # dettagli/5 foto 3: facciate su Largo Giordano Bruno
    "123": (-33.0, 92.0, 118, 90),                    # dettagli/5 foto 4: lungomare, pilastri, lampioni, ringhiera
    "124": (-22.0, 78.0, 182, 90),                    # dettagli/5 foto 5: Via Abbrescia verso sud
    "125": (-27.0, 64.0, 192, 95),                    # dettagli/5 foto 5.2: dehors con gli ombrelloni
    "126": (-20.0, 42.0, 255, 95, 2.0, 22.0),         # dettagli/5 foto 6: facciata del Kursaal Santalucia
    "127": (-15.0, 26.0, 70, 95),                     # dettagli/5 foto 7: giardino di Largo Adua
    # giro di Mauro Cars, Earth 3D (04/12/2026): 128-131 e 135-136 solo come riferimento
    "132": (-379.6, 477.8, 20, 34, 19.7, -18.0),     # Earth 3D: Piazza Mercantile, Fontana e Sedile
    "133": (-695.0, 560.1, 325, 34, 28.1, -10.0),    # Earth 3D: bastione del Castello verso il porto
    "134": (-745.0, 672.0, 245, 34, 26.1, -10.0),    # Earth 3D: Corso De Tullio lungo il Castello
    "136": (-371.4, 512.9, 0, 34, 140.6, -90.0),     # Earth 3D: Piazza Mercantile dall'alto (fontana, colonna)
}

# ------------------------------------------------------------------ punti del gioco (--esporta)
SPAWN_VICINO_A = (20, 0)           # il giocatore compare nel punto libero più vicino a questo
RAGGIO_PUNTI = 130                 # nemici, graffette, macchinina, aeroplanino: entro questi metri dal giocatore
RAGGIO_RICCO = 130                 # palazzi con TUTTI i dettagli (ringhiere, vetrine, tende, antenne) entro questi metri
CENTRI_RICCHI = [SPAWN_VICINO_A, (-255, 18), (-380, 250), (-340, 395), (-560, 650)]   # ...da uno di questi punti (Largo Adua, Petruzzelli, Cavour / Piccinni, Ferrarese)
# CICLABILI (lungomare.py): corsie rosse fuori dal lungomare dritto. Corso De Tullio lungo il Castello, lato sud
# (Earth 134: tra le auto parcheggiate e il fossato)
CICLABILI = [[(-744.7, 666.6), (-754.3, 658.0), (-769.2, 647.3), (-798.8, 630.0), (-828.2, 618.8), (-869.0, 606.6)]]
# FONTANE (giardini.py): (x, y, raggio della vasca). Spartitraffico di Corso Cavour a nord del Petruzzelli (dettagli/4)
FONTANE = [(-319.6, 87.0, 4.2, 5.0)]
# ROTONDE sul mare (rotonde.py): fasce bianche a zig-zag, gradone e scogliera (Earth 111, 112)
ROTONDE = ["Largo Luigi Giannella"]
SCOGLIERE = [(235, -330, 520, -95)]     # massi lungo il Lungomare Nazario Sauro, dopo la rotonda (Earth 112)      # (x, y, raggio, gradi): vasca quadrata con gli angoli ad arco (Earth 109)
# GIARDINI con uno stile loro (giardini.py), per nome OSM: "mezzelune" = all'italiana con aiuole rosse a mezzaluna,
# "alberato" = lecci e ficus fitti con le palme sul lato est (Corso Cavour davanti al Petruzzelli, Earth 107-110)
GIARDINI_STILE = {"Candida e Ave Maria Stella": "mezzelune", "Madre Teresa Gimma": "alberato",
                  "San Filippo Smaldone": "alberato", "Umberto Primo": "parco", "Muciaccia": "parco"}
# FILARI di alberi fitti lungo i marciapiedi: linea (asse della strada), dist dall'asse, lato (+1 = a sinistra
# andando lungo la linea), passo. Corso Cavour, lato ovest: i ficus davanti ai palazzi (Earth 107, 110)
FILARI = [{"strada": "Corso Cavour", "linea": [(-340.4, 301.2), (-346.0, 231.2), (-326.8, 13.6), (-321.0, -55.0)],
           "dist": 9.6, "lato": -1, "passo": 6.5}]
