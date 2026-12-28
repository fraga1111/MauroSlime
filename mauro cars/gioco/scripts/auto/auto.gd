extends CharacterBody3D
## UNA MACCHINA IN GARA: guida "da sala giochi" (niente motore fisico vero) + modello (niente pilota dentro e niente
## scritte sopra). Scia dietro le altre macchine e danni alle botte forti: numeri in config.gd ("scia e danni").
## Chi la guida (guida):
##   GIOCATORE  i tasti di questo computer (scripts/input_setup.gd)
##   BOT        il computer (scripts/auto/bot.gd): stessi comandi del giocatore, stessa fisica
##   RETE       un altro giocatore in rete: si muove da sola con le posizioni che arrivano (scripts/gara/rete.gd)
##   FERMA      nessuno (prima della partenza, dopo l'arrivo se non c'è il bot)
## La macchina "galleggia" sul suolo: 4 raggi verso il basso trovano strada, marciapiedi e piazze (così i
## gradini dei marciapiedi non la bloccano); di lato sbatte solo contro transenne e altre macchine.
## Numeri comuni in config.gd (sezione "guida"), quelli di ogni macchina in scripts/dati/macchine.gd.

const Config := preload("res://scripts/config.gd")
const ModelloAuto := preload("res://scripts/auto/modello_auto.gd")
const Strada := preload("res://scripts/pista/strada.gd")

enum Guida { FERMA, GIOCATORE, BOT, RETE }

var guida: int = Guida.FERMA
var dati: Dictionary = {}
var nome := ""                   # il nome dell'auto (classifica, messaggi)
var colore := Color.WHITE
var numero_gara := 1
var bot: RefCounted = null       # scripts/auto/bot.gd quando guida == BOT (o dopo l'arrivo)
var pista: Node = null           # scripts/pista/pista.gd

## comandi (li scrive il giocatore o il bot): gas e freno 0..1, sterzo -1..1 (+ = destra)
var in_gas := 0.0
var in_freno := 0.0
var in_sterzo := 0.0
var in_mano := false
var in_nitro := false

var vel := Vector3.ZERO          # velocità orizzontale (mondo)
var vy := 0.0
var yaw := 0.0                   # direzione del muso (muso = -Z ruotato di yaw)
var sterzo := 0.0
var v_avanti := 0.0              # velocità lungo il muso (per contachilometri, bot, suono)
var nitro := 1.0                 # serbatoio 0..1
var nitro_on := false
var bloccata := true             # prima del VIA: ferma (si può dare gas solo per il rombo)
var fantasma := 0.0              # secondi in cui non urta le altre macchine (dopo "torna in pista")
var urto := 0.0                  # forza dell'ultimo urto (telecamera che trema)
var scia := 0.0                  # 0..1: quanto è in scia dietro un'altra macchina
var danno := 0.0                 # 0..1: quanto è rotta (va più piano); non si aggiusta fino alla fine della gara
var _botta := 0.0                # dopo un danno, per un attimo niente altro danno (la stessa botta vista due volte)
var a_terra := true
var _trasp_fantasma := 0.0       # trasparenza del "fantasma" (lampeggia dopo il rientro in pista)
var _trasp := 0.0                # trasparenza messa ora (fantasma o troppo vicina alla telecamera)
var _pend := 0.0                 # salita sotto la macchina (m per m): sale piano e scende subito (un gradino non è una rampa)
var contromano := 0.0

## dove è in gara (lo aggiorna scripts/gara/gara.gd)
var idx := 0                     # punto della pista più vicino
var giro := 0                    # quante volte ha passato il traguardo (0 = in griglia, 1 = primo giro)
var meta := true                 # ha passato metà giro (serve per contare il giro)
var progresso := 0.0             # metri fatti in tutta la gara (per la classifica)
var arrivata := false
var tempo_arrivo := 0.0
var tempi_giro: Array = []
var inizio_giro := 0.0
var posizione := 1
var peer := 0                    # chi la guida in rete (0 = bot o offline)
var slot := 0                    # posto in griglia (anche id per la rete)

