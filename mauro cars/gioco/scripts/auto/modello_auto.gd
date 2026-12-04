extends Node3D
## MODELLO 3D DI UNA MACCHINA (solo grafica: la guida è in scripts/auto/auto.gd).
## Se c'è modelli/auto/<id>.glb (da Blender, vedi scripts/dati/macchine.gd) usa quello, altrimenti la costruisce
## col codice: per ora l'Opel Agila (la stessa di Mauro of Duty, qui a grandezza vera). Muso verso -Z, ruote a y = 0.

var ruote: Array[Node3D] = []          # girano (rotazione x)
var perni_sterzo: Array[Node3D] = []   # sterzano (rotazione y)
var sedile := Vector3(-0.36, 0.5, 0.05)
var raggio_ruota := 0.31
var _freni: Array[StandardMaterial3D] = []
var _fari: Array[StandardMaterial3D] = []
var _luci: Array[SpotLight3D] = []
var _giro := 0.0
var fari_accesi := false


func setup(dati: Dictionary, colore: Color) -> void:
	sedile = dati.get("sedile", sedile)
	raggio_ruota = float(dati.get("ruota", 0.31))
	var glb := "res://modelli/auto/%s.glb" % dati["id"]
	if ResourceLoader.exists(glb):
		_carica(glb, colore)
	else:
		match String(dati.get("modello", "agila")):
			_:
				_agila(dati, colore)


## Ogni fotogramma: velocità (m/s, avanti positiva), sterzo (radianti, + = destra), frenando.
func aggiorna(delta: float, vel: float, sterzo: float, frenando: bool) -> void:
	_giro -= vel / raggio_ruota * delta
	for w in ruote:
		w.rotation.x = _giro
	for p in perni_sterzo:
		p.rotation.y = -sterzo
	for m in _freni:
		m.emission_energy_multiplier = 3.5 if frenando else (1.0 if fari_accesi else 0.5)


func fari(acceso: bool) -> void:
	fari_accesi = acceso
	for l in _luci:
		l.visible = acceso
	for m in _fari:
		m.emission_energy_multiplier = 3.0 if acceso else 0.4


# ---------------------------------------------------------------- modello da Blender

func _carica(path: String, colore: Color) -> void:
	var scena := (load(path) as PackedScene).instantiate() as Node3D
	add_child(scena)
	for nome in ["RuotaAS", "RuotaAD", "RuotaPS", "RuotaPD"]:
		var r := scena.find_child(nome, true, false) as Node3D
		if r == null:
			continue
		# la ruota gira dentro un perno (così sterzo e rotazione non si mescolano)
		var perno := Node3D.new()
		perno.transform = r.transform
		r.get_parent().add_child(perno)
		r.owner = null   # (fuori dall'albero Godot non sa che il perno sta dentro la scena: niente avviso)
		r.get_parent().remove_child(r)
		perno.add_child(r)
		r.transform = Transform3D.IDENTITY
		ruote.append(r)
		if nome.begins_with("RuotaA"):
			perni_sterzo.append(perno)
	var s := scena.find_child("Sedile", true, false) as Node3D
	if s:
		sedile = s.position
	for n in scena.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		for k in mi.mesh.get_surface_count():
			var m := mi.mesh.surface_get_material(k) as StandardMaterial3D
			if m == null:
				continue
			var nome := String(m.resource_name).to_lower()
			if nome.begins_with("vernice"):
				var v := m.duplicate() as StandardMaterial3D
				v.albedo_color = colore
				mi.set_surface_override_material(k, v)
			elif nome.begins_with("freni"):
				var f := m.duplicate() as StandardMaterial3D
				f.emission_enabled = true
				f.emission = f.albedo_color
				f.emission_texture = f.albedo_texture
				mi.set_surface_override_material(k, f)
				_freni.append(f)
			elif nome.begins_with("fari"):
				var f2 := m.duplicate() as StandardMaterial3D
				f2.emission_enabled = true
				f2.emission = f2.albedo_color
				f2.emission_texture = f2.albedo_texture
				mi.set_surface_override_material(k, f2)
				_fari.append(f2)


# ---------------------------------------------------------------- Opel Agila fatta col codice

## Profilo della carrozzeria vista di fianco, sotto i finestrini: punti (z, y), muso verso -z.
## Il tratto dal punto OPEN_EDGE al successivo (linea di cintura) resta aperto: è l'abitacolo.
const PROFILE := [
	Vector2(-1.78, 0.22), Vector2(-1.87, 0.34), Vector2(-1.87, 0.6), Vector2(-1.82, 0.75),
	Vector2(-1.66, 0.87), Vector2(-1.06, 0.99), Vector2(1.72, 1.03), Vector2(1.86, 0.98),
	Vector2(1.87, 0.4), Vector2(1.8, 0.22),
]
const OPEN_EDGE := 5


