extends RefCounted
## TUTTI I NUMERI DI MAURO CARS IN UN POSTO SOLO. Unità: metri e secondi (1 m del gioco = 1 m di Bari vera).
## Le macchine (velocità, accelerazione, sterzo di ognuna) sono in scripts/dati/macchine.gd.

# --- livelli di collisione (bit) -------------------------------------------
const LAYER_SUOLO := 1          # strade, piazze, marciapiedi (ci si appoggia: raggi verso il basso)
const LAYER_TRANSENNE := 2      # transenne New Jersey ai bordi della pista
const LAYER_AUTO := 4           # le macchine (si urtano tra loro)
const LAYER_PALAZZI := 8        # facciate vicino alla pista: solo per la telecamera (non avvicinarsi ai muri)

# --- gara ---------------------------------------------------------------------
const GIRI := 3                 # giri di una gara (si cambia nel menu: GIRI_MIN..GIRI_MAX)
const GIRI_MIN := 1
const GIRI_MAX := 10
const BOT := 5                  # avversari guidati dal computer (nel menu 0..POSTI-1)
const POSTI := 8                # macchine sulla griglia di partenza (giocatori + bot)
const SEMAFORO_LUCE := 0.9      # secondi tra una luce rossa e l'altra (sono 5)
const SEMAFORO_ATTESA := [0.4, 1.4]   # dopo l'ultima luce, si spengono tutte dopo un tempo a caso: VIA!
const FINE_DOPO_PRIMO := 40.0   # quando il primo giocatore arriva, gli altri hanno tanti secondi per finire
const GRIGLIA_FILA := 9.0       # metri tra una fila della griglia e l'altra
const GRIGLIA_SFALSA := 4.0     # le due colonne sono sfalsate di tanto (metri)
const GRIGLIA_DALLA_LINEA := 6.0   # la prima macchina parte tanti metri dietro la linea
const CONTROMANO_TEMPO := 1.2   # secondi contromano prima della scritta
const RIENTRO_FANTASMA := 2.0   # dopo R (torna in pista) per tanti secondi non urti le altre macchine
const PROGRESSO_FINESTRA := 30  # punti della pista cercati intorno all'ultimo (per sapere dove sei)

# --- guida (valori comuni; ogni macchina in dati/macchine.gd ha i suoi) -----------
const GRAVITA := 18.0
const SALITA_SUOLO := 18.0      # quanto in fretta la macchina segue il suolo (gradini, marciapiedi)
## SALTI (rampe in pista.gd): la macchina vola quando la strada "sparisce" mentre sale una rampa più ripida di
## SALTO_PENDENZA (fine della rampa): parte con la velocità in su della rampa. SALTO_CURVA = forma della rampa
## (1 = dritta, più alto = sempre più ripida verso il bordo). Atterrando più forte di ATTERRA_BOTTA m/s la
## telecamera trema e si sente la botta.
const SALTO_PENDENZA := 0.07
const SALTO_CURVA := 1.3
const ATTERRA_BOTTA := 5.0
const ATTRITO_ROTOLO := 1.2     # senza gas rallenta da sola (m/s²)...
const ATTRITO_ARIA := 0.0016    # ...più l'aria (× velocità²)
const ADERENZA := 24.0          # quanto in fretta sparisce lo scivolamento di lato (m/s²): più alto = più incollata
const ADERENZA_FRENO_MANO := 5.0   # col freno a mano (SPAZIO) scivola e derapa
const STERZO_ALTA_VEL := 0.33   # alla velocità massima le ruote girano solo questa parte dello sterzo
const STERZO_RAPIDITA := 3.2    # quanto in fretta girano le ruote (radianti al secondo; veloce: meno, sterzo più dolce)
const STERZO_PRESA := 1.2       # il muso gira al massimo tanto più in fretta di quanto le gomme tengono (niente
                                # testacoda a tutta velocità con la tastiera: più alto = più nervosa)
const STERZO_PRESA_MANO := 2.6  # ...col freno a mano (derapata voluta)
const URTO_PERDITA := 0.018     # botta contro una transenna: perdi tanto della velocità per ogni m/s contro il muro
const URTO_PERDITA_MAX := 0.45  # ...ma al massimo questa parte
const SPINTA_MAX := 5.0         # una macchina che ti viene addosso ti spinge al massimo di tanto (m/s) per volta
const CONTATTO_ATTRITO := 1.0   # due macchine attaccate frenano di tanto al secondo
const STRISCIA_ATTRITO := 0.5   # strisciando contro la transenna si frena di tanto al secondo (0,5 = metà in 1,4 s)
const NITRO_DURATA := 4.0       # secondi di NITRO (SHIFT) col serbatoio pieno...
const NITRO_RICARICA := 18.0    # ...e secondi per ricaricarlo tutto
const NITRO_VEL := 1.22         # col nitro la velocità massima × questo
const NITRO_SPINTA := 1.6       # e l'accelerazione × questo

