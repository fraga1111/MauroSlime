extends RefCounted
## I MATERIALI DELLA CITTÀ (al posto di quelli a tinta unita di bari_pista.glb, che resta com'è):
## - SUOLO: marciapiedi, piazze, basolato: texture di prima + sporco, ombra ai piedi dei palazzi, bagnato e pozzanghere;
## - MURO: facciate, pietra, cornici: stessi colori + macchie, colature sotto le cornici, umidità in basso, intonaco
##   scrostato; più scuri quando piove;
## - FOTO: le facciate dalle foto (facciate.gd): col sole sono illuminate da sé (la luce è già nella foto), di notte no;
## - vetri delle finestre che riflettono il cielo, mare con le onde, lampade dei lampioni.
## BAGNATO è il pezzo comune con l'asfalto (strada.gd). Preset BASSO: restano i materiali vecchi.

const DIR := "res://pista/"
const SUOLI := ["marciapiede", "piazza", "strada_basolato", "ciclabile", "banchina", "molo", "terreno", "cordolo", "pietra_lastrico",
		"verde", "terra_aiuola"]
const MURI := ["facciata", "pietra", "zoccolo", "cornice", "mattoni", "grondaia", "tetto",
		"serranda", "persiana", "tapparella", "portone", "infisso"]
const DOGHE := {"serranda": 0.105, "persiana": 0.062, "tapparella": 0.055}      # metri tra una stecca e l'altra
const LASTRE := {"marciapiede": 0.5, "terreno": 1.0, "banchina": 0.8}
const SCROSTA := ["facciata"]                     # dove si stacca l'intonaco

## Quanto è bagnato un punto. Vuole: uniform macchie; dà pozza (0..1). Le pozzanghere stanno nei punti "bassi" della
## texture delle macchie, solo sul piano; i cerchi delle gocce si muovono (solo vicino).
const BAGNATO := """
global uniform float bagnato;
global uniform float pioggia;
float cerchi(vec2 p, float t) {
	vec2 c = floor(p);
	vec2 h = fract(sin(vec2(dot(c, vec2(127.1, 311.7)), dot(c, vec2(269.5, 183.3)))) * 43758.5453);
	float k = fract(t + h.x);
	float d = length(fract(p) - 0.25 - 0.5 * h) - k * 0.33;
	return sin(d * 62.0) * exp(-abs(d) * 26.0) * (1.0 - k);
}
void bagna(vec2 p, vec3 sopra, float conca, float vicino, inout vec3 c, inout float ruvido, inout vec3 n, inout float spec, out float specchio) {
	float piano = smoothstep(0.93, 0.985, sopra.y);
	float alt = texture(macchie, p / 31.0).r * 0.55 + texture(macchie, p.yx / 9.1).g * 0.35 + conca * 0.25;
	float s = mix(0.95, 0.44, bagnato);
	float pozza = smoothstep(s, s + 0.07, alt) * piano * step(0.02, bagnato);
	float umido = bagnato * (0.75 + 0.25 * smoothstep(0.25, 0.6, alt));
	c *= mix(1.0, 0.58, umido);
	c *= 1.0 - 0.45 * pozza;
	ruvido = mix(ruvido, 0.20 + 0.28 * (1.0 - alt), umido * piano);
	ruvido = mix(ruvido, 0.05, pozza);
	spec = mix(spec, 0.6, umido);
	// l'acqua specchia più del vero: così le luci e il cielo si vedono anche guardando in basso
	specchio = umido * piano * 0.10 + pozza * 0.22;
	c = mix(c, vec3(0.75, 0.80, 0.82), specchio);
	vec3 pari = vec3(0.0, 1.0, 0.0);
	if (pioggia > 0.0 && vicino > 0.0) {
		float o = cerchi(p * 2.3, TIME * 1.3) + cerchi(p * 3.1 + 7.7, TIME * 1.7);
		pari = normalize(vec3(dFdx(o), 9.0, dFdy(o)) * vec3(1.0, 1.0, 1.0) + vec3(o * 0.5, 0.0, o * 0.35) * vicino * pioggia * 3.0);
	}
	n = normalize(mix(n, sopra, umido * 0.75));
	n = normalize(mix(n, pari, pozza));
}
"""

