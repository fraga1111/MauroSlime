extends Control
## MENU DI MAURO CARS: buio, pochissime cose, tutto al centro (richiesta dell'utente: deve restare SEMPLICE).
##   garage      (la prima) SOLO l'auto al centro e il suo nome sotto. Sinistra/destra = altra auto, INVIO o clic = avanti
##   principale  GIOCA OFFLINE · GIOCA ONLINE; in alto a destra coppa (record) e ingranaggio (opzioni)
##   offline     giri · bot · PARTI
##   online      CREA PARTITA · IP · il riquadro grande: si accende quando un amico ha creato la partita, si preme ed entri
##   stanza      le auto di chi c'è; chi ha creato la partita sceglie giri e bot e preme PARTI
##   opzioni     le cose che si cambiano di rado: difficoltà dei bot, telecamera, volume, schermo intero, tasti
## Non esistono nomi dei giocatori: ognuno è la sua auto. Non c'è ESCI: si chiude con la X della finestra.
## Per tornare indietro: freccia in alto a sinistra o ESC (dalla schermata principale ESC riporta alla scelta dell'auto).
##
## Una funzione per schermata (_schermata_<nome>, le apre mostra(nome)); i pezzi si fanno con _titoletto, _voce, _valore,
## _nota e _icona. Aspetto dei pezzi in pulsante.gd, caratteri e colori in stile.gd, l'auto in vetrina.gd.
## Le misure sono per una finestra alta 900: se è più grande o più piccola si ingrandisce tutto insieme.
## Le scelte si salvano subito (scripts/gara/salvataggi.gd).

signal avvia_offline
signal ospita
signal unisciti(ip: String)
signal parti_rete
signal lascia_stanza
signal fine_opzioni                    # uscendo dalle opzioni: il preset ALTO vuole un altro motore grafico (main.gd)

const Config := preload("res://scripts/config.gd")
const Salva := preload("res://scripts/gara/salvataggi.gd")
const Qualita := preload("res://scripts/qualita.gd")
const Atmosfera := preload("res://scripts/pista/atmosfera.gd")
const Macchine := preload("res://scripts/dati/macchine.gd")
const Vetrina := preload("res://scripts/ui/vetrina.gd")
const Pulsante := preload("res://scripts/ui/pulsante.gd")
const Stile := preload("res://scripts/ui/stile.gd")
const Rete := preload("res://scripts/gara/rete.gd")
const Gara := preload("res://scripts/gara/gara.gd")

const DIFFICOLTA := ["FACILE", "MEDIA", "DIFFICILE"]
const STANZE_MAX := 3              # partite di amici mostrate insieme nel riquadro grande
const FRECCE_TEMPO := 1.6          # garage: le freccette ai lati restano tanti secondi dopo che il mouse si ferma

## Dove porta la freccia indietro (e ESC). Dal garage non si torna: è la prima.
const INDIETRO := {"principale": "garage", "offline": "principale", "online": "principale", "ip": "online",
		"stanza": "online", "record": "principale", "opzioni": "principale"}

