extends RefCounted
## IL CIELO: GIORNO, NOTTE o PIOGGIA (menu GIOCA OFFLINE o OPZIONI -> CIELO, o --tempo=notte). Cielo, sole o luna,
## foschia, colori, bagliore e quanto è bagnata la città. I numeri stanno in pista/atmosfera_sole.json (GIORNO),
## atmosfera_notte.json e atmosfera_pioggia.json (si cambiano a mano: le chiavi che mancano sono quelle di BASE). Si applica a ogni partenza; la guida non cambia.
## Gli shader leggono i valori "globali": bagnato, pioggia, notte (0..1) e luce_foto (facciate dalle foto).

const Config := preload("res://scripts/config.gd")
const FILE := {"GIORNO": "res://pista/atmosfera_sole.json", "NOTTE": "res://pista/atmosfera_notte.json", "PIOGGIA": "res://pista/atmosfera_pioggia.json"}

const BASE := {
	"cielo": "sole", "cielo_luce": 1.0, "cielo_tinta": [1.0, 1.0, 1.0],
	"ambiente_colore": [0.78, 0.78, 0.8], "ambiente_energia": 0.55, "ambiente_cielo": 0.0,
	"nebbia_colore": [0.72, 0.82, 0.95], "foschia": [180, 420], "foschia_curva": 1.0,
	"sole_colore": [1.0, 0.97, 0.9], "sole_energia": 1.0, "sole_gradi": [-50, 150, 0], "ombre": 1.0,
	"esposizione": 1.0, "luminosita": 1.0, "contrasto": 1.0, "saturazione": 1.0, "tonalita": "agx",
	"bagliore": 0.0, "bagliore_soglia": 1.0, "bagliore_velo": 0.04, "tinta_ombre": [1.0, 1.0, 1.0], "tinta_luci": [1.0, 1.0, 1.0],
	"bagnato": 0.0, "pioggia": 0.0, "notte": 0.0, "luce_foto": 1.0, "volumetrica": 0.0, "banchi": 0.0,
}
const TONALITA := {"agx": Environment.TONE_MAPPER_AGX, "filmic": Environment.TONE_MAPPER_FILMIC,
		"aces": Environment.TONE_MAPPER_ACES, "lineare": Environment.TONE_MAPPER_LINEAR}

## Cielo dalla foto a 360 gradi (tools/cielo.py: colori in radice quadrata, 0..4). Verso l'orizzonte sfuma nella
## foschia, così non si vede dove finisce la città.
const CIELO := """
shader_type sky;
uniform sampler2D foto : filter_linear, repeat_enable;
uniform float luce = 1.0;
uniform vec3 tinta = vec3(1.0);
uniform vec3 foschia = vec3(0.7);
uniform float quanta = 0.5;
void sky() {
	vec3 c = texture(foto, SKY_COORDS).rgb;
	c = c * c * 4.0 * luce * tinta;
	float k = quanta * exp(-max(EYEDIR.y, 0.0) * 9.0) * smoothstep(-0.12, 0.0, EYEDIR.y);
	COLOR = mix(c, foschia, clamp(k, 0.0, 1.0));
}
"""

static var ora := BASE.duplicate()             # i valori in uso
static var _env: Environment
static var _sole: DirectionalLight3D
static var _cielo: ShaderMaterial
static var _pronti := false


## I valori globali degli shader: prima di costruire qualsiasi materiale (anche nel menu).
static func prepara() -> void:
	if _pronti:
		return
	_pronti = true
	for k: String in ["bagnato", "pioggia", "notte"]:
		RenderingServer.global_shader_parameter_add(k, RenderingServer.GLOBAL_VAR_TYPE_FLOAT, 0.0)
	RenderingServer.global_shader_parameter_add("luce_foto", RenderingServer.GLOBAL_VAR_TYPE_FLOAT, 1.0)


## Nel menu la macchina è all'asciutto.
static func asciutto() -> void:
	for k: String in ["bagnato", "pioggia", "notte"]:
		RenderingServer.global_shader_parameter_set(k, 0.0)


static func crea(radice: Node3D, env: Environment) -> DirectionalLight3D:
	_env = env
	_cielo = ShaderMaterial.new()
	_cielo.shader = Shader.new()
	_cielo.shader.code = CIELO
	env.sky = Sky.new()
	env.sky.sky_material = _cielo
	env.sky.radiance_size = Sky.RADIANCE_SIZE_256
	env.background_mode = Environment.BG_SKY
	env.fog_enabled = true
	env.fog_mode = Environment.FOG_MODE_DEPTH
	env.fog_density = 1.0
	env.fog_sky_affect = 0.0
	env.adjustment_enabled = true
	_sole = DirectionalLight3D.new()
	_sole.name = "Sole"
	_sole.shadow_enabled = true
	_sole.shadow_blur = 1.3
	radice.add_child(_sole)
	return _sole


## Il prossimo (o il precedente) nel menu.
static func altro(nome: String, d: int) -> String:
	var nomi: Array = FILE.keys()
	return nomi[posmod(nomi.find(nome) + d, nomi.size())]


static func leggi(nome: String) -> Dictionary:
	var a := BASE.duplicate()
	var f := FileAccess.open(String(FILE.get(nome, FILE["GIORNO"])), FileAccess.READ)
	if f:
		var letto: Variant = JSON.parse_string(f.get_as_text())
		if letto is Dictionary:
			a.merge(letto, true)
	return a


