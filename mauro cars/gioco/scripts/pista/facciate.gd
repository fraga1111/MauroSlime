extends RefCounted
## FACCIATE DALLE FOTO: mette davanti ai muri della mappa le facciate raddrizzate (gioco/facciate/, le prepara
## tools/facciate_foto.py) coi balconi e i pluviali in 3D, e toglie le finestre finte che ci stavano dietro.
## Fa anche il pavimento delle piazze ("pavimenti": le lastre vere della foto stese sul suolo della mappa).
## Quali muri: gioco/facciate/facciate.json. La mappa (.glb) non cambia: si fa al caricamento, senza Blender.

const Config := preload("res://scripts/config.gd")
const Materiali := preload("res://scripts/pista/materiali.gd")
const CARTELLA := "res://facciate/"
const ELENCO := CARTELLA + "facciate.json"
## Pezzi della mappa da NON toccare (il muro vero, il suolo, i tetti).
const TIENI := ["facciata", "tetto", "terreno", "strada", "ciclabile", "marciapiede", "piazza", "verde", "parcheggio",
		"banchina", "molo", "mattoni_fondo", "muro_invisibile"]
const FERRO := Color(0.09, 0.085, 0.08)
const PIETRA := Color(0.8, 0.76, 0.69)
const RAME := Color(0.2, 0.15, 0.13)
## Balconi leggeri del Corso ("balconate"): fasce di corso_ringhiere.webp, un metro di parapetto che si ripete.
const RINGHIERE := {"ferro": 0, "pietra": 1, "petrolio": 2, "bronzo": 3, "vetro": 4}
const FIORI := [Color(0.24, 0.4, 0.17), Color(0.75, 0.2, 0.28), Color(0.3, 0.46, 0.2), Color(0.86, 0.45, 0.55)]


## Un muro della foto in coordinate del gioco: origine nello spigolo sinistro in basso, x lungo il muro, y su, z fuori.
static func _telaio(m: Dictionary) -> Transform3D:
	var a: Array = m["a"]
	var b: Array = m["b"]
	var pa := Vector3(float(a[0]), 0.0, -float(a[1]))
	var pb := Vector3(float(b[0]), 0.0, -float(b[1]))
	var x := (pb - pa).normalized()
	return Transform3D(Basis(x, Vector3.UP, x.cross(Vector3.UP)), pa)


static func _lungo(m: Dictionary) -> float:
	var a: Array = m["a"]
	var b: Array = m["b"]
	return Vector2(float(a[0]), float(a[1])).distance_to(Vector2(float(b[0]), float(b[1])))


## mappe: i nodi già caricati (città e dettagli) da cui togliere i pezzi vecchi.
static func costruisci(radice: Node3D, mappe: Array[Node]) -> void:
	var f := FileAccess.open(ELENCO, FileAccess.READ)
	if f == null:
		return
	var letto: Variant = JSON.parse_string(f.get_as_text())
	if not letto is Dictionary:
		push_warning("facciate.json non si legge")
		return
	var muri: Array = (letto as Dictionary)["muri"]
	var via: Array = (letto as Dictionary).get("via", [])
	var ombre: Array = (letto as Dictionary).get("ombrelloni", [])
	for mappa in mappe:
		for nome in via:                                           # pezzi vecchi rifatti per intero dalle foto
			var vecchio := mappa.find_child(String(nome), true, false)
			if vecchio != null:
				vecchio.queue_free()
				vecchio.get_parent().remove_child(vecchio)
		for a: Dictionary in (letto as Dictionary).get("abbassa", []):
			_abbassa(mappa, a)
		_sgombra(mappa, muri + ombre)
	var casa := Node3D.new()
	casa.name = "FacciateFoto"
	radice.add_child(casa)
	for m: Dictionary in muri:
		_monta(casa, m)
	_balconate(casa, muri, ombre)
	for v: Dictionary in (letto as Dictionary).get("volumi", []):
		_volume(casa, v)
	for p: Dictionary in (letto as Dictionary).get("pavimenti", []):
		_pavimento(casa, mappe[0], p)


