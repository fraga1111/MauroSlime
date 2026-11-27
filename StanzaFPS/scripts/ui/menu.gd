extends CanvasLayer
## MENU INIZIALE stile "Call of Duty": sullo sfondo la foto di Mauro (textures/menu_mauro.webp, lui sta a destra),
## in alto a sinistra il logo (textures/logo_mauro_of_duty.png) e sotto una COLONNA DI VOCI.
## Ogni voce apre la sua schermata (stessa colonna, voci nuove, Esc torna indietro):
##   PERSONAGGI     -> la vetrina 3D di ui/menu_stage.gd (piatti girevoli, fari, omini) con i nomi in basso; T = aspetto
##   ARMA           -> la stessa vetrina, con l'arma scelta sul suo piatto e i suoi numeri
##   MAPPA          -> le mappe di world/mappe.gd
##   MODO DI GIOCO  -> OFFLINE (ondate) / DEATHMATCH A SQUADRE (con i bot) / LIBERO (niente nemici) /
##                     MULTIPLAYER CO-OP / TUTTI CONTRO TUTTI / DEATHMATCH (in MULTIPLAYER si sceglie la SQUADRA)
##   (MAPPA mostra solo le mappe del modo scelto: "modi" in world/mappe.gd; Bari intera solo in LIBERO)
##   MULTIPLAYER    -> (dal MODO o da GIOCA in multiplayer) il tuo IP, nome, OSPITA, IP dell'amico + UNISCITI,
##                     partite trovate sulla rete (le annuncia game/rete.gd); nome e IP salvati in user://multiplayer.cfg
##   STATISTICHE    -> storico e record (game/storico.gd), tasto H
##   OPZIONI        -> nome, schermo intero, aspetto delle persone vere (BLENDER / MINECRAFT), elenco dei tasti
##   GIOCA          -> parte la partita (in multiplayer apre la schermata MULTIPLAYER)
## La vetrina 3D si vede SOLO in PERSONAGGI e ARMA: nelle altre schermate c'è la foto e il 3D è spento
## (get_viewport().disable_3d), così il menu pesa poco sulla scheda video.
## Tasti: frecce su/giù (o W/S) + Invio, oppure il mouse; frecce sx/dx cambiano al volo la voce evidenziata;
## Esc = indietro. Scorciatoie: 1-9 personaggio, Q/E arma, T aspetto, M multiplayer, N mappa, G libero, H storico.
## Riga di comando: --storico (storico d'esempio aperto), --menu=personaggi|arma|mappa|modo|multiplayer|opzioni.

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
const Config := preload("res://scripts/config.gd")

const LOGO := "res://textures/logo_mauro_of_duty.png"
const SFONDO := "res://textures/menu_mauro.webp"
const SAVE := "user://multiplayer.cfg"
const ORO := Color(0.82, 0.62, 0.2)          # colore del menu (le catene di Mauro), spento: il menu è cupo
const LUCE_FOTO := 0.5                        # luminosità della foto di sfondo (1 = com'è, più basso = più nera)
const VERDE := Color(0.35, 0.95, 0.4)
const ROSA := Color(0.92, 0.36, 0.7)           # voce selezionata: testo rosa su barra rosa quasi trasparente
const GRIGIO := Color(0.4, 0.4, 0.43)       # voci non selezionate
const COL_X := 64.0                          # colonna delle voci: distanza dal bordo sinistro...
const COL_Y := 200.0                         # ...dall'alto (sotto il logo)...
const COL_W := 520.0                         # ...e larghezza
const VETRINA := ["personaggi", "arma"]      # schermate con la vetrina 3D accesa
const SCHERMATE := ["main", "personaggi", "arma", "mappa", "modo", "multiplayer", "opzioni"]
const DA_DOVE := {"personaggi": 0, "arma": 1, "mappa": 2, "modo": 3, "multiplayer": 3, "opzioni": 5}
const GIOCA := 6                             # posto della voce GIOCA nel menu principale
const DESCR_MAPPE := {
	"ufficio": "L'ufficio vero, ricostruito dalle foto: tu sei alto 10 cm.",
	"largo_adua": "Bari intera, lungomare: da Piazza del Ferrarese a Piazza Diaz, in scala vera. Solo in modo LIBERO.",
	"piccolo": "L'incrocio del Piccolo Bar: Via Cognetti tra Via de Nicolò e Via Abbrescia, più l'angolo di Largo Adua. Piccola, per il deathmatch.",
}

var index := 0
var weapon := 0
var stili := {}          # indice del personaggio -> "blender" | "minecraft" (solo persone vere)

## ultimi nome e IP usati (restano quando si torna al menu)
static var last_name := ""
static var last_ip := ""
static var coop := true           # modo della partita che ospiti: CO-OP (ondate) o TUTTI CONTRO TUTTI
static var online := false        # modo scelto: false = gioca da solo, true = GIOCA apre il multiplayer
static var libero := false        # modo LIBERO (offline): niente nemici, si gira la mappa a piedi o in macchina
static var deathmatch := false    # DEATHMATCH A SQUADRE (game/deathmatch.gd): da solo con i bot o in rete
static var squadra := 0           # deathmatch: squadra scelta (0 = SQUADRA 1, 1 = SQUADRA 2)

var _screen := ""
var _sel := 0                     # voce evidenziata
var _items: Array[Button] = []    # voci della schermata (una riga ciascuna)
var _actions: Array[Callable] = []
var _values: Array[Callable] = []  # testo a destra della voce (la scelta di adesso); Callable() = niente
var _descs: Array[String] = []
var _cycles: Array[Callable] = []  # frecce sx/dx sulla voce: cambia la scelta senza entrare

var _root: Control
var _bg: Control                  # foto di Mauro + sfumatura (schermate senza vetrina)
var _logo: TextureRect
var _left: VBoxContainer          # colonna: titolo, pannelli, voci, descrizione
var _title: Label
var _list: VBoxContainer
var _desc: Label
var _foot: Control                # aiuto tasti e versione in basso
var _keys_panel: PanelContainer   # OPZIONI: elenco dei tasti
var _opt_box: VBoxContainer       # OPZIONI: nome
var _opt_name: LineEdit
var _history: Control             # pannello STORICO E RECORD (null = chiuso)

# vetrina (PERSONAGGI, ARMA)
var _vetrina_ui: Control
var _v_title: Label
var _v_sub: Label
var _v_hint: Label
var _v_stats: Label
var _v_chars: Control
var _v_cards: Array[Button] = []
var _v_guns: HBoxContainer
var _v_gun_btns: Array[Button] = []
var _v_style: Button

