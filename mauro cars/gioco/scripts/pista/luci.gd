extends Node3D
## LE LUCI DELLA CITTÀ quando è buio (atmosfera "notte" > 0): lampioni e finestre accese, dai punti di
## pista/citta.json (tools/citta_viva.py li legge dalla mappa).
## Le lampade vere costano: solo le più vicine alla telecamera sono luci (preset GRAFICA, "lampade"); tutte le altre
## sono finte ma si vedono uguale: alone nella foschia, cono di luce, macchia chiara a terra.
## Dove la mappa non ha lampioni (vicoli, Corso, Murat) ce ne sono di appesi a un cavo tra i palazzi, come in centro a
## Bari, o a un braccio sul muro: Config.LANTERNE_OGNI.

const Config := preload("res://scripts/config.gd")
const Vissuto := preload("res://scripts/pista/vissuto.gd")
const FILE := "res://pista/citta.json"
const CALDA := Color(1.0, 0.66, 0.34)
const LONTANA := 48.0                       # metri: oltre, la luce vera è spenta e resta la macchia finta

const ALONE := """
shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
global uniform float notte;
uniform vec3 colore : source_color = vec3(1.0);
void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	float d = distance(o, CAMERA_POSITION_WORLD);
	float g = length(MODEL_MATRIX[0].xyz) * (1.0 + d * 0.006);
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0] * g, INV_VIEW_MATRIX[1] * g, INV_VIEW_MATRIX[2] * g, MODEL_MATRIX[3]);
	COLOR.a = exp(-d / 170.0);
}
void fragment() {
	float r = length(UV - 0.5) * 2.0;
	float a = pow(max(1.0 - r, 0.0), 2.6) * 0.42 + smoothstep(0.16, 0.02, r) * 1.6;
	ALBEDO = colore * a * notte * COLOR.a;
}
"""
const CONO := """
shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
global uniform float notte;
uniform vec3 colore : source_color = vec3(1.0);
uniform float forza = 0.10;
varying float lon;
void vertex() { lon = exp(-distance((MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz, CAMERA_POSITION_WORLD) / 90.0); }
void fragment() {
	float bordo = pow(abs(dot(normalize(NORMAL), normalize(VIEW))), 1.6);
	ALBEDO = colore * bordo * pow(1.0 - UV.y * 2.0, 1.5) * forza * notte * lon;
}
"""
const MACCHIA := """
shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled;
global uniform float notte;
uniform vec3 colore : source_color = vec3(1.0);
uniform float vicino = 40.0;
uniform float forza = 0.16;
varying float k;
void vertex() {
	vec3 p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float d = distance(MODEL_MATRIX[3].xyz, CAMERA_POSITION_WORLD);
	k = smoothstep(vicino * 0.6, vicino, d) * exp(-d / 260.0);
	VERTEX.y += 0.05 + d * 0.002;
}
void fragment() {
	float r = length(UV - 0.5) * 2.0;
	ALBEDO = colore * pow(max(1.0 - r, 0.0), 1.7) * forza * notte * k;
}
"""
## Finestra accesa: tende, stanza più chiara in alto, qualcuna fredda (televisore).
const FINESTRA := """
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
global uniform float notte;
varying vec2 h;
void vertex() {
	vec2 o = MODEL_MATRIX[3].xz + MODEL_MATRIX[3].yy;
	h = fract(sin(vec2(dot(o, vec2(12.9898, 78.233)), dot(o, vec2(39.35, 11.13)))) * 43758.5453);
}
void fragment() {
	vec3 c = mix(vec3(1.0, 0.56, 0.22), vec3(1.0, 0.80, 0.52), h.x);
	c = mix(c, vec3(0.45, 0.62, 1.0), step(0.93, h.y));
	float telaio = step(0.05, UV.x) * step(UV.x, 0.95) * step(0.035, UV.y) * step(UV.y, 0.965) * step(0.025, abs(UV.x - 0.5));
	float tende = 0.75 + 0.25 * sin(UV.x * (34.0 + 20.0 * h.y)) * step(0.4, h.x);
	float stanza = mix(1.15, 0.45, UV.y);
	float persiana = step(h.y * 1.4 - 0.75, UV.y);
	ALBEDO = c * telaio * tende * stanza * mix(0.05, 1.0, persiana) * (0.45 + 0.9 * h.y) * notte * 1.6 + vec3(0.01);
}
"""

