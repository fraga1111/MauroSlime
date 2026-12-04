extends Control
## INTERFACCIA IN GARA (tutta disegnata col codice in _draw):
##   in alto a sinistra   POSIZIONE, GIRO, tempo della gara, giro attuale e migliore
##   in alto a destra     MINIMAPPA della pista con le macchine (la tua col bordo bianco)
##   in basso a destra    MEZZO CONTACHILOMETRI (0-220 km/h) e serbatoio del NITRO
##   in mezzo             semaforo, messaggi (VIA!, ULTIMO GIRO...), CONTROMANO, classifica (TAB) e risultati
## La gara è scripts/gara/gara.gd; la telecamera scripts/camera_gara.gd.

const Gara := preload("res://scripts/gara/gara.gd")

const GIALLO := Color(1.0, 0.82, 0.1)
const ROSSO := Color(0.9, 0.1, 0.08)
const SCURO := Color(0.03, 0.03, 0.05, 0.72)
const KMH_MAX := 220.0

var gara: Node = null
var pista: Node = null
var camera: Node = null
var classifica_aperta := false
var risultati := false
var record_battuti: Array = []
var pausa := ""                       # testo del riquadro di pausa ("" = niente)
var online := false
var ospito := false
var _messaggio := ""
var _msg_t := 0.0
var _font: Font
var _font_n: Font
var _mappa_pts := PackedVector2Array()
var _mappa_box := Rect2()
var _mappa_scala := 1.0
var _mappa_ang := 0.0


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var f := SystemFont.new()
	f.font_names = PackedStringArray(["Impact", "Arial Black", "Arial"])
	f.font_italic = true
	_font = f
	var g := SystemFont.new()
	g.font_names = PackedStringArray(["Arial", "Segoe UI"])
	g.font_weight = 700
	_font_n = g


func setup(g: Node, p: Node, cam: Node) -> void:
	gara = g
	pista = p
	camera = cam
	gara.connect("messaggio", mostra)
	var pts: PackedVector2Array = pista.call("punti_2d")
	_mappa_pts = pts
	var r := Rect2(pts[0], Vector2.ZERO)
	for q in pts:
		r = r.expand(q)
	_mappa_box = r


## Un amico ha creato una partita online (lo scrive main.gd): scritta lampeggiante in alto, E per entrare.
var invito := ""


func mostra(testo: String, durata := 2.0) -> void:
	_messaggio = testo
	_msg_t = durata


func _process(delta: float) -> void:
	_msg_t -= delta
	queue_redraw()


func _draw() -> void:
	if gara == null or gara.get("mia") == null:
		return
	var mia: Node = gara.get("mia")
	var w := size.x
	var h := size.y
	_pannello_sinistra(mia)
	_minimappa(Rect2(w - 290, 20, 270, 270), mia)
	_contachilometri(Vector2(w - 200, h - 40), mia)
	_semaforo(Vector2(w / 2.0, 90))
	if _msg_t > 0.0 and _messaggio != "":
		var a := clampf(_msg_t * 2.0, 0.0, 1.0)
		_testo_centro(_messaggio, Vector2(w / 2.0, h * 0.3), 64, Color(GIALLO, a), Color(0, 0, 0, a))
	if invito != "":
		var acceso := fmod(Time.get_ticks_msec() / 1000.0, 0.7) < 0.42
		draw_rect(Rect2(w / 2.0 - 350, 172, 700, 56), GIALLO if acceso else ROSSO)
		draw_rect(Rect2(w / 2.0 - 350, 172, 700, 56), Color.BLACK, false, 3.0)
		_testo_centro(invito, Vector2(w / 2.0, 211), 26, Color.BLACK if acceso else Color.WHITE, Color(0, 0, 0, 0))
	if float(mia.get("contromano")) > 1.2 and fmod(Time.get_ticks_msec() / 1000.0, 0.6) < 0.4:
		_testo_centro("CONTROMANO!", Vector2(w / 2.0, h * 0.42), 72, ROSSO, Color.BLACK)
	var cam_nome := "ESTERNA"
	if camera:
		cam_nome = String(camera.call("nome_modo", int(camera.get("modo"))))
	draw_string(_font_n, Vector2(20, h - 18), "W/S gas, freno   A/D sterzo   SPAZIO freno a mano   SHIFT nitro   C telecamera (%s)   R torna in pista   TAB classifica   ESC menu" % cam_nome,
			HORIZONTAL_ALIGNMENT_LEFT, -1, 15, Color(1, 1, 1, 0.75))
	if risultati:
		_tabella(true)
	elif classifica_aperta:
		_tabella(false)
	if pausa != "":
		_riquadro_pausa()


