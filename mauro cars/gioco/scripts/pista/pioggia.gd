extends MultiMeshInstance3D
## LA PIOGGIA: righe sottili in una scatola intorno alla telecamera (le muove tutte lo shader, il processore non fa
## niente). Quando si corre si inclinano verso il muso. Quante: preset GRAFICA "gocce" × "pioggia" dell'atmosfera.

const GOCCE := """
shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
uniform vec3 corsa = vec3(0.0);
varying float a;
void vertex() {
	vec3 scatola = vec3(22.0, 13.0, 22.0);
	vec3 r = INSTANCE_CUSTOM.xyz;
	vec3 cade = vec3(1.2, -15.0 - 5.0 * INSTANCE_CUSTOM.w, 0.8);
	vec3 p = mod(r * scatola + cade * TIME - CAMERA_POSITION_WORLD, scatola) - scatola * vec3(0.5, 0.45, 0.5);
	vec3 giu = normalize(cade - corsa);
	vec3 lato = normalize(cross(giu, p));
	float d = length(p);
	float largo = 0.0022 + d * 0.0008;
	vec3 q = p + lato * VERTEX.x * largo * 2.0 + giu * VERTEX.y * (0.34 + 0.018 * length(corsa));
	a = smoothstep(0.7, 2.5, d) * smoothstep(11.0, 6.0, d);
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(q + CAMERA_POSITION_WORLD, 1.0);
}
void fragment() {
	ALBEDO = vec3(0.62, 0.70, 0.74);
	ALPHA = a * 0.34 * smoothstep(0.0, 0.3, UV.y) * smoothstep(1.0, 0.6, UV.y);
}
"""

var macchina: Node3D = null
var _mat: ShaderMaterial
var _corsa := Vector3.ZERO


func prepara(quante: int) -> void:
	multimesh = MultiMesh.new()
	multimesh.transform_format = MultiMesh.TRANSFORM_3D
	multimesh.use_custom_data = true
	_mat = ShaderMaterial.new()
	_mat.shader = Shader.new()
	_mat.shader.code = GOCCE
	var q := QuadMesh.new()
	q.material = _mat
	multimesh.mesh = q
	multimesh.instance_count = quante
	for i in quante:
		multimesh.set_instance_transform(i, Transform3D.IDENTITY)
		multimesh.set_instance_custom_data(i, Color(randf(), randf(), randf(), randf()))
	custom_aabb = AABB(Vector3(-5000, -200, -5000), Vector3(10000, 400, 10000))
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func _process(delta: float) -> void:
	if macchina and is_instance_valid(macchina):
		var v: Vector3 = macchina.get("vel")
		_corsa = _corsa.lerp(v * 0.8, clampf(delta * 4.0, 0.0, 1.0))
		_mat.set_shader_parameter("corsa", _corsa)