# multiplayer
var _mp_panel: PanelContainer
var _name_edit: LineEdit
var _ip_edit: LineEdit
var _net_status: Label
var _net_btns: Array[Button] = []  # partite trovate (spente mentre ci si collega)
var _connecting := false
var _found_box: VBoxContainer
var _found := {}                  # ip -> {"t", "btn"}
var _listen: PacketPeerUDP


func _ready() -> void:
	_load_settings()
	if last_name == "":
		last_name = OS.get_environment("USERNAME").capitalize()
	_root = Control.new()
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_root)
	_build_background()
	_build_column()
	_build_net_panel()
	_build_options()
	_build_vetrina_ui()
	get_viewport().size_changed.connect(_on_resize)

	var start := "main"
	for a in OS.get_cmdline_user_args():
		if String(a).begins_with("--menu="):
			start = String(a).substr(7)
	_show(start)
	if "--storico" in OS.get_cmdline_user_args():
		toggle_history.call_deferred()       # screenshot dello storico (con partite d'esempio, Storico.example)


func _exit_tree() -> void:
	get_viewport().disable_3d = false        # la partita ha bisogno del 3D
	if _listen:
		_listen.close()


# ---------------------------------------------------------------- pezzi fissi

## Foto di Mauro a tutto schermo (ritagliata ai lati se lo schermo non è 16:9) + sfumatura scura da sinistra.
func _build_background() -> void:
	_bg = Control.new()
	_bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	_bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_bg)
	var black := ColorRect.new()
	black.color = Color(0.008, 0.008, 0.012)
	black.set_anchors_preset(Control.PRESET_FULL_RECT)
	black.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_bg.add_child(black)
	var tex := _texture(SFONDO)
	if tex:
		var pic := TextureRect.new()
		pic.texture = tex
		pic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		pic.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
		pic.set_anchors_preset(Control.PRESET_FULL_RECT)
		pic.mouse_filter = Control.MOUSE_FILTER_IGNORE
		pic.modulate = Color(LUCE_FOTO, LUCE_FOTO, LUCE_FOTO)   # foto scurita, tendente al nero
		_bg.add_child(pic)
	var shade := _gradient(Vector2(1, 0), [Color(0, 0, 0, 0.92), Color(0, 0, 0, 0.7), Color(0, 0, 0, 0)])
	shade.anchor_right = 0.7
	shade.anchor_bottom = 1.0
	_bg.add_child(shade)


## Logo in alto a sinistra, colonna delle voci, aiuto in basso.
func _build_column() -> void:
	var tex := _texture(LOGO)
	_logo = TextureRect.new()
	_logo.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if tex:
		_logo.texture = tex
		_logo.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		_logo.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT
	_logo.position = Vector2(COL_X, 46.0)
	_logo.size = Vector2(COL_W, 110)
	_logo.pivot_offset = Vector2(COL_W / 2.0, 50)
	_logo.modulate = Color(0.85, 0.85, 0.85)
	_root.add_child(_logo)
	if tex == null:                          # niente immagine: resta il titolo scritto
		var t := _label(_logo, 56, HORIZONTAL_ALIGNMENT_LEFT)
		t.text = "MAURO OF DUTY"
		t.offset_top = 40.0
		t.add_theme_color_override("font_color", ORO)

	_left = VBoxContainer.new()
	_left.position = Vector2(COL_X, COL_Y)
	_left.custom_minimum_size = Vector2(COL_W, 0)
	_left.add_theme_constant_override("separation", 6)
	_left.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_left)
	_title = Label.new()
	_title.add_theme_font_size_override("font_size", 21)
	_title.add_theme_color_override("font_color", ORO)
	_title.add_theme_color_override("font_outline_color", Color.BLACK)
	_title.add_theme_constant_override("outline_size", 6)
	_left.add_child(_title)
	var line := ColorRect.new()
	line.color = Color(ORO, 0.55)
	line.custom_minimum_size = Vector2(COL_W, 2)
	line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_left.add_child(line)
	_list = VBoxContainer.new()
	_list.add_theme_constant_override("separation", 3)
	_list.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_left.add_child(_list)
	var gap := Control.new()
	gap.custom_minimum_size = Vector2(0, 10)
	gap.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_left.add_child(gap)
	_desc = Label.new()
	_desc.custom_minimum_size = Vector2(COL_W, 0)
	_desc.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_desc.add_theme_font_size_override("font_size", 17)
	_desc.add_theme_color_override("font_color", Color(1, 1, 1, 0.5))
	_desc.add_theme_color_override("font_outline_color", Color.BLACK)
	_desc.add_theme_constant_override("outline_size", 5)
	_left.add_child(_desc)

	_foot = Control.new()
	_foot.set_anchors_preset(Control.PRESET_FULL_RECT)
	_foot.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_foot)
	var help := _label(_foot, 15, HORIZONTAL_ALIGNMENT_LEFT)
	help.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	help.offset_left = COL_X
	help.offset_top = -40.0
	help.offset_bottom = -14.0
	help.text = "↑ ↓  scegli     ◀ ▶  cambia     INVIO  conferma     ESC  indietro"
	help.modulate = Color(1, 1, 1, 0.4)
	var ver := _label(_foot, 13, HORIZONTAL_ALIGNMENT_RIGHT)
	ver.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	ver.offset_right = -18.0
	ver.offset_top = -34.0
	ver.offset_bottom = -12.0
	ver.text = "versione %s" % Rete.version()
	ver.modulate = Color(1, 1, 1, 0.45)


## Pannello del MULTIPLAYER (sopra le voci OSPITA / UNISCITI): il tuo IP, nome, IP dell'amico, partite trovate.
func _build_net_panel() -> void:
	_mp_panel = PanelContainer.new()
	_mp_panel.custom_minimum_size = Vector2(COL_W, 0)
	var st := _style(Color(VERDE, 0.8), 0.82, 2)
	st.set_content_margin_all(16)
	_mp_panel.add_theme_stylebox_override("panel", st)
	_left.add_child(_mp_panel)
	_left.move_child(_mp_panel, 2)            # tra il titolo e le voci
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 8)
	_mp_panel.add_child(box)

	var ips := Rete.local_ips()
	var my_ip := Label.new()
	my_ip.text = "il tuo IP: %s" % (ips[0] if ips.size() > 0 else "nessuna rete")
	my_ip.tooltip_text = "Tutti i tuoi IP: %s