var rete: Node = null
var schermata := ""
var _vetrina: Vetrina
var _nome_auto: Control            # il nome sotto l'auto (garage)
var _voci: VBoxContainer           # la colonna al centro
var _angoli: Control               # icone negli angoli e freccette del garage
var _avviso: Label
var _avviso_t := 0.0
var _alone: GradientTexture2D
var _primo: Control                # la voce scelta quando si apre la schermata
var _stanze: VBoxContainer         # il riquadro grande di "online"
var _online_btn: Pulsante
var _ip_edit: LineEdit
var _frecce_t := 0.0
var _nome_t := 1.0                 # 0 -> 1: il nome dell'auto si accende quando cambia
var _ascolto: PacketPeerUDP
var _riprova_ascolto := 0.0        # se la porta dei fari è occupata, riprova ogni secondo
var _trovate := {}                 # ip -> [auto, giocatori, in_gara, versione, ultimo secondo]
var _trovate_disegnate := ""
var _invito_ip := ""


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)   # (solo le ancore lascerebbero il menu grande 0: tutto ammucchiato in alto)
	var g := Gradient.new()
	g.colors = PackedColorArray([Color.WHITE, Color(1, 1, 1, 0.32), Color(1, 1, 1, 0)])
	g.offsets = PackedFloat32Array([0.0, 0.4, 1.0])
	_alone = GradientTexture2D.new()
	_alone.gradient = g
	_alone.fill = GradientTexture2D.FILL_RADIAL
	_alone.fill_from = Vector2(0.5, 0.5)
	_alone.fill_to = Vector2(1.0, 0.5)
	_alone.width = 512
	_alone.height = 512

	_vetrina = Vetrina.new()
	_pieno(_vetrina)
	_nome_auto = Control.new()
	_nome_auto.draw.connect(_disegna_nome)
	_pieno(_nome_auto)
	var centro := CenterContainer.new()
	_pieno(centro)
	_voci = VBoxContainer.new()
	_voci.alignment = BoxContainer.ALIGNMENT_CENTER
	_voci.mouse_filter = Control.MOUSE_FILTER_IGNORE
	centro.add_child(_voci)
	_angoli = Control.new()
	_pieno(_angoli)
	_avviso = _etichetta("", 26, Color.WHITE)
	_avviso.anchor_right = 1.0
	_avviso.anchor_top = 1.0
	_avviso.anchor_bottom = 1.0
	_avviso.offset_top = -90
	_avviso.offset_bottom = -30
	add_child(_avviso)

	visibility_changed.connect(_scala_finestra)
	_scala_finestra()
	if rete:
		rete.connect("stanza_cambiata", _su_stanza)
	mostra("stanza" if rete and rete.get("online") else "garage")


func _pieno(c: Control) -> void:
	c.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(c)


func _exit_tree() -> void:
	if _ascolto:
		_ascolto.close()


## Il menu è disegnato per 900 di altezza: con finestre diverse Godot ingrandisce tutto insieme. Solo nel menu: in gara
## l'HUD continua a usare i pixel veri della finestra.
func _scala_finestra() -> void:
	var w := get_window()
	w.content_scale_size = Vector2i(1600, 900)
	w.content_scale_aspect = Window.CONTENT_SCALE_ASPECT_EXPAND
	w.content_scale_mode = Window.CONTENT_SCALE_MODE_CANVAS_ITEMS if is_visible_in_tree() else Window.CONTENT_SCALE_MODE_DISABLED


func avvisa(testo: String, durata := 4.0) -> void:
	_avviso.text = testo
	_avviso_t = durata


func _neon() -> Color:
	return Macchine.dati(String(Salva.imp("macchina")))["neon"]


# ---------------------------------------------------------------- disegno

## Sfondo delle schermate senza auto: buio, con la luce dell'auto scelta che sale dal basso.
func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Stile.FONDO)
	var r := Vector2(size.x * 1.3, size.y * 0.9)
	draw_texture_rect(_alone, Rect2(Vector2(size.x / 2.0, size.y * 1.06) - r / 2.0, r), false, Color(_neon(), 0.2))


func _disegna_nome() -> void:
	var dati := Macchine.dati(String(Salva.imp("macchina")))
	var c := Vector2(size.x / 2.0, size.y * 0.845)
	Stile.scritta(_nome_auto, Stile.grande(), String(dati["nome"]), c, 112, Color(1, 1, 1, _nome_t), dati["neon"], _nome_t)


func _process(delta: float) -> void:
	_avviso_t -= delta
	if _avviso_t <= 0.0:
		_avviso.text = ""
	_ascolta_fari()
	_invito_ip = String(invito().get("ip", ""))
	if schermata == "online" and _firma_trovate() != _trovate_disegnate:
		_riempi_stanze()
	if is_instance_valid(_online_btn):
		_online_btn.segnale = _invito_ip != ""
	if schermata == "garage":
		_frecce_t -= delta
		for b in _angoli.get_children():
			b.visibile = clampf(_frecce_t * 3.0, 0.0, 1.0)
		if _nome_t < 1.0:
			_nome_t = minf(_nome_t + delta * 3.0, 1.0)
			_nome_auto.queue_redraw()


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


