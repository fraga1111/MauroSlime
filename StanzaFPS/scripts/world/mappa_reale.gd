extends RefCounted
## Costruisce in partita una MAPPA REALE esportata da Blender (tools/blender_mappa.py --esporta):
## carica mappe/<id>/<id>.glb, rende solidi i pezzi che si devono toccare (per NOME dell'oggetto,
## vedi SOLIDI), chiude l'area giocabile con muri invisibili e mette cielo e sole.
## Scala: 1 metro della città = 1 metro di gioco (l'omino è alto 1,8 m come una persona vera).

const Config := preload("res://scripts/config.gd")
const Mappe := preload("res://scripts/world/mappe.gd")

## Oggetti del .glb che hanno una collisione (il nome comincia così). Il resto è solo grafica:
## chiome degli alberi, foglie delle palme, finestre, insegne (q_*), luci, mare.
const SOLIDI := ["terreno", "strada", "ciclabile", "marciapiede", "piazza", "pietra", "verde", "giochi",
		"parcheggio", "siepe", "tronco", "legno", "ferro", "palo", "cornice", "scogli", "vetro_auto",
		"facciata", "auto", "mattoni_fondo", "tetto"]
const ALTEZZA_MURI := 40.0


## nav_root: ciò su cui si cammina (serve alla navigazione dei nemici). main: per luce e ambiente.
static func build(id: String, nav_root: Node3D, main: Node) -> void:
	var scena: PackedScene = load("res://mappe/%s/%s.glb" % [id, id])
	var m := scena.instantiate() as Node3D
	m.name = "Mappa_" + id
	nav_root.add_child(m)

	var body := StaticBody3D.new()
	body.name = "Collisioni"
	body.collision_layer = Config.LAYER_WORLD
	body.collision_mask = 0
	nav_root.add_child(body)
	for n in m.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		if not _solido(String(mi.name)):
			continue
		var cs := CollisionShape3D.new()
		var forma := mi.mesh.create_trimesh_shape()
		forma.backface_collision = true      # da Blender alcune facce guardano in giù: solide da tutti e due i lati
		cs.shape = forma
		cs.transform = mi.global_transform
		body.add_child(cs)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON

	# muri invisibili sul bordo dell'area giocabile
	var b := Mappe.bordo()
	for i in b.size():
		var a: Vector3 = b[i]
		var c: Vector3 = b[(i + 1) % b.size()]
		var d := c - a
		var cs := CollisionShape3D.new()
		var box := BoxShape3D.new()
		box.size = Vector3(d.length() + 2.0, ALTEZZA_MURI, 1.0)
		cs.shape = box
		cs.position = (a + c) / 2.0 + Vector3(0, ALTEZZA_MURI / 2.0 - 1.0, 0)
		cs.rotation.y = atan2(-d.z, d.x)
		body.add_child(cs)

	_cielo_e_sole(main)


static func _solido(nome: String) -> bool:
	for s in SOLIDI:
		if nome.begins_with(s):
			return true
	return false


## All'aperto: cielo azzurro, sole con ombre, un po' di foschia in lontananza (nasconde la fine della mappa).
static func _cielo_e_sole(main: Node) -> void:
	var we := main.find_child("WorldEnvironment", true, false) as WorldEnvironment
	if we == null:
		for c in main.get_children():
			if c is WorldEnvironment:
				we = c
	if we:
		var env := we.environment
		var sky_mat := ProceduralSkyMaterial.new()
		sky_mat.sky_top_color = Color(0.25, 0.48, 0.85)
		sky_mat.sky_horizon_color = Color(0.72, 0.82, 0.95)
		sky_mat.ground_horizon_color = Color(0.72, 0.82, 0.95)
		sky_mat.ground_bottom_color = Color(0.2, 0.3, 0.4)
		var sky := Sky.new()
		sky.sky_material = sky_mat
		env.background_mode = Environment.BG_SKY
		env.sky = sky
		# luce d'ambiente neutra (dal cielo le ombre verrebbero blu)
		env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
		env.ambient_light_color = Color(0.78, 0.78, 0.8)
		env.ambient_light_energy = 0.55
		env.fog_enabled = true
		env.fog_light_color = Color(0.72, 0.82, 0.95)
		env.fog_density = 0.0025
		env.fog_sky_affect = 0.0
	var sole := DirectionalLight3D.new()
	sole.name = "Sole"
	sole.light_energy = 1.0
	sole.light_color = Color(1.0, 0.97, 0.9)
	sole.shadow_enabled = true
	sole.directional_shadow_max_distance = 140.0
	sole.rotation_degrees = Vector3(-50, 150, 0)
	main.add_child(sole)