Gli amici sulla stessa rete scrivono questo IP e premono UNISCITI" % ", ".join(ips)
	my_ip.mouse_filter = Control.MOUSE_FILTER_PASS
	my_ip.add_theme_font_size_override("font_size", 18)
	my_ip.add_theme_color_override("font_color", VERDE)
	box.add_child(my_ip)

	_name_edit = _edit(box, "Il tuo nome")
	_name_edit.text = last_name
	_name_edit.max_length = 16
	_name_edit.text_changed.connect(_name_typed.bind(true))
	_name_edit.text_submitted.connect(func(_t: String) -> void: get_viewport().gui_release_focus())

	_ip_edit = _edit(box, "IP di chi ospita (per UNISCITI)")
	_ip_edit.text = last_ip
	_ip_edit.text_submitted.connect(func(_t: String) -> void: _join())

	# partite trovate sulla rete: un pulsante per ognuna
	_found_box = VBoxContainer.new()
	_found_box.add_theme_constant_override("separation", 6)
	box.add_child(_found_box)

	_net_status = Label.new()
	_net_status.add_theme_font_size_override("font_size", 15)
	_net_status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_net_status.custom_minimum_size = Vector2(COL_W - 40.0, 0)
	_net_status.visible = false
	box.add_child(_net_status)

	_listen = PacketPeerUDP.new()
	if _listen.bind(Rete.BEACON_PORT) != OK:
		_listen = null                # porta occupata (altra copia del gioco nel menu): pazienza


## OPZIONI: casella del nome (sopra le voci) e pannello con i tasti (a destra della colonna).
func _build_options() -> void:
	_opt_box = VBoxContainer.new()
	_opt_box.add_theme_constant_override("separation", 4)
	_left.add_child(_opt_box)
	_left.move_child(_opt_box, 3)
	var l := Label.new()
	l.text = "IL TUO NOME  (classifica, storico e multiplayer)"
	l.add_theme_font_size_override("font_size", 15)
	l.modulate = Color(1, 1, 1, 0.7)
	_opt_box.add_child(l)
	_opt_name = _edit(_opt_box, "Il tuo nome")
	_opt_name.max_length = 16
	_opt_name.text = last_name
	_opt_name.text_changed.connect(_name_typed.bind(false))
	_opt_name.text_submitted.connect(func(_t: String) -> void: get_viewport().gui_release_focus())

	_keys_panel = PanelContainer.new()
	_keys_panel.position = Vector2(COL_X + COL_W + 48.0, COL_Y)
	_keys_panel.custom_minimum_size = Vector2(520, 0)
	var st := _style(Color(ORO, 0.6), 0.82, 2)
	st.set_content_margin_all(18)
	_keys_panel.add_theme_stylebox_override("panel", st)
	_root.add_child(_keys_panel)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 4)
	_keys_panel.add_child(box)
	var keys := [
		["TASTI IN PARTITA", ""],
		["MUOVERSI", "WASD muovi · Shift (o tasto laterale del mouse) corri · Spazio salta · B super salto · F scivolata (o Ctrl correndo) · Ctrl accovacciati · Z a terra"],
		["SPARARE", "Click sinistro spara · Click destro ZOOM forte (doppio click = zoom leggero) · R ricarica · 1 / 2, rotellina o Q cambia arma (la seconda arriva dal forziere)"],
		["VEICOLI", "E sali e scendi dalla macchinina o dall'aeroplanino"],
		["ALTRO", "Tab classifica · V visuale frontale · T aspetto · F3 FPS · Esc libera il mouse"],
	]
	for k in keys:
		var h := Label.new()
		h.text = String(k[0])
		h.add_theme_font_size_override("font_size", 22 if String(k[1]) == "" else 16)
		h.add_theme_color_override("font_color", ORO)
		box.add_child(h)
		if String(k[1]) != "":
			var t := Label.new()
			t.text = String(k[1])
			t.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			t.custom_minimum_size = Vector2(480, 0)
			t.add_theme_font_size_override("font_size", 16)
			box.add_child(t)


## Pezzi della schermata con la vetrina 3D: titolo in alto a sinistra, schede in basso, aiuto.
func _build_vetrina_ui() -> void:
	_vetrina_ui = Control.new()
	_vetrina_ui.set_anchors_preset(Control.PRESET_FULL_RECT)
	_vetrina_ui.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_vetrina_ui)
	var shade := _gradient(Vector2(0, 1), [Color(0, 0, 0, 0), Color(0, 0, 0, 0.85)])
	shade.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	shade.offset_top = -330.0
	_vetrina_ui.add_child(shade)

	_v_title = _label(_vetrina_ui, 54, HORIZONTAL_ALIGNMENT_LEFT)
	_v_title.offset_left = COL_X
	_v_title.offset_top = 26.0
	_v_sub = _label(_vetrina_ui, 19, HORIZONTAL_ALIGNMENT_LEFT)
	_v_sub.offset_left = COL_X
	_v_sub.offset_top = 100.0
	_v_sub.add_theme_color_override("font_color", ORO)

	# PERSONAGGI: una scheda sotto ogni omino (la posizione la dà la telecamera della vetrina, _place_cards)
	_v_chars = Control.new()
	_v_chars.set_anchors_preset(Control.PRESET_FULL_RECT)
	_v_chars.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_vetrina_ui.add_child(_v_chars)
	for i in Characters.LIST.size():
		var card := _make_card(i)
		_v_chars.add_child(card)
		_v_cards.append(card)

	# ARMA: i numeri dell'arma scelta e una scheda per arma
	_v_stats = _label(_vetrina_ui, 20, HORIZONTAL_ALIGNMENT_CENTER)
	_v_stats.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	_v_stats.offset_top = -262.0
	_v_stats.offset_bottom = -228.0
	_v_guns = _riga(_vetrina_ui, -214.0, 58.0, 16)
	for i in Weapons.LIST.size():
		var wb := _button(_v_guns, Vector2(290, 58))
		wb.text = String(Weapons.LIST[i]["name"])
		wb.add_theme_font_size_override("font_size", 21)
		wb.pressed.connect(select_weapon.bind(i))
		_v_gun_btns.append(wb)

	var row := _riga(_vetrina_ui, -132.0, 50.0, 18)
	_v_style = _button(row, Vector2(300, 50))      # ASPETTO: solo per le persone vere
	_v_style.add_theme_font_size_override("font_size", 19)
	_v_style.pressed.connect(toggle_style)
	var done := _button(row, Vector2(300, 50))
	done.text = "FATTO   (Invio)"
	done.add_theme_font_size_override("font_size", 19)
	done.add_theme_stylebox_override("normal", _style(ORO, 0.85, 2))
	done.add_theme_stylebox_override("hover", _style(ORO, 0.95, 3, ORO.darkened(0.6)))
	done.pressed.connect(_back)

	_v_hint = _label(_vetrina_ui, 15, HORIZONTAL_ALIGNMENT_CENTER)
	_v_hint.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	_v_hint.offset_top = -40.0
	_v_hint.offset_bottom = -12.0
	_v_hint.modulate = Color(1, 1, 1, 0.6)