const SUOLO := """
shader_type spatial;
render_mode cull_disabled;
uniform sampler2D foto : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec3 colore = vec3(1.0);
uniform float lastre = 0.0;
uniform float prato = 0.0;
uniform sampler2D macchie : repeat_enable, filter_linear_mipmap;
uniform sampler2D citta : repeat_disable, filter_linear;
uniform vec4 rett;
varying vec3 w;
varying vec3 su;
#BAGNATO
void vertex() {
	w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	su = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	su *= su.y < 0.0 ? -1.0 : 1.0;
}
void fragment() {
	vec2 p = w.xz;
	float ombra = texture(citta, (p - rett.xy) / rett.zw).r;
	vec3 m = texture(macchie, p / 37.0).rgb;
	vec3 m2 = texture(macchie, p.yx / 7.3).rgb;
	vec3 c = texture(foto, UV).rgb * colore;
	c *= 1.0 + (m.r - 0.5) * 0.42 + (m2.g - 0.5) * 0.30;
	c = mix(c, c * vec3(0.56, 0.52, 0.46), smoothstep(0.50, 0.75, m2.r * 0.55 + m.g * 0.45) * 0.55 + ombra * 0.35);
	float vicino = 1.0 - smoothstep(12.0, 40.0, -VERTEX.z);
	float ruvido = 0.86;
	float spec = 0.22;
	vec3 n = su;
	if (lastre > 0.0) {                                            // marciapiedi: lastre di cemento
		vec2 l = p / lastre;
		vec2 f = abs(fract(l) - 0.5);
		float fuga = 1.0 - smoothstep(0.18, 0.5, max(fwidth(l.x), fwidth(l.y)));
		vec2 q = floor(l);
		c *= 1.0 + (fract(sin(dot(q, vec2(12.9898, 78.233))) * 43758.5453) - 0.5) * 0.16 * fuga;
		c *= 1.0 - 0.28 * fuga * step(0.482, max(f.x, f.y));
	}
	if (prato > 0.0) {
		float e = texture(macchie, p / 0.9).b * 0.5 + texture(macchie, p / 2.7).r * 0.5;
		c *= mix(vec3(0.42, 0.45, 0.35), vec3(1.35, 1.25, 1.0), smoothstep(0.25, 0.75, e));
	}
	float specchio;
	bagna(p, su, ombra * 0.4 - prato, vicino, c, ruvido, n, spec, specchio);
	METALLIC = specchio;
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	ALBEDO = c;
	ROUGHNESS = ruvido;
	SPECULAR = spec;
	AO = 1.0 - 0.75 * ombra;
	AO_LIGHT_AFFECT = 0.35;
}
"""