# ---------------------------------------------------------------- pezzi

func _pannello_sinistra(mia: Node) -> void:
	var n := (gara.get("auto") as Array).size()
	var pos: int = mia.get("posizione")
	draw_rect(Rect2(16, 16, 300, 196), SCURO)
	draw_rect(Rect2(16, 16, 8, 196), ROSSO)
	draw_string(_font, Vector2(36, 92), str(pos), HORIZONTAL_ALIGNMENT_LEFT, -1, 84, GIALLO)
	draw_string(_font, Vector2(36 + 50 * str(pos).length(), 92), "/%d" % n, HORIZONTAL_ALIGNMENT_LEFT, -1, 36, Color.WHITE)
	var giri: int = gara.get("giri")
	var giro := clampi(int(mia.get("giro")), 1, giri)
	draw_string(_font, Vector2(180, 54), "GIRO", HORIZONTAL_ALIGNMENT_LEFT, -1, 22, Color(1, 1, 1, 0.7))
	draw_string(_font, Vector2(180, 92), "%d/%d" % [giro, giri], HORIZONTAL_ALIGNMENT_LEFT, -1, 40, Color.WHITE)
	var t: float = gara.get("tempo")
	var stato := String(gara.get("stato"))
	if stato != "gara" and stato != "fine":
		t = 0.0
	if bool(mia.get("arrivata")):
		t = float(mia.get("tempo_arrivo"))
	var giro_ora: float = t - float(mia.get("inizio_giro")) if not bool(mia.get("arrivata")) else 0.0
	_riga(Vector2(36, 130), "TEMPO", Gara.tempo_testo(t))
	_riga(Vector2(36, 160), "GIRO", Gara.tempo_testo(maxf(giro_ora, 0.0)))
	_riga(Vector2(36, 190), "MIGLIORE", Gara.tempo_testo(float(gara.get("giro_migliore"))))
	_distacchi(mia)


## Sotto il pannello: quanti secondi hai su chi ti sta dietro e quanti ti mancano per prendere chi ti sta davanti
## (stima: metri di distacco / velocità).
func _distacchi(mia: Node) -> void:
	var cl: Array = gara.get("classifica")
	var k := cl.find(mia)
	if k < 0 or cl.size() < 2 or String(gara.get("stato")) != "gara" or bool(mia.get("arrivata")):
		return
	var righe := []
	for j in [k - 1, k + 1]:
		if j < 0 or j >= cl.size() or not is_instance_valid(cl[j]):
			continue
		var o: Node = cl[j]
		if bool(o.get("arrivata")):
			continue
		var v := maxf((absf(float(mia.get("v_avanti"))) + absf(float(o.get("v_avanti")))) / 2.0, 8.0)
		var sec := absf(float(o.get("progresso")) - float(mia.get("progresso"))) / v
		var nome := String(o.get("nome")).left(11)
		if j < k:
			righe.append(["DAVANTI", nome, "+%.1f s" % sec, Color(1.0, 0.55, 0.45)])
		else:
			righe.append(["DIETRO", nome, "-%.1f s" % sec, Color(0.55, 1.0, 0.6)])
	if righe.is_empty():
		return
	draw_rect(Rect2(16, 220, 300, 14 + 30 * righe.size()), SCURO)
	for j in righe.size():
		var r: Array = righe[j]
		var y := 246 + 30 * j
		draw_string(_font_n, Vector2(36, y), String(r[0]), HORIZONTAL_ALIGNMENT_LEFT, -1, 15, Color(1, 1, 1, 0.65))
		draw_string(_font_n, Vector2(116, y), String(r[1]), HORIZONTAL_ALIGNMENT_LEFT, -1, 18, Color.WHITE)
		draw_string(_font_n, Vector2(236, y), String(r[2]), HORIZONTAL_ALIGNMENT_LEFT, -1, 19, r[3])


