extends CanvasLayer
## Menu: prima si sceglie il personaggio (una scheda per ogni voce di data/characters.gd),
## poi l'arma (un pulsante per ogni voce di data/weapons.gd).
## Per le persone vere (MATTEO, BROSKI) il pulsante ASPETTO sceglie lo stile: BLENDER o MINECRAFT.
## In alto il logo "Mauro of Duty" (textures/logo_mauro_of_duty.png).
## In basso, a gruppi: MODO (OFFLINE / LIBERO senza nemici / MULTIPLAYER), MAPPA (un pulsante per mappa), GIOCA, STORICO.
## MULTIPLAYER (tasto M) apre al centro il pannello della rete: OSPITA apre la partita su questo
## computer (gli amici sulla stessa rete scrivono il tuo IP), UNISCITI entra nella partita di chi ospita.
## Il pulsante MODO (lo decide chi ospita): CO-OP = tutti insieme contro le ondate di nemici,
## TUTTI CONTRO TUTTI = ci si spara tra amici.
## Le partite aperte sulla rete compaiono da sole come pulsanti "ENTRA" (le annuncia game/rete.gd);
## nome e ultimo IP vengono salvati (user://multiplayer.cfg) e ritrovati alla prossima apertura.
## Il gruppo MAPPA (tasto N = la prossima) sceglie dove si gioca: l'ufficio o una zona vera (world/mappe.gd).
## GIOCA (Invio): in OFFLINE parte la partita, in MULTIPLAYER apre il pannello OSPITA / UNISCITI.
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
var _map_btns: Array[Button] = []  # un pulsante per mappa (gruppo MAPPA)
var _offline_btn: Button           # gruppo MODO: OFFLINE / MULTIPLAYER (_mp_btn)
static var online := false         # modo scelto: false = gioca da solo, true = GIOCA apre il multiplayer
static var libero := false         # modo LIBERO (offline): niente nemici, si gira la mappa a piedi o in macchina
var _free_btn: Button              # gruppo MODO: LIBERO (tasto G)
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
	shade.offset_top = -356.0
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(shade)

	# IN ALTO: logo piccolo al centro, STORICO a destra
	_build_logo(root)
	var hist_btn := _button(root, Vector2(230, 48))
	hist_btn.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	hist_btn.offset_left = -254.0
	hist_btn.offset_right = -24.0
	hist_btn.offset_top = 22.0
	hist_btn.offset_bottom = 70.0
	hist_btn.text = "STORICO  (H)"
	hist_btn.add_theme_font_size_override("font_size", 19)
	hist_btn.pressed.connect(toggle_history)

	# IN BASSO, dall'alto in giù: personaggi · arma · modo e mappa · GIOCA (grande, verde) · tasti
	var bar := _riga(root, -346.0, 66.0, 24)
	for i in Characters.LIST.size():
		var card := _make_card(i)
		bar.add_child(card)
		_cards.append(card)

	var wrow := _riga(root, -270.0, 48.0, 16)
	for i in Weapons.LIST.size():
		var wb := _button(wrow, Vector2(250, 48))
		wb.text = String(Weapons.LIST[i]["name"])
		wb.add_theme_font_size_override("font_size", 19)
		wb.pressed.connect(select_weapon.bind(i))
		_weapon_btns.append(wb)
	_style_btn = _button(wrow, Vector2(250, 48))      # ASPETTO: solo per le persone vere
	_style_btn.add_theme_font_size_override("font_size", 19)
	_style_btn.pressed.connect(toggle_style)

	var row := _riga(root, -212.0, 70.0, 70)
	var modo := _gruppo(row, "MODO")
	_offline_btn = _button(modo, Vector2(190, 46))
	_offline_btn.text = "OFFLINE"
	_offline_btn.add_theme_font_size_override("font_size", 19)
	_offline_btn.pressed.connect(set_online.bind(false))
	_free_btn = _button(modo, Vector2(190, 46))
	_free_btn.text = "LIBERO  (G)"
	_free_btn.tooltip_text = "Niente nemici: giri la mappa a piedi o in macchina"
	_free_btn.add_theme_font_size_override("font_size", 19)
	_free_btn.pressed.connect(set_libero)
	_mp_btn = _button(modo, Vector2(230, 46))
	_mp_btn.add_theme_font_size_override("font_size", 19)
	_mp_btn.pressed.connect(set_online.bind(true))
	var mappe := _gruppo(row, "MAPPA  (N)")
	for m in Mappe.LIST:
		var mb := _button(mappe, Vector2(240, 46))
		mb.text = String(m["nome"])
		mb.add_theme_font_size_override("font_size", 19)
		mb.pressed.connect(select_map.bind(String(m["id"])))
		_map_btns.append(mb)

	var prow := _riga(root, -132.0, 74.0, 0)
	_play_btn = _button(prow, Vector2(480, 74))
	_play_btn.add_theme_font_size_override("font_size", 34)
	_play_btn.pivot_offset = Vector2(240, 37)
	_play_btn.pressed.connect(_play_or_online)
	for st in ["font_color", "font_hover_color", "font_pressed_color"]:
		_play_btn.add_theme_color_override(st, Color(0.02, 0.12, 0.03))
	var verde := Color(0.25, 1.0, 0.3)               # verde fluo
	_play_btn.add_theme_stylebox_override("normal", _style(Color(0.75, 1.0, 0.7), 1.0, 3, verde))
	_play_btn.add_theme_stylebox_override("hover", _style(Color.WHITE, 1.0, 4, verde.lightened(0.25)))
	_play_btn.add_theme_stylebox_override("pressed", _style(Color.WHITE, 1.0, 4, verde.darkened(0.2)))
	for k in ["normal", "hover", "pressed"]:
		var sb := _play_btn.get_theme_stylebox(k) as StyleBoxFlat
		sb.shadow_color = Color(0.25, 1.0, 0.3, 0.55)     # alone verde intorno
		sb.shadow_size = 14
		sb.set_corner_radius_all(18)

	var help := _label(root, 12, HORIZONTAL_ALIGNMENT_CENTER)
	help.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	help.offset_top = -42.0
	help.offset_bottom = -4.0
	help.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	help.text = "WASD muovi · Shift (o tasto laterale del mouse) corri · Spazio salta · B super salto · F scivolata · Ctrl accovacciati · Z a terra · Tab classifica\nClick sx spara · Click dx ZOOM forte (doppio click = zoom leggero) · 1 / 2, rotellina o Q cambia arma (la seconda arriva dal forziere) · R ricarica · T aspetto · V visuale frontale · E sali in macchinina o sull'aeroplanino · Esc libera il mouse"
	help.modulate = Color(1, 1, 1, 0.6)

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
	logo.offset_left = -150.0
	logo.offset_right = 150.0
	logo.offset_top = 6.0
	logo.offset_bottom = 120.0
	logo.pivot_offset = Vector2(150.0, 57.0)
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