var corpo: Node3D                # tutto ciò che si inclina con il suolo (il modello)
var modello: ModelloAuto
var _beccheggio := 0.0
var _rollio := 0.0
var _sotto: MeshInstance3D
const SOTTO := """
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;
uniform vec2 mezza;
varying vec2 p;
void vertex() { p = VERTEX.xz; }
void fragment() {
	vec2 d = abs(p) - mezza + 0.35;
	float f = length(max(d, 0.0)) + min(max(d.x, d.y), 0.0) - 0.35;
	ALBEDO = vec3(0.004, 0.005, 0.007);
	ALPHA = 0.88 * smoothstep(0.32, -0.40, f);
}
"""
var _molla := Vector3.ZERO       # carrozzeria che balla sulle buche: beccheggio, rollio, altezza (solo grafica)
var _molla_v := Vector3.ZERO
var _in_buca := [0.0, 0.0, 0.0, 0.0]   # ruote AS AD PS PD: quanto è fonda la buca in cui sono
var _rete: Array = []            # RETE: ultime posizioni ricevute [tempo, pos, yaw, beccheggio, rollio, vel, sterzo, freno]
var _ombra_col: CollisionShape3D


func setup(d: Dictionary, col: Color, n: int) -> void:
	dati = d
	colore = col
	numero_gara = n
	collision_layer = Config.LAYER_AUTO
	collision_mask = Config.LAYER_TRANSENNE | Config.LAYER_AUTO
	motion_mode = CharacterBody3D.MOTION_MODE_FLOATING
	wall_min_slide_angle = 0.0
	safe_margin = 0.02
	var shape := BoxShape3D.new()
	var alto: float = float(d["altezza"]) - 0.5
	shape.size = Vector3(float(d["larghezza"]), alto, float(d["lunghezza"]) - 0.08)
	_ombra_col = CollisionShape3D.new()
	_ombra_col.shape = shape
	_ombra_col.position.y = 0.45 + alto / 2.0          # sotto 45 cm passa tutto (marciapiedi, dossi)
	# muso e coda non sono per forza alla stessa distanza dal centro tra gli assi (+z = dietro)
	_ombra_col.position.z = (float(d.get("dietro", 0.0)) - float(d.get("davanti", 0.0))) / 2.0
	add_child(_ombra_col)

	corpo = Node3D.new()
	corpo.name = "Corpo"
	add_child(corpo)
	modello = ModelloAuto.new()
	modello.setup(d, col)
	modello.numero(n, d)
	corpo.add_child(modello)
	modello.in_gara(d, Config.POLVERE * randf_range(0.6, 1.2))
	# ombra di contatto: scuro sotto la scocca, così la macchina non sembra sospesa
	_sotto = MeshInstance3D.new()
	var piano := PlaneMesh.new()
	piano.size = Vector2(float(d["larghezza"]) + 0.7, float(d["lunghezza"]) + 0.7)
	var mat := ShaderMaterial.new()
	mat.shader = Shader.new()
	mat.shader.code = SOTTO
	mat.set_shader_parameter("mezza", Vector2(float(d["larghezza"]), float(d["lunghezza"])) / 2.0)
	piano.material = mat
	_sotto.mesh = piano
	_sotto.position = Vector3(0, 0.03, (float(d.get("dietro", 0.0)) - float(d.get("davanti", 0.0))) / 2.0)
	_sotto.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_sotto)


## Mette la macchina in t (sul suolo), ferma.
func piazza(t: Transform3D) -> void:
	yaw = t.basis.get_euler().y
	global_position = t.origin
	rotation = Vector3(0, yaw, 0)
	vel = Vector3.ZERO
	vy = 0.0
	sterzo = 0.0
	v_avanti = 0.0
	reset_physics_interpolation()


## Torna in pista nel punto i (dopo un incidente o R): ferma, sulla linea, per un po' "fantasma".
func rientra(t: Transform3D) -> void:
	piazza(t)
	fantasma = Config.RIENTRO_FANTASMA