const MURO := """
shader_type spatial;
render_mode cull_disabled;
uniform sampler2D foto : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec3 colore = vec3(1.0);
uniform float scrosta = 0.0;
uniform float doghe = 0.0;
uniform sampler2D macchie : repeat_enable, filter_linear_mipmap;
uniform sampler2D citta : repeat_disable, filter_linear;
uniform vec4 rett;
global uniform float bagnato;
varying vec3 w;
varying vec3 wn;
void vertex() {
	w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = normalize(MODEL_NORMAL_MATRIX * NORMAL);
}
void fragment() {
	vec3 n = normalize(wn);
	float muro = 1.0 - smoothstep(0.45, 0.75, abs(n.y));
	vec2 q = textureLod(citta, (w.xz + n.xz * 1.2 - rett.xy) / rett.zw, 0.0).gb;
	float h = w.y - ((q.x + q.y / 255.0) * 50.0 - 10.0);
	float s = dot(w.xz, normalize(vec2(-n.z, n.x) + vec2(0.0001)));
	vec3 m = texture(macchie, vec2(s, w.y) / 21.0).rgb;
	vec3 m2 = texture(macchie, vec2(s, w.y) / 5.3 + 0.37).rgb;
	float cola = texture(macchie, vec2(s / 3.4, w.y / 26.0)).g;
	vec3 c = texture(foto, UV).rgb * colore;
	c *= 1.0 + (m.r - 0.5) * 0.34 + (m2.b - 0.5) * 0.16;
	c *= mix(vec3(1.03, 1.0, 0.95), vec3(0.97, 1.0, 1.04), m.g);
	c *= 1.0 - muro * 0.24 * smoothstep(0.50, 0.80, cola) * smoothstep(0.35, 0.65, m.b);                  // colature
	float buco = scrosta * muro * smoothstep(0.66, 0.68, m2.r * 0.62 + m.b * 0.38 + 0.10 * exp(-max(h, 0.0) / 2.0) - 0.03);
	c = mix(c, mix(c * 0.8, vec3(0.46, 0.38, 0.29), 0.6) * (0.75 + 0.5 * m2.g), buco);                              // si vede il tufo
	float umido = muro * (1.0 - smoothstep(0.2, 1.1 + 1.6 * m.r, h));
	c *= mix(vec3(1.0), vec3(0.60, 0.57, 0.50), umido * 0.75);
	if (doghe > 0.0) {                                             // serrande, persiane, tapparelle: stecche orizzontali
		float y = w.y / doghe;
		float f = fract(y);
		float d = muro * (1.0 - smoothstep(0.25, 0.7, fwidth(y)));
		c *= 1.0 - d * (0.50 * smoothstep(0.72, 0.95, f) + 0.18 * f);
		NORMAL = normalize(NORMAL + (VIEW_MATRIX * vec4(0.0, (0.5 - f) * 0.7 * d, 0.0, 0.0)).xyz);
	}
	c *= 1.0 - bagnato * (0.22 + 0.25 * smoothstep(0.4, 0.7, cola) * muro);
	ALBEDO = c;
	ROUGHNESS = mix(0.9, 0.62, bagnato);
	SPECULAR = mix(0.15, 0.35, bagnato);
	AO = 1.0 - 0.35 * exp(-max(h, 0.0) / 0.7) * muro;
	AO_LIGHT_AFFECT = 0.4;
}
"""

const FOTO := """
shader_type spatial;
render_mode cull_disabled;
uniform sampler2D foto : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec3 colore = vec3(1.0);
global uniform float bagnato;
global uniform float luce_foto;
void fragment() {
	vec4 t = texture(foto, UV);
	vec3 c = t.rgb * colore * (1.0 - 0.2 * bagnato);
	ALBEDO = c * (1.0 - luce_foto);
	EMISSION = c * luce_foto;
	ROUGHNESS = 0.8;
	SPECULAR = 0.15 * (1.0 - luce_foto);
	//ALFA
}
"""

## Chiome e siepi: bordi frastagliati, foglie più chiare e più scure.
const FOGLIE := """
shader_type spatial;
render_mode cull_disabled;
uniform vec3 colore = vec3(1.0);
uniform sampler2D macchie : repeat_enable, filter_linear_mipmap;
global uniform float bagnato;
varying vec3 w;
varying vec3 wn;
void vertex() {
	w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = normalize(MODEL_NORMAL_MATRIX * NORMAL);
}
void fragment() {
	vec3 a = pow(abs(wn), vec3(3.0));
	a /= a.x + a.y + a.z;
	vec3 f = texture(macchie, w.zy / 2.1).rgb * a.x + texture(macchie, w.xz / 2.1).rgb * a.y + texture(macchie, w.xy / 2.1).rgb * a.z;
	vec3 g = texture(macchie, w.zy / 0.7).rgb * a.x + texture(macchie, w.xz / 0.7).rgb * a.y + texture(macchie, w.xy / 0.7).rgb * a.z;
	float k = f.r * 0.5 + g.g * 0.5;
	float taglio = smoothstep(0.0, 0.75, abs(dot(normalize(NORMAL), normalize(VIEW))));
	ALPHA = step(mix(0.62, 0.30, taglio), k);
	ALPHA_SCISSOR_THRESHOLD = 0.5;
	ALBEDO = colore * (0.25 + 1.6 * smoothstep(0.3, 0.75, k)) * mix(vec3(1.15, 1.0, 0.6), vec3(0.8, 1.0, 0.9), f.b) * (1.0 - 0.25 * bagnato);
	NORMAL = normalize(NORMAL + (g - 0.5) * 1.8);
	ROUGHNESS = 0.75;
	SPECULAR = 0.25;
}
"""

