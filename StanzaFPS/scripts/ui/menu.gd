extends CanvasLayer
## Menu: prima si sceglie il personaggio (una scheda per ogni voce di data/characters.gd),
## poi l'arma (un pulsante per ogni voce di data/weapons.gd).
## Per le persone vere (MATTEO, BROSKI) il pulsante ASPETTO sceglie lo stile: BLENDER o MINECRAFT.
## In alto il logo "Mauro of Duty" (textures/logo_mauro_of_duty.png).
## Il pulsante MULTIPLAYER (tasto M) apre al centro il pannello della rete: OSPITA apre la partita su questo
## computer (gli amici sulla stessa rete scrivono il tuo IP), UNISCITI entra nella partita di chi ospita.
## Il pulsante MODO (lo decide chi ospita): CO-OP = tutti insieme contro le ondate di nemici,
## TUTTI CONTRO TUTTI = ci si spara tra amici.
## Le partite aperte sulla rete compaiono da sole come pulsanti "ENTRA" (le annuncia game/rete.gd);
## nome e ultimo IP vengono salvati (user://multiplayer.cfg) e ritrovati alla prossima apertura.
## Il pulsante MAPPA (tasto N) sceglie dove si gioca: l'ufficio o una zona vera (world/mappe.gd).
## Tasti: numeri o frecce sx/dx = personaggio, Q/E o frecce su/giu = arma, T = aspetto, M = multiplayer,
## N = mappa, H = storico, Invio per giocare.

signal selected(index: int)
signal weapon_selected(weapon: int)
signal style_changed(index: int, stile: String)
signal start_game(index: int, weapon: int, stile: String)
signal host_game(index: int, weapon: int, stile: String, player_name: String, coop: bool)
signal join_game(index: int, weapon: int, stile: String, player_name: String, ip: String)

const Characters := preload("res://scripts/data/characters.gd")
const Weapons := preload("res://scripts/data/weapons.gd")
const Rete := preload("res://scripts/game/rete.gd")
const LooksMinecraft := preload("res://scripts/data/looks_minecraft.gd")
const Storico := preload("res://scripts/game/storico.gd")
const Mappe := preload("res://scripts/world/mappe.gd")

var index := 0
var weapon := 0
var stili := {}          # indice del personaggio -> "blender" | "minecraft" (solo persone vere)

var _cards: Array[Button] = []
var _weapon_btns: Array[Button] = []
var _play_btn: Button
var _style_btn: Button
var _name_edit: LineEdit
var _ip_edit: LineEdit
var _net_status: Label
var _net_btns: Array[Button] = []
var _root: Control
var _history: Control             # pannello STORICO E RECORD (null = chiuso)
## ultimi nome e IP usati (restano quando si torna al menu)
static var last_name := ""
static var last_ip := ""
static var coop := true           # modo della partita che ospiti: CO-OP (ondate) o TUTTI CONTRO TUTTI
var _mode_btn: Button
var _map_btn: Button
const SAVE := "user://multiplayer.cfg"
var _mp_overlay: ColorRect        # velo + pannello MULTIPLAYER al centro (nascosto finché non lo apri)
var _mp_btn: Button
var _logo: TextureRect
const LOGO := "res://textures/logo_mauro_of_duty.png"
var _found_box: VBoxContainer
var _found := {}                  # ip -> {"name", "ver", "count", "t", "btn"}
var _listen: PacketPeerUDP


