extends RefCounted
## LE MAPPE del gioco e i loro punti (dove compaiono giocatore, nemici, squadre, graffette, veicoli).
## "ufficio" = la stanza di world/room.gd (metri reali x Config.S, punti in room.gd).
## Le altre sono zone vere esportate da Blender (tools/blender_mappa.py --esporta) in mappe/<id>/:
##   <id>.glb (grafica) + punti_gioco.json (punti già in metri di gioco). Le costruisce world/mappa_reale.gd.
## Per aggiungerne una: esportala da Blender e aggiungi una riga a LIST. Il menu crea la voce da solo.
## Chi ospita sceglie la mappa e la manda agli altri (game/rete.gd, "mappa" nelle info).
##
## ZONE PICCOLE (per il DEATHMATCH, game/deathmatch.gd): un pezzo di una mappa reale grande ("base" in LIST): il
## .glb è un RITAGLIO di quello grande (mappe/<id>/<id>.glb, tools/mappa_ritaglia_zona.py), punti_gioco.json e
## atmosfera.json sono quelli della mappa grande; cambiano solo il bordo (muri invisibili), i punti delle due squadre e le graffette, scritti in
## ZONE in metri della mappa (x est, y nord, come tools/mappa_cerca.py e planimetria_palazzi.txt).
## La città lontana dal bordo non si disegna (world/mappa_reale.gd, Config.DM_ZONE_VIEW): pesa meno.
## "modi" = in quali modi di gioco si può scegliere la mappa (menu): ondate, libero, coop, pvp, dm.
## La mappa grande intera (largo_adua) è solo per il modo LIBERO, da girare con calma.

const Config := preload("res://scripts/config.gd")
const Room := preload("res://scripts/world/room.gd")

const LIST := [
	{"id": "ufficio", "nome": "UFFICIO", "modi": ["ondate", "libero", "coop", "pvp"]},
	{"id": "piccolo", "nome": "ZONA PICCOLO BAR", "base": "largo_adua", "modi": ["dm", "ondate", "coop", "pvp", "libero"]},
	{"id": "largo_adua", "nome": "LARGO ADUA (Bari, intera)", "modi": ["libero"]},
]

## Zone piccole: punti in metri della mappa (x est, y nord). Squadra 1 e squadra 2: 3 posti ciascuna.
const ZONE := {
	# Largo Adua (Bari), disegnata dall'utente sulla foto dall'alto: da Largo Giordano Bruno (giardino Laforgia)
	# lungo il lungomare Araldo di Crollalanza fino all'imbocco di Piazza Diaz, tutto Largo Adua e Via Cognetti
	# tra Via de Nicolò e Via Abbrescia (Piccolo Bar). Circa 15.000 m². Fuori dal bordo: muri invisibili e
	# città scurita (Config.DM_ZONE_BUIO). Squadra 1 nasce a Largo Giordano Bruno (nord), squadra 2 in fondo a
	# Via Abbrescia (sud): tra le due c'è l'isolato dei palazzi, nessuna vede l'altra.
	"piccolo": {
		"bordo": [[-108, 144], [-68, 127], [-11, 78], [19, 59], [57, 39], [58, 32], [54, 16], [41, -3], [30, -14],
				[2, -29], [-19, -33], [-52, -30], [-63, -11], [-70, 10], [-75, 35], [-79, 62], [-81, 74], [-101, 77],
				[-106, 97]],
		"squadra1": [[-102, 118], [-101.5, 110], [-101, 102]],
		"squadra2": [[-21.6, -27], [-21.3, -22], [-21.0, -17]],
		"graffette": [[-50, 92], [-25, 35], [10, -0.5], [-45, -5], [40, 30]],
	},
}

static var scelta := "ufficio"       # mappa della prossima partita (menu, --mappa=ID, o chi ospita)
static var _cache := {}              # id -> punti_gioco.json letto


## Mappa (.glb e punti_gioco.json) da caricare per la mappa id: per una zona piccola è quella grande.
static func glb(id: String) -> String:
	for m in LIST:
		if m["id"] == id:
			return String(m.get("base", id))
	return id


## Il .glb da caricare per la mappa id: il RITAGLIO della zona (mappe/<id>/<id>.glb, lo fa
## tools/mappa_ritaglia_zona.py) se c'è, altrimenti quello della mappa grande.
static func scena(id: String) -> String:
	var p := "res://mappe/%s/%s.glb" % [id, id]
	if ResourceLoader.exists(p):
		return p
	var b := glb(id)
	return "res://mappe/%s/%s.glb" % [b, b]


## La mappa id c'è su questo PC? La mappa grande (largo_adua.glb, 160 MB) non sta su GitHub: chi ha scaricato
## il gioco da lì non ce l'ha e non la vede nel menu (le zone piccole invece hanno il loro ritaglio).
static func disponibile(id: String) -> bool:
	return id == "ufficio" or ResourceLoader.exists(scena(id))


