extends Node
## DEATHMATCH A SQUADRE: 3 posti per squadra (Config.DM_PER_TEAM). I giocatori scelgono la squadra nel menu
## ("squadra" nella presentazione di rete); i posti che restano liberi li prendono i BOT (actors/nemico.gd con
## team = 0 o 1). Esempio online con 2 giocatori: tutti e due nella squadra 1 = 2 giocatori + 1 bot contro 3 bot;
## uno per squadra = giocatore + 2 bot contro giocatore + 2 bot. Offline: tu + 2 bot contro 3 bot.
## Chi muore rinasce dopo Config.DM_RESPAWN_TIME secondi a un punto della sua squadra (world/mappe.gd team_spawns).
## Vince la squadra che arriva prima a Config.DM_KILLS_TO_WIN uccisioni, o che ne ha di più a fine tempo (DM_TIME).
## Le uccisioni di squadra sono la somma delle uccisioni delle righe di game/punteggi.gd con quella squadra.
##
## Per i bot questo nodo fa la parte di game/ondate.gd (stesse funzioni: targets, damage_target, enemy_shot,
## send_hit, my_id, enemy_damaged) più hit_mult: i colpi dei giocatori valgono Config.DM_HIT_MULT (vita 100).
## RETE: come nel co-op comanda chi ospita (posti, bot veri, tempo, fine partita); gli altri hanno copie dei bot
## (puppet) e mandano i loro colpi a chi ospita. I compagni di squadra hanno l'alone BLU, gli avversari ROSSO.
## Questo nodo si chiama sempre "Deathmatch" ed è figlio di Main: le chiamate rpc cercano lo stesso percorso.

signal hud_changed(text: String)          # testo in alto a destra (uccisioni delle squadre e tempo)
signal finished(winner: int, kills: Array)  # fine partita: squadra vincente (0 o 1, -1 = pareggio)
signal message(text: String)

const Config := preload("res://scripts/config.gd")
const Mappe := preload("res://scripts/world/mappe.gd")
const Characters := preload("res://scripts/data/characters.gd")
const Weapons := preload("res://scripts/data/weapons.gd")
const Nemico := preload("res://scripts/actors/nemico.gd")

var player                       # il giocatore di questo computer (actors/player.gd)
var rete                         # game/rete.gd
var punteggi                     # game/punteggi.gd
var spawn_parent: Node3D         # dove vengono aggiunti i bot
var net := false                 # online
var is_host := true              # offline o chi ospita: comanda lui
var want_team := 0               # squadra scelta nel menu (chi ospita / offline)
var my_team := 0                 # squadra in cui gioco davvero (la decide chi ospita)
var running := false
var time_left := Config.DM_TIME
var kills := [0, 0]

var _slots: Array = []           # 6 posti: {"team", "peer" (0 = bot), "char", "name", "net_id", "wait"}
var _bots := {}                  # net_id -> Nemico (veri su chi comanda, copie sugli altri)
var _names := {}                 # id del bot (negativo) -> nome (per "ti ha steso ...")
var _next_id := 1
var _send_t := 0.0
var _check_t := 0.0
var _clock_t := 0.0
var _humans_key := ""


func _ready() -> void:
	if net and not is_host:
		_sync_request.rpc_id(1)          # entrato a partita iniziata: chiede posti, bot e tempo


func start() -> void:
	running = true
	my_team = want_team
	if not net:
		rete.dm_offline = true
	_rebuild_roster()
	_update_hud()


func stop() -> void:
	running = false
	for e in _bots.values():
		if is_instance_valid(e):
			(e as Node).process_mode = Node.PROCESS_MODE_DISABLED


func hit_mult() -> float:
	return Config.DM_HIT_MULT


func my_id() -> int:
	return multiplayer.get_unique_id() if net else 1


## Punto dove rinasce la squadra team: quello più lontano dagli avversari vivi (un filo sparpagliato).
func spawn_point(team: int) -> Vector3:
	var spots := Mappe.team_spawns(team)
	if spots.is_empty():
		return Mappe.player_spawn()
	var foes := []
	for t in _all_alive():
		if _team_of_node(t) != team:
			foes.append(t.global_position)
	var best: Vector3 = spots[randi() % spots.size()]
	var best_d := -1.0
	for p in spots:
		var pv: Vector3 = p
		var d := 1e9
		for f in foes:
			d = minf(d, pv.distance_to(f))
		d += randf() * 4.0
		if d > best_d:
			best_d = d
			best = pv
	return best + Vector3(randf_range(-0.8, 0.8), 0.0, randf_range(-0.8, 0.8))


# ---------------------------------------------------------------- partita (solo chi comanda)

