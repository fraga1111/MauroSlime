extends SubViewportContainer
## VETRINA DEL MENU: la macchina scelta (col suo colore) su un piatto che gira, sotto i fari.
## Ha un suo mondo 3D (non serve caricare Bari per il menu).

const ModelloAuto := preload("res://scripts/auto/modello_auto.gd")
const Macchine := preload("res://scripts/dati/macchine.gd")

const GIRO := 0.35               # radianti al secondo del piatto

var _vp: SubViewport
var _piatto: Node3D
var _scelta := []


func _ready() -> void:
	stretch = true
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_vp = SubViewport.new()
	_vp.own_world_3d = true
	_vp.transparent_bg = true
	_vp.msaa_3d = Viewport.MSAA_4X
	add_child(_vp)
	var env := Environment.new()
	env.background_mode = Environment.BG_CLEAR_COLOR
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.55, 0.55, 0.65)
	env.ambient_light_energy = 0.5
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.glow_enabled = true
	env.glow_intensity = 0.5
	var we := WorldEnvironment.new()
	we.environment = env
	_vp.add_child(we)
	var cam := Camera3D.new()
	cam.position = Vector3(0.0, 2.3, 7.4)
	cam.fov = 40.0
	_vp.add_child(cam)
	cam.look_at(Vector3(0.0, 0.75, 0.0))
	var sole := DirectionalLight3D.new()
	sole.rotation_degrees = Vector3(-50, 30, 0)
	sole.light_energy = 1.2
	sole.shadow_enabled = true
	_vp.add_child(sole)
	for x in [-4.0, 4.0]:
		var sp := SpotLight3D.new()
		sp.position = Vector3(x, 6.0, 3.0)
		sp.spot_range = 14.0
		sp.spot_angle = 30.0
		sp.light_energy = 6.0
		sp.light_color = Color(1.0, 0.85, 0.6) if x < 0 else Color(0.7, 0.8, 1.0)
		sp.shadow_enabled = true
		_vp.add_child(sp)
		sp.look_at(Vector3(0, 0.5, 0))
	# pedana: disco scuro con l'anello rosso
	var disco := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = 3.4
	cm.bottom_radius = 3.5
	cm.height = 0.12
	disco.mesh = cm
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(0.08, 0.08, 0.09)
	m.metallic = 0.5
	m.roughness = 0.25
	disco.material_override = m
	disco.position.y = -0.06
	_vp.add_child(disco)
	var anello := MeshInstance3D.new()
	var tm := TorusMesh.new()
	tm.inner_radius = 3.38
	tm.outer_radius = 3.5
	anello.mesh = tm
	var rm := StandardMaterial3D.new()
	rm.albedo_color = Color(0.9, 0.08, 0.05)
	rm.emission_enabled = true
	rm.emission = Color(0.9, 0.08, 0.05)
	rm.emission_energy_multiplier = 2.0
	anello.material_override = rm
	_vp.add_child(anello)
	_piatto = Node3D.new()
	_vp.add_child(_piatto)


func mostra(macchina: String, colore: Color) -> void:
	var nuova := [macchina, colore]
	if nuova == _scelta:
		return
	_scelta = nuova
	for c in _piatto.get_children():
		c.queue_free()
	var auto := ModelloAuto.new()
	auto.setup(Macchine.dati(macchina), colore)
	auto.rotation.y = 0.0
	_piatto.add_child(auto)


func _process(delta: float) -> void:
	if _piatto:
		_piatto.rotation.y += GIRO * delta
