extends RefCounted
## Costruisce in partita una MAPPA REALE esportata da Blender (tools/blender_mappa.py --esporta):
## carica mappe/<id>/<id>.glb, rende solidi i pezzi che si devono toccare (per NOME dell'oggetto,
## vedi SOLIDI), chiude l'area giocabile con muri invisibili e mette cielo e sole (mappe/<id>/atmosfera.json).
## Scala: 1 metro della città = 1 metro di gioco (l'omino è alto 1,8 m come una persona vera).
## ZONA PICCOLA (world/mappe.gd, ZONE): si carica il suo ritaglio (o il .glb della mappa grande) e si tengono solo i
## quadretti (80 m) entro Config.DM_ZONE_VIEW dal bordo della zona; gli altri si buttano (niente grafica né
## collisioni) e una nebbia più fitta nasconde la fine della città.

const Config := preload("res://scripts/config.gd")
const Mappe := preload("res://scripts/world/mappe.gd")

## Oggetti del .glb che hanno una collisione (il nome comincia così). Il resto è solo grafica:
## chiome degli alberi, foglie delle palme, finestre, insegne (q_*), luci, mare.
const SOLIDI := ["terreno", "strada", "ciclabile", "marciapiede", "piazza", "pietra", "verde", "giochi",
		"parcheggio", "siepe", "tronco", "legno", "ferro", "palo", "cornice", "scogli", "vetro_auto",
		"facciata", "auto", "mattoni_fondo", "tetto", "muro_invisibile",
		"fioriera", "dehors", "veranda", "vetro_veranda", "motorino", "cassonetto"]
const ALTEZZA_MURI := 40.0

## RILIEVO delle superfici (fughe tra le pietre, grana dell'asfalto, crepe dell'intonaco): la texture del materiale
## (il nome comincia così) prende il rilievo mappe/rilievo/<nome>.webp, fatto da tools/mappa_rilievo.py.
## [quanto è profondo, ruvidità (1 = opaco, più basso = più lucido al sole)]. Tutto insieme: Config.MAPPA_RILIEVO.
const RILIEVO := {
	"asfalto": [1.0, 0.85], "chianche": [1.0, 0.6], "marciapiede": [1.0, 0.75], "spina_pesce": [1.0, 0.7],
	"basolato_chiaro": [1.0, 0.55], "basolato": [1.0, 0.5],
	"tufo": [1.0, 0.9], "pietra_blocchi": [1.0, 0.85], "intonaco_liscio": [1.0, 0.9],
	"intonaco_pannelli": [1.0, 0.9], "intonaco_vecchio": [1.0, 0.9], "intonaco": [1.0, 0.9],
}
## Materiali a TINTA UNITA (senza texture; il nome comincia così): [rilievo, quanto profondo, metri per ripetizione].
## Non hanno coordinate per le texture: il rilievo si proietta dai tre lati (costa di più: solo superfici grandi).
const RILIEVO_TINTA := {
	"facciata": ["intonaco_liscio", 1.0, 3.0], "cordolo": ["asfalto", 0.6, 1.5],
	"pietra_kursaal": ["intonaco_vecchio", 1.0, 3.0], "pietra_lastrico": ["intonaco_vecchio", 1.0, 3.0],
}
static var materiali_rilievo: Array[BaseMaterial3D] = []      # quelli della mappa caricata (per --fps_prove)