# ---------------------------------------------------------------- pavimento delle piazze

## Pavimento dalla foto dentro la `pianta`: copia gli stessi triangoli del suolo della mappa (ritagliati sulla pianta),
## alzati di `alto` metri, così segue il terreno alla perfezione e sotto non può sbucare niente. La texture è un quadrato
## di `lato` metri che si ripete, con le file di lastre verso la direzione `bussola`. Solo aspetto: le macchine
## continuano ad appoggiarsi al suolo vero.
static func _pavimento(casa: Node3D, mappa: Node, d: Dictionary) -> void:
	var tex: Texture2D = load(CARTELLA + String(d["foto"]) + ".webp")
	if tex == null:
		return
	var pianta := _pianta(d)
	var suoli: Array = d["suoli"]
	var gradini: Array = d.get("gradini", [])                      # fianchi dei gradoni da rivestire con la stessa pietra
	var g: Array = d.get("gradini_verso", [0, 1])
	var verso := Vector2(float(g[0]), float(g[1])).normalized()    # solo quelli che guardano di qua (non i muri lunghi)
	var alto := Vector3.UP * float(d["alto"])
	var lato := float(d["lato"])
	var b := deg_to_rad(float(d["bussola"]))
	var lungo := Vector2(sin(b), cos(b))                           # est, nord
	var traverso := Vector2(cos(b), -sin(b))
	var rett := Rect2(pianta[0], Vector2.ZERO)
	for q in pianta:
		rett = rett.expand(q)
	var box := AABB(Vector3(rett.position.x, -20.0, -rett.end.y), Vector3(rett.size.x, 60.0, rett.size.y))
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for n in mappa.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		var mio := false
		var gradino := false
		for s: String in suoli:
			mio = mio or String(mi.name).begins_with(s)
		for s: String in gradini:
			gradino = gradino or String(mi.name).begins_with(s)
		if not (mio or gradino) or mi.mesh == null or not box.intersects(mi.global_transform * mi.get_aabb()):
			continue
		var nuova := ArrayMesh.new()                               # il pezzo di mappa senza i triangoli coperti per intero
		var coperti := 0
		for k in mi.mesh.get_surface_count():
			var arr := mi.mesh.surface_get_arrays(k)
			var mondo: PackedVector3Array = mi.global_transform * (arr[Mesh.ARRAY_VERTEX] as PackedVector3Array)
			var idx := _indici(arr)
			var resto := PackedInt32Array()
			for i in range(0, idx.size(), 3):
				var v0 := mondo[idx[i]]
				var v1 := mondo[idx[i + 1]]
				var v2 := mondo[idx[i + 2]]
				var piano := Plane(v0, v1, v2)
				resto.append_array([idx[i], idx[i + 1], idx[i + 2]])   # resta, se qui sotto non lo copre tutto
				if gradino:
					var n2 := Vector2(piano.normal.x, -piano.normal.z)
					if absf(n2.dot(verso)) > 0.8 and Geometry2D.is_point_in_polygon(Vector2(v0.x, -v0.z), pianta) \
							and Geometry2D.is_point_in_polygon(Vector2(v1.x, -v1.z), pianta) and Geometry2D.is_point_in_polygon(Vector2(v2.x, -v2.z), pianta):
						for lato_muro: float in [-0.012, 0.012]:       # davanti e dietro: il verso dei triangoli non è sicuro
							for v: Vector3 in [v0, v1, v2]:
								var q := Vector2(v.x, -v.z)
								st.set_normal(Vector3.UP)              # stessa luce del pavimento
								st.set_uv(Vector2(q.dot(lungo), q.dot(traverso) + v.y) / lato)
								st.add_vertex(v + piano.normal * lato_muro + alto)
						resto.resize(resto.size() - 3)
						coperti += 1
					continue
				if absf(piano.normal.y) < 0.5 or not rett.intersects(Rect2(v0.x, -v0.z, 0, 0).expand(Vector2(v1.x, -v1.z)).expand(Vector2(v2.x, -v2.z)), true):
					continue
				var tri := PackedVector2Array([Vector2(v0.x, -v0.z), Vector2(v1.x, -v1.z), Vector2(v2.x, -v2.z)])
				var scoperta := absf((tri[1] - tri[0]).cross(tri[2] - tri[0])) * 0.5
				for pezzo: PackedVector2Array in Geometry2D.intersect_polygons(tri, pianta):
					if Geometry2D.is_polygon_clockwise(pezzo):
						pezzo.reverse()
					var fette := Geometry2D.triangulate_polygon(pezzo)
					for j in range(fette.size() - 1, -1, -1):          # al contrario: si vede da sopra
						var q := pezzo[fette[j]]
						st.set_normal(Vector3.UP)
						st.set_uv(Vector2(q.dot(lungo), q.dot(traverso)) / lato)
						if j % 3 == 0:
							scoperta -= absf((pezzo[fette[j + 1]] - q).cross(pezzo[fette[j + 2]] - q)) * 0.5
						st.add_vertex(Vector3(q.x, (piano.d - piano.normal.x * q.x + piano.normal.z * q.y) / piano.normal.y, -q.y) + alto)
				if scoperta < 0.0005:
					resto.resize(resto.size() - 3)
					coperti += 1
			if resto.is_empty():
				continue
			arr[Mesh.ARRAY_INDEX] = resto
			nuova.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
			nuova.surface_set_material(nuova.get_surface_count() - 1, mi.get_active_material(k))
		if coperti > 0:
			mi.mesh = nuova
	var luce := float(d.get("luce", 1.0))
	luce = Color(luce, luce, luce).srgb_to_linear().r
	var mat := Materiali.nuovo(Materiali.SUOLO)
	mat.set_shader_parameter("foto", tex)
	mat.set_shader_parameter("colore", Vector3(luce, luce, luce))
	_aggiungi(casa, st, mat, false)


