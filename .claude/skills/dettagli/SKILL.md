---
name: dettagli
description: Aggiungere alla mappa reale di Mauro of Duty (Largo Adua, Bari) il massimo dei dettagli in una zona indicata coi numeri dei palazzi ("/dettagli P112 P19", Claude prende da solo le viste da Google Earth 3D) o da una cartella di screenshot dell'utente (mappe/dettagli/<N>/ con planN.png = planimetria con frecce numerate + foto 1.png, 2.png...). Usala quando l'utente scrive "/dettagli 3", "ho aggiunto la cartella 4", "guarda dettagli 5" o manda screenshot con la posizione sulla planimetria.
---

# /dettagli — dalla cartella di screenshot ai dettagli nella mappa

L'utente prepara `mappe/dettagli/<N>/`:
- `planN.png` = ritaglio di `mappe/largo_adua/planimetria.png` con le frecce disegnate a mano e i numeri;
- `1.png`, `2.png`... = screenshot di Street View presi dal punto della freccia con lo stesso numero.

Obiettivo: **alzare la qualità GENERALE della mappa**, non ritoccare la singola finestra. Ogni cosa che si vede nelle
foto va migliorata nel suo **generatore generico**, così migliora ovunque: se nella foto c'è un'aiuola fiorita,
diventano fiorite tutte le aiuole (`giardini.py`); se le palme hanno le foglie che ricadono, cambiano tutte le palme;
se i palazzi hanno i davanzali, li hanno tutti (`palazzi.py`). Solo i monumenti unici (teatri, chiese, palazzi
famosi) diventano `speciali/<nome>.py`, e anche lì al massimo del dettaglio. Tutto in UNA ricostruzione, poi i
confronti foto/render.
Solo estetica: NON esportare il `.glb`, NON provare il gioco, NON fare commit se l'utente non lo chiede.
Per i file della mappa vale anche `/mappa` (leggi solo il file che serve; numeri nel file della zona).

## 00. Modo più leggero: richieste A PAROLE sugli stili (niente foto, pochi token)
Prima di cercare foto chiediti se la richiesta è GENERICA ("i palazzi in C4 sono tutti uguali", "più negozi",
"P112 è liberty", "troppe macchie"): allora si cambia il **catalogo stili** e basta, senza Earth né confronti.
- Stili: `ottocento`, `liberty`, `moderno`, `anni70` (in cima a "CATALOGO STILI" in `tools/mappa/palazzi.py`:
  `stile_di`, `facciata_stile` = cose su tutto il muro, il giro delle campate = finestre e balconi).
- Quanto è probabile ogni stile: `STILI_PESI` nella zona. Uno stile per UN palazzo: `"stile": "liberty"` nella
  sua voce di `PALAZZI_RITOCCHI` (Pxx -> centro con `grep -E "^Pxx" mappe/largo_adua/planimetria_palazzi.txt`).
- Finestre, frontoni, fregi, travertino, mattoncini sono DISEGNI in `tools/mappa_insegne.py` ("CATALOGO STILI");
  quelli con l'alfa vanno in `QUADRI_TRASPARENTI` (base.py).
- Prova: `"$B" -b --factory-startup --python tools/mappa_campionario.py -- --zona=largo_adua [--stili=liberty]`
  (~20 s, un palazzo per stile, luce del giorno) -> `../mappe/largo_adua/campionario/<stile>.png`. Guarda SOLO
  quelle, ritaglia con Pillow la parte che serve. La mappa intera si ricostruisce una volta alla fine.
- Numeri casuali: le scelte nuove usano `rw` (generatore delle finestre del palazzo); non toccare le chiamate a
  `rg`/`random` già esistenti nel giro delle campate (spostano auto e alberi di tutta la mappa). La larghezza delle
  campate (3,6 m) resta uguale per tutti gli stili per lo stesso motivo.

## 0. Modo veloce: "/dettagli P112 P19" (niente cartella)
L'utente scrive solo i numeri dei palazzi della planimetria (o le caselle, es. "C4"), o delle coordinate.
1. Centri in metri da `mappe/largo_adua/planimetria_palazzi.txt` (`grep -E "^P(112|19)"`); per le caselle
   vedi `/mappa`. La zona da rifare è quella tra i palazzi indicati (+ le strade e il verde intorno).
2. Prendi tu le viste da Google Earth 3D (sezione 1b): giro a 4 direzioni sul centro della zona + viste basse sui
   fronti principali. Poi lavora come sempre (sezioni 2-5): forme, colori, dettagli, generatori generici prima.

## 1. Guarda e colloca (prima di scrivere codice)
1. Leggi `planN.png` e tutte le foto. Per ogni foto scrivi per te: cosa si vede (palazzi, negozi, arredo, strada, mare).
2. **Scala della planimetria ritagliata**: prendi due palazzi numerati visibili (Pxx), cerca i loro centri in
   `mappe/largo_adua/planimetria_palazzi.txt`, e da pixel e metri ricava la scala (di solito 2-4 px/m) e la posizione
   (x est, y nord) della punta di ogni freccia.