func _riga(p: Vector2, etichetta: String, valore: String) -> void:
	draw_string(_font_n, p, etichetta, HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color(1, 1, 1, 0.65))
	draw_string(_font_n, p + Vector2(110, 0), valore, HORIZONTAL_ALIGNMENT_LEFT, -1, 22, Color.WHITE)


func _minimappa(r: Rect2, mia: Node) -> void:
	draw_rect(r, SCURO)
	var box := _mappa_box
	var s := minf((r.size.x - 30) / box.size.x, (r.size.y - 30) / box.size.y)
	var off := r.position + (r.size - box.size * s) / 2.0
	var f := func(p: Vector2) -> Vector2: return off + (p - box.position) * s
	var linea := PackedVector2Array()
	for p in _mappa_pts:
		linea.append(f.call(p))
	linea.append(linea[0])
	draw_polyline(linea, Color(0, 0, 0, 0.8), 9.0, true)
	draw_polyline(linea, Color(0.85, 0.85, 0.85), 5.0, true)
	# linea del traguardo
	var p0: Vector3 = pista.get("pos")[0]
	var sx: Vector3 = pista.call("sinistra", 0)
	var a: Vector2 = f.call(Vector2(p0.x + sx.x * 10, p0.z + sx.z * 10))
	var b: Vector2 = f.call(Vector2(p0.x - sx.x * 10, p0.z - sx.z * 10))
	draw_line(a, b, Color.WHITE, 3.0)
	draw_line(a.lerp(b, 0.25), a.lerp(b, 0.75), Color.BLACK, 3.0)
	for c in gara.get("auto"):
		if not is_instance_valid(c) or c == mia:
			continue
		var q: Vector3 = c.global_position
		var cp: Vector2 = f.call(Vector2(q.x, q.z))
		draw_circle(cp, 6.0, Color.BLACK)
		draw_circle(cp, 4.5, c.get("colore"))
	var mq: Vector3 = mia.global_position
	var mp: Vector2 = f.call(Vector2(mq.x, mq.z))
	var y: float = mia.get("yaw")
	var dir := Vector2(-sin(y), -cos(y))
	var lato := Vector2(dir.y, -dir.x)
	var tri := PackedVector2Array([mp + dir * 11.0, mp - dir * 7.0 + lato * 7.0, mp - dir * 7.0 - lato * 7.0])
	draw_colored_polygon(tri, Color.WHITE)
	var tri2 := PackedVector2Array([mp + dir * 7.0, mp - dir * 4.0 + lato * 4.0, mp - dir * 4.0 - lato * 4.0])
	draw_colored_polygon(tri2, mia.get("colore"))


