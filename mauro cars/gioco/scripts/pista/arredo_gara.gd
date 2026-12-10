extends RefCounted
## ARREDO DA CORSA lungo la pista, tutto da codice e solo grafica (il bordo lo fanno già le transenne):
## - CARTELLI A FRECCE bianche su rosso sopra la transenna esterna delle curve strette, girati verso chi arriva;
## - PILE DI GOMME dietro la transenna esterna dei tornanti (la gomma in cima, una pila sì e una no, è rossa);
## - STRISCIONI sui rettilinei, su due pali dietro la transenna, con scritte inventate (niente marchi veri).
## Numeri in config.gd (sezione "arredo della pista"). Lo chiama pista.gd (costruisci), dopo le transenne.

const Config := preload("res://scripts/config.gd")
const NJ_ALTA := 0.81              # come in pista.gd
const NJ_BASE := 0.61

const SCRITTE := ["MAURO CARS", "GRAN PREMIO DI BARI", "FORZA MAURO!", "BARI VECCHIA", "LUNGOMARE GP",
		"PIANO NELLE CURVE", "GIRO VELOCE", "CASTELLO SVEVO", "MURAGLIA", "TEATRO MARGHERITA"]
const COLORI := [Color(0.06, 0.18, 0.62), Color(0.80, 0.06, 0.05), Color(0.95, 0.75, 0.05), Color(0.05, 0.42, 0.20)]


static func costruisci(p: Node3D, spazio: PhysicsDirectSpaceState3D) -> void:
	var curve := _curve(p)
	var frecce := _frecce(p, curve)
	var gomme := _gomme(p, spazio, curve)
	var striscioni := _striscioni(p, spazio)
	print("arredo della pista: %d curve strette, %d cartelli a frecce, %d pile di gomme, %d striscioni"
			% [curve.size(), frecce, gomme, striscioni])


## Tratti di curva stretta: [primo punto, ultimo punto, verso (+1 = gira a sinistra), curvatura massima].
static func _curve(p: Node3D) -> Array:
	var n: int = p.n
	var curv: PackedFloat32Array = p.curv
	var tang: PackedVector3Array = p.tang
	var out := []
	var i := 0
	while i < n:
		if curv[i] < Config.FRECCE_CURVA:
			i += 1
			continue
		var i0 := i
		var top := 0.0
		while i < n and curv[i] >= Config.FRECCE_CURVA * 0.7:
			top = maxf(top, curv[i])
			i += 1
		var i1 := i - 1
		var giro := 0.0                         # angolo girato in tutto (somma: i tornanti passano i 180°)
		for j in range(i0 - 3, i1 + 3):
			giro += tang[posmod(j, n)].signed_angle_to(tang[posmod(j + 1, n)], Vector3.UP)
		if absf(giro) < 0.5:
			continue
		out.append([i0, i1, 1.0 if giro > 0.0 else -1.0, top])
	return out


static func _frecce(p: Node3D, curve: Array) -> int:
	var verso_sx := []                          # curve a sinistra: frecce che puntano a sinistra
	var verso_dx := []
	var n: int = p.n
	for c in curve:
		var i0: int = c[0]
		var i1: int = c[1]
		var verso: float = c[2]
		var fuori := -verso                      # la transenna esterna (1 = sinistra, -1 = destra)
		var t0: Vector3 = p.tang[i0]
		var quanti := 0
		var j := i0
		while j <= i1 + 2 and quanti < 6:
			var jj := posmod(j, n)
			j += 3
			var w := _largo(p, jj, fuori)
			if _muro(p, jj, fuori) or w < 2.5:      # vicoli e muri delle case: niente cartelli
				continue
			var s: Vector3 = p.call("sinistra", jj)
			var pj: Vector3 = p.pos[jj]
			var b := pj + s * (fuori * (w + NJ_BASE * 0.5))
			var z := (-s * fuori - t0 * 0.8).normalized()        # verso la pista e verso chi arriva
			var x := Vector3.UP.cross(z).normalized()
			var xf := Transform3D(Basis(x, Vector3.UP, z), b + Vector3.UP * (NJ_ALTA + 0.42))
			if Rect2(-410.0, 363.0, 14.0, 10.0).has_point(Vector2(b.x, -b.z)):
				xf.basis = xf.basis.scaled(Vector3.ONE * 0.65)
				xf.origin.y = b.y + NJ_ALTA * 0.45 + 0.24
			if verso > 0.0:
				verso_sx.append(xf)
			else:
				verso_dx.append(xf)
			quanti += 1
	_multi(p, "FrecceSinistra", _quad(1.1, 0.75, _tex_frecce(false)), verso_sx)
	_multi(p, "FrecceDestra", _quad(1.1, 0.75, _tex_frecce(true)), verso_dx)
	return verso_sx.size() + verso_dx.size()