3. **La direzione la decide la FOTO, non il disegno della freccia**: controlla dove sono mare, palazzi noti e nomi
   delle strade scritti sull'asfalto (es. sul Lungomare il mare è a nord-est). Nelle cartelle 1 e 2 due frecce
   puntavano "a caso": il contenuto della foto ha sempre avuto ragione.
4. Coordinate e muri: `python StanzaFPS/tools/mappa_cerca.py "<nome>"` e
   `python StanzaFPS/tools/mappa_cerca.py --vicino=X,Y --raggio=30` (il raggio conta dagli SPIGOLI: per palazzi lunghi
   usa 30-40). Nomi OSM utili: teatri, mercati, chioschi hanno spesso il nome. "(stimata)" = altezza inventata:
   correggila se la foto la smentisce.

## 1b. Viste in più da Google Earth 3D (le prende Claude, nel browser integrato)
L'utente non deve fare tutti gli screenshot: Claude apre Google Earth web nel browser integrato e sposta la
telecamera dall'indirizzo. Street View di Google Maps nel browser integrato resta NERO: usare Earth 3D, anche da
vicino al suolo (inclinazione 75-85°).
- Indirizzo: `https://earth.google.com/web/@LAT,LON,10a,DISTANZAd,35y,DIREZIONEh,INCLINAZIONEt,0r`
  (LAT/LON = punto GUARDATO; direzione bussola; inclinazione 0 = dall'alto, 90 = orizzontale). Attendi ~9 s, poi screenshot.
- Da metri a gradi (origine in `mappe/<zona>/mappa.json`, Largo Adua 41.12339, 16.87617):
  `lat = 41.12339 + y / 110540`, `lon = 16.87617 + x / 83846`. Le coordinate scritte in basso negli screenshot
  dell'utente sono quelle del CURSORE, non del palazzo: usa sempre quelle della mappa (`mappa_cerca.py`).
- Bastano 6-10 viste: un giro a 4 direzioni (distanza 200, inclinazione 62) + 2-4 viste basse sui fronti
  importanti. Centinaia o migliaia di viste non servono e non si fanno (ogni vista costa tempo e contesto).
- Per il confronto: dopo il caricamento l'indirizzo diventa `@LAT,LON,QUOTAa,DISTANZAd,35y,DIREZIONEh,INCLINAZIONEt`
  = punto guardato + distanza della telecamera. Telecamera = punto guardato (in metri) arretrato di
  `DISTANZA * sin(INCLINAZIONE)` contro la direzione, quota `QUOTA + DISTANZA * cos(INCLINAZIONE) - 3`.
  Salva la vista come `streetview/NN_nome.webp` con `"NN": (x, y, direzione, 34, quota, INCLINAZIONE - 90)` in
  `CONFRONTI` (5° e 6° numero = quota della telecamera e inclinazione in gradi, negativa = verso il basso).
- **QUOTE (dislivelli: mura, piazze in salita, rampe)**: non a occhio, misurale. Vista dall'alto (`0t`, distanza
  ~350), attendi ~20 s che carichi (sotto il 100% la quota non compare), poi per ogni punto `hover` → `wait 2` →
  `zoom` sulla barra in basso a destra (`560,815,800,840`): mostra lat, lon e quota in m. La barra a volte è in
  RITARDO di un punto: usa sempre la lat/lon scritta lì (convertita in metri), non il punto su cui hai passato.
  Prendi punti su suolo libero (sopra ~12 m è un tetto) e usa quote RELATIVE (es. Piazza Mercantile ≈ 6 m su
  Earth = zero del gioco): l'errore è ±1 m, quindi più punti e una media. Muraglia misurata così (`muraglia.py`, QUOTE).

