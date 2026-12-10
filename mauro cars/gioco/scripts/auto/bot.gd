extends RefCounted
## BOT: guida una macchina (scripts/auto/auto.gd) con gli stessi comandi del giocatore (gas, freno, sterzo, nitro).
## - punta un punto della pista un po' più avanti (più va veloce, più guarda lontano), nella sua "corsia";
## - guarda le curve che arrivano e frena in tempo per farle alla velocità giusta (curvatura della pista);
## - se ha una macchina davanti cambia corsia per sorpassare;
## - se resta bloccato fa retromarcia, e se non basta torna in pista.
## Difficoltà (FACILE, MEDIA, DIFFICILE) in config.gd, BOT_DIFFICOLTA.

const Config := preload("res://scripts/config.gd")

var vel_scala := 0.92            # velocità massima × questo (la legge auto.gd)
var elastico := 0.0              # in più o in meno (+0,05 = 5% più veloce): lo decide gara.gd da quanto sei lontano
var curva := 17.0                # m/s² di aderenza che usa in curva
var frena := 14.0                # m/s² con cui pensa di frenare
var usa_nitro := true
var corsia := 0.0                # metri a sinistra (+) o destra (-) del centro
var _base := 0.0
var _fermo := 0.0
var _retro := 0.0
var _bloccato := 0.0
var _prog_rif := -INF            # progresso dell'ultima volta che è andata avanti davvero
var _prog_t := 0.0
var _rng := RandomNumberGenerator.new()
var _cambio := 0.0               # secondi prima di poter cambiare ancora corsia


func _init(difficolta := "MEDIA", seme := 0) -> void:
	var d: Dictionary = Config.BOT_DIFFICOLTA.get(difficolta, Config.BOT_DIFFICOLTA["MEDIA"])
	_rng.seed = seme
	# ogni bot un pochino diverso dagli altri
	curva = float(d["curva"]) * _rng.randf_range(0.94, 1.04)
	vel_scala = float(d["vel"]) * _rng.randf_range(0.97, 1.02)
	frena = float(d["frena"])
	usa_nitro = bool(d["nitro"])
	_base = _rng.randf_range(-1.2, 1.2)
	corsia = _base


