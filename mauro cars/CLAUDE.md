# Mauro Cars — guida al progetto

Gioco di **corse** fatto in **Godot 4.7.2 + GDScript**, separato da Mauro of Duty (cartella a parte, menu e
regole suoi) ma con la stessa **mappa di Bari** (scala 1:1); dei personaggi restano solo i nomi dei bot (niente pilota dentro le
macchine: sopra c'è il nome).
Si fa **il giro** di una pista cittadina con transenne New Jersey: si parte dalla linea del VIA e si torna lì.
Da soli contro i **bot** (GIOCA OFFLINE, 0–7, tre difficoltà) oppure **online in rete locale** con gli amici
(GIOCA ONLINE: uno crea la partita e agli amici compare una scritta lampeggiante per entrare; + bot). Giri da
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
│  ├─ anteprima_pista.png la pista vista dall'alto (transenne, tifosi, partenza): GUARDALA dopo ogni modifica
│  └─ quote_suolo_pista.npz  quote del suolo lette dalla mappa grande (cache, si rifà da sola)
└─ gioco/                 PROGETTO GODOT
   ├─ project.godot, main.tscn (vuota: tutto da codice), avvio.tscn (scena principale: aggiornamento, poi main.tscn)
   ├─ pista/percorso.json la pista (la scrive pista_percorso.py: non toccarla a mano)
   ├─ mappa/              bari_pista.glb (151 MB, NON va su GitHub) + atmosfera.json (luce, cielo, nebbia)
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
      ├─ pista/tifosi.gd  tifosi e bandiere biancorosse (MultiMesh animate da shader)
      ├─ pista/arredo_gara.gd  cartelli a frecce nelle curve strette, pile di gomme nei tornanti, striscioni
      ├─ gara/gara.gd     griglia, semaforo, giri, tempi, classifica, fine gara
      ├─ gara/rete.gd     multiplayer in rete locale: ospita / unisciti, stanza d'attesa, faro per trovare le partite
      ├─ gara/salvataggi.gd  impostazioni, record del giro e della gara, storico (user://mauro_cars.json)
      ├─ ui/hud.gd        interfaccia in gara: posizione, giri, tempi, minimappa, contachilometri, nitro, classifica
      ├─ ui/menu.gd       menu: prima NOME e MACCHINA, poi GIOCA OFFLINE / GIOCA ONLINE; scritta INVITO lampeggiante
      ├─ ui/vetrina.gd    la macchina scelta che gira nel menu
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
| Cambiare il giro (strade, curve) | `tools/pista_percorso.py` | lista `PASSAGGI` (metri x est, y nord; coordinate con `python ../StanzaFPS/tools/mappa_cerca.py NomeVia`); `"dritto": True` = ci si arriva in linea dritta (piazze), `"liscio": 0.3` = curve meno arrotondate, `"vicoli": True` = valgono anche le vie pedonali, `"larga": (sx, dx)` = lì la pista è larga tanto (metri dal centro alla transenna, piazze); `PARTENZA` = dove sta la linea del VIA. Poi i due comandi qui sotto e GUARDA `tools/anteprima_pista.png` |
| Transenne più larghe o più strette | `tools/pista_percorso.py` | `LARGA_MIN/MAX`, `MARCIAPIEDE`, `MARGINE_PALAZZI`, `STRETTA_MIN`, `SVASATURA` (quanto in fretta la transenna rientra davanti a un ostacolo); muri dei vicoli `MURO_MIN`, `MURO_STACCO`, `VICOLO_MEZZA` (metà larghezza minima: le case si spostano in `ritaglia_mappa.py`, quanto si allarga intorno `CEDE`/`SIGMA`); oggetti "di suolo" da togliere dalla carreggiata `SGOMBRA` in `ritaglia_mappa.py` |
| Salti (rampe) | `tools/pista_percorso.py` + `config.gd` | `SALTI`: muro da scavalcare (due punti), `davanti` (metri tra muro e bordo della rampa), `lunga`, `alta`; in config `SALTO_PENDENZA` (da che pendenza si decolla), `SALTO_CURVA` (forma della rampa), `ATTERRA_BOTTA`; rampa e collisione in `pista.gd _rampe`, quota `quota_salto` (ci appoggiano anche le transenne); il volo in `auto.gd _suolo` |
| Palazzi lisci lungo la pista (dove esce dall'area di Mauro of Duty) | `../StanzaFPS/tools/mappa/zone/largo_adua.py` | `CORRIDOI_FACCIATA` = linee del centro della pista; facciata solo sui muri che si vedono (`muri_corridoio` in `palazzi.py`): tutti i dettagli entro `CORRIDOI_FACCIATA_LARGO` m, finestre e balconi fino a `CORRIDOI_FACCIATA_VISTA`. Se il giro cambia ed esce altrove, aggiungi la linea. Poi `blender.exe -b --factory-startup --python tools/blender_mappa.py -- --zona=largo_adua --esporta --niente_render` (da `StanzaFPS`, ~75 s), `python tools/ritaglia_mappa.py` e `--import` |
| Giri, bot, posti, semaforo, griglia | `config.gd` | sezione "gara" (`GIRI`, `BOT`, `POSTI`, `SEMAFORO_*`, `GRIGLIA_*`) |
| Come guidano le macchine | `config.gd` + `dati/macchine.gd` | uguali per tutte in config (aderenza, sterzo, nitro, urti: `STERZO_PRESA` = quanto il muso può girare oltre la tenuta delle gomme, `URTO_PERDITA`/`STRISCIA_ATTRITO` = quanto costa una botta o strisciare); per macchina in `macchine.gd` (vel_max, accel, freno, sterzo, misure) |
| Nuova macchina / macchina dell'utente da Blender | `auto/<marca>/<nome>.glb` + `tools/prepara_auto.py` + `dati/macchine.gd` | un blocco in `AUTO` di prepara_auto.py (file, `avanti` = dove guarda il muso appena importato, `lunghezza` o `scala`, materiali `vernice`/`freni`/`fari`), poi `"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup --python tools/prepara_auto.py -- --solo=<id> --foto` e GUARDA `tools/shots/auto_<id>_*.png`. Lo script trova da solo le 4 ruote, unisce il resto, alleggerisce sopra `triangoli`. Modello in un pezzo solo, con le facce staccate (Cybertruck): `ruote_mat` = materiale delle gomme, le ruote si trovano da lì. Poi copia un blocco in `macchine.gd` coi numeri di `tools/auto_misure.json` (`numero`: "tetto" o "no" se la livrea ha già il suo) e `--import`. **Nel gioco solo le macchine "in vista" in `auto/`, una per cartella, e si chiamano COME LA CARTELLA** (nomi dell'utente, non inventarne altri: PARENTE AGILE = Agila Tigre 18 Fluo, BROKSVAGEN = F40 Nera 11, CORSARA MAURILLO = Corsara Neon, JSNTRUCK = Cybertruck leopardato; id = cartella in minuscolo: `parente_agile`, `broksvagen`, `corsara_maurillo`, `jsntruck`): le versioni vecchie in `old/` e `oldcar/` NON si usano (richiesta dell'utente). Se l'utente aggiorna una macchina, rifai quella e togli la vecchia (voce in AUTO, in macchine.gd e i file `gioco/modelli/auto/<id>*`). **Lunghezza massima ~4,7 m**: nei vicoli la pista è larga ~5 m e una macchina più lunga si incastra e finisce oltre i muri (il Cybertruck vero è 5,68 m: rimpicciolito; la Corsara ×0,62). Prova: `--prova=300 --giri=1 --macchina=<id>`, nessun "FUORI PISTA" |
| **Modello Blender di una macchina (a mano)** | `gioco/modelli/auto/<id>.glb` | muso verso −Z, ruote alla quota del suolo; pezzi `RuotaAS RuotaAD RuotaPS RuotaPD` (girano e sterzano), `Sedile` (vuoto dove si siede il pilota), materiali `vernice` (prende il colore scelto), `freni` e `fari` (si accendono). Se il file c'è, `modello_auto.gd` usa quello al posto della Agila da codice |
| Scia e danni | `config.gd` + `auto/auto.gd` + `ui/hud.gd` | sezione "scia e danni": `SCIA_*` (dietro un'altra macchina entro `SCIA_DIST` m: velocità max e accelerazione in più, scritta SCIA sul contachilometri). DANNI (richiesta dell'utente: devono far guidare piano come nella realtà): ogni botta oltre `DANNO_SOGLIA` m/s (velocità CONTRO l'ostacolo: di striscio poco) toglie da `DANNO_MIN` (1%) a `DANNO_MAX` (30%, a `DANNO_PIENO` m/s = velocità massima), curva `DANNO_CURVA`; in un tamponamento chi tampona prende tutto, chi è tamponato `DANNO_TAMPONATO` (30% -> 3%); la velocità massima scende della stessa percentuale, mai sotto `DANNO_VEL_MIN` (oltre il 90% pianissimo); non si aggiusta fino alla fine della gara; i bot ne prendono `DANNO_BOT`. In `auto.gd` `danno_botta`, `rompi(forza, parte)`, `fattore_vel` (lo usa anche `bot.gd`); riquadro STATO AUTO in alto a destra (macchina vista dall'alto con crepe, % sana, scritta "-12%" a ogni botta) in `hud.gd _danni` |
| Nomi sopra le macchine | `auto/auto.gd` `metti_nome` + `config.gd` | niente pilota dentro le macchine: sopra quelle degli altri c'è il nome (da `NOMI_VICINO` a `NOMI_DISTANZA` m: da vicino copriva mezzo schermo); un'altra macchina più vicina di `AUTO_TRASPARENTE` m alla telecamera diventa trasparente (`auto.gd _process`) |
| Bot più forti o più deboli | `config.gd` | `BOT_DIFFICOLTA` (curva, vel, frena, nitro), `BOT_GUARDA`, `BOT_VICOLO_*`, `BOT_FILA` (nei vicoli stanno in fila a questa distanza, `bot.gd _chi_davanti`); bot "elastici" (più piano se molto avanti, più forti se molto indietro): `ELASTICO_*`, in `gara.gd _elastico` |
| Aiuti al giocatore | `config.gd` + `gara/gara.gd` | `AIUTO_BLOCCATO` (scritta "PREMI R"), `AIUTO_FUORI` (fuori pista di tanto: torna da solo), in `_aiuta`; distacco da chi ti sta davanti/dietro in `ui/hud.gd _distacchi` |
| Telecamere | `config.gd` + `camera_gara.gd` | `CAM_*` (esterna; `CAM_SEGUE_STRADA` = in derapata guarda dove va la macchina), `DRONE_*`; tremolio alle botte `CAM_TREMA`/`CAM_TREMA_SOGLIA` (solo botte nuove e forti, onda morbida: prima tremava a caso a ogni fotogramma anche strisciando le transenne) |
| Tifosi | `config.gd` + `pista/tifosi.gd` | quanti (`TIFOSI_*`); dove li mette `pista_percorso.py` (dove dietro la transenna c'è spazio) |
| Partenza, portale, semaforo | `pista/pista.gd` | `_partenza()`, `semaforo()` |
| Cartelli a frecce, pile di gomme, striscioni | `config.gd` + `pista/arredo_gara.gd` | quali curve (`FRECCE_CURVA`, `GOMME_CURVA`: 1/raggio), `STRISCIONI_OGNI`; scritte in `SCRITTE` (inventate, niente marchi veri) |
| Segni delle gomme, fumo, scintille | `config.gd` + `auto/effetti.gd` | sezione "effetti" (`SEGNI_*`, `FUMO_*`, `SCINTILLE_*`); valgono anche per le macchine degli amici (la derapata si calcola da come si spostano) |
| Suoni (motore, stridio, botte, semaforo) | `audio_motore.gd`, `audio_effetti.gd` | tutto da codice (AudioStreamGenerator), volume unico nelle OPZIONI |
| Scritte in gara (VIA, giro, SORPASSO, distacco dal giro migliore) | `gara/gara.gd` | `messaggio.emit(...)`: `_giro_fatto`, `_annuncia_posizione`; le disegna `ui/hud.gd` |
| Luce, cielo, nebbia | `gioco/mappa/atmosfera.json` | come in Mauro of Duty (`pista/mappa.gd` la legge) |
| Interfaccia in gara | `ui/hud.gd` | tutto disegnato in `_draw()`: in alto a sinistra posizione e tempi; minimappa, contachilometri e stato auto in **stile NEON** (richiesta dell'utente: nero + luci al neon, ombre per la profondità; colori `NEON_*` in cima, righe con `_neon`/`_neon_arco`/`_neon_punto`): in alto a destra STATO AUTO (`_danni`: solo la macchina vista dall'alto, contorno verde -> rosso, % sana sotto), in basso a sinistra la MINIMAPPA SENZA SFONDO, inclinata in prospettiva (`_minimappa`: tu freccia verde, amici rosa col nome, bot arancio col numero della posizione), in basso a destra contachilometri piccolo e nitro |
| Fluidità (schede video deboli, la GT 710 di casa) | `config.gd` + `main.gd` + `pista/mappa.gd` | `OMBRE_DISTANZA` (ombre a 2 fasce), `QUALITA_AUTO`/`QUALITA_FPS`/`QUALITA_SCALA`: in gara la risoluzione 3D scende da sola se gli FPS calano (`main.gd _process`); dettagli che spariscono da lontano in `VICINI` di `mappa.gd`. Misurato: da 27-35 a 40-57 FPS |
| Menu | `ui/menu.gd` | deve restare SEMPLICE (richiesta dell'utente). PRIMA schermata (`garage`) = nome e macchina (colore solo se la macchina ha la `vernice`), INVIO = avanti; poi `principale` = GIOCA OFFLINE / GIOCA ONLINE / CAMBIA NOME O MACCHINA / record / opzioni / esci. OFFLINE = PARTI!, giri, avversari. ONLINE = CREA PARTITA, le partite trovate (ENTRA), l'IP in una schermata a parte (`ip`). STANZA = chi c'è (nome e macchina), chi ospita sceglie giri e avversari e preme PARTI!. Le cose rare (difficoltà dei bot, telecamera, volume, schermo intero) stanno in OPZIONI. Niente scelta del pilota. Una funzione per schermata (`_schermata_garage`, `_principale`, `_offline`, `_online`, `_ip`, `_stanza`, `_record`, `_opzioni`; `mostra(nome)` le apre), voci con `_voce(...)` |
| Invito (un amico crea la partita) | `ui/menu.gd` + `main.gd` + `ui/hud.gd` | il menu ascolta i fari (`_ascolta_fari`, anche nascosto durante le gare; in una partita lascia libera la porta 7788, se è occupata riprova ogni secondo); `invito()` = la prima partita trovata non in gara e della stessa versione. Nel menu: pulsante giallo/rosso lampeggiante in alto (`_aggiorna_invito`, clic o E = entra). In una gara OFFLINE: scritta lampeggiante dell'HUD (`hud.invito`, la mette `main._invito_gara`) ed E chiude la gara ed entra (`_unhandled_input`). Si entra nella STANZA: si parte quando chi ospita preme PARTI! (a gara iniziata non si entra). Prova senza finestra: una copia con `-- --ospita` e l'altra che aspetta l'invito |
| **Dare il gioco agli amici** (un .exe solo, doppio clic, si AGGIORNA DA SOLO) | `tools/crea_exe.py` + `gioco/export_presets.cfg` + `scripts/avvio.gd` | `python tools/crea_exe.py --carica` dopo ogni modifica: fa `build/MauroCars.exe` (copia di Godot + gioco attaccato in fondo, ~440 MB, script come TESTO così la versione di rete è uguale a chi gioca dalla cartella) e tre pacchetti, `gioco.pck` (script e pista, ~1 MB), `modelli.pck` (macchine e piloti, ~80 MB), `mappa.pck` (Bari, ~175 MB), più `versione.json` (impronta di ognuno). Li mette nella Release GitHub `mauro-cars-gioco` (link sempre uguale: https://github.com/fraga1111/MauroSlime/releases/tag/mauro-cars-gioco), solo quelli cambiati, `versione.json` per ultima. La scena principale è `avvio.tscn`: nell'exe (c'è `res://versione.json`) confronta la versione con GitHub, scarica i pacchetti cambiati in `user://aggiornamenti/` con una barra, li carica sopra l'exe (`load_resource_pack`) e apre `main.tscn`; senza internet usa gli ultimi scaricati. Dalla cartella non fa niente. NON si aggiornano da soli `avvio.gd`, `avvio.tscn`, `project.godot`: se cambiano, crea_exe ricarica l'exe e gli amici devono riscaricarlo. Prova in locale: `--aggiorna_da=http://127.0.0.1:8765/ --aggiorna_prova` (con `python -m http.server` sui pacchetti). `Gioca Mauro Cars.bat` scarica da lì `bari_pista.glb` se manca |
| Multiplayer | `gara/rete.gd` + `config.gd` | porta 7787 (Mauro of Duty usa la 7777), faro 7788; chi ospita guida i bot e decide giri/bot/difficoltà. La prima volta Windows chiede di consentire Godot sulla rete: Sì |
| Tasti | `input_setup.gd` | W/S gas e freno, A/D sterzo, SPAZIO freno a mano, SHIFT nitro, C telecamera, Q guarda dietro, R torna in pista, L fari, TAB classifica, ESC pausa, E entra nella partita dell'amico (quando c'è l'invito) (joypad: levetta e grilletti, A freno a mano, X nitro, Y telecamera, START pausa) |

## Comandi

Nella cartella `mauro cars` (Python con numpy e Pillow, come per Mauro of Duty):

```bash
python tools/pista_percorso.py     # rifà la pista: stampa lunghezza, punti stretti, problemi; scrive l'anteprima
python tools/ritaglia_mappa.py     # rifà gioco/mappa/bari_pista.glb (dopo ogni modifica della pista o della mappa grande)
```

`pista_percorso.py` deve finire con **0 problemi** (pezzi di pista che si toccano, punti senza suolo, salite
troppo ripide, vicoli dove la macchina non passa). Le righe "stretto" sono solo avvisi.

Controllo degli script senza aprire finestre (da `gioco/`, Godot di Mauro of Duty):

```bash
../../Godot/Godot_v4.7.2-stable_win64_console.exe --headless --path . --import   # dopo un nuovo bari_pista.glb
../../Godot/Godot_v4.7.2-stable_win64_console.exe --headless --path . --quit     # errori degli script
```

Opzioni da riga di comando (`... --path . -- <opzioni>`): `--gara` (salta il menu), `--giri=N`, `--bot=N`,
`--difficolta=FACILE|MEDIA|DIFFICILE`, `--pilota=N`, `--macchina=<id>`, `--camera=drone`, `--nome=NOME`, `--ospita`,
`--unisciti=IP`, `--prova=SECONDI` (prova automatica: anche la tua macchina la guida un bot; stampa la
classifica e "PROVA OK" o "PROVA CON PROBLEMI" con le uscite di pista, poi esce; si può lanciare con `--headless`).
Con `--prova`: `--foto=5,30` (foto a quei secondi), `--foto_m=600,850` (foto quando la TUA macchina passa quei metri
di gara), `--viste=x,y,alto,bussola,inclinazione;...` (telecamera FERMA in punti della mappa: metri x est, y nord,
alto sopra il suolo, bussola 0 = nord, inclinazione negativa = in giù; `vista_01.png`... poi esce).
Foto del menu: `--menu=garage|principale|offline|online|ip|stanza|opzioni|record --shot=FILE.png` (`--invito_finto`
= pulsante lampeggiante di un amico finto); tutte insieme con `bash tools/foto_menu.sh` -> `tools/shots/menu_*.png`.
**Attenzione**: `--nome`, `--macchina`, `--giri`... SENZA `--prova` si salvano nelle impostazioni dell'utente.
In prova le opzioni (giri, bot...) valgono solo in memoria: le impostazioni salvate dell'utente non cambiano.
Prova veloce senza finestra (va più veloce del tempo vero):

```bash
../Godot/Godot_v4.7.2-stable_win64_console.exe --headless --fixed-fps 60 --path gioco -- --prova=300 --giri=1 --bot=5
```

Prova CON GLI SCREENSHOT (finestra fuori dallo schermo, non ruba il focus; `--foto=5,30,...` = a quei secondi una
foto con la telecamera ESTERNA e una col DRONE): `bash tools/prova_foto.sh` -> `tools/shots/foglio_N.png` (tre coppie
per foglio, le fa `tools/foglio_foto.py`) e il resoconto in `tools/ultima_prova_foto.log` (FPS, disegni, classifica).

**Mai il gioco con la finestra davanti mentre l'utente lavora**: le foto si fanno solo con `prova_foto.sh` e
`foto_menu.sh`, che aprono la finestra FUORI dallo schermo (`--position -30000,-30000`) e senza rubare il focus
(`override.cfg` temporaneo); per il resto controlli `--headless`.
