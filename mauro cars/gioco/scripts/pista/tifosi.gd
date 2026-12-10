extends RefCounted
## TIFOSI lungo la pista: gruppetti di omini dietro le transenne che saltano e agitano le braccia, con qualche
## bandiera biancorossa (i colori di Bari). Dove stanno lo decide tools/pista_percorso.py ("tifosi" in
## percorso.json: dove dietro la transenna c'è spazio ed è terra, non mare).
## Tutti gli omini sono UNA sola grafica (MultiMesh): il movimento lo fa la scheda video (shader).

const Config := preload("res://scripts/config.gd")

const SHADER := """
shader_type spatial;
render_mode cull_disabled;
varying vec3 col;
void vertex() {
	float fase = INSTANCE_CUSTOM.a * 6.2832;
	float salta = step(0.45, fract(INSTANCE_CUSTOM.a * 7.0));
	VERTEX.y += max(0.0, sin(TIME * 6.0 + fase)) * 0.22 * salta;
	// braccia (UV.x = 1): ondeggiano a destra e sinistra
	VERTEX.x += UV.x * sin(TIME * 8.0 + fase) * 0.16 * (VERTEX.y - 1.3);
	col = mix(COLOR.rgb, INSTANCE_CUSTOM.rgb, step(0.5, COLOR.a));
}
void fragment() {
	ALBEDO = col;
	ROUGHNESS = 0.85;
}
"""

const BANDIERA_SHADER := """
shader_type spatial;
render_mode cull_disabled;
uniform float fase = 0.0;
void vertex() {
	VERTEX.z += sin(TIME * 5.0 + VERTEX.x * 3.0 + fase) * 0.12 * VERTEX.x;
}
void fragment() {
	ALBEDO = mix(vec3(0.95, 0.95, 0.93), vec3(0.8, 0.05, 0.06), step(0.5, UV.x));
	ROUGHNESS = 0.9;
}
"""

const MAGLIE := [Color(0.8, 0.05, 0.06), Color(0.95, 0.95, 0.93), Color(0.8, 0.05, 0.06), Color(0.1, 0.2, 0.6),
		Color(0.95, 0.75, 0.1), Color(0.1, 0.5, 0.2), Color(0.15, 0.15, 0.17), Color(0.95, 0.95, 0.93),
		Color(0.55, 0.3, 0.7), Color(1.0, 0.45, 0.1)]
const PELLI := [Color(0.93, 0.76, 0.62), Color(0.82, 0.62, 0.46), Color(0.62, 0.43, 0.3), Color(0.45, 0.3, 0.2)]


static func costruisci(pista: Node3D, spazio: PhysicsDirectSpaceState3D, punti: Array) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 1234
	var persone: Array = []          # [Transform3D, Color maglia, fase]
	var k := 0
	for q in punti:
		k += 1
		if k % Config.TIFOSI_OGNI != 0:
			continue
		var a: Array = q
		var p := Vector3(float(a[0]), 0.0, -float(a[1]))
		# Allo sbocco di Vallisa i passanti stanno in disparte, davanti al cantonale.
		var vallisa := Vector2(p.x, -p.z).distance_to(Vector2(-395.99, 368.68)) < 1.0
		var dehors := Vector2(p.x, -p.z).distance_to(Vector2(-368.08, 423.97)) < 1.0
		if vallisa:
			p.x += 2.0
		elif dehors:
			p = Vector3(-372.4, 0.0, -433.6)
		var r := spazio.intersect_ray(PhysicsRayQueryParameters3D.create(p + Vector3.UP * 60.0, p + Vector3.DOWN * 40.0, Config.LAYER_SUOLO))
		if r.is_empty():
			continue
		p.y = float(r["position"].y)
		var i := int(a[3])
		var verso: Vector3 = pista.get("pos")[i] - p
		verso.y = 0.0
		if verso.length() < 0.1:
			continue
		verso = verso.normalized()
		var lungo := Vector3(-verso.z, 0.0, verso.x)
		var quanti := rng.randi_range(int(Config.TIFOSI_PER_GRUPPO[0]), int(Config.TIFOSI_PER_GRUPPO[1]))
		if vallisa or dehors:
			quanti = 2
		var yaw := atan2(-verso.x, -verso.z)
		for j in quanti:
			var fila := j % 2
			var off := lungo * ((j / 2 - quanti / 4.0) * 0.75 + rng.randf_range(-0.15, 0.15)) - verso * (fila * 0.8)
			var b := Basis(Vector3.UP, yaw + rng.randf_range(-0.3, 0.3)).scaled(Vector3.ONE * rng.randf_range(0.9, 1.08))
			persone.append([Transform3D(b, p + off), MAGLIE[rng.randi() % MAGLIE.size()], rng.randf(),
					PELLI[rng.randi() % PELLI.size()]])
		# una o due bandiere per gruppo
		if vallisa or dehors:
			continue
		for f in rng.randi_range(1, 2):
			var fp := p + lungo * rng.randf_range(-quanti * 0.3, quanti * 0.3) - verso * 0.4
			_bandiera(pista, fp, yaw, rng.randf() * 6.0)
	if persone.is_empty():
		return
	# una mesh per colore di pelle (la pelle è nel colore dei vertici)
	for pelle in PELLI:
		var mie: Array = persone.filter(func(x): return x[3] == pelle)
		if mie.is_empty():
			continue
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_custom_data = true
		mm.mesh = _omino(pelle)
		mm.instance_count = mie.size()
		for j in mie.size():
			mm.set_instance_transform(j, mie[j][0])
			var c: Color = mie[j][1]
			mm.set_instance_custom_data(j, Color(c.r, c.g, c.b, float(mie[j][2])))
		var mi := MultiMeshInstance3D.new()
		mi.name = "Tifosi"
		mi.multimesh = mm
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var sh := Shader.new()
		sh.code = SHADER
		var mat := ShaderMaterial.new()
		mat.shader = sh
		mi.material_override = mat
		mi.visibility_range_end = 220.0
		pista.add_child(mi)