func _ready() -> void:
	var root := Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(root)

	var shade := ColorRect.new()
	shade.color = Color(0, 0, 0, 0.5)
	shade.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	shade.offset_top = -270.0
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(shade)

	_build_logo(root)
	var sub := _label(root, 24, HORIZONTAL_ALIGNMENT_CENTER)
	sub.text = "Scegli il tuo omino da 10 cm"
	sub.offset_top = 206.0
	sub.add_theme_color_override("font_color", Color(1.0, 0.85, 0.4))

	# schede dei personaggi
	var bar := HBoxContainer.new()
	bar.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	bar.offset_top = -258.0
	bar.offset_bottom = -188.0
	bar.alignment = BoxContainer.ALIGNMENT_CENTER
	bar.add_theme_constant_override("separation", 24)
	bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(bar)
	for i in Characters.LIST.size():
		var card := _make_card(i)
		bar.add_child(card)
		_cards.append(card)

	# armi: si sceglie dopo il personaggio
	var wrow := HBoxContainer.new()
	wrow.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	wrow.offset_top = -172.0
	wrow.offset_bottom = -118.0
	wrow.alignment = BoxContainer.ALIGNMENT_CENTER
	wrow.add_theme_constant_override("separation", 16)
	wrow.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(wrow)
	for i in Weapons.LIST.size():
		var wb := _button(wrow, Vector2(260, 54))
		wb.text = String(Weapons.LIST[i]["name"])
		wb.add_theme_font_size_override("font_size", 19)
		wb.pressed.connect(select_weapon.bind(i))
		_weapon_btns.append(wb)

	# pulsanti in basso
	var row := HBoxContainer.new()
	row.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	row.offset_top = -98.0
	row.offset_bottom = -44.0
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 24)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(row)
	_play_btn = _button(row, Vector2(300, 54))
	_play_btn.text = "GIOCA OFFLINE  (Invio)"
	_play_btn.pressed.connect(_play)
	_style_btn = _button(row, Vector2(330, 54))
	_style_btn.pressed.connect(toggle_style)
	_map_btn = _button(row, Vector2(330, 54))
	_map_btn.add_theme_font_size_override("font_size", 19)
	_map_btn.pressed.connect(next_map)
	_mp_btn = _button(row, Vector2(300, 54))
	_mp_btn.add_theme_font_size_override("font_size", 19)
	_mp_btn.pressed.connect(toggle_multiplayer)
	var hist_btn := _button(row, Vector2(260, 54))
	hist_btn.text = "STORICO E RECORD  (H)"
	hist_btn.add_theme_font_size_override("font_size", 19)
	hist_btn.pressed.connect(toggle_history)

	var help := _label(root, 13, HORIZONTAL_ALIGNMENT_CENTER)
	help.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	help.offset_top = -40.0
	help.offset_bottom = -3.0
	help.text = "WASD muovi · Shift (o tasto laterale del mouse) corri · Spazio salta · B super salto · F scivolata · Ctrl accovacciati · Z a terra · Tab classifica\nClick sx spara · Click dx ZOOM forte (doppio click = zoom leggero) · 1 / 2, rotellina o Q cambia arma (la seconda arriva dal forziere) · R ricarica · T aspetto · V visuale frontale · E sali in macchinina o sull'aeroplanino · Esc libera il mouse"
	help.modulate = Color(1, 1, 1, 0.75)

	_root = root
	_build_net_panel(root)
	_refresh()
	_show_mp_button()
	if "--storico" in OS.get_cmdline_user_args():
		toggle_history.call_deferred()       # screenshot dello storico (con partite d'esempio, Storico.example)


