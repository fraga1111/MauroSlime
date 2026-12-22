extends Control
## INTERFACCIA IN GARA (tutta disegnata col codice in _draw):
##   in alto a sinistra   POSIZIONE, GIRO, tempo della gara, giro attuale e migliore
##   in alto a destra     STATO AUTO: solo la tua macchina vista dall'alto, contorno al neon verde -> rosso, % sana
##   in basso a sinistra  MINIMAPPA senza sfondo, inclinata (la tua è la freccia verde, amici rosa, bot arancio)
## Minimappa, contachilometri e stato auto sono in stile NEON: nero + luci al neon e ombre (funzioni _neon...).
##   in basso a destra    MEZZO CONTACHILOMETRI al neon (0-220 km/h) e serbatoio del NITRO
##   in mezzo             semaforo, messaggi (VIA!, ULTIMO GIRO...), CONTROMANO, classifica (TAB) e risultati
##   FRECCIA ROSA         sull'auto dell'amico in rete (_frecce_amici); i bot non ne hanno
## In gara non ci sono nomi (richiesta dell'utente): solo nella classifica (TAB e arrivo) c'è il nome dell'AUTO.
## La gara è scripts/gara/gara.gd; la telecamera scripts/camera_gara.gd.

const Gara := preload("res://scripts/gara/gara.gd")
const Config := preload("res://scripts/config.gd")

const GIALLO := Color(1.0, 0.82, 0.1)
const ROSSO := Color(0.9, 0.1, 0.08)
const SCURO := Color(0.03, 0.03, 0.05, 0.72)
const KMH_MAX := 220.0
const NEON_CIANO := Color(0.1, 0.95, 1.0)
const NEON_ROSA := Color(1.0, 0.18, 0.72)
const NEON_VIOLA := Color(0.72, 0.3, 1.0)
const NEON_VERDE := Color(0.2, 1.0, 0.45)
const NEON_GIALLO := Color(1.0, 0.92, 0.2)
const NEON_ARANCIO := Color(1.0, 0.55, 0.1)
const NEON_ROSSO := Color(1.0, 0.16, 0.12)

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
var _danno_prima := 0.0               # danni al fotogramma prima (per la scritta "-12%" a ogni botta)
var _botta_testo := ""
var _botta_t := 0.0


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
	_botta_t -= delta
	if gara != null and gara.get("mia") != null:
		var d: float = gara.get("mia").get("danno")
		if d < _danno_prima - 0.001:            # gara nuova: macchina aggiustata
			_danno_prima = d
		elif d > _danno_prima + 0.004:
			_botta_testo = "-%d%%" % maxi(int(round((d - _danno_prima) * 100.0)), 1)
			_botta_t = 1.6
			_danno_prima = d
	queue_redraw()


func _draw() -> void:
	if gara == null or gara.get("mia") == null:
		return
	var mia: Node = gara.get("mia")
	size = get_viewport_rect().size          # (sotto un CanvasLayer le ancore non sempre prendono tutto lo schermo)
	var w := size.x
	var h := size.y
	_frecce_amici(mia)
	_pannello_sinistra(mia)
	_danni(Vector2(w - 74, 74), mia)
	_danni_altri(Vector2(w - 74, 176), mia)
	var lato := clampf(h * 0.42, 220.0, 360.0)
	_minimappa(Rect2(16, h - 34 - lato, lato, lato), mia)
	_contachilometri(Vector2(w - 150, h - 44), mia)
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
		if j < k:
			righe.append(["DAVANTI", "+%.1f s" % sec, Color(1.0, 0.55, 0.45)])
		else:
			righe.append(["DIETRO", "-%.1f s" % sec, Color(0.55, 1.0, 0.6)])
	if righe.is_empty():
		return
	draw_rect(Rect2(16, 220, 300, 14 + 30 * righe.size()), SCURO)
	for j in righe.size():
		var r: Array = righe[j]
		var y := 246 + 30 * j
		draw_string(_font_n, Vector2(36, y), String(r[0]), HORIZONTAL_ALIGNMENT_LEFT, -1, 15, Color(1, 1, 1, 0.65))
		draw_string(_font_n, Vector2(146, y), String(r[1]), HORIZONTAL_ALIGNMENT_LEFT, -1, 22, r[2])


