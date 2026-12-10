extends Control
## MENU DI MAURO CARS: logo e voci a sinistra, la macchina scelta che gira a destra. Fatto per essere SEMPLICE:
##   garage      (la prima) NOME e MACCHINA (e colore, se la macchina si può verniciare) · AVANTI
##   principale  GIOCA OFFLINE · GIOCA ONLINE · cambia nome o macchina · RECORD · OPZIONI · ESCI
##   offline     PARTI! · giri · avversari
##   online      CREA PARTITA · le partite trovate sulla rete (ENTRA) · "entra con l'indirizzo IP" (ip)
##   stanza      chi c'è e con che macchina; chi ha creato la partita: PARTI!, giri, avversari
## INVITO: se un amico sulla stessa rete crea una partita, in alto lampeggia "MAURO HA CREATO UNA PARTITA: CLICCA
## QUI (o E) PER ENTRARE" (in gara offline lo dice la HUD, vedi main.gd _invito_gara).
##   opzioni     le cose che si cambiano di rado: difficoltà dei bot, telecamera, volume, schermo intero, tasti
## Una funzione per schermata (_schermata_<nome>); le voci si fanno con _voce(testo, azione, descrizione, frecce):
## con "frecce" (una funzione che riceve -1 o +1) la voce si cambia con SINISTRA/DESTRA.
## Si usa da tastiera (su/giù, invio, sinistra/destra, ESC indietro), col mouse o col joypad.
## Le scelte si salvano subito (scripts/gara/salvataggi.gd).

signal avvia_offline
signal ospita
signal unisciti(ip: String)
signal parti_rete
signal lascia_stanza

const Config := preload("res://scripts/config.gd")
const Salva := preload("res://scripts/gara/salvataggi.gd")
const Macchine := preload("res://scripts/dati/macchine.gd")
const Vetrina := preload("res://scripts/ui/vetrina.gd")
const Rete := preload("res://scripts/gara/rete.gd")
const Gara := preload("res://scripts/gara/gara.gd")

const GIALLO := Color(1.0, 0.82, 0.1)
const ROSSO := Color(0.88, 0.08, 0.06)
const DIFFICOLTA := ["FACILE", "MEDIA", "DIFFICILE"]