# ---------------------------------------------------------------- palazzi con un piano di troppo

static func _pianta(d: Dictionary) -> PackedVector2Array:
	var p := PackedVector2Array()
	for q: Array in d["pianta"]:
		p.append(Vector2(float(q[0]), float(q[1])))
	return p


## Il palazzo con quella `pianta` (metri est, nord) scende da quota `da` a quota `a`: tetto e muri si abbassano,
## quello che stava più su (finestre, cornicioni, stanzini e antenne sul tetto) sparisce, da quota `pulisci` in su
## e fino a `margine` metri fuori dal muro (balconi).
static func _abbassa(mappa: Node, d: Dictionary) -> void:
	var pianta := _pianta(d)
	var larga: PackedVector2Array = Geometry2D.offset_polygon(pianta, float(d.get("margine", 0.45)))[0]
	var giusta: PackedVector2Array = Geometry2D.offset_polygon(pianta, 0.12)[0]
	var filo: PackedVector2Array = Geometry2D.offset_polygon(pianta, float(d["filo"]))[0] if d.has("filo") else pianta   # col parapetto che sporge
	var da := float(d["da"])
	var a := float(d["a"])
	var pulisci := float(d.get("pulisci", a))
	var box := AABB(Vector3(larga[0].x, pulisci - 0.1, -larga[0].y), Vector3.ZERO)
	for q in larga:
		box = box.expand(Vector3(q.x, da + 12.0, -q.y))
	for n in mappa.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		if mi.mesh == null or not box.intersects(mi.global_transform * mi.get_aabb()):
			continue
		var muro := String(mi.name).begins_with("facciata") or String(mi.name).begins_with("tetto")
		var t := mi.global_transform
		var indietro := t.affine_inverse()
		var nuova := ArrayMesh.new()
		var cambiata := false
		for k in mi.mesh.get_surface_count():
			var arr := mi.mesh.surface_get_arrays(k)
			var pos: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
			var idx := _indici(arr)
			var mondo := t * pos
			var resto := PackedInt32Array()
			for i in range(0, idx.size(), 3):
				var v0 := mondo[idx[i]]
				var v1 := mondo[idx[i + 1]]
				var v2 := mondo[idx[i + 2]]
				var alto := maxf(v0.y, maxf(v1.y, v2.y))
				var basso := minf(v0.y, minf(v1.y, v2.y))
				var g := (v0 + v1 + v2) / 3.0
				var via := false
				if alto > (a if muro else pulisci) + 0.05 and box.has_point(Vector3(g.x, a + 0.1, g.z)):
					var q := Vector2(g.x, -g.z)
					if muro:                                       # solo stanzini sul tetto: i muri scendono, qui sotto
						via = alto > da + 0.1 and basso > da - 0.1 and Geometry2D.is_point_in_polygon(q, filo)
					else:
						via = Geometry2D.is_point_in_polygon(q, pianta) \
								or (basso < da + 1.0 and Geometry2D.is_point_in_polygon(q, larga))
				if via:
					cambiata = true
				else:
					resto.append_array([idx[i], idx[i + 1], idx[i + 2]])
			if muro:
				for i in pos.size():
					if absf(mondo[i].y - da) < 0.06 and Geometry2D.is_point_in_polygon(Vector2(mondo[i].x, -mondo[i].z), giusta):
						pos[i] = indietro * Vector3(mondo[i].x, a, mondo[i].z)
						cambiata = true
				arr[Mesh.ARRAY_VERTEX] = pos
			if resto.is_empty():
				continue
			arr[Mesh.ARRAY_INDEX] = resto
			nuova.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
			nuova.surface_set_material(nuova.get_surface_count() - 1, mi.get_active_material(k))
		if cambiata:
			mi.mesh = nuova


