extends Node3D
## LA PISTA: legge pista/percorso.json (lo fa tools/pista_percorso.py) e costruisce nel gioco
##   - le TRANSENNE New Jersey bianche e rosse ai due lati (grafica unica + una collisione sola); nei vicoli
##     di Bari vecchia fanno da bordo i muri delle case: lì solo la collisione, davanti alla facciata;
##   - la LINEA DI PARTENZA a scacchi, le caselle della griglia e il PORTALE col semaforo (5 luci);
##   - i TIFOSI (scripts/pista/tifosi.gd).
## Serve anche a tutti gli altri: dov'è un punto della pista, quanto è larga, quanto curva (bot), a che punto
## del giro è una macchina (gara). Coordinate del gioco: x = est, z = -nord (come Mauro of Duty), y = su.

const Config := preload("res://scripts/config.gd")
const Tifosi := preload("res://scripts/pista/tifosi.gd")
const ArredoGara := preload("res://scripts/pista/arredo_gara.gd")

const FILE := "res://pista/percorso.json"
const NJ_ALTA := 0.81            # transenna New Jersey: alta 81 cm, base 61 cm, cima 15 cm
const NJ_BASE := 0.61
const NJ_CIMA := 0.15
const MURO_ALTO := 1.5           # la collisione delle transenne è più alta (non si salta oltre)
const PORTALE_ALTO := 6.2

var n := 0
var passo := 2.0
var lunghezza := 0.0
var pos := PackedVector3Array()          # centro della pista (con l'altezza del suolo)
var tang := PackedVector3Array()         # direzione di gara (orizzontale, lunga 1)
var sx := PackedFloat32Array()           # metri dal centro alla transenna di sinistra
var dx := PackedFloat32Array()           # ... e di destra
var muri := PackedByteArray()            # 1 = a sinistra fa da bordo il muro di una casa (vicoli), 2 = a destra
var curv := PackedFloat32Array()         # curvatura (1/raggio, metri): per i bot
var passaggi: Array = []                 # nomi dei posti (per la minimappa e i messaggi)
var _tifosi_json: Array = []
var _luci: Array[StandardMaterial3D] = []
var _spenta: StandardMaterial3D
var _rossa: StandardMaterial3D
var _verde: StandardMaterial3D


func leggi() -> void:
	var f := FileAccess.open(FILE, FileAccess.READ)
	var d: Dictionary = JSON.parse_string(f.get_as_text())
	passo = float(d["passo"])
	var punti: Array = d["punti"]
	n = punti.size()
	lunghezza = n * passo
	pos.resize(n)
	sx.resize(n)
	dx.resize(n)
	muri.resize(n)
	for i in n:
		var q: Array = punti[i]
		pos[i] = Vector3(float(q[0]), 0.0, -float(q[1]))
		sx[i] = float(q[2])
		dx[i] = float(q[3])
		muri[i] = int(q[4]) if q.size() > 4 else 0
	tang.resize(n)
	for i in n:
		var t := pos[(i + 2) % n] - pos[(i - 2 + n) % n]
		t.y = 0.0
		tang[i] = t.normalized()
	curv.resize(n)
	for i in n:
		var a := tang[(i - 3 + n) % n]
		var b := tang[(i + 3) % n]
		curv[i] = absf(a.signed_angle_to(b, Vector3.UP)) / (6.0 * passo)
	_tifosi_json = d.get("tifosi", [])
	passaggi = d.get("passaggi", [])


## Da chiamare quando le collisioni della mappa ci sono già (dopo un paio di fotogrammi di fisica):
## trova l'altezza del suolo e costruisce transenne, partenza, portale e tifosi.
func costruisci() -> void:
	var spazio := get_world_3d().direct_space_state
	var ultima := 0.0
	for i in n:
		var h := _terra(spazio, pos[i], ultima)
		pos[i].y = h
		ultima = h
	_transenne(spazio)
	_partenza(spazio)
	ArredoGara.costruisci(self, spazio)
	Tifosi.costruisci(self, spazio, _tifosi_json)