var rete: Node = null
var schermata := "principale"
var _colonna: VBoxContainer
var _voci: VBoxContainer
var _descr: Label
var _avviso: Label
var _avviso_t := 0.0
var _vetrina: Vetrina
var _font: Font
var _font_n: Font
var _ascolto: PacketPeerUDP
var _riprova_ascolto := 0.0   # se la porta dei fari è occupata, riprova ogni secondo
var _trovate := {}                 # ip -> [nome, giocatori, in_gara, versione, ultimo secondo]
var _trovate_disegnate := ""
var _ip_edit: LineEdit
var _t := 0.0
var _invito_btn: Button            # scritta lampeggiante "... HA CREATO UNA PARTITA: CLICCA QUI"
var _invito_stile: StyleBoxFlat
var _invito_ip := ""


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)   # (solo le ancore lascerebbero il menu grande 0: tutto ammucchiato in alto)
	var f := SystemFont.new()
	f.font_names = PackedStringArray(["Impact", "Arial Black", "Arial"])
	f.font_italic = true
	_font = f
	var g := SystemFont.new()
	g.font_names = PackedStringArray(["Arial", "Segoe UI"])
	g.font_weight = 700
	_font_n = g

	_vetrina = Vetrina.new()
	_vetrina.anchor_left = 0.42
	_vetrina.anchor_right = 1.0
	_vetrina.anchor_top = 0.08
	_vetrina.anchor_bottom = 0.86
	add_child(_vetrina)

	_colonna = VBoxContainer.new()
	_colonna.position = Vector2(70, 40)
	_colonna.custom_minimum_size = Vector2(620, 0)
	_colonna.add_theme_constant_override("separation", 6)
	add_child(_colonna)
	var logo := Label.new()
	logo.text = "MAURO CARS"
	logo.add_theme_font_override("font", _font)
	logo.add_theme_font_size_override("font_size", 104)
	logo.add_theme_color_override("font_color", GIALLO)
	logo.add_theme_color_override("font_outline_color", ROSSO)
	logo.add_theme_constant_override("outline_size", 22)
	_colonna.add_child(logo)
	var sotto := Label.new()
	sotto.text = "GARE PER LE STRADE DI BARI"
	sotto.add_theme_font_override("font", _font_n)
	sotto.add_theme_font_size_override("font_size", 20)
	sotto.add_theme_color_override("font_color", Color(1, 1, 1, 0.8))
	_colonna.add_child(sotto)
	var spazio := Control.new()
	spazio.custom_minimum_size = Vector2(0, 26)
	_colonna.add_child(spazio)
	_voci = VBoxContainer.new()
	_voci.add_theme_constant_override("separation", 2)
	_colonna.add_child(_voci)

	_descr = Label.new()
	_descr.anchor_top = 1.0
	_descr.anchor_bottom = 1.0
	_descr.anchor_right = 1.0
	_descr.offset_left = 70
	_descr.offset_top = -62           # sotto la fascia a scacchi (che sta tra -112 e -68)
	_descr.offset_bottom = -6
	_descr.offset_right = -70
	_descr.autowrap_mode = TextServer.AUTOWRAP_WORD
	_descr.add_theme_font_override("font", _font_n)
	_descr.add_theme_font_size_override("font_size", 19)
	_descr.add_theme_color_override("font_color", Color(1, 1, 1, 0.85))
	add_child(_descr)
	_avviso = Label.new()
	_avviso.anchor_left = 0.42
	_avviso.anchor_right = 1.0
	_avviso.offset_top = 30
	_avviso.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_avviso.autowrap_mode = TextServer.AUTOWRAP_WORD
	_avviso.add_theme_font_override("font", _font)
	_avviso.add_theme_font_size_override("font_size", 30)
	_avviso.add_theme_color_override("font_color", GIALLO)
	_avviso.add_theme_color_override("font_outline_color", Color.BLACK)
	_avviso.add_theme_constant_override("outline_size", 8)
	add_child(_avviso)
	_invito_stile = StyleBoxFlat.new()
	_invito_stile.bg_color = GIALLO
	_invito_stile.set_corner_radius_all(10)
	_invito_stile.set_content_margin_all(14)
	_invito_stile.border_color = Color.BLACK
	_invito_stile.set_border_width_all(4)
	_invito_btn = Button.new()
	_invito_btn.anchor_left = 0.45
	_invito_btn.anchor_right = 0.97
	_invito_btn.offset_top = 86
	_invito_btn.offset_bottom = 196
	_invito_btn.focus_mode = Control.FOCUS_NONE
	_invito_btn.add_theme_font_override("font", _font)
	_invito_btn.add_theme_font_size_override("font_size", 30)
	for st in ["normal", "hover", "pressed"]:
		_invito_btn.add_theme_stylebox_override(st, _invito_stile)
	_invito_btn.pressed.connect(_entra_invito)
	_invito_btn.visible = false
	add_child(_invito_btn)

	if rete:
		rete.connect("stanza_cambiata", _su_stanza)
	mostra("stanza" if rete and rete.get("online") else "garage")


func avvisa(testo: String, durata := 4.0) -> void:
	_avviso.text = testo
	_avviso_t = durata


func _exit_tree() -> void:
	if _ascolto:
		_ascolto.close()


# ---------------------------------------------------------------- sfondo

