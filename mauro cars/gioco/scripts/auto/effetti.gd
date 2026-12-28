extends Node3D
## EFFETTI DELLE GOMME E DEGLI URTI, tutto da codice (niente file):
## - SEGNI neri sull'asfalto quando una macchina scivola di lato (derapata, freno a mano);
## - FUMO bianco dalle ruote di dietro mentre derapa;
## - SCINTILLE quando sbatte forte (transenne, altre macchine).
## Vale per tutte le macchine, anche quelle degli amici in rete: quanto scivola si calcola da come si sposta.
## Numeri in config.gd (sezione "effetti"). stridio_mio lo legge audio_effetti.gd (stridio delle gomme).
## Lo crea main.gd (_avvia) e lo toglie a fine gara.

const Config := preload("res://scripts/config.gd")

## Nuvolette rivolte sempre alla telecamera: colore e trasparenza dal dato "custom" di ogni copia.
const SBUFFO_SHADER := """
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, %s;
global uniform float notte;
global uniform float pioggia;
uniform float buio = 0.0;                   // di notte il fumo non brilla da solo
varying vec4 col;
varying float giro;
void vertex() {
	col = INSTANCE_CUSTOM;
	giro = float(INSTANCE_ID) * 2.4;
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
	MODELVIEW_MATRIX = MODELVIEW_MATRIX * mat4(vec4(length(MODEL_MATRIX[0].xyz), 0.0, 0.0, 0.0),
			vec4(0.0, length(MODEL_MATRIX[1].xyz), 0.0, 0.0), vec4(0.0, 0.0, length(MODEL_MATRIX[2].xyz), 0.0),
			vec4(0.0, 0.0, 0.0, 1.0));
}
void fragment() {
	float d = length(UV - vec2(0.5)) * 2.0;
	ALBEDO = col.rgb * mix(vec3(1.0), vec3(0.24, 0.25, 0.30), buio * notte * step(pioggia, 0.01));
	float s = sin(UV.x * 9.0 + giro) * sin(UV.y * 7.0 + giro * 1.7);                 // bordi irregolari, ognuna diversa
	ALPHA = col.a * pow(clamp(1.0 - d * (1.0 + 0.22 * s), 0.0, 1.0), 1.35) * smoothstep(1.5, 5.0, -VERTEX.z);      // non davanti all'obiettivo
}
"""

## Segno di gomma: striscia scura coi bordi sfumati, trasparenza dal dato "custom".
const SEGNO_SHADER := """
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;
varying float a;
void vertex() {
	a = INSTANCE_CUSTOM.a;
}
void fragment() {
	float bordo = smoothstep(0.0, 0.3, UV.x) * smoothstep(1.0, 0.7, UV.x) * smoothstep(0.0, 0.15, UV.y) * smoothstep(1.0, 0.85, UV.y);
	ALBEDO = vec3(0.02);
	ALPHA = a * bordo;
}
"""

var gara: Node = null
var camera: Camera3D = null
var stridio_mio := 0.0             # 0..1: quanto stride la TUA macchina

var _segni := MultiMesh.new()
var _segno_k := 0
var _fumo: Sbuffi
var _scintille: Sbuffi
var _spruzzi: Sbuffi               # acqua alzata dalle ruote quando è bagnato
var bagnato := 0.0
var _stato := {}                   # macchina -> {"p": posizione di prima, "metri", "fumo", "urto"}


## Nuvolette (fumo, scintille): un MultiMesh di quadratini, riusati in giro (il più vecchio lascia il posto).
class Sbuffi:
	var mm := MultiMesh.new()
	var pos := PackedVector3Array()
	var vel := PackedVector3Array()
	var eta := PackedFloat32Array()
	var vita := PackedFloat32Array()
	var d0 := PackedFloat32Array()
	var d1 := PackedFloat32Array()
	var col := PackedColorArray()
	var gravita := 0.0
	var frena := 0.0
	var k := 0

	func _init(quanti: int, codice: String, g: float, fr: float) -> void:
		gravita = g
		frena = fr
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_custom_data = true
		var q := QuadMesh.new()
		var sh := Shader.new()
		sh.code = codice
		var m := ShaderMaterial.new()
		m.shader = sh
		q.material = m
		mm.mesh = q
		mm.instance_count = quanti
		pos.resize(quanti)
		vel.resize(quanti)
		eta.resize(quanti)
		vita.resize(quanti)
		d0.resize(quanti)
		d1.resize(quanti)
		col.resize(quanti)
		for i in quanti:
			vita[i] = 0.0
			mm.set_instance_transform(i, Transform3D(Basis().scaled(Vector3.ZERO), Vector3.ZERO))
			mm.set_instance_custom_data(i, Color(0, 0, 0, 0))

	func emetti(p: Vector3, v: Vector3, durata: float, da: float, a: float, c: Color) -> void:
		pos[k] = p
		vel[k] = v
		eta[k] = 0.0
		vita[k] = durata
		d0[k] = da
		d1[k] = a
		col[k] = c
		k = (k + 1) % pos.size()

	func aggiorna(delta: float) -> void:
		for i in pos.size():
			if vita[i] <= 0.0:
				continue
			eta[i] += delta
			if eta[i] >= vita[i]:
				vita[i] = 0.0
				mm.set_instance_transform(i, Transform3D(Basis().scaled(Vector3.ZERO), pos[i]))
				continue
			var v := vel[i]
			v.y -= gravita * delta
			v *= maxf(1.0 - frena * delta, 0.0)
			vel[i] = v
			pos[i] += v * delta
			var t := eta[i] / vita[i]
			var s := lerpf(d0[i], d1[i], t)
			mm.set_instance_transform(i, Transform3D(Basis().scaled(Vector3(s, s, s)), pos[i]))
			var c := col[i]
			c.a *= (1.0 - t) * minf(t * 8.0, 1.0)
			mm.set_instance_custom_data(i, c)