static func _terra(spazio: PhysicsDirectSpaceState3D, p: Vector3, se_manca: float) -> float:
	var q := PhysicsRayQueryParameters3D.create(Vector3(p.x, 80.0, p.z), Vector3(p.x, -40.0, p.z), Config.LAYER_SUOLO)
	var r := spazio.intersect_ray(q)
	return float(r["position"].y) if r else se_manca


# ---------------------------------------------------------------- domande sulla pista

func sinistra(i: int) -> Vector3:
	var t := tang[i]
	return Vector3(t.z, 0.0, -t.x)


func altezza(i: int) -> float:
	return pos[posmod(i, n)].y


## Il punto della pista più vicino a p, cercato intorno a da (Config.PROGRESSO_FINESTRA punti avanti e indietro).
func vicino(p: Vector3, da: int, finestra := Config.PROGRESSO_FINESTRA) -> int:
	var best := da
	var bd := INF
	for k in range(-finestra, finestra + 1):
		var i := posmod(da + k, n)
		var d := Vector2(pos[i].x - p.x, pos[i].z - p.z).length_squared()
		if d < bd:
			bd = d
			best = i
	return best


## Il punto più vicino in tutta la pista (quando non si sa dove si è).
func vicino_ovunque(p: Vector3) -> int:
	return vicino(p, 0, n / 2 + 1)


## Metri dalla linea del traguardo (0..lunghezza) di p, che è vicino al punto i.
func metri(p: Vector3, i: int) -> float:
	var d := p - pos[i]
	d.y = 0.0
	return fposmod(i * passo + d.dot(tang[i]), lunghezza)


## Posizione sulla pista nel punto i, spostata di lato (+ = a sinistra), girata nel senso di gara.
func trasformazione(i: int, laterale := 0.0) -> Transform3D:
	i = posmod(i, n)
	var t := tang[i]
	var o := pos[i] + sinistra(i) * laterale
	var b := Basis(Vector3.UP, atan2(-t.x, -t.z))
	return Transform3D(b, o + Vector3.UP * 0.3)


## Casella k della griglia di partenza (0 = pole position): due colonne sfalsate dietro la linea.
func griglia(k: int) -> Transform3D:
	var fila := k / 2
	var colonna := k % 2
	var dietro := Config.GRIGLIA_DALLA_LINEA + fila * Config.GRIGLIA_FILA + colonna * Config.GRIGLIA_SFALSA
	var i := posmod(-int(round(dietro / passo)), n)
	var lat := minf(sx[i], dx[i]) * 0.42
	return trasformazione(i, lat if colonna == 0 else -lat)


## Luci del semaforo sul portale: quante rosse accese (0..5); verdi = tutte verdi (VIA!).
func semaforo(rosse: int, verdi := false) -> void:
	for k in _luci.size():
		var m := _luci[k]
		if verdi:
			m.albedo_color = _verde.albedo_color
			m.emission = _verde.emission
			m.emission_energy_multiplier = 4.0
		elif k < rosse:
			m.albedo_color = _rossa.albedo_color
			m.emission = _rossa.emission
			m.emission_energy_multiplier = 5.0
		else:
			m.albedo_color = _spenta.albedo_color
			m.emission = _spenta.emission
			m.emission_energy_multiplier = 0.2


## Punti della pista visti dall'alto (x, -z = nord) per la minimappa.
func punti_2d() -> PackedVector2Array:
	var out := PackedVector2Array()
	for i in range(0, n, 3):
		out.append(Vector2(pos[i].x, pos[i].z))
	return out


# ---------------------------------------------------------------- transenne

const NJ_SHADER := """
shader_type spatial;
render_mode cull_disabled;
varying vec3 col;
void vertex() {
	col = INSTANCE_CUSTOM.rgb;
}
void fragment() {
	ALBEDO = col;
	ROUGHNESS = 0.55;
	SPECULAR = 0.35;
}
"""