func _draw() -> void:
	var w := size.x
	var h := size.y
	draw_rect(Rect2(0, 0, w, h), Color(0.06, 0.06, 0.08))
	# strisce diagonali che scorrono
	var sposta := fmod(_t * 40.0, 160.0)
	for i in range(-4, int(w / 160.0) + 6):
		var x := i * 160.0 + sposta
		var poly := PackedVector2Array([Vector2(x, h), Vector2(x + 60, h), Vector2(x + 60 + h * 0.6, 0), Vector2(x + h * 0.6, 0)])
		draw_colored_polygon(poly, Color(0.12, 0.03, 0.03, 0.55))
	# fascia rossa dietro la colonna, bordo giallo
	draw_colored_polygon(PackedVector2Array([Vector2(0, 0), Vector2(760, 0), Vector2(640, h), Vector2(0, h)]), Color(0.02, 0.02, 0.03, 0.82))
	draw_line(Vector2(760, 0), Vector2(640, h), GIALLO, 4.0)
	# scacchi in basso
	var q := 22.0
	for x in int(w / q) + 1:
		for y in 2:
			if (x + y) % 2 == 0:
				draw_rect(Rect2(x * q, h - 112 + y * q, q, q), Color(0.9, 0.9, 0.9, 0.85))
			else:
				draw_rect(Rect2(x * q, h - 112 + y * q, q, q), Color(0.05, 0.05, 0.05, 0.85))


func _process(delta: float) -> void:
	_t += delta
	queue_redraw()
	_avviso_t -= delta
	if _avviso_t <= 0.0:
		_avviso.text = ""
	var mac := String(Salva.imp("macchina"))
	var col: Color = Macchine.COLORI[int(Salva.imp("colore")) % Macchine.COLORI.size()]["c"]
	_vetrina.mostra(mac, col)
	_vetrina.visible = schermata in ["garage", "principale", "offline", "online", "stanza"]
	_ascolta_fari()
	_aggiorna_invito()


func _ascolta_fari() -> void:
	var adesso := Time.get_ticks_msec() / 1000.0
	# già in una partita (anche la propria, col suo faro): i fari non servono e la porta si lascia libera
	# (sullo stesso PC la può prendere un'altra copia del gioco: una porta la ascolta un programma solo)
	if rete != null and bool(rete.get("online")):
		_trovate.clear()
		if _ascolto:
			_ascolto.close()
			_ascolto = null
		return
	if _ascolto == null:
		if adesso < _riprova_ascolto:
			return
		_riprova_ascolto = adesso + 1.0
		var a := PacketPeerUDP.new()
		if a.bind(Config.PORTA_FARO) != OK:
			return
		_ascolto = a
	while _ascolto.get_available_packet_count() > 0:
		var dati := _ascolto.get_packet().get_string_from_utf8()
		var ip := _ascolto.get_packet_ip()
		var p := dati.split("|")
		if p.size() >= 5 and p[0] == Rete.TAG:
			_trovate[ip] = [p[1], int(p[2]), p[3] == "1", p[4], adesso]
	for ip in _trovate.keys():
		if adesso - float(_trovate[ip][4]) > 3.5:
			_trovate.erase(ip)
	if schermata == "online":
		var firma := str(_trovate.keys()) + str(_trovate.values().map(func(v): return [v[1], v[2]]))
		if firma != _trovate_disegnate:
			_trovate_disegnate = firma
			mostra("online")


# ---------------------------------------------------------------- voci

func _voce(testo: String, azione: Callable, descrizione := "", frecce := Callable()) -> Button:
	var b := Button.new()
	b.text = testo
	b.flat = true
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	b.focus_mode = Control.FOCUS_ALL
	b.add_theme_font_override("font", _font)
	b.add_theme_font_size_override("font_size", 36)
	b.add_theme_color_override("font_color", Color(1, 1, 1, 0.82))
	b.add_theme_color_override("font_hover_color", GIALLO)
	b.add_theme_color_override("font_focus_color", GIALLO)
	b.add_theme_color_override("font_pressed_color", ROSSO)
	b.add_theme_color_override("font_outline_color", Color.BLACK)
	b.add_theme_constant_override("outline_size", 6)
	var vuoto := StyleBoxEmpty.new()
	b.add_theme_stylebox_override("focus", _stile_focus())
	b.add_theme_stylebox_override("hover", vuoto)
	if frecce.is_valid():
		b.set_meta("frecce", frecce)
	b.pressed.connect(func():
		if frecce.is_valid() and not azione.is_valid():
			frecce.call(1)
		elif azione.is_valid():
			azione.call())
	b.mouse_entered.connect(b.grab_focus)
	b.focus_entered.connect(func(): _descr.text = descrizione)
	_voci.add_child(b)
	return b