# --- scia e danni (scripts/auto/auto.gd) ----------------------------------------------
## SCIA: dietro un'altra macchina l'aria fa meno resistenza: vai un po' più forte e ti affianchi per passare.
const SCIA_DIST := 28.0         # sei in scia se la macchina davanti è entro tanti metri...
const SCIA_LARGA := 2.2         # ...e spostata di lato al massimo di tanto (metri)...
const SCIA_VEL_MIN := 12.0      # ...e vai almeno a tanto (m/s, ~43 km/h)
const SCIA_VEL := 0.07          # in scia piena: velocità massima +7%...
const SCIA_SPINTA := 0.35       # ...e accelerazione +35%
const SCIA_PRESA := 1.5         # quanto in fretta entra la scia (al secondo); esce due volte più in fretta
## DANNI: ogni botta (transenne o altre macchine) rompe la macchina fino alla fine della gara, come nella realtà:
## conta la velocità CONTRO l'ostacolo (di striscio poco, dritti contro il muro tanto). Botta piano = DANNO_MIN,
## a tutta velocità = DANNO_MAX; in mezzo cresce come l'energia (DANNO_CURVA). La macchina va più piano della
## stessa percentuale (30% di danni = 30% più lenta); oltre il 90% cammina pianissimo (DANNO_VEL_MIN).
## Con tanti danni esce fumo dal cofano. Riquadro in alto a destra dell'HUD (ui/hud.gd _danni).
const DANNO_SOGLIA := 2.5       # botte sotto tanti m/s (~9 km/h contro il muro, o strisciare) non rompono niente
const DANNO_PIENO := 40.0       # botta a tanti m/s (~145 km/h, la velocità massima) = DANNO_MAX
const DANNO_MIN := 0.01         # botta appena sopra la soglia: -1%
const DANNO_MAX := 0.30         # botta a tutta velocità: -30%
const DANNO_CURVA := 1.5        # 1 = in linea; 1,5: a 72 km/h ~-10%, a 108 km/h ~-19%
const DANNO_TAMPONATO := 0.1    # chi viene tamponato prende questa parte dei danni di chi tampona (30% -> 3%)
const DANNO_BOT := 0.1          # i bot sbattono molto più spesso di una persona: prendono un decimo dei danni
const DANNO_VEL_MIN := 0.12     # velocità massima mai sotto questa parte (danni al 90% e oltre: ~18 km/h)
const DANNO_SPINTA := 0.8       # accelerazione: -80% a danni 100% (-24% a danni 30%)
const DANNO_FUMO := 0.3         # oltre questi danni esce fumo dal cofano (più danni, più fumo e più nero)
const FRECCIA_ALTA := 0.7       # freccia sull'auto dell'amico in rete: tanti metri sopra il tetto
const FRECCIA_GRANDE := [30.0, 17.0]   # quanto è grande (pixel) da vicino e da lontano...
const FRECCIA_DISTANZA := [10.0, 150.0]   # ...tra queste distanze (metri)
const FRECCIA_BORDO := 70.0     # se l'amico è fuori dallo schermo la freccia sta a tanti pixel dal bordo e punta verso di lui
const AUTO_TRASPARENTE := 4.5   # un'altra macchina più vicina di così alla telecamera diventa trasparente (copriva
                                # la tua nei vicoli, quando quella dietro ti sta attaccata)

# --- bot (scripts/auto/bot.gd) -------------------------------------------------------
## Per difficoltà: aderenza in curva che il bot si fida a usare (m/s²), velocità massima (× quella della
## macchina), quanto presto frena, se usa il nitro.
const BOT_DIFFICOLTA := {
	"FACILE": {"curva": 13.0, "vel": 0.82, "frena": 11.0, "nitro": false},
	"MEDIA": {"curva": 17.0, "vel": 0.92, "frena": 14.0, "nitro": true},
	"DIFFICILE": {"curva": 21.0, "vel": 1.0, "frena": 17.0, "nitro": true},
}
const BOT_GUARDA := 7.0         # metri davanti a sé dove punta (+ BOT_GUARDA_VEL × velocità)
const BOT_GUARDA_VEL := 0.5
const BOT_VICOLO_LARGO := 4.5   # pista più stretta di così (vicoli, muri delle case come bordo): i bot rallentano...
const BOT_VICOLO_VEL := 13.0     # ...fino a tanto (m/s, ~47 km/h)
const BOT_FILA := 7.5           # nei vicoli i bot stanno in fila: almeno tanti metri dietro a chi è davanti (niente
                                # spintoni: prima si incastravano tutti nelle curve di Via Roberto il Guiscardo)
