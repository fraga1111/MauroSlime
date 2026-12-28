extends RefCounted
## IMPOSTAZIONI E RECORD, salvati in user://mauro_cars.json
## (su Windows: %APPDATA%\Godot\app_userdata\Mauro Cars\mauro_cars.json).
##   impostazioni: macchina, colore, giri, bot, difficolta, camera, volume, schermo_intero, ultimo_ip, grafica,
##     grafica_scelta (l'ha scelta il giocatore nel menu?), grafica_auto (preset deciso dal gioco per ogni scheda video),
##     schede (FPS medi dell'ultima gara per ogni scheda video): vedi main.gd _scheda_giusta e _grafica_automatica
##   (nei record e nelle ultime gare la chiave "pilota" è l'auto con cui si è corso)
##   record: giro più veloce di sempre; gara più veloce per numero di giri; vittorie e gare fatte; ultime gare

const FILE := "user://mauro_cars.json"
const STORICO_MAX := 40

const IMPOSTAZIONI := {
	"macchina": "parente_agile", "colore": 0, "giri": 3, "bot": 5, "difficolta": "MEDIA",
	"camera": 0, "volume": 0.7, "schermo_intero": false, "ultimo_ip": "",
	"grafica": "MEDIO", "tempo": "GIORNO", "grafica_scelta": null, "grafica_auto": {}, "schede": {},
}

static var _dati := {}
static var di_prova := false     # prova automatica: le opzioni valgono solo in memoria, il file non si tocca


static func _carica() -> void:
	if not _dati.is_empty():
		return
	_dati = {"impostazioni": IMPOSTAZIONI.duplicate(), "record": {}, "storico": [], "vittorie": 0, "gare": 0}
	var f := FileAccess.open(FILE, FileAccess.READ)
	if f == null:
		return
	var letto: Variant = JSON.parse_string(f.get_as_text())
	if letto is Dictionary:
		for k in letto:
			_dati[k] = letto[k]
		var imp: Dictionary = _dati["impostazioni"]
		for k in IMPOSTAZIONI:
			if not imp.has(k):
				imp[k] = IMPOSTAZIONI[k]
		if String(imp["tempo"]) == "SOLE":                 # si chiamava così prima che ci fosse la NOTTE
			imp["tempo"] = "GIORNO"


static func _salva() -> void:
	if di_prova:
		return
	var f := FileAccess.open(FILE, FileAccess.WRITE)
	if f:
		f.store_string(JSON.stringify(_dati, " "))


static func imp(chiave: String) -> Variant:
	_carica()
	return _dati["impostazioni"].get(chiave, IMPOSTAZIONI.get(chiave))


static func metti(chiave: String, valore: Variant) -> void:
	_carica()
	_dati["impostazioni"][chiave] = valore
	_salva()


static func record() -> Dictionary:
	_carica()
	return _dati["record"]


static func storico() -> Array:
	_carica()
	return _dati["storico"]


static func vittorie() -> int:
	_carica()
	return int(_dati.get("vittorie", 0))


static func gare() -> int:
	_carica()
	return int(_dati.get("gare", 0))


## Fine gara: salva la tua gara. Ritorna i record battuti (testi da mostrare).
static func gara_finita(auto: String, giri: int, posizione: int, su: int, tempo: float,
		migliore: float, online: bool) -> Array:
	_carica()
	var battuti := []
	var data := Time.get_datetime_string_from_system(false, true)
	var rec: Dictionary = _dati["record"]
	if migliore < INF:
		var g: Dictionary = rec.get("giro", {})
		if g.is_empty() or migliore < float(g["tempo"]):
			rec["giro"] = {"tempo": migliore, "pilota": auto, "data": data}
			battuti.append("RECORD DEL GIRO!")
	if tempo > 0.0:
		var chiave := "gara_%d" % giri
		var r: Dictionary = rec.get(chiave, {})
		if r.is_empty() or tempo < float(r["tempo"]):
			rec[chiave] = {"tempo": tempo, "pilota": auto, "data": data}
			battuti.append("RECORD DELLA GARA A %d GIRI!" % giri)
	_dati["gare"] = gare() + 1
	if posizione == 1 and su > 1:
		_dati["vittorie"] = vittorie() + 1
	var st: Array = _dati["storico"]
	st.push_front({"data": data, "pilota": auto, "giri": giri, "posizione": posizione, "su": su,
			"tempo": tempo, "migliore": migliore if migliore < INF else -1.0, "online": online})
	while st.size() > STORICO_MAX:
		st.pop_back()
	_salva()
	return battuti