func _process(delta: float) -> void:
	if not running:
		return
	if is_host:
		time_left = maxf(time_left - delta, 0.0)
		_check_t -= delta
		if _check_t <= 0.0:
			_check_t = 1.0
			_rebuild_roster()                 # è entrato o uscito qualcuno?
		for i in _slots.size():
			var s: Dictionary = _slots[i]
			if int(s["peer"]) == 0 and not _bots.has(int(s["net_id"])):
				s["wait"] = float(s["wait"]) - delta
				if float(s["wait"]) <= 0.0:
					_spawn_bot(i)
		if net:
			_send_t -= delta
			if _send_t <= 0.0:
				_send_t = 1.0 / Config.COOP_SEND_RATE
				_send_states()
			_clock_t -= delta
			if _clock_t <= 0.0:
				_clock_t = 1.0
				_clock.rpc(time_left)
		_count_kills()
		if kills[0] >= Config.DM_KILLS_TO_WIN or kills[1] >= Config.DM_KILLS_TO_WIN or time_left <= 0.0:
			var w := -1
			if kills[0] != kills[1]:
				w = 0 if kills[0] > kills[1] else 1
			if punteggi:
				punteggi.flush()
			_end(w, kills)
			if net:
				_finish.rpc(w, kills)
			return
	else:
		time_left = maxf(time_left - delta, 0.0)
		_count_kills()
	_update_hud()


func _count_kills() -> void:
	var k := [0, 0]
	if punteggi:
		for r in punteggi.rows():
			var t := int(r.get("team", -1))
			if t == 0 or t == 1:
				k[t] += int(r.get("kills", 0))
	kills = k


func _update_hud() -> void:
	var t := int(ceil(time_left))
	hud_changed.emit("SQUADRA 1%s:  %d\nSQUADRA 2%s:  %d\nTEMPO %d:%02d  ·  primi a %d" % [
			"  (tu)" if my_team == 0 else "", kills[0], "  (tu)" if my_team == 1 else "", kills[1],
			int(t / 60.0), t % 60, Config.DM_KILLS_TO_WIN])


func _end(winner: int, k: Array) -> void:
	if not running:
		return
	stop()
	kills = k
	finished.emit(winner, k)


## Chi gioca e in che squadra: i giocatori dove hanno chiesto (se c'è posto), i bot negli altri posti.
func _rebuild_roster() -> void:
	if not is_host:
		return
	var humans := [[my_id(), want_team]]
	if net:
		for av in rete.avatars():
			humans.append([av.peer_id, int(rete.info_of(av.peer_id).get("squadra", 0))])
	var key := str(humans)
	if key == _humans_key and not _slots.is_empty():
		return
	_humans_key = key
	var per := [[], []]
	for h in humans:
		var t := clampi(int(h[1]), 0, 1)
		if per[t].size() >= Config.DM_PER_TEAM and per[1 - t].size() < Config.DM_PER_TEAM:
			t = 1 - t                     # squadra piena: va nell'altra
		per[t].append(int(h[0]))
	var teams := {}
	for t in 2:
		for p in per[t]:
			teams[p] = t

	var used := []                        # personaggi dei giocatori: i bot non li usano
	for h in humans:
		var info: Dictionary = rete.my_info if int(h[0]) == my_id() else rete.info_of(int(h[0]))
		used.append(int(info.get("char", -1)))
	if _slots.is_empty():
		for t in 2:
			for k in Config.DM_PER_TEAM:
				_slots.append({"team": t, "peer": 0, "char": -1, "name": "", "net_id": 0, "wait": 0.5})
	for t in 2:
		for k in Config.DM_PER_TEAM:
			var i: int = t * Config.DM_PER_TEAM + k
			var s: Dictionary = _slots[i]
			var peer: int = per[t][k] if k < per[t].size() else 0
			if peer != 0 and int(s["peer"]) == 0:
				_remove_bot(i)                # un giocatore prende il posto del bot
			elif peer == 0 and int(s["peer"]) != 0:
				s["wait"] = 0.5               # il giocatore è uscito: arriva un bot
			s["peer"] = peer
			if peer == 0 and int(s["char"]) < 0:
				s["char"] = _pick_char(used)
				s["name"] = "%s (BOT)" % Characters.LIST[int(s["char"])]["name"]
			if peer == 0:
				used.append(int(s["char"]))
				punteggi.bots[_bot_id(i)] = {"name": s["name"], "char": s["char"], "squadra": t}
				_names[_bot_id(i)] = s["name"]
	_apply_teams(teams)
	if net:
		_roster.rpc(teams, _names)


static func _bot_id(slot: int) -> int:
	return -(slot + 1)


func _pick_char(used: Array) -> int:
	var free := []
	for i in Characters.LIST.size():
		if not used.has(i):
			free.append(i)
	if free.is_empty():
		return randi() % Characters.LIST.size()
	return int(free[randi() % free.size()])


