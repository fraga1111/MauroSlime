extends RefCounted
## LA CITTÀ VISSUTA lungo la pista, tutta da codice e sempre uguale per tutti (SEME): cavi tra un palazzo e l'altro e
## lungo i muri, cassonetti coi sacchi, cartelli stradali un po' storti, manifesti strappati, foglie e cartacce contro
## le transenne. Tutto fuori dalla carreggiata e senza collisioni: la guida non cambia. Pochi disegni: un pezzo solo
## per tipo (MultiMesh), i cavi a pezzi di CAVI_PEZZO metri. Quanto: Config.VISSUTO; fin dove si vede: preset GRAFICA.

const Config := preload("res://scripts/config.gd")
const SEME := 1987
const CAVI_PEZZO := 90.0
const NJ := 0.62                          # quanto è larga la transenna

const MANIFESTO := """
shader_type spatial;
render_mode cull_disabled;
global uniform float bagnato;
uniform float lontano = 90.0;
varying vec4 h;
void vertex() {
	h = INSTANCE_CUSTOM;
	VERTEX *= step(distance(MODEL_MATRIX[3].xyz, CAMERA_POSITION_WORLD), lontano);
}
float caso(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
float liscio(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(caso(i), caso(i + vec2(1, 0)), f.x), mix(caso(i + vec2(0, 1)), caso(i + vec2(1, 1)), f.x), f.y);
}
void fragment() {
	vec2 p = UV;
	float strappo = liscio(p * 5.0 + h.x * 90.0) * 0.6 + liscio(p * 17.0 + h.y * 50.0) * 0.4;
	float bordo = min(min(p.x, 1.0 - p.x), min(p.y, 1.0 - p.y)) * 5.0;
	ALPHA = step(0.30 + 0.25 * h.w, strappo + min(bordo, 0.35) + 0.12);
	ALPHA_SCISSOR_THRESHOLD = 0.5;
	vec3 a = 0.5 + 0.5 * cos(6.283 * (h.x + vec3(0.0, 0.33, 0.67)));
	vec3 c = mix(vec3(0.75, 0.72, 0.64), a * vec3(0.8, 0.6, 0.5), step(0.35, h.y));
	c = mix(c, vec3(0.08), step(0.10, p.x) * step(p.x, 0.90) * step(0.12, p.y) * step(p.y, 0.12 + 0.12 * h.z + 0.05));
	float riga = step(0.5, fract(p.y * 16.0)) * step(0.62, p.y) * step(p.y, 0.92) * step(0.12, p.x) * step(p.x, 0.5 + 0.4 * caso(vec2(floor(p.y * 16.0), h.z)));
	c = mix(c, c * 0.25, riga);
	c = mix(c, 1.0 - a, step(length((p - vec2(0.5, 0.44)) * vec2(1.0, 1.4)), 0.17) * step(0.4, h.z));
	c *= 0.65 + 0.4 * liscio(p * 9.0 + 3.0);
	ALBEDO = c * 0.62 * (1.0 - 0.35 * bagnato);
	ROUGHNESS = 0.85;
	SPECULAR = 0.2;
}
"""

const FOGLIA := """
shader_type spatial;
render_mode cull_disabled;
global uniform float bagnato;
uniform float lontano = 45.0;
varying vec4 h;
void vertex() {
	h = INSTANCE_CUSTOM;
	float d = distance(MODEL_MATRIX[3].xyz, CAMERA_POSITION_WORLD);
	VERTEX *= step(d, lontano);
	VERTEX.y += (abs(VERTEX.x) * 0.35 + 0.012) * (1.0 - 0.7 * bagnato);
}
void fragment() {
	vec2 p = (UV - 0.5) * 2.0;
	float carta = step(0.88, h.x);
	float forma = mix(1.0 - length(vec2(p.x * (1.3 + 0.8 * abs(p.y)), p.y)), 0.9 - max(abs(p.x) * (1.0 + 0.2 * p.y), abs(p.y)), carta);
	ALPHA = step(0.0, forma);
	ALPHA_SCISSOR_THRESHOLD = 0.5;
	vec3 c = mix(vec3(0.20, 0.115, 0.035), vec3(0.30, 0.21, 0.05), h.y);
	c = mix(c, vec3(0.10, 0.12, 0.03), step(0.75, h.z));
	c *= 1.0 - 0.35 * smoothstep(0.12, 0.0, abs(p.x));
	c = mix(c, vec3(0.55, 0.54, 0.50), carta);
	ALBEDO = c * (1.0 - 0.45 * bagnato);
	ROUGHNESS = mix(0.85, 0.35, bagnato);
	SPECULAR = 0.3;
}
"""