func _agila(d: Dictionary, colore: Color) -> void:
	var wid: float = d["larghezza"]
	var wb: float = d["passo"]
	var wr: float = d["ruota"]
	var roof: float = d["altezza"]
	var hw := wid / 2.0
	var vern := _mat(colore, 0.22, 0.15)
	vern.cull_mode = BaseMaterial3D.CULL_DISABLED
	var black := _mat(Color(0.03, 0.03, 0.035), 0.9)
	var plastic := _mat(Color(0.12, 0.12, 0.13), 0.75)
	var chrome := _mat(Color(0.82, 0.82, 0.85), 0.2, 0.8)
	var silver := _mat(Color(0.7, 0.71, 0.74), 0.35, 0.6)
	var glass := _mat(Color(0.1, 0.14, 0.18, 0.3), 0.05, 0.3)
	glass.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	var dark_glass := _mat(Color(0.06, 0.08, 0.1), 0.08, 0.4)
	var inside := _mat(Color(0.15, 0.15, 0.16), 0.9)
	var cloth := _mat(Color(0.22, 0.22, 0.25), 0.95)
	var head := _lamp(Color(1.0, 0.97, 0.88), 0.4)
	var brake := _lamp(Color(0.85, 0.04, 0.04), 0.5)
	_fari.append(head)
	_freni.append(brake)
	var orange := _lamp(Color(1.0, 0.55, 0.1), 0.4)

	var body := MeshInstance3D.new()
	body.mesh = _body_mesh(hw)
	body.material_override = vern
	add_child(body)

	for i in 4:
		var front := i < 2
		var side := -1.0 if i % 2 == 0 else 1.0
		var z := -wb / 2 if front else wb / 2
		var arch := MeshInstance3D.new()
		var am := CylinderMesh.new()
		am.top_radius = 0.39
		am.bottom_radius = 0.39
		am.height = 0.01
		arch.mesh = am
		arch.material_override = black
		arch.rotation.z = PI / 2
		arch.position = Vector3(side * (hw + 0.004), wr + 0.02, z)
		add_child(arch)
		var pivot := Node3D.new()
		pivot.position = Vector3(side * (hw - 0.05), wr, z)
		add_child(pivot)
		var w := Node3D.new()
		pivot.add_child(w)
		_cyl(w, wr, 0.24, black)
		_cyl(w, 0.2, 0.25, silver)
		_box(w, Vector3(0.01, 0.34, 0.05), Vector3(side * 0.127, 0, 0), plastic)
		_box(w, Vector3(0.01, 0.05, 0.34), Vector3(side * 0.127, 0, 0), plastic)
		ruote.append(w)
		if front:
			perni_sterzo.append(pivot)

	var a_bot := Vector2(-1.06, 0.99)
	var a_top := Vector2(-0.36, 1.53)
	for side in [-1.0, 1.0]:
		var x: float = side * (hw - 0.04)
		_slab(a_bot, a_top, 0.07, 0.07, vern, x)
		_box(self, Vector3(0.07, 0.54, 0.1), Vector3(x, 1.28, 0.42), vern)
		_box(self, Vector3(0.07, 0.54, 0.5), Vector3(x, 1.28, 1.6), vern)
		_box(self, Vector3(0.015, 0.47, 0.77), Vector3(side * (hw - 0.035), 1.27, -0.02), glass)
		_box(self, Vector3(0.015, 0.47, 0.82), Vector3(side * (hw - 0.035), 1.27, 0.89), glass)
		_box(self, Vector3(0.16, 0.36, 0.05), Vector3(side * (hw - 0.1), 1.2, 1.86), brake)
		_box(self, Vector3(0.18, 0.05, 0.05), Vector3(side * (hw - 0.12), 0.98, 1.88), orange)
		_box(self, Vector3(0.44, 0.14, 0.3), Vector3(side * 0.52, 0.75, -1.72), head, Vector3(-25, 0, 0))
		_box(self, Vector3(0.12, 0.05, 0.06), Vector3(side * 0.66, 0.72, -1.82), orange)
		_box(self, Vector3(0.18, 0.11, 0.09), Vector3(side * (hw + 0.08), 1.06, -0.86), vern)
		_box(self, Vector3(0.16, 0.09, 0.01), Vector3(side * (hw + 0.08), 1.06, -0.81), dark_glass)
		_box(self, Vector3(0.03, 0.1, 1.66), Vector3(side * (hw + 0.006), 0.28, 0.0), plastic)
		for dz in [-0.55, 0.42, 1.3]:
			_box(self, Vector3(0.006, 0.66, 0.012), Vector3(side * (hw + 0.002), 0.66, dz), black)
		for dz in [0.15, 1.05]:
			_box(self, Vector3(0.02, 0.035, 0.14), Vector3(side * (hw + 0.01), 0.9, dz), plastic)
	_box(self, Vector3(wid - 0.06, 0.08, 2.18), Vector3(0, roof - 0.04, 0.72), vern)
	_slab(a_bot, a_top, wid - 0.16, 0.015, glass)
	_box(self, Vector3(wid - 0.1, 0.12, 0.06), Vector3(0, 1.08, 1.84), vern)
	_box(self, Vector3(wid - 0.1, 0.07, 0.06), Vector3(0, 1.53, 1.81), vern)
	_box(self, Vector3(wid - 0.3, 0.38, 0.015), Vector3(0, 1.33, 1.83), glass, Vector3(-6, 0, 0))
	_box(self, Vector3(0.015, 0.36, 0.015), Vector3(0, roof + 0.15, 1.5), black, Vector3(-30, 0, 0))
	_box(self, Vector3(wid + 0.02, 0.2, 0.1), Vector3(0, 0.38, -1.84), plastic)
	_box(self, Vector3(wid + 0.02, 0.22, 0.1), Vector3(0, 0.42, 1.84), plastic)
	_box(self, Vector3(0.72, 0.12, 0.06), Vector3(0, 0.66, -1.85), black)
	_box(self, Vector3(0.5, 0.025, 0.02), Vector3(0, 0.7, -1.885), chrome)
	_targa(Vector3(0, 0.46, -1.9), true)
	_targa(Vector3(0, 0.66, 1.88), false)
	# dentro: pavimento, cruscotto, volante, sedili
	_box(self, Vector3(wid - 0.04, 0.05, float(d["lunghezza"]) - 0.5), Vector3(0, 0.4, 0.1), inside)
	_box(self, Vector3(wid - 0.06, 0.22, 0.42), Vector3(0, 0.9, -0.9), inside)
	_slab(Vector2(-0.82, 0.88), Vector2(-0.62, 1.0), 0.05, 0.05, plastic, sedile.x)
	var ring := MeshInstance3D.new()
	var tm := TorusMesh.new()
	tm.inner_radius = 0.14
	tm.outer_radius = 0.18
	ring.mesh = tm
	ring.material_override = plastic
	ring.position = Vector3(sedile.x, 1.0, -0.6)
	ring.rotation.x = deg_to_rad(65.0)
	add_child(ring)
	for side in [-1.0, 1.0]:
		_box(self, Vector3(0.52, 0.1, 0.5), Vector3(side * 0.36, 0.44, 0.05), cloth)
		_box(self, Vector3(0.52, 0.62, 0.12), Vector3(side * 0.36, 0.78, 0.36), cloth, Vector3(10, 0, 0))
		_box(self, Vector3(0.28, 0.16, 0.1), Vector3(side * 0.36, 1.2, 0.44), cloth)
	_box(self, Vector3(1.4, 0.1, 0.5), Vector3(0, 0.46, 1.0), cloth)
	_box(self, Vector3(1.4, 0.6, 0.12), Vector3(0, 0.8, 1.3), cloth, Vector3(8, 0, 0))
	for side in [-1.0, 1.0]:
		var sl := SpotLight3D.new()
		sl.position = Vector3(side * 0.52, 0.8, -1.92)
		sl.rotation.x = -0.08
		sl.spot_range = 40.0
		sl.spot_angle = 28.0
		sl.light_energy = 4.0
		sl.light_color = Color(1.0, 0.96, 0.85)
		sl.visible = false
		add_child(sl)
		_luci.append(sl)


