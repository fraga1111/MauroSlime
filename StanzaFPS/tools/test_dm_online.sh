#!/usr/bin/env bash
# TEST DEATHMATCH ONLINE: due copie del gioco senza grafica (una ospita nella squadra 1, l'altra entra nella squadra 2).
# Uso (da Git Bash nella cartella StanzaFPS):  bash tools/test_dm_online.sh   -> "TEST OK" oppure "TEST FALLITO"
cd "$(dirname "$0")/.."
G="../Godot/Godot_v4.7.2-stable_win64_console.exe"
log_h=$(mktemp)
log_c=$(mktemp)
timeout 150 "$G" --headless --path . -s res://tools/test_dm_online.gd -- --ruolo=host >"$log_h" 2>&1 &
ph=$!
sleep 6
timeout 140 "$G" --headless --path . -s res://tools/test_dm_online.gd -- --ruolo=client >"$log_c" 2>&1 &
pc=$!
wait $pc; rc=$?
wait $ph; rh=$?
grep -hE "^\[|SCRIPT ERROR|Parse Error" "$log_h" "$log_c" | head -40
rm -f "$log_h" "$log_c"
if [ $rc = 0 ] && [ $rh = 0 ]; then echo "TEST OK"; else echo "TEST FALLITO (host $rh, client $rc)"; exit 1; fi