## Banchi di foschia bassa: chiazze morbide rasoterra che scorrono piano, più fitte sul mare e nelle piazze.
const BANCO := """
shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
global uniform float notte;
uniform sampler2D macchie : repeat_enable, filter_linear_mipmap;
uniform vec3 colore : source_color = vec3(0.5);
varying float k;
varying vec2 s;
void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	vec3 v = o - CAMERA_POSITION_WORLD;
	float d = length(v.xz);
	vec3 lato = normalize(vec3(-v.z, 0.0, v.x));
	vec3 p = o + lato * VERTEX.x * length(MODEL_MATRIX[0].xyz) + vec3(0.0, VERTEX.y * length(MODEL_MATRIX[1].xyz), 0.0);
	k = smoothstep(7.0, 24.0, d) * exp(-d / 150.0) * notte;
	s = o.xz * 0.07;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(p, 1.0);
}
void fragment() {
	vec2 q = (UV - 0.5) * 2.0;
	float n = texture(macchie, UV * vec2(0.55, 0.16) + s + vec2(TIME * 0.006, 0.0)).r;
	float forma = smoothstep(1.0, 0.2, abs(q.x)) * smoothstep(0.0, 0.55, UV.y) * smoothstep(1.0, 0.88, UV.y);
	ALBEDO = colore;
	ALPHA = clamp(forma * smoothstep(0.28, 0.75, n) * 0.62 * k, 0.0, 1.0);
}
"""

var camera: Camera3D = null
var _banchi: MultiMeshInstance3D
var _punti := PackedVector3Array()
var _luci: Array[SpotLight3D] = []
var _t := 0.0
var _finte: Array[MultiMeshInstance3D] = []


static func materiale(codice: String, colore := CALDA) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = Shader.new()
	m.shader.code = codice
	m.set_shader_parameter("colore", colore)
	return m


func costruisci(pos: PackedVector3Array, tang: PackedVector3Array) -> void:
	var f := FileAccess.open(FILE, FileAccess.READ)
	if f == null:
		return
	var d: Dictionary = JSON.parse_string(f.get_as_text())
	var spazio := get_world_3d().direct_space_state
	var aloni: Array[Transform3D] = []
	var coni: Array[Transform3D] = []
	var macchie: Array[Transform3D] = []
	for a: Array in d["lampioni"]:
		_punti.append(Vector3(float(a[0]), float(a[1]) - 0.1, float(a[2])))
	if Config.LANTERNE_OGNI > 0.0:
		_lanterne(spazio, pos, tang)
	for p in _punti:
		var hit := spazio.intersect_ray(PhysicsRayQueryParameters3D.create(p, p + Vector3.DOWN * 16.0, Config.LAYER_SUOLO))
		var alto := p.y - float((hit["position"] as Vector3).y) if hit else 6.0
		aloni.append(Transform3D(Basis().scaled(Vector3.ONE * 4.2), p))
		coni.append(Transform3D(Basis().scaled(Vector3(alto * 0.62, alto, alto * 0.62)), p + Vector3.DOWN * alto * 0.5))
		macchie.append(Transform3D(Basis().scaled(Vector3(alto * 2.3, 1.0, alto * 2.3)), p + Vector3.DOWN * alto))
	_multi(aloni, QuadMesh.new(), materiale(ALONE), "Aloni")
	var cono := CylinderMesh.new()
	cono.top_radius = 0.03
	cono.bottom_radius = 1.0
	cono.height = 1.0
	cono.radial_segments = 20
	cono.rings = 1
	cono.cap_top = false
	cono.cap_bottom = false
	_multi(coni, cono, materiale(CONO), "Coni")
	var piano := PlaneMesh.new()
	piano.size = Vector2.ONE
	_multi(macchie, piano, materiale(MACCHIA), "Macchie")
	var fin: Array[Transform3D] = []
	var tutte: Array = d["finestre"]
	for i in tutte.size():
		if fmod(i * 0.618034, 1.0) > Config.FINESTRE_ACCESE:
			continue
		var w: Array = tutte[i]
		fin.append(Transform3D(Basis(Vector3.UP, float(w[5])).scaled_local(Vector3(float(w[3]) * 0.92, float(w[4]) * 0.94, 1.0)),
				Vector3(float(w[0]), float(w[1]), float(w[2]))))
	_multi(fin, QuadMesh.new(), materiale(FINESTRA), "Finestre")