## Numero di gara: un tondo bianco col numero sulle portiere e sul tetto. Nelle macchine da Blender "numero" dice
## dove ("tetto" = solo sul tetto, nel punto "tetto"; "no" = niente, la livrea ha già il suo).
func numero(n: int, dati: Dictionary) -> void:
	var dove := String(dati.get("numero", "porte"))
	if dove == "no":
		return
	var altezza := float(dati["altezza"])
	var hw := float(dati["larghezza"]) / 2.0
	var sul_tetto := Vector3(0, altezza + 0.005, 0.72)
	if dati.has("tetto"):
		var t: Vector2 = dati["tetto"]
		sul_tetto = Vector3(0, t.x + 0.01, t.y)
	for side in ([] if dove == "tetto" else [-1.0, 1.0]):
		var tondo := MeshInstance3D.new()
		var cm := CylinderMesh.new()
		cm.top_radius = 0.22
		cm.bottom_radius = 0.22
		cm.height = 0.004
		tondo.mesh = cm
		tondo.material_override = _mat(Color(0.97, 0.97, 0.97), 0.5)
		tondo.rotation.z = PI / 2
		tondo.position = Vector3(side * (hw + 0.006), 0.66, -0.05)
		add_child(tondo)
		var l := Label3D.new()
		l.text = str(n)
		l.font_size = 96
		l.pixel_size = 0.003
		l.outline_size = 0
		l.modulate = Color(0.05, 0.05, 0.05)
		l.position = Vector3(side * (hw + 0.012), 0.66, -0.05)
		l.rotation.y = side * PI / 2
		add_child(l)
	var lt := Label3D.new()
	lt.text = str(n)
	lt.font_size = 128
	lt.pixel_size = 0.005
	lt.outline_size = 12
	lt.modulate = Color(1, 1, 1)
	lt.outline_modulate = Color(0, 0, 0)
	lt.position = sul_tetto
	lt.rotation.x = -PI / 2
	add_child(lt)


