extends Button
## UN PEZZO DEL MENU che si preme, disegnato col codice. Tipi:
##   VOCE          una parola grande centrata (GIOCA OFFLINE, PARTI...)
##   VALORE        etichetta a sinistra, valore tra due freccette a destra (GIRI < 3 >): sinistra/destra o clic su una
##                 delle due metà lo cambiano. "cambia" riceve -1 o +1 e ritorna il testo nuovo
##   INDIETRO, OPZIONI, RECORD   icone: freccia verso sinistra, ingranaggio, coppa
##   PRIMA, DOPO   freccette ai lati dell'auto (si vedono solo mentre si muove il mouse: "visibile" lo decide menu.gd)
##   STANZA        il riquadro grande di GIOCA ONLINE: spento se nessuno ha creato la partita, rosa acceso se c'è
## Funziona con mouse, tastiera e joypad: passarci sopra col mouse lo sceglie.

const Stile := preload("res://scripts/ui/stile.gd")

enum Tipo { VOCE, VALORE, INDIETRO, OPZIONI, RECORD, PRIMA, DOPO, STANZA }

var tipo: int = Tipo.VOCE
var testo := ""
var sotto := ""                  # STANZA: riga piccola sotto la parola grande
var valore := ""
var cambia := Callable()
var neon := Color.WHITE
var dim := 64
var segnale := false             # VOCE: puntino rosa che pulsa (un amico ha creato una partita)
var visibile := 1.0              # PRIMA e DOPO: 0 = nascoste
var luce := 0.0                  # 0..1: quanto è acceso (sale quando è scelto)
var _t := 0.0


func _ready() -> void:
	for s in ["normal", "hover", "pressed", "focus", "disabled", "hover_pressed"]:
		add_theme_stylebox_override(s, StyleBoxEmpty.new())
	if focus_mode != Control.FOCUS_NONE:
		mouse_entered.connect(grab_focus)
	mouse_default_cursor_shape = Control.CURSOR_ARROW if disabled else Control.CURSOR_POINTING_HAND
	if tipo == Tipo.VALORE:
		pressed.connect(muovi.bind(1))       # INVIO: avanti di uno (il mouse passa da _gui_input)


## Cambia il valore di un passo (d = -1 o +1).
func muovi(d: int) -> void:
	valore = String(cambia.call(d))
	queue_redraw()


func _gui_input(event: InputEvent) -> void:
	if tipo == Tipo.VALORE and event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		accept_event()
		if event.pressed:
			muovi(-1 if event.position.x < _centro_valore() else 1)


func _process(delta: float) -> void:
	_t += delta
	var acceso := has_focus() or (focus_mode == Control.FOCUS_NONE and is_hovered())
	var nuova := move_toward(luce, 1.0 if acceso else 0.0, delta * 7.0)
	if nuova != luce or segnale or tipo in [Tipo.STANZA, Tipo.PRIMA, Tipo.DOPO]:
		luce = nuova
		queue_redraw()


func _centro_valore() -> float:
	return size.x - _largo_valore() / 2.0


func _largo_valore() -> float:
	return size.x * 0.56


func _draw() -> void:
	var c := size / 2.0
	var col := Stile.SPENTO.lerp(Color.WHITE, luce)
	match tipo:
		Tipo.VOCE:
			Stile.scritta(self, Stile.voce(), testo, Vector2(c.x, c.y + dim * 0.36), dim, col, neon, luce)
			if segnale:
				var p := Vector2(c.x + Stile.larghezza(Stile.voce(), testo, dim) / 2.0 + 34.0, c.y)
				var onda := fmod(_t, 1.2) / 1.2
				draw_circle(p, 8.0 + 18.0 * onda, Color(Stile.AMICO, 0.45 * (1.0 - onda)))
				draw_circle(p, 8.0, Stile.AMICO)
		Tipo.VALORE:
			var base := c.y + dim * 0.36
			draw_string(Stile.voce(), Vector2(0, base), testo, HORIZONTAL_ALIGNMENT_LEFT, -1, dim, col)
			var x := _centro_valore()
			Stile.scritta(self, Stile.voce(), valore, Vector2(x, base), dim, col, neon, luce)
			var lato := _largo_valore() / 2.0 - dim * 0.25
			_freccetta(Vector2(x - lato, c.y), -1.0, dim * 0.2, col, 3.0)
			_freccetta(Vector2(x + lato, c.y), 1.0, dim * 0.2, col, 3.0)
		Tipo.PRIMA, Tipo.DOPO:
			var d := -1.0 if tipo == Tipo.PRIMA else 1.0
			var p := c + Vector2(d * size.x * 0.12, 0)
			draw_polyline(PackedVector2Array([p + Vector2(-d * 15, -34), p + Vector2(d * 15, 0), p + Vector2(-d * 15, 34)]),
					Color(Color.WHITE, visibile * lerpf(0.3, 1.0, luce)), 5.0, true)
		Tipo.INDIETRO:
			_alone(c)
			_linea([c + Vector2(20, 0), c + Vector2(-20, 0)], col)
			_linea([c + Vector2(-5, -15), c + Vector2(-20, 0), c + Vector2(-5, 15)], col)
		Tipo.OPZIONI:
			_alone(c)
			_ingranaggio(c, col)
		Tipo.RECORD:
			_alone(c)
			_coppa(c, col)
		Tipo.STANZA:
			_stanza(c)