## Un omino semplice (1,75 m) che guarda verso -Z con le braccia in alto. Colore dei vertici: alfa 1 = maglia
## (la sceglie l'istanza), alfa 0 = colore fisso (pelle, pantaloni, scarpe). UV.x = 1 sulle braccia.
static func _omino(pelle: Color) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var jeans := Color(0.16, 0.2, 0.32, 0.0)
	var scarpe := Color(0.08, 0.08, 0.08, 0.0)
	var maglia := Color(1, 1, 1, 1)
	var p := Color(pelle.r, pelle.g, pelle.b, 0.0)
	for lato in [-1.0, 1.0]:
		_cubo(st, Vector3(0.13, 0.08, 0.24), Vector3(lato * 0.1, 0.04, -0.04), scarpe, 0.0)
		_cubo(st, Vector3(0.14, 0.78, 0.16), Vector3(lato * 0.1, 0.47, 0.0), jeans, 0.0)
		_cubo(st, Vector3(0.11, 0.5, 0.11), Vector3(lato * 0.27, 1.62, 0.0), maglia, 1.0)        # braccia alzate
		_cubo(st, Vector3(0.1, 0.1, 0.1), Vector3(lato * 0.27, 1.92, 0.0), p, 1.0)               # mani
	_cubo(st, Vector3(0.42, 0.6, 0.24), Vector3(0, 1.16, 0), maglia, 0.0)
	_cubo(st, Vector3(0.1, 0.08, 0.1), Vector3(0, 1.49, 0), p, 0.0)
	_cubo(st, Vector3(0.22, 0.26, 0.24), Vector3(0, 1.65, 0), p, 0.0)
	_cubo(st, Vector3(0.24, 0.08, 0.26), Vector3(0, 1.8, 0.01), Color(0.12, 0.08, 0.05, 0.0), 0.0)   # capelli
	return st.commit()


static func _cubo(st: SurfaceTool, size: Vector3, c: Vector3, col: Color, braccio: float) -> void:
	var h := size / 2.0
	var facce := [
		[Vector3(1, 0, 0), Vector3(0, 1, 0), Vector3(0, 0, 1)],
		[Vector3(-1, 0, 0), Vector3(0, 1, 0), Vector3(0, 0, -1)],
		[Vector3(0, 1, 0), Vector3(0, 0, 1), Vector3(1, 0, 0)],
		[Vector3(0, -1, 0), Vector3(0, 0, -1), Vector3(1, 0, 0)],
		[Vector3(0, 0, 1), Vector3(1, 0, 0), Vector3(0, 1, 0)],
		[Vector3(0, 0, -1), Vector3(-1, 0, 0), Vector3(0, 1, 0)],
	]
	for f in facce:
		var nrm: Vector3 = f[0]
		var u: Vector3 = f[1]
		var v: Vector3 = f[2]
		var o := c + nrm * h
		var uu := u * h
		var vv := v * h
		var q := [o - uu - vv, o + uu - vv, o + uu + vv, o - uu + vv]
		for id in [0, 1, 2, 0, 2, 3]:
			st.set_color(col)
			st.set_normal(nrm)
			st.set_uv(Vector2(braccio, 0.0))
			st.add_vertex(q[id])


static func _bandiera(pista: Node3D, p: Vector3, yaw: float, fase: float) -> void:
	var asta := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = 0.02
	cm.bottom_radius = 0.02
	cm.height = 2.6
	asta.mesh = cm
	var grigio := StandardMaterial3D.new()
	grigio.albedo_color = Color(0.6, 0.6, 0.62)
	asta.material_override = grigio
	asta.position = p + Vector3.UP * 1.3
	asta.rotation.z = 0.15
	pista.add_child(asta)
	var tela := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(1.2, 0.8)
	pm.subdivide_width = 8
	pm.orientation = PlaneMesh.FACE_Z
	pm.center_offset = Vector3(0.6, 0.0, 0.0)
	tela.mesh = pm
	var sh := Shader.new()
	sh.code = BANDIERA_SHADER
	var mat := ShaderMaterial.new()
	mat.shader = sh
	mat.set_shader_parameter("fase", fase)
	tela.material_override = mat
	tela.position = p + Vector3.UP * 2.25
	tela.rotation.y = yaw + PI / 2.0
	pista.add_child(tela)