## Luci appese a un cavo tra due palazzi (strade strette) o a un braccio sul muro (strade larghe).
func _lanterne(spazio: PhysicsDirectSpaceState3D, pos: PackedVector3Array, tang: PackedVector3Array) -> void:
	var cavi: Array[Transform3D] = []
	var corpi: Array[Transform3D] = []
	var veri := _punti.size()
	for i in range(0, pos.size(), 3):
		var p := pos[i] + Vector3.UP * 5.8
		var lato := tang[i].cross(Vector3.UP).normalized()
		var a := Vissuto._muro(spazio, p, lato, 24.0)
		var b := Vissuto._muro(spazio, p, -lato, 24.0)
		if a.is_empty() and b.is_empty():
			continue
		var dove := p
		var da := p
		var fino := p
		if not a.is_empty() and not b.is_empty() and float(a["d"]) + float(b["d"]) < 20.0:
			da = (a["p"] as Vector3) + Vector3.UP * 0.5
			fino = (b["p"] as Vector3) + Vector3.UP * 0.5
			dove = (da + fino) * 0.5 + Vector3.DOWN * 0.35
		else:
			var m := a if b.is_empty() or (not a.is_empty() and float(a["d"]) <= float(b["d"])) else b
			da = m["p"]
			fino = da + (m["n"] as Vector3) * 1.1
			dove = fino + Vector3.DOWN * 0.25
		var libero := true
		for k in _punti.size():
			if _punti[k].distance_to(dove) < (18.0 if k < veri else Config.LANTERNE_OGNI):
				libero = false
				break
		if not libero:
			continue
		_punti.append(dove)
		corpi.append(Transform3D(Basis(), dove + Vector3.UP * 0.14))
		var v := fino - da
		var asse := v.normalized()
		var x := asse.cross(Vector3.UP).normalized()
		cavi.append(Transform3D(Basis(x * 0.03, v, x.cross(asse) * 0.03), (da + fino) * 0.5))
	var scuro := StandardMaterial3D.new()
	scuro.albedo_color = Color(0.05, 0.05, 0.055)
	scuro.roughness = 0.6
	var filo := CylinderMesh.new()
	filo.top_radius = 0.5
	filo.bottom_radius = 0.5
	filo.height = 1.0
	filo.radial_segments = 5
	filo.rings = 0
	_multi(cavi, filo, scuro, "Cavi")
	var cappello := CylinderMesh.new()
	cappello.top_radius = 0.07
	cappello.bottom_radius = 0.27
	cappello.height = 0.24
	cappello.radial_segments = 10
	cappello.rings = 0
	_multi(corpi, cappello, scuro, "Cappelli")
	print("luci: %d lampioni della mappa, %d appesi" % [veri, corpi.size()])


## Foschia bassa lungo la pista (e di lato, dove ci sono il mare e le piazze).
func banchi(pos: PackedVector3Array, tang: PackedVector3Array) -> void:
	var rnd := RandomNumberGenerator.new()
	rnd.seed = 5
	var dove: Array[Transform3D] = []
	for i in range(0, pos.size(), 11):
		var p := pos[i] + tang[i].cross(Vector3.UP) * rnd.randf_range(-22.0, 22.0)
		var alto := rnd.randf_range(2.2, 4.2)
		dove.append(Transform3D(Basis().scaled(Vector3(rnd.randf_range(18.0, 34.0), alto, 1.0)), p + Vector3.UP * alto * 0.42))
	var m := materiale(BANCO, Color(0.60, 0.655, 0.67))
	m.set_shader_parameter("macchie", load("res://pista/strada_macchie.png"))
	_multi(dove, QuadMesh.new(), m, "Banchi")
	_banchi = _finte.back()
	_banchi.extra_cull_margin = 40.0


func _multi(dove: Array[Transform3D], mesh: PrimitiveMesh, mat: Material, nome: String) -> void:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mesh.material = mat
	mm.mesh = mesh
	mm.instance_count = dove.size()
	for i in dove.size():
		mm.set_instance_transform(i, dove[i])
	var mi := MultiMeshInstance3D.new()
	mi.name = nome
	mi.multimesh = mm
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	_finte.append(mi)


## Accende o spegne tutto; quante = lampade vere insieme (preset).
func accendi(notte: float, quante: int, foschia: bool) -> void:
	if _banchi:
		_banchi.visible = foschia
	visible = notte > 0.0
	set_process(visible)
	for l in _luci:
		l.queue_free()
	_luci.clear()
	if not visible:
		return
	for i in quante:
		var l := SpotLight3D.new()
		l.rotation_degrees.x = -90.0
		l.spot_angle = 68.0
		l.spot_angle_attenuation = 0.7
		l.spot_range = 17.0
		l.spot_attenuation = 0.9
		l.light_color = CALDA
		l.light_energy = 0.0
		l.light_specular = 1.6
		l.light_volumetric_fog_energy = 2.5
		add_child(l)
		_luci.append(l)
	for m in _finte:
		if m.name == "Macchie":
			((m.multimesh.mesh as PrimitiveMesh).material as ShaderMaterial).set_shader_parameter("vicino", LONTANA if quante > 0 else 1.0)
			((m.multimesh.mesh as PrimitiveMesh).material as ShaderMaterial).set_shader_parameter("forza", 0.16 if quante > 0 else 0.34)
	_t = 0.0


func _process(delta: float) -> void:
	_t -= delta
	if _t > 0.0 or _luci.is_empty():
		return
	_t = 0.1
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return
	var c := cam.global_position
	var centro := c - cam.global_basis.z * 14.0
	var lista := []
	for p in _punti:
		var d := p.distance_to(centro)
		if d < LONTANA + 14.0:
			lista.append([d, p])
	lista.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	for i in _luci.size():
		if i >= lista.size():
			_luci[i].visible = false
			continue
		var p: Vector3 = lista[i][1]
		_luci[i].visible = true
		_luci[i].global_position = p
		_luci[i].light_energy = Config.LAMPIONE_LUCE * (1.0 - smoothstep(LONTANA * 0.6, LONTANA, p.distance_to(c)))