func _contachilometri(c: Vector2, mia: Node) -> void:
	var r := 165.0
	var kmh := absf(float(mia.get("v_avanti"))) * 3.6
	# mezzo disco scuro
	draw_circle(c, r + 14.0, Color(0, 0, 0, 0))
	var fondo := PackedVector2Array()
	for i in 41:
		var a := PI + PI * i / 40.0
		fondo.append(c + Vector2(cos(a), sin(a)) * (r + 14.0))
	draw_colored_polygon(fondo, SCURO)
	draw_arc(c, r, PI, TAU, 64, Color(1, 1, 1, 0.5), 3.0, true)
	draw_arc(c, r - 6, PI + PI * 180.0 / KMH_MAX, TAU, 24, ROSSO, 10.0, true)
	for v in range(0, int(KMH_MAX) + 1, 10):
		var a := PI + PI * v / KMH_MAX
		var d := Vector2(cos(a), sin(a))
		var lungo := v % 20 == 0
		draw_line(c + d * (r - (18.0 if lungo else 9.0)), c + d * r, Color.WHITE, 3.0 if lungo else 1.5, true)
		if lungo:
			var t := str(v)
			var pt := c + d * (r - 38.0) + Vector2(-8.0 * t.length() / 2.0 - 2, 7)
			draw_string(_font_n, pt, t, HORIZONTAL_ALIGNMENT_LEFT, -1, 15, Color(1, 1, 1, 0.85))
	var an := PI + PI * clampf(kmh / KMH_MAX, 0.0, 1.03)
	var dn := Vector2(cos(an), sin(an))
	draw_line(c, c + dn * (r - 12.0), ROSSO, 5.0, true)
	draw_circle(c, 12.0, Color(0.15, 0.15, 0.15))
	draw_circle(c, 6.0, ROSSO)
	_testo_centro("%d" % int(kmh), c + Vector2(0, -44), 54, Color.WHITE, Color.BLACK)
	draw_string(_font_n, c + Vector2(-18, -18), "km/h", HORIZONTAL_ALIGNMENT_LEFT, -1, 15, Color(1, 1, 1, 0.7))
	# nitro
	var n: float = mia.get("nitro")
	var barra := Rect2(c.x - r, c.y + 8, r * 2.0, 14)
	draw_rect(barra, Color(0, 0, 0, 0.7))
	var col := Color(0.2, 0.8, 1.0) if not bool(mia.get("nitro_on")) else Color(1.0, 0.95, 0.4)
	draw_rect(Rect2(barra.position, Vector2(barra.size.x * n, barra.size.y)), col)
	draw_string(_font_n, Vector2(barra.position.x, barra.position.y - 4), "NITRO", HORIZONTAL_ALIGNMENT_LEFT, -1, 13, col)
	# scia: scritta sopra il contachilometri finché si è dietro a qualcuno
	var scia: float = mia.get("scia")
	if scia > 0.15:
		_testo_centro("SCIA", c + Vector2(0, -r - 30), 26, Color(0.45, 0.9, 1.0, clampf(scia * 1.5, 0.0, 1.0)), Color(0, 0, 0, 0.8))
	# danni: barra rossa a sinistra del contachilometri
	var danno: float = mia.get("danno")
	if danno > 0.0:
		var bd := Rect2(c.x - r - 160, c.y - 6, 130, 12)
		draw_rect(bd, Color(0, 0, 0, 0.7))
		draw_rect(Rect2(bd.position, Vector2(bd.size.x * danno, bd.size.y)), Color(1.0, 0.3 - 0.2 * danno, 0.1))
		draw_string(_font_n, Vector2(bd.position.x, bd.position.y - 4), "DANNI %d%%" % int(round(danno * 100.0)),
				HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color(1.0, 0.55, 0.4))


func _semaforo(c: Vector2) -> void:
	var stato := String(gara.get("stato"))
	var luci: int = gara.get("luci")
	var verde: float = gara.get("verde")
	if stato != "semaforo" and verde <= 0.0:
		return
	draw_rect(Rect2(c.x - 175, c.y - 40, 350, 80), Color(0.05, 0.05, 0.05, 0.9))
	for k in 5:
		var p := c + Vector2((k - 2) * 66.0, 0)
		var col := Color(0.25, 0.03, 0.03)
		if verde > 0.0:
			col = Color(0.15, 1.0, 0.3)
		elif k < luci:
			col = Color(1.0, 0.08, 0.05)
		draw_circle(p, 27.0, Color.BLACK)
		draw_circle(p, 24.0, col)