## STORICO E RECORD (tasto H): record, classifica di tutti i tempi per giocatore e ultime partite
## (dati salvati da main.gd a fine partita in game/storico.gd). Si chiude con H, Esc o CHIUDI.
func toggle_history() -> void:
	if _history and is_instance_valid(_history):
		_history.queue_free()
		_history = null
		return
	if _mp_overlay.visible:
		toggle_multiplayer()
	var all := Storico.example() if "--storico" in OS.get_cmdline_user_args() else Storico.load_all()
	# velo scuro su tutto il menu (sopra a ogni altro pezzo) e pannello opaco al centro
	var dim := ColorRect.new()
	dim.color = Color(0, 0, 0, 0.8)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	dim.z_index = 100
	_root.add_child(dim)
	_history = dim
	var panel := PanelContainer.new()
	panel.set_anchors_preset(Control.PRESET_FULL_RECT)
	panel.offset_left = 120.0
	panel.offset_right = -120.0
	panel.offset_top = 70.0
	panel.offset_bottom = -70.0
	var st := _style(Color(1.0, 0.85, 0.4), 1.0, 3)
	st.set_content_margin_all(24)
	panel.add_theme_stylebox_override("panel", st)
	dim.add_child(panel)
	var outer := VBoxContainer.new()
	outer.add_theme_constant_override("separation", 12)
	panel.add_child(outer)
	var top := HBoxContainer.new()
	outer.add_child(top)
	var title := _cell(top, "STORICO E RECORD", 36, Color(1.0, 0.85, 0.4))
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var close := _button(top, Vector2(200, 46))
	close.text = "CHIUDI  (H)"
	close.pressed.connect(toggle_history)
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	outer.add_child(scroll)
	var box := VBoxContainer.new()
	box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	box.add_theme_constant_override("separation", 10)
	scroll.add_child(box)
	if all.is_empty():
		_cell(box, "Ancora nessuna partita finita: gioca un'ondata e torna qui!", 22, Color.WHITE)
		return

	_cell(box, "RECORD", 26, Color(0.35, 0.95, 0.4))
	var rec := _grid(box, 3)
	for r in Storico.records(all):
		_cell(rec, String(r[0]), 20, Color(1, 1, 1, 0.85))
		_cell(rec, String(r[1]), 22, Color(1.0, 0.85, 0.4))
		_cell(rec, String(r[2]), 18, Color(1, 1, 1, 0.6))

	_cell(box, "\nCLASSIFICA DI TUTTI I TEMPI", 26, Color(0.35, 0.95, 0.4))
	var lb := _grid(box, 9)
	for h in ["#", "GIOCATORE", "PARTITE", "UCCISIONI", "ASSIST", "PUNTI", "DANNI", "MIGLIOR PARTITA", "ONDATA MAX"]:
		_cell(lb, h, 16, Color(1, 1, 1, 0.6))
	var board := Storico.leaderboard(all)
	for i in board.size():
		var b: Dictionary = board[i]
		var c := Color(1.0, 0.85, 0.4) if i == 0 else Color.WHITE
		_cell(lb, str(i + 1), 20, c)
		_cell(lb, String(b["name"]), 20, c)
		_cell(lb, str(b["partite"]), 20, c)
		_cell(lb, str(b["kills"]), 20, c)
		_cell(lb, str(b["assists"]), 20, c)
		_cell(lb, str(b["points"]), 20, c)
		_cell(lb, "%.0f" % float(b["damage"]), 20, c)
		_cell(lb, str(b["best"]), 20, c)
		_cell(lb, str(b["best_wave"]), 20, c)

	_cell(box, "\nULTIME PARTITE", 26, Color(0.35, 0.95, 0.4))
	var last := _grid(box, 5)
	for h in ["QUANDO", "MODO", "ONDATA", "VINCITORE (punti)", "GIOCATORI"]:
		_cell(last, h, 16, Color(1, 1, 1, 0.6))
	for k in mini(all.size(), 15):
		var e: Dictionary = all[all.size() - 1 - k]
		var righe: Array = e.get("righe", [])
		var who := []
		for r in righe:
			who.append("%s %d" % [r.get("name", "?"), int(r.get("points", 0))])
		var first: Dictionary = righe[0] if righe.size() > 0 else {}
		_cell(last, String(e.get("data", "")).replace("T", " ").substr(0, 16), 18, Color.WHITE)
		_cell(last, String(e.get("modo", "")).to_upper(), 18, Color.WHITE)
		_cell(last, str(int(e.get("ondata", 0))), 18, Color.WHITE)
		_cell(last, "%s (%d)" % [first.get("name", "?"), int(first.get("points", 0))], 18, Color(1.0, 0.85, 0.4))
		_cell(last, ", ".join(who), 16, Color(1, 1, 1, 0.75))