## Quanto rompe una botta a `forza` m/s contro l'ostacolo (0..DANNO_MAX): -1% piano, -30% a tutta velocità.
static func danno_botta(forza: float) -> float:
	if forza <= Config.DANNO_SOGLIA:
		return 0.0
	var t := clampf((forza - Config.DANNO_SOGLIA) / (Config.DANNO_PIENO - Config.DANNO_SOGLIA), 0.0, 1.0)
	return lerpf(Config.DANNO_MIN, Config.DANNO_MAX, pow(t, Config.DANNO_CURVA))


## Una botta (m/s contro il muro o contro l'altra macchina): la macchina si rompe. `parte` = quanta parte dei
## danni prende (1 = chi sbatte o tampona, DANNO_TAMPONATO = chi viene tamponato).
func rompi(forza: float, parte := 1.0) -> void:
	if guida == Guida.RETE or bloccata or _botta > 0.0:
		return
	var d := danno_botta(forza) * parte * (Config.DANNO_BOT if guida == Guida.BOT else 1.0)
	if d <= 0.0:
		return
	danno = minf(danno + d, 1.0)
	_botta = 0.4


## Quanto va forte adesso rispetto ai suoi numeri: più forte in scia, più piano se rotta (lo usa anche bot.gd).
## 30% di danni = 30% più lenta; oltre il 90% cammina pianissimo.
func fattore_vel() -> float:
	return (1.0 + Config.SCIA_VEL * scia) * maxf(1.0 - danno, Config.DANNO_VEL_MIN)


## Scia: c'è una macchina poco davanti, quasi in fila e che va dalla stessa parte? (0 = no, 1 = scia piena)
func _scia_voluta(avanti: Vector3, destra: Vector3) -> float:
	if v_avanti < Config.SCIA_VEL_MIN:
		return 0.0
	var meglio := 0.0
	for o in get_tree().get_nodes_in_group("auto"):
		if o == self:
			continue
		var d: Vector3 = (o as Node3D).global_position - global_position
		var lungo := d.dot(avanti)
		if lungo < 2.0 or lungo > Config.SCIA_DIST or absf(d.dot(destra)) > Config.SCIA_LARGA:
			continue
		if absf(angle_difference(yaw, float(o.get("yaw")))) > 0.5:
			continue
		meglio = maxf(meglio, 1.0 - 0.6 * lungo / Config.SCIA_DIST)     # più vicino, più scia
	return meglio


## Spinta da un'altra macchina che ci è venuta addosso.
func spinta(v: Vector3) -> void:
	if guida == Guida.RETE or bloccata:
		return
	v.y = 0.0
	vel += v.limit_length(Config.SPINTA_MAX)      # (in un vicolo pieno le spinte non si sommano all'infinito)


# ---------------------------------------------------------------- guida

