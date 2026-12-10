@tool
extends EditorScenePostImport
## Toglie le finiture generiche dietro i tre prospetti ricostruiti al gomito di Vallisa.
## Le coordinate dei segmenti sono quelle di Blender (est, nord).

const DETTAGLI := ["clima_", "cornice_", "finestra_", "grondaia_", "infisso_", "insegna_",
	"luce_", "persiana_", "portone_", "q_fin_", "serranda_", "tapparella_", "tenda_",
	"zoccolo_", "ferro_", "fiori_", "vaso_"]
const INIZI := [Vector2(-408.71, 363.58), Vector2(-397.04, 371.70), Vector2(-402.59, 371.45)]
const FINI := [Vector2(-393.09, 363.97), Vector2(-395.95, 380.32), Vector2(-401.95, 380.76)]
const ALTEZZE := [14.18, 10.0, 10.0]
const ZONA := AABB(Vector3(-410.0, -0.3, -382.0), Vector3(22.0, 15.0, 20.0))
const FERRARESE := AABB(Vector3(-397, -1, -456), Vector3(31, 21, 62))
const ASSE := Vector2(-0.06478, 0.99790)
const NORMALE := Vector2(0.99790, 0.06478)


func _post_import(scene: Node) -> Object:
	var tolti := 0
	for node in scene.find_children("*", "MeshInstance3D", true, false):
		var mi := node as MeshInstance3D
		var mesh := mi.mesh as ArrayMesh
		if mesh == null:
			continue
		# La scena importata può non essere ancora entrata nell'albero principale.
		var posa := mi.transform
		var padre := mi.get_parent() as Node3D
		while padre:
			posa = padre.transform * posa
			padre = padre.get_parent() as Node3D
		var box := posa * mesh.get_aabb()
		if box.intersects(FERRARESE):
			var nome := String(mi.name)
			if nome.begins_with("facciata") or nome.begins_with("tetto_"):
				_terrazza(mi, mesh, posa, nome)
			elif _dettaglio(nome) or nome.begins_with("pannello") or nome.begins_with("cisterna"):
				tolti += _pulisci(mi, mesh, posa)
				continue
		if _dettaglio(mi.name) and box.intersects(ZONA):
			tolti += _pulisci(mi, mesh, posa)
	print("Prospetti fotografici di Bari: %d triangoli generici rimossi" % tolti)
	return scene


## La terrazza del negozio lascia emergere i due piani delle case retrostanti.
## Le nuove absidi si raccordano al tetto della chiesa. Restano gli stessi piedi dei muri.
func _terrazza(mi: MeshInstance3D, mesh: ArrayMesh, posa: Transform3D, nome: String) -> void:
	var tetto := nome.begins_with("tetto_")
	if not tetto and nome not in ["facciata1", "facciata_r24", "facciata4v3", "facciata3v2"]:
		return
	var dati: Array = mesh.get("_surfaces")
	var modificata := false
	for i in mesh.get_surface_count():
		var arr := mesh.surface_get_arrays(i)
		var punti: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
		var cambiati := false
		for k in punti.size():
			var p := posa * punti[k]
			if not FERRARESE.has_point(p) or p.y < 6.0:
				continue
			var xy := Vector2(p.x, -p.z)
			var v := xy - Vector2(-372.66, 411.56)
			var s := v.dot(ASSE)
			var d := v.dot(NORMALE)
			var h := p.y
			if (tetto or nome == "facciata1") and s >= -0.4 and s < 43.2 and d > -10.0 and d < 0.4 and (not tetto or absf(h - 9.41) < 0.4):
				h = minf(h, 6.12)
			elif (tetto or nome in ["facciata4v3","facciata3v2"]) and xy.y > 408.0 and xy.y < 411.5 and xy.x > -388.1 and xy.x < -377.5:
				h = minf(h, 6.2)
			elif (tetto or nome == "facciata_r24") and xy.y > 395.0 and xy.y < 408.45 and xy.x > -396.65 and xy.x < -372.8 and h > 10:
				h = minf(h, 5.65) if xy.x > -375.8 else minf(h, 8.0)
			if h != p.y:
				p.y = h
				punti[k] = posa.affine_inverse() * p
				cambiati = true
		if not cambiati:
			continue
		arr[Mesh.ARRAY_VERTEX] = punti
		var temp := ArrayMesh.new()
		temp.add_surface_from_arrays(mesh.surface_get_primitive_type(i), arr)
		var s_originale: Dictionary = dati[i]
		var nuova: Dictionary = temp.get("_surfaces")[0]
		for chiave in ["material","name","lods"]:
			if s_originale.has(chiave):
				nuova[chiave] = s_originale[chiave]
		dati[i] = nuova
		modificata = true
	if modificata:
		var nuova_mesh := ArrayMesh.new()
		nuova_mesh.resource_name = mesh.resource_name
		nuova_mesh.set("_surfaces", dati)
		mi.mesh = nuova_mesh