func _transenne(spazio: PhysicsDirectSpaceState3D) -> void:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = _mesh_nj()
	mm.instance_count = n * 2
	var facce := PackedVector3Array()
	var k := 0
	for lato in [1.0, -1.0]:
		var linea := PackedVector3Array()
		linea.resize(n)
		var ultima := pos[0].y
		for i in n:
			var w: float = sx[i] if lato > 0.0 else dx[i]
			var p: Vector3 = pos[i] + sinistra(i) * (w * lato)
			p.y = _terra(spazio, p, pos[i].y)
			if absf(p.y - pos[i].y) > 1.2:       # gradino strano (muretto, buco): resta all'altezza della pista
				p.y = pos[i].y
			linea[i] = p
			ultima = p.y
		var bit := 1 if lato > 0.0 else 2
		for i in n:
			var a := linea[i]
			var b := linea[(i + 1) % n]
			var lungo := a.distance_to(b)
			var muro := (muri[i] & bit) != 0 and (muri[(i + 1) % n] & bit) != 0
			if lungo < 0.05 or muro:
				if muro and lungo >= 0.05:                # muro di casa: solo la collisione
					facce.append_array(_faccia(a, b))
				mm.set_instance_transform(k, Transform3D(Basis().scaled(Vector3.ZERO), a))
				mm.set_instance_custom_data(k, Color(1, 1, 1))
				k += 1
				continue
			var avanti := (b - a) / lungo
			var fuori: Vector3 = sinistra(i) * lato                           # verso l'esterno della pista
			var su := avanti.cross(fuori).normalized() * (-1.0 if lato > 0.0 else 1.0)
			if su.y < 0.0:
				su = -su
			var x := su.cross(avanti).normalized()
			var base := Basis(x, su, avanti).scaled(Vector3(1.0, 1.0, (lungo + 0.04) / 2.0))
			var centro: Vector3 = (a + b) / 2.0 + fuori * (NJ_BASE / 2.0)
			mm.set_instance_transform(k, Transform3D(base, centro))
			var rossa := i % 2 == 0
			mm.set_instance_custom_data(k, Color(0.82, 0.06, 0.05) if rossa else Color(0.93, 0.93, 0.9))
			k += 1
			facce.append_array(_faccia(a, b))      # collisione: un muro verticale sulla faccia verso la pista
	var mi := MultiMeshInstance3D.new()
	mi.name = "Transenne"
	mi.multimesh = mm
	var sh := Shader.new()
	sh.code = NJ_SHADER
	var mat := ShaderMaterial.new()
	mat.shader = sh
	mi.material_override = mat
	add_child(mi)

	var corpo := StaticBody3D.new()
	corpo.name = "TransenneCollisione"
	corpo.collision_layer = Config.LAYER_TRANSENNE
	corpo.collision_mask = 0
	var forma := ConcavePolygonShape3D.new()
	forma.backface_collision = true
	forma.set_faces(facce)
	var cs := CollisionShape3D.new()
	cs.shape = forma
	corpo.add_child(cs)
	add_child(corpo)


## Collisione di un pezzo di bordo: un muro verticale da a a b (da 0,6 m sotto il suolo a MURO_ALTO).
static func _faccia(a: Vector3, b: Vector3) -> PackedVector3Array:
	var a0 := a + Vector3.DOWN * 0.6
	var b0 := b + Vector3.DOWN * 0.6
	var a1 := a + Vector3.UP * MURO_ALTO
	var b1 := b + Vector3.UP * MURO_ALTO
	return PackedVector3Array([a0, b0, b1, a0, b1, a1])