const ELASTICO_METRI := 300.0   # bot più avanti di te di tanti metri: vanno un po' più piano; più indietro: più forte
const ELASTICO_SPINGE := 0.07   # ...fino a tanto più veloci (0,07 = +7%) quando sono indietro
const ELASTICO_FRENA := 0.05    # ...e tanto più lenti quando sono avanti (0 = niente aiuto)
const AIUTO_BLOCCATO := 3.0     # secondi fermo col gas premuto prima della scritta "PREMI R"
const AIUTO_FUORI := 25.0       # metri fuori dalla transenna: si torna in pista da soli
const BOT_BLOCCATO := 2.5       # secondi quasi fermo prima di fare retromarcia
const BOT_NON_AVANZA := 10.0    # secondi senza fare 6 m di gara (incastrato in un vicolo...) prima di tornare in pista
const BOT_RIENTRO := 7.0        # secondi bloccato prima di tornare in pista

# --- telecamere (scripts/camera_gara.gd) ------------------------------------------
const CAM_DIETRO := 6.6         # ESTERNA: metri dietro la macchina...
const CAM_ALTA := 2.4           # ...e sopra
const CAM_FOV := 70.0
const CAM_SEGUE_STRADA := 0.5   # ESTERNA: quanto la telecamera segue dove va la macchina invece del muso (derapate)
const CAM_FOV_VELOCE := 84.0    # a tutta velocità la visuale si allarga
const DRONE_ALTO := 24.0        # DRONE: metri sopra la macchina...
const DRONE_DIETRO := 16.0      # ...e dietro
const DRONE_FOV := 62.0
const CAM_TREMA := 0.07         # botta forte: di quanto (metri) trema la telecamera (un attimo, poi si ferma)
const CAM_TREMA_SOGLIA := 3.0   # trema solo per una botta NUOVA di almeno questi m/s (strisciare la transenna no)

# --- rete (scripts/gara/rete.gd) ----------------------------------------------------
const PORTA := 7787             # (Mauro of Duty usa la 7777: si può giocare a tutti e due)
const PORTA_FARO := 7788
const INVII_AL_SECONDO := 20.0
const RITARDO_RETE := 0.1       # le macchine degli altri si disegnano con tanto ritardo (più lisce)

# --- tifosi (scripts/pista/tifosi.gd) --------------------------------------------------
const TIFOSI_PER_GRUPPO := [7, 15]
const TIFOSI_OGNI := 1          # 1 = tutti i gruppi di percorso.json, 2 = uno sì e uno no...

# --- fluidità (schede video deboli) ----------------------------------------------------
const OMBRE_DISTANZA := 90.0       # metri fin dove il sole fa ombra (più lontano = più lento)
const QUALITA_AUTO := true         # in gara la risoluzione 3D si abbassa da sola se gli FPS scendono
const QUALITA_FPS := [42, 57]      # sotto il primo: risoluzione più bassa; sopra il secondo: torna su
const QUALITA_SCALA := [0.62, 0.85]   # risoluzione 3D minima e massima (0.85 = quella di project.godot)

# --- arredo della pista (scripts/pista/arredo_gara.gd) -----------------------------------
const FRECCE_CURVA := 1.0 / 28.0     # curve più strette di così (1 / raggio in metri): cartelli a frecce sulla transenna esterna
const GOMME_CURVA := 1.0 / 15.0      # ...e di così (tornanti): pile di gomme dietro la transenna esterna
const STRISCIONI_OGNI := 170.0       # metri tra uno striscione e l'altro sui rettilinei

# --- facciate dalle foto (scripts/pista/facciate.gd) --------------------------------------
const FACCIATE_LUCE := 1.0          # quanto sono chiare (1 = come nella foto)

# --- effetti (scripts/auto/effetti.gd, scripts/audio_effetti.gd) ------------------------
const SEGNI_SCIVOLA := 3.0           # m/s di scivolamento di lato oltre cui le gomme lasciano il segno, fumano e stridono
const SEGNI_MAX := 1600              # segni neri sull'asfalto (quando finiscono, spariscono i più vecchi)
const FUMO_MAX := 180                # nuvolette di fumo insieme
const FUMO_VICINO := 140.0           # fumo e scintille solo per le macchine entro tanti metri dalla telecamera
const SCINTILLE_MAX := 90
const SCINTILLE_URTO := 4.0          # urto (m/s contro il muro) oltre cui escono le scintille