# ---------------------------------------------------------------- schermate

## Mostra la schermata s (una di SCHERMATE) con la voce sel evidenziata (-1 = quella di partenza).
## Si usa anche per ridisegnare la schermata di adesso quando cambia una scelta (_refresh).
func _show(s: String, sel := -1) -> void:
	if not s in SCHERMATE:
		s = "main"
	if s != _screen:
		get_viewport().gui_release_focus()
	_screen = s
	for c in _list.get_children():
		c.hide()                              # via subito dall'elenco (può essere la voce appena premuta)
		c.queue_free()
	_items.clear()
	_actions.clear()
	_values.clear()
	_descs.clear()
	_cycles.clear()

	var vetrina := s in VETRINA
	get_viewport().disable_3d = not vetrina   # niente 3D da disegnare: la foto copre tutto
	_bg.visible = not vetrina
	_logo.visible = not vetrina
	_left.visible = not vetrina
	_foot.visible = not vetrina
	_vetrina_ui.visible = vetrina
	_mp_panel.visible = s == "multiplayer"
	_opt_box.visible = s == "opzioni"
	_keys_panel.visible = s == "opzioni"

	var start := 0
	match s:
		"personaggi", "arma":
			_paint_vetrina()
			if s == "personaggi":
				_place_cards.call_deferred()
			return
		"mappa":
			start = _screen_mappa()
		"modo":
			start = _screen_modo()
		"multiplayer":
			start = _screen_multiplayer()
		"opzioni":
			start = _screen_opzioni()
		_:
			start = _screen_main()
	_sel = clampi(sel if sel >= 0 else start, 0, maxi(_items.size() - 1, 0))
	_paint()


func _screen_main() -> int:
	_title.text = "MENU PRINCIPALE"
	_item("PERSONAGGI", _show.bind("personaggi"), "Scegli chi sei, sotto i fari. Sono tutti uguali in campo: cambia solo l'aspetto.",
			func() -> String: return String(Characters.LIST[index]["name"]),
			func(d: int) -> void: select(posmod(index + d, Characters.LIST.size())))
	_item("ARMA", _show.bind("arma"), "L'arma con cui parti. La seconda arriva dal forziere alla fine di ogni ondata.",
			func() -> String: return String(Weapons.LIST[weapon]["name"]),
			func(d: int) -> void: select_weapon(posmod(weapon + d, Weapons.LIST.size())))
	_item("MAPPA", _show.bind("mappa"), "Dove si gioca: l'ufficio o una zona vera di Bari. Le mappe cambiano col modo di gioco (Bari intera solo in LIBERO).",
			func() -> String: return Mappe.nome(Mappe.scelta),
			func(d: int) -> void: next_map(d))
	_item("MODO DI GIOCO", _show.bind("modo"), "Ondate, DEATHMATCH a squadre con i bot, LIBERO senza nemici, oppure in rete con gli amici.",
			_mode_text)
	_item("STATISTICHE", toggle_history, "Record, classifica di tutti i tempi e ultime partite.  (H)")
	_item("OPZIONI", _show.bind("opzioni"), "Il tuo nome, schermo intero, aspetto delle persone vere ed elenco dei tasti.")
	var desc := "Parte la partita: ondate di nemici sempre più forti. Dopo ogni ondata un forziere ti dà una seconda arma."
	if online:
		desc = "Apre la schermata MULTIPLAYER: ospita una partita o unisciti a quella di un amico."
	elif libero:
		desc = "Nessun nemico: giri la mappa a piedi, in macchinina o in aeroplanino."
	elif deathmatch:
		desc = "Deathmatch a squadre: tu e 2 bot contro 3 bot. Vince chi arriva prima a %d uccisioni." % Config.DM_KILLS_TO_WIN
	var play := _item(_play_text(), _play_or_online, desc)
	play.set_meta("verde", true)
	play.custom_minimum_size.y = 58.0
	play.add_theme_font_size_override("font_size", 32)
	_item("ESCI", get_tree().quit, "Chiude il gioco.")
	return GIOCA


func _screen_mappa() -> int:
	_title.text = "MAPPA"
	var start := 0
	for k in Mappe.LIST.size():
		var id := String(Mappe.LIST[k]["id"])
		if not Mappe.modi(id).has(_modo()):
			continue                          # questa mappa non c'è nel modo scelto
		if id == Mappe.scelta:
			start = _items.size()
		_item(_mark(id == Mappe.scelta) + String(Mappe.LIST[k]["nome"]), _pick_map.bind(id), String(DESCR_MAPPE.get(id, "")))
	_item("◀  INDIETRO", _back, "Torna al menu principale.  (Esc)")
	return start


func _pick_map(id: String) -> void:
	select_map(id)
	_back()


func _screen_modo() -> int:
	_title.text = "MODO DI GIOCO"
	var m := _modo()
	_item(_mark(m == "ondate") + "OFFLINE  ·  ONDATE", _pick_mode.bind("ondate"),
			"Da solo contro ondate di nemici sempre più forti (gli omini del menu, con l'alone rosso).")
	_item(_mark(m == "dm" and not online) + "DEATHMATCH A SQUADRE", _pick_mode.bind("dm"),
			"Tu e 2 bot contro 3 bot, in una zona piccola di Bari. Vince la prima squadra a %d uccisioni (o chi ne ha di più dopo %d minuti)." % [Config.DM_KILLS_TO_WIN, int(Config.DM_TIME / 60.0)])
	_item(_mark(m == "libero") + "LIBERO", _pick_mode.bind("libero"),
			"Niente nemici: giri la mappa a piedi o in macchinina, anche Bari intera.  (G)")
	_item(_mark(m == "coop") + "MULTIPLAYER  ·  CO-OP", _pick_mode.bind("coop"),
			"Con gli amici sulla stessa rete, tutti insieme contro le stesse ondate.")
	_item(_mark(m == "pvp") + "MULTIPLAYER  ·  TUTTI CONTRO TUTTI", _pick_mode.bind("pvp"),
			"Con gli amici sulla stessa rete: ci si spara tra amici.")
	_item(_mark(m == "dm" and online) + "MULTIPLAYER  ·  DEATHMATCH A SQUADRE", _pick_mode.bind("mpdm"),
			"3 contro 3 con gli amici: ognuno sceglie la squadra, i posti liberi li prendono i bot.")
	_item("◀  INDIETRO", _back, "Torna al menu principale.  (Esc)")
	return ["ondate", "dm", "libero", "coop", "pvp", "mpdm"].find("mpdm" if online and m == "dm" else m)