func _grid(parent: Control, cols: int) -> GridContainer:
	var g := GridContainer.new()
	g.columns = cols
	g.add_theme_constant_override("h_separation", 28)
	g.add_theme_constant_override("v_separation", 6)
	parent.add_child(g)
	return g


func _cell(parent: Control, text: String, font_size: int, color: Color) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", font_size)
	l.add_theme_color_override("font_color", color)
	parent.add_child(l)
	return l


## Logo "Mauro of Duty" in alto al centro (textures/logo_mauro_of_duty.png, bordi già sfumati).
## Se l'immagine non si carica resta il titolo scritto.
func _build_logo(root: Control) -> void:
	var tex: Texture2D = null
	if ResourceLoader.exists(LOGO):
		tex = load(LOGO)
	else:
		var img := Image.load_from_file(ProjectSettings.globalize_path(LOGO))
		if img:
			tex = ImageTexture.create_from_image(img)
	if tex == null:
		var title := _label(root, 72, HORIZONTAL_ALIGNMENT_CENTER)
		title.text = "MAURO OF DUTY"
		title.offset_top = 40.0
		title.add_theme_color_override("font_color", Color(1.0, 0.8, 0.15))
		title.add_theme_constant_override("outline_size", 14)
		return
	var logo := TextureRect.new()
	logo.texture = tex
	logo.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	logo.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	logo.mouse_filter = Control.MOUSE_FILTER_IGNORE
	logo.set_anchors_preset(Control.PRESET_CENTER_TOP)
	logo.offset_left = -270.0
	logo.offset_right = 270.0
	logo.offset_top = 0.0
	logo.offset_bottom = 205.0
	logo.pivot_offset = Vector2(270.0, 102.0)
	root.add_child(logo)
	_logo = logo


## Pannello MULTIPLAYER: si apre AL CENTRO dello schermo (pulsante MULTIPLAYER o tasto M), sopra un velo scuro.
## Dentro: nome, il tuo IP, MODO, OSPITA, IP dell'amico + UNISCITI e le partite trovate sulla rete.
func _build_net_panel(root: Control) -> void:
	_mp_overlay = ColorRect.new()
	_mp_overlay.color = Color(0, 0, 0, 0.72)
	_mp_overlay.set_anchors_preset(Control.PRESET_FULL_RECT)
	_mp_overlay.z_index = 90
	_mp_overlay.visible = false
	root.add_child(_mp_overlay)
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_mp_overlay.add_child(center)
	var panel := PanelContainer.new()
	panel.custom_minimum_size = Vector2(560, 0)
	var st := _style(Color(0.35, 0.95, 0.4), 0.95, 3)
	st.set_content_margin_all(22)
	panel.add_theme_stylebox_override("panel", st)
	center.add_child(panel)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 10)
	panel.add_child(box)

	_load_settings()
	var ips := Rete.local_ips()
	var top := HBoxContainer.new()
	top.add_theme_constant_override("separation", 12)
	box.add_child(top)
	var title := Label.new()
	title.text = "MULTIPLAYER"
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title.add_theme_font_size_override("font_size", 30)
	title.add_theme_color_override("font_color", Color(0.35, 0.95, 0.4))
	top.add_child(title)
	var close := _button(top, Vector2(170, 42))
	close.text = "CHIUDI  (M)"
	close.add_theme_font_size_override("font_size", 17)
	close.pressed.connect(toggle_multiplayer)
	var my_ip := Label.new()
	my_ip.text = "il tuo IP: %s" % (ips[0] if ips.size() > 0 else "nessuna rete")
	my_ip.tooltip_text = "Tutti i tuoi IP: %s
