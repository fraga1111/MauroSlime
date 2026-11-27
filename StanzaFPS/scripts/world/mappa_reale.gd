extends RefCounted
## Costruisce in partita una MAPPA REALE esportata da Blender (tools/blender_mappa.py --esporta):
## carica mappe/<id>/<id>.glb, rende solidi i pezzi che si devono toccare (per NOME dell'oggetto,
## vedi SOLIDI), chiude l'area giocabile con muri invisibili e mette cielo e sole (mappe/<id>/atmosfera.json).
## Scala: 1 metro della città = 1 metro di gioco (l'omino è alto 1,8 m come una persona vera).
## ZONA PICCOLA (world/mappe.gd, ZONE): si carica il .glb della mappa grande ("base") ma si tengono solo i
## quadretti (80 m) entro Config.DM_ZONE_VIEW dal bordo della zona; gli altri si buttano (niente grafica né
## collisioni) e una nebbia più fitta nasconde la fine della città.

const Config := preload("res://scripts/config.gd")
const Mappe := preload("res://scripts/world/mappe.gd")

## Oggetti del .glb che hanno una collisione (il nome comincia così). Il resto è solo grafica:
## chiome degli alberi, foglie delle palme, finestre, insegne (q_*), luci, mare.
const SOLIDI := ["terreno", "strada", "ciclabile", "marciapiede", "piazza", "pietra", "verde", "giochi",
		"parcheggio", "siepe", "tronco", "legno", "ferro", "palo", "cornice", "scogli", "vetro_auto",
		"facciata", "auto", "mattoni_fondo", "tetto", "muro_invisibile"]
const ALTEZZA_MURI := 40.0


## nav_root: ciò su cui si cammina (serve alla navigazione dei nemici). main: per luce e ambiente.
static func build(id: String, nav_root: Node3D, main: Node) -> void:
	var base := Mappe.glb(id)
	var scena: PackedScene = load("res://mappe/%s/%s.glb" % [base, base])
	var m := scena.instantiate() as Node3D
	m.name = "Mappa_" + id
	nav_root.add_child(m)

	var body := StaticBody3D.new()
	body.name = "Collisioni"
	body.collision_layer = Config.LAYER_WORLD
	body.collision_mask = 0
	nav_root.add_child(body)
	var vista := _vista_zona()
	for n in m.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		if vista.size != Vector3.ZERO and not vista.intersects(mi.global_transform * mi.get_aabb()):
			mi.queue_free()                  # zona piccola: questo pezzo di città è troppo lontano
			continue
		# ombre solo dai volumi grandi: i dettagli piccoli (ringhiere, persiane, cordoli...) rifatti per ogni
		# cascata d'ombra triplicavano i triangoli (GT 710: da 4,5 a ~1,5 milioni)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if _con_ombra(String(mi.name)) 				else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		# dettagli piccoli: oltre una certa distanza non si disegnano (la mappa è a quadretti da 80 m, esporta.py)
		var lontano := _distanza_max(String(mi.name))
		if lontano > 0.0:
			mi.visibility_range_end = lontano
			mi.visibility_range_end_margin = 10.0
		if not _solido(String(mi.name)):
			continue
		var cs := CollisionShape3D.new()
		var forma := mi.mesh.create_trimesh_shape()
		forma.backface_collision = true      # da Blender alcune facce guardano in giù: solide da tutti e due i lati
		cs.shape = forma
		cs.transform = mi.global_transform
		body.add_child(cs)
		if String(mi.name).begins_with("muro_invisibile"):   # muri sul mare (banchine.py): solidi ma non si vedono
			mi.visible = false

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

	var a := _atmosfera(base)
	if vista.size != Vector3.ZERO:
		a["nebbia_densita"] = maxf(float(a["nebbia_densita"]), Config.DM_ZONE_FOG)
	_cielo_e_sole(main, a)


## Zona piccola: il riquadro (dal bordo + Config.DM_ZONE_VIEW) dove la città si disegna. Vuoto = mappa intera.
static func _vista_zona() -> AABB:
	if Mappe.zona().is_empty():
		return AABB()
	var box := Mappe.nav_aabb()
	return box.grow(Config.DM_ZONE_VIEW)


## Oggetti del .glb che fanno ombra (il nome comincia così): solo i volumi grandi.
const OMBRE := ["facciata", "tetto", "tronco", "chioma", "palma", "auto", "pietra_colonna", "legno", "siepe",
		"mattoni_fondo", "pietra"]