func _riga(p: Vector2, etichetta: String, valore: String) -> void:
	draw_string(_font_n, p, etichetta, HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color(1, 1, 1, 0.65))
	draw_string(_font_n, p + Vector2(110, 0), valore, HORIZONTAL_ALIGNMENT_LEFT, -1, 22, Color.WHITE)


# ---------------------------------------------------------------- stile NEON (minimappa, contachilometri, stato auto)
## Tutti e tre: fondo quasi nero, bordi a luce al neon (un alone largo e tenue + una riga sottile e chiara) e
## un'ombra spostata in basso a destra che li stacca dallo schermo (profondità).

## Riga al neon: alone largo, alone medio, anima chiara.
func _neon(pts: PackedVector2Array, col: Color, larga := 3.0) -> void:
	draw_polyline(pts, Color(col, 0.10), larga * 5.0, true)
	draw_polyline(pts, Color(col, 0.28), larga * 2.4, true)
	draw_polyline(pts, col, larga, true)
	draw_polyline(pts, col.lerp(Color.WHITE, 0.55), maxf(larga * 0.35, 1.0), true)


func _neon_arco(c: Vector2, r: float, da: float, a: float, col: Color, larga := 3.0) -> void:
	if a - da < 0.005:
		return
	var pts := PackedVector2Array()
	var n := maxi(int((a - da) * 40.0), 3)
	for i in n + 1:
		var t := lerpf(da, a, float(i) / n)
		pts.append(c + Vector2(cos(t), sin(t)) * r)
	_neon(pts, col, larga)


func _neon_punto(p: Vector2, r: float, col: Color) -> void:
	draw_circle(p, r * 2.6, Color(col, 0.12))
	draw_circle(p, r * 1.6, Color(col, 0.3))
	draw_circle(p, r, col)
	draw_circle(p, r * 0.45, col.lerp(Color.WHITE, 0.7))


## FRECCIA sull'auto di ogni amico in rete (peer != 0; i bot hanno peer 0 e niente freccia): sta sopra il tetto e si vede
## anche dietro i palazzi. Se l'auto è fuori dallo schermo la freccia va sul bordo e punta da quella parte (in basso =
## è dietro di te).
func _frecce_amici(mia: Node) -> void:
	var cam := camera as Camera3D
	if cam == null or not cam.is_inside_tree():
		return
	var centro := size / 2.0
	var campo := centro - Vector2.ONE * Config.FRECCIA_BORDO
	for c in gara.get("auto"):
		if not is_instance_valid(c) or c == mia or int(c.get("peer")) == 0:
			continue
		var tetto: Vector3 = (c as Node3D).get_global_transform_interpolated().origin
		tetto.y += float((c.get("dati") as Dictionary)["altezza"]) + Config.FRECCIA_ALTA
		var loc := cam.get_global_transform_interpolated().affine_inverse() * tetto      # (z negativa = davanti)
		var k := inverse_lerp(Config.FRECCIA_DISTANZA[0], Config.FRECCIA_DISTANZA[1], loc.length())
		var r := lerpf(Config.FRECCIA_GRANDE[0], Config.FRECCIA_GRANDE[1], clampf(k, 0.0, 1.0))
		var verso := Vector2(loc.x, loc.z)                    # dietro: destra/sinistra e in basso
		if loc.z < -0.1:
			var p := cam.unproject_position(tetto)
			verso = p - centro
			if absf(verso.x) <= campo.x and absf(verso.y) <= campo.y:
				var su := sin(Time.get_ticks_msec() * 0.005) * r * 0.14
				_freccia(p + Vector2(0, su), Vector2.DOWN, r)
				continue
		if verso.length() < 0.001:
			verso = Vector2.DOWN
		# dal centro verso l'amico, fino al bordo del campo
		var fino := minf(campo.x / maxf(absf(verso.x), 0.001), campo.y / maxf(absf(verso.y), 0.001))
		_freccia(centro + verso * fino, verso.normalized(), r)