func _physics_process(delta: float) -> void:
	if guida == Guida.RETE:
		_segui_rete()
		return
	_comandi()
	if fantasma > 0.0:
		fantasma -= delta
		collision_mask = Config.LAYER_TRANSENNE
		collision_layer = 0
		_trasp_fantasma = 0.55 if fmod(fantasma, 0.3) < 0.18 else 0.2
		if fantasma <= 0.0:
			collision_mask = Config.LAYER_TRANSENNE | Config.LAYER_AUTO
			collision_layer = Config.LAYER_AUTO
			_trasp_fantasma = 0.0

	var avanti := Vector3(-sin(yaw), 0.0, -cos(yaw))
	var destra := Vector3(cos(yaw), 0.0, -sin(yaw))
	var vf := vel.dot(avanti)
	var vl := vel.dot(destra)
	# scia (sale piano, scende in fretta) e danni
	_botta = maxf(_botta - delta, 0.0)
	var scia_voluta := _scia_voluta(avanti, destra) if not bloccata else 0.0
	scia = move_toward(scia, scia_voluta, delta * Config.SCIA_PRESA * (1.0 if scia_voluta > scia else 2.0))
	var vmax: float = float(dati["vel_max"]) * _vel_scala() * fattore_vel()
	var accel: float = float(dati["accel"]) * (1.0 + Config.SCIA_SPINTA * scia) * maxf(1.0 - Config.DANNO_SPINTA * danno, 0.2)
	var freno: float = float(dati["freno"])

	# nitro: serbatoio che si svuota tenendo SHIFT (col gas) e si riempie da solo
	nitro_on = in_nitro and nitro > 0.0 and in_gas > 0.1 and not bloccata
	if nitro_on:
		nitro = maxf(nitro - delta / Config.NITRO_DURATA, 0.0)
		vmax *= Config.NITRO_VEL
		accel *= Config.NITRO_SPINTA
	else:
		nitro = minf(nitro + delta / Config.NITRO_RICARICA, 1.0)

	if bloccata:
		vf = 0.0
		vl = 0.0
	else:
		if in_gas > 0.0:
			if vf < -0.5:
				vf = move_toward(vf, 0.0, freno * delta)
			else:
				var r := clampf(vf / vmax, 0.0, 1.0)
				vf += accel * in_gas * (1.0 - r * r) * delta
		if in_freno > 0.0:
			if vf > 0.5:
				vf = move_toward(vf, 0.0, freno * in_freno * delta)
			elif in_gas <= 0.0:
				vf = move_toward(vf, -float(dati["retro"]), accel * 0.6 * delta)
		if in_gas <= 0.0 and in_freno <= 0.0:
			vf = move_toward(vf, 0.0, (Config.ATTRITO_ROTOLO + Config.ATTRITO_ARIA * vf * vf) * delta)
		if vf > vmax + 0.5:                                   # finito il nitro: torna alla velocità normale
			vf = move_toward(vf, vmax, 5.0 * delta)
		if in_mano:
			vf = move_toward(vf, 0.0, freno * 0.3 * delta)
		# di lato le gomme tengono (col freno a mano molto meno: derapata); scivolando si perde un po' di velocità
		var aderenza := Config.ADERENZA_FRENO_MANO if in_mano else Config.ADERENZA
		if not a_terra:
			aderenza = 0.5
		vf -= signf(vf) * minf(absf(vl) * 0.12 * delta, absf(vf))
		vl = move_toward(vl, 0.0, aderenza * delta)

	# sterzo: alle alte velocità le ruote girano meno; tornano dritte più in fretta di quanto girano
	var lim: float = float(dati["sterzo"]) * lerpf(1.0, Config.STERZO_ALTA_VEL, clampf(absf(vf) / float(dati["vel_max"]), 0.0, 1.0))
	var voluto := in_sterzo * lim
	# le ruote girano in fretta da fermi e più piano quando si va forte (sterzo dolce anche con la tastiera)
	var rap := Config.STERZO_RAPIDITA * maxf(lim / float(dati["sterzo"]), 0.45) * (1.8 if absf(voluto) < absf(sterzo) else 1.0)
	sterzo = move_toward(sterzo, voluto, rap * delta)

	vel = avanti * vf + destra * vl
	if a_terra and not bloccata:
		# sterzo "a bicicletta"; col freno a mano gira di più
		var giro := vf / float(dati["passo"]) * tan(sterzo) * (1.4 if in_mano else 1.0)
		# ...ma il muso non gira più in fretta di quanto le gomme tengono (ADERENZA / velocità): a tutta velocità
		# la macchina allarga invece di andare in testacoda
		var presa := Config.ADERENZA * (Config.STERZO_PRESA_MANO if in_mano else Config.STERZO_PRESA) / maxf(absf(vf), 1.0)
		yaw -= clampf(giro, -presa, presa) * delta
	v_avanti = vf

	# di lato: transenne e altre macchine
	var prima := vel
	velocity = vel
	move_and_slide()
	urto = maxf(urto - delta * 3.0, 0.0)      # (per telecamera, suoni, scintille: si spegne piano)
	var muro := 0.0                           # quanto forte contro una transenna (m/s verso il muro)
	var striscia := false
	var contatto := false                    # tocca un'altra macchina
	for i in get_slide_collision_count():
		var c := get_slide_collision(i)
		var n := c.get_normal()
		n.y = 0.0
		if n.length_squared() < 0.01:
			continue
		n = n.normalized()
		var colpo := -prima.dot(n)
		var altra := c.get_collider()
		if altra != null and altra.has_method("spinta"):          # un'altra macchina: la spingi
			# conta quanto le vai addosso rispetto a come si muove lei (se scappa, niente spinta)
			var vo: Variant = altra.get("vel")
			var rel := colpo + (vo as Vector3).dot(n) if vo is Vector3 else colpo
			if rel > 0.3:
				altra.call("spinta", -n * minf(rel * 0.5, Config.SPINTA_MAX))
				urto = maxf(urto, rel * 0.6)
				# chi va addosso all'altra (tampona) prende tutti i danni, chi viene tamponato solo
				# DANNO_TAMPONATO; frontale o di lato si dividono secondo chi correva di più verso l'altra
				var mia_parte := clampf(colpo / rel, 0.0, 1.0)
				var sua_parte := clampf(((vo as Vector3).dot(n) if vo is Vector3 else 0.0) / rel, 0.0, 1.0)
				rompi(rel, lerpf(Config.DANNO_TAMPONATO, 1.0, mia_parte))
				altra.call("rompi", rel, lerpf(Config.DANNO_TAMPONATO, 1.0, sua_parte))
			contatto = true
			continue
		striscia = true
		muro = maxf(muro, colpo)
	vel = Vector3(velocity.x, 0.0, velocity.z)
	if striscia:
		# la botta fa perdere velocità UNA volta (la parte contro il muro l'ha già tolta move_and_slide);
		# poi, finché si striscia, si frena un po'. Staccati dal muro si riparte subito.
		if muro > urto + 1.0:
			vel *= 1.0 - clampf(muro * Config.URTO_PERDITA, 0.0, Config.URTO_PERDITA_MAX)
			rompi(muro)
		vel *= maxf(1.0 - Config.STRISCIA_ATTRITO * delta, 0.0)
		urto = maxf(urto, muro)
		# strisciando contro il muro il muso si gira un po' come la strada (solo finché lo tocca)
		if vel.length() > 4.0 and vf > 0.0:
			yaw = lerp_angle(yaw, atan2(-vel.x, -vel.z), clampf(delta * 3.0, 0.0, 1.0))
	if contatto:                              # attaccati a un'altra macchina: si frena un po' tutti e due
		vel *= maxf(1.0 - Config.CONTATTO_ATTRITO * delta, 0.0)
	# per sicurezza: mai più veloce del massimo col nitro (urti strani, incastri)
	var tetto := float(dati["vel_max"]) * Config.NITRO_VEL * 1.1
	if vel.length() > tetto:
		vel = vel.normalized() * tetto

	_suolo(delta)
	rotation = Vector3(0.0, yaw, 0.0)
	_inclina(delta)
	if global_position.y < -40.0 and pista:
		rientra(pista.call("trasformazione", idx, 0.0))