## Cartelli: 0 divieto di sosta, 1 senso vietato, 2 pericolo, 3 direzione obbligatoria.
const CARTELLO := """
shader_type spatial;
render_mode cull_disabled;
varying vec4 h;
void vertex() { h = INSTANCE_CUSTOM; }
void fragment() {
	vec2 p = (UV - 0.5) * 2.0;
	p.x *= FRONT_FACING ? 1.0 : -1.0;
	float r = length(p);
	float tipo = floor(h.x * 4.0);
	float fuori = r - 0.97;
	vec3 c;
	if (tipo < 1.0) {
		c = vec3(0.02, 0.09, 0.42);
		c = mix(c, vec3(0.55, 0.02, 0.02), max(step(0.72, r), step(abs(p.x - p.y) * 0.707, 0.11)));
	} else if (tipo < 2.0) {
		c = mix(vec3(0.58, 0.02, 0.02), vec3(0.75), step(abs(p.x), 0.68) * step(abs(p.y), 0.16));
	} else if (tipo < 3.0) {
		float t = max(abs(p.x) * 0.866 - p.y * 0.5, p.y) - 0.45;
		fuori = t;
		c = mix(vec3(0.75), vec3(0.58, 0.02, 0.02), step(-0.15, t));
		c = mix(c, vec3(0.02), step(abs(p.x), 0.06) * step(-0.38, p.y) * step(p.y, 0.24) * step(0.06, abs(p.y - 0.10)));
	} else {
		c = mix(vec3(0.02, 0.09, 0.42), vec3(0.75), step(abs(p.y), 0.12) * step(abs(p.x), 0.55) + step(abs(p.y) + (p.x - 0.62), 0.0) * step(0.2, p.x) * step(abs(p.y), 0.42));
		c = mix(c, vec3(0.75), step(0.90, r));
	}
	if (!FRONT_FACING) { c = vec3(0.30); }
	ALPHA = step(fuori, 0.0);
	ALPHA_SCISSOR_THRESHOLD = 0.5;
	float sporco = fract(sin(dot(floor(p * 9.0) + h.yz * 30.0, vec2(12.9, 78.2))) * 43758.5);
	ALBEDO = c * (0.72 + 0.12 * sporco) * (0.8 + 0.2 * h.y);
	ROUGHNESS = 0.45;
}
"""

static var _tutto: Node3D
static var _a_distanza: Array[ShaderMaterial] = []
static var _pezzi: Array[GeometryInstance3D] = []


static func livello(lontano: float) -> void:
	if is_instance_valid(_tutto):
		_tutto.visible = lontano > 0.0
		for m in _a_distanza:
			m.set_shader_parameter("lontano", lontano * float(m.get_meta("parte")))
		for g in _pezzi:
			g.visibility_range_end = lontano + CAVI_PEZZO / 2.0


