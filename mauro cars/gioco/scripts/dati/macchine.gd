extends RefCounted
## LE MACCHINE di Mauro Cars. Ogni voce di LIST = una macchina da scegliere nel menu (MACCHINA).
## Per aggiungerne una: copia un blocco { ... } e cambia i valori. Il menu la mostra da sola.
## Ci sono SOLO le macchine "in vista" nella cartella auto/, UNA PER CARTELLA, e si chiamano come la cartella (nomi
## dell'utente: Parente Agile, Broksvagen, CorsaraMaurillo, Jsntruck; id = cartella in minuscolo). Le versioni vecchie
## (old/, oldcar/) non si usano. La prima è quella di partenza.
##
## MODELLO 3D DA BLENDER: se c'è il file  modelli/auto/<id>.glb  il gioco usa quello, altrimenti il modello fatto col
## codice (scripts/auto/modello_auto.gd, per ora solo "agila"). I .glb li prepara tools/prepara_auto.py (Blender) dai
## modelli della cartella auto/ e scrive le misure in tools/auto_misure.json: da lì vengono i numeri qui sotto.
## Nel .glb (muso verso -Z, ruote a terra a y = 0, 1 unità = 1 metro) servono questi oggetti:
##   RuotaAS, RuotaAD, RuotaPS, RuotaPD   le 4 ruote (Anteriore/Posteriore, Sinistra/Destra), perno al centro
##                                        della ruota: girano su X; le anteriori sterzano su Y (senza: non girano)
##   Sedile                               un "Empty" dove va l'ANCA di chi guida (se manca: "sedile" qui sotto)
##   materiale "vernice"                  le parti con questo materiale prendono il colore scelto nel menu
##   materiale "freni" / "fari"           (facoltativi) si accendono quando freni / con i fari (L)
##
## Numeri di guida (metri e secondi):
##   vel_max   velocità massima (m/s: × 3,6 = km/h)       accel   accelerazione (m/s²) da ferma
##   freno     frenata (m/s²)                            retro   velocità massima in retromarcia
##   sterzo    sterzata massima delle ruote (radianti)    passo   distanza tra ruote davanti e dietro
##   lunghezza, larghezza, altezza: ingombro (collisione)  ruota   raggio delle ruote
##   davanti, dietro  quanto sporgono muso e coda dal centro tra gli assi (la collisione si sposta di conseguenza)
##   sedile    dove sta l'anca di chi guida (solo per il volante della Agila fatta da codice: in gara le macchine
##             non hanno il pilota dentro)
##   neon      il colore dell'auto nel menu: luce sotto la scocca, alone del nome e delle voci scelte
##   vernice   true = la carrozzeria prende il COLORE scelto nel menu; false = la macchina ha i suoi colori
##   numero    numero di gara: "porte" (tondi sulle portiere e sul tetto), "tetto" (solo sul tetto), "no" (ce l'ha già)
##   tetto     Vector2(altezza, z) del punto del tetto dove va il numero

const LIST := [
	{
		"id": "parente_agile",
		"nome": "PARENTE AGILE",
		"descrizione": "L'Agila Tigre 18 coi cerchi verde fluo: la vedi arrivare da lontano.",
		"vel_max": 41.5, "accel": 9.4, "freno": 21.5, "retro": 9.0,
		"sterzo": 0.62, "passo": 2.36,
		"lunghezza": 3.74, "larghezza": 1.69, "altezza": 1.6, "ruota": 0.295, "davanti": 1.97, "dietro": 1.77,
		"sedile": Vector3(-0.36, 0.52, 0.08),
		"neon": Color(0.25, 1.0, 0.35),
		"vernice": false, "numero": "no",
	},
	{
		"id": "broksvagen",
		"nome": "BROKSVAGEN",
		"descrizione": "La F40 nera col numero 11. Stessa bestia, vestita per la notte.",
		"vel_max": 43.0, "accel": 10.2, "freno": 23.0, "retro": 9.0,
		"sterzo": 0.56, "passo": 2.43,
		"lunghezza": 4.36, "larghezza": 1.95, "altezza": 1.1, "ruota": 0.322, "davanti": 2.27, "dietro": 2.09,
		"sedile": Vector3(-0.38, 0.2, -0.05),
		"neon": Color(0.92, 1.0, 0.12),
		"vernice": false, "numero": "no",
	},
	{
		"id": "corsara_maurillo",
		"nome": "CORSARA MAURILLO",
		"descrizione": "La Corsara coi neon e il teschio sulla vela.",
		"vel_max": 39.5, "accel": 9.6, "freno": 20.0, "retro": 10.0,
		"sterzo": 0.7, "passo": 2.47,
		"lunghezza": 3.99, "larghezza": 1.78, "altezza": 1.48, "ruota": 0.3, "davanti": 2.02, "dietro": 1.97,
		"sedile": Vector3(0.0, 0.74, 0.35),
		"neon": Color(0.66, 0.3, 1.0),
		"vernice": false, "numero": "no",
	},
	{
		"id": "jsntruck",
		"nome": "JSNTRUCK",
		"descrizione": "Il Cybertruck leopardato: il più lungo di tutti e tutto spigoli. Elettrico, parte fortissimo; in curva però resta un camion.",
		"vel_max": 40.5, "accel": 10.4, "freno": 20.0, "retro": 9.0,
		"sterzo": 0.7, "passo": 3.11,
		"lunghezza": 4.7, "larghezza": 2.02, "altezza": 1.54, "ruota": 0.371, "davanti": 2.19, "dietro": 2.51,
		"sedile": Vector3(-0.36, 0.6, 0.2),
		"neon": Color(1.0, 0.62, 0.12),
		"vernice": false, "numero": "no",
	},
]

## Colori della carrozzeria (nel menu, e per i bot uno diverso a testa).
const COLORI := [
	{"nome": "BIANCO", "c": Color(0.93, 0.93, 0.92)},
	{"nome": "ROSSO", "c": Color(0.78, 0.05, 0.05)},
	{"nome": "BLU", "c": Color(0.06, 0.18, 0.62)},
	{"nome": "GIALLO", "c": Color(0.98, 0.78, 0.05)},
	{"nome": "VERDE", "c": Color(0.08, 0.5, 0.18)},
	{"nome": "NERO", "c": Color(0.04, 0.04, 0.05)},
	{"nome": "ARANCIO", "c": Color(1.0, 0.42, 0.04)},
	{"nome": "AZZURRO", "c": Color(0.3, 0.68, 0.95)},
	{"nome": "VIOLA", "c": Color(0.42, 0.12, 0.62)},
	{"nome": "ROSA", "c": Color(1.0, 0.45, 0.7)},
	{"nome": "ARGENTO", "c": Color(0.62, 0.64, 0.68)},
]


static func dati(id: String) -> Dictionary:
	for m in LIST:
		if m["id"] == id:
			return m
	return LIST[0]


static func indice(id: String) -> int:
	for i in LIST.size():
		if LIST[i]["id"] == id:
			return i
	return 0