## Una transenna New Jersey lunga 2 m (z da -1 a 1), base a y = 0, centrata in x.
func _mesh_nj() -> ArrayMesh:
	var hb := NJ_BASE / 2.0
	var hc := NJ_CIMA / 2.0
	# profilo (x, y): base dritta, piede inclinato, fianco quasi dritto, cima
	var prof := [Vector2(-hb, 0.0), Vector2(-hb, 0.075), Vector2(-hb + 0.13, 0.33), Vector2(-hc, NJ_ALTA),
			Vector2(hc, NJ_ALTA), Vector2(hb - 0.13, 0.33), Vector2(hb, 0.075), Vector2(hb, 0.0)]
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in prof.size() - 1:
		var a: Vector2 = prof[i]
		var b: Vector2 = prof[i + 1]
		var d := b - a
		var nrm := Vector3(-d.y, d.x, 0.0).normalized()
		if nrm.dot(Vector3(a.x + b.x, a.y + b.y - NJ_ALTA * 0.5, 0.0)) < 0.0:
			nrm = -nrm
		var v := [Vector3(a.x, a.y, -1.0), Vector3(b.x, b.y, -1.0), Vector3(b.x, b.y, 1.0), Vector3(a.x, a.y, 1.0)]
		for q in [0, 2, 1, 0, 3, 2]:
			st.set_normal(nrm)
			st.add_vertex(v[q])
	# tappi alle due estremità
	var tri := Geometry2D.triangulate_polygon(PackedVector2Array(prof))
	for z in [-1.0, 1.0]:
		for t in tri.size() / 3:
			var ids := [tri[t * 3], tri[t * 3 + 1], tri[t * 3 + 2]]
			if z > 0.0:
				ids.reverse()
			for id in ids:
				var p: Vector2 = prof[id]
				st.set_normal(Vector3(0, 0, z))
				st.add_vertex(Vector3(p.x, p.y, z))
	return st.commit()


# ---------------------------------------------------------------- partenza

func _scacchi(colonne: int, righe: int, px := 32) -> ImageTexture:
	var img := Image.create(colonne * px, righe * px, false, Image.FORMAT_RGBA8)
	for y in righe * px:
		for x in colonne * px:
			var nero := ((x / px) + (y / px)) % 2 == 0
			img.set_pixel(x, y, Color(0.05, 0.05, 0.05) if nero else Color(0.97, 0.97, 0.97))
	return ImageTexture.create_from_image(img)


func _decalco(tex: Texture2D, centro: Vector3, yaw: float, largo: float, lungo: float, modula := Color.WHITE) -> void:
	var dc := Decal.new()
	dc.texture_albedo = tex
	dc.size = Vector3(largo, 3.0, lungo)
	dc.modulate = modula
	dc.position = centro
	dc.rotation.y = yaw
	dc.cull_mask = 1
	add_child(dc)