static func _gomme(p: Node3D, spazio: PhysicsDirectSpaceState3D, curve: Array) -> int:
	var xf := []
	var col := []
	var n: int = p.n
	var pile := 0
	for c in curve:
		var top: float = c[3]
		if top < Config.GOMME_CURVA:
			continue
		var i0: int = c[0]
		var i1: int = c[1]
		var fuori: float = -float(c[2])
		for j in range(i0 - 2, i1 + 3):
			var jj := posmod(j, n)
			var w := _largo(p, jj, fuori)
			if _muro(p, jj, fuori) or w < 2.5:
				continue
			var s: Vector3 = p.call("sinistra", jj)
			var t: Vector3 = p.tang[jj]
			var pj: Vector3 = p.pos[jj]
			for lungo in [-0.67, 0.0, 0.67]:             # 3 pile ogni 2 m: un muro di gomme
				var c0 := pj + s * (fuori * (w + NJ_BASE + 0.4)) + t * float(lungo)
				if Rect2(-411.0, 362.0, 18.0, 12.0).has_point(Vector2(c0.x, -c0.z)):
					continue # al gomito di Vallisa il bordo è il cordolo in pietra
				var y := _terra(spazio, c0, pj.y)
				if absf(y - pj.y) > 0.7:                   # mare, mura, gradino: niente
					continue
				if _palazzo(spazio, pj + s * (fuori * w) + Vector3.UP * 0.5, c0 + s * (fuori * 0.4) + Vector3(0, y - pj.y + 0.5, 0)):
					continue
				pile += 1
				for h in 3:
					xf.append(Transform3D(Basis(), Vector3(c0.x, y + 0.11 + h * 0.23, c0.z)))
					col.append(Color(0.75, 0.06, 0.05) if h == 2 and pile % 2 == 0 else Color(0.05, 0.05, 0.05))
	var cil := CylinderMesh.new()
	cil.top_radius = 0.33
	cil.bottom_radius = 0.33
	cil.height = 0.22
	cil.radial_segments = 14
	cil.rings = 1
	var m := StandardMaterial3D.new()
	m.vertex_color_use_as_albedo = true
	m.roughness = 0.9
	cil.material = m
	_multi(p, "PileDiGomme", cil, xf, col)
	return pile


static func _striscioni(p: Node3D, spazio: PhysicsDirectSpaceState3D) -> int:
	var n: int = p.n
	var passo: float = p.passo
	var curv: PackedFloat32Array = p.curv
	var ogni := int(Config.STRISCIONI_OGNI / passo)
	var palo := BoxMesh.new()
	palo.size = Vector3(0.08, 2.3, 0.08)
	var mp := StandardMaterial3D.new()
	mp.albedo_color = Color(0.25, 0.26, 0.28)
	mp.metallic = 0.6
	mp.roughness = 0.4
	palo.material = mp
	var k := 0
	var ultimo := -ogni
	for i in range(25, n - 25):                        # lontano dalla partenza (portale)
		if i - ultimo < ogni:
			continue
		var dritto := true
		for j in range(i - 12, i + 13):
			if curv[posmod(j, n)] > 1.0 / 250.0:
				dritto = false
				break
		if not dritto:
			continue
		var lato := 1.0 if k % 2 == 0 else -1.0
		if not _striscione(p, spazio, i, lato, k, palo) and not _striscione(p, spazio, i, -lato, k, palo):
			continue
		ultimo = i
		k += 1
	return k