## nav_root: ciò su cui si cammina (serve alla navigazione dei nemici). main: per luce e ambiente.
static func build(id: String, nav_root: Node3D, main: Node) -> void:
	var base := Mappe.glb(id)
	var scena: PackedScene = load(Mappe.scena(id))
	var m := scena.instantiate() as Node3D
	m.name = "Mappa_" + id
	nav_root.add_child(m)

	var body := StaticBody3D.new()
	body.name = "Collisioni"
	body.collision_layer = Config.LAYER_WORLD
	body.collision_mask = 0
	nav_root.add_child(body)
	var vista := _vista_zona()
	materiali_rilievo.clear()
	var rilievo := Config.MAPPA_RILIEVO > 0.0 and not "--norilievo" in OS.get_cmdline_user_args()
	for n in m.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		if vista.size != Vector3.ZERO and not vista.intersects(mi.global_transform * mi.get_aabb()):
			mi.queue_free()                  # zona piccola: questo pezzo di città è troppo lontano
			continue
		if rilievo:
			for i in mi.mesh.get_surface_count():
				_dai_rilievo(mi.mesh.surface_get_material(i) as BaseMaterial3D)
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
		# zona piccola: niente nebbia fino alla distanza più lunga DENTRO la zona (diagonale del riquadro), poi
		# sale e copre tutto dove finisce la città ritagliata (DM_ZONE_VIEW più in là)
		var v2 := 2.0 * Config.DM_ZONE_VIEW
		var diag := Vector2(vista.size.x - v2, vista.size.z - v2).length()
		a["nebbia_inizio"] = maxf(diag, 60.0)
		a["nebbia_fine"] = maxf(diag, 60.0) + Config.DM_ZONE_FOG_FINE
		_buio_fuori(main, b)
	_cielo_e_sole(main, a)


## Mette rilievo e ruvidità a un materiale della mappa (tabelle RILIEVO e RILIEVO_TINTA).
static func _dai_rilievo(mat: BaseMaterial3D) -> void:
	if mat == null or mat in materiali_rilievo:
		return
	var file := ""
	var forza := 1.0
	if mat.albedo_texture:
		# "piccolo_tufo.png_10.webp" -> "tufo.png_10"
		var nome := mat.albedo_texture.resource_path.get_file()
		for z: Dictionary in Mappe.LIST:
			nome = nome.trim_prefix(String(z["id"]) + "_")
		for t: String in RILIEVO:
			if nome.begins_with(t):
				file = t
				forza = RILIEVO[t][0]
				mat.roughness = RILIEVO[t][1]
				break
	else:
		for t: String in RILIEVO_TINTA:
			if mat.resource_name.begins_with(t):
				file = RILIEVO_TINTA[t][0]
				forza = RILIEVO_TINTA[t][1]
				mat.uv1_triplanar = true
				mat.uv1_world_triplanar = true
				mat.uv1_scale = Vector3.ONE / float(RILIEVO_TINTA[t][2])
				break
	if file == "":
		return
	mat.normal_enabled = true
	mat.normal_texture = load("res://mappe/rilievo/%s.webp" % file)
	mat.normal_scale = forza * Config.MAPPA_RILIEVO
	materiali_rilievo.append(mat)


## ZONA PICCOLA: tutto ciò che si vede FUORI dal bordo (palazzi, strade, mare) è scurito, così si capisce dove
## non si può andare. Un velo nero davanti a tutto lo schermo: per ogni punto legge la profondità, ricava dove sta
## nel mondo e lo scurisce se è fuori dal poligono (il cielo resta com'è). Dentro/fuori sta in una MASCHERA vista
## dall'alto disegnata una volta all'avvio (_maschera): una lettura per pixel invece del conto sul poligono
## (sulla GT 710 il conto per ogni pixel costava ~3,5 ms a fotogramma).
const BUIO_SHADER := """
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, depth_test_disabled, cull_disabled, fog_disabled, shadows_disabled;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest;
uniform sampler2D maschera : filter_linear, repeat_disable;
uniform vec4 riquadro;          // xz dell'angolo della maschera, larghezza e profondità (metri di gioco)
uniform float buio = 0.78;
void vertex() {
	POSITION = vec4(VERTEX.xy, 1.0, 1.0);
}
void fragment() {
	float d = texture(depth_tex, SCREEN_UV).r;
	if (d <= 0.000001) { discard; }                          // cielo (profondità rovesciata: lontanissimo = 0)
	vec4 v = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, d, 1.0);
	v.xyz /= v.w;
	vec2 p = (INV_VIEW_MATRIX * vec4(v.xyz, 1.0)).xz;
	vec2 uv = (p - riquadro.xy) / riquadro.zw;
	float fuori = 1.0;
	if (uv.x > 0.0 && uv.x < 1.0 && uv.y > 0.0 && uv.y < 1.0) { fuori = texture(maschera, uv).r; }
	if (fuori < 0.01) { discard; }
	ALBEDO = vec3(0.0);
	ALPHA = buio * fuori;
}
"""
const MASCHERA_PX := 1.0        # metri per pixel della maschera


