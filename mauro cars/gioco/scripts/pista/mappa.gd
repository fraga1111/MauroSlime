extends RefCounted
## LA CITTÀ: carica mappa/bari_pista.glb (la Bari di Mauro of Duty ritagliata lungo la pista da
## tools/ritaglia_mappa.py) e mette cielo, sole e foschia (mappa/atmosfera.json, come in Mauro of Duty).
## Collisioni: solo il SUOLO vicino alla pista (strade, piazze, marciapiedi: le macchine ci si appoggiano) e le
## facciate vicine per la telecamera. Di lato le macchine urtano solo le transenne (scripts/pista/pista.gd),
## quindi palazzi, alberi e lampioni lontani dalla pista non servono alla fisica: si carica molto meno.

const Config := preload("res://scripts/config.gd")

const FILE := "res://mappa/bari_pista.glb"
const DETTAGLI := "res://mappa/bari_vecchia_dettagli.glb"
const Facciate := preload("res://scripts/pista/facciate.gd")
const ATMOSFERA_FILE := "res://mappa/atmosfera.json"
const SUOLO := ["terreno", "strada", "ciclabile", "marciapiede", "piazza", "verde", "parcheggio", "banchina", "molo"]
const PER_CAMERA := ["facciata", "tetto", "mattoni_fondo"]
const VICINO := 60.0             # metri dalla pista entro cui il suolo ha la collisione

## Oggetti che fanno ombra (solo i volumi grandi: come in Mauro of Duty) e dettagli che si vedono solo da vicino.
const OMBRE := ["facciata", "tetto", "tronco", "chioma", "palma", "pietra_colonna", "legno", "siepe", "mattoni_fondo", "pietra"]
const VICINI := {"cornice_mura": 0.0, "cornice_banchina": 0.0, "ferro": 130.0, "q_": 130.0, "clima": 110.0, "motorino": 110.0,
		"tenda": 130.0, "insegna": 130.0, "serranda": 150.0, "portone": 150.0, "pannello": 130.0, "cisterna": 130.0,
		"ghisa": 110.0, "strisce": 160.0, "persiana": 190.0, "finestra": 220.0, "cornice": 220.0, "cestino": 110.0,
		"cassonetto": 130.0, "segnale": 130.0, "fiori": 150.0, "vaso": 110.0, "panno": 130.0}


## Carica la città sotto radice. pista_pos: punti della pista (per sapere cosa è "vicino").
static func costruisci(radice: Node3D, pista_pos: PackedVector3Array) -> void:
	var scena: PackedScene = load(FILE)
	var m := scena.instantiate() as Node3D
	m.name = "Bari"
	radice.add_child(m)
	var dettagli := (load(DETTAGLI) as PackedScene).instantiate()
	radice.add_child(dettagli)
	for settore: MeshInstance3D in dettagli.find_children("*", "MeshInstance3D", true, false):
		settore.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		settore.visibility_range_end = 105.0
		settore.visibility_range_end_margin = 8.0
	var suolo := StaticBody3D.new()
	suolo.name = "Suolo"
	suolo.collision_layer = Config.LAYER_SUOLO
	suolo.collision_mask = 0
	radice.add_child(suolo)
	var muri := StaticBody3D.new()
	muri.name = "Facciate"
	muri.collision_layer = Config.LAYER_PALAZZI
	muri.collision_mask = 0
	radice.add_child(muri)
	# riquadri della pista (per non controllare 1600 punti a ogni pezzo)
	var pezzi: Array[AABB] = []
	for i in range(0, pista_pos.size(), 25):
		var box := AABB(pista_pos[i], Vector3.ZERO)
		for k in range(i, mini(i + 26, pista_pos.size())):
			box = box.expand(pista_pos[k])
		box = box.grow(VICINO)
		box.position.y = -50.0
		box.size.y = 200.0
		pezzi.append(box)
	for n in m.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		var nome := String(mi.name)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if _inizia(nome, OMBRE) \
				else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var lontano := _distanza_max(nome)
		if lontano > 0.0:
			mi.visibility_range_end = lontano
			mi.visibility_range_end_margin = 10.0
		if nome.begins_with("muro_invisibile"):
			mi.visible = false
			continue
		var per_suolo := _inizia(nome, SUOLO)
		var per_camera := _inizia(nome, PER_CAMERA)
		if not per_suolo and not per_camera:
			continue
		var box := mi.global_transform * mi.get_aabb()
		var vicino := false
		for b in pezzi:
			if b.intersects(box):
				vicino = true
				break
		if not vicino:
			continue
		var cs := CollisionShape3D.new()
		var forma := mi.mesh.create_trimesh_shape()
		forma.backface_collision = true
		cs.shape = forma
		cs.transform = mi.global_transform
		(suolo if per_suolo else muri).add_child(cs)
	Facciate.costruisci(radice, [m, dettagli] as Array[Node])