func _ready() -> void:
	var sh := Shader.new()
	sh.code = SEGNO_SHADER
	var m := ShaderMaterial.new()
	m.shader = sh
	var pm := PlaneMesh.new()
	pm.size = Vector2(0.21, 0.62)
	pm.material = m
	_segni.transform_format = MultiMesh.TRANSFORM_3D
	_segni.use_custom_data = true
	_segni.mesh = pm
	_segni.instance_count = Config.SEGNI_MAX
	for i in Config.SEGNI_MAX:
		_segni.set_instance_transform(i, Transform3D(Basis().scaled(Vector3.ZERO), Vector3.ZERO))
		_segni.set_instance_custom_data(i, Color(0, 0, 0, 0))
	_aggiungi(_segni, "SegniGomme")
	_fumo = Sbuffi.new(Config.FUMO_MAX, SBUFFO_SHADER % "blend_mix", -0.6, 1.2)      # gravità al contrario: sale
	_aggiungi(_fumo.mm, "Fumo")
	((_fumo.mm.mesh as PrimitiveMesh).material as ShaderMaterial).set_shader_parameter("buio", 1.0)
	_spruzzi = Sbuffi.new(Config.SPRUZZI_MAX, SBUFFO_SHADER % "blend_mix", 1.5, 1.6)
	_aggiungi(_spruzzi.mm, "Spruzzi")
	_scintille = Sbuffi.new(Config.SCINTILLE_MAX, SBUFFO_SHADER % "blend_add", 14.0, 0.5)
	_aggiungi(_scintille.mm, "Scintille")


func _aggiungi(mm: MultiMesh, nome: String) -> void:
	var mi := MultiMeshInstance3D.new()
	mi.name = nome
	mi.multimesh = mm
	mi.custom_aabb = AABB(Vector3(-5000, -200, -5000), Vector3(10000, 400, 10000))   # sparsi per tutta Bari
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)


func _physics_process(delta: float) -> void:
	stridio_mio = 0.0
	if gara == null or not is_instance_valid(gara):
		return
	var cam := Vector3.ZERO
	if camera and is_instance_valid(camera):
		cam = camera.global_position
	var mia: Node = gara.get("mia")
	for a in (gara.get("auto") as Array):
		if is_instance_valid(a):
			_macchina(a, delta, cam, a == mia)


func _process(delta: float) -> void:
	_fumo.aggiorna(delta)
	_scintille.aggiorna(delta)
	if bagnato > 0.0:
		_spruzzi.aggiorna(delta)


