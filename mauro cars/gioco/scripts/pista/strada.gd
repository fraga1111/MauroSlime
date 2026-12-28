extends RefCounted
## LA STRADA: asfalto vero e difetti (texture di tools/strada_texture.py, numeri in Config).
## - asfalto(): lo shader ASFALTO al posto della texture sola: grana in rilievo mescolata a due grandezze e macchie
##   larghe (niente effetto piastrella), scie più scure e lisce dove passano le ruote, sporco ai bordi, usura agli
##   incroci; le strisce bianche si consumano dove ci passano sopra.
## - difetti(): crepe, rattoppi, sigillature, buche, tombini, olio, frenate e sabbia, appoggiati al suolo come pezzi
##   sottili (pochi disegni: uno ogni CELLA metri). Sempre gli stessi per tutti (seme fisso). Di più a incroci,
##   fermate e curve; sulla pietra dei vicoli solo tombini, olio e sabbia.
## - buca(): quanto è fonda la buca sotto un punto; auto.gd ci fa ballare la carrozzeria.

const Config := preload("res://scripts/config.gd")
const Materiali := preload("res://scripts/pista/materiali.gd")
const DIR := "res://pista/"
const CELLA := 50.0
const NUOVO := {"strada": 0.0, "parcheggio": 0.0, "strisce": 1.0}      # materiale della mappa -> quanta vernice
const SEME := 2026

const ASFALTO := """
shader_type spatial;
render_mode cull_disabled;
uniform sampler2D grana : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D macchie : repeat_enable, filter_linear_mipmap;
uniform sampler2D usura : repeat_disable, filter_linear_mipmap;
uniform sampler2D citta : repeat_disable, filter_linear;
uniform vec4 rett;
uniform float vernice = 0.0;
varying vec3 w;
varying vec3 su;
#BAGNATO
void vertex() {
	w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	su = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	su *= su.y < 0.0 ? -1.0 : 1.0;
}
void fragment() {
	vec2 p = w.xz;
	vec3 m = texture(macchie, p / 47.0).rgb;
	vec3 m2 = texture(macchie, p.yx / 12.7).rgb;
	vec3 u = texture(usura, (p - rett.xy) / rett.zw).rgb;
	vec3 g = mix(texture(grana, p / 1.9).rgb, texture(grana, mat2(vec2(0.82, 0.57), vec2(-0.57, 0.82)) * p / 2.7).rgb,
			smoothstep(0.38, 0.62, m2.b));
	float vicino = 1.0 - smoothstep(12.0, 45.0, -VERTEX.z);
	vec3 c = vec3(0.069, 0.075, 0.085) * (1.0 + (m.r - 0.5) * 0.55 + (m2.g - 0.5) * 0.35);
	c *= mix(vec3(1.05, 1.0, 0.95), vec3(0.96, 1.0, 1.04), m.g);
	c *= mix(1.0, 1.0 + 0.5 * m2.r, u.b);                         // incroci: asfalto consumato, più chiaro a chiazze
	c *= 1.0 - 0.58 * u.r;                                         // scie delle ruote: gomma e grana lisciata
	c = mix(c, vec3(0.150, 0.145, 0.135), u.g * smoothstep(0.25, 0.8, m2.r) * 0.7);
	c *= 1.0 + (g.b - 0.5) * 2.4 * (1.0 - 0.45 * u.r);
	float ruvido = 0.93 - 0.30 * u.r + (m2.g - 0.5) * 0.12 + u.g * 0.06;
	if (vernice > 0.0) {
		float resta = smoothstep(-0.05, 0.22, 0.30 + (m2.r - 0.5) * 1.1 + (g.b - 0.5) * 1.0 - 0.34 * u.r - 0.12 * u.b);
		c = mix(c, vec3(0.60, 0.59, 0.55) * (0.85 + 0.3 * m2.g), resta * vernice);
		ruvido = mix(ruvido, 0.7, resta);
	}
	vec2 r = (g.rg - 0.5) * 2.0 * vicino * (1.0 - 0.5 * u.r);
	vec3 n = normalize(su + vec3(r.x, 0.0, -r.y));
	float spec = 0.3;
	float specchio;
	bagna(p, su, u.g * 0.5 + u.r * 0.25, vicino, c, ruvido, n, spec, specchio);
	METALLIC = specchio;
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	ALBEDO = c;
	ROUGHNESS = ruvido;
	SPECULAR = spec;
	AO = 1.0 - 0.75 * texture(citta, (p - rett.xy) / rett.zw).r;
	AO_LIGHT_AFFECT = 0.35;
}
"""