func _partenza(spazio: PhysicsDirectSpaceState3D) -> void:
	var t0 := tang[0]
	var yaw := atan2(-t0.x, -t0.z)
	var larga := sx[0] + dx[0]
	var centro := pos[0] + sinistra(0) * ((sx[0] - dx[0]) / 2.0)
	# linea a scacchi (due file di quadretti), dipinta sul suolo
	var colonne := int(round(larga / 0.8))
	_decalco(_scacchi(colonne, 2), centro, yaw, larga, 1.6)
	# caselle della griglia: una "L" bianca davanti a ogni macchina
	var bianca := Image.create(8, 8, false, Image.FORMAT_RGBA8)
	bianca.fill(Color(1, 1, 1, 0.9))
	var tb := ImageTexture.create_from_image(bianca)
	for k in Config.POSTI:
		var g := griglia(k)
		var gy := g.basis.get_euler().y
		var davanti := -g.basis.z
		_decalco(tb, g.origin + davanti * 2.6, gy, 2.2, 0.18)
		_decalco(tb, g.origin + davanti * 2.0 + g.basis.x * 1.1, gy, 0.18, 1.2)
		var num := Label3D.new()
		num.text = str(k + 1)
		num.font_size = 160
		num.pixel_size = 0.006
		num.modulate = Color(1, 1, 1, 0.8)
		num.outline_size = 0
		num.position = g.origin + davanti * 3.6 + Vector3.UP * 0.02 - Vector3.UP * 0.28
		num.rotation = Vector3(-PI / 2, gy, 0)
		add_child(num)

	# PORTALE: due piloni fuori dalle transenne, una trave in alto con lo striscione e il semaforo
	var grigio := _mat(Color(0.18, 0.18, 0.2), 0.5, 0.3)
	var rosso := _mat(Color(0.75, 0.05, 0.05), 0.5)
	var pa := pos[0] + sinistra(0) * (sx[0] + 1.2)
	var pb := pos[0] - sinistra(0) * (dx[0] + 1.2)
	pa.y = _terra(spazio, pa, pos[0].y)
	pb.y = _terra(spazio, pb, pos[0].y)
	var cima := maxf(pa.y, pb.y) + PORTALE_ALTO
	for p in [pa, pb]:
		var alto: float = cima - p.y + 0.6
		_box(Vector3(0.7, alto, 0.7), p + Vector3.UP * alto / 2.0, yaw, grigio)
		_box(Vector3(0.75, 0.12, 0.75), p + Vector3.UP * 2.5, yaw, rosso)
	var mezzo := (pa + pb) / 2.0
	mezzo.y = cima
	var lunga := pa.distance_to(pb) + 0.7
	_box(Vector3(lunga, 0.5, 0.6), mezzo + Vector3.UP * 0.3, yaw, grigio)
	# striscione a scacchi con la scritta, sotto la trave
	var tela := StandardMaterial3D.new()
	tela.albedo_texture = _scacchi(int(lunga / 0.5), 3, 16)
	tela.roughness = 0.9
	_box(Vector3(lunga - 0.8, 1.5, 0.08), mezzo + Vector3.DOWN * 0.75, yaw, tela)
	for lato in [1.0, -1.0]:
		var scritta := Label3D.new()
		scritta.text = "MAURO CARS"
		scritta.font_size = 220
		scritta.pixel_size = 0.0075
		scritta.outline_size = 40
		scritta.modulate = Color(1.0, 0.82, 0.1)
		scritta.outline_modulate = Color(0.08, 0.02, 0.02)
		scritta.double_sided = false        # se no da davanti si vede anche quella dell'altro lato, al contrario
		scritta.position = mezzo + Vector3.DOWN * 0.75 - t0 * (0.06 * lato)     # davanti allo striscione, girata verso fuori
		scritta.rotation.y = yaw + (PI if lato < 0.0 else 0.0)
		add_child(scritta)
	# semaforo: 5 luci sulla trave, verso la griglia (dietro la linea)
	_spenta = _luce(Color(0.12, 0.02, 0.02), 0.2)
	_rossa = _luce(Color(1.0, 0.05, 0.03), 5.0)
	_verde = _luce(Color(0.1, 1.0, 0.2), 4.0)
	var lato_x := sinistra(0)
	for k in 5:
		var m := _luce(Color(0.12, 0.02, 0.02), 0.2)
		_luci.append(m)
		var c := mezzo + Vector3.UP * 0.3 + t0 * 0.32 + lato_x * ((k - 2) * 0.75)
		for dz in [0.0]:
			var mi := MeshInstance3D.new()
			var sm := SphereMesh.new()
			sm.radius = 0.24
			sm.height = 0.48
			mi.mesh = sm
			mi.material_override = m
			mi.position = c - t0 * (0.62 + dz)
			add_child(mi)
	semaforo(0)


func _box(size: Vector3, centro: Vector3, yaw: float, m: Material) -> void:
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = m
	mi.position = centro
	mi.rotation.y = yaw
	add_child(mi)


static func _mat(c: Color, rough := 0.6, metal := 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = rough
	m.metallic = metal
	return m


static func _luce(c: Color, e: float) -> StandardMaterial3D:
	var m := _mat(c, 0.3)
	m.emission_enabled = true
	m.emission = c
	m.emission_energy_multiplier = e
	return m
