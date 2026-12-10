extends Node
## AVVIO con AGGIORNAMENTO AUTOMATICO (scena principale: avvio.tscn).
## Solo in MauroCars.exe (dentro c'è res://versione.json, lo mette tools/crea_exe.py): legge versione.json dalla
## Release GitHub e scarica solo i pacchetti cambiati: gioco.pck (script e pista: 1-2 MB), modelli.pck (macchine e
## piloti, ~80 MB), mappa.pck (Bari, ~170 MB), in user://aggiornamenti/, e li carica SOPRA quello che c'è nell'exe. Poi apre main.tscn.
## Senza internet usa quello che ha già scaricato (se era per questo stesso exe). Dalla cartella del progetto
## (Gioca Mauro Cars.bat, prove --headless) non fa niente e apre subito il gioco.
## Cosa NON si aggiorna così: questo file, avvio.tscn e project.godot (sono già partiti): per quelli serve l'exe
## nuovo, e crea_exe.py --carica lo ricarica da solo.
## Prova in locale: --aggiorna_da=http://127.0.0.1:8765/ (al posto di GitHub), --aggiorna_prova (anche con --headless).

const URL := "https://github.com/fraga1111/MauroSlime/releases/download/mauro-cars-gioco/"
const DIR := "user://aggiornamenti/"
const PEZZI := ["mappa", "modelli", "gioco"]
const NOMI := {"mappa": "la mappa di Bari", "modelli": "le macchine", "gioco": "il gioco"}

var _args := {}
var _url := URL
var _scritta: Label
var _barra: ProgressBar
var _http: HTTPRequest


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.trim_prefix("--").split("=", true, 1)
		_args[kv[0]] = kv[1] if kv.size() > 1 else ""
	_url = String(_args.get("aggiorna_da", URL))
	var headless := DisplayServer.get_name() == "headless"
	if not FileAccess.file_exists("res://versione.json") or (headless and not _args.has("aggiorna_prova")):
		_parti.call_deferred()
		return
	_schermata()
	_aggiorna()


func _aggiorna() -> void:
	var emb := _json(FileAccess.get_file_as_string("res://versione.json"))
	var stato := _json(FileAccess.get_file_as_string(DIR + "stato.json"))
	DirAccess.make_dir_recursive_absolute(DIR)
	_mostra("Cerco aggiornamenti...", -1)
	var remoto := {}
	if await _scarica(_url + "versione.json", DIR + "remoto.json", 10.0):
		remoto = _json(FileAccess.get_file_as_string(DIR + "remoto.json"))
	print("aggiornamento: nell'exe ", emb, ", su GitHub ", str(remoto) if not remoto.is_empty() else "(non raggiungibile)")
	for p in PEZZI:
		var e := String(emb.get(p, ""))
		var c := String(stato.get(p, ""))
		var file: String = DIR + p + ".pck"
		var usa := false
		if not remoto.is_empty():
			var v := String(remoto.get(p, ""))
			if v == "" or v == e:
				usa = false                                     # l'exe è già a posto
			elif v == c and FileAccess.file_exists(file):
				usa = true                                      # scaricato le altre volte
			elif await _scarica(_url + p + ".pck", file + ".tmp", 0.0, "Aggiorno %s..." % NOMI[p]):
				DirAccess.remove_absolute(file)
				DirAccess.rename_absolute(file + ".tmp", file)
				stato[p] = v
				stato[p + "_su"] = e
				_salva_stato(stato)
				usa = true
			else:                                               # scaricamento non riuscito: come senza internet
				usa = c != "" and String(stato.get(p + "_su", "")) == e and FileAccess.file_exists(file)
		else:                                                   # senza internet: l'ultimo scaricato per QUESTO exe
			usa = c != "" and String(stato.get(p + "_su", "")) == e and FileAccess.file_exists(file)
		if usa:
			var ok := ProjectSettings.load_resource_pack(ProjectSettings.globalize_path(file), true)
			print("aggiornamento: %s %s (%s)" % [p, "caricato" if ok else "NON CARICATO", file])
	print("aggiornamento: versione di rete ", load("res://scripts/gara/rete.gd").versione())
	_parti()


## Scarica url in file. Ritorna true se è arrivato tutto (codice 200). attesa = secondi massimi (0 = senza limite).
func _scarica(url: String, file: String, attesa: float, scritta := "") -> bool:
	_http = HTTPRequest.new()
	_http.use_threads = true
	_http.download_file = file
	_http.timeout = attesa
	add_child(_http)
	if _http.request(url) != OK:
		_http.queue_free()
		return false
	if scritta != "":
		_mostra(scritta, 0)
	var r: Array = await _http.request_completed
	_http.queue_free()
	_http = null
	var ok: bool = int(r[0]) == HTTPRequest.RESULT_SUCCESS and int(r[1]) == 200
	if not ok:
		DirAccess.remove_absolute(file)
		print("aggiornamento: %s non scaricato (risultato %d, codice %d)" % [url.get_file(), int(r[0]), int(r[1])])
	return ok


func _process(_delta: float) -> void:
	if _http and _barra and _barra.visible and _http.get_body_size() > 0:
		_barra.value = 100.0 * _http.get_downloaded_bytes() / _http.get_body_size()
		(_barra.get_child(0) as Label).text = "%d / %d MB" % [_http.get_downloaded_bytes() >> 20, _http.get_body_size() >> 20]


func _parti() -> void:
	get_tree().change_scene_to_file("res://main.tscn")


func _salva_stato(stato: Dictionary) -> void:
	var f := FileAccess.open(DIR + "stato.json", FileAccess.WRITE)
	if f:
		f.store_string(JSON.stringify(stato, " "))


static func _json(testo: String) -> Dictionary:
	var v: Variant = JSON.parse_string(testo) if testo != "" else null
	return v if v is Dictionary else {}


# ---------------------------------------------------------------- schermata (scritta e barra)
func _schermata() -> void:
	var fondo := ColorRect.new()
	fondo.color = Color(0.08, 0.08, 0.1)
	fondo.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(fondo)
	var titolo := Label.new()
	titolo.text = "MAURO CARS"
	titolo.add_theme_font_size_override("font_size", 64)
	titolo.add_theme_color_override("font_color", Color(1.0, 0.8, 0.1))
	titolo.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	titolo.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	titolo.position.y = 260
	fondo.add_child(titolo)
	_scritta = Label.new()
	_scritta.add_theme_font_size_override("font_size", 30)
	_scritta.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_scritta.set_anchors_preset(Control.PRESET_CENTER)
	_scritta.size = Vector2(1000, 50)
	_scritta.position = Vector2(-500, -20)
	fondo.add_child(_scritta)
	_barra = ProgressBar.new()
	_barra.show_percentage = false
	_barra.set_anchors_preset(Control.PRESET_CENTER)
	_barra.size = Vector2(700, 34)
	_barra.position = Vector2(-350, 50)
	fondo.add_child(_barra)
	var mb := Label.new()
	mb.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	mb.set_anchors_preset(Control.PRESET_FULL_RECT)
	_barra.add_child(mb)


func _mostra(testo: String, valore: float) -> void:
	if _scritta:
		_scritta.text = testo
	if _barra:
		_barra.visible = valore >= 0.0
		_barra.value = maxf(valore, 0.0)
		(_barra.get_child(0) as Label).text = ""