const DIFETTO := """
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled;
uniform sampler2D tavola : source_color, repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D rilievo : hint_normal, repeat_disable, filter_linear_mipmap;
global uniform float bagnato;
void vertex() {
	vec3 p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	VERTEX.y += 0.012 + distance(p, CAMERA_POSITION_WORLD) * 0.0007;      // da lontano un filo più su: non sfarfalla
}
void fragment() {
	vec4 t = texture(tavola, UV);
	vec3 r = texture(rilievo, UV).rgb;
	ALBEDO = t.rgb;
	ALPHA = t.a * COLOR.a;
	NORMAL_MAP = vec3(r.rg, 1.0);
	ALBEDO *= 1.0 - 0.45 * bagnato;
	ROUGHNESS = mix(r.b, 0.25, bagnato * 0.8);
	SPECULAR = 0.4;
}
"""

static var _grigi := {}
static var _pezzi: Array = []                # [MeshInstance3D, superficie, materiale nuovo]
static var _difetti: Array[MeshInstance3D] = []
static var _buche := {}                      # quadretto di 2 m -> [[centro (x, z), raggio, quanto fonda 0..1], ...]


static func _dati() -> Dictionary:
	var f := FileAccess.open(DIR + "strada.json", FileAccess.READ)
	return JSON.parse_string(f.get_as_text()) if f else {}


static func _shader(codice: String, tex: Dictionary) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = Materiali.codice(codice)
	for k: String in tex:
		m.set_shader_parameter(k, load(DIR + String(tex[k])))
	return m


## Prepara l'asfalto nuovo per i pezzi di strada della mappa (lo accende livello()).
static func asfalto(mappa: Node) -> void:
	_pezzi.clear()
	var d := _dati()
	if d.is_empty():
		return
	var r: Array = d["rett"]                                       # x est, y nord -> z = -nord
	var base := _shader(ASFALTO, {"grana": "strada_grana.png", "macchie": "strada_macchie.png", "usura": "strada_usura.webp", "citta": "citta_suolo.png"})
	base.set_shader_parameter("rett", Vector4(float(r[0]), -float(r[3]), float(r[2]) - float(r[0]), float(r[3]) - float(r[1])))
	var nuovi := {}
	for k: String in NUOVO:
		var m := base.duplicate() as ShaderMaterial
		m.set_shader_parameter("vernice", float(NUOVO[k]))
		nuovi[k] = m
	for n in mappa.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		if mi.mesh == null:
			continue
		for i in mi.mesh.get_surface_count():
			var mat := mi.mesh.surface_get_material(i)
			if mat and nuovi.has(mat.resource_name):
				_pezzi.append([mi, i, nuovi[mat.resource_name]])


## Preset BASSO: l'asfalto semplice di prima, ma grigio (il sole caldo lo faceva marrone). Costa come l'originale.
static func _vecchio(mi: MeshInstance3D, i: int) -> Material:
	var m := mi.mesh.surface_get_material(i) as BaseMaterial3D
	if m == null or not String(m.resource_name).begins_with("strada"):
		return null
	if not _grigi.has(m):
		var g := m.duplicate() as BaseMaterial3D
		g.albedo_color = m.albedo_color * Color(0.80, 0.90, 1.08)
		_grigi[m] = g
	return _grigi[m]


## Preset grafico: asfalto nuovo o vecchio, fin dove si vedono i difetti.
static func livello(nuovo: bool, lontano: float) -> void:
	for p: Array in _pezzi:
		if is_instance_valid(p[0]):
			(p[0] as MeshInstance3D).set_surface_override_material(int(p[1]), p[2] if nuovo else _vecchio(p[0], int(p[1])))
	for mi in _difetti:
		if is_instance_valid(mi):
			mi.visible = lontano > 0.0
			mi.visibility_range_end = lontano + CELLA / 2.0


