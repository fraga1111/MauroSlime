---
name: mappa
description: Cambiare la MAPPA REALE di Mauro of Duty (Largo Adua, Bari): palazzi rifatti dalle foto, insegne, scritte, graffiti, auto, palme, lampioni, luce giorno/sera, area giocabile. Dice quali file leggere e quali NO.
---

# /mappa — mappa reale (Largo Adua)

La mappa è costruita in **Blender** da codice Python (cartella `StanzaFPS/tools/mappa/`) ed esportata in
`StanzaFPS/mappe/<zona>/<zona>.glb`. Il gioco la carica e basta: per cambiare la mappa NON serve leggere
`main.gd`, `player.gd`, `room.gd`, `kit.gd` né altri script del gioco.

## Leggi SOLO il file che serve
| Voglio… | File (cartella `StanzaFPS/`) |
|---|---|
| Tanti dettagli da una cartella di screenshot dell'utente (`mappe/dettagli/<N>/`) | usa **`/dettagli`** |
| Luce giorno/sera, cielo, nebbia, sole | `mappe/<zona>/atmosfera.json` (niente Blender: basta rilanciare il gioco) |
| Meno/più auto, palme, aiuole, area giocabile, colori, punto di comparsa | `tools/mappa/zone/<zona>.py` (solo numeri) |
| Lampioni accesi/emissivi, ringhiera, ciclabile, palme (forma) | `tools/mappa/lungomare.py` |
| Strade, marciapiedi, piazze, aiuole, giardini | `tools/mappa/suolo.py` |
| Alberi, panchine, lampioni di strada, auto (forma) | `tools/mappa/arredo.py` |
| Palazzi normali (finestre, serrande, balconi) | `tools/mappa/palazzi.py` |
| Stili dei palazzi (ottocento, liberty, moderno, anni70), quanti di ognuno | `tools/mappa/palazzi.py` ("CATALOGO STILI") + `STILI_PESI` nella zona; prova con `tools/mappa_campionario.py` (vedi `/dettagli`, sezione 00) |
| Tipi d'intonaco delle facciate | `FACCIATE_TEXTURE` nella zona |
| Colore/persiane/altezza di UN palazzo vero, palazzo da togliere | `PALAZZI_RITOCCHI` in `tools/mappa/zone/<zona>.py` |
| Banchine, barche, lampioni del porto / strisce, tombini, cordoli, cassonetti | `tools/mappa/banchine.py` / `tools/mappa/strade_dettagli.py` |
| Aiuole fiorite, palme dei giardini, cespugli, fontane | `tools/mappa/giardini.py` (fontane in `FONTANE` della zona) |
| Palazzo/negozio rifatto da una foto, insegne su un palazzo | `tools/mappa/speciali/<nome>.py` (modello: `angolo_piccolo_bar_josa.py`) |
| Nuova texture: insegna, scritta, graffito, manifesto | `tools/mappa_insegne.py` (disegna i png in `../mappe/<zona>/insegne/`) |
| Allargare/spostare l'area giocabile | `BORDO` (poligono) in `tools/mappa/zone/<zona>.py`; se esce dai dati: `BOX` in `tools/mappa_osm.py` (in cima: come riscaricare `osm.json`), poi `python tools/mappa_osm.py ../mappe/<zona>` |
| Cosa è solido nel gioco (per nome dell'oggetto) | `SOLIDI` in `scripts/world/mappa_reale.gd` |
| Funzioni di costruzione (cubo, pezzo, nastro, prisma, quadro...) | indice in cima a `tools/mappa/base.py`: NON leggerlo tutto |

Non leggere `base.py`, `render.py`, `esporta.py` se non devi cambiarli. Mai modificare a mano `.glb` o `.blend`:
si rigenerano dal codice.

## Coordinate (metri: x = est, y = nord)
- `python tools/mappa_cerca.py Abbrescia` → strade/locali con quel nome e dove sono.
- `python tools/mappa_cerca.py --vicino=X,Y --raggio=25` → palazzi vicini con spigoli, direzione e lunghezza
  di ogni muro e su che strada guardano: è quello che serve per `DATI` di un palazzo speciale.
- `python tools/mappa_planimetria.py` → `../mappe/<zona>/planimetria.png` (+ `planimetria_palazzi.txt`): pianta con
  caselle da 20 m (A1, B2...), palazzi numerati P1, P2..., strade, locali, punti del gioco. L'utente chiede le
  modifiche così ("in C4", "P12"): la casella A1 parte dall'angolo in alto a sinistra; i metri sono ai bordi.
- `python tools/mappa_segna_foto.py --foto=18,21 --zoom=-110,-60,60,70` → `../mappe/<zona>/mappa_foto.png`: vista
  dall'alto con griglia ogni 20 m e le foto segnate (dove e verso dove). Foto nuova: salvala come `NN_nome.webp`,
  aggiungi `"NN": (x, y, direzione, campo_visivo)` a `CONFRONTI`, poi `--confronti=NN` finché il render combacia.
- Punti già noti: centro di Largo Adua (10, 30); angolo Piccolo Bar/Josa (-28.9, -10.5).
- Sul lungomare usa `lungo(t, off)` (t = metri lungo la costa, off = metri dalla riva verso terra).
- Foto di riferimento in `../mappe/<zona>/streetview/NN_*.jpg|webp`; posizione e direzione di ogni foto in `CONFRONTI`.

## Altezze e quote vere (Regione Puglia)
- Altezze dei palazzi: `python tools/mappa_altezze.py ../mappe/largo_adua` (Carta Tecnica 1:5000 già scaricata in
  `../mappe/<zona>/ctr_puglia/`, link diretti `http://cartografia.sit.puglia.it/download/CTR/SHP/438/438NNN_ctr.zip`)
  → `altezze_ctr.json`; vince su OSM e sulla stima, `PALAZZI_RITOCCHI` con `h` vince ancora. Rilancialo se cambia mappa.json.
- TERRENO VERO (già nella mappa): `python tools/mappa_quote.py ../mappe/largo_adua` → `quote_suolo.json` (~90 quote a
  campione ogni 150 m, 0 = Piazza Mercantile, minimo -0,6 per stare sopra il mare). `mappa/terreno.py` costruisce tutto
  PIATTO e alla fine alza ogni vertice della quota triangolata: nei pezzi nuovi scrivi le z come se il suolo fosse a 0.
  Punti del gioco e telecamere a terra dei confronti si alzano da soli (`terreno.quota(x, y)`). Le mura hanno le loro
  quote (muraglia.py) contate dal PIEDE verso il mare. Cancellando quote_suolo.json la mappa torna piatta.

## Regole
- Pezzi nuovi: `U["materiale"].cubo/pezzo/nastro(...)` (materiale = chiave di `COL` della zona o di `U` in base.py);
  texture su un muro: `quadro("nome_png", centro, direzione_muro, verso_fuori, larghezza, altezza, z0)`.
- Il nome del materiale diventa il nome dell'oggetto nel .glb: se deve essere solido, il nome deve cominciare con una voce di `SOLIDI`.
- Cose dove non deve comparire nessuno: `OSTACOLI.append((x, y, raggio))`.
- L'ordine in `blender_mappa.py` conta per i numeri casuali: aggiungi le cose nuove DOPO i palazzi, così il resto non si sposta.
- Niente loghi o foto copiati: insegne e scritte si ridisegnano con Pillow in `mappa_insegne.py`.
- Prestazioni: GT 710 a ~30 FPS. Poche luci vere (OmniLight): per le luci di sera usa materiali che brillano (`U["luce"]`).

## Comandi (da Git Bash in `StanzaFPS`)
```bash
B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
python tools/mappa_insegne.py ../mappe/largo_adua                                       # solo se hai cambiato texture
"$B" -b --factory-startup --python tools/blender_mappa.py -- --zona=largo_adua --confronti=18,20   # prova veloce: solo quelle foto
python tools/mappa_confronti.py ../mappe/largo_adua                                     # foto e render affiancati
"$B" -b --factory-startup --python tools/blender_mappa.py -- --zona=largo_adua --esporta --niente_render  # nel gioco (~30 s)
```
Guarda con Read `../mappe/largo_adua/streetview/confronto_NN.png` (solo quelli toccati).
Viste generali: senza `--confronti` / `--niente_render` → `../mappe/largo_adua/anteprima_*.png`.

## Fine
UNA volta sola, alla fine di TUTTE le modifiche (mai a metà: Godot non deve aprirsi mentre l'utente lavora): `bash tools/check.sh --rapido --solo=largo_adua` e guarda `tools/shots/largo_adua.png`.
Per una sola modifica di `atmosfera.json` basta lo screenshot.