func _dettaglio(nome: String) -> bool:
	for prefisso in DETTAGLI:
		if nome.begins_with(prefisso):
			return true
	return false


func _parete(p: Vector3) -> int:
	var xy := Vector2(p.x, -p.z)
	if FERRARESE.has_point(p):
		var v := xy - Vector2(-372.66, 411.56)
		var s := v.dot(ASSE)
		var d := v.dot(NORMALE)
		if s >= -0.9 and s < 44.6 and d > -10.5 and d < 1.8:
			return 4
		if xy.y >= 394.7 and xy.y < 411.9 and xy.x > -396.9 and xy.x < -372.3:
			return 4
	for i in INIZI.size():
		if p.y < -0.2 or p.y > ALTEZZE[i]:
			continue
		var asse: Vector2 = FINI[i] - INIZI[i]
		var lato := asse.normalized()
		var v: Vector2 = xy - INIZI[i]
		var lungo := v.dot(lato)
		# Il lato sinistro e il prospetto di fondo hanno l'esterno alla sinistra del segmento.
		var fuori := lato.cross(v) * (-1.0 if i == 2 else 1.0)
		if lungo >= -0.015 and lungo <= asse.length() + 0.015 and fuori >= -0.075 and fuori <= 1.45:
			return i + 1
	return 0


func _filtra(indici: PackedByteArray, passo: int, pareti: PackedByteArray) -> PackedByteArray:
	var puliti := PackedByteArray()
	puliti.resize(indici.size())
	var fine := 0
	for t in range(0, indici.size(), 3 * passo):
		var a := indici.decode_u16(t) if passo == 2 else indici.decode_u32(t)
		var b := indici.decode_u16(t + passo) if passo == 2 else indici.decode_u32(t + passo)
		var c := indici.decode_u16(t + passo * 2) if passo == 2 else indici.decode_u32(t + passo * 2)
		# Mantiene i triangoli che oltrepassano un'estremità o il piano della facciata.
		if pareti[a] > 0 and pareti[a] == pareti[b] and pareti[a] == pareti[c]:
			continue
		for k in 3 * passo:
			puliti[fine + k] = indici[t + k]
		fine += 3 * passo
	puliti.resize(fine)
	return puliti


func _pulisci(mi: MeshInstance3D, mesh: ArrayMesh, posa: Transform3D) -> int:
	# Il formato serializzato di ArrayMesh permette di conservare buffer compressi, materiali
	# e soglie LOD intatti, filtrando gli stessi triangoli anche nelle viste da lontano.
	var superfici: Array = mesh.get("_surfaces")
	var salvate := []
	var tolti := 0
	for i in superfici.size():
		var s: Dictionary = superfici[i]
		if s.primitive != Mesh.PRIMITIVE_TRIANGLES or not s.has("index_data"):
			salvate.append(s)
			continue
		var pos: PackedVector3Array = mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]
		var pareti := PackedByteArray()
		pareti.resize(pos.size())
		for k in pos.size():
			var p := posa * pos[k]
			if ZONA.has_point(p) or FERRARESE.has_point(p):
				pareti[k] = _parete(p)
		if pareti.count(0) == pos.size():
			salvate.append(s)
			continue
		var indici: PackedByteArray = s.index_data
		var passo := 2 if indici.size() == int(s.index_count) * 2 else 4
		var nuovi := _filtra(indici, passo, pareti)
		tolti += (indici.size() - nuovi.size()) / (passo * 3)
		if nuovi.is_empty():
			continue
		if nuovi.size() != indici.size():
			s.index_data = nuovi
			s.index_count = nuovi.size() / passo
			var lods: Array = s.get("lods", [])
			var rimasti := []
			for j in range(0, lods.size(), 2):
				var lod := _filtra(lods[j + 1], passo, pareti)
				if not lod.is_empty():
					rimasti.append(lods[j])
					rimasti.append(lod)
			s.lods = rimasti
		salvate.append(s)
	if tolti > 0:
		var ricambio := ArrayMesh.new()
		ricambio.resource_name = mesh.resource_name
		ricambio.set("_surfaces", salvate)
		mi.mesh = ricambio
	return tolti