func _firma_trovate() -> String:
	return str(_trovate.keys()) + str(_trovate.values().map(func(v): return v.slice(0, 4)))


# ---------------------------------------------------------------- tasti e mouse

func _input(event: InputEvent) -> void:
	if not is_visible_in_tree():
		return
	var f := get_viewport().gui_get_focus_owner()
	var fatto := true
	if event.is_action_pressed("ui_cancel"):
		indietro()
	elif f is LineEdit:
		return
	elif event.is_action_pressed("entra_partita") and _invito_ip != "" and schermata in ["principale", "online"]:
		unisciti.emit(_invito_ip)
	elif schermata == "garage":
		if event is InputEventMouseMotion:
			_frecce_t = FRECCE_TEMPO
			fatto = false
		elif event.is_action_pressed("ui_left"):
			_cambia_auto(-1)
		elif event.is_action_pressed("ui_right"):
			_cambia_auto(1)
		elif event.is_action_pressed("ui_accept"):
			mostra("principale")
		else:
			fatto = false
	elif f is Pulsante and f.tipo == Pulsante.Tipo.VALORE and event.is_action_pressed("ui_left"):
		f.muovi(-1)
	elif f is Pulsante and f.tipo == Pulsante.Tipo.VALORE and event.is_action_pressed("ui_right"):
		f.muovi(1)
	else:
		fatto = false
	if fatto and is_inside_tree():
		get_viewport().set_input_as_handled()


## Clic sull'auto (non sulle freccette ai lati): avanti.
func _gui_input(event: InputEvent) -> void:
	if schermata == "garage" and event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		accept_event()
		mostra("principale")


func indietro() -> void:
	if not INDIETRO.has(schermata):
		return
	if schermata == "stanza":
		lascia_stanza.emit()
	mostra(INDIETRO[schermata])


# ---------------------------------------------------------------- pezzi

## Apre una schermata. Se è già aperta la rifà lasciando scelta la stessa voce (la stanza, quando entra qualcuno).
func mostra(nome: String) -> void:
	var stessa := nome == schermata
	var f := get_viewport().gui_get_focus_owner()
	var posto := f.get_index() if stessa and f and f.get_parent() == _voci else -1
	if not stessa:
		_avviso_t = 0.0
	if schermata == "opzioni" and not stessa:
		fine_opzioni.emit()
	schermata = nome
	_primo = null
	_online_btn = null
	_stanze = null
	for contenitore in [_voci, _angoli]:
		for c in contenitore.get_children():
			contenitore.remove_child(c)
			c.queue_free()
	var garage := nome == "garage"
	_vetrina.visible = garage
	_nome_auto.visible = garage
	_voci.add_theme_constant_override("separation", 10)
	if INDIETRO.has(nome) and nome != "principale":
		_icona(Pulsante.Tipo.INDIETRO, indietro, 0.0, 40.0)
	match nome:
		"garage": _schermata_garage()
		"principale": _schermata_principale()
		"offline": _schermata_offline()
		"online": _schermata_online()
		"ip": _schermata_ip()
		"stanza": _schermata_stanza()
		"record": _schermata_record()
		"opzioni": _schermata_opzioni()
	queue_redraw()
	if posto >= 0 and posto < _voci.get_child_count() and _voci.get_child(posto) is Pulsante:
		_primo = _voci.get_child(posto)
		_primo.luce = 1.0
	_scegli_primo.call_deferred()


## La voce si sceglie a fine fotogramma: un altro mostra() nello stesso fotogramma potrebbe averla già tolta.
func _scegli_primo() -> void:
	if is_instance_valid(_primo) and _primo.is_inside_tree():
		_primo.grab_focus()


func _pulsante(tipo: int, azione: Callable) -> Pulsante:
	var b := Pulsante.new()
	b.tipo = tipo
	b.neon = _neon()
	if azione.is_valid():
		b.pressed.connect(azione)
	return b