Gli amici sulla stessa rete scrivono questo IP e premono UNISCITI" % ", ".join(ips)
	my_ip.mouse_filter = Control.MOUSE_FILTER_PASS
	my_ip.add_theme_font_size_override("font_size", 18)
	my_ip.modulate = Color(1, 1, 1, 0.8)
	box.add_child(my_ip)

	_name_edit = _edit(box, "Il tuo nome")
	if last_name == "":
		last_name = OS.get_environment("USERNAME").capitalize()
	_name_edit.text = last_name
	_name_edit.max_length = 16

	_mode_btn = _button(box, Vector2(0, 40))
	_mode_btn.add_theme_font_size_override("font_size", 17)
	_mode_btn.pressed.connect(func() -> void:
		coop = not coop
		_save_settings()
		_show_mode())
	_show_mode()

	var host_btn := _button(box, Vector2(0, 46))
	host_btn.text = "OSPITA PARTITA"
	host_btn.pressed.connect(_host)
	_net_btns.append(host_btn)

	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 8)
	box.add_child(row)
	_ip_edit = _edit(row, "IP di chi ospita")
	_ip_edit.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_ip_edit.text = last_ip
	_ip_edit.text_submitted.connect(func(_t: String) -> void: _join())
	var join_btn := _button(row, Vector2(130, 46))
	join_btn.text = "UNISCITI"
	join_btn.pressed.connect(_join)
	_net_btns.append(join_btn)

	# partite trovate sulla rete: un pulsante per ognuna
	_found_box = VBoxContainer.new()
	_found_box.add_theme_constant_override("separation", 6)
	box.add_child(_found_box)

	var ver := Label.new()
	ver.text = "versione del gioco: %s" % Rete.version()
	ver.add_theme_font_size_override("font_size", 13)
	ver.modulate = Color(1, 1, 1, 0.55)
	box.add_child(ver)

	_listen = PacketPeerUDP.new()
	if _listen.bind(Rete.BEACON_PORT) != OK:
		_listen = null                # porta occupata (altra copia del gioco nel menu): pazienza

	_net_status = Label.new()
	_net_status.add_theme_font_size_override("font_size", 15)
	_net_status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_net_status.custom_minimum_size = Vector2(500, 0)
	_net_status.visible = false
	box.add_child(_net_status)


## Apre / chiude il pannello MULTIPLAYER al centro (pulsante MULTIPLAYER, tasto M, CHIUDI, Esc).
func toggle_multiplayer() -> void:
	if not _mp_overlay.visible and _history and is_instance_valid(_history):
		toggle_history()
	_mp_overlay.visible = not _mp_overlay.visible
	if _mp_overlay.visible and _name_edit.text.strip_edges() == "":
		_name_edit.grab_focus()
	elif not _mp_overlay.visible:
		get_viewport().gui_release_focus()


## Testo del pulsante MULTIPLAYER: avvisa quando sulla rete c'è una partita aperta.
func _show_mp_button() -> void:
	if _mp_btn == null:
		return
	var n := _found.size()
	_mp_btn.text = "MULTIPLAYER  (M)" if n == 0 else "MULTIPLAYER · %d partit%s!" % [n, "a" if n == 1 else "e"]
	var c := Color(0.35, 0.95, 0.4)
	_mp_btn.add_theme_stylebox_override("normal", _style(c, 0.9, 4 if n > 0 else 2, c.darkened(0.6) if n > 0 else Color(0.05, 0.06, 0.08)))
	_mp_btn.add_theme_stylebox_override("hover", _style(c, 0.95, 4, c.darkened(0.45)))


func _show_mode() -> void:
	_mode_btn.text = "MODO: CO-OP contro le ondate" if coop else "MODO: TUTTI CONTRO TUTTI"
	_mode_btn.tooltip_text = "Lo decide chi ospita. Clicca per cambiare."