## Quanto è fonda (0..1) la buca sotto questo punto.
static func buca(p: Vector3) -> float:
	var lista: Array = _buche.get(Vector2i(floori(p.x / 2.0), floori(p.z / 2.0)), [])
	for b: Array in lista:
		if (b[0] as Vector2).distance_squared_to(Vector2(p.x, p.z)) < float(b[1]) * float(b[1]):
			return float(b[2])
	return 0.0


# ---------------------------------------------------------------- difetti

## Riquadri della tavola 4 x 4 (tools/strada_texture.py)
const CREPE := [0, 1, 2]
const COCCODRILLO := 3
const RATTOPPI := [4, 5, 6]
const SIGILLO := 7
const BUCHE := [8, 9]
const TOMBINI := [10, 11]
const OLIO := [12, 13]
const FRENATA := 14
const SABBIA := 15


## I difetti di un quadrato di CELLA metri, in un pezzo solo.
class Cella:
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var t := PackedFloat32Array()
	var uv := PackedVector2Array()
	var c := PackedColorArray()
	var i := PackedInt32Array()


## Sparge i difetti lungo la pista. Da chiamare dopo pista.costruisci() (servono le quote e le collisioni del suolo).
static func difetti(pista: Node3D) -> void:
	_difetti.clear()
	_buche.clear()
	var d := _dati()
	if d.is_empty() or Config.DIFETTI_QUANTI <= 0.0:
		return
	var rnd := RandomNumberGenerator.new()
	rnd.seed = SEME
	var spazio := pista.get_world_3d().direct_space_state
	var pos: PackedVector3Array = pista.get("pos")
	var tang: PackedVector3Array = pista.get("tang")
	var sx: PackedFloat32Array = pista.get("sx")
	var dx: PackedFloat32Array = pista.get("dx")
	var curv: PackedFloat32Array = pista.get("curv")
	var n := pos.size()
	var punti: Array[Vector2] = []                                 # incroci e fermate
	for q: Array in (d["incroci"] as Array) + (d["fermate"] as Array):
		punti.append(Vector2(float(q[0]), -float(q[1])))
	var celle := {}
	var grossi: Array[Vector3] = []                                # rattoppi, buche e tombini non si accavallano
	var conta := {}
	var quanti := Config.DIFETTI_QUANTI

	var metti := func(nome: String, k: int, i: int, lat: float, gira: float, largo: float, lungo: float, forza: float) -> bool:
		var avanti := tang[i].rotated(Vector3.UP, gira)
		var destra := avanti.cross(Vector3.UP)
		var c := pos[i] - tang[i].cross(Vector3.UP) * lat           # lat > 0 = verso sinistra
		var grosso := nome in ["buca", "tombino", "rattoppo"]
		if grosso:
			for g in grossi:
				if g.distance_squared_to(c) < 16.0:
					return false
		var v: Array[Vector3] = []
		for r in 3:
			for s in 3:
				var p := c + destra * ((s - 1) * largo / 2.0) - avanti * ((r - 1) * lungo / 2.0)
				var q := PhysicsRayQueryParameters3D.create(p + Vector3.UP * 1.5, p + Vector3.DOWN * 1.5, Config.LAYER_SUOLO)
				var hit := spazio.intersect_ray(q)
				if hit.is_empty() or absf(float(hit["position"].y) - pos[i].y) > 0.7:
					return false
				if (nome != "olio" and nome != "sabbia" and nome != "tombino") and not _asfalto(_nome(hit)):
					return false                                    # niente crepe a metà sul marciapiede
				v.append(hit["position"])
		for h in v:                                                # a cavallo di un cordolo no
			if absf(h.y - (v[0].y + v[2].y + v[6].y + v[8].y) / 4.0) > 0.09:
				return false
		var chiave := Vector2i(floori(c.x / CELLA), floori(c.z / CELLA))
		if not celle.has(chiave):
			celle[chiave] = Cella.new()
		var cel: Cella = celle[chiave]
		var base := cel.v.size()
		var su := (v[2] - v[6]).cross(v[0] - v[8]).normalized()
		su *= 1.0 if su.y > 0.0 else -1.0
		for r in 3:
			for s in 3:
				cel.v.append(v[r * 3 + s])
				cel.n.append(su)
				cel.t.append_array([destra.x, destra.y, destra.z, 1.0])
				cel.uv.append(Vector2((k % 4 + s / 2.0) / 4.0, (k / 4 + r / 2.0) / 4.0))
				cel.c.append(Color(1, 1, 1, forza))
		for r in 2:
			for s in 2:
				var a := base + r * 3 + s
				cel.i.append_array([a, a + 1, a + 3, a + 1, a + 4, a + 3])
		if grosso:
			grossi.append(c)
		conta[nome] = int(conta.get(nome, 0)) + 1
		if nome == "buca" or nome == "tombino":
			var raggio := (largo + lungo) / 4.0 * (0.62 if nome == "buca" else 0.6)
			var b := [Vector2(c.x, c.z), raggio, clampf(raggio * 1.7, 0.5, 1.0) if nome == "buca" else 0.16]
			for qx in range(floori((c.x - raggio) / 2.0), floori((c.x + raggio) / 2.0) + 1):
				for qz in range(floori((c.z - raggio) / 2.0), floori((c.z + raggio) / 2.0) + 1):
					if not _buche.has(Vector2i(qx, qz)):
						_buche[Vector2i(qx, qz)] = []
					(_buche[Vector2i(qx, qz)] as Array).append(b)
		return true

	var salto := 0                                                 # punti da lasciare liberi dopo una frenata
	for i in range(0, n, 2):                                       # ogni 4 metri
		if _su_rampa(pista, pos[i]):
			continue
		var suolo := _suolo(spazio, pos[i])
		var asf := _asfalto(suolo)
		var usura := clampf(curv[i] * 9.0, 0.0, 0.7)
		for q in punti:
			usura = maxf(usura, exp(-q.distance_squared_to(Vector2(pos[i].x, pos[i].z)) / 260.0))
		var a := -dx[i] + 0.9
		var b := sx[i] - 0.9
		if b - a < 1.0:
			continue
		var ovunque := func() -> float: return rnd.randf_range(a, b)
		var partenza := i < 8 or i > n - 30                        # griglia: niente buche né rattoppi sotto le scritte
		if asf:
			if rnd.randf() < (0.42 + 0.5 * usura) * quanti:
				metti.call("crepa", CREPE[rnd.randi() % 3], i, ovunque.call(), rnd.randf_range(-0.5, 0.5) + (PI / 2 if rnd.randf() < 0.3 else 0.0),
						rnd.randf_range(1.8, 3.2), rnd.randf_range(2.6, 5.0), rnd.randf_range(0.7, 1.0))
			if rnd.randf() < (0.09 + 0.32 * usura) * quanti:
				metti.call("coccodrillo", COCCODRILLO, i, ovunque.call(), rnd.randf_range(-3.1, 3.1), rnd.randf_range(1.8, 3.4), rnd.randf_range(2.0, 3.8), 0.9)
			if not partenza and rnd.randf() < (0.14 + 0.2 * usura) * quanti:
				metti.call("rattoppo", RATTOPPI[rnd.randi() % 3], i, ovunque.call(), rnd.randf_range(-0.05, 0.05), rnd.randf_range(1.6, 3.4), rnd.randf_range(2.0, 5.0), rnd.randf_range(0.75, 1.0))
			if rnd.randf() < 0.10 * quanti:
				metti.call("sigillo", SIGILLO, i, ovunque.call(), rnd.randf_range(-0.1, 0.1) + (PI / 2 if rnd.randf() < 0.35 else 0.0), rnd.randf_range(0.8, 1.2), rnd.randf_range(3.0, 5.0), 0.85)
			if not partenza and rnd.randf() < 4.0 / Config.BUCHE_OGNI * (1.0 + 1.6 * usura) * quanti:
				var g := rnd.randf_range(0.8, 1.7)
				metti.call("buca", BUCHE[rnd.randi() % 2], i, ovunque.call(), rnd.randf_range(-3.1, 3.1), g, g * rnd.randf_range(0.9, 1.2), 1.0)
			# frenate: prima delle curve strette e agli incroci
			salto -= 1
			var davanti := curv[(i + 9) % n]
			if salto <= 0 and (davanti > 0.035 and rnd.randf() < 0.5 or usura > 0.6 and rnd.randf() < 0.15):
				if metti.call("frenata", FRENATA, i, ovunque.call(), rnd.randf_range(-0.06, 0.06), 2.3, rnd.randf_range(5.0, 9.0), rnd.randf_range(0.5, 0.9)):
					salto = 2
		if rnd.randf() < 4.0 / Config.TOMBINI_OGNI:
			metti.call("tombino", TOMBINI[rnd.randi() % 2], i, ovunque.call() * 0.6, 0.0, 1.05, 1.05, 1.0)
		if rnd.randf() < (0.05 + 0.16 * usura + (0.2 if partenza else 0.0)) * quanti:
			var g2 := rnd.randf_range(0.9, 2.2)
			metti.call("olio", OLIO[rnd.randi() % 2], i, ovunque.call() * 0.7, rnd.randf_range(-3.1, 3.1), g2, g2, rnd.randf_range(0.5, 1.0) * (1.0 if asf else 0.7))
		for lato: float in [1.0, -1.0]:                            # sabbia e polvere contro le transenne
			if rnd.randf() < 0.24 * quanti:
				var larga := rnd.randf_range(1.0, 1.8)
				metti.call("sabbia", SABBIA, i, (sx[i] if lato > 0.0 else -dx[i]) - lato * larga * 0.45, 0.0 if rnd.randf() < 0.5 else PI, larga, rnd.randf_range(2.5, 4.5), rnd.randf_range(0.5, 0.95))

	var mat := _shader(DIFETTO, {"tavola": "difetti.png", "rilievo": "difetti_rilievo.png"})
	mat.render_priority = -1                                       # sotto i segni delle gomme
	for k: Vector2i in celle:
		var cel: Cella = celle[k]
		var arr := []
		arr.resize(Mesh.ARRAY_MAX)
		arr[Mesh.ARRAY_VERTEX] = cel.v
		arr[Mesh.ARRAY_NORMAL] = cel.n
		arr[Mesh.ARRAY_TANGENT] = cel.t
		arr[Mesh.ARRAY_TEX_UV] = cel.uv
		arr[Mesh.ARRAY_COLOR] = cel.c
		arr[Mesh.ARRAY_INDEX] = cel.i
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
		mesh.surface_set_material(0, mat)
		var mi := MeshInstance3D.new()
		mi.name = "Difetti"
		mi.mesh = mesh
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		pista.add_child(mi)
		_difetti.append(mi)
	print("strada: ", conta, " in ", celle.size(), " pezzi")
	if "--dove" in OS.get_cmdline_user_args():                     # per le foto: prime buche e tombini, x est, y nord
		for g in grossi.slice(0, 60):
			print("grosso %.1f,%.1f buca %.2f" % [g.x, -g.z, buca(g)])


