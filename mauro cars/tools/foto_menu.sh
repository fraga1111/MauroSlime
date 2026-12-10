#!/bin/bash
# FOTO DEL MENU: una foto per schermata (finestra FUORI dallo schermo, non ruba il focus) in tools/shots/menu_<nome>.png
# Uso (da Git Bash, nella cartella "mauro cars"):  bash tools/foto_menu.sh [garage principale ...]
cd "$(dirname "$0")/.." || exit 1
CASA="$(pwd)"
G="$(pwd)/../Godot/Godot_v4.7.2-stable_win64_console.exe"
mkdir -p tools/shots
DIR="$(cd tools/shots && pwd -W)"
SCHERMATE="${*:-garage principale offline online ip opzioni record stanza}"
cd gioco || exit 1
if [ ! -f override.cfg ]; then
	printf '[display]\n\nwindow/size/no_focus=true\n' > override.cfg
	trap 'rm -f "$CASA/gioco/override.cfg"' EXIT
fi
for s in $SCHERMATE; do
	if [ "$s" = "stanza" ]; then
		"$G" --position -30000,-30000 --path . -- --ospita --shot="$DIR/menu_stanza.png" 2>&1 | grep -E "foto del menu|ERROR"
	else
		"$G" --position -30000,-30000 --path . -- --menu="$s" --shot="$DIR/menu_$s.png" --invito_finto 2>&1 | grep -E "foto del menu|ERROR"
	fi
done