const MARE := """
shader_type spatial;
render_mode cull_disabled;
uniform sampler2D macchie : repeat_enable, filter_linear_mipmap;
uniform vec3 colore = vec3(0.04, 0.2, 0.28);
global uniform float notte;
varying vec3 w;
void vertex() { w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
float onda(vec2 p) {
	return texture(macchie, p / 23.0 + TIME * vec2(0.010, 0.006)).r + texture(macchie, p.yx / 9.0 - TIME * vec2(0.013, 0.009)).g * 0.45;
}
void fragment() {
	float e = 0.35;
	float o = onda(w.xz);
	vec2 d = vec2(onda(w.xz + vec2(e, 0.0)) - o, onda(w.xz + vec2(0.0, e)) - o);
	float lontano = 1.0 - smoothstep(30.0, 260.0, -VERTEX.z);
	vec3 n = normalize(vec3(-d.x * 2.6 * (0.25 + lontano), 1.0, -d.y * 2.6 * (0.25 + lontano)));
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	ALBEDO = mix(colore, vec3(0.05, 0.085, 0.09), notte * 0.8) * (0.7 + 0.5 * o);
	ROUGHNESS = 0.14;
	SPECULAR = 0.5;
}
"""

static var pezzi: Array = []               # [MeshInstance3D, superficie, materiale nuovo]
static var _shader := {}
static var _lampade: Array[StandardMaterial3D] = []
static var _accese := []                   # insegne e vetrine: [materiale, quanta luce fanno di notte]


static func codice(testo: String) -> Shader:
	if not _shader.has(testo):
		var sh := Shader.new()
		sh.code = testo.replace("#BAGNATO", BAGNATO)
		_shader[testo] = sh
	return _shader[testo]


static func rettangolo() -> Vector4:
	var f := FileAccess.open(DIR + "strada.json", FileAccess.READ)
	var r: Array = (JSON.parse_string(f.get_as_text()) as Dictionary)["rett"]          # x est, y nord -> z = -nord
	return Vector4(float(r[0]), -float(r[3]), float(r[2]) - float(r[0]), float(r[3]) - float(r[1]))


static func nuovo(testo: String) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = codice(testo)
	m.set_shader_parameter("macchie", load(DIR + "strada_macchie.png"))
	if testo.contains("citta :"):
		m.set_shader_parameter("citta", load(DIR + "citta_suolo.png"))
		m.set_shader_parameter("rett", rettangolo())
	return m


## Una facciata dalla foto (la usa facciate.gd).
static func foto(tex: Texture2D, colore: Color, bucata: bool) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = codice(FOTO.replace("//ALFA", "ALPHA = t.a;\n\tALPHA_SCISSOR_THRESHOLD = 0.5;") if bucata else FOTO)
	m.set_shader_parameter("foto", tex)
	m.set_shader_parameter("colore", Vector3(colore.r, colore.g, colore.b))
	return m


## Prepara i materiali nuovi per tutti i pezzi della città (li accende livello()).
static func citta(radici: Array) -> void:
	pezzi.clear()
	_lampade.clear()
	_accese.clear()
	var fatti := {}
	for radice: Node in radici:
		for n in radice.find_children("*", "MeshInstance3D", true, false):
			var mi := n as MeshInstance3D
			if mi.mesh == null:
				continue
			for i in mi.mesh.get_surface_count():
				var v := mi.mesh.surface_get_material(i) as StandardMaterial3D
				if v == null:
					continue
				if not fatti.has(v):
					fatti[v] = _converti(v)
				if fatti[v]:
					pezzi.append([mi, i, fatti[v]])
				if _inizia(String(v.resource_name), SUOLI) or _inizia(String(v.resource_name), ["strada", "parcheggio"]):
					mi.layers = 1 | 4                      # riceve i riflessi della strada (sonde in main.gd)