static func _indici(arr: Array) -> PackedInt32Array:
	if arr[Mesh.ARRAY_INDEX] != null:
		return arr[Mesh.ARRAY_INDEX]
	var idx := PackedInt32Array()
	idx.resize((arr[Mesh.ARRAY_VERTEX] as PackedVector3Array).size())
	for i in idx.size():
		idx[i] = i
	return idx


## Corpo di una casa più alta di quella della mappa: muri lisci e tetto dietro alla facciata della foto.
static func _volume(casa: Node3D, d: Dictionary) -> void:
	var p := _pianta(d)
	if Geometry2D.is_polygon_clockwise(p):
		p.reverse()
	var z: Array = d["z"]
	var z0 := float(z[0])
	var z1 := float(z[1])
	var muro := _colore(d, "muro", PIETRA)
	var tetto := _colore(d, "tetto", PIETRA)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in p.size():
		var q := p[i]
		var r := p[(i + 1) % p.size()]
		_quadro(st, Vector3(q.x, z0, -q.y), Vector3(r.x, z0, -r.y), Vector3(r.x, z1, -r.y), Vector3(q.x, z1, -q.y), muro)
	var tri := Geometry2D.triangulate_polygon(p)
	tri.reverse()                                                  # visto da sopra
	for i in tri:
		st.set_color(tetto)
		st.set_normal(Vector3.UP)
		st.set_uv(Vector2.ZERO)
		st.add_vertex(Vector3(p[i].x, z1, -p[i].y))
	var mat := StandardMaterial3D.new()
	mat.vertex_color_use_as_albedo = true
	mat.vertex_color_is_srgb = true
	mat.roughness = 0.95
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	_aggiungi(casa, st, mat, true)


# ---------------------------------------------------------------- toglie finestre, persiane e balconi vecchi