## Dettagli che si disegnano solo da vicino (metri dal centro del quadretto, che è largo 80 m: +40 di margine).
## Misurato con --fps_prove (main.gd): sulla GT 710 ferro, persiane, finestre e cornici di tutta la città
## costavano ~11 ms a fotogramma.
const VICINI := {"cornice_mura": 0.0, "cornice_banchina": 0.0, "ferro": 130.0, "q_": 130.0, "clima": 110.0, "motorino": 110.0, "tenda": 130.0, "insegna": 130.0,
		"serranda": 150.0, "portone": 150.0, "pannello": 130.0, "cisterna": 130.0, "ghisa": 110.0, "strisce": 160.0,
		"persiana": 190.0, "finestra": 220.0, "cornice": 220.0, "cestino": 110.0, "cassonetto": 130.0,
		"segnale": 130.0, "fiori": 150.0, "vaso": 110.0, "panno": 130.0}


static func _distanza_max(nome: String) -> float:
	for s in VICINI:
		if nome.begins_with(s):
			return VICINI[s]
	return 0.0


static func _con_ombra(nome: String) -> bool:
	for s in OMBRE:
		if nome.begins_with(s):
			return true
	return false


static func _solido(nome: String) -> bool:
	for s in SOLIDI:
		if nome.begins_with(s):
			return true
	return false


## Valori di mappe/<id>/atmosfera.json (giorno/sera: si cambia lì, senza Blender). Chiave mancante = default.
const ATMOSFERA := {
	"cielo_alto": [0.25, 0.48, 0.85], "cielo_orizzonte": [0.72, 0.82, 0.95], "cielo_terra": [0.2, 0.3, 0.4],
	"ambiente_colore": [0.78, 0.78, 0.8], "ambiente_energia": 0.55,
	"nebbia_colore": [0.72, 0.82, 0.95], "nebbia_densita": 0.0025,
	"sole_colore": [1.0, 0.97, 0.9], "sole_energia": 1.0, "sole_gradi": [-50, 150, 0], "ombre_distanza": 140.0,
	# regolazioni di tutta l'immagine (1 = come esce): meno di 1 = più scuro / meno contrasto / colori più spenti
	"esposizione": 1.0, "luminosita": 1.0, "contrasto": 1.0, "saturazione": 1.0,
	"bagliore": 0.8,       # alone intorno a ciò che brilla (lampioni, strisce): 0 = niente
}


static func _atmosfera(id: String) -> Dictionary:
	var a := ATMOSFERA.duplicate()
	var f := FileAccess.open("res://mappe/%s/atmosfera.json" % id, FileAccess.READ)
	if f:
		var letto: Variant = JSON.parse_string(f.get_as_text())
		if letto is Dictionary:
			a.merge(letto, true)
	return a


static func _col(v: Variant) -> Color:
	var a: Array = v
	return Color(float(a[0]), float(a[1]), float(a[2]))


## All'aperto: cielo, sole con ombre, un po' di foschia in lontananza (nasconde la fine della mappa).
static func _cielo_e_sole(main: Node, a: Dictionary) -> void:
	var we := main.find_child("WorldEnvironment", true, false) as WorldEnvironment
	if we == null:
		for c in main.get_children():
			if c is WorldEnvironment:
				we = c
	if we:
		var env := we.environment
		var sky_mat := ProceduralSkyMaterial.new()
		sky_mat.sky_top_color = _col(a["cielo_alto"])
		sky_mat.sky_horizon_color = _col(a["cielo_orizzonte"])
		sky_mat.ground_horizon_color = _col(a["cielo_orizzonte"])
		sky_mat.ground_bottom_color = _col(a["cielo_terra"])
		var sky := Sky.new()
		sky.sky_material = sky_mat
		env.background_mode = Environment.BG_SKY
		env.sky = sky
		# luce d'ambiente neutra (dal cielo le ombre verrebbero blu)
		env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
		env.ambient_light_color = _col(a["ambiente_colore"])
		env.ambient_light_energy = float(a["ambiente_energia"])
		env.fog_enabled = true
		env.fog_light_color = _col(a["nebbia_colore"])
		env.fog_density = float(a["nebbia_densita"])
		env.fog_sky_affect = 0.0
		env.tonemap_exposure = float(a["esposizione"])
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
	sole.directional_shadow_max_distance = float(a["ombre_distanza"])
	var g: Array = a["sole_gradi"]
	sole.rotation_degrees = Vector3(float(g[0]), float(g[1]), float(g[2]))
	main.add_child(sole)