## Voci di MODO DI GIOCO: offline e libero tornano al menu, il multiplayer apre la sua schermata.
func _pick_mode(m: String) -> void:
	deathmatch = m == "dm" or m == "mpdm"
	match m:
		"ondate", "dm":
			set_online(false)
			_back()
		"libero":
			set_libero()
			_back()
		_:
			coop = m == "coop"
			set_online(true)


## Modo di gioco scelto, come in "modi" di world/mappe.gd: ondate, libero, dm, coop, pvp.
static func _modo() -> String:
	if deathmatch:
		return "dm"
	if online:
		return "coop" if coop else "pvp"
	return "libero" if libero else "ondate"


## Se la mappa scelta non c'è nel modo di adesso, prende la prima che c'è.
func _fix_map() -> void:
	if Mappe.modi(Mappe.scelta).has(_modo()):
		return
	for mp in Mappe.LIST:
		if Mappe.modi(String(mp["id"])).has(_modo()):
			Mappe.scelta = String(mp["id"])
			return


func _screen_multiplayer() -> int:
	_title.text = "MULTIPLAYER"
	_item("OSPITA PARTITA", _host, "Apri la partita su questo computer: gli amici sulla stessa rete scrivono il tuo IP (in alto) e premono UNISCITI.")
	_item("UNISCITI", _join, "Entra nella partita dell'IP scritto sopra (o premi una partita trovata sulla rete).")
	_item("MODO", _toggle_coop, "Lo decide chi ospita. CO-OP = tutti insieme contro le ondate, TUTTI CONTRO TUTTI = ci si spara tra amici, DEATHMATCH = 3 contro 3 con i bot.",
			func() -> String: return "DEATHMATCH" if deathmatch else ("CO-OP" if coop else "TUTTI CONTRO TUTTI"),
			func(_d: int) -> void: _toggle_coop())
	if deathmatch:
		_item("SQUADRA", _toggle_team, "Deathmatch: in che squadra vuoi giocare. Se due amici scelgono la stessa, giocano insieme (+1 bot) contro 3 bot.",
				func() -> String: return "SQUADRA %d" % (squadra + 1),
				func(_d: int) -> void: _toggle_team())
	_item("◀  INDIETRO", _back, "Torna al menu principale.  (Esc)")
	if _name_edit.text.strip_edges() == "":
		_name_edit.grab_focus()
	return 0


## MODO in rete: CO-OP -> TUTTI CONTRO TUTTI -> DEATHMATCH -> CO-OP...
func _toggle_coop() -> void:
	if deathmatch:
		deathmatch = false
		coop = true
	elif coop:
		coop = false
	else:
		deathmatch = true
	_fix_map()
	_save_settings()
	_refresh()


func _toggle_team() -> void:
	squadra = 1 - squadra
	_save_settings()
	_refresh()


func _screen_opzioni() -> int:
	_title.text = "OPZIONI"
	_opt_name.text = _name_edit.text
	_item("NOME", func() -> void: _opt_name.grab_focus(), "Scrivi il tuo nome qui sopra e premi Invio.",
			func() -> String: return _name_edit.text.strip_edges())
	_item("SCHERMO INTERO", _toggle_fullscreen, "Gioca a tutto schermo o in finestra.",
			func() -> String: return "SÌ" if _fullscreen() else "NO",
			func(_d: int) -> void: _toggle_fullscreen())
	if not _real_people().is_empty():
		_item("ASPETTO PERSONE VERE", _toggle_style_all, "Le persone vere (Matteo, Broski...) come modello Blender o a cubi (Minecraft). In PERSONAGGI il tasto T cambia solo quella scelta.",
				_style_all_text, func(_d: int) -> void: _toggle_style_all())
	_item("◀  INDIETRO", _back, "Torna al menu principale.  (Esc)")
	return 1


func _back() -> void:
	if _screen == "main":
		return
	_save_settings()
	_show("main", int(DA_DOVE.get(_screen, GIOCA)))


## Ridisegna la schermata di adesso dopo che è cambiata una scelta.
func _refresh() -> void:
	if _screen in VETRINA:
		_paint_vetrina()
	elif _screen != "":
		_show(_screen, _sel)


func _mark(on: bool) -> String:
	return "●  " if on else "     "


func _play_text() -> String:
	if online:
		return "▶  GIOCA ONLINE"
	if deathmatch:
		return "▶  DEATHMATCH"
	return "▶  MAPPA" if libero else "▶  GIOCA"


func _mode_text() -> String:
	var t := ("CO-OP ONLINE" if coop else "TUTTI vs TUTTI") if online else ("LIBERO" if libero else "OFFLINE")
	if deathmatch:
		t = "DEATHMATCH ONLINE" if online else "DEATHMATCH"
	if _found.size() > 0:
		t += "  ·  %d IN RETE!" % _found.size()
	return t


# ---------------------------------------------------------------- voci

## Una voce della colonna. value = testo a destra (la scelta di adesso), cycle = cosa fanno le frecce sx/dx.
func _item(text: String, action: Callable, desc := "", value := Callable(), cycle := Callable()) -> Button:
	var b := Button.new()
	b.text = text
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	b.custom_minimum_size = Vector2(COL_W, 48)
	b.focus_mode = Control.FOCUS_NONE
	b.add_theme_font_size_override("font_size", 27)
	b.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	var i := _items.size()
	b.mouse_entered.connect(_hover.bind(i))
	b.pressed.connect(_activate.bind(i))
	var v := Label.new()
	v.name = "Valore"
	v.set_anchors_preset(Control.PRESET_FULL_RECT)
	v.offset_right = -18.0
	v.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	v.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_theme_font_size_override("font_size", 18)
	b.add_child(v)
	_list.add_child(b)
	_items.append(b)
	_actions.append(action)
	_values.append(value)
	_descs.append(desc)
	_cycles.append(cycle)
	return b


## Colori delle voci: quella evidenziata ha il testo ROSA su una barra rosa quasi trasparente (bordo rosa a sinistra),
## le altre testo GRIGIO scuro (GIOCA resta verde).
func _paint() -> void:
	for i in _items.size():
		var b := _items[i]
		var on := i == _sel
		var sb := StyleBoxFlat.new()
		sb.bg_color = Color(ROSA, 0.16) if on else Color(0, 0, 0, 0)
		sb.border_color = ROSA
		sb.border_width_left = 6 if on else 0
		sb.content_margin_left = 22.0
		sb.content_margin_right = 18.0
		for k in ["normal", "hover", "pressed", "focus", "disabled"]:
			b.add_theme_stylebox_override(k, sb)
		var fc := ROSA if on else (VERDE.darkened(0.25) if b.has_meta("verde") else GRIGIO)
		for k in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color"]:
			b.add_theme_color_override(k, fc)
		b.add_theme_constant_override("outline_size", 6)
		var v: Label = b.get_node("Valore")
		v.text = String(_values[i].call()) if _values[i].is_valid() else ""
		v.add_theme_color_override("font_color", ROSA if on else ORO.darkened(0.25))
		v.add_theme_color_override("font_outline_color", Color.BLACK)
		v.add_theme_constant_override("outline_size", 5)
	_desc.text = _descs[_sel] if _sel < _descs.size() else ""