## Una parola grande da premere.
func _voce(testo: String, azione: Callable, dim := 64) -> Pulsante:
	var b := _pulsante(Pulsante.Tipo.VOCE, azione)
	b.testo = testo
	b.dim = dim
	b.custom_minimum_size = Vector2(maxf(Stile.larghezza(Stile.voce(), testo, dim) + 60.0, 360.0), dim * 1.35)
	b.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	_voci.add_child(b)
	return b


## Etichetta e valore tra due freccette. "cambia" riceve -1 o +1, salva e ritorna il testo nuovo.
func _valore(testo: String, valore: String, larga: float, dim: int, cambia: Callable) -> Pulsante:
	var b := _pulsante(Pulsante.Tipo.VALORE, Callable())
	b.testo = testo
	b.valore = valore
	b.cambia = cambia
	b.dim = dim
	b.custom_minimum_size = Vector2(larga, dim * 1.4)
	b.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	_voci.add_child(b)
	return b


## Icona in un angolo. lato = 0 a sinistra, 1 a destra; x = distanza dal bordo.
func _icona(tipo: int, azione: Callable, lato: float, x: float) -> Pulsante:
	var b := _pulsante(tipo, azione)
	b.anchor_left = lato
	b.anchor_right = lato
	b.offset_left = x if lato == 0.0 else -x - 72.0
	b.offset_right = b.offset_left + 72.0
	b.offset_top = 32.0
	b.offset_bottom = 104.0
	_angoli.add_child(b)
	return b


func _etichetta(testo: String, dim: int, col: Color, f: Font = null) -> Label:
	var l := Label.new()
	l.text = testo
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.add_theme_font_override("font", f if f else Stile.piccolo())
	l.add_theme_font_size_override("font_size", dim)
	l.add_theme_color_override("font_color", col)
	return l


## Il nome della schermata: piccolo, grigio, centrato sopra tutto.
func _titoletto(testo: String) -> void:
	_voci.add_child(_etichetta(testo, 24, Stile.GRIGIO))
	_spazio(22)


func _nota(testo: String, dim := 24, col := Color(1, 1, 1, 0.6), f: Font = null) -> Label:
	var l := _etichetta(testo, dim, col, f)
	_voci.add_child(l)
	return l


func _spazio(alto: float) -> void:
	var s := Control.new()
	s.custom_minimum_size.y = alto
	s.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_voci.add_child(s)


func _aggiorna_io() -> void:
	if rete:
		rete.call("cambia_io", info_io())


## Chi sono io (per la rete e per la griglia): la mia auto. Il "nome" è quello dell'auto.
static func info_io() -> Dictionary:
	var mac := String(Salva.imp("macchina"))
	return {"nome": String(Macchine.dati(mac)["nome"]), "macchina": mac, "colore": int(Salva.imp("colore"))}


# ---------------------------------------------------------------- schermate

## PRIMA SCHERMATA: solo l'auto e il suo nome.
func _schermata_garage() -> void:
	for tipo in [Pulsante.Tipo.PRIMA, Pulsante.Tipo.DOPO]:
		var d := -1 if tipo == Pulsante.Tipo.PRIMA else 1
		var b := _pulsante(tipo, _cambia_auto.bind(d))
		b.focus_mode = Control.FOCUS_NONE
		b.visibile = 0.0
		b.anchor_bottom = 1.0
		b.anchor_left = 0.0 if d < 0 else 0.8
		b.anchor_right = 0.2 if d < 0 else 1.0
		_angoli.add_child(b)
	_metti_auto(0)


func _cambia_auto(d: int) -> void:
	var i := Macchine.indice(String(Salva.imp("macchina")))
	Salva.metti("macchina", Macchine.LIST[posmod(i + d, Macchine.LIST.size())]["id"])
	_aggiorna_io()
	_nome_t = 0.0
	_metti_auto(d)


func _metti_auto(verso: int) -> void:
	var col: Color = Macchine.COLORI[int(Salva.imp("colore")) % Macchine.COLORI.size()]["c"]
	_vetrina.mostra(String(Salva.imp("macchina")), col, verso)
	_nome_auto.queue_redraw()