## Punta di freccia al neon rosa con la punta in p.
func _freccia(p: Vector2, dir: Vector2, r: float) -> void:
	var lato := dir.orthogonal()
	var pts := PackedVector2Array([p, p - dir * r * 1.35 + lato * r * 0.85, p - dir * r * 0.95, p - dir * r * 1.35 - lato * r * 0.85])
	var ombra := PackedVector2Array()
	for q in pts:
		ombra.append(q + Vector2(3, 5))
	draw_colored_polygon(ombra, Color(0, 0, 0, 0.45))
	draw_circle(p - dir * r * 0.8, r * 1.3, Color(NEON_ROSA, 0.12))
	draw_colored_polygon(pts, NEON_ROSA)
	pts.append(pts[0])
	draw_polyline(pts, Color(0.05, 0.0, 0.03, 0.9), 5.0, true)
	draw_polyline(pts, NEON_ROSA.lerp(Color.WHITE, 0.65), 2.0, true)


## MINIMAPPA senza sfondo, inclinata come vista un po' di lato (in alto più stretta e schiacciata): la pista è un
## nastro nero spesso (si vede lo spessore sotto) con i bordi al neon. Tu = freccia al neon, gli altri = pallini.
func _minimappa(r: Rect2, mia: Node) -> void:
	var box := _mappa_box
	var lato := maxf(box.size.x, box.size.y)
	var f := func(p: Vector2) -> Vector2:
		var u := (p.x - box.get_center().x) / lato           # -0,5..0,5
		var v := (p.y - box.get_center().y) / lato
		var prosp := lerpf(0.78, 1.0, v + 0.5)                # in alto (nord) più stretta: profondità
		return r.get_center() + Vector2(u * prosp * r.size.x * 0.92, v * r.size.y * 0.8)
	var linea := PackedVector2Array()
	for p in _mappa_pts:
		linea.append(f.call(p))
	linea.append(linea[0])
	var giu := PackedVector2Array()                            # ombra e spessore del nastro
	for q in linea:
		giu.append(q + Vector2(5, 9))
	draw_polyline(giu, Color(0, 0, 0, 0.45), 14.0, true)
	for k in range(5, 0, -1):
		var sp := PackedVector2Array()
		for q in linea:
			sp.append(q + Vector2(0, k))
		draw_polyline(sp, Color(0.02, 0.02, 0.05), 10.0, true)
	draw_polyline(linea, Color(0.02, 0.02, 0.04), 10.0, true)
	_neon(linea, NEON_CIANO, 2.0)
	# traguardo: trattino bianco a scacchi
	var p0: Vector3 = pista.get("pos")[0]
	var sx: Vector3 = pista.call("sinistra", 0)
	var a: Vector2 = f.call(Vector2(p0.x + sx.x * 14, p0.z + sx.z * 14))
	var b: Vector2 = f.call(Vector2(p0.x - sx.x * 14, p0.z - sx.z * 14))
	draw_line(a, b, Color.WHITE, 4.0)
	draw_line(a.lerp(b, 0.25), a.lerp(b, 0.75), Color.BLACK, 4.0)
	for c in gara.get("auto"):
		if not is_instance_valid(c) or c == mia:
			continue
		var q: Vector3 = c.global_position
		var cp: Vector2 = f.call(Vector2(q.x, q.z))
		var persona := _persona(c)
		draw_circle(cp + Vector2(3, 5), 5.0, Color(0, 0, 0, 0.5))
		var col := _colore_pallino(c)
		_neon_punto(cp, 5.0 if persona else 4.0, col)
		# posizione in gara accanto al pallino
		var etichetta := str(int(c.get("posizione")))
		draw_string_outline(_font_n, cp + Vector2(9, 5), etichetta, HORIZONTAL_ALIGNMENT_LEFT, -1, 13, 4, Color.BLACK)
		draw_string(_font_n, cp + Vector2(9, 5), etichetta, HORIZONTAL_ALIGNMENT_LEFT, -1, 13, col.lerp(Color.WHITE, 0.5))
	var mq: Vector3 = mia.global_position
	var mp: Vector2 = f.call(Vector2(mq.x, mq.z))
	var y: float = mia.get("yaw")
	var dir := Vector2(-sin(y), -cos(y) * 0.72).normalized()
	var lato_f := Vector2(dir.y, -dir.x)
	var tri := PackedVector2Array([mp + dir * 12.0, mp - dir * 7.0 + lato_f * 7.5, mp - dir * 3.0, mp - dir * 7.0 - lato_f * 7.5])
	var ombra := PackedVector2Array()
	for q in tri:
		ombra.append(q + Vector2(4, 7))
	draw_colored_polygon(ombra, Color(0, 0, 0, 0.55))
	draw_circle(mp, 16.0, Color(NEON_VERDE, 0.13))
	draw_colored_polygon(tri, Color(0.02, 0.05, 0.03))
	var bordo := tri.duplicate()
	bordo.append(tri[0])
	_neon(bordo, NEON_VERDE, 2.0)


