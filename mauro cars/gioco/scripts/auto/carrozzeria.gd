extends RefCounted
## LA PELLE DELLE MACCHINE: vernice col trasparente lucido sopra (lacca) e le scaglie metalliche, polvere e fango in
## basso, graffi che aumentano coi danni, gocce quando piove. Sostituisce i materiali dei .glb (stesse texture e
## stessi colori): il modello non si tocca. Vetri e luci restano quelli del .glb, i vetri più lucidi.

const Materiali := preload("res://scripts/pista/materiali.gd")

const PELLE := """
shader_type spatial;
uniform sampler2D foto : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D macchie : repeat_enable, filter_linear_mipmap;
uniform vec3 colore = vec3(1.0);
uniform float ruvido = 0.4;
uniform float metallo = 0.0;
uniform float lacca = 0.0;
uniform float polvere = 0.0;
uniform float danno = 0.0;
uniform float ruota = 0.0;
global uniform float bagnato;
varying vec3 po;
varying vec3 no;
void vertex() {
	po = VERTEX;
	no = NORMAL;
}
void fragment() {
	vec3 a = abs(no);
	vec2 q = a.y > a.x && a.y > a.z ? po.xz : (a.x > a.z ? po.zy : po.xy);
	vec4 t = texture(foto, UV);
	vec3 c = t.rgb * colore;
	float r = ruvido;
	float l = lacca;
	vec3 m = texture(macchie, q * 0.9).rgb;
	float vicino = 1.0 - smoothstep(5.0, 16.0, -VERTEX.z);
	// scaglie: ogni puntino guarda da una parte diversa
	vec3 s = texture(macchie, q * 23.0).rgb - 0.5;
	vec3 n = normalize(NORMAL + s * 0.10 * lacca * vicino * (1.0 - 0.7 * bagnato));
	// polvere e fango: in basso, e un velo sopra
	float sporco = polvere * mix(smoothstep(0.85, 0.12, po.y + (m.r - 0.5) * 0.5), 0.35, ruota);
	sporco += polvere * 0.10 * smoothstep(0.6, 1.0, no.y) * m.g;
	sporco = clamp(sporco * (0.55 + 0.9 * m.b) * mix(1.0, 0.45, bagnato), 0.0, 0.85);
	c = mix(c, mix(vec3(0.20, 0.165, 0.12), vec3(0.055, 0.047, 0.038), bagnato), sporco);
	r = mix(r, 0.9, sporco);
	l *= 1.0 - sporco;
	// graffi: righe lunghe dove ha strisciato, poi vernice saltata
	if (danno > 0.01) {
		float g = texture(macchie, vec2(q.x * 0.22 + q.y * 0.05, q.y * 7.0)).g;
		float z = texture(macchie, q * 0.45 + 0.3).r;
		float graffio = smoothstep(0.62, 0.70, g) * smoothstep(0.72 - danno * 0.5, 0.80 - danno * 0.5, z);
		float via = smoothstep(0.74, 0.76, m.g * 0.6 + z * 0.4 + danno * 0.16);
		c = mix(c, vec3(0.32, 0.31, 0.30), graffio * 0.75);
		c = mix(c, vec3(0.07, 0.065, 0.06), via);
		r = mix(r, 0.65, max(graffio, via));
		l *= 1.0 - max(graffio, via);
	}
	if (bagnato > 0.0) {
		vec3 g2 = texture(macchie, q * 5.0).rgb;
		float goccia = smoothstep(0.60, 0.68, g2.r) * vicino * bagnato;
		n = normalize(n + (g2.gbr - 0.5) * goccia * 0.22);
		r = mix(r, max(r * 0.8, 0.22), bagnato * (1.0 - sporco));      // non troppo liscia: coi lampioni farebbe puntini bianchi
		l = max(l, bagnato * 0.5 * (1.0 - sporco));
	}
	NORMAL = n;
	ALBEDO = c;
	METALLIC = metallo * (1.0 - sporco);
	ROUGHNESS = r;
	SPECULAR = 0.45;
	CLEARCOAT = l;
	CLEARCOAT_ROUGHNESS = 0.04;
	AO = mix(smoothstep(0.02, 0.42, po.y), 1.0, max(ruota, smoothstep(-0.2, 0.3, no.y)) * 0.85);
	AO_LIGHT_AFFECT = 0.25;
	//BUCHI
}
"""

## Parole nei nomi dei materiali: vernice lucida / gomma.
const VERNICE := ["vernice", "livrea", "metallizzato", "fluo", "bianco", "verde", "strisce", "carrozzeria", "limone",
		"fucsia", "grafite", "matboot", "decal", "logo", "nodamage"]
const GOMMA := ["gomma", "tire", "rubber"]


static func vesti(mi: MeshInstance3D) -> Array[ShaderMaterial]:
	var fatti: Array[ShaderMaterial] = []
	var ruota := String(mi.name).begins_with("Ruota")
	for k in mi.mesh.get_surface_count():
		var v := mi.get_active_material(k) as StandardMaterial3D
		if v == null:
			continue
		var nome := String(v.resource_name).to_lower()
		if nome.begins_with("fari") or nome.begins_with("freni") or nome.contains("vehiclelights"):
			continue
		if v.transparency == BaseMaterial3D.TRANSPARENCY_ALPHA:
			if nome.contains("glass") or nome.contains("vetr"):
				var g := v.duplicate() as StandardMaterial3D
				g.roughness = 0.03
				g.metallic_specular = 0.8
				mi.set_surface_override_material(k, g)
			continue
		var bucato := v.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED
		var m := ShaderMaterial.new()
		var testo := PELLE.replace("//BUCHI", "ALPHA = t.a;\n\tALPHA_SCISSOR_THRESHOLD = 0.5;") if bucato else PELLE
		if v.cull_mode == BaseMaterial3D.CULL_DISABLED:
			testo = testo.replace("shader_type spatial;", "shader_type spatial;\nrender_mode cull_disabled;")
		m.shader = Materiali.codice(testo)
		m.set_shader_parameter("macchie", load("res://pista/strada_macchie.png"))
		if v.albedo_texture:
			m.set_shader_parameter("foto", v.albedo_texture)
		var c := v.albedo_color.srgb_to_linear()
		m.set_shader_parameter("colore", Vector3(c.r, c.g, c.b))
		m.set_shader_parameter("metallo", v.metallic)
		var lucida := _contiene(nome, VERNICE) and not nome.contains("opaco")
		m.set_shader_parameter("lacca", 1.0 if lucida else 0.0)
		m.set_shader_parameter("ruvido", 0.95 if _contiene(nome, GOMMA) else v.roughness)
		m.set_shader_parameter("ruota", 1.0 if ruota else 0.0)
		m.set_shader_parameter("polvere", 0.0)
		mi.set_surface_override_material(k, m)
		fatti.append(m)
	return fatti


static func _contiene(nome: String, lista: Array) -> bool:
	for s: String in lista:
		if nome.contains(s):
			return true
	return false