## Testo del pulsante MULTIPLAYER (gruppo MODO): avvisa quando sulla rete c'è una partita aperta.
func _show_mp_button() -> void:
	if _mp_btn == null:
		return
	var n := _found.size()
	_mp_btn.text = "MULTIPLAYER  (M)" if n == 0 else "MULTIPLAYER · %d!" % n
	_mp_btn.tooltip_text = "" if n == 0 else "%d partit%s aperta sulla rete" % [n, "a" if n == 1 else "e"]
	_refresh()


## MODO: OFFLINE (si gioca da soli contro le ondate) o MULTIPLAYER (apre il pannello della rete).
func set_online(v: bool) -> void:
	online = v
	libero = false
	_save_settings()
	if _mp_overlay.visible != v:
		toggle_multiplayer()
	_refresh()


## MODO LIBERO (pulsante LIBERO o tasto G): offline senza nemici, solo la mappa, il personaggio e i veicoli.
func set_libero() -> void:
	if _mp_overlay.visible:
		toggle_multiplayer()
	online = false
	libero = true
	_save_settings()
	_refresh()


## GIOCA (o Invio): offline parte la partita, in multiplayer apre il pannello OSPITA / UNISCITI.
func _play_or_online() -> void:
	if online:
		if not _mp_overlay.visible:
			toggle_multiplayer()
	else:
		_play()


func _show_mode() -> void:
	_mode_btn.text = "MODO: CO-OP contro le ondate" if coop else "MODO: TUTTI CONTRO TUTTI"
	_mode_btn.tooltip_text = "Lo decide chi ospita. Clicca per cambiare."