func _stile_focus() -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = Color(0.85, 0.07, 0.05, 0.35)
	s.border_color = GIALLO
	s.border_width_left = 6
	s.content_margin_left = 14
	return s


func _scritta(testo: String, dim := 20, col := Color(1, 1, 1, 0.85)) -> Label:
	var l := Label.new()
	l.text = testo
	l.add_theme_font_override("font", _font_n)
	l.add_theme_font_size_override("font_size", dim)
	l.add_theme_color_override("font_color", col)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD
	l.custom_minimum_size = Vector2(600, 0)
	_voci.add_child(l)
	return l


static func _frecce(valore: String) -> String:
	return "<  %s  >" % valore


func _input(event: InputEvent) -> void:
	if not is_visible_in_tree():
		return
	var f := get_viewport().gui_get_focus_owner()
	if f is LineEdit:
		if event.is_action_pressed("ui_cancel"):
			f.release_focus()
			get_viewport().set_input_as_handled()
		return
	if f is Button and f.has_meta("frecce"):
		var c: Callable = f.get_meta("frecce")
		if event.is_action_pressed("ui_left"):
			c.call(-1)
			get_viewport().set_input_as_handled()
		elif event.is_action_pressed("ui_right"):
			c.call(1)
			get_viewport().set_input_as_handled()
	if event.is_action_pressed("entra_partita") and _invito_ip != "":
		get_viewport().set_input_as_handled()
		_entra_invito()
		return
	if event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		if schermata == "stanza":
			lascia_stanza.emit()
			mostra("online")
		elif schermata == "ip":
			mostra("online")
		elif schermata == "principale":
			mostra("garage")
		elif schermata != "principale":
			mostra("principale")


## Ricostruisce la schermata (il fuoco resta sulla stessa voce, se c'è ancora).
func mostra(nome: String) -> void:
	var fuoco := 0
	var f := get_viewport().gui_get_focus_owner()
	if nome == schermata and f and f.get_parent() == _voci:
		fuoco = f.get_index()
	schermata = nome
	for c in _voci.get_children():
		_voci.remove_child(c)
		c.queue_free()
	match nome:
		"garage": _schermata_garage()
		"principale": _schermata_principale()
		"offline": _schermata_offline()
		"online": _schermata_online()
		"ip": _schermata_ip()
		"stanza": _schermata_stanza()
		"record": _schermata_record()
		"opzioni": _schermata_opzioni()
	var bottoni := _voci.get_children().filter(func(c): return c is Button or c is LineEdit)
	if not bottoni.is_empty():
		var scelto: Control = bottoni[0]
		for c in bottoni:
			if c.get_index() == fuoco:
				scelto = c
		_fuoco.call_deferred(scelto)


## Il fuoco va dato dopo (a fine fotogramma), ma solo se la voce c'è ancora: un altro mostra() nello stesso
## fotogramma l'avrebbe già tolta.
func _fuoco(c: Control) -> void:
	if is_instance_valid(c) and c.is_inside_tree():
		c.grab_focus()


# ---------------------------------------------------------------- schermate

## Titolo della schermata (giallo, sopra le voci).
func _titolo(testo: String) -> void:
	var l := _scritta(testo, 30, GIALLO)
	l.add_theme_font_override("font", _font)
	l.add_theme_color_override("font_outline_color", Color.BLACK)
	l.add_theme_constant_override("outline_size", 6)