func _spawn_bot(slot: int) -> void:
	var s: Dictionary = _slots[slot]
	var e := Nemico.new()
	e.ondate = self
	e.net_id = _next_id
	_next_id += 1
	e.name = "Bot_%d" % e.net_id
	e.team = int(s["team"])
	e.bot_id = _bot_id(slot)
	e.friend = e.team == my_team
	e.display_name = String(s["name"])
	e.char_index = int(s["char"])
	e.weapon = randi() % Weapons.LIST.size()
	e.hp = Config.DM_BOT_HP
	e.speed = Config.DM_BOT_SPEED
	e.damage = Config.DM_BOT_DAMAGE
	e.fire_delay = Config.DM_BOT_FIRE_DELAY
	e.burst = Config.DM_BOT_BURST
	e.burst_pause = Config.DM_BOT_BURST_PAUSE
	e.spread = Config.DM_BOT_SPREAD
	e.reaction = Config.DM_BOT_REACTION
	e.position = spawn_point(e.team)
	e.rotation.y = randf() * TAU
	e.died.connect(_on_bot_died.bind(e))
	spawn_parent.add_child(e)
	_bots[e.net_id] = e
	s["net_id"] = e.net_id
	if net:
		_spawn_puppet.rpc(_puppet_info(e))


## Il bot del posto slot sparisce (ci entra un giocatore): niente uccisione, via la sua riga in classifica.
func _remove_bot(slot: int) -> void:
	var s: Dictionary = _slots[slot]
	var e: Nemico = _bots.get(int(s["net_id"]))
	_bots.erase(int(s["net_id"]))
	if e and is_instance_valid(e):
		e.queue_free()
	if net:
		_gone.rpc(int(s["net_id"]))
	s["char"] = -1
	punteggi.remove_bot(_bot_id(slot))
	_names.erase(_bot_id(slot))


func _on_bot_died(e: Nemico) -> void:
	_bots.erase(e.net_id)
	if punteggi:
		punteggi.death(e.bot_id)
	for s in _slots:
		if int(s["net_id"]) == e.net_id:
			s["wait"] = Config.DM_RESPAWN_TIME
	if net:
		_died.rpc(e.net_id)


# ---------------------------------------------------------------- squadre (tutti)

## Squadre decise da chi ospita: la mia, l'alone dei compagni e degli avversari, il mio punto di rinascita.
func _apply_teams(teams: Dictionary) -> void:
	rete.teams = teams
	var t := int(teams.get(my_id(), my_team))
	if t != my_team and is_instance_valid(player):
		my_team = t
		player.spawn_point = spawn_point(t)
		if player.alive:
			player.place(player.spawn_point, 0.0)
	my_team = t
	if is_instance_valid(player):
		player.spawn_point = spawn_point(my_team)
	if rete.online:
		for av in rete.avatars():
			av.set_team_look(rete.team_of(av.peer_id) == my_team)
	for e in _bots.values():
		if is_instance_valid(e):
			(e as Nemico).set_friend((e as Nemico).team == my_team)
	if punteggi:
		punteggi._dirty = true
	_update_hud()


func _team_of_node(n: Node) -> int:
	if n == player:
		return my_team
	if n is Nemico:
		return (n as Nemico).team
	if "peer_id" in n:
		return rete.team_of(int(n.get("peer_id")))
	return -1


## Tutti quelli vivi in partita (io, gli altri giocatori, i bot veri).
func _all_alive() -> Array:
	var out := []
	if is_instance_valid(player) and player.is_alive():
		out.append(player)
	if net and rete:
		for av in rete.avatars():
			if av.is_alive():
				out.append(av)
	for e in _bots.values():
		if is_instance_valid(e) and not (e as Nemico).puppet and (e as Nemico).is_alive():
			out.append(e)
	return out


# ---------------------------------------------------------------- per i bot (come game/ondate.gd)

## Bersagli del bot who: tutti quelli vivi dell'altra squadra.
func targets(who: Node = null) -> Array:
	var team := (who as Nemico).team if who is Nemico else -1
	var out := []
	for t in _all_alive():
		if t != who and _team_of_node(t) != team:
			out.append(t)
	return out


func damage_target(t: Node, amount: float, from: Node = null) -> void:
	if t == null or not is_instance_valid(t):
		return
	var attacker: int = (from as Nemico).bot_id if from is Nemico else 0
	if t == player:
		_hurt_me(amount, attacker)
	elif t is Nemico:
		(t as Nemico).apply_damage(amount, false, Vector3.ZERO, attacker)
	elif net and "peer_id" in t:
		_bot_damage.rpc_id(int(t.get("peer_id")), amount, attacker)