static func _inizia(nome: String, lista: Array) -> bool:
	for s in lista:
		if nome.begins_with(s):
			return true
	return false


static func _distanza_max(nome: String) -> float:
	for s in VICINI:
		if nome.begins_with(s):
			return VICINI[s]
	return 0.0


# ---------------------------------------------------------------- cielo e sole

const ATMOSFERA := {
	"cielo_alto": [0.25, 0.48, 0.85], "cielo_orizzonte": [0.72, 0.82, 0.95], "cielo_terra": [0.2, 0.3, 0.4],
	"ambiente_colore": [0.78, 0.78, 0.8], "ambiente_energia": 0.55,
	"nebbia_colore": [0.72, 0.82, 0.95], "nebbia_densita": 0.0025,
	"sole_colore": [1.0, 0.97, 0.9], "sole_energia": 1.0, "sole_gradi": [-50, 150, 0], "ombre_distanza": 140.0,
	"esposizione": 1.0, "luminosita": 1.0, "contrasto": 1.0, "saturazione": 1.0, "bagliore": 0.8,
	"tonalita": "filmic", "riflessi_cielo": true,
}
const TONALITA := {"agx": Environment.TONE_MAPPER_AGX, "filmic": Environment.TONE_MAPPER_FILMIC,
		"aces": Environment.TONE_MAPPER_ACES, "lineare": Environment.TONE_MAPPER_LINEAR}
## La città è ritagliata (130 m intorno alla pista): la foschia comincia prima e copre dove finisce.
const NEBBIA_INIZIO := 180.0
const NEBBIA_FINE := 420.0


static func cielo_e_sole(radice: Node3D, env: Environment) -> DirectionalLight3D:
	var a := ATMOSFERA.duplicate()
	var f := FileAccess.open(ATMOSFERA_FILE, FileAccess.READ)
	if f:
		var letto: Variant = JSON.parse_string(f.get_as_text())
		if letto is Dictionary:
			a.merge(letto, true)
	var sky_mat := ProceduralSkyMaterial.new()
	sky_mat.sky_top_color = _col(a["cielo_alto"])
	sky_mat.sky_horizon_color = _col(a["cielo_orizzonte"])
	sky_mat.ground_horizon_color = _col(a["cielo_orizzonte"])
	sky_mat.ground_bottom_color = _col(a["cielo_terra"])
	var sky := Sky.new()
	sky.sky_material = sky_mat
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = _col(a["ambiente_colore"])
	env.ambient_light_energy = float(a["ambiente_energia"])
	env.fog_enabled = true
	env.fog_light_color = _col(a["nebbia_colore"])
	env.fog_mode = Environment.FOG_MODE_DEPTH
	env.fog_depth_begin = NEBBIA_INIZIO
	env.fog_depth_end = NEBBIA_FINE
	env.fog_density = 1.0
	env.fog_sky_affect = 0.0
	env.tonemap_mode = TONALITA.get(String(a["tonalita"]), Environment.TONE_MAPPER_FILMIC)
	env.tonemap_exposure = float(a["esposizione"])
	if not bool(a["riflessi_cielo"]):
		env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	env.adjustment_enabled = true
	env.adjustment_brightness = float(a["luminosita"])
	env.adjustment_contrast = float(a["contrasto"])
	env.adjustment_saturation = float(a["saturazione"])
	env.glow_enabled = float(a["bagliore"]) > 0.0
	env.glow_intensity = float(a["bagliore"])
	var sole := DirectionalLight3D.new()
	sole.name = "Sole"
	sole.light_energy = float(a["sole_energia"])
	sole.light_color = _col(a["sole_colore"])
	sole.shadow_enabled = true
	# ombre più leggere che in Mauro of Duty (schede video deboli): 2 fasce invece di 4, e non troppo lontano
	sole.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sole.directional_shadow_max_distance = minf(float(a["ombre_distanza"]), Config.OMBRE_DISTANZA)
	var g: Array = a["sole_gradi"]
	sole.rotation_degrees = Vector3(float(g[0]), float(g[1]), float(g[2]))
	radice.add_child(sole)
	return sole


static func _col(v: Variant) -> Color:
	var a: Array = v
	return Color(float(a[0]), float(a[1]), float(a[2]))