static func _sgombra(mappa: Node, muri: Array) -> void:
	var zone: Array = []                     # [dal mondo al telaio del muro, scatola nel telaio, scatola nel mondo]
	for m: Dictionary in muri:
		var togli := float(m.get("togli", 0.0))
		if togli <= 0.0:
			continue
		var t := _telaio(m)
		var z: Array = m["z"]
		var giu := 0.3 + float(m.get("giu", 0.0))
		var box := AABB(Vector3(-0.12, float(z[0]) - giu, -0.6), Vector3(_lungo(m) + 0.24, float(z[1]) - float(z[0]) + giu + 0.05 + float(m.get("su", 0.0)), 0.6 + togli))
		zone.append([t.affine_inverse(), box, t * box])
	for n in mappa.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		var salta := mi.mesh == null
		for s: String in TIENI:
			salta = salta or String(mi.name).begins_with(s)
		if salta:
			continue
		var mondo := mi.global_transform * mi.get_aabb()
		var mie: Array = []
		for z: Array in zone:
			if (z[2] as AABB).intersects(mondo):
				var al_muro: Transform3D = (z[0] as Transform3D) * mi.global_transform
				mie.append([al_muro, z[1]])
		if not mie.is_empty():
			_taglia(mi, mie)


## Rifà la mesh senza i triangoli che stanno per intero dentro una delle zone.
static func _taglia(mi: MeshInstance3D, zone: Array) -> void:
	var nuova := ArrayMesh.new()
	var tolti := 0
	for k in mi.mesh.get_surface_count():
		var arr := mi.mesh.surface_get_arrays(k)
		var pos: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
		var idx := _indici(arr)
		var dentro := PackedByteArray()
		dentro.resize(pos.size())
		for z: Array in zone:
			var t: Transform3D = z[0]
			var box: AABB = z[1]
			var p := t * pos
			for i in p.size():
				if box.has_point(p[i]):
					dentro[i] = 1
		var resto := PackedInt32Array()
		for i in range(0, idx.size(), 3):
			if dentro[idx[i]] + dentro[idx[i + 1]] + dentro[idx[i + 2]] == 3:
				tolti += 1
			else:
				resto.append_array([idx[i], idx[i + 1], idx[i + 2]])
		if resto.is_empty():
			continue
		arr[Mesh.ARRAY_INDEX] = resto
		nuova.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
		nuova.surface_set_material(nuova.get_surface_count() - 1, mi.get_active_material(k))
	if tolti > 0:
		mi.mesh = nuova


# ---------------------------------------------------------------- facciata nuova

static func _monta(casa: Node3D, m: Dictionary) -> void:
	var tex: Texture2D = load(CARTELLA + String(m["foto"]) + ".webp")
	if tex == null:
		return
	var nodo := Node3D.new()
	nodo.name = String(m["foto"])
	nodo.transform = _telaio(m)
	casa.add_child(nodo)
	var z: Array = m["z"]
	var z0 := float(z[0])
	var z1 := float(z[1])
	var fuori := float(m["stacco"])
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	_quadro(st, Vector3(0, z0, fuori), Vector3(_lungo(m), z0, fuori), Vector3(_lungo(m), z1, fuori), Vector3(0, z1, fuori), Color.WHITE)
	# col sole si illumina da sé (luce e ombre sono già nella foto). "tinta": lo stesso palazzo con un altro intonaco;
	# "trasparente": sagoma ritagliata (lo stemma con l'orologio)
	var tono := Color(Config.FACCIATE_LUCE, Config.FACCIATE_LUCE, Config.FACCIATE_LUCE) * _colore(m, "tinta", Color.WHITE)
	var mat := Materiali.foto(tex, tono.srgb_to_linear(), bool(m.get("trasparente", false)))
	_aggiungi(nodo, st, mat, false)

	st = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var ferro := _colore(m, "ferro", FERRO)
	var pietra := _colore(m, "pietra", PIETRA)
	for b: Dictionary in m.get("balconi", []):
		_balcone(st, b, fuori, ferro, pietra)
	for c: Dictionary in m.get("cornici", []):
		_cornice(st, c, _lungo(m), fuori, pietra)
	for s in m.get("pluviali", []):
		_scatola(st, Vector3(float(s) - 0.055, z0, fuori), Vector3(float(s) + 0.055, z1, fuori + 0.11), RAME)
	var colori := StandardMaterial3D.new()
	colori.vertex_color_use_as_albedo = true
	colori.vertex_color_is_srgb = true
	colori.roughness = 0.9
	if m.has("balconi") or m.has("pluviali") or m.has("cornici"):
		_aggiungi(nodo, st, colori, true)