func _macchina(a: Node3D, delta: float, cam: Vector3, mia: bool) -> void:
	var p := a.global_position
	var st: Dictionary = _stato.get(a, {})
	if st.is_empty():
		st = {"p": p, "metri": 0.0, "fumo": 0.0, "urto": 0.0}
		_stato[a] = st
	var prima: Vector3 = st["p"]
	var v := (p - prima) / maxf(delta, 0.001)
	v.y = 0.0
	st["p"] = p
	var u: float = a.get("urto")
	var urto_prima: float = st["urto"]
	st["urto"] = u
	if v.length() > 90.0:                      # rientro in pista: niente segni
		return
	var yaw: float = a.get("yaw")
	var avanti := Vector3(-sin(yaw), 0.0, -cos(yaw))
	var destra := Vector3(cos(yaw), 0.0, -sin(yaw))
	var forza := clampf((absf(v.dot(destra)) - Config.SEGNI_SCIVOLA) / 5.0, 0.0, 1.0)
	if bool(a.get("in_mano")) and v.length() > 6.0:
		forza = maxf(forza, 0.6)
	if not bool(a.get("a_terra")):
		forza = 0.0
	if mia:
		stridio_mio = forza
	var vicina := p.distance_to(cam) < Config.FUMO_VICINO

	# scintille: un urto forte appena arrivato, dal muso (o dal sedere, se andava indietro)
	if u > urto_prima + 2.0 and u > Config.SCINTILLE_URTO and vicina:
		var c := p + avanti * (1.7 if v.dot(avanti) >= 0.0 else -1.7) + Vector3.UP * 0.45
		for j in 14:
			var dir := Vector3(randf_range(-1.0, 1.0), randf_range(0.2, 1.2), randf_range(-1.0, 1.0)).normalized()
			_scintille.emetti(c + destra * randf_range(-0.8, 0.8), dir * randf_range(3.0, 8.0) + v * 0.3,
					randf_range(0.25, 0.5), 0.14, 0.05, Color(1.0, randf_range(0.45, 0.8), 0.15, 1.0))

	var dati: Dictionary = a.get("dati")
	# danni: fumo dal cofano, più fitto e più nero più è rotta
	var danno: float = a.get("danno")
	if danno > Config.DANNO_FUMO and vicina:
		var fd: float = float(st.get("fumo_danno", 0.0)) - delta
		if fd <= 0.0:
			var k := clampf((danno - Config.DANNO_FUMO) / (1.0 - Config.DANNO_FUMO), 0.0, 1.0)
			fd = lerpf(0.22, 0.06, k)
			var g := lerpf(0.6, 0.12, k)
			var cofano := p + avanti * (float(dati.get("davanti", 1.9)) - 0.6) \
					+ Vector3.UP * float(dati.get("altezza", 1.4)) * 0.6
			var sv := -v * 0.1 + Vector3(randf_range(-0.3, 0.3), randf_range(0.8, 1.5), randf_range(-0.3, 0.3))
			_fumo.emetti(cofano, sv, randf_range(1.0, 1.8), 0.4, 1.6 + k, Color(g, g, g, 0.3 + 0.25 * k))
		st["fumo_danno"] = fd

	if bagnato > 0.05 and vicina and v.length() > Config.SPRUZZI_VEL and bool(a.get("a_terra")):
		var fs: float = float(st.get("spruzzi", 0.0)) - delta * v.length()
		if fs <= 0.0:                          # uno ogni tot metri per ruota
			fs = Config.SPRUZZI_OGNI if p.distance_to(cam) < 45.0 else Config.SPRUZZI_OGNI * 3.0
			var k := clampf(v.length() / 38.0, 0.0, 1.0) * bagnato
			var asse := p - avanti * (float(dati.get("passo", 2.4)) * 0.5 + 0.45)
			for lato in [-1.0, 1.0]:
				var w: Vector3 = asse + destra * (0.66 * float(lato)) + Vector3.UP * 0.18
				var sv := v * 0.45 + destra * (float(lato) * randf_range(0.2, 1.3)) + Vector3.UP * randf_range(0.7, 2.2) * (0.5 + k)
				_spruzzi.emetti(w, sv, randf_range(0.3, 0.7), 0.35, 1.3 + 2.0 * k, Color(0.42, 0.48, 0.51, 0.06 + 0.13 * k))
		st["spruzzi"] = fs

	if forza <= 0.0:
		st["metri"] = 0.0
		return
	var dietro := p - avanti * (float(dati.get("passo", 2.4)) * 0.5)
	var metri: float = float(st["metri"]) + v.length() * delta
	if metri >= 0.5:                           # un segno ogni mezzo metro, sotto le due ruote di dietro
		metri = 0.0
		var y := _suolo(dietro, p.y)
		var rot := Basis(Vector3.UP, atan2(-v.x, -v.z) if v.length() > 1.0 else yaw)
		for lato in [-1.0, 1.0]:
			var w: Vector3 = dietro + destra * (0.62 * float(lato))
			_segni.set_instance_transform(_segno_k, Transform3D(rot, Vector3(w.x, y + 0.03, w.z)))
			_segni.set_instance_custom_data(_segno_k, Color(0, 0, 0, 0.25 + 0.4 * forza))
			_segno_k = (_segno_k + 1) % Config.SEGNI_MAX
	st["metri"] = metri
	if vicina:
		var f: float = float(st["fumo"]) - delta
		if f <= 0.0:
			f = 0.07
			for lato in [-1.0, 1.0]:
				var w: Vector3 = dietro + destra * (0.62 * float(lato)) + Vector3.UP * 0.3
				var sv := -v * 0.08 + Vector3(randf_range(-0.5, 0.5), randf_range(0.3, 0.9), randf_range(-0.5, 0.5))
				_fumo.emetti(w, sv, randf_range(1.2, 2.0), 0.6, 2.8 + forza, Color(0.88, 0.88, 0.86, 0.22 + 0.25 * forza))
		st["fumo"] = f


## Altezza del suolo sotto p (se non lo trova: poco sotto la macchina).
func _suolo(p: Vector3, se_manca: float) -> float:
	var q := PhysicsRayQueryParameters3D.create(p + Vector3.UP * 2.0, p + Vector3.DOWN * 3.0, Config.LAYER_SUOLO)
	var r := get_world_3d().direct_space_state.intersect_ray(q)
	return float(r["position"].y) if r else se_manca - 0.3