## Inclina la carrozzeria come il suolo e la fa ballare quando una ruota prende una buca o un tombino
## (Strada.buca). Solo grafica: velocità, guida e rete non cambiano.
func _inclina(delta: float) -> void:
	var b := Basis(Vector3.UP, yaw)
	var mezzo: float = float(dati["passo"]) / 2.0
	var lato: float = float(dati["larghezza"]) / 2.0 - 0.15
	for k in 4:
		var destra := 1.0 if k % 2 == 1 else -1.0
		var davanti := 1.0 if k < 2 else -1.0
		var fondo := Strada.buca(global_position + b * Vector3(lato * destra, 0.0, -mezzo * davanti)) if a_terra else 0.0
		if fondo > float(_in_buca[k]) + 0.01:
			var f := fondo * clampf(absf(v_avanti) / 14.0, 0.0, 1.4)
			_molla_v -= Vector3(davanti * Config.BUCA_BECCA, destra * Config.BUCA_ROLLIO, Config.BUCA_ALTO) * f
		_in_buca[k] = fondo
	var dt := minf(delta, 0.03)
	_molla_v += (_molla * -Config.MOLLA_FORZA - _molla_v * Config.MOLLA_FRENA) * dt
	_molla = (_molla + _molla_v * dt).clamp(Vector3(-0.09, -0.09, -0.07), Vector3(0.09, 0.09, 0.07))
	corpo.rotation = Vector3(_beccheggio + _molla.x, 0.0, _rollio + _molla.y)
	corpo.position.y = _molla.z