static func _aggiungi(nodo: Node3D, st: SurfaceTool, mat: Material, ombra: bool) -> void:
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if ombra else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	nodo.add_child(mi)


static func _colore(m: Dictionary, chiave: String, base: Color) -> Color:
	var c: Array = m.get(chiave, [])
	return Color(float(c[0]), float(c[1]), float(c[2])) if c.size() == 3 else base


## Cornicione o marcapiano: due gradini di pietra che sporgono dal muro (agli spigoli sbordano, così si toccano).
static func _cornice(st: SurfaceTool, c: Dictionary, lungo: float, da: float, pietra: Color) -> void:
	var z := float(c["z"])
	var alta := float(c["alta"])
	var sporge := float(c["fuori"])
	var s: Array = c.get("s", [])
	var s0 := float(s[0]) if s.size() == 2 else 0.0
	var s1 := float(s[1]) if s.size() == 2 else lungo
	_scatola(st, Vector3(s0, z + alta * 0.45, da), Vector3(s1, z + alta, da + sporge), pietra)
	_scatola(st, Vector3(s0, z, da), Vector3(s1, z + alta * 0.45, da + sporge * 0.72), pietra.darkened(0.1))


## Soletta di pietra e ringhiera di ferro davanti a quella della foto.
static func _balcone(st: SurfaceTool, b: Dictionary, da: float, ferro: Color, pietra: Color) -> void:
	var s: Array = b["s"]
	var s0 := float(s[0])
	var s1 := float(s[1])
	var z := float(b["z"])
	var fine := da + float(b["fuori"])
	var alta := z + float(b["alta"])
	_scatola(st, Vector3(s0 - 0.04, z - 0.1, da), Vector3(s1 + 0.04, z, fine + 0.05), pietra)
	_scatola(st, Vector3(s0, z - 0.16, da), Vector3(s1, z - 0.1, fine - 0.03), pietra.darkened(0.12))
	for q in [z + 0.08, alta]:                                     # correnti
		_scatola(st, Vector3(s0, q - 0.015, fine - 0.03), Vector3(s1, q + 0.015, fine), ferro)
		for lato in [s0, s1 - 0.03]:
			_scatola(st, Vector3(lato, q - 0.015, da), Vector3(lato + 0.03, q + 0.015, fine), ferro)
	var n := maxi(2, int(round((s1 - s0) / 0.13)))
	for i in n + 1:
		var x := lerpf(s0, s1 - 0.016, float(i) / n)
		_scatola(st, Vector3(x, z, fine - 0.022), Vector3(x + 0.016, alta, fine - 0.006), ferro)
	var k := maxi(1, int(round(float(b["fuori"]) / 0.13)))
	for i in range(1, k):
		var y := lerpf(da, fine, float(i) / k)
		for lato in [s0 + 0.007, s1 - 0.023]:
			_scatola(st, Vector3(lato, z, y), Vector3(lato + 0.016, alta, y + 0.016), ferro)