func _hover(i: int) -> void:
	if i != _sel and i < _items.size():
		_sel = i
		_paint()


func _activate(i: int) -> void:
	if i < 0 or i >= _actions.size():
		return
	_sel = i
	_actions[i].call()


func _move(d: int) -> void:
	if _items.is_empty():
		return
	_sel = posmod(_sel + d, _items.size())
	_paint()


func _cycle(d: int) -> void:
	if _sel < _cycles.size() and _cycles[_sel].is_valid():
		_cycles[_sel].call(d)


# ---------------------------------------------------------------- vetrina (PERSONAGGI, ARMA)

func _paint_vetrina() -> void:
	var pers := _screen == "personaggi"
	var acc: Color = Characters.LIST[index]["accent"]
	_v_chars.visible = pers
	_v_guns.visible = not pers
	_v_stats.visible = not pers
	if pers:
		_v_title.text = "PERSONAGGI"
		_v_sub.text = "Sono tutti uguali in campo: cambia solo l'aspetto."
		_v_hint.text = "◀ ▶  o  1-%d  scegli     T  aspetto     Q / E  arma     INVIO o ESC  torna al menu" % Characters.LIST.size()
	else:
		_v_title.text = "ARMA"
		_v_sub.text = "Si parte con questa. La seconda arriva dal forziere alla fine di ogni ondata."
		_v_hint.text = "◀ ▶  scegli     INVIO o ESC  torna al menu"
		var w: Dictionary = Weapons.LIST[weapon]
		_v_stats.text = "DANNO %d     ·     %.0f COLPI AL SECONDO     ·     CARICATORE %d     ·     %s" % [
				int(w["damage"]), 1.0 / float(w["fire_delay"]), int(w["mag"]), "RAFFICA" if w["auto"] else "COLPO SINGOLO"]
	for i in _v_cards.size():
		var accent: Color = Characters.LIST[i]["accent"]
		var on := i == index
		var b := _v_cards[i]
		b.add_theme_stylebox_override("normal", _style(accent if on else Color(0.35, 0.35, 0.4), 0.9 if on else 0.7, 4 if on else 2))
		b.add_theme_stylebox_override("hover", _style(accent if on else Color(0.6, 0.6, 0.65), 0.9, 4 if on else 3))
		b.add_theme_stylebox_override("pressed", _style(accent, 0.95, 4))
	for i in _v_gun_btns.size():
		_scelta(_v_gun_btns[i], i == weapon, acc)
	var st := style_of(index)
	_v_style.visible = pers and st != ""
	_v_style.text = "ASPETTO:  %s  (T)" % st.to_upper()
	var dark := Color(0.05, 0.06, 0.08)
	_v_style.add_theme_stylebox_override("normal", _style(acc, 0.9, 2, dark))
	_v_style.add_theme_stylebox_override("hover", _style(acc, 0.95, 3, acc.darkened(0.6)))


## Mette ogni scheda dei personaggi sotto il suo omino (dove la telecamera della vetrina lo vede).
func _place_cards() -> void:
	var vs := get_viewport().get_visible_rect().size
	var n := _v_cards.size()
	var xs: Array[float] = []
	var stage := get_parent()
	var cam: Camera3D = stage.get("_cam") if stage else null
	var plates: Variant = stage.get("_plates") if stage else null
	if cam and cam.is_inside_tree() and plates is Array and (plates as Array).size() == n:
		for p in plates:
			xs.append(cam.unproject_position((p as Node3D).global_position).x)
	else:
		for i in n:
			xs.append(vs.x * (0.5 + (i - (n - 1) / 2.0) * 0.85 / maxf(n, 1)))
	var step := absf(xs[1] - xs[0]) if n > 1 else 200.0
	var w := clampf(step - 14.0, 110.0, 190.0)
	for i in n:
		var x := clampf(xs[i] - w / 2.0, 6.0, vs.x - w - 6.0)
		_v_cards[i].size = Vector2(w, 58)
		_v_cards[i].position = Vector2(x, vs.y - 214.0)


func _on_resize() -> void:
	if _screen == "personaggi":
		_place_cards()


func _make_card(i: int) -> Button:
	var d: Dictionary = Characters.LIST[i]
	var accent: Color = d["accent"]
	var b := Button.new()
	b.custom_minimum_size = Vector2(110, 58)
	b.focus_mode = Control.FOCUS_NONE
	b.add_theme_stylebox_override("focus", StyleBoxEmpty.new())
	b.pressed.connect(select.bind(i))
	b.text = "%d  %s" % [i + 1, d["name"]]
	b.clip_text = true
	b.add_theme_font_size_override("font_size", 22)
	for st in ["font_color", "font_hover_color", "font_pressed_color"]:
		b.add_theme_color_override(st, accent)
	return b


# ---------------------------------------------------------------- tasti

func _unhandled_input(event: InputEvent) -> void:
	if not (event is InputEventKey and event.pressed):
		return
	var key: int = (event as InputEventKey).keycode
	if event.is_echo() and not key in [KEY_UP, KEY_DOWN, KEY_LEFT, KEY_RIGHT]:
		return
	var done := true
	if _history:
		# storico aperto: si chiude con H o Esc, gli altri tasti non fanno niente
		if key == KEY_H or key == KEY_ESCAPE:
			toggle_history()
	elif _screen in VETRINA:
		done = _keys_vetrina(key)
	else:
		done = _keys_list(key)
	if done:
		get_viewport().set_input_as_handled()


func _number(key: int) -> int:
	if key >= KEY_1 and key <= KEY_9:
		return key - KEY_1
	if key >= KEY_KP_1 and key <= KEY_KP_9:
		return key - KEY_KP_1
	return -1


func _keys_list(key: int) -> bool:
	var n := _number(key)
	if n >= 0:
		if n < Characters.LIST.size():
			select(n)
		return true
	var nw := Weapons.LIST.size()
	match key:
		KEY_UP, KEY_W:
			_move(-1)
		KEY_DOWN, KEY_S:
			_move(1)
		KEY_LEFT, KEY_A:
			_cycle(-1)
		KEY_RIGHT, KEY_D:
			_cycle(1)
		KEY_ENTER, KEY_KP_ENTER, KEY_SPACE:
			_activate(_sel)
		KEY_ESCAPE, KEY_BACKSPACE:
			_back()
		KEY_Q:
			select_weapon((weapon + nw - 1) % nw)
		KEY_E:
			select_weapon((weapon + 1) % nw)
		KEY_T:
			toggle_style()
		KEY_M:
			set_online(true)
		KEY_N:
			next_map()
		KEY_G:
			set_libero()
		KEY_H:
			toggle_history()
		_:
			return false
	return true


