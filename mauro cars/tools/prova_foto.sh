#!/bin/bash
# PROVA CON LE FOTO: una gara automatica (anche la tua macchina la guida il computer) con la finestra FUORI dallo
# schermo e senza rubare il focus; ai secondi di FOTO due screenshot (telecamera ESTERNA e DRONE) in tools/shots/,
# poi tutti insieme in tools/shots/foglio_N.png. Il resoconto della prova (classifica, FPS, fuori pista) è in
# tools/ultima_prova_foto.log. Uso (da Git Bash, nella cartella "mauro cars"):
#   bash tools/prova_foto.sh                       # 1 giro, 5 bot, foto a 3, 25, 50, 75, 100, 125 s
#   FOTO=10,40 SECONDI=60 bash tools/prova_foto.sh --camera=drone
#   FOTO= bash tools/prova_foto.sh --viste="-339,406,1.5,300,-5;-330,395,25,300,-50"   # telecamera ferma: vista_NN.png
cd "$(dirname "$0")/.." || exit 1
CASA="$(pwd)"
G="$(pwd)/../Godot/Godot_v4.7.2-stable_win64_console.exe"
FOTO="${FOTO-3,25,50,75,100,125}"
mkdir -p tools/shots
rm -f tools/shots/foto_*.png tools/shots/foglio_*.png tools/shots/vista_*.png
DIR="$(cd tools/shots && pwd -W)"
cd gioco || exit 1
if [ ! -f override.cfg ]; then
	printf '[display]\n\nwindow/size/no_focus=true\n' > override.cfg
	trap 'rm -f "$CASA/gioco/override.cfg"' EXIT      # (percorso intero: alla fine si è in un'altra cartella)
fi
"$G" --position -30000,-30000 --path . -- --prova="${SECONDI:-170}" --giri=1 --bot=5 --foto="$FOTO" --fotodir="$DIR" "$@" \
	> ../tools/ultima_prova_foto.log 2>&1
cd .. && python tools/foglio_foto.py tools/shots
grep -E "PROVA|FUORI|ERROR|SCRIPT ERROR" tools/ultima_prova_foto.log