static func applica(nome: String) -> void:
	ora = leggi(nome)
	var a := ora
	for k: String in ["bagnato", "pioggia", "notte", "luce_foto"]:
		RenderingServer.global_shader_parameter_set(k, float(a[k]))
	if _env == null:
		return
	var foschia := _col(a["nebbia_colore"])
	_cielo.set_shader_parameter("foto", load("res://pista/cielo_%s.webp" % String(a["cielo"])))
	_cielo.set_shader_parameter("luce", float(a["cielo_luce"]))
	_cielo.set_shader_parameter("tinta", _vec(a["cielo_tinta"]))
	_cielo.set_shader_parameter("foschia", Vector3(foschia.r, foschia.g, foschia.b))
	_cielo.set_shader_parameter("quanta", 1.0 if float(a["notte"]) > 0.3 else 0.55)
	_env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	_env.ambient_light_sky_contribution = float(a["ambiente_cielo"])
	_env.ambient_light_color = _col(a["ambiente_colore"])
	_env.ambient_light_energy = float(a["ambiente_energia"])
	_env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	_env.fog_light_color = foschia
	var fo: Array = a["foschia"]
	_env.fog_depth_begin = float(fo[0])
	_env.fog_depth_end = float(fo[1])
	_env.fog_depth_curve = float(a["foschia_curva"])
	_env.tonemap_mode = TONALITA.get(String(a["tonalita"]), Environment.TONE_MAPPER_AGX)
	_env.tonemap_exposure = float(a["esposizione"])
	_env.adjustment_brightness = float(a["luminosita"])
	_env.adjustment_contrast = float(a["contrasto"])
	_env.adjustment_saturation = float(a["saturazione"])
	_env.adjustment_color_correction = _tinte(_vec(a["tinta_ombre"]), _vec(a["tinta_luci"]))
	_env.glow_enabled = float(a["bagliore"]) > 0.0
	_env.glow_intensity = float(a["bagliore"])
	_env.glow_bloom = float(a["bagliore_velo"])
	_env.glow_hdr_threshold = float(a["bagliore_soglia"])
	_env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SCREEN
	_sole.light_energy = float(a["sole_energia"])
	_sole.light_color = _col(a["sole_colore"])
	_sole.shadow_opacity = float(a["ombre"])
	var g: Array = a["sole_gradi"]
	_sole.rotation_degrees = Vector3(float(g[0]), float(g[1]), float(g[2]))
	_forward_plus(a)


## Effetti che esistono solo nel renderer Forward+ (preset ALTO): ombre negli angoli, riflessi veri sul bagnato, luce
## che si vede nella foschia. Negli altri preset queste righe non fanno niente.
static func _forward_plus(a: Dictionary) -> void:
	var si := RenderingServer.get_current_rendering_method() == "forward_plus"
	_env.ssao_enabled = si
	_env.ssao_radius = 1.6
	_env.ssao_intensity = 2.2
	_env.ssao_light_affect = 0.15
	_env.ssr_enabled = si and float(a["bagnato"]) > 0.05
	_env.ssr_max_steps = 48
	_env.ssr_fade_in = 0.1
	_env.ssr_fade_out = 2.0
	_env.ssr_depth_tolerance = 0.4
	var v := float(a["volumetrica"])
	_env.volumetric_fog_enabled = si and v > 0.0
	_env.volumetric_fog_density = v
	_env.volumetric_fog_albedo = _col(a["nebbia_colore"]).lightened(0.4)
	_env.volumetric_fog_anisotropy = 0.35
	_env.volumetric_fog_length = 70.0
	_env.volumetric_fog_ambient_inject = 0.35
	_env.volumetric_fog_sky_affect = 0.0


## Colori diversi nelle ombre e nelle luci (tabella di 32 gradini, un canale alla volta).
static func _tinte(ombre: Vector3, luci: Vector3) -> Texture2D:
	if ombre == Vector3.ONE and luci == Vector3.ONE:
		return null
	var g := Gradient.new()
	var o := PackedFloat32Array()
	var c := PackedColorArray()
	for i in 32:
		var t := i / 31.0
		var k := ombre.lerp(luci, smoothstep(0.15, 0.75, t))
		k = k.lerp(Vector3.ONE, smoothstep(0.8, 1.0, t))
		o.append(t)
		c.append(Color(minf(t * k.x, 1.0), minf(t * k.y, 1.0), minf(t * k.z, 1.0)))
	g.offsets = o
	g.colors = c
	var tx := GradientTexture1D.new()
	tx.width = 256
	tx.gradient = g
	return tx


static func _col(v: Variant) -> Color:
	var a: Array = v
	return Color(float(a[0]), float(a[1]), float(a[2]))


static func _vec(v: Variant) -> Vector3:
	var a: Array = v
	return Vector3(float(a[0]), float(a[1]), float(a[2]))

## Alla chiusura del gioco (main.gd _exit_tree): quello che resta nelle variabili statiche va lasciato PRIMA che si spenga
## il motore grafico, se no ogni tanto il gioco va in errore mentre si chiude.
static func libera() -> void:
	_env = null
	_sole = null
	_cielo = null