func _keys_vetrina(key: int) -> bool:
	var nc := Characters.LIST.size()
	var nw := Weapons.LIST.size()
	var n := _number(key)
	if _screen == "personaggi":
		if n >= 0:
			if n < nc:
				select(n)
			return true
		match key:
			KEY_LEFT, KEY_A:
				select((index + nc - 1) % nc)
			KEY_RIGHT, KEY_D:
				select((index + 1) % nc)
			KEY_T:
				toggle_style()
			KEY_Q:
				select_weapon((weapon + nw - 1) % nw)
			KEY_E:
				select_weapon((weapon + 1) % nw)
			KEY_ENTER, KEY_KP_ENTER, KEY_SPACE, KEY_ESCAPE, KEY_BACKSPACE:
				_back()
			_:
				return false
		return true
	if n >= 0:
		if n < nw:
			select_weapon(n)
		return true
	match key:
		KEY_LEFT, KEY_A, KEY_UP, KEY_W, KEY_Q:
			select_weapon((weapon + nw - 1) % nw)
		KEY_RIGHT, KEY_D, KEY_DOWN, KEY_S, KEY_E:
			select_weapon((weapon + 1) % nw)
		KEY_ENTER, KEY_KP_ENTER, KEY_SPACE, KEY_ESCAPE, KEY_BACKSPACE:
			_back()
		_:
			return false
	return true


# ---------------------------------------------------------------- scelte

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


func _real_people() -> Array[int]:
	var r: Array[int] = []
	for i in Characters.LIST.size():
		if style_of(i) != "":
			r.append(i)
	return r


## OPZIONI: aspetto di TUTTE le persone vere insieme.
func _style_all_text() -> String:
	var mc := 0
	var people := _real_people()
	for i in people:
		if style_of(i) == "minecraft":
			mc += 1
	if mc == 0:
		return "BLENDER"
	return "MINECRAFT" if mc == people.size() else "MISTO"


func _toggle_style_all() -> void:
	var to := "blender" if _style_all_text() == "MINECRAFT" else "minecraft"
	for i in _real_people():
		if style_of(i) != to:
			stili[i] = to
			style_changed.emit(i, to)
	_refresh()


func _fullscreen() -> bool:
	return DisplayServer.window_get_mode() in [DisplayServer.WINDOW_MODE_FULLSCREEN, DisplayServer.WINDOW_MODE_EXCLUSIVE_FULLSCREEN]


func _toggle_fullscreen() -> void:
	DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED if _fullscreen() else DisplayServer.WINDOW_MODE_FULLSCREEN)
	_refresh()


## MAPPA (tasto N): la prossima (d = 1) o la precedente (d = -1) della lista di world/mappe.gd.
func next_map(d := 1) -> void:
	var ok := []                          # solo le mappe del modo scelto (world/mappe.gd, "modi")
	for mp in Mappe.LIST:
		if Mappe.modi(String(mp["id"])).has(_modo()):
			ok.append(String(mp["id"]))
	if ok.is_empty():
		return
	var i := maxi(ok.find(Mappe.scelta), 0)
	select_map(String(ok[posmod(i + d, ok.size())]))


func select_map(id: String) -> void:
	Mappe.scelta = id
	_save_settings()
	_refresh()


## MODO: OFFLINE (si gioca da soli contro le ondate) o MULTIPLAYER (apre la schermata della rete).
func set_online(v: bool) -> void:
	online = v
	libero = false
	_fix_map()
	_save_settings()
	if v:
		_show("multiplayer")
	else:
		_refresh()


## MODO LIBERO (tasto G): offline senza nemici, solo la mappa, il personaggio e i veicoli.
func set_libero() -> void:
	online = false
	libero = true
	deathmatch = false
	_fix_map()
	_save_settings()
	_refresh()


## Apre / chiude la schermata MULTIPLAYER (tasto M).
func toggle_multiplayer() -> void:
	if _screen == "multiplayer":
		_back()
	else:
		_show("multiplayer")


## GIOCA (o Invio): offline parte la partita, in multiplayer apre la schermata OSPITA / UNISCITI.
func _play_or_online() -> void:
	if online:
		_show("multiplayer")
	else:
		_play()


func _play() -> void:
	_player_name()                    # il nome serve anche offline (classifica e storico)
	_save_settings()
	start_game.emit(index, weapon, style_of(index))


# ---------------------------------------------------------------- multiplayer

## Il nome si scrive in due posti (OPZIONI e MULTIPLAYER): restano uguali.
func _name_typed(t: String, from_mp: bool) -> void:
	var other := _opt_name if from_mp else _name_edit
	if other.text != t:
		other.text = t
	last_name = t.strip_edges()
	if _screen == "opzioni":
		_paint()


func _player_name() -> String:
	var n := _name_edit.text.strip_edges()
	if n == "":
		n = String(Characters.LIST[index]["name"])
	last_name = n
	return n


func _host() -> void:
	if _connecting:
		return
	set_net_status("Apro la partita...")
	var n := _player_name()
	_save_settings()
	host_game.emit(index, weapon, style_of(index), n, coop)


func _join() -> void:
	if _connecting:
		return
	var ip := _ip_edit.text.strip_edges()
	if ip == "":
		set_net_status("Scrivi l'IP di chi ospita (lo vede nel suo menu)")
		_ip_edit.grab_focus()
		return
	last_ip = ip
	var n := _player_name()
	_save_settings()
	set_net_status("Mi collego a %s..." % ip)
	_connecting = true
	for b in _net_btns:
		b.disabled = true
	join_game.emit(index, weapon, style_of(index), n, ip)


## Messaggio nel pannello del multiplayer (riattiva i pulsanti: il tentativo è finito).
func set_net_status(text: String) -> void:
	_net_status.text = text
	_net_status.visible = text != ""
	if text != "" and _screen != "multiplayer":
		_show("multiplayer")             # il messaggio si deve vedere (es. "non riesco a collegarmi")
	_connecting = false
	for b in _net_btns:
		b.disabled = false


func _process(_delta: float) -> void:
	if _logo and _logo.visible:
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
	if _found.size() != before and not _screen in VETRINA:
		_paint()                                      # MODO DI GIOCO avvisa: "1 IN RETE!"