func _body_mesh(hw: float) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var pts := PackedVector2Array(PROFILE)
	var tris := Geometry2D.triangulate_polygon(pts)
	for side in [-1.0, 1.0]:
		for i in tris.size():
			var p: Vector2 = pts[tris[i]]
			st.set_normal(Vector3(side, 0.0, 0.0))
			st.add_vertex(Vector3(side * hw, p.y, p.x))
	var count := pts.size()
	for i in count:
		if i == OPEN_EDGE:
			continue
		var a: Vector2 = pts[i]
		var b: Vector2 = pts[(i + 1) % count]
		var d := b - a
		var n := Vector3(0.0, d.x, -d.y).normalized()
		for q in [[a, -hw], [a, hw], [b, hw], [a, -hw], [b, hw], [b, -hw]]:
			var p: Vector2 = q[0]
			st.set_normal(n)
			st.add_vertex(Vector3(q[1], p.y, p.x))
	return st.commit()


func _targa(pos: Vector3, front: bool) -> void:
	var out := -1.0 if front else 1.0
	_box(self, Vector3(0.52, 0.12, 0.012), pos, _mat(Color(0.95, 0.95, 0.95), 0.4))
	_box(self, Vector3(0.05, 0.12, 0.014), pos + Vector3(0.235 * -out, 0, 0), _mat(Color(0.05, 0.2, 0.7), 0.4))
	var l := Label3D.new()
	l.text = "BA 010 MC"
	l.font_size = 64
	l.pixel_size = 0.0011
	l.outline_size = 0
	l.modulate = Color(0.05, 0.05, 0.05)
	l.double_sided = false
	l.position = pos + Vector3(0.02 * out, 0, out * 0.008)
	l.rotation.y = PI if front else 0.0
	add_child(l)


static func _mat(c: Color, rough := 0.6, metal := 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = rough
	m.metallic = metal
	return m


static func _lamp(c: Color, energy := 1.0) -> StandardMaterial3D:
	var m := _mat(c, 0.3)
	m.emission_enabled = true
	m.emission = c
	m.emission_energy_multiplier = energy
	return m


func _box(parent: Node3D, size: Vector3, pos: Vector3, m: Material, rot := Vector3.ZERO) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = m
	mi.position = pos
	mi.rotation_degrees = rot
	parent.add_child(mi)
	return mi


func _slab(a: Vector2, b: Vector2, w: float, t: float, m: Material, cx := 0.0) -> void:
	var d := b - a
	var mi := _box(self, Vector3(w, t, d.length()), Vector3(cx, (a.y + b.y) / 2.0, (a.x + b.x) / 2.0), m)
	mi.rotation.x = atan2(-d.y, d.x)


func _cyl(parent: Node3D, r: float, w: float, m: Material) -> void:
	var mi := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = r
	cm.bottom_radius = r
	cm.height = w
	cm.radial_segments = 20
	mi.mesh = cm
	mi.material_override = m
	mi.rotation.z = PI / 2
	parent.add_child(mi)