## Tutti i balconi "balconate" in due mesh sole (solette e ringhiere): la ringhiera e' un'immagine coi buchi, non sbarre
## vere, cosi' un centinaio di balconi costa due disegni.
static func _balconate(casa: Node3D, muri: Array, ombre: Array) -> void:
	var pietre := SurfaceTool.new()
	var ferri := SurfaceTool.new()
	pietre.begin(Mesh.PRIMITIVE_TRIANGLES)
	ferri.begin(Mesh.PRIMITIVE_TRIANGLES)
	var quanti := 0
	for m: Dictionary in muri:
		var t := _telaio(m)
		var da := float(m["stacco"])
		for b: Dictionary in m.get("balconate", []):
			quanti += 1
			var s: Array = b["s"]
			var s0 := float(s[0])
			var s1 := float(s[1])
			var z := float(b["z"])
			var fine := da + float(b["fuori"])
			var alta := z + float(b["alta"])
			var pietra := _colore(b, "pietra", PIETRA)
			var suola := SurfaceTool.new()                         # nel telaio del muro, poi girata al suo posto
			suola.begin(Mesh.PRIMITIVE_TRIANGLES)
			_scatola(suola, Vector3(s0 - 0.04, z - 0.13, da), Vector3(s1 + 0.04, z, fine + 0.05), pietra)
			if b.has("fiori"):
				var x := s0 + 0.1
				var i := 0
				while x < s1 - 0.4:
					_scatola(suola, Vector3(x, alta - 0.12, fine + 0.01), Vector3(x + 0.36, alta + 0.14, fine + 0.2), FIORI[i % 4])
					x += 0.46
					i += 1
			pietre.append_from(suola.commit(), 0, t)
			var fascia := float(RINGHIERE.get(String(b["tipo"]), 0))
			var v := Vector2((fascia + 0.03) / 5.0, (fascia + 0.965) / 5.0)
			_telo(ferri, t, Vector3(s0, z, fine), Vector3(s1, z, fine), alta - z, v)
			_telo(ferri, t, Vector3(s0, z, da), Vector3(s0, z, fine), alta - z, v)
			_telo(ferri, t, Vector3(s1, z, fine), Vector3(s1, z, da), alta - z, v)
	for d: Dictionary in ombre:
		pietre.append_from(_dehors(_lungo(d), float((d["z"] as Array)[0])), 0, _telaio(d))
	if quanti == 0:
		return
	var colori := StandardMaterial3D.new()
	colori.vertex_color_use_as_albedo = true
	colori.vertex_color_is_srgb = true
	colori.roughness = 0.9
	_aggiungi(casa, pietre, colori, false)
	var ferro := StandardMaterial3D.new()
	ferro.albedo_texture = load(CARTELLA + "corso_ringhiere.webp")
	ferro.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	ferro.cull_mode = BaseMaterial3D.CULL_DISABLED
	ferro.roughness = 0.8
	ferro.metallic_specular = 0.2
	_aggiungi(casa, ferri, ferro, false)