## MACCHINA (e COLORE solo se la macchina si può verniciare: le altre hanno i loro colori).
## Le frecce cambiano; INVIO fa "invio" (nella prima schermata: AVANTI).
func _macchina_voci(invio: Callable) -> void:
	var m := Macchine.indice(String(Salva.imp("macchina")))
	var dm: Dictionary = Macchine.LIST[m]
	_voce("MACCHINA   " + _frecce(String(dm["nome"])), invio, String(dm["descrizione"]) +
			"  (%d km/h)" % int(float(dm["vel_max"]) * 3.6), func(d: int):
				Salva.metti("macchina", Macchine.LIST[posmod(m + d, Macchine.LIST.size())]["id"])
				_aggiorna_io()
				mostra(schermata))
	if not bool(dm.get("vernice", true)):
		return
	var c: int = Salva.imp("colore")
	_voce("COLORE   " + _frecce(String(Macchine.COLORI[c % Macchine.COLORI.size()]["nome"])), invio,
			"Il colore della tua carrozzeria.", func(d: int):
				Salva.metti("colore", posmod(c + d, Macchine.COLORI.size()))
				_aggiorna_io()
				mostra(schermata))


func _aggiorna_io() -> void:
	if rete:
		rete.call("cambia_io", info_io())


## Chi sono io (per la rete).
func info_io() -> Dictionary:
	return {"nome": String(Salva.imp("nome")), "pilota": int(Salva.imp("pilota")),
			"macchina": String(Salva.imp("macchina")), "colore": int(Salva.imp("colore"))}


## PRIMA SCHERMATA: nome e macchina (poi si sceglie solo dove giocare). Frecce = cambia, INVIO = avanti.
func _schermata_garage() -> void:
	_titolo("SCEGLI NOME E MACCHINA")
	var avanti := mostra.bind("principale")
	_macchina_voci(avanti)
	_nome_voce(avanti)
	_voce("AVANTI", avanti, "Vai a scegliere dove giocare: OFFLINE o ONLINE.")


func _schermata_principale() -> void:
	var dm := Macchine.dati(String(Salva.imp("macchina")))
	_titolo("%s   ·   %s" % [String(Salva.imp("nome")), String(dm["nome"])])
	_voce("GIOCA OFFLINE", mostra.bind("offline"), "Tu contro il computer sulla pista di Bari.")
	_voce("GIOCA ONLINE", mostra.bind("online"), "Con gli amici collegati alla stessa rete (casa, ufficio).")
	_voce("CAMBIA NOME O MACCHINA", mostra.bind("garage"), "Torna alla scelta del nome e della macchina.")
	_voce("RECORD", mostra.bind("record"), "Giro più veloce, gara più veloce, vittorie e ultime gare.")
	_voce("OPZIONI", mostra.bind("opzioni"), "Difficoltà dei bot, telecamera, volume, schermo intero e tasti.")
	_voce("ESCI", func(): get_tree().quit(), "Chiudi Mauro Cars.")


func _schermata_offline() -> void:
	var giri: int = Salva.imp("giri")
	var bot: int = Salva.imp("bot")
	_titolo("GARA OFFLINE")
	_voce("PARTI!", func(): avvia_offline.emit(), "Si parte dalla griglia: aspetta che si spengano le 5 luci rosse.")
	_voce("GIRI   " + _frecce(str(giri)), Callable(), "Quanti giri della pista (circa 2,5 km l'uno).", func(d: int):
		Salva.metti("giri", clampi(giri + d, Config.GIRI_MIN, Config.GIRI_MAX))
		mostra("offline"))
	_voce("AVVERSARI   " + _frecce(str(bot)), Callable(), "Quante macchine guidate dal computer (0 = da solo, contro il tempo).", func(d: int):
		Salva.metti("bot", clampi(bot + d, 0, Config.POSTI - 1))
		mostra("offline"))
	_voce("INDIETRO", mostra.bind("principale"))


