extends SceneTree
## TEST AUTOMATICO del DEATHMATCH A SQUADRE online (due copie del gioco sullo stesso computer, senza grafica).
## Lo lancia tools/test_dm_online.sh:
##   ... -s res://tools/test_dm_online.gd -- --ruolo=host     ospita il deathmatch nella zona Piccolo, squadra 1
##   ... -s res://tools/test_dm_online.gd -- --ruolo=client   si unisce a 127.0.0.1 chiedendo la squadra 2
## Controlla che:
##   host:   l'amico entra nella squadra 2, i bot diventano 4 (2 per squadra: 1 giocatore + 2 bot contro 1 + 2)
##   client: carica la zona, è nella squadra 2, vede le copie dei bot (2 compagni con l'alone blu),
##           non ferisce un compagno, colpisce un avversario e il danno arriva a chi ospita (punti in classifica)
## Stampa "TEST OK" oppure "TEST FALLITO: ..." (ed esce con codice 1).

const Mappe := preload("res://scripts/world/mappe.gd")
const Nemico := preload("res://scripts/actors/nemico.gd")

var main
var role := "host"
var frames := 0
var done := false
var hit_sent := false
var host_ok := false


func _init() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--ruolo="):
			role = a.substr(8)
	main = load("res://main.tscn").instantiate()
	root.add_child(main)
	physics_frame.connect(_tick)


func _secs() -> float:
	return Time.get_ticks_msec() / 1000.0


func _end(ok: bool, why: String) -> void:
	if done:
		return
	done = true
	print("[%s] %s" % [role, "TEST OK" if ok else "TEST FALLITO: " + why])
	quit(0 if ok else 1)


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
		if role == "host":
			Mappe.scelta = "piccolo"
			main._auto_team = 0
			main.host_game(0, 0, "", "Host", false)
		else:
			main._auto_team = 1
			main.join_game(3, 1, "", "Amico", "127.0.0.1")
		return
	if main.player:
		main.player.max_hp = 100000.0          # nessuno deve morire durante il test
		if main.player.hp > 1000.0 or frames < 10:
			main.player.hp = 100000.0
	var dm = main.dm
	if role == "host":
		if host_ok:
			return
		var bots := _bots()
		if dm and main.rete.player_count() >= 2 and main.rete.team_of(_other_peer()) == 1 and bots.size() == 4:
			var t := [0, 0]
			for b in bots:
				t[(b as Nemico).team] += 1
			print("[host] giocatori %d, amico in squadra %d, bot %d (squadra 1: %d, squadra 2: %d)" % [
					main.rete.player_count(), main.rete.team_of(_other_peer()) + 1, bots.size(), t[0], t[1]])
			if t[0] != 2 or t[1] != 2:
				_end(false, "i bot dovrebbero essere 2 per squadra")
				return
			host_ok = true
			await create_timer(25.0).timeout       # resta acceso: l'amico deve ricevere i bot e colpirne uno
			_end(true, "")
		elif _secs() > 120.0:
			_end(false, "amico non entrato o bot sbagliati (giocatori %d, squadra amico %d, bot %d)" % [
					main.rete.player_count(), main.rete.team_of(_other_peer()), bots.size()])
	else:
		if dm and not dm.is_host and dm.my_team == 1:
			var puppets: Array = dm._bots.values()
			var friends := 0
			var foe: Nemico = null
			for e in puppets:
				if (e as Nemico).friend:
					friends += 1
				elif foe == null:
					foe = e
			if puppets.size() >= 4 and friends == 2 and foe and not hit_sent:
				print("[client] zona %s, squadra %d, vedo %d bot (%d compagni), colpisco %s" % [
						Mappe.scelta, dm.my_team + 1, puppets.size(), friends, foe.display_name])
				for e in puppets:
					if (e as Nemico).friend and (e as Nemico).take_hit(50.0, e.global_position + Vector3(0, 1, 0), Vector3.FORWARD):
						_end(false, "ho ferito un compagno")
						return
				foe.take_hit(50.0, foe.global_position + Vector3(0, 1, 0), Vector3.FORWARD)
				hit_sent = true
			if hit_sent and int(main.punteggi.my_row().get("damage", 0)) > 0:
				print("[client] danni fatti %s, squadra in classifica %d" % [
						main.punteggi.my_row().get("damage", 0), int(main.punteggi.my_row().get("team", -1)) + 1])
				_end(true, "")
		if _secs() > 120.0:
			_end(false, "client: deathmatch %s, squadra %s, bot visti %s, colpo mandato %s" % [
					str(dm != null), str(dm.my_team if dm else -1), str(dm._bots.size() if dm else 0), str(hit_sent)])


func _other_peer() -> int:
	for av in main.rete.avatars():
		return av.peer_id
	return 0