## Un dehors: quattro ombrelloni bianchi quadrati, tavolini con le sedie e la siepe in vaso verso la strada.
static func _dehors(lungo: float, z: float) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var tela := Color(0.93, 0.91, 0.85)
	for i in 2:
		for k in 2:
			var c := Vector3(lungo * (0.25 + 0.5 * i), z, 1.3 + 2.75 * k)
			var r := 1.4
			var orlo := 2.45
			_scatola(st, c + Vector3(-0.035, 0, -0.035), c + Vector3(0.035, 3.05, 0.035), Color(0.32, 0.24, 0.17))
			var q := [Vector3(-r, orlo, r), Vector3(r, orlo, r), Vector3(r, orlo, -r), Vector3(-r, orlo, -r)]
			for n in 4:
				var a: Vector3 = c + q[n]
				var b: Vector3 = c + q[(n + 1) % 4]
				var cima := c + Vector3(0, 3.05, 0)
				var giu := Vector3(0, 0.2, 0)
				_quadro(st, a, b, cima, cima, tela)
				_quadro(st, b, a, cima, cima, tela.darkened(0.35))             # da sotto
				_quadro(st, a - giu, b - giu, b, a, tela.darkened(0.06))
				_quadro(st, b - giu, a - giu, a, b, tela.darkened(0.3))
			_scatola(st, c + Vector3(-0.85, 0.7, -0.35), c + Vector3(0.85, 0.75, 0.35), Color(0.36, 0.26, 0.19))
			for s in [-0.75, 0.6]:
				_scatola(st, c + Vector3(s, 0.0, -0.2), c + Vector3(s + 0.15, 0.7, 0.2), Color(0.2, 0.18, 0.17))
				for l in [-0.95, 0.55]:
					_scatola(st, c + Vector3(s - 0.1, 0.0, l), c + Vector3(s + 0.32, 0.45, l + 0.4), Color(0.55, 0.42, 0.3))
	var x := 0.1
	while x < lungo - 1.2:                                         # vasi con la siepe
		_scatola(st, Vector3(x, z, 5.45), Vector3(x + 1.2, z + 0.42, 5.8), Color(0.42, 0.4, 0.38))
		_scatola(st, Vector3(x + 0.05, z + 0.42, 5.5), Vector3(x + 1.15, z + 0.95, 5.75), Color(0.2, 0.33, 0.15))
		x += 1.65
	return st.commit()


## Un pezzo di ringhiera da `a` a `b` (piedi), alto `alta`: u = metri, v = la fascia dell'immagine.
static func _telo(st: SurfaceTool, t: Transform3D, a: Vector3, b: Vector3, alta: float, v: Vector2) -> void:
	var su := Vector3(0, alta, 0)
	var u := maxf(1.0, roundf(a.distance_to(b))) if a.distance_to(b) > 1.0 else a.distance_to(b)
	st.set_normal(t.basis * (b - a).cross(Vector3.UP).normalized())
	for p: Array in [[a, 0.0, v.y], [b + su, u, v.x], [b, u, v.y], [a, 0.0, v.y], [a + su, 0.0, v.x], [b + su, u, v.x]]:
		st.set_uv(Vector2(float(p[1]), float(p[2])))
		st.add_vertex(t * (p[0] as Vector3))


static func _scatola(st: SurfaceTool, a: Vector3, b: Vector3, col: Color) -> void:
	var p := func(i: int, j: int, k: int) -> Vector3: return Vector3(b.x if i else a.x, b.y if j else a.y, b.z if k else a.z)
	_quadro(st, p.call(0, 0, 1), p.call(1, 0, 1), p.call(1, 1, 1), p.call(0, 1, 1), col)      # davanti
	_quadro(st, p.call(0, 0, 0), p.call(0, 0, 1), p.call(0, 1, 1), p.call(0, 1, 0), col)      # sinistra
	_quadro(st, p.call(1, 0, 1), p.call(1, 0, 0), p.call(1, 1, 0), p.call(1, 1, 1), col)      # destra
	_quadro(st, p.call(0, 1, 1), p.call(1, 1, 1), p.call(1, 1, 0), p.call(0, 1, 0), col)      # sopra
	_quadro(st, p.call(0, 0, 0), p.call(1, 0, 0), p.call(1, 0, 1), p.call(0, 0, 1), col)      # sotto


## Rettangolo (basso-sx, basso-dx, alto-dx, alto-sx visto da fuori).
static func _quadro(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, d: Vector3, col: Color) -> void:
	var n := (b - a).cross(d - a).normalized()
	var v := [a, b, c, d]
	var uv := [Vector2(0, 1), Vector2(1, 1), Vector2(1, 0), Vector2(0, 0)]
	for i: int in [0, 2, 1, 0, 3, 2]:
		st.set_color(col)
		st.set_normal(n)
		st.set_uv(uv[i])
		st.add_vertex(v[i])