func _schermata_online() -> void:
	_titolo("GIOCA ONLINE")
	_voce("CREA PARTITA", func(): ospita.emit(),
			"Apri una partita su questo computer: agli amici compare la scritta lampeggiante per entrare.")
	var ips := _trovate.keys()
	if ips.is_empty():
		_scritta("Cerco partite sulla rete...  (quando un amico crea una partita, compare qui)", 18, Color(1, 1, 1, 0.55))
	for ip in ips:
		var t: Array = _trovate[ip]
		var stato := "in gara, aspetta" if bool(t[2]) else "%d dentro" % int(t[1])
		var diversa := String(t[3]) != Rete.versione()
		_voce("ENTRA: PARTITA DI %s  (%s)" % [String(t[0]), stato], func(): unisciti.emit(String(ip)),
				("ATTENZIONE: avete versioni diverse del gioco, aggiornate tutti e due.  " if diversa else "") +
				"Entra nella partita di %s." % String(t[0]))
	_voce("NON LA TROVI? ENTRA CON L'IP", mostra.bind("ip"),
			"Se la partita dell'amico non compare: scrivi l'indirizzo che vede lui sul suo schermo.")
	_voce("INDIETRO", mostra.bind("principale"))


func _schermata_ip() -> void:
	_titolo("ENTRA CON L'INDIRIZZO IP")
	_scritta("Chi ha creato la partita lo vede scritto sul suo schermo (es. 192.168.1.20).", 18, Color(1, 1, 1, 0.7))
	var riga := HBoxContainer.new()
	_ip_edit = LineEdit.new()
	_ip_edit.placeholder_text = "192.168.1.20"
	_ip_edit.text = String(Salva.imp("ultimo_ip"))
	_ip_edit.custom_minimum_size = Vector2(380, 48)
	_ip_edit.add_theme_font_size_override("font_size", 26)
	_ip_edit.text_submitted.connect(func(_t: String): _entra_ip())
	riga.add_child(_ip_edit)
	_voci.add_child(riga)
	_voce("ENTRA", _entra_ip, "Entra nella partita a quell'indirizzo.")
	_voce("INDIETRO", mostra.bind("online"))


func _entra_ip() -> void:
	var ip := _ip_edit.text.strip_edges()
	if ip == "":
		avvisa("Scrivi l'indirizzo IP di chi ha creato la partita.")
		return
	Salva.metti("ultimo_ip", ip)
	unisciti.emit(ip)


## Il campo del nome; INVIO dentro il campo fa "invio".
func _nome_voce(invio := Callable()) -> void:
	var riga := HBoxContainer.new()
	var l := Label.new()
	l.text = "NOME   "
	l.add_theme_font_override("font", _font)
	l.add_theme_font_size_override("font_size", 36)
	l.add_theme_color_override("font_color", Color(1, 1, 1, 0.82))
	l.add_theme_color_override("font_outline_color", Color.BLACK)
	l.add_theme_constant_override("outline_size", 6)
	riga.add_child(l)
	var e := LineEdit.new()
	e.text = String(Salva.imp("nome"))
	e.max_length = 14
	e.custom_minimum_size = Vector2(300, 46)
	e.add_theme_font_size_override("font_size", 24)
	e.text_changed.connect(func(t: String):
		Salva.metti("nome", t.strip_edges().to_upper() if t.strip_edges() != "" else "PILOTA")
		_aggiorna_io())
	if invio.is_valid():
		e.text_submitted.connect(func(_t: String): invio.call())
	e.focus_entered.connect(func(): _descr.text = "Il tuo nome: lo vedono gli altri sopra la tua macchina e in classifica.")
	riga.add_child(e)
	_voci.add_child(riga)