func _schermata_principale() -> void:
	_primo = _voce("GIOCA OFFLINE", mostra.bind("offline"), 88)
	_online_btn = _voce("GIOCA ONLINE", mostra.bind("online"), 88)
	_icona(Pulsante.Tipo.RECORD, mostra.bind("record"), 1.0, 128.0)
	_icona(Pulsante.Tipo.OPZIONI, mostra.bind("opzioni"), 1.0, 40.0)


func _schermata_offline() -> void:
	_titoletto("offline")
	_giri_e_bot(func(_o: Dictionary): pass)
	_cielo(460.0, 52)
	_spazio(26)
	_primo = _voce("PARTI", func(): avvia_offline.emit(), 88)


## CIELO: GIORNO, NOTTE o PIOGGIA (solo grafica: online ognuno ha il suo, quello scelto qui o nelle OPZIONI).
func _cielo(larga: float, dim: int) -> void:
	_valore("CIELO", String(Salva.imp("tempo")), larga, dim, func(d: int) -> String:
		var t := Atmosfera.altro(String(Salva.imp("tempo")), d)
		Salva.metti("tempo", t)
		return t)


## Le righe GIRI e BOT (offline e stanza). "poi" riceve la scelta appena cambiata, per dirla agli altri in rete.
func _giri_e_bot(poi: Callable) -> void:
	_valore("GIRI", str(int(Salva.imp("giri"))), 460.0, 52, func(d: int) -> String:
		var n := clampi(int(Salva.imp("giri")) + d, Config.GIRI_MIN, Config.GIRI_MAX)
		Salva.metti("giri", n)
		poi.call({"giri": n})
		return str(n))
	_valore("BOT", str(int(Salva.imp("bot"))), 460.0, 52, func(d: int) -> String:
		var n := clampi(int(Salva.imp("bot")) + d, 0, Config.POSTI - 1)
		Salva.metti("bot", n)
		poi.call({"bot": n})
		return str(n))


func _schermata_online() -> void:
	_titoletto("online")
	_primo = _voce("CREA PARTITA", func(): ospita.emit())
	_voce("IP", mostra.bind("ip"))
	_spazio(26)
	_stanze = VBoxContainer.new()
	_stanze.custom_minimum_size = Vector2(860, 260)
	_stanze.add_theme_constant_override("separation", 14)
	_voci.add_child(_stanze)
	_riempi_stanze()
	if _invito_ip != "":
		_primo = _stanze.get_child(0)


## Il riquadro grande: spento se nessuno ha creato la partita; se c'è, si preme e si entra.
func _riempi_stanze() -> void:
	_trovate_disegnate = _firma_trovate()
	var scelto := false
	for c in _stanze.get_children():
		scelto = scelto or c.has_focus()
		_stanze.remove_child(c)
		c.queue_free()
	var ips := _trovate.keys().slice(0, STANZE_MAX)
	# prima quelle in cui si può entrare
	ips.sort_custom(func(a, b): return _si_entra(_trovate[a]) and not _si_entra(_trovate[b]))
	for ip in ips:
		var t: Array = _trovate[ip]
		var b := _pulsante(Pulsante.Tipo.STANZA, func(): unisciti.emit(String(ip)))
		b.testo = "ENTRA"
		b.sotto = String(t[0]) if ips.size() == 1 else "%s   %s" % [t[0], ip]
		b.dim = 92 if ips.size() == 1 else 40
		if not _si_entra(t):
			b.disabled = true
			b.testo = "IN GARA" if bool(t[2]) else "VERSIONE DIVERSA"
			b.sotto = "si entra quando finiscono" if bool(t[2]) else "aggiornate il gioco tutti e due"
			b.focus_mode = Control.FOCUS_NONE
		b.size_flags_vertical = Control.SIZE_EXPAND_FILL
		_stanze.add_child(b)
	if ips.is_empty():
		var b := _pulsante(Pulsante.Tipo.STANZA, Callable())
		b.disabled = true
		b.focus_mode = Control.FOCUS_NONE
		b.sotto = "nessuna partita aperta"
		b.size_flags_vertical = Control.SIZE_EXPAND_FILL
		_stanze.add_child(b)
	elif scelto and _stanze.get_child(0).focus_mode != Control.FOCUS_NONE:
		_stanze.get_child(0).grab_focus()