static func _buio_fuori(main: Node, bordo: Array) -> void:
	var pts := PackedVector2Array()
	for p in bordo:
		var v: Vector3 = p
		pts.append(Vector2(v.x, v.z))
	var r := Rect2(pts[0], Vector2.ZERO)
	for q in pts:
		r = r.expand(q)
	r = r.grow(Config.DM_ZONE_BUIO_SFUMA + 2.0)
	var sh := Shader.new()
	sh.code = BUIO_SHADER
	var mat := ShaderMaterial.new()
	mat.shader = sh
	mat.render_priority = Material.RENDER_PRIORITY_MAX      # dopo tutti gli altri trasparenti (mare, vetri)
	mat.set_shader_parameter("maschera", _maschera(pts, r))
	mat.set_shader_parameter("riquadro", Vector4(r.position.x, r.position.y, r.size.x, r.size.y))
	mat.set_shader_parameter("buio", Config.DM_ZONE_BUIO)
	var q := QuadMesh.new()
	q.size = Vector2(2, 2)
	var mi := MeshInstance3D.new()
	mi.name = "BuioFuoriZona"
	mi.mesh = q
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.extra_cull_margin = 16384.0                           # copre lo schermo: non va mai scartato
	main.add_child(mi)


## Maschera vista dall'alto sul riquadro r: 0 dentro il poligono, 1 fuori, sfumata sul bordo (DM_ZONE_BUIO_SFUMA).
static func _maschera(pts: PackedVector2Array, r: Rect2) -> ImageTexture:
	var w := int(ceil(r.size.x / MASCHERA_PX))
	var h := int(ceil(r.size.y / MASCHERA_PX))
	var img := Image.create(w, h, false, Image.FORMAT_L8)
	var n := pts.size()
	for iy in h:
		for ix in w:
			var p := r.position + Vector2((ix + 0.5) * r.size.x / w, (iy + 0.5) * r.size.y / h)
			var dist := INF
			for i in n:
				var a := pts[i]
				var ab := pts[(i + 1) % n] - a
				var t := clampf((p - a).dot(ab) / maxf(ab.length_squared(), 0.0001), 0.0, 1.0)
				dist = minf(dist, p.distance_to(a + ab * t))
			var k := 0.0 if Geometry2D.is_point_in_polygon(p, pts) else smoothstep(0.0, Config.DM_ZONE_BUIO_SFUMA, dist)
			img.set_pixel(ix, iy, Color(k, k, k))
	return ImageTexture.create_from_image(img)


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
	"tonalita": "filmic",  # resa dei colori: "agx" (caldi e saturi, come un film), "filmic", "aces", "lineare"
	"riflessi_cielo": true,  # false = vetri e superfici lucide non riflettono il cielo (finestre scure, non azzurre)
}
const TONALITA := {"agx": Environment.TONE_MAPPER_AGX, "filmic": Environment.TONE_MAPPER_FILMIC,
		"aces": Environment.TONE_MAPPER_ACES, "lineare": Environment.TONE_MAPPER_LINEAR}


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
		if a.has("nebbia_inizio"):              # zona piccola: nebbia solo oltre il bordo (vedi build)
			env.fog_mode = Environment.FOG_MODE_DEPTH
			env.fog_depth_begin = float(a["nebbia_inizio"])
			env.fog_depth_end = float(a["nebbia_fine"])
			env.fog_density = 1.0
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
	sole.directional_shadow_max_distance = float(a["ombre_distanza"])
	var g: Array = a["sole_gradi"]
	sole.rotation_degrees = Vector3(float(g[0]), float(g[1]), float(g[2]))
	main.add_child(sole)