static func _su_rampa(pista: Node3D, p: Vector3) -> bool:
	for s: Array in pista.get("salti"):
		var c := ((s[0] as Vector3) + (s[1] as Vector3)) / 2.0
		if Vector2(p.x - c.x, p.z - c.z).length() < float(s[3]) + 6.0:
			return true
	return false


## Nome del pezzo di mappa sotto un punto (vedi mappa.gd: meta "suolo").
static func _suolo(spazio: PhysicsDirectSpaceState3D, p: Vector3) -> String:
	var hit := spazio.intersect_ray(PhysicsRayQueryParameters3D.create(p + Vector3.UP * 1.5, p + Vector3.DOWN * 1.5, Config.LAYER_SUOLO))
	return "" if hit.is_empty() else _nome(hit)


static func _asfalto(nome: String) -> bool:
	return nome.begins_with("strada") and not nome.contains("basolato") or nome.begins_with("parcheggio")


static func _nome(hit: Dictionary) -> String:
	var corpo := hit["collider"] as CollisionObject3D
	var forma := corpo.shape_owner_get_owner(corpo.shape_find_owner(int(hit["shape"])))
	return String(forma.get_meta("suolo", "")) if forma else ""

## Alla chiusura del gioco (main.gd _exit_tree): quello che resta nelle variabili statiche va lasciato PRIMA che si spenga
## il motore grafico, se no ogni tanto il gioco va in errore mentre si chiude.
static func libera() -> void:
	_grigi.clear()
	_pezzi.clear()
	_difetti.clear()