func _schermata_stanza() -> void:
	if rete == null:
		return
	var ospito: bool = rete.get("ospito")
	var giocatori: Dictionary = rete.get("giocatori")
	var o: Dictionary = rete.get("opzioni")
	var capo := String((giocatori.get(1, {}) as Dictionary).get("nome", "?"))
	_titolo("PARTITA DI %s" % capo)
	for id in giocatori:
		var g: Dictionary = giocatori[id]
		var col: Color = Macchine.COLORI[int(g.get("colore", 0)) % Macchine.COLORI.size()]["c"]
		var l := _scritta("  ■  %s   ·   %s" % [String(g.get("nome", "?")),
				String(Macchine.dati(String(g.get("macchina", "agila")))["nome"])], 20, col.lightened(0.3))
		l.add_theme_color_override("font_outline_color", Color.BLACK)
		l.add_theme_constant_override("outline_size", 4)
	if ospito:
		var giri: int = o["giri"]
		var bot: int = o["bot"]
		_voce("PARTI!", func(): parti_rete.emit(), "Tutti in griglia: si parte quando sono pronti tutti.")
		_voce("GIRI   " + _frecce(str(giri)), Callable(), "Quanti giri della pista.", func(d: int):
			var n := clampi(giri + d, Config.GIRI_MIN, Config.GIRI_MAX)
			Salva.metti("giri", n)
			rete.call("cambia_opzioni", {"giri": n}))
		_voce("AVVERSARI   " + _frecce(str(bot)), Callable(),
				"Macchine del computer in più (al massimo %d macchine in tutto)." % Config.POSTI, func(d: int):
			var n := clampi(bot + d, 0, Config.POSTI - 1)
			Salva.metti("bot", n)
			rete.call("cambia_opzioni", {"bot": n}))
		_scritta("Agli amici sulla stessa rete compare la scritta per entrare.  Se non la vedono, il tuo indirizzo è: %s" % ", ".join(Rete.ip_locali()),
				16, Color(1, 1, 1, 0.55))
	else:
		_scritta("Giri: %d   ·   avversari del computer: %d" % [int(o["giri"]), int(o["bot"])], 20)
		_scritta("Aspetta che %s prema PARTI." % capo, 22, GIALLO)
	_voce("ESCI DALLA PARTITA", _esci_stanza, "Torna al menu online.")


func _esci_stanza() -> void:
	lascia_stanza.emit()
	mostra("online")


func _su_stanza() -> void:
	if schermata == "stanza":
		mostra("stanza")


# ---------------------------------------------------------------- invito (un amico ha creato una partita)

## La partita da proporre: un amico sulla stessa rete l'ha creata e non è ancora in gara (stessa versione).
## Vuoto se non c'è o se si è già in una partita.
func invito() -> Dictionary:
	if rete and bool(rete.get("online")):
		return {}
	for ip in _trovate:
		var t: Array = _trovate[ip]
		if not bool(t[2]) and String(t[3]) == Rete.versione():
			return {"ip": String(ip), "nome": String(t[0])}
	return {}


func _entra_invito() -> void:
	if _invito_ip != "":
		unisciti.emit(_invito_ip)


## Scritta lampeggiante in alto: "MAURO HA CREATO UNA PARTITA: CLICCA QUI PER ENTRARE".
func _aggiorna_invito() -> void:
	var inv := invito()
	_invito_ip = String(inv.get("ip", ""))
	_invito_btn.visible = _invito_ip != "" and schermata != "ip"
	if not _invito_btn.visible:
		return
	_invito_btn.text = "%s HA CREATO UNA PARTITA!\nCLICCA QUI (o premi E) PER ENTRARE" % String(inv["nome"])
	var acceso := fmod(_t, 0.7) < 0.42
	_invito_stile.bg_color = Color(1.0, 0.82, 0.1) if acceso else Color(0.88, 0.08, 0.06)
	_invito_btn.add_theme_color_override("font_color", Color.BLACK if acceso else Color.WHITE)
	_invito_btn.add_theme_color_override("font_hover_color", Color.BLACK if acceso else Color.WHITE)