static func _striscione(p: Node3D, spazio: PhysicsDirectSpaceState3D, i: int, lato: float, k: int, palo: Mesh) -> bool:
	var w := _largo(p, i, lato)
	if _muro(p, i, lato) or w < 3.0:
		return false
	var s: Vector3 = p.call("sinistra", i)
	var pi: Vector3 = p.pos[i]
	var fuori := s * lato
	var c := pi + fuori * (w + NJ_BASE + 0.35)
	var y := _terra(spazio, c, pi.y)
	if absf(y - pi.y) > 0.8:
		return false
	if _palazzo(spazio, pi + fuori * w + Vector3.UP * 1.5, c + fuori * 0.5 + Vector3.UP * 1.5):
		return false
	c.y = y
	var z := -fuori                                    # la scritta guarda la pista
	var x := Vector3.UP.cross(z).normalized()
	var nodo := Node3D.new()
	nodo.name = "Striscione%d" % k
	nodo.transform = Transform3D(Basis(x, Vector3.UP, z), c)
	p.add_child(nodo)
	for px in [-2.7, 2.7]:
		var mi := MeshInstance3D.new()
		mi.mesh = palo
		mi.position = Vector3(float(px), 1.15, -0.04)
		nodo.add_child(mi)
	var colore: Color = COLORI[k % COLORI.size()]
	var telo := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = Vector3(5.6, 0.95, 0.04)
	var mt := StandardMaterial3D.new()
	mt.albedo_color = colore
	mt.roughness = 0.8
	bm.material = mt
	telo.mesh = bm
	telo.position = Vector3(0.0, 1.75, 0.0)
	telo.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	nodo.add_child(telo)
	var l := Label3D.new()
	l.text = String(SCRITTE[k % SCRITTE.size()])
	l.font_size = 72
	l.pixel_size = 0.0062
	l.outline_size = 10
	var giallo := k % COLORI.size() == 2
	l.modulate = Color(0.08, 0.08, 0.1) if giallo else Color(1, 1, 1)
	l.outline_modulate = Color(1, 1, 1, 0.5) if giallo else Color(0, 0, 0, 0.6)
	l.double_sided = false
	l.position = Vector3(0.0, 1.75, 0.03)
	nodo.add_child(l)
	return true


# ---------------------------------------------------------------- aiuti

static func _largo(p: Node3D, i: int, lato: float) -> float:
	return float(p.sx[i]) if lato > 0.0 else float(p.dx[i])


static func _muro(p: Node3D, i: int, lato: float) -> bool:
	return (int(p.muri[i]) & (1 if lato > 0.0 else 2)) != 0


static func _terra(spazio: PhysicsDirectSpaceState3D, c: Vector3, se_manca: float) -> float:
	var q := PhysicsRayQueryParameters3D.create(Vector3(c.x, se_manca + 6.0, c.z), Vector3(c.x, se_manca - 6.0, c.z), Config.LAYER_SUOLO)
	var r := spazio.intersect_ray(q)
	return float(r["position"].y) if r else se_manca


## C'è la facciata di un palazzo tra da e a?
static func _palazzo(spazio: PhysicsDirectSpaceState3D, da: Vector3, a: Vector3) -> bool:
	var q := PhysicsRayQueryParameters3D.create(da, a, Config.LAYER_PALAZZI)
	return not spazio.intersect_ray(q).is_empty()


static func _quad(w: float, h: float, tex: Texture2D) -> QuadMesh:
	var q := QuadMesh.new()
	q.size = Vector2(w, h)
	var m := StandardMaterial3D.new()
	m.albedo_texture = tex
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.roughness = 0.7
	q.material = m
	return q


## Cartello rosso col bordo bianco e due frecce bianche ">>" (a destra) o "<<" (a sinistra).
static func _tex_frecce(destra: bool) -> ImageTexture:
	var w := 128
	var h := 88
	var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
	var rosso := Color(0.80, 0.05, 0.04)
	var bianco := Color(0.96, 0.96, 0.94)
	for y in h:
		for x in w:
			var c := rosso
			if x < 5 or y < 5 or x >= w - 5 or y >= h - 5:
				c = bianco
			else:
				var xx: int = x if destra else w - 1 - x
				for cx: int in [34, 74]:
					var v: float = xx - cx + absf(y - h / 2.0) * 0.75
					if v >= 0.0 and v < 16.0:
						c = bianco
			img.set_pixel(x, y, c)
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)


static func _multi(p: Node3D, nome: String, mesh: Mesh, xf: Array, colori: Array = []) -> void:
	if xf.is_empty():
		return
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = not colori.is_empty()
	mm.mesh = mesh
	mm.instance_count = xf.size()
	for k in xf.size():
		mm.set_instance_transform(k, xf[k])
		if not colori.is_empty():
			mm.set_instance_color(k, colori[k])
	var mi := MultiMeshInstance3D.new()
	mi.name = nome
	mi.multimesh = mm
	p.add_child(mi)
