extends RefCounted
## LE MAPPE del gioco e i loro punti (dove compaiono giocatore, nemici, graffette, veicoli).
## "ufficio" = la stanza di world/room.gd (metri reali x Config.S, punti in room.gd).
## Le altre sono zone vere esportate da Blender (tools/blender_mappa.py --esporta) in mappe/<id>/:
##   <id>.glb (grafica) + punti_gioco.json (punti già in metri di gioco). Le costruisce world/mappa_reale.gd.
## Per aggiungerne una: esportala da Blender e aggiungi una riga a LIST. Il menu crea il pulsante da solo.
## Chi ospita sceglie la mappa e la manda agli altri (game/rete.gd, "mappa" nelle info).

const Config := preload("res://scripts/config.gd")
const Room := preload("res://scripts/world/room.gd")

const LIST := [
	{"id": "ufficio", "nome": "UFFICIO"},
	{"id": "largo_adua", "nome": "LARGO ADUA (Bari)"},
]

static var scelta := "ufficio"       # mappa della prossima partita (menu, --mappa=ID, o chi ospita)
static var _cache := {}              # id -> punti_gioco.json letto


static func nome(id: String) -> String:
	for m in LIST:
		if m["id"] == id:
			return String(m["nome"])
	return id.to_upper()


static func esiste(id: String) -> bool:
	for m in LIST:
		if m["id"] == id:
			return true
	return false


static func reale() -> bool:
	return scelta != "ufficio"


## Punti della mappa scelta (vuoto per l'ufficio).
static func punti() -> Dictionary:
	if not reale():
		return {}
	if not _cache.has(scelta):
		var f := FileAccess.open("res://mappe/%s/punti_gioco.json" % scelta, FileAccess.READ)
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
	return _v(punti()["giocatore"]) if reale() else Room.PLAYER_SPAWN * Config.S


static func enemy_spawns() -> Array:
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