func guida(a: Node) -> void:
	var p: Node = a.get("pista")
	if p == null:
		return
	var dt := a.get_physics_process_delta_time()
	var n: int = p.get("n")
	var passo: float = p.get("passo")
	var i: int = a.get("idx")
	var v := maxf(float(a.get("v_avanti")), 0.0)
	var yaw: float = a.get("yaw")
	var pos: Vector3 = a.get("global_position")
	var pts: PackedVector3Array = p.get("pos")
	var sxs: PackedFloat32Array = p.get("sx")
	var dxs: PackedFloat32Array = p.get("dx")
	var curv: PackedFloat32Array = p.get("curv")

	# corsia: torna alla sua, ma se c'è qualcuno davanti si sposta dal lato con più posto
	_cambio -= dt
	var voluta := _corsia_voluta(a, p, i, v)
	corsia = move_toward(corsia, voluta, 2.5 * dt)

	# dove puntare
	var avanti := Config.BOT_GUARDA + Config.BOT_GUARDA_VEL * v
	var j := (i + int(avanti / passo)) % n
	var lat := (sxs[j] - dxs[j]) / 2.0          # vicolo stretto: in mezzo
	if sxs[j] + dxs[j] > 3.4:
		lat = clampf(corsia, -(dxs[j] - 1.7), sxs[j] - 1.7)
	var bersaglio: Vector3 = pts[j] + p.call("sinistra", j) * lat
	var verso := bersaglio - pos
	verso.y = 0.0
	var muso := Vector3(-sin(yaw), 0.0, -cos(yaw))
	var ang := muso.signed_angle_to(verso.normalized(), Vector3.UP)     # + = a sinistra
	var sterzo := clampf(-ang * 2.6, -1.0, 1.0)

	# velocità giusta: la curva più stretta fin dove serve per frenare
	var vmax := float(a.get("dati")["vel_max"]) * float(a.call("fattore_vel")) * vel_scala * (1.0 + elastico)
	var limite := vmax
	var fin := int((v * v / (2.0 * frena) + 25.0) / passo)
	for k in range(0, fin, 2):
		var c := curv[(i + k) % n]
		if c < 0.002:
			continue
		var vc := sqrt(curva / c)
		limite = minf(limite, sqrt(vc * vc + 2.0 * frena * k * passo))
	# vicoli di Bari vecchia (i muri delle case a un metro): piano
	for k in range(0, fin, 3):
		var jj := (i + k) % n
		if sxs[jj] + dxs[jj] < Config.BOT_VICOLO_LARGO:
			limite = minf(limite, sqrt(Config.BOT_VICOLO_VEL * Config.BOT_VICOLO_VEL + 2.0 * frena * k * passo))
	# in fila nei vicoli: dietro a chi è davanti, senza spingerlo (aspetta che passi)
	if sxs[i] + dxs[i] < Config.BOT_VICOLO_LARGO + 1.0:
		var dav := _chi_davanti(a, p, i)
		if dav.x < Config.BOT_FILA * 3.0:
			limite = minf(limite, maxf(dav.y + (dav.x - Config.BOT_FILA) * 1.5, 0.0))
	var gas := 0.0
	var freno := 0.0
	if limite < 0.8:
		freno = 0.6 if v > 0.3 else 0.0
	elif v < limite - 1.0:
		gas = 1.0
	elif v > limite + 2.0:
		freno = clampf((v - limite) / 6.0, 0.35, 1.0)
	else:
		gas = 0.45

	# bloccato contro qualcosa: retromarcia sterzando al contrario; se non basta, torna in pista
	if not bool(a.get("bloccata")):
		if gas > 0.0 and v < 1.5 and _retro <= 0.0:
			_fermo += dt
			_bloccato += dt
		else:
			_fermo = 0.0
			if v > 4.0:
				_bloccato = 0.0
		if _fermo > Config.BOT_BLOCCATO:
			_retro = 1.3
			_fermo = 0.0
		if _bloccato > Config.BOT_RIENTRO:
			_bloccato = 0.0
			_retro = 0.0
			a.call("rientra", p.call("trasformazione", i, 0.0))
		# incastrata ma "in movimento" (gira su se stessa, striscia contro un muro, ferma in coda in un vicolo):
		# se in tanti secondi non ha fatto qualche metro di gara, torna in pista
		var prog := float(a.get("progresso"))
		if prog > _prog_rif + 6.0:
			_prog_rif = prog
			_prog_t = 0.0
		else:
			_prog_t += dt
		if _prog_t > Config.BOT_NON_AVANZA:
			_prog_t = 0.0
			_prog_rif = prog
			_retro = 0.0
			a.call("rientra", p.call("trasformazione", i + 3, 0.0))
	if _retro > 0.0:
		_retro -= dt
		gas = 0.0
		freno = 1.0
		sterzo = -sterzo

	a.set("in_gas", gas)
	a.set("in_freno", freno)
	a.set("in_sterzo", sterzo)
	a.set("in_mano", false)
	a.set("in_nitro", usa_nitro and gas >= 1.0 and limite >= vmax * 0.98 and absf(sterzo) < 0.15
			and float(a.get("nitro")) > 0.25)


## La prima macchina davanti (entro 40 m di pista): Vector2(metri di pista, sua velocità).
func _chi_davanti(a: Node, p: Node, i: int) -> Vector2:
	var n: int = p.get("n")
	var passo: float = p.get("passo")
	var best := Vector2(INF, 0.0)
	for o in a.get_tree().get_nodes_in_group("auto"):
		if o == a:
			continue
		var d := posmod(int(o.get("idx")) - i, n) * passo
		if d > 0.0 and d < 40.0 and d < best.x:
			best = Vector2(d, maxf(float(o.get("v_avanti")), 0.0))
	return best


func _corsia_voluta(a: Node, p: Node, i: int, v: float) -> float:
	var n: int = p.get("n")
	var passo: float = p.get("passo")
	var sxs: PackedFloat32Array = p.get("sx")
	var dxs: PackedFloat32Array = p.get("dx")
	var pts: PackedVector3Array = p.get("pos")
	var vicino := 12.0 + v * 0.6
	for o in a.get_tree().get_nodes_in_group("auto"):
		if o == a:
			continue
		var oi: int = o.get("idx")
		var davanti := posmod(oi - i, n) * passo
		if davanti <= 0.0 or davanti > vicino:
			continue
		var op: Vector3 = o.get("global_position")
		var olat := (op - pts[oi]).dot(p.call("sinistra", oi))
		if absf(olat - corsia) < 2.3 and _cambio <= 0.0:
			# da che parte c'è più posto?
			var posto_sx := sxs[oi] - olat
			var posto_dx := dxs[oi] + olat
			_base = olat + 3.0 if posto_sx > posto_dx else olat - 3.0
			_cambio = 2.0
	return _base