func _hurt_me(amount: float, attacker: int) -> void:
	if not is_instance_valid(player) or not player.alive:
		return
	var before: float = player.hp
	player.take_damage(amount)
	if punteggi:
		punteggi.record_damage(attacker, "p%d" % my_id(), before - float(player.hp), false, not player.alive)
	if not player.alive:
		message.emit("Ti ha steso %s!" % _names.get(attacker, "un bot"))


func enemy_shot(e: Nemico, end: Vector3, normal: Vector3, wall: bool) -> void:
	if net:
		_shot.rpc(e.net_id, end, normal, wall)


func send_hit(id: int, amount: float, head: bool) -> void:
	_hit.rpc_id(1, id, amount, head)


## Un bot ha preso danno (nemico.gd apply_damage, solo su chi comanda): punti, uccisioni e assist.
func enemy_damaged(attacker: int, id: int, amount: float, head: bool, killed: bool) -> void:
	if punteggi:
		punteggi.record_damage(attacker, "e%d" % id, amount, head, killed)


# ---------------------------------------------------------------- rete

func _puppet_info(e: Nemico) -> Array:
	return [e.net_id, e.char_index, e.weapon, e.global_position if e.is_inside_tree() else e.position,
			e.rotation.y, e.max_hp if e.max_hp > 0.0 else e.hp, e.hp, e.team, e.bot_id, e.display_name]


func _send_states() -> void:
	if _bots.is_empty():
		return
	var data := []
	for id in _bots:
		var e: Nemico = _bots[id]
		if is_instance_valid(e):
			data.append([id, e.global_position, e.rotation.y, e.pitch(), e.hspeed(), e.hp])
	_states.rpc(data)


@rpc("any_peer", "reliable")
func _sync_request() -> void:
	if not is_host:
		return
	var who := multiplayer.get_remote_sender_id()
	_roster.rpc_id(who, rete.teams, _names)
	for id in _bots:
		_spawn_puppet.rpc_id(who, _puppet_info(_bots[id]))
	_clock.rpc_id(who, time_left)


@rpc("authority", "reliable")
func _roster(teams: Dictionary, names: Dictionary) -> void:
	_names = names
	_apply_teams(teams)


@rpc("authority", "unreliable")
func _clock(t: float) -> void:
	time_left = t


@rpc("authority", "reliable")
func _spawn_puppet(info: Array) -> void:
	var id: int = info[0]
	if _bots.has(id):
		return
	var e := Nemico.new()
	e.ondate = self
	e.puppet = true
	e.net_id = id
	e.name = "Bot_%d" % id
	e.char_index = clampi(int(info[1]), 0, Characters.LIST.size() - 1)
	e.weapon = clampi(int(info[2]), 0, Weapons.LIST.size() - 1)
	e.position = info[3]
	e.rotation.y = info[4]
	e.max_hp = info[5]
	e.hp = info[6]
	e.team = int(info[7])
	e.bot_id = int(info[8])
	e.display_name = String(info[9])
	e.friend = e.team == my_team
	spawn_parent.add_child(e)
	_bots[id] = e


@rpc("authority", "unreliable_ordered")
func _states(data: Array) -> void:
	for s in data:
		var e: Nemico = _bots.get(int(s[0]))
		if e and is_instance_valid(e):
			e.apply_state(s[1], s[2], s[3], s[4], s[5])


@rpc("authority", "unreliable")
func _shot(id: int, end: Vector3, normal: Vector3, wall: bool) -> void:
	var e: Nemico = _bots.get(id)
	if e and is_instance_valid(e):
		e.show_shot(end, normal, wall)


@rpc("authority", "reliable")
func _died(id: int) -> void:
	var e: Nemico = _bots.get(id)
	_bots.erase(id)
	if e and is_instance_valid(e):
		e.fall()


@rpc("authority", "reliable")
func _gone(id: int) -> void:
	var e: Nemico = _bots.get(id)
	_bots.erase(id)
	if e and is_instance_valid(e):
		e.queue_free()


@rpc("authority", "reliable")
func _finish(w: int, k: Array) -> void:
	_end(w, k)


## Un bot (lo decide chi ospita) ha colpito me.
@rpc("authority", "reliable")
func _bot_damage(amount: float, attacker: int) -> void:
	_hurt_me(amount, attacker)


## Un giocatore ha colpito la copia di un bot: il danno lo applico io (chi ospita).
@rpc("any_peer", "reliable")
func _hit(id: int, amount: float, head: bool) -> void:
	if not is_host:
		return
	var e: Nemico = _bots.get(id)
	if e and is_instance_valid(e):
		e.apply_damage(clampf(amount, 0.0, 300.0), head, Vector3.ZERO, multiplayer.get_remote_sender_id())
