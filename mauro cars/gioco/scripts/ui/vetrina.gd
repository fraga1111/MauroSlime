extends SubViewportContainer
## VETRINA DEL MENU: solo la macchina scelta, al centro di uno studio buio, che gira piano. Sotto ha una luce del suo
## colore ("neon" in dati/macchine.gd). Ha un suo mondo 3D (non serve caricare Bari per il menu).

const ModelloAuto := preload("res://scripts/auto/modello_auto.gd")
const Macchine := preload("res://scripts/dati/macchine.gd")
const Stile := preload("res://scripts/ui/stile.gd")

const GIRO := 0.3                # radianti al secondo
const POSA := PI + 0.65          # da dove parte: di tre quarti, col muso verso chi guarda
const ENTRA_DA := 5.0            # la macchina nuova arriva di lato, da tanti metri
const CAM_DISTANZA := 8.6        # telecamera: distanza per le auto normali...
const CAM_ALTEZZA := 0.3         # ...e quanto si allontana per le alte (la vela della Corsara): altezza / questo numero
const SOLO_AUTO := 1             # strato grafico dell'auto: la luce dietro illumina lei e non il pavimento
const PAVIMENTO := 2

## Il cielo non si vede (lo sfondo è buio): serve solo per i riflessi sulla carrozzeria, come i pannelli di luce di
## uno studio fotografico. Senza, la Broksvagen nera sparirebbe nel buio.
const RIFLESSI := "
shader_type sky;
uniform vec3 neon : source_color = vec3(1.0);
void sky() {
	vec3 d = EYEDIR;
	float alto = smoothstep(0.35, 0.5, d.y) * (1.0 - smoothstep(0.85, 0.95, d.y));
	float pannelli = alto * smoothstep(0.25, 0.4, abs(d.x));
	float bordo = exp(-abs(d.y - 0.08) * 9.0);
	COLOR = vec3(0.012) + vec3(0.95, 0.97, 1.0) * pannelli * 1.5 + neon * bordo * 0.35;
}
"

var _vp: SubViewport
var _piatto: Node3D
var _scelta := []
var _auto: ModelloAuto
var _riflessi: ShaderMaterial
var _luci_sotto: Array[OmniLight3D] = []
var _cam: Camera3D
var _luce_dietro: SpotLight3D
var _arrivo: Tween


func _ready() -> void:
	stretch = true
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_vp = SubViewport.new()
	_vp.own_world_3d = true
	_vp.msaa_3d = Viewport.MSAA_4X
	add_child(_vp)
	_riflessi = ShaderMaterial.new()
	var sh := Shader.new()
	sh.code = RIFLESSI
	_riflessi.shader = sh
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Stile.FONDO
	env.sky = Sky.new()
	env.sky.sky_material = _riflessi
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.6, 0.64, 0.75)
	env.ambient_light_energy = 0.35
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.glow_enabled = true
	env.glow_intensity = 0.4
	var we := WorldEnvironment.new()
	we.environment = env
	_vp.add_child(we)
	_cam = Camera3D.new()
	_cam.fov = 32.0
	_vp.add_child(_cam)
	_inquadra(CAM_DISTANZA)
	_faro(Vector3(-4.5, 5.5, 5.0), Color(1.0, 0.96, 0.9), 9.0)
	_faro(Vector3(5.0, 3.5, 3.5), Color(0.75, 0.85, 1.0), 3.5)
	_luce_dietro = _faro(Vector3(2.5, 3.5, -5.5), Color.WHITE, 9.0)
	_luce_dietro.light_cull_mask = SOLO_AUTO
	# pavimento: riceve solo i fari (niente luce d'ambiente), così lontano sfuma nel buio dello sfondo
	var suolo := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(60, 60)
	suolo.mesh = pm
	suolo.layers = PAVIMENTO
	var m := ShaderMaterial.new()
	var ss := Shader.new()
	ss.code = "
shader_type spatial;
render_mode ambient_light_disabled;
uniform vec3 fondo : source_color;
void fragment() {
	ALBEDO = vec3(0.05);
	ROUGHNESS = 0.55;
	SPECULAR = 0.35;
	EMISSION = fondo;
}
"
	m.shader = ss
	m.set_shader_parameter("fondo", Stile.FONDO)
	suolo.material_override = m
	_vp.add_child(suolo)
	_piatto = Node3D.new()
	_piatto.rotation.y = POSA
	_vp.add_child(_piatto)
	for z in [-1.3, 0.0, 1.3]:                             # neon sotto la scocca: girano con l'auto
		var l := OmniLight3D.new()
		l.position = Vector3(0, 0.3, z)
		l.omni_range = 3.4
		l.omni_attenuation = 1.4
		l.light_energy = 3.0
		l.light_specular = 0.0
		_piatto.add_child(l)
		_luci_sotto.append(l)


func _faro(da: Vector3, col: Color, forza: float) -> SpotLight3D:
	var sp := SpotLight3D.new()
	sp.position = da
	sp.spot_range = 16.0
	sp.spot_angle = 34.0
	sp.light_energy = forza
	sp.light_color = col
	sp.shadow_enabled = true
	_vp.add_child(sp)
	sp.look_at(Vector3(0, 0.4, 0))
	return sp


## Mette in vetrina la macchina. verso = da che lato arriva (-1 sinistra, +1 destra, 0 = è già lì).
func mostra(macchina: String, colore: Color, verso := 0) -> void:
	var nuova := [macchina, colore]
	if nuova == _scelta:
		return
	_scelta = nuova
	if _auto:
		_auto.queue_free()
	var dati := Macchine.dati(macchina)
	_auto = ModelloAuto.new()
	_auto.setup(dati, colore)
	# il centro del giro è a metà macchina, non tra gli assi
	_auto.position.z = (float(dati.get("davanti", 0.0)) - float(dati.get("dietro", 0.0))) / 2.0
	_piatto.add_child(_auto)
	var neon: Color = dati["neon"]
	_riflessi.set_shader_parameter("neon", neon)
	for l in _luci_sotto:
		l.light_color = neon
	_luce_dietro.light_color = neon.lerp(Color.WHITE, 0.35)
	if _arrivo:
		_arrivo.kill()
	var lontano := maxf(CAM_DISTANZA, _alta() / CAM_ALTEZZA)
	_piatto.position.x = ENTRA_DA * verso
	if verso == 0:
		_inquadra(lontano)
	else:
		_piatto.rotation.y = POSA
		_arrivo = create_tween().set_parallel()
		_arrivo.tween_method(_inquadra, _cam.position.z, lontano, 0.45).set_trans(Tween.TRANS_QUART).set_ease(Tween.EASE_OUT)
		_arrivo.tween_property(_piatto, "position:x", 0.0, 0.45).set_trans(Tween.TRANS_QUART).set_ease(Tween.EASE_OUT)


## Telecamera a tanti metri: più è lontana, più guarda in alto (l'auto resta appoggiata alla stessa altezza dello schermo).
func _inquadra(lontano: float) -> void:
	_cam.position = Vector3(0.0, 1.5, lontano)
	_cam.look_at(Vector3(0.0, 0.42 + (lontano - CAM_DISTANZA) * 0.13, 0.0))


## Quanto è alta l'auto con tutto quello che ha sopra (alettone, vela).
func _alta() -> float:
	var alta := 0.0
	for n in _auto.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		alta = maxf(alta, (mi.global_transform * mi.get_aabb()).end.y)
	return alta


func _process(delta: float) -> void:
	if visible:
		_piatto.rotation.y += GIRO * delta