func _process(_delta: float) -> void:
	if _logo:
		# il logo "respira" piano
		_logo.scale = Vector2.ONE * (1.0 + sin(Time.get_ticks_msec() / 1000.0 * 1.6) * 0.015)
	if _play_btn:
		# GIOCA "pulsa" piano: è il pulsante da premere
		_play_btn.scale = Vector2.ONE * (1.0 + sin(Time.get_ticks_msec() / 1000.0 * 3.0) * 0.025)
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
	libero = bool(cf.get_value("gioco", "libero", libero))
	var m := String(cf.get_value("gioco", "mappa", Mappe.scelta))
	if Mappe.esiste(m) and not "--mappa=" in " ".join(OS.get_cmdline_user_args()):
		Mappe.scelta = m


func _save_settings() -> void:
	var cf := ConfigFile.new()
	cf.set_value("rete", "nome", last_name)
	cf.set_value("rete", "ip", last_ip)
	cf.set_value("rete", "coop", coop)
	cf.set_value("gioco", "mappa", Mappe.scelta)
	cf.set_value("gioco", "libero", libero)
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
		set_online(true)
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
		KEY_G:
			set_libero()
		KEY_ENTER, KEY_KP_ENTER, KEY_SPACE:
			_play_or_online()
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
	select_map(String(Mappe.LIST[(i + 1) % Mappe.LIST.size()]["id"]))


## Pulsanti del gruppo MAPPA.
func select_map(id: String) -> void:
	Mappe.scelta = id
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
		_scelta(_weapon_btns[i], i == weapon, acc)
	var st := style_of(index)
	_style_btn.visible = st != ""
	_style_btn.text = "ASPETTO:  %s  (T)" % st.to_upper()
	_style_btn.add_theme_stylebox_override("normal", _style(acc, 0.9, 2, dark))
	_style_btn.add_theme_stylebox_override("hover", _style(acc, 0.95, 3, acc.darkened(0.6)))
	# MODO e MAPPA: il pulsante scelto ha il colore del personaggio, come l'arma
	_scelta(_offline_btn, not online and not libero, acc)
	_scelta(_free_btn, not online and libero, acc)
	_scelta(_mp_btn, online, Color(0.35, 0.95, 0.4))
	if _found.size() > 0 and not online:             # partita aperta sulla rete: il pulsante si fa notare
		_mp_btn.add_theme_stylebox_override("normal", _style(Color(0.35, 0.95, 0.4), 0.9, 3, dark))
	for k in _map_btns.size():
		_scelta(_map_btns[k], Mappe.LIST[k]["id"] == Mappe.scelta, acc)
	_play_btn.text = "▶  GIOCA ONLINE" if online else ("▶  GIRA LA MAPPA" if libero else "▶  GIOCA")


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


## Pulsante di una scelta (arma, modo, mappa): acceso = bordo e fondo del colore, spento = grigio.
func _scelta(b: Button, on: bool, acc: Color) -> void:
	var dark := Color(0.05, 0.06, 0.08)
	b.add_theme_stylebox_override("normal", _style(acc if on else Color(0.35, 0.35, 0.4), 0.9 if on else 0.7, 4 if on else 2, acc.darkened(0.6) if on else dark))
	b.add_theme_stylebox_override("hover", _style(acc if on else Color(0.6, 0.6, 0.65), 0.9, 4 if on else 3, acc.darkened(0.5) if on else dark))
	b.add_theme_color_override("font_color", Color.WHITE if on else Color(1, 1, 1, 0.7))


## Gruppo di pulsanti con un titolo piccolo sopra (MODO, MAPPA). Ritorna la riga dove mettere i pulsanti.
## Riga di pulsanti centrata, ancorata in basso: top = distanza dal fondo (negativa), alta h.
func _riga(root: Control, top: float, h: float, sep: int) -> HBoxContainer:
	var r := HBoxContainer.new()
	r.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	r.offset_top = top
	r.offset_bottom = top + h
	r.alignment = BoxContainer.ALIGNMENT_CENTER
	r.add_theme_constant_override("separation", sep)
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(r)
	return r


func _gruppo(parent: Control, titolo: String) -> HBoxContainer:
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 6)
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(v)
	var t := Label.new()
	t.text = titolo
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	t.add_theme_font_size_override("font_size", 15)
	t.add_theme_color_override("font_color", Color(1.0, 0.85, 0.4))
	t.add_theme_color_override("font_outline_color", Color.BLACK)
	t.add_theme_constant_override("outline_size", 6)
	v.add_child(t)
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 8)
	h.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_child(h)
	return h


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