## CONTACHILOMETRI: mezzo disco nero con la scala, l'arco della velocità che si accende al neon (azzurro, viola
## verso il massimo), lancetta al neon; sotto il NITRO. Ombra spostata = staccato dallo schermo.
func _contachilometri(c: Vector2, mia: Node) -> void:
	var r := 112.0
	var kmh := absf(float(mia.get("v_avanti"))) * 3.6
	var k := clampf(kmh / KMH_MAX, 0.0, 1.03)
	var disco := func(centro: Vector2, raggio: float) -> PackedVector2Array:
		var pts := PackedVector2Array()
		for i in 41:
			var t := PI + PI * i / 40.0
			pts.append(centro + Vector2(cos(t), sin(t)) * raggio)
		return pts
	draw_colored_polygon(disco.call(c + Vector2(6, 9), r + 16.0), Color(0, 0, 0, 0.45))     # ombra
	draw_colored_polygon(disco.call(c, r + 16.0), Color(0.015, 0.015, 0.03, 0.93))
	draw_colored_polygon(disco.call(c + Vector2(0, -3), r - 20.0), Color(0.05, 0.05, 0.09, 0.9))   # centro rialzato
	draw_arc(c, r + 15.0, PI, TAU, 48, Color(1, 1, 1, 0.12), 2.0, true)
	draw_arc(c, r - 3, PI, TAU, 48, Color(NEON_CIANO, 0.12), 8.0, true)                      # binario spento
	draw_arc(c, r - 3, PI + PI * 180.0 / KMH_MAX, TAU, 12, Color(NEON_ROSA, 0.25), 8.0, true)
	var col := NEON_CIANO.lerp(NEON_VIOLA, clampf((k - 0.5) * 2.0, 0.0, 1.0))
	_neon_arco(c, r - 3, PI, PI + PI * minf(k, 1.0), col, 5.0)
	for v in range(0, int(KMH_MAX) + 1, 20):
		var a := PI + PI * v / KMH_MAX
		var d := Vector2(cos(a), sin(a))
		draw_line(c + d * (r - 16.0), c + d * (r - 9.0), Color(1, 1, 1, 0.7), 2.0, true)
		if v % 40 == 0:
			var t := str(v)
			var pt := c + d * (r - 30.0) + Vector2(-7.0 * t.length() / 2.0, 5)
			draw_string(_font_n, pt, t, HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color(1, 1, 1, 0.6))
	var dn := Vector2(cos(PI + PI * k), sin(PI + PI * k))
	draw_line(c + Vector2(3, 5), c + Vector2(3, 5) + dn * (r - 14.0), Color(0, 0, 0, 0.5), 5.0, true)
	_neon(PackedVector2Array([c, c + dn * (r - 14.0)]), NEON_ROSA, 3.0)
	draw_circle(c, 9.0, Color(0.03, 0.03, 0.05))
	draw_arc(c, 9.0, 0.0, TAU, 20, NEON_ROSA, 2.0, true)
	_testo_centro("%d" % int(kmh), c + Vector2(0, -30), 40, Color.WHITE, Color(0, 0, 0, 0.9))
	draw_string(_font_n, c + Vector2(-14, -12), "km/h", HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color(NEON_CIANO, 0.8))
	# nitro: barra al neon sotto
	var n: float = mia.get("nitro")
	var barra := Rect2(c.x - r, c.y + 10, r * 2.0, 9)
	draw_rect(Rect2(barra.position + Vector2(4, 6), barra.size), Color(0, 0, 0, 0.45))
	draw_rect(barra, Color(0.015, 0.015, 0.03, 0.93))
	var cn := NEON_CIANO if not bool(mia.get("nitro_on")) else NEON_GIALLO
	if n > 0.01:
		var x1 := barra.position.x + barra.size.x * n
		_neon(PackedVector2Array([Vector2(barra.position.x + 2, barra.get_center().y), Vector2(x1 - 2, barra.get_center().y)]), cn, 4.0)
	draw_string(_font_n, Vector2(barra.position.x, barra.position.y - 3), "NITRO", HORIZONTAL_ALIGNMENT_LEFT, -1, 11, Color(cn, 0.9))
	# scia: scritta sopra il contachilometri finché si è dietro a qualcuno
	var scia: float = mia.get("scia")
	if scia > 0.15:
		_testo_centro("SCIA", c + Vector2(0, -r - 26), 22, Color(NEON_CIANO, clampf(scia * 1.5, 0.0, 1.0)), Color(0, 0, 0, 0.8))