## Altezza: 4 raggi verso il basso (davanti, dietro, sinistra, destra) trovano il suolo.
func _suolo(delta: float) -> void:
	var spazio := get_world_3d().direct_space_state
	var b := Basis(Vector3.UP, yaw)
	var mezzo: float = float(dati["passo"]) / 2.0
	var lato: float = float(dati["larghezza"]) / 2.0 - 0.1
	var h := []
	for off in [Vector3(0, 0, -mezzo), Vector3(0, 0, mezzo), Vector3(-lato, 0, 0), Vector3(lato, 0, 0)]:
		var p: Vector3 = global_position + b * off
		var q := PhysicsRayQueryParameters3D.create(p + Vector3.UP * 1.6, p + Vector3.DOWN * 6.0, Config.LAYER_SUOLO)
		var r := spazio.intersect_ray(q)
		h.append(float(r["position"].y) if r else NAN)
	var validi := []
	for v in h:
		if not is_nan(v):
			validi.append(v)
	var suolo := global_position.y
	if validi.is_empty():
		if pista:
			suolo = float(pista.call("altezza", idx))
	else:
		suolo = (validi.min() + validi.max()) / 2.0 if validi.size() < 4 else (h[0] + h[1]) / 2.0
	var pend := 0.0
	if not is_nan(h[0]) and not is_nan(h[1]):
		pend = (float(h[0]) - float(h[1])) / float(dati["passo"])
	_pend = pend if pend < _pend else lerpf(_pend, pend, clampf(delta * 8.0, 0.0, 1.0))
	var sale := v_avanti * _pend if v_avanti > 0.0 else 0.0         # m/s in su seguendo la rampa
	var y := global_position.y
	# in cima a una rampa la strada sparisce sotto le ruote: si vola, con la spinta in su della rampa
	if a_terra and _pend > Config.SALTO_PENDENZA and suolo < y + sale * delta - 0.2:
		vy = sale
	if y > suolo + 0.35 or vy > 0.5:
		var prima := vy
		vy -= Config.GRAVITA * delta
		y += vy * delta
		if y <= suolo:
			y = suolo
			vy = 0.0
			if prima < -Config.ATTERRA_BOTTA:          # atterraggio pesante: la telecamera trema, si sente la botta
				urto = maxf(urto, -prima * 0.5)
		a_terra = y <= suolo + 0.05
	else:
		y = lerpf(y + sale * delta, suolo, clampf(delta * Config.SALITA_SUOLO, 0.0, 1.0))
		vy = 0.0
		a_terra = true
	global_position.y = y
	# inclinazione: davanti/dietro e sinistra/destra
	var bec := 0.0
	var rol := 0.0
	if not a_terra:                                    # in volo: il muso segue la traiettoria (in su, poi giù)
		bec = atan2(vy, maxf(absf(v_avanti), 5.0)) * 0.6
	elif not is_nan(h[0]) and not is_nan(h[1]):
		bec = atan2(float(h[0]) - float(h[1]), float(dati["passo"]))
	if a_terra and not is_nan(h[2]) and not is_nan(h[3]):
		rol = atan2(float(h[3]) - float(h[2]), lato * 2.0)
	var k := clampf(delta * 8.0, 0.0, 1.0)
	_beccheggio = lerpf(_beccheggio, clampf(bec, -0.35, 0.35), k)
	_rollio = lerpf(_rollio, clampf(rol, -0.3, 0.3), k)