## Modi in cui si può giocare sulla mappa id (vedi "modi" in LIST). Vuoto se la mappa non c'è su questo PC.
static func modi(id: String) -> Array:
	for m in LIST:
		if m["id"] == id:
			return m.get("modi", []) if disponibile(id) else []
	return []


## Zona piccola scelta (vuota se è una mappa intera).
static func zona() -> Dictionary:
	return ZONE.get(scelta, {})


## Punto di una zona (x est, y nord) -> metri di gioco (un metro sopra il suolo: si cade giù).
static func _z(a: Array) -> Vector3:
	return Vector3(float(a[0]), 1.0, -float(a[1]))


static func _zlista(chiave: String) -> Array:
	var out := []
	for a in zona().get(chiave, []):
		out.append(_z(a))
	return out


## DEATHMATCH: i punti di comparsa della squadra team (0 o 1), metri di gioco.
static func team_spawns(team: int) -> Array:
	if not zona().is_empty():
		return _zlista("squadra1" if team == 0 else "squadra2")
	if team == 0:
		var p := player_spawn()
		return [p, p + Vector3(Config.SPAWN_SPREAD, 0, 0), p - Vector3(Config.SPAWN_SPREAD, 0, 0)]
	return enemy_spawns()


## Macchinina e aeroplanino ci sono solo sulle mappe intere (nelle zone piccole resterebbero fuori dal bordo).
static func veicoli() -> bool:
	return zona().is_empty()


static func nome(id: String) -> String:
	for m in LIST:
		if m["id"] == id:
			return String(m["nome"])
	return id.to_upper()


static func esiste(id: String) -> bool:
	for m in LIST:
		if m["id"] == id:
			return disponibile(id)
	return false


static func reale() -> bool:
	return scelta != "ufficio"


## Punti della mappa scelta (vuoto per l'ufficio).
static func punti() -> Dictionary:
	if not reale():
		return {}
	if not _cache.has(scelta):
		var f := FileAccess.open("res://mappe/%s/punti_gioco.json" % glb(scelta), FileAccess.READ)
		_cache[scelta] = JSON.parse_string(f.get_as_text()) if f else {}
	return _cache[scelta]


static func _v(a: Array) -> Vector3:
	return Vector3(float(a[0]), float(a[1]), float(a[2]))


static func _lista(chiave: String) -> Array:
	var out := []
	for a in punti().get(chiave, []):
		out.append(_v(a))
	return out


## Tutte le funzioni qui sotto rispondono in METRI DI GIOCO.
static func player_spawn() -> Vector3:
	if not zona().is_empty():
		return _z(zona()["squadra1"][0])
	return _v(punti()["giocatore"]) if reale() else Room.PLAYER_SPAWN * Config.S


static func enemy_spawns() -> Array:
	if not zona().is_empty():
		return _zlista("squadra2") + _zlista("graffette")
	if reale():
		return _lista("nemici")
	var out := []
	for p in Room.ENEMY_SPAWNS:
		out.append(p * Config.S)
	return out


## Punto di comparsa "in alto" (sopra l'isola dell'ufficio): si usa solo dopo qualche ondata.
static func spawn_alto(p: Vector3) -> bool:
	return not reale() and p.y > 0.5 * Config.S


static func pickup_spots() -> Array:
	if not zona().is_empty():
		return _zlista("graffette")
	if reale():
		return _lista("graffette")
	var out := []
	for p in Room.PICKUP_SPOTS:
		out.append(p * Config.S)
	return out


static func car_spot() -> Vector3:
	return _v(punti()["macchinina"]) if reale() else Room.CAR_SPOT * Config.S


static func car_yaw() -> float:
	return float(punti()["macchinina_yaw"]) if reale() else Room.CAR_YAW


static func plane_spot() -> Vector3:
	return _v(punti()["aeroplanino"]) if reale() else Room.PLANE_SPOT * Config.S


static func plane_yaw() -> float:
	return float(punti()["aeroplanino_yaw"]) if reale() else Room.PLANE_YAW


## Angoli dell'area giocabile (muri invisibili), metri di gioco. Vuoto per l'ufficio (ha i suoi muri).
static func bordo() -> Array:
	if not zona().is_empty():
		var out := []
		for a in zona()["bordo"]:
			out.append(Vector3(float(a[0]), 0.0, -float(a[1])))
		return out
	return _lista("bordo")


## Zona dove calcolare la navigazione dei nemici (AABB vuoto = tutta la stanza).
static func nav_aabb() -> AABB:
	var b := bordo()
	if b.is_empty():
		return AABB()
	var box := AABB(b[0], Vector3.ZERO)
	for p in b:
		box = box.expand(p)
	box.position.y = -2.0
	box.size.y = 30.0
	return box