func _alone(c: Vector2) -> void:
	for k in 5:
		draw_circle(c, 18.0 + 5.0 * k, Color(neon, 0.045 * luce))


## Riga con estremi e spigoli tondi. Il colore si rende pieno (mescolato al fondo): da trasparente gli spigoli, disegnati
## due volte, si vedrebbero come puntini.
func _linea(punti: Array, col: Color, larga := 3.5) -> void:
	var p := PackedVector2Array(punti)
	col = Stile.FONDO.lerp(Color(col, 1.0), col.a)
	draw_polyline(p, col, larga, true)
	for q in p:
		draw_circle(q, larga / 2.0, col, true, -1.0, true)


func _freccetta(c: Vector2, verso: float, alta: float, col: Color, larga: float) -> void:
	var x := verso * alta * 0.45
	_linea([c + Vector2(-x, -alta), c + Vector2(x, 0), c + Vector2(-x, alta)], col, larga)


func _ingranaggio(c: Vector2, col: Color) -> void:
	var punti := []
	var denti := 8
	for i in denti:
		for k in [[-0.30, 16.0], [-0.17, 22.0], [0.17, 22.0], [0.30, 16.0]]:
			punti.append(c + Vector2.from_angle(TAU * (i + float(k[0])) / denti + luce * 0.4) * float(k[1]))
	punti.append(punti[0])
	_linea(punti, col, 3.0)
	draw_arc(c, 7.0, 0.0, TAU, 28, col, 3.0, true)


func _coppa(c: Vector2, col: Color) -> void:
	var vaso := [c + Vector2(-12, -20)]
	for i in 13:                                 # il fondo tondo del vaso
		vaso.append(c + Vector2(0, -7) + Vector2.from_angle(PI - PI * i / 12.0) * 12.0)
	vaso.append(c + Vector2(12, -20))
	vaso.append(vaso[0])
	_linea(vaso, col, 3.0)
	draw_arc(c + Vector2(-13, -11), 7.0, PI * 0.5, PI * 1.5, 14, col, 3.0, true)     # manici
	draw_arc(c + Vector2(13, -11), 7.0, -PI * 0.5, PI * 0.5, 14, col, 3.0, true)
	_linea([c + Vector2(0, 5), c + Vector2(0, 17)], col, 3.0)
	_linea([c + Vector2(-10, 18), c + Vector2(10, 18)], col, 3.5)


## Riquadro della partita dell'amico.
func _stanza(c: Vector2) -> void:
	var s := StyleBoxFlat.new()
	s.set_corner_radius_all(14)
	s.set_border_width_all(2)
	if disabled and testo == "":
		s.bg_color = Color(1, 1, 1, 0.018)
		s.border_color = Color(1, 1, 1, 0.11)
		draw_style_box(s, Rect2(Vector2.ZERO, size))
		Stile.scritta(self, Stile.piccolo(), sotto, Vector2(c.x, c.y + 8), 24, Stile.GRIGIO)
		return
	var battito := 0.5 + 0.5 * sin(_t * 4.0) if not disabled else 0.0
	var forza := 0.0 if disabled else lerpf(0.55 + 0.25 * battito, 1.0, luce)
	s.bg_color = Color(Stile.AMICO, 0.06 + 0.3 * forza)
	s.border_color = Color(Stile.AMICO, 0.25 + 0.75 * forza)
	s.shadow_color = Color(Stile.AMICO, 0.22 * forza)
	s.shadow_size = 26
	draw_style_box(s, Rect2(Vector2.ZERO, size))
	var bianco := Color(1, 1, 1, 0.4 if disabled else 1.0)
	Stile.scritta(self, Stile.voce(), testo, Vector2(c.x, c.y + dim * 0.2), dim, bianco)
	Stile.scritta(self, Stile.piccolo(), sotto, Vector2(c.x, c.y + dim * 0.2 + 38), 24, Color(bianco, bianco.a * 0.8))
