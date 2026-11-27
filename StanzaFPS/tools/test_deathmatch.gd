extends SceneTree
## TEST AUTOMATICO (senza grafica) del DEATHMATCH A SQUADRE offline nella ZONA PICCOLO BAR (game/deathmatch.gd):
##   1) la zona si carica e compaiono 5 bot: 2 compagni (squadra 1, alone blu) e 3 avversari (squadra 2)
##   2) la navigazione trova la strada tra le due squadre, i bot si muovono e non cadono sotto la mappa
##      (DM_DEBUG=1 nell'ambiente stampa ogni 10 s dove sono i bot e chi inseguono)
##   3) si sparano tra squadre: ci sono danni e almeno un'uccisione, e i bot stesi rinascono
##   4) i compagni non si feriscono: il colpo del giocatore su un compagno non toglie vita
## Stampa "TEST OK" oppure "TEST FALLITO: ..." (ed esce con codice 1).
## Uso: Godot..._console.exe --headless --fixed-fps 60 --path . -s res://tools/test_deathmatch.gd

const Mappe := preload("res://scripts/world/mappe.gd")
const Nemico := preload("res://scripts/actors/nemico.gd")

var main
var frames := 0
var problems: Array[String] = []
var start_pos := {}              # net_id -> posizione di partenza
var moved := 0.0
var max_bots := 0
var deaths_seen := 0


func _init() -> void:
	main = load("res://main.tscn").instantiate()
	root.add_child(main)
	physics_frame.connect(_tick)


func _bots() -> Array:
	var out := []
	for c in main.get_children():
		if c is Nemico and c.is_alive():
			out.append(c)
	return out


func _tick() -> void:
	frames += 1
	if frames == 2:
		main._auto = true
		main._auto_dm = true
		main.nemici = true
		Mappe.scelta = "piccolo"
		main.start_game(0)
		main.player.max_hp = 100000.0      # il giocatore resta fermo: non deve finire il test a terra
		main.player.hp = 100000.0
		return
	if main.dm == null:
		if frames > 60:
			_fine("il deathmatch non è partito")
		return
	var bots := _bots()
	max_bots = maxi(max_bots, bots.size())
	for b in bots:
		var e: Nemico = b
		if not start_pos.has(e.net_id):
			start_pos[e.net_id] = e.global_position
		moved = maxf(moved, e.global_position.distance_to(start_pos[e.net_id]))
		if e.global_position.y < -8.0:
			problems.append("un bot è caduto sotto la mappa (%.1f)" % e.global_position.y)
			_fine("")
			return
	if frames % (60 * 10) == 0 and OS.get_environment("DM_DEBUG") != "":
		for b in bots:
			var e: Nemico = b
			print("  t=%ds %s squadra %d pos (%.0f, %.1f, %.0f) bersaglio %s vede %s nav %d" % [frames / 60, e.display_name, e.team,
					e.global_position.x, e.global_position.y, -e.global_position.z,
					e._target.name if e._target else "-", e._sees, e._path.size()])
	if frames == 60 * 4:
		var nm: NavigationMesh = main._nav.navigation_mesh
		var a: Vector3 = Mappe.team_spawns(0)[0]
		var b2: Vector3 = Mappe.team_spawns(1)[0]
		var path := NavigationServer3D.map_get_path(main.get_world_3d().navigation_map, a, b2, true)
		print("navigazione: %d poligoni, strada tra le due squadre: %d punti" % [nm.get_polygon_count() if nm else -1, path.size()])
		if path.size() < 2:
			problems.append("la navigazione non trova la strada tra le due squadre")
		var friends := 0
		var foes := 0
		for b in bots:
			if (b as Nemico).friend:
				friends += 1
			else:
				foes += 1
		print("bot %d: compagni %d, avversari %d" % [bots.size(), friends, foes])
		if friends != 2 or foes != 3:
			problems.append("i bot dovrebbero essere 2 compagni e 3 avversari (sono %d e %d)" % [friends, foes])
		# un colpo del giocatore su un compagno non toglie vita
		for b in bots:
			var e: Nemico = b
			if e.friend:
				var before := e.hp
				e.take_hit(10.0, e.global_position + Vector3(0, 1.0, 0), Vector3.FORWARD)
				if e.hp < before:
					problems.append("il giocatore ha ferito un compagno di squadra")
				break
	if frames == 60 * 70:
		var dmg := 0.0
		var kills := 0
		for r in main.punteggi.rows():
			if int(r["peer"]) < 0:
				dmg += float(r["damage"])
				kills += int(r["kills"])
				deaths_seen += int(r["deaths"])
		print("dopo 70 s: bot vivi %d (max %d), il più lontano dalla partenza %.0f m, danni dei bot %.0f, uccisioni %d (squadre %d-%d), a terra %d" % [
				bots.size(), max_bots, moved, dmg, kills, main.dm.kills[0], main.dm.kills[1], deaths_seen])
		if max_bots < 5:
			problems.append("non sono comparsi tutti e 5 i bot (al massimo %d)" % max_bots)
		if moved < 10.0:
			problems.append("i bot non si muovono (al massimo %.1f m)" % moved)
		if dmg <= 0.0:
			problems.append("i bot non si sparano tra loro")
		elif kills < 1:
			problems.append("nessuna uccisione in 70 secondi")
		if deaths_seen > 0 and bots.size() < 4:
			problems.append("i bot stesi non rinascono (vivi %d)" % bots.size())
		_fine("")


func _fine(err: String) -> void:
	if err != "":
		problems.append(err)
	if problems.is_empty():
		print("TEST OK")
		quit(0)
	else:
		print("TEST FALLITO: " + "; ".join(problems))
		quit(1)