func _process(_delta: float) -> void:
	if _logo:
		# il logo "respira" piano
		_logo.scale = Vector2.ONE * (1.0 + sin(Time.get_ticks_msec() / 1000.0 * 1.6) * 0.015)
	if _listen == null:
		return
	var before := _found.size()
	var now := Time.get_ticks_msec() / 1000.0
	while _listen.get_available_packet_count() > 0:
		var parts := _listen.get_packet().get_string_from_utf8().split("|")
		var ip := _listen.get_packet_ip()
		if parts.size() < 4 or parts[0] != Rete.BEACON_TAG or ip == "":
			continue
		if not _found.has(ip):
			var b := _button(_found_box, Vector2(0, 46))
			b.add_theme_font_size_override("font_size", 18)
			b.pressed.connect(func() -> void:
				_ip_edit.text = ip
				_join())
			_net_btns.append(b)
			_found[ip] = {"btn": b}
		var f: Dictionary = _found[ip]
		f["t"] = now
		var same := parts[1] == Rete.version()
		(f["btn"] as Button).text = "ENTRA: partita di %s  (%s giocatori)%s" % [parts[2], parts[3], "" if same else "  ⚠ versione diversa"]
		if _ip_edit.text.strip_edges() == "":
			_ip_edit.text = ip
	for ip in _found.keys():                          # partite chiuse: via il pulsante
		if now - float(_found[ip]["t"]) > 4.0:
			var b: Button = _found[ip]["btn"]
			_net_btns.erase(b)
			b.queue_free()
			_found.erase(ip)
	if _found.size() != before:
		_show_mp_button()


func _exit_tree() -> void:
	if _listen:
		_listen.close()


func _load_settings() -> void:
	var cf := ConfigFile.new()
	if cf.load(SAVE) != OK:
		return
	if last_name == "":
		last_name = String(cf.get_value("rete", "nome", ""))
	if last_ip == "":
		last_ip = String(cf.get_value("rete", "ip", ""))
	coop = bool(cf.get_value("rete", "coop", coop))
	var m := String(cf.get_value("gioco", "mappa", Mappe.scelta))
	if Mappe.esiste(m) and not "--mappa=" in " ".join(OS.get_cmdline_user_args()):
		Mappe.scelta = m


func _save_settings() -> void:
	var cf := ConfigFile.new()
	cf.set_value("rete", "nome", last_name)
	cf.set_value("rete", "ip", last_ip)
	cf.set_value("rete", "coop", coop)
	cf.set_value("gioco", "mappa", Mappe.scelta)
	cf.save(SAVE)


func _edit(parent: Control, placeholder: String) -> LineEdit:
	var e := LineEdit.new()
	e.placeholder_text = placeholder
	e.custom_minimum_size = Vector2(0, 44)
	e.add_theme_font_size_override("font_size", 18)
	e.add_theme_stylebox_override("normal", _style(Color(0.5, 0.5, 0.55), 0.9, 2))
	e.add_theme_stylebox_override("focus", _style(Color(0.35, 0.95, 0.4), 0.95, 2))
	parent.add_child(e)
	return e


func _player_name() -> String:
	var n := _name_edit.text.strip_edges()
	if n == "":
		n = String(Characters.LIST[index]["name"])
	last_name = n
	return n


func _host() -> void:
	set_net_status("Apro la partita...")
	var n := _player_name()
	_save_settings()
	host_game.emit(index, weapon, style_of(index), n, coop)


func _join() -> void:
	var ip := _ip_edit.text.strip_edges()
	if ip == "":
		set_net_status("Scrivi l'IP di chi ospita (lo vede nel suo menu)")
		_ip_edit.grab_focus()
		return
	last_ip = ip
	var n := _player_name()
	_save_settings()
	set_net_status("Mi collego a %s..." % ip)
	_net_status.visible = true
	for b in _net_btns:
		b.disabled = true
	join_game.emit(index, weapon, style_of(index), n, ip)


## Messaggio sotto i pulsanti del multiplayer (riattiva i pulsanti: il tentativo è finito).
func set_net_status(text: String) -> void:
	_net_status.text = text
	_net_status.visible = text != ""
	if text != "" and not _mp_overlay.visible:
		toggle_multiplayer()             # il messaggio si deve vedere (es. "non riesco a collegarmi")
	for b in _net_btns:
		b.disabled = false