static func _converti(v: StandardMaterial3D) -> Material:
	var nome := String(v.resource_name)
	v.metallic_specular = 0.2                          # il cielo si riflette poco sulle tinte unite (se no diventano azzurre)
	if nome.begins_with("luce"):
		var l := v.duplicate() as StandardMaterial3D
		l.emission_enabled = true
		l.emission = Color(1.0, 0.74, 0.42)
		l.emission_energy_multiplier = 0.0
		_lampade.append(l)
		return l
	if nome.begins_with("mare"):
		return nuovo(MARE)
	if nome.begins_with("finestra") or nome.begins_with("tex_fin") or nome.begins_with("vetr"):
		var g := v.duplicate() as StandardMaterial3D
		g.roughness = 0.12 if nome.begins_with("finestra") or nome.begins_with("vetr") else 0.3
		g.metallic_specular = 0.6
		if nome.begins_with("vetrina"):
			_accendi(g, Color(1.0, 0.74, 0.44), 0.9)
		return g
	if nome.begins_with("insegna") or nome.begins_with("tex_insegna"):
		var ins := v.duplicate() as StandardMaterial3D
		_accendi(ins, Color.WHITE, 1.3)
		return ins
	if v.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED or v.vertex_color_use_as_albedo:
		return null
	if _inizia(nome, ["chioma", "siepe"]):
		var fo := nuovo(FOGLIE)
		var cf := v.albedo_color.srgb_to_linear()
		fo.set_shader_parameter("colore", Vector3(cf.r, cf.g, cf.b))
		return fo
	var testo := SUOLO if _inizia(nome, SUOLI) else (MURO if _inizia(nome, MURI) else "")
	if testo == "":
		return null
	var m := nuovo(testo)
	if v.albedo_texture:
		m.set_shader_parameter("foto", v.albedo_texture)
	var c := v.albedo_color.srgb_to_linear()
	m.set_shader_parameter("colore", Vector3(c.r, c.g, c.b))
	for k: String in LASTRE:
		if nome.begins_with(k):
			m.set_shader_parameter("lastre", float(LASTRE[k]))
	if nome.begins_with("verde"):
		m.set_shader_parameter("prato", 1.0)
	for k: String in DOGHE:
		if nome.begins_with(k):
			m.set_shader_parameter("doghe", float(DOGHE[k]))
	if testo == MURO:
		m.set_shader_parameter("scrosta", 1.0 if _inizia(nome, SCROSTA) else 0.0)
	return m


## Insegna o vetrina: brilla del suo colore quando è buio (notte()).
static func _accendi(m: StandardMaterial3D, tinta: Color, quanto: float) -> void:
	m.emission_enabled = true
	m.emission = m.albedo_color * tinta
	if m.albedo_texture:
		m.emission_texture = m.albedo_texture
		m.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY
	m.emission_energy_multiplier = 0.0
	_accese.append([m, quanto])


static func livello(nuovi: bool) -> void:
	for p: Array in pezzi:
		if is_instance_valid(p[0]):
			(p[0] as MeshInstance3D).set_surface_override_material(int(p[1]), p[2] if nuovi else null)


static func notte(quanto: float) -> void:
	for l in _lampade:
		l.emission_energy_multiplier = 5.0 * quanto
	for a: Array in _accese:
		(a[0] as StandardMaterial3D).emission_energy_multiplier = float(a[1]) * quanto


static func _inizia(nome: String, lista: Array) -> bool:
	for s: String in lista:
		if nome.begins_with(s):
			return true
	return false

## Alla chiusura del gioco (main.gd _exit_tree): quello che resta nelle variabili statiche va lasciato PRIMA che si spenga
## il motore grafico, se no ogni tanto il gioco va in errore mentre si chiude.
static func libera() -> void:
	pezzi.clear()
	_shader.clear()
	_lampade.clear()
	_accese.clear()