func _comandi() -> void:
	match guida:
		Guida.GIOCATORE:
			in_gas = Input.get_action_strength("gas")
			in_freno = Input.get_action_strength("freno")
			in_sterzo = Input.get_axis("sinistra", "destra")
			in_mano = Input.is_action_pressed("freno_mano")
			in_nitro = Input.is_action_pressed("nitro")
		Guida.BOT:
			if bot:
				bot.call("guida", self)
		_:
			in_gas = 0.0
			in_freno = 0.0
			in_sterzo = 0.0
			in_mano = false
			in_nitro = false


func _vel_scala() -> float:
	if guida == Guida.BOT and bot:
		return float(bot.get("vel_scala")) * (1.0 + float(bot.get("elastico")))
	return 1.0


func _process(delta: float) -> void:
	modello.danno(danno)
	_sotto.visible = a_terra
	_sotto.rotation = Vector3(corpo.rotation.x - _molla.x, 0, corpo.rotation.z - _molla.y)
	modello.aggiorna(delta, v_avanti, sterzo, in_freno > 0.1 and v_avanti > 0.5 or in_mano)
	# trasparente se "fantasma" o se sta attaccata alla telecamera (ma non la macchina che la telecamera segue)
	var t := _trasp_fantasma
	var cam := get_viewport().get_camera_3d()
	if cam and cam.get("bersaglio") != self 			and cam.global_position.distance_to(global_position + Vector3.UP * 0.8) < Config.AUTO_TRASPARENTE:
		t = maxf(t, 0.7)
	if absf(t - _trasp) > 0.01:
		_trasp = t
		_trasparenza(t)


func fari(acceso: bool) -> void:
	modello.fari(acceso)


func cambia_fari() -> void:
	modello.fari(not modello.fari_accesi)


func _trasparenza(a: float) -> void:
	for n in corpo.find_children("*", "MeshInstance3D", true, false):
		(n as MeshInstance3D).transparency = a


# ---------------------------------------------------------------- rete

## Lo stato da mandare agli altri (scripts/gara/rete.gd).
func stato() -> Array:
	return [global_position, yaw, _beccheggio, _rollio, v_avanti, sterzo, in_freno > 0.1 or in_mano,
			giro, progresso, idx, arrivata, tempo_arrivo, danno]


## Arriva lo stato di una macchina guidata da un altro computer.
func ricevi(s: Array) -> void:
	var adesso := Time.get_ticks_msec() / 1000.0
	_rete.append([adesso] + s)
	while _rete.size() > 8:
		_rete.pop_front()
	giro = int(s[7])
	progresso = float(s[8])
	idx = int(s[9])
	arrivata = bool(s[10])
	tempo_arrivo = float(s[11])
	if s.size() > 12:
		danno = float(s[12])


func _segui_rete() -> void:
	if _rete.is_empty():
		return
	var t := Time.get_ticks_msec() / 1000.0 - Config.RITARDO_RETE
	var a: Array = _rete[0]
	var b: Array = _rete[_rete.size() - 1]
	for i in _rete.size() - 1:
		if float(_rete[i][0]) <= t and float(_rete[i + 1][0]) >= t:
			a = _rete[i]
			b = _rete[i + 1]
			break
	var k := 1.0
	var dt := float(b[0]) - float(a[0])
	if dt > 0.0001:
		k = clampf((t - float(a[0])) / dt, 0.0, 1.3)       # un pochino oltre: indovina dove va
	var pa: Vector3 = a[1]
	var pb: Vector3 = b[1]
	global_position = pa.lerp(pb, k)
	yaw = lerp_angle(float(a[2]), float(b[2]), k)
	rotation = Vector3(0.0, yaw, 0.0)
	_beccheggio = lerpf(float(a[3]), float(b[3]), k)
	_rollio = lerpf(float(a[4]), float(b[4]), k)
	_inclina(get_physics_process_delta_time())
	v_avanti = lerpf(float(a[5]), float(b[5]), k)
	sterzo = float(b[6])
	in_freno = 1.0 if bool(b[7]) else 0.0