func _load_settings() -> void:
	if get_tree().current_scene == null:
		return                       # test automatici (tools/test_*.gd): non usano le scelte salvate di chi gioca
	var cf := ConfigFile.new()
	if cf.load(SAVE) != OK:
		return
	if last_name == "":
		last_name = String(cf.get_value("rete", "nome", ""))
	if last_ip == "":
		last_ip = String(cf.get_value("rete", "ip", ""))
	coop = bool(cf.get_value("rete", "coop", coop))
	online = bool(cf.get_value("gioco", "online", online))
	libero = bool(cf.get_value("gioco", "libero", libero))
	deathmatch = bool(cf.get_value("gioco", "deathmatch", deathmatch))
	squadra = clampi(int(cf.get_value("rete", "squadra", squadra)), 0, 1)
	var m := String(cf.get_value("gioco", "mappa", Mappe.scelta))
	if Mappe.esiste(m) and not "--mappa=" in " ".join(OS.get_cmdline_user_args()):
		Mappe.scelta = m
		_fix_map()


func _save_settings() -> void:
	var cf := ConfigFile.new()
	cf.set_value("rete", "nome", last_name)
	cf.set_value("rete", "ip", last_ip)
	cf.set_value("rete", "coop", coop)
	cf.set_value("gioco", "mappa", Mappe.scelta)
	cf.set_value("gioco", "online", online)
	cf.set_value("gioco", "libero", libero)
	cf.set_value("gioco", "deathmatch", deathmatch)
	cf.set_value("rete", "squadra", squadra)
	cf.save(SAVE)


# ---------------------------------------------------------------- storico

## STORICO E RECORD (voce STATISTICHE o tasto H): record, classifica di tutti i tempi per giocatore e ultime partite
## (dati salvati da main.gd a fine partita in game/storico.gd). Si chiude con H, Esc o CHIUDI.
func toggle_history() -> void:
	if _history and is_instance_valid(_history):
		_history.queue_free()
		_history = null
		return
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
	var st := _style(ORO, 1.0, 3)
	st.set_content_margin_all(24)
	panel.add_theme_stylebox_override("panel", st)
	dim.add_child(panel)
	var outer := VBoxContainer.new()
	outer.add_theme_constant_override("separation", 12)
	panel.add_child(outer)
	var top := HBoxContainer.new()
	outer.add_child(top)
	var title := _cell(top, "STATISTICHE  ·  STORICO E RECORD", 36, ORO)
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var close := _button(top, Vector2(200, 46))
	close.text = "CHIUDI  (Esc)"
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

	_cell(box, "RECORD", 26, VERDE)
	var rec := _grid(box, 3)
	for r in Storico.records(all):
		_cell(rec, String(r[0]), 20, Color(1, 1, 1, 0.85))
		_cell(rec, String(r[1]), 22, ORO)
		_cell(rec, String(r[2]), 18, Color(1, 1, 1, 0.6))

	_cell(box, "\nCLASSIFICA DI TUTTI I TEMPI", 26, VERDE)
	var lb := _grid(box, 9)
	for h in ["#", "GIOCATORE", "PARTITE", "UCCISIONI", "ASSIST", "PUNTI", "DANNI", "MIGLIOR PARTITA", "ONDATA MAX"]:
		_cell(lb, h, 16, Color(1, 1, 1, 0.6))
	var board := Storico.leaderboard(all)
	for i in board.size():
		var b: Dictionary = board[i]
		var c := ORO if i == 0 else Color.WHITE
		_cell(lb, str(i + 1), 20, c)
		_cell(lb, String(b["name"]), 20, c)
		_cell(lb, str(b["partite"]), 20, c)
		_cell(lb, str(b["kills"]), 20, c)
		_cell(lb, str(b["assists"]), 20, c)
		_cell(lb, str(b["points"]), 20, c)
		_cell(lb, "%.0f" % float(b["damage"]), 20, c)
		_cell(lb, str(b["best"]), 20, c)
		_cell(lb, str(b["best_wave"]), 20, c)

	_cell(box, "\nULTIME PARTITE", 26, VERDE)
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
		_cell(last, "%s (%d)" % [first.get("name", "?"), int(first.get("points", 0))], 18, ORO)
		_cell(last, ", ".join(who), 16, Color(1, 1, 1, 0.75))


# ---------------------------------------------------------------- aiutini grafici

## Immagine del progetto (importata da Godot; se non lo è ancora, letta direttamente dal file).
func _texture(path: String) -> Texture2D:
	if ResourceLoader.exists(path):
		return load(path)
	if not FileAccess.file_exists(path):
		return null
	var img := Image.load_from_file(ProjectSettings.globalize_path(path))
	return ImageTexture.create_from_image(img) if img else null


## Sfumatura (dir = (1,0) da sinistra a destra, (0,1) dall'alto in basso) tra i colori dati.
func _gradient(dir: Vector2, colors: Array) -> TextureRect:
	var g := Gradient.new()
	var offs := PackedFloat32Array()
	var cols := PackedColorArray()
	for k in colors.size():
		offs.append(float(k) / (colors.size() - 1))
		cols.append(colors[k])
	g.offsets = offs
	g.colors = cols
	var gt := GradientTexture2D.new()
	gt.gradient = g
	gt.width = 256 if dir.x > 0.0 else 4
	gt.height = 256 if dir.y > 0.0 else 4
	gt.fill_from = Vector2.ZERO
	gt.fill_to = dir
	var r := TextureRect.new()
	r.texture = gt
	r.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	r.stretch_mode = TextureRect.STRETCH_SCALE
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return r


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


func _edit(parent: Control, placeholder: String) -> LineEdit:
	var e := LineEdit.new()
	e.placeholder_text = placeholder
	e.custom_minimum_size = Vector2(0, 44)
	e.add_theme_font_size_override("font_size", 18)
	e.add_theme_stylebox_override("normal", _style(Color(0.5, 0.5, 0.55), 0.9, 2))
	e.add_theme_stylebox_override("focus", _style(VERDE, 0.95, 2))
	parent.add_child(e)
	return e


## Pulsante di una scelta (arma): acceso = bordo e fondo del colore, spento = grigio.
func _scelta(b: Button, on: bool, acc: Color) -> void:
	var dark := Color(0.05, 0.06, 0.08)
	b.add_theme_stylebox_override("normal", _style(acc if on else Color(0.35, 0.35, 0.4), 0.9 if on else 0.7, 4 if on else 2, acc.darkened(0.6) if on else dark))
	b.add_theme_stylebox_override("hover", _style(acc if on else Color(0.6, 0.6, 0.65), 0.9, 4 if on else 3, acc.darkened(0.5) if on else dark))
	b.add_theme_color_override("font_color", Color.WHITE if on else Color(1, 1, 1, 0.7))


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