func _si_entra(t: Array) -> bool:
	return not bool(t[2]) and String(t[3]) == Rete.versione()


func _schermata_ip() -> void:
	_titoletto("ip")
	_ip_edit = LineEdit.new()
	_ip_edit.placeholder_text = "192.168.1.20"
	_ip_edit.text = String(Salva.imp("ultimo_ip"))
	_ip_edit.alignment = HORIZONTAL_ALIGNMENT_CENTER
	_ip_edit.custom_minimum_size = Vector2(620, 100)
	_ip_edit.add_theme_font_override("font", Stile.voce())
	_ip_edit.add_theme_font_size_override("font_size", 64)
	_ip_edit.add_theme_color_override("font_placeholder_color", Color(1, 1, 1, 0.16))
	_ip_edit.add_theme_color_override("caret_color", _neon())
	var riga := StyleBoxFlat.new()                # solo una riga sotto, del colore dell'auto
	riga.bg_color = Color(0, 0, 0, 0)
	riga.border_width_bottom = 3
	riga.border_color = _neon()
	for s in ["normal", "focus"]:
		_ip_edit.add_theme_stylebox_override(s, riga)
	_ip_edit.text_submitted.connect(func(_t: String): _entra_ip())
	_voci.add_child(_ip_edit)
	_spazio(26)
	_voce("ENTRA", _entra_ip)
	_primo = _ip_edit


func _entra_ip() -> void:
	var ip := _ip_edit.text.strip_edges()
	if ip == "":
		avvisa("Scrivi l'IP che vede il tuo amico quando crea la partita.")
		return
	Salva.metti("ultimo_ip", ip)
	unisciti.emit(ip)


func _schermata_stanza() -> void:
	if rete == null:
		return
	var ospito: bool = rete.get("ospito")
	var giocatori: Dictionary = rete.get("giocatori")
	var o: Dictionary = rete.get("opzioni")
	var io := multiplayer.get_unique_id()
	_titoletto("online")
	for id in giocatori:
		var auto := Macchine.dati(String((giocatori[id] as Dictionary).get("macchina", "")))
		_nota(String(auto["nome"]), 46, auto["neon"] if int(id) == io else Stile.AMICO, Stile.voce())
	_spazio(26)
	if ospito:
		_giri_e_bot(func(scelta: Dictionary): rete.call("cambia_opzioni", scelta))
		_spazio(18)
		_primo = _voce("PARTI", func(): parti_rete.emit(), 88)
		_spazio(10)
		_nota("il tuo ip   " + "   ".join(Rete.ip_locali()), 22, Stile.GRIGIO)
	else:
		_nota("giri %d     bot %d" % [int(o["giri"]), int(o["bot"])], 32)
		_nota("parte chi ha creato la partita", 24, Stile.GRIGIO)


func _su_stanza() -> void:
	if schermata == "stanza":
		mostra("stanza")


## La partita da proporre: un amico sulla stessa rete l'ha creata e non è ancora in gara (stessa versione).
## Vuoto se non c'è o se si è già in una partita. (In gara offline la propone la HUD: main.gd _invito_gara.)
func invito() -> Dictionary:
	if rete and bool(rete.get("online")):
		return {}
	for ip in _trovate:
		if _si_entra(_trovate[ip]):
			return {"ip": String(ip), "nome": String(_trovate[ip][0])}
	return {}


