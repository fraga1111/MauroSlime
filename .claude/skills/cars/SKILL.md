---
name: cars
description: Lavorare su MAURO CARS (il gioco di corse a Bari in "mauro cars/"): guida, danni, bot, HUD, minimappa, menu, pista, macchine, rete, exe per gli amici. Dice quali file leggere e quali NO, e il controllo finale. Usala per qualsiasi richiesta su Mauro Cars.
---

# /cars — Mauro Cars veloce

Tutto sta in `mauro cars/` (NON in `StanzaFPS/`, che è Mauro of Duty). La guida completa è `mauro cars/CLAUDE.md`:
leggi solo la riga della tabella "Dove cambiare cosa" che serve, non tutto.

## Quale file (leggi SOLO quello)
| Richiesta | File (in `mauro cars/gioco/scripts/`) |
|---|---|
| numeri (velocità, sterzo, danni, scia, nitro, bot, telecamere, giri) | `config.gd` (piccolo: leggilo tutto) |
| una macchina sola (vel_max, accel, freno, misure) | `dati/macchine.gd` |
| fisica, urti, danni, rete della macchina | `auto/auto.gd` (grosso: Grep `func rompi`, `_physics_process`, `fattore_vel`) |
| come guidano i bot | `auto/bot.gd` |
| schermo in gara (STATO AUTO, minimappa, contachilometri, classifica) | `ui/hud.gd` (una funzione per pezzo, chiamate da `_draw`) |
| giri, semaforo, classifica, scritte | `gara/gara.gd` |
| menu | `ui/menu.gd` (deve restare SEMPLICE); aspetto dei pulsanti `ui/pulsante.gd`, caratteri e colori `ui/stile.gd`, auto in vetrina `ui/vetrina.gd` |
| multiplayer | `gara/rete.gd` (+ `auto.gd stato/ricevi` per cosa si manda) |
| pista, transenne | `tools/pista_percorso.py` → poi `python tools/pista_percorso.py` (0 problemi) e GUARDA `tools/anteprima_pista.png` |
| facciata vera di un palazzo da una foto (`map/N.png`) | `tools/facciate_foto.py` (raddrizza e pulisce) + `gioco/facciate/facciate.json` (su quale muro) + `pista/facciate.gd` (la monta); niente Blender, passi nella riga "Facciate VERE" di `mauro cars/CLAUDE.md` |
| fumo, scintille, segni | `auto/effetti.gd`; suoni `audio_effetti.gd`, `audio_motore.gd` |

NON leggere: `actors/`, `data/` (copie di Mauro of Duty), `percorso.json` (generato), i `.glb`, `main.gd` intero
(Grep la funzione che serve).

## Regole
- GDScript tipizzato, niente `class_name`, `const X := preload(...)`; testi e commenti in italiano.
- Numeri nuovi → in `config.gd` con un commento che spiega cosa fanno; poi aggiorna la riga di `mauro cars/CLAUDE.md`.
- Mai Godot con la finestra davanti: prima TUTTE le modifiche, poi i controlli UNA volta.

## Controllo finale (dalla cartella `mauro cars`)
1. Script senza errori (sempre):
   `../Godot/Godot_v4.7.2-stable_win64_console.exe --headless --path gioco --quit 2>&1 | grep -iE "error|parse" | head`
2. Gara automatica senza finestra (se hai toccato guida, danni, bot, gara):
   `../Godot/Godot_v4.7.2-stable_win64_console.exe --headless --fixed-fps 60 --path gioco -- --prova=300 --giri=1 --bot=5 2>&1 | tail -15`
   → deve dire "PROVA OK"; la colonna `danni` mostra quanto si sono rotte le macchine.
3. Foto (se hai toccato HUD, grafica, menu): `bash tools/prova_foto.sh` (finestra fuori schermo) → GUARDA
   `tools/shots/foglio_1.png`; menu: `bash tools/foto_menu.sh` → `tools/shots/menu_*.png`.
4. Agli amici (solo se l'utente lo chiede): `python tools/crea_exe.py --carica`.