## STATO AUTO in alto a destra: solo la macchina vista dall'alto, nera con il contorno al neon del colore della
## salute (verde -> giallo -> rosso), ombra sotto; più è rotta più è ammaccata e piena di crepe accese. Sotto, piccola,
## la percentuale sana. Ogni botta: lampo e scritta coi punti persi.
func _danni(c: Vector2, mia: Node) -> void:
	var danno: float = mia.get("danno")
	var sana := 1.0 - danno
	var lampo := clampf(_botta_t - 1.0, 0.0, 0.6) / 0.6     # 1 subito dopo la botta, 0 dopo 0,6 s
	var col := _colore_danno(danno)
	if lampo > 0.0:
		col = col.lerp(Color.WHITE, lampo * 0.6)
	c += Vector2(sin(Time.get_ticks_msec() * 0.09), 0.0) * 3.0 * lampo
	var lw := 34.0
	var lh := 80.0
	var forma := func(scala: float, spost: Vector2) -> PackedVector2Array:
		var pts := PackedVector2Array()
		for i in 28:                                          # rettangolo arrotondato, ammaccato dai danni
			var a := TAU * i / 28.0
			var d := Vector2(cos(a), sin(a))
			var q := Vector2(signf(d.x) * pow(absf(d.x), 0.35) * lw / 2.0, signf(d.y) * pow(absf(d.y), 0.35) * lh / 2.0)
			var ammacca := 1.0 - danno * 0.16 * (0.5 + 0.5 * sin(i * 2.7 + 1.3))
			pts.append(c + spost + q * ammacca * scala)
		return pts
	draw_colored_polygon(forma.call(1.05, Vector2(6, 10)), Color(0, 0, 0, 0.5))      # ombra a terra
	for k in 4:                                               # ruote
		var px := -lw / 2.0 - 3.0 if k % 2 == 0 else lw / 2.0 - 3.0
		var py := -lh * 0.33 if k < 2 else lh * 0.18
		draw_rect(Rect2(c + Vector2(px, py), Vector2(6, 15)), Color(0.01, 0.01, 0.01))
		draw_rect(Rect2(c + Vector2(px, py), Vector2(6, 15)), Color(col, 0.35), false, 1.0)
	var corpo: PackedVector2Array = forma.call(1.0, Vector2.ZERO)
	draw_colored_polygon(corpo, Color(0.03, 0.03, 0.05))
	draw_colored_polygon(forma.call(0.62, Vector2(0, 1)), Color(0.07, 0.07, 0.11))   # tetto rialzato (profondità)
	draw_rect(Rect2(c + Vector2(-lw / 2.0 + 5, -lh * 0.24), Vector2(lw - 10, 11)), Color(col, 0.22))   # parabrezza
	draw_rect(Rect2(c + Vector2(-lw / 2.0 + 6, lh * 0.2), Vector2(lw - 12, 7)), Color(col, 0.16))      # lunotto
	draw_circle(c + Vector2(-lw * 0.3, -lh * 0.47), 2.5, Color(1, 1, 0.85))   # fari
	draw_circle(c + Vector2(lw * 0.3, -lh * 0.47), 2.5, Color(1, 1, 0.85))
	corpo.append(corpo[0])
	_neon(corpo, col, 2.5)
	# crepe accese: una in più ogni 15% di danni
	var crepe := [[Vector2(-0.4, -0.45), Vector2(0.1, -0.3), Vector2(0.3, -0.42)],
			[Vector2(0.45, 0.1), Vector2(0.05, 0.18), Vector2(0.2, 0.35)],
			[Vector2(-0.45, 0.3), Vector2(-0.1, 0.38), Vector2(-0.25, 0.47)],
			[Vector2(0.4, -0.15), Vector2(-0.05, -0.05), Vector2(-0.3, 0.05)],
			[Vector2(-0.3, -0.2), Vector2(0.0, 0.05), Vector2(0.35, -0.02)],
			[Vector2(0.1, 0.45), Vector2(-0.15, 0.25), Vector2(-0.42, 0.15)]]
	for k in mini(int(danno / 0.15), crepe.size()):
		var lin := PackedVector2Array()
		for p in crepe[k]:
			lin.append(c + Vector2(p.x * lw, p.y * lh))
		_neon(lin, NEON_ROSSO, 1.2)
	_testo_centro("%d%%" % int(round(sana * 100.0)), c + Vector2(0, lh / 2.0 + 30), 24, col, Color(0, 0, 0, 0.9))
	if _botta_t > 0.0:
		var a := clampf(_botta_t, 0.0, 1.0)
		_testo_centro(_botta_testo, c + Vector2(-lw - 36, -8 - 14 * (1.6 - _botta_t)), 30,
				Color(NEON_ROSSO, a), Color(0, 0, 0, a))