func _unhandled_input(event: InputEvent) -> void:
	if not (event is InputEventKey and event.pressed and not event.echo):
		return
	var n := Characters.LIST.size()
	var key: int = event.keycode
	if _history:
		# storico aperto: si chiude con H o Esc, gli altri tasti non fanno niente
		if key == KEY_H or key == KEY_ESCAPE:
			toggle_history()
		get_viewport().set_input_as_handled()
		return
	if _mp_overlay.visible:
		# multiplayer aperto: si chiude con M o Esc, gli altri tasti non cambiano il personaggio dietro
		if key == KEY_M or key == KEY_ESCAPE:
			toggle_multiplayer()
		get_viewport().set_input_as_handled()
		return
	if key == KEY_M:
		toggle_multiplayer()
		get_viewport().set_input_as_handled()
		return
	if key == KEY_H:
		toggle_history()
		get_viewport().set_input_as_handled()
		return
	# tasti numerici 1..9 = personaggio corrispondente
	if key >= KEY_1 and key <= KEY_9 and key - KEY_1 < n:
		select(key - KEY_1)
		get_viewport().set_input_as_handled()
		return
	if key >= KEY_KP_1 and key <= KEY_KP_9 and key - KEY_KP_1 < n:
		select(key - KEY_KP_1)
		get_viewport().set_input_as_handled()
		return
	var nw := Weapons.LIST.size()
	match key:
		KEY_E, KEY_DOWN:
			select_weapon((weapon + 1) % nw)
		KEY_Q, KEY_UP:
			select_weapon((weapon + nw - 1) % nw)
		KEY_LEFT, KEY_A:
			select((index + n - 1) % n)
		KEY_RIGHT, KEY_D:
			select((index + 1) % n)
		KEY_T:
			toggle_style()
		KEY_N:
			next_map()
		KEY_ENTER, KEY_KP_ENTER, KEY_SPACE:
			_play()
		_:
			return
	get_viewport().set_input_as_handled()


func select(i: int) -> void:
	index = i
	_refresh()
	selected.emit(i)


func select_weapon(w: int) -> void:
	weapon = w
	_refresh()
	weapon_selected.emit(w)


## Stile del personaggio i: "blender" (default) o "minecraft"; "" per chi non è una persona vera
## o non ha una versione Minecraft (es. ANTONINO, che è solo la scansione 3D).
func style_of(i: int) -> String:
	if not Characters.LIST[i].has("look") or not LooksMinecraft.LOOKS.has(Characters.LIST[i]["look"]):
		return ""
	return String(stili.get(i, "blender"))


func toggle_style() -> void:
	if style_of(index) == "":
		return
	stili[index] = "minecraft" if style_of(index) == "blender" else "blender"
	_refresh()
	style_changed.emit(index, style_of(index))


## MAPPA (tasto N): la prossima della lista di world/mappe.gd.
func next_map() -> void:
	var i := 0
	for k in Mappe.LIST.size():
		if Mappe.LIST[k]["id"] == Mappe.scelta:
			i = k
	Mappe.scelta = String(Mappe.LIST[(i + 1) % Mappe.LIST.size()]["id"])
	_save_settings()
	_refresh()


func _play() -> void:
	_player_name()                    # il nome serve anche offline (classifica e storico)
	_save_settings()
	start_game.emit(index, weapon, style_of(index))


