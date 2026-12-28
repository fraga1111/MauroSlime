extends ColorRect
## L'OBIETTIVO DELLA TELECAMERA (solo in gara, sotto la HUD; preset MEDIO e ALTO): ai bordi l'immagine si striscia
## quando si corre (al centro, dov'è la macchina, resta nitida), angoli un po' più scuri, grana leggera e gocce sul
## vetro quando piove. Numeri in config.gd (LENTE_*).

const Config := preload("res://scripts/config.gd")

const LENTE := """
shader_type canvas_item;
uniform sampler2D schermo : hint_screen_texture, repeat_disable, filter_linear;
uniform float corsa = 0.0;
uniform float angoli = 0.25;
uniform float grana = 0.03;
uniform float gocce = 0.0;
uniform float formato = 1.78;
float caso(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
void fragment() {
	vec2 uv = SCREEN_UV;
	vec2 d = uv - vec2(0.5, 0.46);
	if (gocce > 0.0) {
		vec2 g = vec2(uv.x * formato, uv.y) * 7.0;
		vec2 c = floor(g);
		float h = caso(c);
		float eta = fract(h * 7.0 + TIME * (0.08 + 0.12 * h));
		vec2 o = fract(g) - vec2(0.3 + 0.4 * caso(c + 3.1), 0.25 + 0.4 * caso(c + 5.7) + eta * 0.2);
		float r = 0.05 + 0.09 * caso(c + 9.2);
		float k = smoothstep(r, r * 0.55, length(o)) * step(1.0 - gocce * 0.28, h) * smoothstep(0.0, 0.05, eta) * smoothstep(1.0, 0.6, eta);
		uv -= o * k * 0.35;
	}
	float bordo = smoothstep(0.16, 0.62, length(d * vec2(1.0, 0.85)));
	float forza = corsa * bordo;
	vec3 col = texture(schermo, uv).rgb;
	if (forza > 0.0005) {
		float j = caso(uv * 913.0) - 0.5;
		for (int i = 1; i < 6; i++) {
			col += texture(schermo, uv - d * forza * (float(i) + j) / 5.0).rgb;
		}
		col /= 6.0;
	}
	col *= 1.0 - angoli * smoothstep(0.35, 0.85, length(d));
	float lum = dot(col, vec3(0.3, 0.59, 0.11));
	col += (caso(uv + fract(TIME * 7.13)) - 0.5) * grana * (1.0 - lum * 0.7);
	COLOR = vec4(col, 1.0);
}
"""

var macchina: Node3D = null
var _mat: ShaderMaterial
var _k := 0.0


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_mat = ShaderMaterial.new()
	_mat.shader = Shader.new()
	_mat.shader.code = LENTE
	material = _mat
	_mat.set_shader_parameter("angoli", Config.LENTE_ANGOLI)
	_mat.set_shader_parameter("grana", Config.LENTE_GRANA)


func pioggia(quanta: float) -> void:
	_mat.set_shader_parameter("gocce", quanta)


func _process(delta: float) -> void:
	var v := 0.0
	if macchina and is_instance_valid(macchina):
		v = absf(float(macchina.get("v_avanti")))
	_k = lerpf(_k, smoothstep(Config.LENTE_DA, Config.LENTE_A, v), clampf(delta * 3.0, 0.0, 1.0))
	_mat.set_shader_parameter("corsa", _k * Config.LENTE_STRISCIA)
	_mat.set_shader_parameter("formato", size.x / maxf(size.y, 1.0))