static func costruisci(pista: Node3D) -> void:
	var rnd := RandomNumberGenerator.new()
	rnd.seed = SEME
	_tutto = Node3D.new()
	_tutto.name = "Vissuto"
	pista.add_child(_tutto)
	_a_distanza.clear()
	_pezzi.clear()
	var spazio := pista.get_world_3d().direct_space_state
	var foto := _muri_foto()
	var pos: PackedVector3Array = pista.get("pos")
	var tang: PackedVector3Array = pista.get("tang")
	var largo := {1.0: pista.get("sx"), -1.0: pista.get("dx")}
	var cavi := {}
	var manifesti: Array[Transform3D] = []
	var foglie: Array[Transform3D] = []
	var bidoni: Array[Transform3D] = []
	var coperchi: Array[Transform3D] = []
	var colori_b: Array[Color] = []
	var sacchi: Array[Transform3D] = []
	var pali: Array[Transform3D] = []
	var cartelli: Array[Transform3D] = []
	var ultimo_cavo := -99.0
	var ultimo_bidone := -60.0
	var ultimo_palo := {1.0: -20.0, -1.0: 0.0}
	var prima := {1.0: Vector3.INF, -1.0: Vector3.INF}         # ultimo punto del cavo lungo il muro
	var q := Config.VISSUTO
	for i in range(0, pos.size(), 2):
		var m := i * 2.0
		var p := pos[i]
		var colpi := {}
		for lato: float in [1.0, -1.0]:
			var s := -tang[i].cross(Vector3.UP) * lato           # verso il lato
			var w := float(largo[lato][i])
			var hit := _muro(spazio, p + Vector3.UP * 3.4, s, 22.0)
			var dal_muro := float(hit.get("d", 99.0))
			colpi[lato] = hit
			# foglie e cartacce: contro la transenna, di qua e di là
			for k in 7:
				if rnd.randf() > 0.8 * q:
					continue
				var dentro := rnd.randf() < 0.7
				var f := p + s * (w - 0.1 - absf(rnd.randfn(0.0, 0.55)) if dentro else w + NJ + absf(rnd.randfn(0.0, 0.5))) + tang[i] * rnd.randf_range(-2.0, 2.0)
				var y := _terra(spazio, f, p.y)
				if y < -900.0:
					continue
				var g := rnd.randf_range(0.05, 0.12)
				foglie.append(Transform3D(Basis(Vector3.UP, rnd.randf() * TAU).scaled(Vector3(g, 1.0, g * 1.5)), Vector3(f.x, y + 0.012, f.z)))
			if hit.is_empty():
				prima[lato] = Vector3.INF
			else:
				var n: Vector3 = hit["n"]
				var punto: Vector3 = hit["p"]
				# cavo lungo il muro (grigio, a 3,4 m, con la pancia tra un gancio e l'altro)
				var c := punto + n * 0.05 + Vector3.UP * 0.25 * sin(m * 0.05)
				var prec: Vector3 = prima[lato]
				if prec != Vector3.INF and prec.distance_to(c) < 7.0 and absf((c - prec).normalized().dot(n)) < 0.08 and not _su_foto(foto, punto):
					_cavo(cavi, prec, c, 0.05, 0.016)
				prima[lato] = c
				# manifesti: gruppetti di 2-4
				if rnd.randf() < 0.07 * q and not _su_foto(foto, punto):
					var lungo := n.cross(Vector3.UP).normalized()
					for k in rnd.randi_range(2, 4):
						var dove := punto + lungo * (k * 0.78 - 1.0)
						dove.y = p.y + 1.75 + rnd.randf_range(-0.12, 0.12)
						var h2 := _muro(spazio, dove + n * 1.0, -n, 1.3)
						if h2.is_empty() or (h2["n"] as Vector3).dot(n) < 0.98:
							continue
						var b := Basis(-lungo, Vector3.UP, n).rotated(n, rnd.randf_range(-0.05, 0.05))
						manifesti.append(Transform3D(b.scaled_local(Vector3(0.7, 1.0, 1.0)), (h2["p"] as Vector3) + n * 0.035))
			# cassonetti contro il muro, se tra transenna e palazzo c'è posto
			if m - ultimo_bidone > 85.0 / maxf(q, 0.1) and dal_muro - w - NJ > 2.0 and dal_muro - w < 9.0 and rnd.randf() < 0.4:
				var quanti := rnd.randi_range(2, 4)
				var messi := 0
				for k in quanti:
					var c := p + s * (w + NJ + 0.75) + tang[i] * (k * 1.32)
					var y := _terra(spazio, c, p.y)
					if y < -900.0 or _muro(spazio, c + Vector3.UP - s * 0.8, s, 1.7).size() > 0:
						continue
					var b := Basis.looking_at(s, Vector3.UP).rotated(Vector3.UP, rnd.randf_range(-0.12, 0.12))
					bidoni.append(Transform3D(b, Vector3(c.x, y + 0.62, c.z)))
					coperchi.append(Transform3D(b.rotated(b.x, rnd.randf_range(-0.05, 0.22)), Vector3(c.x, y + 1.18, c.z)))
					colori_b.append([Color(0.05, 0.16, 0.08), Color(0.42, 0.33, 0.03), Color(0.04, 0.10, 0.27), Color(0.13, 0.13, 0.14)][(k + messi) % 4])
					messi += 1
					for j in rnd.randi_range(0, 2):
						var t := c + tang[i] * rnd.randf_range(-0.7, 0.7) - s * rnd.randf_range(0.45, 0.6)
						sacchi.append(Transform3D(Basis(Vector3.UP, rnd.randf() * TAU).scaled(Vector3(0.5, 0.42, 0.42) * rnd.randf_range(0.7, 1.1)), Vector3(t.x, y + 0.15, t.z)))
				if messi > 0:
					ultimo_bidone = m
			# cartelli stradali storti, subito dietro la transenna
			if m - float(ultimo_palo[lato]) > 62.0 / maxf(q, 0.1) and dal_muro - w > 1.3 and w > 2.5 and rnd.randf() < 0.35:
				var c := p + s * (w + NJ + 0.35)
				var y := _terra(spazio, c, p.y)
				if y > -900.0:
					var storto := Basis(Vector3(rnd.randf_range(-1, 1), 0, rnd.randf_range(-1, 1)).normalized(), rnd.randf_range(0.02, 0.17))
					var gira := Basis.looking_at(tang[i].rotated(Vector3.UP, rnd.randf_range(-0.25, 0.25)), Vector3.UP)
					var piede := Vector3(c.x, y, c.z)
					pali.append(Transform3D(storto, piede + storto * Vector3(0, 1.3, 0)))
					cartelli.append(Transform3D((storto * gira).scaled_local(Vector3.ONE * 0.62), piede + storto * (Vector3(0, 2.32, 0) - tang[i] * 0.045)))
					ultimo_palo[lato] = m
		# cavi da un palazzo all'altro (strade strette)
		if m - ultimo_cavo > 17.0 / maxf(q, 0.1) and not (colpi[1.0] as Dictionary).is_empty() and not (colpi[-1.0] as Dictionary).is_empty() \
				and float(colpi[1.0]["d"]) + float(colpi[-1.0]["d"]) < 21.0 and rnd.randf() < 0.5:
			var alto := rnd.randf_range(6.4, 9.5)
			var s := -tang[i].cross(Vector3.UP).rotated(Vector3.UP, rnd.randf_range(-0.35, 0.35))
			var a := _muro(spazio, p + Vector3.UP * alto, s, 16.0)
			var b := _muro(spazio, p + Vector3.UP * (alto + rnd.randf_range(-0.8, 0.8)), -s, 16.0)
			if not a.is_empty() and not b.is_empty():
				for k in rnd.randi_range(1, 3):
					var d := tang[i] * k * 0.12 + Vector3.UP * k * 0.1
					_cavo(cavi, (a["p"] as Vector3) + d, (b["p"] as Vector3) + d, rnd.randf_range(0.35, 0.8), 0.018)
				ultimo_cavo = m
	var nero := StandardMaterial3D.new()
	nero.albedo_color = Color(0.06, 0.06, 0.065)
	nero.roughness = 0.8
	for k: Vector2i in cavi:
		var st: SurfaceTool = cavi[k]
		var mi := MeshInstance3D.new()
		mi.mesh = st.commit()
		mi.material_override = nero
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_tutto.add_child(mi)
		_pezzi.append(mi)
	var quad := QuadMesh.new()
	_multi("Manifesti", manifesti, quad, _shader(MANIFESTO, 1.0), rnd)
	var foglia := PlaneMesh.new()
	foglia.size = Vector2.ONE
	_multi("Foglie", foglie, foglia, _shader(FOGLIA, 0.5), rnd)
	_multi("Cartelli", cartelli, quad.duplicate(), _shader(CARTELLO, 0.0), rnd)
	var palo := CylinderMesh.new()
	palo.top_radius = 0.03
	palo.bottom_radius = 0.03
	palo.height = 2.7
	palo.radial_segments = 8
	_multi("Pali", pali, palo, _tinta(Color(0.42, 0.43, 0.44), 0.5), rnd)
	var cassa := BoxMesh.new()
	cassa.size = Vector3(1.22, 1.05, 0.95)
	_multi("Cassonetti", bidoni, cassa, _tinta(Color.WHITE, 0.55), rnd, colori_b)
	var coperchio := BoxMesh.new()
	coperchio.size = Vector3(1.28, 0.10, 1.02)
	_multi("Coperchi", coperchi, coperchio, _tinta(Color(0.10, 0.10, 0.11), 0.5), rnd)
	var sacco := SphereMesh.new()
	sacco.radius = 0.5
	sacco.height = 1.0
	sacco.radial_segments = 10
	sacco.rings = 6
	_multi("Sacchi", sacchi, sacco, _tinta(Color(0.035, 0.035, 0.04), 0.35), rnd)
	print("vissuto: %d foglie, %d manifesti, %d cassonetti, %d cartelli, cavi in %d pezzi" % [foglie.size(), manifesti.size(), bidoni.size(), cartelli.size(), cavi.size()])