func _refresh() -> void:
	for i in _cards.size():
		var accent: Color = Characters.LIST[i]["accent"]
		var on := i == index
		var b := _cards[i]
		b.add_theme_stylebox_override("normal", _style(accent if on else Color(0.35, 0.35, 0.4), 0.88 if on else 0.7, 4 if on else 2))
		b.add_theme_stylebox_override("hover", _style(accent if on else Color(0.6, 0.6, 0.65), 0.9, 4 if on else 3))
		b.add_theme_stylebox_override("pressed", _style(accent, 0.95, 4))
		b.scale = Vector2.ONE * (1.04 if on else 1.0)
	var acc: Color = Characters.LIST[index]["accent"]
	var dark := Color(0.05, 0.06, 0.08)
	for i in _weapon_btns.size():
		var on := i == weapon
		var wb := _weapon_btns[i]
		wb.add_theme_stylebox_override("normal", _style(acc if on else Color(0.35, 0.35, 0.4), 0.9 if on else 0.7, 4 if on else 2, acc.darkened(0.6) if on else dark))
		wb.add_theme_stylebox_override("hover", _style(acc if on else Color(0.6, 0.6, 0.65), 0.9, 4 if on else 3, acc.darkened(0.5) if on else dark))
		wb.add_theme_color_override("font_color", Color.WHITE if on else Color(1, 1, 1, 0.7))
	var st := style_of(index)
	_style_btn.visible = st != ""
	_style_btn.text = "ASPETTO:  %s  (T)" % st.to_upper()
	_style_btn.add_theme_stylebox_override("normal", _style(acc, 0.9, 2, dark))
	_style_btn.add_theme_stylebox_override("hover", _style(acc, 0.95, 3, acc.darkened(0.6)))
	_map_btn.text = "MAPPA:  %s  (N)" % Mappe.nome(Mappe.scelta)
	_map_btn.add_theme_stylebox_override("normal", _style(acc, 0.9, 2, dark))
	_map_btn.add_theme_stylebox_override("hover", _style(acc, 0.95, 3, acc.darkened(0.6)))
	_play_btn.add_theme_stylebox_override("normal", _style(acc, 0.9, 3, acc.darkened(0.55)))
	_play_btn.add_theme_stylebox_override("hover", _style(acc, 0.95, 4, acc.darkened(0.4)))
	_play_btn.add_theme_stylebox_override("pressed", _style(acc, 1.0, 4, acc.darkened(0.3)))


func _make_card(i: int) -> Button:
	var d: Dictionary = Characters.LIST[i]
	var accent: Color = d["accent"]
	var b := Button.new()
	# le schede si stringono quando i personaggi sono tanti (devono stare in 1600 px)
	var count := Characters.LIST.size()
	var w := minf(300.0, floorf((1560.0 - 24.0 * (count - 1)) / count))
	b.custom_minimum_size = Vector2(w, 70)
	b.focus_mode = Control.FOCUS_NONE
	b.pivot_offset = Vector2(w / 2.0, 35)
	b.add_theme_stylebox_override("focus", StyleBoxEmpty.new())
	b.pressed.connect(select.bind(i))
	b.text = "%d  %s" % [i + 1, d["name"]]
	b.add_theme_font_size_override("font_size", 28)
	for st in ["font_color", "font_hover_color", "font_pressed_color"]:
		b.add_theme_color_override(st, accent)
	return b


func _button(parent: Control, min_size: Vector2) -> Button:
	var b := Button.new()
	b.custom_minimum_size = min_size
	b.focus_mode = Control.FOCUS_NONE
	b.add_theme_font_size_override("font_size", 22)
	b.add_theme_stylebox_override("normal", _style(Color(0.5, 0.5, 0.55), 0.8, 2))
	b.add_theme_stylebox_override("hover", _style(Color(0.8, 0.8, 0.85), 0.85, 2))
	b.add_theme_stylebox_override("pressed", _style(Color(1, 1, 1), 0.9, 2))
	b.add_theme_stylebox_override("focus", StyleBoxEmpty.new())
	parent.add_child(b)
	return b


func _label(parent: Control, font_size: int, h: HorizontalAlignment) -> Label:
	var l := Label.new()
	l.set_anchors_preset(Control.PRESET_TOP_WIDE)
	l.horizontal_alignment = h
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	l.add_theme_font_size_override("font_size", font_size)
	l.add_theme_color_override("font_outline_color", Color.BLACK)
	l.add_theme_constant_override("outline_size", 8)
	parent.add_child(l)
	return l


func _style(border: Color, alpha: float, width: int, bg := Color(0.05, 0.06, 0.08)) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = Color(bg.r, bg.g, bg.b, alpha)
	s.border_color = border
	s.set_border_width_all(width)
	s.set_corner_radius_all(12)
	s.content_margin_left = 10.0
	s.content_margin_right = 10.0
	return s