func _tabella(finale: bool) -> void:
	var righe: Array = gara.call("righe")
	var w := 720.0
	var h := 120.0 + righe.size() * 40.0 + (40.0 * record_battuti.size()) + (50.0 if finale else 0.0)
	var r := Rect2((size.x - w) / 2.0, (size.y - h) / 2.0, w, h)
	draw_rect(r, Color(0.02, 0.02, 0.04, 0.9))
	draw_rect(Rect2(r.position, Vector2(w, 8)), ROSSO)
	var titolo := "CLASSIFICA" if not finale else "ARRIVO"
	if not finale and String(gara.get("stato")) == "fine":
		titolo = "ARRIVO"
	draw_string(_font, r.position + Vector2(30, 62), titolo, HORIZONTAL_ALIGNMENT_LEFT, -1, 44, GIALLO)
	draw_string(_font_n, r.position + Vector2(400, 60), "TEMPO", HORIZONTAL_ALIGNMENT_LEFT, -1, 15, Color(1, 1, 1, 0.6))
	draw_string(_font_n, r.position + Vector2(580, 60), "GIRO MIGLIORE", HORIZONTAL_ALIGNMENT_LEFT, -1, 15, Color(1, 1, 1, 0.6))
	var y := r.position.y + 105
	for riga in righe:
		var io: bool = riga["io"]
		if io:
			draw_rect(Rect2(r.position.x + 12, y - 28, w - 24, 38), Color(1, 0.82, 0.1, 0.18))
		draw_string(_font, Vector2(r.position.x + 30, y), "%d" % int(riga["pos"]), HORIZONTAL_ALIGNMENT_LEFT, -1, 30, GIALLO if int(riga["pos"]) <= 3 else Color.WHITE)
		draw_rect(Rect2(r.position.x + 80, y - 22, 28, 26), riga["colore"])
		draw_string(_font_n, Vector2(r.position.x + 84, y - 3), str(riga["numero"]), HORIZONTAL_ALIGNMENT_LEFT, -1, 15, Color.BLACK if Color(riga["colore"]).get_luminance() > 0.5 else Color.WHITE)
		var nome := String(riga["nome"]) + ("  (BOT)" if bool(riga["bot"]) else "")
		draw_string(_font_n, Vector2(r.position.x + 124, y), nome, HORIZONTAL_ALIGNMENT_LEFT, 270, 22, Color.WHITE)
		draw_string(_font_n, Vector2(r.position.x + 400, y), String(riga["tempo"]), HORIZONTAL_ALIGNMENT_LEFT, 175, 20, Color.WHITE)
		draw_string(_font_n, Vector2(r.position.x + 580, y), String(riga["migliore"]), HORIZONTAL_ALIGNMENT_LEFT, -1, 20, Color(1, 1, 1, 0.8))
		y += 40
	for t in record_battuti:
		_testo_centro(String(t), Vector2(size.x / 2.0, y + 4), 30, GIALLO, Color.BLACK)
		y += 40
	if finale:
		var aiuto := "INVIO  rigioca      ESC  menu"
		if online:
			aiuto = "INVIO  torna nella stanza      ESC  esci" if ospito else "aspetta chi ospita...      ESC  esci"
		_testo_centro(aiuto, Vector2(size.x / 2.0, y + 18), 24, Color.WHITE, Color.BLACK)


func _riquadro_pausa() -> void:
	var r := Rect2((size.x - 560) / 2.0, size.y * 0.3, 560, 190)
	draw_rect(r, Color(0.02, 0.02, 0.04, 0.92))
	draw_rect(Rect2(r.position, Vector2(r.size.x, 8)), ROSSO)
	var righe := pausa.split("\n")
	_testo_centro(righe[0], Vector2(size.x / 2.0, r.position.y + 70), 48, GIALLO, Color.BLACK)
	for i in range(1, righe.size()):
		_testo_centro(righe[i], Vector2(size.x / 2.0, r.position.y + 90 + i * 36), 22, Color.WHITE, Color.BLACK)


func _testo_centro(t: String, c: Vector2, dim: int, col: Color, bordo: Color) -> void:
	var f := _font
	var larg := f.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, dim).x
	var p := Vector2(c.x - larg / 2.0, c.y)
	draw_string_outline(f, p, t, HORIZONTAL_ALIGNMENT_LEFT, -1, dim, maxi(dim / 8, 3), bordo)
	draw_string(f, p, t, HORIZONTAL_ALIGNMENT_LEFT, -1, dim, col)
