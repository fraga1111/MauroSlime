#!/bin/bash
# FOTO DEL MENU: una foto per schermata (desktop invisibile, StanzaFPS/tools/nascosto.py: sul PC non si apre niente) in tools/shots/menu_<nome>.png
# Uso (da Git Bash, nella cartella "mauro cars"):  bash tools/foto_menu.sh [garage principale ...]
cd "$(dirname "$0")/.." || exit 1
G="$(pwd)/../Godot/Godot_v4.7.2-stable_win64_console.exe"
mkdir -p tools/shots
DIR="$(cd tools/shots && pwd -W)"
SCHERMATE="${*:-garage principale offline online ip opzioni record stanza}"
cd gioco || exit 1
for s in $SCHERMATE; do
	if [ "$s" = "stanza" ]; then
		python ../../StanzaFPS/tools/nascosto.py --tempo=90 "$G" --path . -- --ospita --shot="$DIR/menu_stanza.png" 2>&1 | grep -E "foto del menu|ERROR"
	else
		python ../../StanzaFPS/tools/nascosto.py --tempo=90 "$G" --path . -- --menu="$s" --shot="$DIR/menu_$s.png" --invito_finto 2>&1 | grep -E "foto del menu|ERROR"
	fi
done