## Colore della salute: verde -> giallo -> rosso.
func _colore_danno(danno: float) -> Color:
	var col := NEON_VERDE.lerp(NEON_GIALLO, clampf(danno / 0.4, 0.0, 1.0))
	return col.lerp(NEON_ROSSO, clampf((danno - 0.4) / 0.4, 0.0, 1.0))


## Un amico (1 = GIOCATORE), non un bot.
func _persona(a: Node) -> bool:
	return int(a.get("peer")) != 0 or int(a.get("guida")) == 1


## Colore del pallino di un'altra macchina (minimappa e danni degli altri): rosa = amico.
func _colore_pallino(a: Node) -> Color:
	return NEON_ROSA if _persona(a) else Color(a.get("colore")).lerp(NEON_ARANCIO, 0.35)


## DANNI DEGLI ALTRI, in piccolo sotto STATO AUTO: una riga per macchina in ordine di gara, con la posizione, lo
## stesso pallino della minimappa e la percentuale SANA (come la nostra). Niente nomi. c = centro della prima riga.
func _danni_altri(c: Vector2, mia: Node) -> void:
	var altri: Array[Node] = []
	for a in gara.get("auto"):
		if is_instance_valid(a) and a != mia:
			altri.append(a)
	altri.sort_custom(func(x: Node, y: Node) -> bool: return int(x.get("posizione")) < int(y.get("posizione")))
	for k in altri.size():
		var danno: float = altri[k].get("danno")
		var y := c.y + k * 21.0
		var testi := [[str(int(altri[k].get("posizione"))), -34.0, HORIZONTAL_ALIGNMENT_RIGHT, 14.0, Color(1, 1, 1, 0.75)],
				["%d%%" % int(round((1.0 - danno) * 100.0)), -4.0, HORIZONTAL_ALIGNMENT_RIGHT, 42.0, _colore_danno(danno)]]
		for t in testi:
			var p := Vector2(c.x + float(t[1]), y + 5.0)
			draw_string_outline(_font_n, p, t[0], t[2], t[3], 15, 5, Color(0, 0, 0, 0.9))
			draw_string(_font_n, p, t[0], t[2], t[3], 15, t[4])
		_neon_punto(Vector2(c.x - 10.0, y), 3.5, _colore_pallino(altri[k]))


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
	var w := 760.0
	var h := 120.0 + righe.size() * 40.0 + (40.0 * record_battuti.size()) + (50.0 if finale else 0.0)
	var r := Rect2((size.x - w) / 2.0, (size.y - h) / 2.0, w, h)
	draw_rect(r, Color(0.02, 0.02, 0.04, 0.9))
	draw_rect(Rect2(r.position, Vector2(w, 8)), ROSSO)
	var titolo := "CLASSIFICA" if not finale else "ARRIVO"
	if not finale and String(gara.get("stato")) == "fine":
		titolo = "ARRIVO"
	draw_string(_font, r.position + Vector2(30, 62), titolo, HORIZONTAL_ALIGNMENT_LEFT, -1, 44, GIALLO)
	draw_string(_font_n, r.position + Vector2(440, 60), "TEMPO", HORIZONTAL_ALIGNMENT_LEFT, -1, 15, Color(1, 1, 1, 0.6))
	draw_string(_font_n, r.position + Vector2(620, 60), "GIRO MIGLIORE", HORIZONTAL_ALIGNMENT_LEFT, -1, 15, Color(1, 1, 1, 0.6))
	var y := r.position.y + 105
	for riga in righe:
		var io: bool = riga["io"]
		if io:
			draw_rect(Rect2(r.position.x + 12, y - 28, w - 24, 38), Color(1, 0.82, 0.1, 0.18))
		draw_string(_font, Vector2(r.position.x + 30, y), "%d" % int(riga["pos"]), HORIZONTAL_ALIGNMENT_LEFT, -1, 30, GIALLO if int(riga["pos"]) <= 3 else Color.WHITE)
		draw_rect(Rect2(r.position.x + 80, y - 22, 28, 26), riga["colore"])
		draw_string(_font_n, Vector2(r.position.x + 84, y - 3), str(riga["numero"]), HORIZONTAL_ALIGNMENT_LEFT, -1, 15, Color.BLACK if Color(riga["colore"]).get_luminance() > 0.5 else Color.WHITE)
		var nome := String(riga["nome"]) + ("  (BOT)" if bool(riga["bot"]) else "")
		draw_string(_font_n, Vector2(r.position.x + 124, y), nome, HORIZONTAL_ALIGNMENT_LEFT, 310, 22, Color.WHITE)
		draw_string(_font_n, Vector2(r.position.x + 440, y), String(riga["tempo"]), HORIZONTAL_ALIGNMENT_LEFT, 175, 20, Color.WHITE)
		draw_string(_font_n, Vector2(r.position.x + 620, y), String(riga["migliore"]), HORIZONTAL_ALIGNMENT_LEFT, -1, 20, Color(1, 1, 1, 0.8))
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
