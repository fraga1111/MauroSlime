extends RefCounted
## LA CITTÀ: carica mappa/bari_pista.glb (la Bari di Mauro of Duty ritagliata lungo la pista da
## tools/ritaglia_mappa.py). Cielo, sole e foschia: atmosfera.gd; materiali: materiali.gd e strada.gd.
## Collisioni: solo il SUOLO vicino alla pista (strade, piazze, marciapiedi: le macchine ci si appoggiano) e le
## facciate vicine per la telecamera. Di lato le macchine urtano solo le transenne (scripts/pista/pista.gd),
## quindi palazzi, alberi e lampioni lontani dalla pista non servono alla fisica: si carica molto meno.

const Config := preload("res://scripts/config.gd")

const FILE := "res://mappa/bari_pista.glb"
const DETTAGLI := "res://mappa/bari_vecchia_dettagli.glb"
const Facciate := preload("res://scripts/pista/facciate.gd")
const Strada := preload("res://scripts/pista/strada.gd")
const Materiali := preload("res://scripts/pista/materiali.gd")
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
		cs.set_meta("suolo", nome)                       # strada.gd: che cosa c'è sotto (asfalto, pietra...)
		(suolo if per_suolo else muri).add_child(cs)
	Facciate.costruisci(radice, [m, dettagli] as Array[Node])
	Materiali.citta([m, dettagli])
	Strada.asfalto(m)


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