## 2. Dove mettere ogni cosa
| Cosa si vede | Dove | Come |
|---|---|---|
| Colore facciata, persiane, altezza, fascia di vetrate, baracca di legno | `tools/mappa/zone/largo_adua.py` | una voce in `PALAZZI_RITOCCHI` (`colore`, `persiane`, `h`, `vetro=(z0,z1)`, `mat`, `salta`, `moderno` = palazzo del dopoguerra con tapparelle e balconi a parapetto pieno, `coppi` = tetto a padiglione di coppi) con `punti` dentro il palazzo e una `nota` "(dettagli/N, foto K)" |
| Tipo d'intonaco/materiale delle facciate (liscio, a riquadri, vecchio con macchie, tufo) | `FACCIATE_TEXTURE` in `tools/mappa/zone/largo_adua.py` | png in `mappe/largo_adua/texture/` portato al tono medio del tufo (sennò le tinte di `FACCIATE` cambiano); ogni palazzo ne prende uno dalla posizione. Texture nuove: prima Poly Haven / ambientCG (CC0), solo il colore 1k |
| Monumento o palazzo particolare (teatro, mercato, chiesa, pergolato) | `tools/mappa/speciali/<nome>.py` + `SPECIALI` | `pianta()` + `costruisci()`, pianta da OSM per nome; `"salta": True` in `PALAZZI_RITOCCHI`. Modelli: `petruzzelli.py` (il più completo: fronte, cupola con nervature, torre scenica coi timpani, tetti a padiglione, texture sui tetti), `teatro_margherita.py` (corpi OSM, cornici, finestre ad arco riusabili con `_finestre(...)`), `sala_murat.py` (riuso), `molo_san_nicola.py` (struttura di legno + quadri) |
| Insegne, scritte, graffiti | `tools/mappa_insegne.py` | disegna da zero con Pillow; poi `quadro("nome", c, d_muro, fuori, larg, alt, z0)` |
| Banchine, ringhiere, barche, lampioni del porto | `tools/mappa/banchine.py` (`PORTO_ZONA` nella zona) | |
| Strisce, tombini, cordoli, cestini, cassonetti, segnali | `tools/mappa/strade_dettagli.py` | regole valide per tutte le strade |
| Dettagli di TUTTI i palazzi normali (zoccolo, davanzali, ringhiere, clima, vetrine, tende, insegne, tetti) | `tools/mappa/palazzi.py` | usa il generatore `rd` del palazzo, mai `random` globale |
| Aiuole verdi, fiori, palme, cespugli, fontane | `tools/mappa/giardini.py` (fontane: `FONTANE` nella zona) | vale per tutto il verde piccolo |
| Zone col massimo dei dettagli dei palazzi | `CENTRI_RICCHI` + `RAGGIO_RICCO` nella zona | aggiungi il centro della zona della cartella |
| Alberi, panchine, auto | `tools/mappa/arredo.py` | auto più fitte (ripari) nelle zone del deathmatch: `AUTO_ZONE` nella zona |
| Dehors con ombrelloni, verande a vetri, fioriere, file di motorini, panchine di pietra, lampioni di ghisa | `ARREDO_EXTRA` nella zona | tipi in `DEHORS` di `strade_dettagli.py` (dettagli/5); nomi solidi nel gioco in `SOLIDI` di `mappa_reale.gd` |

Regole:
- **Niente loghi né nomi veri di negozi** (McDonald's, bar...): insegne generiche ridisegnate. Scritte pubbliche e
  nomi di monumenti si possono scrivere.
- **Numeri casuali**: le cose nuove usano un loro `random.Random(seme)`; non aggiungere chiamate a `random.*` globale
  prima di palazzi, sennò si spostano finestre, auto e alberi di tutta la mappa.
- Poligoni OSM in senso antiorario: il fuori di un muro `d` è `Vector((d.y, -d.x))`. Se non sei sicuro, controlla con `dentro()`.
- Prestazioni (GT 710): i dettagli solo dove `dettagli(pt)` è vero; molti pezzi piccoli → uniscili in strisce (`nastro`) o
  limitali con una probabilità. Il build stampa `triangoli in tutto`: se cresce molto, dillo all'utente.

## 3. Colori: cosa abbiamo imparato
- Il render **schiarisce e slava** i colori: un rosso mattone vero va scritto molto più scuro e saturo
  (Sala Murat: `(0.42, 0.12, 0.07)`), un rosa salmone esce bene solo compensando la texture.
- Le facciate con texture `tufo` (`facciata*`) MOLTIPLICANO il colore per un beige: per avere il colore della foto
  dividi per il beige (teatro rosa salmone: tinta `(0.80, 0.58, 0.60)`). Le Unioni create dopo `base.py` non hanno la
  texture finché non chiami `con_texture(U[...], "tufo", 3.0, True)`.

## 4. Confronti e ricostruzione (una sola volta)
1. Salva ogni foto come `mappe/largo_adua/streetview/<NN>_<descrizione>.webp` (NN = numero libero successivo,
   Pillow `.convert("RGB").save(..., quality=90)`) e aggiungi `"NN": (x, y, direzione_bussola, campo_visivo)` a
   `CONFRONTI` con commento `# dettagli/N`. Campo visivo: 55-70 zoom, 80-95 normale, 110-120 panoramica.
2. Controllo di sintassi veloce: `python -c "import ast; ast.parse(open(f, encoding='utf-8').read())"` sui file toccati.
3. Da `StanzaFPS/`, in PRIMO PIANO (non in background): ~20 s per costruire + ~4 s per ogni confronto (misurato:
   2 confronti = 28 s, esportazione = 40 s). Così si può provare e correggere tante volte di fila:
   ```bash
   B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
   "$B" -b --factory-startup --python tools/blender_mappa.py -- --zona=largo_adua --confronti=NN,MM > ../mappe/largo_adua/ultimo_build.log 2>&1
   grep -iE -A8 traceback ../mappe/largo_adua/ultimo_build.log; grep triangoli ../mappe/largo_adua/ultimo_build.log
   python tools/mappa_confronti.py ../mappe/largo_adua
   ```
4. Guarda `streetview/confronto_NN.png`. Se un colore o un punto di vista è chiaramente sbagliato, correggi e rifai
   SOLO quei confronti. Se l'utente manda una nuova cartella mentre Blender gira, aggiungila e rilancia una volta sola.

## 5. Cosa dire all'utente
Per ogni foto: cosa ora c'è nella mappa, cosa manca ancora, cosa farai al prossimo giro. Indica i file dei confronti.
Ricorda che il `.glb` non è esportato (lo si esporta solo quando lo dice lui).