func _schermata_record() -> void:
	var rec := Salva.record()
	_titolo("RECORD")
	var g: Dictionary = rec.get("giro", {})
	_scritta("Giro più veloce:  %s" % (("%s  ·  %s (%s)  ·  %s" % [Gara.tempo_testo(float(g["tempo"])), String(g["nome"]), String(g["pilota"]), String(g["data"]).substr(0, 10)]) if not g.is_empty() else "--"), 22)
	for giri in range(Config.GIRI_MIN, Config.GIRI_MAX + 1):
		var r: Dictionary = rec.get("gara_%d" % giri, {})
		if not r.is_empty():
			_scritta("Gara a %d giri:  %s  ·  %s (%s)" % [giri, Gara.tempo_testo(float(r["tempo"])), String(r["nome"]), String(r["pilota"])], 20)
	_scritta("Vittorie: %d su %d gare" % [Salva.vittorie(), Salva.gare()], 22)
	var st := Salva.storico()
	if not st.is_empty():
		_scritta("ULTIME GARE", 26, GIALLO)
	for i in mini(st.size(), 8):
		var s: Dictionary = st[i]
		var t := Gara.tempo_testo(float(s["tempo"])) if float(s["tempo"]) > 0.0 else "non arrivato"
		_scritta("%s   %d°/%d   %d giri   %s   %s%s" % [String(s["data"]).substr(0, 16).replace("T", " "), int(s["posizione"]), int(s["su"]),
				int(s["giri"]), t, String(s["pilota"]), "   (rete)" if bool(s.get("online", false)) else ""], 17, Color(1, 1, 1, 0.75))
	_voce("INDIETRO", mostra.bind("principale"))


func _schermata_opzioni() -> void:
	_titolo("OPZIONI")
	var dif := String(Salva.imp("difficolta"))
	_voce("DIFFICOLTÀ BOT   " + _frecce(dif), Callable(), "Quanto vanno forte le macchine del computer in curva e sul dritto.", func(d: int):
		Salva.metti("difficolta", DIFFICOLTA[posmod(DIFFICOLTA.find(dif) + d, DIFFICOLTA.size())])
		mostra("opzioni"))
	var cam: int = Salva.imp("camera")
	_voce("TELECAMERA   " + _frecce("DRONE" if cam == 1 else "ESTERNA"), Callable(),
			"Da dove guardi: ESTERNA (dietro la macchina) o DRONE (dall'alto). In gara si cambia con C.", func(_d: int):
		Salva.metti("camera", 1 - cam)
		mostra("opzioni"))
	var vol: float = Salva.imp("volume")
	_voce("VOLUME MOTORE   " + _frecce("%d%%" % int(round(vol * 100))), Callable(), "Il rombo della tua macchina (0 = muto).", func(d: int):
		Salva.metti("volume", clampf(snappedf(vol + d * 0.1, 0.1), 0.0, 1.0))
		mostra("opzioni"))
	var pieno: bool = Salva.imp("schermo_intero")
	_voce("SCHERMO INTERO   " + _frecce("SÌ" if pieno else "NO"), Callable(), "Gioca a tutto schermo.", func(_d: int):
		Salva.metti("schermo_intero", not pieno)
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN if not pieno else DisplayServer.WINDOW_MODE_WINDOWED)
		mostra("opzioni"))
	_scritta("TASTI:  W/S o frecce = gas e freno (da fermo retromarcia)  ·  A/D = sterzo  ·  SPAZIO = freno a mano (derapata)  ·  SHIFT = nitro  ·  C = telecamera  ·  Q = guarda dietro  ·  R = torna in pista  ·  L = fari  ·  TAB = classifica  ·  ESC = pausa/menu.   Va anche il joypad (grilletti, levetta, A freno a mano, X nitro, Y telecamera).", 16, Color(1, 1, 1, 0.65))
	_voce("INDIETRO", mostra.bind("principale"))