func _schermata_record() -> void:
	var rec := Salva.record()
	_titoletto("record")
	var g: Dictionary = rec.get("giro", {})
	if g.is_empty() and Salva.gare() == 0:
		_nota("ancora nessuna gara", 32)
		return
	if not g.is_empty():
		_nota(Gara.tempo_testo(float(g["tempo"])), 104, Color.WHITE, Stile.voce())
		_nota("giro più veloce   " + String(g["pilota"]), 24, _neon())
		_spazio(20)
	var griglia := GridContainer.new()
	griglia.columns = 3
	griglia.add_theme_constant_override("h_separation", 48)
	griglia.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	_voci.add_child(griglia)
	for giri in range(Config.GIRI_MIN, Config.GIRI_MAX + 1):
		var r: Dictionary = rec.get("gara_%d" % giri, {})
		if not r.is_empty():
			_riga(griglia, "%d giri" % giri if giri > 1 else "1 giro", Gara.tempo_testo(float(r["tempo"])), String(r["pilota"]), Color.WHITE)
	_spazio(12)
	_nota("%d vittorie su %d gare" % [Salva.vittorie(), Salva.gare()], 28)
	_spazio(12)
	var ultime := GridContainer.new()
	ultime.columns = 3
	ultime.add_theme_constant_override("h_separation", 48)
	ultime.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	_voci.add_child(ultime)
	for s in Salva.storico().slice(0, 5):
		var t := Gara.tempo_testo(float(s["tempo"])) if float(s["tempo"]) > 0.0 else "non arrivato"
		_riga(ultime, "%d° su %d" % [int(s["posizione"]), int(s["su"])], t, String(s["pilota"]), Color(1, 1, 1, 0.45), 22)


func _riga(g: GridContainer, a: String, b: String, c: String, col: Color, dim := 30) -> void:
	for t in [a, b, c]:
		var l := _etichetta(t, dim, col)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
		g.add_child(l)


func _schermata_opzioni() -> void:
	_titoletto("opzioni")
	_primo = _valore("BOT", String(Salva.imp("difficolta")), 860.0, 46, func(d: int) -> String:
		var n: String = DIFFICOLTA[posmod(DIFFICOLTA.find(String(Salva.imp("difficolta"))) + d, DIFFICOLTA.size())]
		Salva.metti("difficolta", n)
		return n)
	_valore("TELECAMERA", _camera_testo(), 860.0, 46, func(_d: int) -> String:
		Salva.metti("camera", 1 - int(Salva.imp("camera")))
		return _camera_testo())
	_valore("GRAFICA", String(Salva.imp("grafica")), 860.0, 46, func(d: int) -> String:
		var livelli: Array = Config.GRAFICA.keys()
		var g: String = livelli[posmod(livelli.find(String(Salva.imp("grafica"))) + d, livelli.size())]
		Salva.metti("grafica", g)
		Salva.metti("grafica_scelta", true)
		Qualita.applica(g)
		return g)
	_cielo(860.0, 46)
	_valore("VOLUME", _volume_testo(), 860.0, 46, func(d: int) -> String:
		Salva.metti("volume", clampf(snappedf(float(Salva.imp("volume")) + d * 0.1, 0.1), 0.0, 1.0))
		return _volume_testo())
	_valore("SCHERMO INTERO", _pieno_testo(), 860.0, 46, func(_d: int) -> String:
		var pieno := not bool(Salva.imp("schermo_intero"))
		Salva.metti("schermo_intero", pieno)
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN if pieno else DisplayServer.WINDOW_MODE_WINDOWED)
		return _pieno_testo())
	_spazio(30)
	for riga in ["W S  gas e freno     A D  sterzo     SPAZIO  freno a mano     SHIFT  nitro",
			"C  telecamera     Q  guarda dietro     R  torna in pista     L  fari     TAB  classifica     ESC  pausa",
			"joypad:  grilletti e levetta     A  freno a mano     X  nitro     Y  telecamera"]:
		_nota(riga, 21, Stile.GRIGIO)


func _camera_testo() -> String:
	return "DRONE" if int(Salva.imp("camera")) == 1 else "ESTERNA"


func _volume_testo() -> String:
	return "%d%%" % int(round(float(Salva.imp("volume")) * 100))


func _pieno_testo() -> String:
	return "SÌ" if bool(Salva.imp("schermo_intero")) else "NO"
