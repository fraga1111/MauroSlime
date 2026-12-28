# Mauro Cars — guida al progetto

Gioco di **corse** fatto in **Godot 4.7.2 + GDScript**, separato da Mauro of Duty (cartella a parte, menu e
regole suoi) ma con la stessa **mappa di Bari** (scala 1:1); niente pilota dentro le macchine e
**niente nomi di persone**: ognuno, bot compresi, è la sua AUTO (richiesta dell'utente).
Si fa **il giro** di una pista cittadina con transenne New Jersey: si parte dalla linea del VIA e si torna lì.
Da soli contro i **bot** (GIOCA OFFLINE, 0–7, tre difficoltà) oppure **online in rete locale** con gli amici
(GIOCA ONLINE: uno crea la partita e agli amici si accende il riquadro grande per entrare; + bot; in gara una freccia rosa indica l'amico). Giri da
1 a 10. Niente armi, niente traffico: solo tifosi dietro le transenne. Sempre in terza persona, due telecamere
(**ESTERNA** dietro la macchina e **DRONE** dall'alto). Mezzo contachilometri e minimappa.
Lingua del progetto: **italiano** (commenti, testi a schermo, nomi dei file di dati).
Per lavorarci veloce c'è il comando **`/cars`** (`.claude/skills/cars/`): quali file leggere per ogni cosa e i controlli.

## La pista

Il giro (2,5 km) è quello che l'utente ha disegnato sulla planimetria (dicembre 2026), partito dal file di note
`percorso.txt`:

**Lungomare Araldo di Crollalanza** (griglia e VIA, zona Largo Adua) → **Molo San Nicola** → giro intorno
al **Chiringuito** (tornante e lungomare pedonale sul mare) → **Lungomare Imperatore Augusto** →
**Piazza del Ferrarese** (la pista prende quasi tutta la piazza, dalle case al giardino verso il mare) →
**giro di Piazza Mercantile intorno alla Colonna Infame** → **Strada Vallisa** (vicolo) → Via Roberto il Guiscardo →
**Strada San Benedetto** → **Corso Vittorio Emanuele** verso ovest sul **lato nord** (tra le case e la fila di
aiuole degli alberi) → giro dell'isolato: **Via Petrone** → **Strada Palazzo dell'Intendenza** (strettoia di 5 m)
→ **Vico Prefettura** (vicolo di 5-6 m) → **Piazza della Libertà** con l'**inversione a U** → Corso Vittorio
Emanuele verso est sul **lato sud** → **Via Sparano** (pedonale, le fioriere in mezzo sono tolte) → Via Calefati →
**Corso Cavour** (davanti al Teatro Petruzzelli) → **Via Cognetti** → Largo Adua → di nuovo il lungomare.
Castello Svevo, Piazza Massari, Corso De Tullio e Via Montrone non fanno più parte del giro.

Cosa è stato adattato, e perché:
- **La punta di Bari vecchia non c'è**: la mappa costruita finisce a 830 m nord (il Lungomare Imperatore
  Augusto oltre San Nicola e l'inizio di Corso De Tullio sono fuori). E dal lungomare non si entra in città oltre
  il Ferrarese, perché ci sono le mura (alte 6–8 m). Il giro passa quindi dentro la città vecchia e torna per
  Corso Vittorio Emanuele e il Murat (Via Sparano, Calefati, Cavour).
  Per fare il vero giro della punta bisogna allargare la mappa grande di Mauro of Duty verso nord
  (`tools/mappa/zone/largo_adua.py` + `blender_mappa.py`, poi rifare i due comandi qui sotto).
- **Strada de Gironda e Strada degli Orefici** sono larghe 2–3 m da muro a muro: la macchina (1,62 m) non passa.
  Al loro posto si scende per **Strada Vallisa** (3–5 m).
- Nei **vicoli** le transenne non ci stanno: fanno da bordo **i muri delle case** (solo una collisione
  invisibile 15 cm davanti alla facciata, misurata ogni 10 cm: `Palazzi.muro`). Dove da muro a muro ci sono meno
  di 4,4 m (`VICOLO_MEZZA` × 2) `ritaglia_mappa.py` **sposta indietro le case** (fino a ~1 m, lista `allarga` di
  `percorso.json`). Lì i bot vanno **in fila** (`BOT_FILA`) invece di sorpassarsi e incastrarsi.
- **Salto della Muraglia**: dal lungomare il giro scavalca la Muraglia per entrare in Piazza del Ferrarese. Prima le
  macchine passavano attraverso il muro; ora c'è una **rampa** grigia con le strisce gialle e nere (`SALTI` in
  `pista_percorso.py`, la costruisce `pista.gd _rampe`): si vola sopra il muro e si atterra in piazza.
- **Fuori dall'area di Mauro of Duty** (Piazza della Libertà, Via Calefati) i palazzi della mappa grande erano
  blocchi lisci: ora hanno la facciata sui muri che si vedono dalla pista (`CORRIDOI_FACCIATA`, vedi la tabella).
- In Piazza Mercantile, nel passaggio dal Ferrarese e su Corso Vittorio Emanuele (lato nord e lato sud) l'andata
  e il ritorno stanno affiancati, divisi dalle transenne.
- **Via Calefati** non è dritta verso est, sale piano verso nord (y 70 -> 88): in `PASSAGGI` ha un punto per isolato.
  Prima ne aveva uno solo e all'ultimo isolato la pista stava 11 m DENTRO il palazzo (segnalato dall'utente). Regola:
  con `"dritto"` metti i punti sulla linea vera della strada (`mappa_cerca.py`) e controlla che in `allarga` di
  `percorso.json` la facciata vera (ultimo numero) non sia mai sotto 1 m: vuol dire che il centro è in una casa.
- La **Fontana di Corso Cavour** (nello spartitraffico, davanti al Petruzzelli) prima si trapassava: ora la pista passa a sud (incrocio con Via Calefati), la transenna la gira intorno e la vasca è SOLIDA (`OSTACOLI_EXTRA` di `pista_percorso.py` -> "ostacoli" in `percorso.json` -> `pista.gd _ostacoli`, cilindro sullo strato delle transenne: ci si sbatte e la macchina si rompe). Così anche la fontana di Piazza Mercantile.
- Le **aiuole rialzate** (giardino del Ferrarese, aiuole degli alberi sul Corso) restano fuori dalle transenne:
  la transenna ci gira intorno a imbuto (`SVASATURA`). Le **fioriere** di Via Sparano invece si tolgono
  (`SGOMBRA` in `ritaglia_mappa.py`), come panchine e auto parcheggiate; così anche il parapetto della Muraglia
  sopra la rampa del salto.

## Cartelle

```
mauro cars/
├─ Gioca Mauro Cars.bat   avvia il gioco: copia "gioco" in %LOCALAPPDATA%\MauroCars, lo prepara e lo avvia da lì
│                         (Godot: ..\Godot di Mauro of Duty, o quello già scaricato, o lo scarica la prima volta)
├─ percorso.txt           le strade del giro (note dell'utente)
├─ mappa cars.jpg         il giro disegnato sulla mappa (riferimento)
├─ tools/
│  ├─ pista_percorso.py   IL PERCORSO: passaggi -> gioco/pista/percorso.json + tools/anteprima_pista.png
│  ├─ prepara_auto.py     LE MACCHINE: i modelli di auto/ (una per cartella) -> gioco/modelli/auto/<id>.glb
│  │                      + misure in tools/auto_misure.json (Blender in background; --foto = foto di prova in shots/)
│  ├─ ritaglia_mappa.py   la mappa grande di Mauro of Duty ritagliata intorno alla pista, carreggiata sgombra
│  │                      (auto parcheggiate, pali, panchine... tolti) -> gioco/mappa/bari_pista.glb
│  ├─ facciate_foto.py    FACCIATE DALLE FOTO: gli screenshot di map/ raddrizzati e puliti -> gioco/facciate/*.webp
│  ├─ facciate_foto9.py   lo stesso per le foto 9.x (Piazza Mercantile, portico della Vallisa, travertino), senza OpenCV
│  ├─ facciate_chiurlia.py  lo stesso per Largo Chiurlia, Strada Palazzo dell'Intendenza e Palazzo del Governo (foto libere)
│  ├─ facciate_murat.py   lo stesso per Piccinni, ex mercato del pesce, Palazzo Diana, Via Sparano, Via Calefati, Via Cognetti
│  ├─ facciate_corso.py   CORSO VITTORIO EMANUELE: un palazzo = una funzione, disegnata con disegna_facciata.py (niente foto)
│  ├─ strada_texture.py   LA STRADA: grana e usura dell'asfalto, crepe, buche, tombini... -> gioco/pista/strada_*, difetti*
│  ├─ cielo.py            IL CIELO: foto a 360 gradi di Poly Haven (cielo_hdr/, non va su GitHub) -> gioco/pista/cielo_*.webp
│  ├─ citta_viva.py       legge bari_pista.glb -> gioco/pista/citta.json (lampioni, finestre) e citta_suolo.png (ombra ai piedi dei muri, quote)
│  ├─ anteprima_pista.png la pista vista dall'alto (transenne, tifosi, partenza): GUARDALA dopo ogni modifica
│  └─ quote_suolo_pista.npz  quote del suolo lette dalla mappa grande (cache, si rifà da sola)
└─ gioco/                 PROGETTO GODOT
   ├─ project.godot, main.tscn (vuota: tutto da codice), avvio.tscn (scena principale: aggiornamento, poi main.tscn)
   ├─ pista/percorso.json la pista (la scrive pista_percorso.py: non toccarla a mano)
   ├─ pista/atmosfera_*.json  luce, cielo, foschia, bagliore e bagnato: _sole = GIORNO, _notte, _pioggia
   ├─ mappa/              bari_pista.glb (151 MB, NON va su GitHub); il vecchio atmosfera.json lì dentro NON si usa più (lasciato
   │                      uguale apposta: se la cartella cambia, gli amici riscaricano 175 MB)
   ├─ facciate/           facciate e pavimento veri dalle foto (.webp) + facciate.json (su quali muri, balconi): va su GitHub
   ├─ modelli/            persone in .glb (copiate da Mauro of Duty) e le macchine in modelli/auto/<id>.glb
   ├─ textures/persone/   ritagli delle foto (copiati da Mauro of Duty)
   └─ scripts/
      ├─ config.gd        TUTTI i numeri: gara, guida, bot, telecamere, rete, tifosi, livelli di collisione
      ├─ main.gd          regia: menu → caricamento pista e mappa → gara; tasti; opzioni da riga di comando
      ├─ input_setup.gd   tasti e joypad
      ├─ camera_gara.gd   telecamere ESTERNA e DRONE (C per cambiare, Q guarda dietro)
      ├─ audio_motore.gd  rumore del motore fatto da codice
      ├─ audio_effetti.gd stridio delle gomme, botte, bip del semaforo (da codice)
      ├─ auto/effetti.gd  segni delle gomme sull'asfalto, fumo, scintille negli urti
      ├─ dati/macchine.gd le macchine (dati puri: velocità, accelerazione, sterzo, misure) e i colori
      ├─ auto/auto.gd     la macchina: fisica arcade (sterzo a bicicletta, derapata, nitro, urti), rete
      ├─ auto/modello_auto.gd  aspetto: .glb da Blender se c'è, se no la Opel Agila fatta da codice
      ├─ auto/bot.gd      il pilota del computer (traiettoria, frenate, sorpassi, vicoli, si sblocca)
      ├─ pista/pista.gd   transenne, muri dei vicoli, partenza (scacchi, griglia, portale col semaforo); dove sei
      ├─ pista/mappa.gd   carica bari_pista.glb: collisioni del suolo e delle facciate (per la telecamera), luce
      ├─ pista/facciate.gd  monta le facciate dalle foto sui muri della mappa (balconi e pluviali in 3D)
      ├─ pista/strada.gd  asfalto vero (shader) e difetti della strada (crepe, rattoppi, buche, tombini, olio...)
      ├─ pista/materiali.gd  shader della città: muri sporchi, suolo, foto delle facciate, chiome, mare; funzione unica del BAGNATO
      ├─ pista/atmosfera.gd  IL CIELO (GIORNO / NOTTE / PIOGGIA): cielo, sole, foschia, colori; su ALTO SSAO, SSR, nebbia volumetrica
      ├─ pista/luci.gd    lampioni (aloni, coni, luci vere vicino alla telecamera), luci appese tra i palazzi, finestre accese, banchi di foschia bassa
      ├─ pista/pioggia.gd righe di pioggia intorno alla telecamera
      ├─ pista/vissuto.gd città vissuta: cavi, cassonetti, sacchi, cartelli storti, manifesti, foglie (MultiMesh)
      ├─ auto/carrozzeria.gd  shader della vernice: trasparente, scaglie, polvere, graffi col danno, gocce
      ├─ ui/lente.gd      l'obiettivo: sfocatura di velocità ai bordi, vignettatura, grana, gocce
      ├─ qualita.gd       preset grafici BASSO / MEDIO / ALTO
      ├─ pista/tifosi.gd  tifosi e bandiere biancorosse (MultiMesh animate da shader)
      ├─ pista/arredo_gara.gd  cartelli a frecce nelle curve strette, pile di gomme nei tornanti, striscioni
      ├─ gara/gara.gd     griglia, semaforo, giri, tempi, classifica, fine gara
      ├─ gara/rete.gd     multiplayer in rete locale: ospita / unisciti, stanza d'attesa, faro per trovare le partite
      ├─ gara/salvataggi.gd  impostazioni, record del giro e della gara, storico (user://mauro_cars.json)
      ├─ ui/hud.gd        interfaccia in gara: posizione, giri, tempi, minimappa, contachilometri, nitro, classifica
      ├─ ui/menu.gd       menu: prima solo l'AUTO, poi GIOCA OFFLINE / GIOCA ONLINE; riquadro grande per entrare dall'amico
      ├─ ui/pulsante.gd   i pezzi del menu disegnati col codice (voci, valori < 3 >, freccia, ingranaggio, coppa, riquadro)
      ├─ ui/stile.gd      caratteri, colori e scritta al neon del menu
      ├─ ui/vetrina.gd    la macchina scelta che gira nel buio (prima schermata)
      └─ actors/, data/   personaggi e loro aspetto, COPIATI da Mauro of Duty (StanzaFPS/scripts/...)
```

## Convenzioni

- **Scala 1:1**, metri veri. Coordinate del gioco: `x` = est, `z` = **−nord**, `y` = su (come Mauro of Duty).
  Nei file Python e in `percorso.json`: `x` est, `y` nord.
- **Collisioni** (`config.gd`): `LAYER_SUOLO` (strade e piazze, le macchine ci appoggiano 4 raggi),
  `LAYER_TRANSENNE` (transenne e muri dei vicoli), `LAYER_AUTO`, `LAYER_PALAZZI` (facciate: solo la telecamera).
  Le macchine NON urtano i palazzi: il bordo è sempre la transenna, o la collisione del muro nei vicoli.
- Le macchine stanno sullo **strato grafico 2**, così la vernice della linea di partenza (Decal) non le colora.
- **Script**: niente `class_name`, si usa `const Nome := preload("res://scripts/...")`. GDScript tipizzato:
  `var x := qualcosa` dà errore se `qualcosa` è un Variant (elementi di Array/Dictionary): scrivi il tipo.
- Personaggi (`actors/`, `data/`) e modelli delle persone sono **copie** di Mauro of Duty: se lì cambiano,
  ricopiali (stessi percorsi sotto `scripts/` e `modelli/`).

## Dove cambiare cosa

| Voglio… | File | Come |
|---|---|---|
| Cambiare il giro (strade, curve) | `tools/pista_percorso.py` | lista `PASSAGGI` (metri x est, y nord; coordinate con `python ../StanzaFPS/tools/mappa_cerca.py NomeVia`); `"dritto": True` = ci si arriva in linea dritta (piazze), `"liscio": 0.3` = curve meno arrotondate, `"vicoli": True` = valgono anche le vie pedonali, `"larga": (sx, dx)` = lì la pista è larga tanto (metri dal centro alla transenna, piazze); `PARTENZA` = dove sta la linea del VIA. **Per correggere un pezzo solo** `--tratto=x0,x1,y0,y1` (rettangolo in metri, un pezzo di pista solo, senza la partenza): il resto del giro resta uguale punto per punto (se no i punti scorrono e si spostano di poco anche le case dei vicoli con le facciate vere). Poi i due comandi qui sotto e GUARDA `tools/anteprima_pista.png` |
| Transenne più larghe o più strette | `tools/pista_percorso.py` | `LARGA_MIN/MAX`, `MARCIAPIEDE`, `MARGINE_PALAZZI`, `STRETTA_MIN`, `SVASATURA` (quanto in fretta la transenna rientra davanti a un ostacolo); muri dei vicoli `MURO_MIN`, `MURO_STACCO`, `VICOLO_MEZZA` (metà larghezza minima: le case si spostano in `ritaglia_mappa.py`, quanto si allarga intorno `CEDE`/`SIGMA`); oggetti "di suolo" da togliere dalla carreggiata `SGOMBRA` in `ritaglia_mappa.py` |
| Salti (rampe) | `tools/pista_percorso.py` + `config.gd` | `SALTI`: muro da scavalcare (due punti), `davanti` (metri tra muro e bordo della rampa), `lunga`, `alta`; in config `SALTO_PENDENZA` (da che pendenza si decolla), `SALTO_CURVA` (forma della rampa), `ATTERRA_BOTTA`; rampa e collisione in `pista.gd _rampe`, quota `quota_salto` (ci appoggiano anche le transenne); il volo in `auto.gd _suolo` |
| Palazzi lisci lungo la pista (dove esce dall'area di Mauro of Duty) | `../StanzaFPS/tools/mappa/zone/largo_adua.py` | `CORRIDOI_FACCIATA` = linee del centro della pista; facciata solo sui muri che si vedono (`muri_corridoio` in `palazzi.py`): tutti i dettagli entro `CORRIDOI_FACCIATA_LARGO` m, finestre e balconi fino a `CORRIDOI_FACCIATA_VISTA`. Se il giro cambia ed esce altrove, aggiungi la linea. Poi `blender.exe -b --factory-startup --python tools/blender_mappa.py -- --zona=largo_adua --esporta --niente_render` (da `StanzaFPS`, ~75 s), `python tools/ritaglia_mappa.py` e `--import` |
| **Facciate VERE dalle foto** (screenshot raddrizzati sui palazzi, SENZA Blender) | `tools/facciate_foto.py` + `gioco/facciate/facciate.json` + `scripts/pista/facciate.gd` | richiesta dell'utente: la foto diventa la texture del palazzo giusto, balconi in 3D davanti. Fatto con `map/3.png`: imbocco di Strada Vallisa da Piazza Mercantile (casa rosa, casa gialla, casa color pesca; prima c'era un muro cieco) e con `map/2.1.png` (`foto21`): i due palazzi in fondo a Piazza del Ferrarese (fronte del palazzo d'angolo e palazzo lungo con l'orologio dalla foto; gli altri lati COMPOSTI coi pezzi del fronte), e con `map/2.png` (`foto2`): il lato delle case bianche (botteghe basse con la terrazza e la siepe, casa alta, casa rosa, casa bianca coi vasi sul tetto; un pezzo per ogni spigolo della pianta, `CASE2`; vetrine del bar e fianchi in calce INVENTATI), e con `map/7.png` (`foto7`): il palazzo giallo d'angolo di Strada Vallisa (lato lungo sulla traversa col piano terra vero, spigolo smussato, i due tratti sul vicolo COMPOSTI coi pezzi della foto) e la fine del Paglionico (`paglionico_est`: pietra e finestre da `map/5.png`, portone ad arco ridisegnato). Se il palazzo della mappa è più ALTO del vero: `abbassa` in facciate.json (pianta, `da`/`a` quota, `pulisci`, `margine`); se è più BASSO: `volumi` (corpo e tetto dietro la facciata); pezzi vecchi da togliere interi: `via`. Passi: (1) punto di scatto dal cono di `map/plan1 dettagli.png` (la punta è chi guarda) e `tools/scorcio_camera.py`; (2) nella foto i 4 spigoli della facciata -> `raddrizza()`; (3) via piante, persone, segnaposto di Maps copiando pezzi puliti della stessa foto (`incolla`, `fondi` = prende il tono intorno, `muro_da` intonaco, `conci` pietra); (4) il muro in `facciate.json` (`a` = spigolo sinistro guardando il muro, `b` destro: li dà `tools/scorcio_muri.py`), balconi, cornici sporgenti (`cornici`) e pluviali in metri, colori `ferro`/`pietra`, `trasparente` = sagoma ritagliata. Il muro vero può sporgere più di quanto dica la lista (case spostate da `allarga`): se spunta una striscia del palazzo vecchio, sposta lo spigolo in fuori. Palazzi piccoli nella foto: `nitida()` ingrandisce, `raddrizza_punti()` usa anche le cornici; `--solo=2|3|7|21|pavimento` rifà una foto sola; `giu` in facciate.json toglie anche zoccoli e stipiti che partono sotto la strada; intonaco pulito `liscia()`. `facciate.gd` al caricamento toglie finestre e balconi vecchi davanti a quel muro (`togli`) senza toccare il .glb. Poi `--import` e, per le texture nuove, nel `.webp.import` `compress/mode=2`, `mipmaps/generate=true`, di nuovo `--import`. Guarda con `--prova=60 --viste=...`. Luminosità `FACCIATE_LUCE` |
| Facciate delle foto 9.x (Piazza Mercantile, portico della Vallisa, travertino col CAF) | `tools/facciate_foto9.py` + `gioco/facciate/facciate.json` | richiesta dell'utente. Come la riga sopra ma SENZA OpenCV (numpy, scipy, Pillow). `map/9.0.png` = palazzo dietro la Colonna Infame (`mercantile_colonna`, `_sx`; `_ovest` = lato lungo COMPOSTO con gli stessi pezzi); `9.1` = palazzo in pietra e palazzo giallo ai lati della strada con l'arco (`mercantile_pietra`, `mercantile_giallo`; i lati `_strada` COMPOSTI; il giallo si ripete dopo 25 m, serrande ad arco copiate da quella vera, e in mappa scende da 20 a 15 m con `abbassa`, `filo` = toglie anche il parapetto che sporge); `9.3` = portico a tre archi (`vallisa_portico`, cancelli e muro sopra COMPOSTI); `9.4` = primi 10 m del palazzo d'angolo di Strada Vallisa (`vallisa_travertino`: piano terra vero, piani alti COMPOSTI). `--grezze` = foto raddrizzate con la griglia in pixel in `map/calibra/`. Gli spigoli `a`/`b` vanno presi dal MURO della mappa (non dal parapetto, che sporge 12 cm), allungati di `stacco` agli angoli in fuori: se no spunta una striscia del palazzo vecchio |
| Largo Chiurlia, Via Petrone, Strada Palazzo dell'Intendenza, Palazzo dell'Economia, Palazzo del Governo | `tools/facciate_chiurlia.py` + `gioco/facciate/facciate.json` | richiesta dell'utente. Foto a licenza LIBERA di Wikimedia Commons in `map/chiurlia/` (CC BY-SA 4.0: autori in `FONTI.md` e `gioco/facciate/CREDITI.md`, citati anche nelle note della Release: se aggiungi una foto aggiorna tutti e tre; Street View nel browser integrato resta nero). Veri: palazzo ad archi, metà destra e portale del Palazzo del Governo (la sinistra ripete la destra), Palazzo dell'Economia, piano terra delle due case all'imbocco. COMPOSTI: `chiurlia_lato`, `chiurlia_sud`, `intendenza_lato`, piani alti, casa arancione e a piastrelle. `basolato()` = pietra lavica nera della via (`pavimento_basole`, si ritaglia le lastre da sola). `--grezze` = raddrizzate con la griglia |
| Teatro Piccinni, ex mercato del pesce, Rinascente, Palazzo Diana, Via Calefati 1-11, Palazzo Atti e Marroccoli, Acquedotto; palazzi di Via Sparano e Via Calefati | `tools/facciate_murat.py` + `gioco/facciate/facciate.json` | richiesta dell'utente ("più simile a Street View"). Foto LIBERE in `map/murat/` (CC BY-SA 4.0, autori in `FONTI.md`, `gioco/facciate/CREDITI.md` e `NOTE` di `crea_exe.py`: aggiornare tutti e tre). Una funzione per palazzo; `Foglio` = ritocchi con le coordinate lette da un'anteprima (`copia`, `piede` = via le auto in basso), `sopra` + `sagoma` = pezzo sopra il tetto ritagliato (timpano del Piccinni, scritta LA RINASCENTE). Al loro posto vero: quelli nominati qui; lati e piani nascosti da alberi e auto sono COMPOSTI. NON al loro posto: `argiro`, `stoppelli`, `corso22` (e `marroccoli` riusato) sono palazzi veri di Bari messi sulle case senza foto di Via Sparano e Via Calefati (nel json il nome dice "di un'altra via"), `_basso` = con meno piani, `"tinta": [r,g,b]` = lo stesso palazzo con un altro intonaco. Se arriva la foto vera di una casa, cambia solo quella voce. `--solo=nome` rifà un gruppo, `--grezze` = raddrizzate con la griglia |
| **Corso Vittorio Emanuele**: palazzi, balconi, ombrelloni, edicola | `tools/facciate_corso.py` (+ `disegna_facciata.py`) | richiesta dell'utente ("non si riconosce bene"). Le facciate sono DISEGNATE guardando Street View: i pixel di Google NON si mettono nel gioco (è pubblico su GitHub). `MURI` = funzione, spigoli a/b (a = sinistra guardando il muro) e quote; `Muro.finestra/negozio/portone/cornice/balcone`, ombre calcolate dalle sporgenze in `finisci()`. Lo script riscrive da solo le righe "Corso VE" di `facciate.json` (muri, `abbassa`, `volumi`, `ombrelloni`): non ritoccarle a mano. `balconate` = solette vere + ringhiera con l'immagine `corso_ringhiere.webp` (`_balconate` in `facciate.gd`, due disegni in tutto); `ombrelloni` toglie i chioschi inventati della mappa e mette i dehors; `luci` = vetri che si accendono con la pioggia: dopo ogni modifica di `facciate.json` rifare `python tools/citta_viva.py` (se no restano finestre accese in aria sopra i palazzi abbassati). Il civico 22 è la foto libera `corso22`. Il palazzo arancione (n. 396) su Street View è sfocato su richiesta: lasciarlo generico. Poi `--import`, `compress/mode=2` e `mipmaps/generate=true` nei `.import` nuovi, di nuovo `--import` |
| **Asfalto e difetti della strada** | `tools/strada_texture.py` + `pista/strada.gd` + `config.gd` | richiesta dell'utente (lista grafica, punti 3 e 4). Shader `ASFALTO` sui materiali `strada`, `parcheggio`, `strisce` della mappa (tabella `NUOVO`): grana, macchie larghe, scie delle ruote, sporco ai bordi, usura agli incroci letti da `strada_usura.webp` (la città dall'alto, 0,25 m a pixel; incroci e fermate veri da `mappe/largo_adua/mappa.json`). Il colore base è FREDDO apposta: il sole caldo e AgX lo fanno marrone. Difetti = pezzi sottili appoggiati al suolo (NON Decal: nel renderer Mobile sono al massimo 8 per pezzo), riquadri della tavola 4 x 4 `difetti.png`; sempre uguali per tutti (`SEME`), quanti: `DIFETTI_QUANTI`, `BUCHE_OGNI`, `TOMBINI_OGNI`. Buche e tombini fanno ballare la CARROZZERIA (`auto.gd _inclina`, `BUCA_*`, `MOLLA_*`): solo grafica, la guida non cambia. Se cambia la pista: `python tools/strada_texture.py --solo=usura` e `--import`. I `.import` di queste texture hanno `mipmaps/generate=true` (difetti e usura `compress/mode=2`, rilievo anche `high_quality`). Prima/dopo: `--strada_vecchia`; dove sono le buche: `--dove` |
| **Preset grafici** (BASSO, MEDIO, ALTO) | `config.gd` `GRAFICA` + `qualita.gd` | menu OPZIONI -> GRAFICA (`--grafica=alto`): risoluzione, bordi lisci, ombre, asfalto, distanza dei difetti. SSR, luce volumetrica, TAA e SSAO vogliono il renderer Forward+: solo su ALTO, e scegliendolo il gioco si RIAVVIA da solo (`main.gd cambia_motore`, `Qualita.motore`). Misurato sulla Intel UHD 770 (28/12/2026, gara di 20 s): MEDIO sole 66, pioggia 51 a 0.85 e 68 a 0.70 (la risoluzione scende da sola); BASSO pioggia 113; ALTO a 0.67 sole 40, pioggia 31. GT 710 a 1080p: MEDIO 19, BASSO 49 / 45 (muri nuovi sì, asfalto semplice). Col bagliore, GT 710 a 1080p e risoluzione ferma a 0.50: giorno 46, notte 41 |
| Scheda video e grafica automatica (PC con due schede) | `config.gd` `SCHEDE_LENTE`, `FPS_*` + `main.gd` `_grafica_automatica`, `_scheda_giusta`, `_alleggerisci`, `_segna_fluidita` | si resta sulla scheda del MONITOR: disegnare sulla Intel col monitor attaccato alla GT 710 andava sotto i 15 FPS (segnalato dall'utente, sul desktop invisibile NON si vede: lì la Intel fa 56). Finché il giocatore non tocca GRAFICA nel menu (`grafica_scelta`) decide il gioco: BASSO sulle schede lente, MEDIO sulle altre; in gara, sotto 40 FPS alla risoluzione minima per 6 s, passa da solo a BASSO e se lo ricorda per quella scheda. Alla fine di ogni gara scrive nel log "fluidità: ... FPS medi" e li salva (`schede`): se su una scheda lenta sono meno di 30, all'avvio dopo prova l'altra (`--gpu-index 1`) e poi tiene la migliore |
| **Pavimento delle piazze** (lastre vere dalla foto) | `tools/facciate_foto.py` `pavimento()` + `gioco/facciate/facciate.json` "pavimenti" + `facciate.gd _pavimento` | richiesta dell'utente (il vecchio foglio "Ferrarese basolato" di Bari vecchia lasciava spuntare triangoli chiari e finiva tagliato). Le lastre di `map/2.1.png` rimesse in file in un quadrato di 9,6 m che si ripete; in gioco si ricopiano gli STESSI triangoli del suolo dentro la `pianta` (alzati di `alto`), quindi non può spuntare niente; i triangoli coperti si tolgono dalla grafica, le collisioni restano. Zone: Piazza del Ferrarese fino alla Muraglia (`gradini` = i gradoni rivestiti) e Strada Vallisa con la traversa. Per un'altra strada aggiungi una voce con la sua `pianta` (non sovrapposta alle altre, bordi contro i palazzi), `bussola` = verso delle file, `luce` |
| Giri, bot, posti, semaforo, griglia | `config.gd` | sezione "gara" (`GIRI`, `BOT`, `POSTI`, `SEMAFORO_*`, `GRIGLIA_*`) |
| Come guidano le macchine | `config.gd` + `dati/macchine.gd` | uguali per tutte in config (aderenza, sterzo, nitro, urti: `STERZO_PRESA` = quanto il muso può girare oltre la tenuta delle gomme, `URTO_PERDITA`/`STRISCIA_ATTRITO` = quanto costa una botta o strisciare); per macchina in `macchine.gd` (vel_max, accel, freno, sterzo, misure) |
| Nuova macchina / macchina dell'utente da Blender | `auto/<marca>/<nome>.glb` + `tools/prepara_auto.py` + `dati/macchine.gd` | un blocco in `AUTO` di prepara_auto.py (file, `avanti` = dove guarda il muso appena importato, `lunghezza` o `scala`, materiali `vernice`/`freni`/`fari`), poi `"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup --python tools/prepara_auto.py -- --solo=<id> --foto` e GUARDA `tools/shots/auto_<id>_*.png`. Lo script trova da solo le 4 ruote, unisce il resto, alleggerisce sopra `triangoli`. Modello in un pezzo solo, con le facce staccate (Cybertruck): `ruote_mat` = materiale delle gomme, le ruote si trovano da lì. Poi copia un blocco in `macchine.gd` coi numeri di `tools/auto_misure.json` (`numero`: "tetto" o "no" se la livrea ha già il suo) e `--import`. **Nel gioco solo le macchine "in vista" in `auto/`, una per cartella, e si chiamano COME LA CARTELLA** (nomi dell'utente, non inventarne altri: PARENTE AGILE = Agila Tigre 18 Fluo, BROKSVAGEN = F40 Nera 11, CORSARA MAURILLO = Corsara Neon, JSNTRUCK = Cybertruck leopardato; id = cartella in minuscolo: `parente_agile`, `broksvagen`, `corsara_maurillo`, `jsntruck`): le versioni vecchie in `old/` e `oldcar/` NON si usano (richiesta dell'utente). Se l'utente aggiorna una macchina, rifai quella e togli la vecchia (voce in AUTO, in macchine.gd e i file `gioco/modelli/auto/<id>*`). **Lunghezza massima ~4,7 m**: nei vicoli la pista è larga ~5 m e una macchina più lunga si incastra e finisce oltre i muri (il Cybertruck vero è 5,68 m: rimpicciolito; la Corsara ×0,62). Prova: `--prova=300 --giri=1 --macchina=<id>`, nessun "FUORI PISTA" |
| **Modello Blender di una macchina (a mano)** | `gioco/modelli/auto/<id>.glb` | muso verso −Z, ruote alla quota del suolo; pezzi `RuotaAS RuotaAD RuotaPS RuotaPD` (girano e sterzano), `Sedile` (vuoto dove si siede il pilota), materiali `vernice` (prende il colore scelto), `freni` e `fari` (si accendono). Se il file c'è, `modello_auto.gd` usa quello al posto della Agila da codice |
| Scia e danni | `config.gd` + `auto/auto.gd` + `ui/hud.gd` | sezione "scia e danni": `SCIA_*` (dietro un'altra macchina entro `SCIA_DIST` m: velocità max e accelerazione in più, scritta SCIA sul contachilometri). DANNI (richiesta dell'utente: devono far guidare piano come nella realtà): ogni botta oltre `DANNO_SOGLIA` m/s (velocità CONTRO l'ostacolo: di striscio poco) toglie da `DANNO_MIN` (1%) a `DANNO_MAX` (30%, a `DANNO_PIENO` m/s = velocità massima), curva `DANNO_CURVA`; in un tamponamento chi tampona prende tutto, chi è tamponato `DANNO_TAMPONATO` (30% -> 3%); la velocità massima scende della stessa percentuale, mai sotto `DANNO_VEL_MIN` (oltre il 90% pianissimo); non si aggiusta fino alla fine della gara; i bot ne prendono `DANNO_BOT`. In `auto.gd` `danno_botta`, `rompi(forza, parte)`, `fattore_vel` (lo usa anche `bot.gd`); riquadro STATO AUTO in alto a destra (macchina vista dall'alto con crepe, % sana, scritta "-12%" a ogni botta) in `hud.gd _danni`; sotto, in piccolo, la % sana delle ALTRE macchine (`_danni_altri`: posizione, pallino come nella minimappa, niente nomi; richiesta dell'utente) |
| Freccia sull'amico in rete (niente nomi in gara) | `ui/hud.gd` `_frecce_amici` + `config.gd` | richiesta dell'utente: in gara NIENTE nomi (né sopra le macchine, né accanto ai distacchi, né sulla minimappa; solo il nome dell'AUTO in classifica) e una FRECCIA ROSA sull'auto degli amici in rete (`peer` != 0), mai sui bot. Si vede anche dietro i palazzi; se l'amico è fuori dallo schermo sta sul bordo e punta verso di lui. Numeri `FRECCIA_*`. Un'altra macchina più vicina di `AUTO_TRASPARENTE` m alla telecamera diventa trasparente (`auto.gd _process`) |
| Bot più forti o più deboli | `config.gd` | `BOT_DIFFICOLTA` (curva, vel, frena, nitro), `BOT_GUARDA`, `BOT_VICOLO_*`, `BOT_FILA` (nei vicoli stanno in fila a questa distanza, `bot.gd _chi_davanti`); bot "elastici" (più piano se molto avanti, più forti se molto indietro): `ELASTICO_*`, in `gara.gd _elastico` |
| Aiuti al giocatore | `config.gd` + `gara/gara.gd` | `AIUTO_BLOCCATO` (scritta "PREMI R"), `AIUTO_FUORI` (fuori pista di tanto: torna da solo), in `_aiuta`; distacco da chi ti sta davanti/dietro in `ui/hud.gd _distacchi` |
| Telecamere | `config.gd` + `camera_gara.gd` | `CAM_*` (esterna; `CAM_SEGUE_STRADA` = in derapata guarda dove va la macchina), `DRONE_*`; tremolio alle botte `CAM_TREMA`/`CAM_TREMA_SOGLIA` (solo botte nuove e forti, onda morbida: prima tremava a caso a ogni fotogramma anche strisciando le transenne) |
| Tifosi | `config.gd` + `pista/tifosi.gd` | quanti (`TIFOSI_*`); dove li mette `pista_percorso.py` (dove dietro la transenna c'è spazio) |
| Partenza, portale, semaforo | `pista/pista.gd` | `_partenza()`, `semaforo()` |
| Cartelli a frecce, pile di gomme, striscioni | `config.gd` + `pista/arredo_gara.gd` | quali curve (`FRECCE_CURVA`, `GOMME_CURVA`: 1/raggio), `STRISCIONI_OGNI`; scritte in `SCRITTE` (inventate, niente marchi veri) |
| Segni delle gomme, fumo, scintille | `config.gd` + `auto/effetti.gd` | sezione "effetti" (`SEGNI_*`, `FUMO_*`, `SCINTILLE_*`); valgono anche per le macchine degli amici (la derapata si calcola da come si spostano) |
| Suoni (motore, stridio, botte, semaforo) | `audio_motore.gd`, `audio_effetti.gd` | tutto da codice (AudioStreamGenerator), volume unico nelle OPZIONI |
| Scritte in gara (VIA, giro, SORPASSO, distacco dal giro migliore) | `gara/gara.gd` | `messaggio.emit(...)`: `_giro_fatto`, `_annuncia_posizione`; le disegna `ui/hud.gd` |
| **Cielo: GIORNO, NOTTE o PIOGGIA** (luce, cielo, foschia, colori, bagliore, bagnato, buio) | `gioco/pista/atmosfera_sole.json` (GIORNO), `atmosfera_notte.json`, `atmosfera_pioggia.json` + `pista/atmosfera.gd` | richieste dell'utente (lista grafica, punti 1, 2, 5, 6, 7; poi la NOTTE e un bagliore leggero). Menu GIOCA OFFLINE o OPZIONI -> CIELO, o `--tempo=notte`; nei salvataggi la chiave è `tempo` (il vecchio "SOLE" diventa "GIORNO" da solo). **Bagliore** (alone sulle cose chiare, in tutti i preset: sulla GT 710 costa 1-2 FPS): `bagliore` = forza, `bagliore_soglia` = da che chiarezza parte, `bagliore_velo` = alone su tutta l'immagine. Di notte il cielo (stelle, luna) è disegnato da `tools/cielo.py --solo=notte`; se cambi `sole_gradi` della notte (la luna) rifallo. Si cambia a mano, si vede alla gara dopo; ogni chiave è spiegata nel `_note`, quelle che mancano sono in `BASE`. `bagnato`, `pioggia`, `notte`, `luce_foto` sono parametri GLOBALI degli shader, aggiunti da codice (project.godot non si tocca). La guida è IDENTICA: la pioggia è solo grafica (e fruscio in `audio_effetti.gd`). Altro cielo: `CIELI` in `tools/cielo.py`, poi `--import` |
| Strada bagnata, pozzanghere, muri sporchi | `pista/materiali.gd` | `bagna(...)` = pozzanghere, cerchi delle gocce, riflesso (lo usano asfalto, suolo e piazze); `MURO` = colature, umido in basso, intonaco scrostato (`SCROSTA` = quanto, per materiale); `DOGHE`/`LASTRE` = stecche di serrande e persiane, lastre dei marciapiedi in metri. I riflessi vengono dalle sonde (`main.gd _metti_sonde`, ogni `SONDE_OGNI` m) e su ALTO anche da SSR |
| Lampioni, luci appese, finestre, insegne e vetrine accese, foschia bassa | `pista/luci.gd` + `materiali.gd` + `config.gd` | si accendono con `notte` dell'atmosfera (NOTTE e PIOGGIA); foschia bassa solo dove `banchi` è 1; dove la mappa non ha lampioni `_lanterne` li appende a un cavo tra i palazzi o al muro (`LANTERNE_OGNI`); insegne e vetrine: `_accendi` in `materiali.gd`; `LAMPIONE_LUCE`, `FINESTRE_ACCESE`, luci vere solo le più vicine (`lampade` del preset). Posti in `citta.json`: rifare `python tools/citta_viva.py` e `--import` se cambiano mappa o pista |
| Città vissuta (cavi, cassonetti, foglie, cartelli) | `pista/vissuto.gd` + `config.gd` `VISSUTO` | solo grafica, nessuna collisione, sempre uguale per tutti; fino a che distanza si vedono: `vissuto` del preset |
| Vernice, polvere e graffi delle macchine | `auto/carrozzeria.gd` + `config.gd` `POLVERE` | i graffi crescono col danno (`modello_auto.gd danno`) |
| Effetti dell'obiettivo | `ui/lente.gd` + `config.gd` `LENTE_*`, `CAM_STRADA` | solo in gara, sotto l'HUD |
| Quanto costa un effetto | `--senza=lente,sonde,vissuto,bagliore,lampade,gocce,banchi,msaa,muri,asfalto,ombre` | con `--prova` e `--disable-vsync`: FPS con e senza |
| Interfaccia in gara | `ui/hud.gd` | tutto disegnato in `_draw()`: in alto a sinistra posizione e tempi; minimappa, contachilometri e stato auto in **stile NEON** (richiesta dell'utente: nero + luci al neon, ombre per la profondità; colori `NEON_*` in cima, righe con `_neon`/`_neon_arco`/`_neon_punto`): in alto a destra STATO AUTO (`_danni`: solo la macchina vista dall'alto, contorno verde -> rosso, % sana sotto), in basso a sinistra la MINIMAPPA SENZA SFONDO, inclinata in prospettiva (`_minimappa`: tu freccia verde, amici rosa, bot arancio, col numero della posizione), in basso a destra contachilometri piccolo e nitro |
| Fluidità (schede video deboli, la GT 710 di casa) | `config.gd` + `main.gd` + `pista/mappa.gd` | `QUALITA_AUTO`/`QUALITA_FPS` e la `scala` del preset GRAFICA: in gara la risoluzione 3D scende da sola se gli FPS calano (`main.gd _process`); dettagli che spariscono da lontano in `VICINI` di `mappa.gd`. Misurato: da 27-35 a 40-57 FPS |
| Menu | `ui/menu.gd` (+ `ui/pulsante.gd`, `ui/stile.gd`, `ui/vetrina.gd`) | deve restare SEMPLICE, tutto al centro (richieste dell'utente). PRIMA schermata (`garage`) = SOLO l'auto e il suo nome sotto, nient'altro: sinistra/destra cambiano auto (col mouse compaiono due freccette ai lati), INVIO o clic = avanti. `principale` = solo GIOCA OFFLINE / GIOCA ONLINE, in alto a destra coppa (record) e ingranaggio (opzioni). OFFLINE = titoletto piccolo grigio, GIRI, BOT, CIELO, PARTI. ONLINE = CREA PARTITA, IP e il riquadro grande che si accende quando un amico ha creato la partita (`_riempi_stanze`). STANZA = le auto di chi c'è, chi ospita sceglie giri e bot e preme PARTI. Indietro = freccia in alto a sinistra (o ESC; tabella `INDIETRO`). NON ci sono: nome del giocatore, "cambia auto", ESCI (si chiude con la X). Il colore delle luci è quello dell'auto scelta (`neon` in `dati/macchine.gd`); rosa = l'amico, ovunque (`Stile.AMICO`). Una funzione per schermata (`_schermata_...`; `mostra(nome)` le apre), pezzi con `_voce`, `_valore`, `_icona`, `_titoletto`, `_nota`. Disegnato per 900 di altezza, si ingrandisce con la finestra (`_scala_finestra`, solo nel menu) |
| Invito (un amico crea la partita) | `ui/menu.gd` + `main.gd` + `ui/hud.gd` | il menu ascolta i fari (`_ascolta_fari`, anche nascosto durante le gare; in una partita lascia libera la porta 7788, se è occupata riprova ogni secondo); `invito()` = la prima partita trovata non in gara e della stessa versione. Nel menu: riquadro grande rosa in GIOCA ONLINE (clic, INVIO o E = entra) e puntino rosa accanto a GIOCA ONLINE. In una gara OFFLINE: scritta lampeggiante dell'HUD (`hud.invito`, la mette `main._invito_gara`) ed E chiude la gara ed entra (`_unhandled_input`). Si entra nella STANZA: si parte quando chi ospita preme PARTI (a gara iniziata non si entra). Prova senza finestra: una copia con `-- --ospita` e l'altra che aspetta l'invito |
| **Dare il gioco agli amici** (un .exe solo, doppio clic, si AGGIORNA DA SOLO) | `tools/crea_exe.py` + `gioco/export_presets.cfg` + `scripts/avvio.gd` | `python tools/crea_exe.py --carica` dopo ogni modifica: fa `build/MauroCars.exe` (copia di Godot + gioco attaccato in fondo, ~440 MB, script come TESTO così la versione di rete è uguale a chi gioca dalla cartella) e tre pacchetti, `gioco.pck` (script e pista, ~1 MB), `modelli.pck` (macchine e piloti, ~80 MB), `mappa.pck` (Bari, ~175 MB), più `versione.json` (impronta di ognuno). Li mette nella Release GitHub `mauro-cars-gioco` (link sempre uguale: https://github.com/fraga1111/MauroSlime/releases/tag/mauro-cars-gioco), solo quelli cambiati, `versione.json` per ultima. La scena principale è `avvio.tscn`: nell'exe (c'è `res://versione.json`) confronta la versione con GitHub, scarica i pacchetti cambiati in `user://aggiornamenti/` con una barra, li carica sopra l'exe (`load_resource_pack`) e apre `main.tscn`; senza internet usa gli ultimi scaricati. Dalla cartella non fa niente. NON si aggiornano da soli `avvio.gd`, `avvio.tscn`, `project.godot`: se cambiano, crea_exe ricarica l'exe e gli amici devono riscaricarlo. Prova in locale: `--aggiorna_da=http://127.0.0.1:8765/ --aggiorna_prova` (con `python -m http.server` sui pacchetti). `Gioca Mauro Cars.bat` scarica da lì `bari_pista.glb` se manca |
| Multiplayer | `gara/rete.gd` + `config.gd` | porta 7787 (Mauro of Duty usa la 7777), faro 7788; chi ospita guida i bot e decide giri/bot/difficoltà. La prima volta Windows chiede di consentire Godot sulla rete: Sì |
| Tasti | `input_setup.gd` | W/S gas e freno, A/D sterzo, SPAZIO freno a mano, SHIFT nitro, C telecamera, Q guarda dietro, R torna in pista, L fari, TAB classifica, ESC pausa, E entra nella partita dell'amico (quando c'è l'invito) (joypad: levetta e grilletti, A freno a mano, X nitro, Y telecamera, START pausa) |

## Comandi

Nella cartella `mauro cars` (Python con numpy e Pillow, come per Mauro of Duty):

```bash
python tools/pista_percorso.py     # rifà la pista: stampa lunghezza, punti stretti, problemi; scrive l'anteprima
python tools/ritaglia_mappa.py     # rifà gioco/mappa/bari_pista.glb (dopo ogni modifica della pista o della mappa grande)
```

**Senza la mappa grande** (`../StanzaFPS/mappe/largo_adua/largo_adua.glb` non sta su GitHub) i due comandi lavorano su
`bari_pista.glb`: le quote del suolo sono le stesse, e `ritaglia_mappa.py` la corregge sul posto (rimette le case dove
la pista è cambiata, sgombra la carreggiata nuova). La pista con cui è fatta sta scritta nel .glb; per un .glb scaricato
dalla vecchia Release serve `--fatta_con=percorso_di_prima.json`. Prima fai una COPIA del .glb: non è in git.
Se la pista cambia, `percorso.json` (git) e `bari_pista.glb` (Release) vanno pubblicati INSIEME.

`pista_percorso.py` deve finire con **0 problemi** (pezzi di pista che si toccano, punti senza suolo, salite
troppo ripide, vicoli dove la macchina non passa). Le righe "stretto" sono solo avvisi.

Controllo degli script senza aprire finestre (da `gioco/`, Godot di Mauro of Duty):

```bash
../../Godot/Godot_v4.7.2-stable_win64_console.exe --headless --path . --import   # dopo un nuovo bari_pista.glb
../../Godot/Godot_v4.7.2-stable_win64_console.exe --headless --path . --quit     # errori degli script
```

Opzioni da riga di comando (`... --path . -- <opzioni>`): `--gara` (salta il menu), `--giri=N`, `--bot=N`,
`--difficolta=FACILE|MEDIA|DIFFICILE`, `--macchina=<id>`, `--camera=drone`, `--tempo=giorno|notte|pioggia`, `--grafica=basso|medio|alto`, `--ospita`,
`--unisciti=IP`, `--prova=SECONDI` (prova automatica: anche la tua macchina la guida un bot; stampa la
classifica e "PROVA OK" o "PROVA CON PROBLEMI" con le uscite di pista, poi esce; si può lanciare con `--headless`).
La prova finisce con gli FPS MEDI; per confronti veri `--disable-vsync` (prima di `--`) e `--scala=0.85` (risoluzione ferma),
`--gpu-index 0|1` = quale scheda video. Stampa anche gli scatti (1% peggiore, fotogramma più lungo); per misurare come gioca davvero l'utente: `--resolution 1920x1080` e vsync acceso.
Con `--prova`: `--foto=5,30` (foto a quei secondi), `--foto_m=600,850` (foto quando la TUA macchina passa quei metri
di gara), `--viste=x,y,alto,bussola,inclinazione;...` (telecamera FERMA in punti della mappa: metri x est, y nord,
alto sopra il suolo, bussola 0 = nord, inclinazione negativa = in giù; `vista_01.png`... poi esce).
Foto del menu: `--menu=garage|principale|offline|online|ip|stanza|opzioni|record --shot=FILE.png` (`--invito_finto`
= un amico finto ha creato una partita); tutte insieme con `bash tools/foto_menu.sh` -> `tools/shots/menu_*.png`.
**Attenzione**: `--macchina`, `--giri`... SENZA `--prova` o `--shot` si salvano nelle impostazioni dell'utente.
In prova le opzioni (giri, bot...) valgono solo in memoria: le impostazioni salvate dell'utente non cambiano.
Prova veloce senza finestra (va più veloce del tempo vero):

```bash
../Godot/Godot_v4.7.2-stable_win64_console.exe --headless --fixed-fps 60 --path gioco -- --prova=300 --giri=1 --bot=5
```

Prova CON GLI SCREENSHOT (su un desktop invisibile; `--foto=5,30,...` = a quei secondi una
foto con la telecamera ESTERNA e una col DRONE): `bash tools/prova_foto.sh` -> `tools/shots/foglio_N.png` (tre coppie
per foglio, le fa `tools/foglio_foto.py`) e il resoconto in `tools/ultima_prova_foto.log` (FPS, disegni, classifica).

**Mai il gioco con la finestra davanti mentre l'utente lavora**: le foto si fanno solo con `prova_foto.sh` e
`foto_menu.sh`, che usano un DESKTOP INVISIBILE di Windows (`StanzaFPS/tools/nascosto.py`: niente finestre, focus o audio), mai
`--position` fuori schermo; per il resto controlli `--headless`.