static func _tinta(c: Color, ruvido: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.vertex_color_use_as_albedo = true
	m.roughness = ruvido
	return m


static func _shader(codice: String, parte: float) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = Shader.new()
	m.shader.code = codice
	if parte > 0.0:
		m.set_meta("parte", parte)
		_a_distanza.append(m)
	return m


static func _multi(nome: String, dove: Array[Transform3D], mesh: PrimitiveMesh, mat: Material, rnd: RandomNumberGenerator, colori: Array[Color] = []) -> void:
	if dove.is_empty():
		return
	mesh.material = mat
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.use_colors = true
	mm.mesh = mesh
	mm.instance_count = dove.size()
	for i in dove.size():
		mm.set_instance_transform(i, dove[i])
		mm.set_instance_custom_data(i, Color(rnd.randf(), rnd.randf(), rnd.randf(), rnd.randf()))
		mm.set_instance_color(i, colori[i] if i < colori.size() else Color.WHITE)
	var mi := MultiMeshInstance3D.new()
	mi.name = nome
	mi.multimesh = mm
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if nome in ["Cassonetti", "Cartelli", "Pali"] \
			else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_tutto.add_child(mi)


## Un cavo che pende: sei tratti, sezione a triangolo.
static func _cavo(cavi: Dictionary, a: Vector3, b: Vector3, pancia: float, raggio: float) -> void:
	var c := (a + b) / 2.0
	var chiave := Vector2i(floori(c.x / CAVI_PEZZO), floori(c.z / CAVI_PEZZO))
	if not cavi.has(chiave):
		var nuovo := SurfaceTool.new()
		nuovo.begin(Mesh.PRIMITIVE_TRIANGLES)
		cavi[chiave] = nuovo
	var st: SurfaceTool = cavi[chiave]
	var lato := (b - a).cross(Vector3.UP).normalized()
	var tratti := 7 if pancia > 0.2 else 2
	for i in tratti:
		var t0 := float(i) / tratti
		var t1 := float(i + 1) / tratti
		var p0 := a.lerp(b, t0) + Vector3.DOWN * pancia * 4.0 * t0 * (1.0 - t0)
		var p1 := a.lerp(b, t1) + Vector3.DOWN * pancia * 4.0 * t1 * (1.0 - t1)
		var giro := [Vector3.UP * raggio, lato * raggio - Vector3.UP * raggio * 0.5, -lato * raggio - Vector3.UP * raggio * 0.5]
		for k in 3:
			var u: Vector3 = giro[k]
			var v: Vector3 = giro[(k + 1) % 3]
			for w: Array in [[p0 + u, u], [p1 + u, u], [p0 + v, v], [p0 + v, v], [p1 + u, u], [p1 + v, v]]:
				st.set_normal((w[1] as Vector3).normalized())
				st.add_vertex(w[0])


static func _muro(spazio: PhysicsDirectSpaceState3D, da: Vector3, verso: Vector3, lungo: float) -> Dictionary:
	var hit := spazio.intersect_ray(PhysicsRayQueryParameters3D.create(da, da + verso * lungo, Config.LAYER_PALAZZI))
	if hit.is_empty() or absf((hit["normal"] as Vector3).y) > 0.2:
		return {}
	var n: Vector3 = hit["normal"]
	n = Vector3(n.x, 0, n.z).normalized()
	n *= 1.0 if n.dot(verso) < 0.0 else -1.0
	return {"p": hit["position"], "n": n, "d": da.distance_to(hit["position"])}


static func _terra(spazio: PhysicsDirectSpaceState3D, p: Vector3, y: float) -> float:
	var hit := spazio.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(p.x, y + 1.2, p.z), Vector3(p.x, y - 1.0, p.z), Config.LAYER_SUOLO))
	return float((hit["position"] as Vector3).y) if hit else -999.0


## Muri dove c'è una facciata dalla foto: lì niente manifesti né cavi (coprirebbero finestre e insegne vere).
static func _muri_foto() -> Array:
	var out := []
	var f := FileAccess.open("res://facciate/facciate.json", FileAccess.READ)
	if f:
		for m: Dictionary in (JSON.parse_string(f.get_as_text()) as Dictionary)["muri"]:
			out.append([Vector2(float(m["a"][0]), -float(m["a"][1])), Vector2(float(m["b"][0]), -float(m["b"][1]))])
	return out


static func _su_foto(foto: Array, p: Vector3) -> bool:
	var q := Vector2(p.x, p.z)
	for s: Array in foto:
		if Geometry2D.get_closest_point_to_segment(q, s[0], s[1]).distance_squared_to(q) < 9.0:
			return true
	return false

## Alla chiusura del gioco (main.gd _exit_tree): quello che resta nelle variabili statiche va lasciato PRIMA che si spenga
## il motore grafico, se no ogni tanto il gioco va in errore mentre si chiude.
static func libera() -> void:
	_tutto = null
	_a_distanza.clear()
	_pezzi.clear()
