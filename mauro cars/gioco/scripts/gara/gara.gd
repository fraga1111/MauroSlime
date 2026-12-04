extends Node
## LA GARA: mette le macchine in griglia, accende il semaforo, conta giri e tempi, fa la classifica, decide
## quando è finita. Da soli (bot) o in rete (scripts/gara/rete.gd): ogni computer muove le SUE macchine
## (la sua, e i bot se ospita) e conta i loro giri; delle altre riceve posizione, giro e progresso.
##
## Ogni posto della griglia (cfg["posti"]) è un dizionario:
##   {"tipo": "umano"|"bot", "peer": id di rete (0 offline o bot), "nome", "pilota", "macchina", "colore",
##    "difficolta"}
## Giro: 0 = in griglia (dietro la linea), 1 = primo giro... arriva chi passa la linea con giro > giri.

signal messaggio(testo: String, durata: float)
signal arrivato(posizione: int)          # la TUA macchina ha finito
signal finita                            # gara chiusa: classifica definitiva

const Config := preload("res://scripts/config.gd")
const Auto := preload("res://scripts/auto/auto.gd")
const Bot := preload("res://scripts/auto/bot.gd")
const Macchine := preload("res://scripts/dati/macchine.gd")

var pista: Node = null
var rete: Node = null
var online := false
var ospito := true               # offline o chi ospita: guida i bot
var giri := Config.GIRI
var auto: Array = []             # per posto in griglia
var mia: Node = null             # la macchina di questo computer
var stato := "attesa"            # attesa, semaforo, gara, fine
var tempo := 0.0                 # secondi dal VIA
var luci := 0                    # luci rosse accese (semaforo)
var verde := 0.0                 # secondi di luce verde rimasti dopo il VIA
var classifica: Array = []       # macchine in ordine
var giro_migliore := INF         # il tuo giro più veloce in questa gara
var _sem_t := 0.0
var _sem_attesa := 1.0
var _primo_arrivo := -1.0
var _invio := 0.0
var _fine_t := -1.0
var _pos_mia := 0                # posizione annunciata (per "SORPASSO!")
var _pos_nuova := 0
var _pos_stabile := 0.0
var _fermo_mia := 0.0            # secondi in cui la tua macchina è ferma col gas premuto
var _zitto := 0.0                # secondi in cui non si annunciano i sorpassi (c'è un altro messaggio)


func prepara(cfg: Dictionary, p: Node, r: Node, in_rete: bool) -> void:
	pista = p
	rete = r
	online = in_rete
	ospito = not in_rete or r.get("ospito")
	giri = int(cfg.get("giri", Config.GIRI))
	var rng := RandomNumberGenerator.new()
	rng.seed = int(cfg.get("seme", 7))
	_sem_attesa = rng.randf_range(Config.SEMAFORO_ATTESA[0], Config.SEMAFORO_ATTESA[1])
	var io := multiplayer.get_unique_id() if in_rete else 0
	var posti: Array = cfg["posti"]
	for k in posti.size():
		var s: Dictionary = posti[k]
		var a := Auto.new()
		a.name = "Auto%d" % k
		var colore: Color = s.get("colore", Color.WHITE)
		a.setup(Macchine.dati(String(s.get("macchina", "agila"))), colore, int(s.get("pilota", 0)), k + 1)
		a.nome = String(s.get("nome", "PILOTA"))
		a.slot = k
		a.peer = int(s.get("peer", 0))
		a.pista = pista
		add_child(a)
		a.add_to_group("auto")
		a.piazza(pista.call("griglia", k))
		a.idx = pista.call("vicino_ovunque", a.global_position)
		a.giro = 0
		a.meta = true
		_strato_grafico(a)
		if String(s["tipo"]) == "umano":
			if a.peer == io:
				a.guida = Auto.Guida.GIOCATORE
				mia = a
			else:
				a.guida = Auto.Guida.RETE
		else:
			a.bot = Bot.new(String(s.get("difficolta", "MEDIA")), int(cfg.get("seme", 7)) + k * 31)
			a.guida = Auto.Guida.BOT if ospito else Auto.Guida.RETE
		a.metti_nome(a != mia)
		auto.append(a)
	if mia == null and not auto.is_empty():
		mia = auto[0]                    # (solo nei test: nessun umano) si segue la prima
	classifica = auto.duplicate()
	_posizioni()


## Le macchine stanno sullo strato grafico 2: così la vernice della linea di partenza (Decal) non le colora.
func _strato_grafico(a: Node) -> void:
	for n in a.find_children("*", "VisualInstance3D", true, false):
		(n as VisualInstance3D).layers = 2


func avvia_semaforo() -> void:
	stato = "semaforo"
	_sem_t = 0.0
	luci = 0
	pista.call("semaforo", 0)


func _physics_process(delta: float) -> void:
	match stato:
		"semaforo":
			_sem_t += delta
			var accese := mini(int(_sem_t / Config.SEMAFORO_LUCE), 5)
			if accese != luci:
				luci = accese
				pista.call("semaforo", luci)
			if _sem_t >= 5.0 * Config.SEMAFORO_LUCE + _sem_attesa:
				_via()
		"gara", "fine":
			tempo += delta
	if verde > 0.0:
		verde -= delta
		if verde <= 0.0:
			pista.call("semaforo", 0)

	for a in auto:
		if is_instance_valid(a) and a.guida != Auto.Guida.RETE:
			_avanza(a, delta)
	_posizioni()
	_annuncia_posizione(delta)
	_aiuta(delta)
	_elastico()
	_controlla_fine(delta)
	if online and rete:
		_invio -= delta
		if _invio <= 0.0:
			_invio = 1.0 / Config.INVII_AL_SECONDO
			for a in auto:
				if is_instance_valid(a) and a.guida != Auto.Guida.RETE and (a == mia or a.bot != null):
					rete.call("invia", a.slot, a.stato())


func _via() -> void:
	stato = "gara"
	tempo = 0.0
	luci = 0
	verde = 1.5
	pista.call("semaforo", 0, true)
	for a in auto:
		a.bloccata = false
		a.inizio_giro = 0.0
	messaggio.emit("VIA!", 1.2)


## Dove è la macchina a sulla pista, giri, tempi (solo per le macchine mosse da questo computer).
func _avanza(a: Node, delta: float) -> void:
	var n: int = pista.n
	var lung: float = pista.lunghezza
	var vecchio: int = a.idx
	var nuovo: int = pista.call("vicino", a.global_position, vecchio)
	if vecchio > n * 0.8 and nuovo < n * 0.2:
		if a.meta:
			a.giro += 1
			a.meta = false
			_giro_fatto(a)
	elif vecchio < n * 0.2 and nuovo > n * 0.8:
		a.giro -= 1                      # ripassata la linea all'indietro
		a.meta = true
	if nuovo > n * 0.4 and nuovo < n * 0.6:
		a.meta = true
	a.idx = nuovo
	var s: float = pista.call("metri", a.global_position, nuovo)
	if nuovo < n * 0.1 and s > lung * 0.5:
		s -= lung
	elif nuovo > n * 0.9 and s < lung * 0.5:
		s += lung
	a.progresso = (a.giro - 1) * lung + s
	# contromano (solo per dirtelo)
	var t: Vector3 = pista.tang[nuovo]
	var muso := Vector3(-sin(a.yaw), 0.0, -cos(a.yaw))
	if stato == "gara" and muso.dot(t) < -0.3 and a.v_avanti > 3.0:
		a.contromano += delta
	else:
		a.contromano = 0.0


func _giro_fatto(a: Node) -> void:
	if stato != "gara" and stato != "fine":
		return
	if a.giro >= 2:
		var t: float = tempo - a.inizio_giro
		a.tempi_giro.append(t)
		a.inizio_giro = tempo
		if a == mia:
			var prima: float = giro_migliore
			var nuovo: bool = t < giro_migliore
			giro_migliore = minf(giro_migliore, t)
			if a.giro <= giri:
				var diff := ""                   # distacco dal tuo giro migliore di prima
				if prima < INF:
					diff = "   (%s%.3f)" % ["-" if t < prima else "+", absf(t - prima)]
				messaggio.emit("GIRO %d   %s%s%s" % [a.giro - 1, tempo_testo(t), diff, "   GIRO MIGLIORE!" if nuovo and a.giro > 2 else ""], 2.5)
				_zitto = 2.6
	if a.giro == giri and giri > 1 and a == mia:
		messaggio.emit("ULTIMO GIRO!", 2.5)
		_zitto = 2.6
	if a.giro > giri and not a.arrivata:
		a.arrivata = true
		a.tempo_arrivo = tempo
		_posizioni()
		if a.bot == null and _primo_arrivo < 0.0:
			_primo_arrivo = tempo
		if a == mia:
			arrivato.emit(a.posizione)
			# giro d'onore: guida il computer, piano
			if a.guida == Auto.Guida.GIOCATORE:
				a.bot = Bot.new("FACILE", 99)
				a.bot.vel_scala = 0.45
				a.guida = Auto.Guida.BOT


## "SORPASSO!" quando guadagni una posizione, "TI HANNO PASSATO" quando la perdi (solo se resta così per un
## attimo: due macchine affiancate non fanno lampeggiare la scritta).
func _annuncia_posizione(delta: float) -> void:
	_zitto = maxf(_zitto - delta, 0.0)
	if mia == null or not is_instance_valid(mia) or stato != "gara" or mia.arrivata or auto.size() < 2:
		return
	var p: int = mia.posizione
	if p != _pos_nuova:
		_pos_nuova = p
		_pos_stabile = 0.0
	else:
		_pos_stabile += delta
	if _pos_stabile < 0.6 or p == _pos_mia:
		return
	if _pos_mia > 0 and tempo > 4.0 and _zitto <= 0.0:
		if p < _pos_mia:
			messaggio.emit("SORPASSO!   %d°" % p, 1.4)
		else:
			messaggio.emit("TI HANNO PASSATO   %d°" % p, 1.4)
		_zitto = 1.0
	_pos_mia = p


## Se resti bloccato col gas premuto: "PREMI R"; se finisci lontano dalla pista (un buco tra le transenne):
## si torna in pista da soli.
func _aiuta(delta: float) -> void:
	if mia == null or not is_instance_valid(mia) or stato != "gara" or mia.guida != Auto.Guida.GIOCATORE:
		return
	if absf(float(mia.v_avanti)) < 1.5 and (float(mia.in_gas) > 0.3 or float(mia.in_freno) > 0.3):
		_fermo_mia += delta
	else:
		_fermo_mia = 0.0
	if _fermo_mia > Config.AIUTO_BLOCCATO and _zitto <= 0.0:
		messaggio.emit("BLOCCATO? PREMI R", 2.2)
		_zitto = 2.5
		_fermo_mia = -4.0                # se resta lì, lo ridice dopo un po'
	var i: int = mia.idx
	var c: Vector3 = pista.pos[i]
	var p: Vector3 = mia.global_position
	var fuori := Vector2(p.x - c.x, p.z - c.z).length() - maxf(float(pista.sx[i]), float(pista.dx[i]))
	if fuori > Config.AIUTO_FUORI:
		rientra_mia()
		messaggio.emit("DI NUOVO IN PISTA", 1.5)
		_zitto = 1.6


## Bot "elastici" (solo chi guida i bot): un po' più piano quando sono molto avanti al primo giocatore, un po'
## più forte quando sono molto indietro. Così la gara resta tirata (config: ELASTICO_*).
func _elastico() -> void:
	if not ospito or stato != "gara":
		return
	var rif := -INF
	for a in auto:
		if is_instance_valid(a) and (a.bot == null or a == mia) and not a.arrivata:
			rif = maxf(rif, float(a.progresso))
	if rif == -INF:
		return
	for a in auto:
		if not is_instance_valid(a) or a.bot == null or a == mia:
			continue
		var d: float = float(a.progresso) - rif
		var e := 0.0
		if d > 0.0:
			e = -Config.ELASTICO_FRENA * clampf(d / Config.ELASTICO_METRI, 0.0, 1.0)
		else:
			e = Config.ELASTICO_SPINGE * clampf(-d / Config.ELASTICO_METRI, 0.0, 1.0)
		a.bot.elastico = 0.0 if a.arrivata else e


## Ordina le macchine: prima chi è arrivato (per tempo), poi chi è più avanti.
func _posizioni() -> void:
	classifica = auto.filter(func(x): return is_instance_valid(x))
	classifica.sort_custom(func(a, b):
		if a.arrivata != b.arrivata:
			return a.arrivata
		if a.arrivata:
			return a.tempo_arrivo < b.tempo_arrivo
		return a.progresso > b.progresso)
	for i in classifica.size():
		classifica[i].posizione = i + 1


func _controlla_fine(delta: float) -> void:
	if stato != "gara":
		return
	var umani := auto.filter(func(x): return is_instance_valid(x) and (x.bot == null or x == mia))
	var tutti := true
	for a in umani:
		if not a.arrivata:
			tutti = false
	if mia and mia.arrivata and not online:
		tutti = true                     # da solo: quando arrivi tu, la gara è finita per te
	var scaduto := _primo_arrivo >= 0.0 and tempo - _primo_arrivo > Config.FINE_DOPO_PRIMO
	if tutti or scaduto:
		if _fine_t < 0.0:
			_fine_t = 2.5
		_fine_t -= delta
		if _fine_t <= 0.0:
			stato = "fine"
			_posizioni()
			finita.emit()


## R: la tua macchina torna in pista, ferma, dove eri arrivato.
func rientra_mia() -> void:
	if mia and stato == "gara" and mia.guida == Auto.Guida.GIOCATORE:
		mia.rientra(pista.call("trasformazione", mia.idx, 0.0))


## Stato di una macchina arrivato dalla rete.
func ricevi_stato(slot: int, s: Array) -> void:
	if slot < 0 or slot >= auto.size():
		return
	var a: Node = auto[slot]
	if is_instance_valid(a) and a.guida == Auto.Guida.RETE:
		var era: bool = a.arrivata
		a.ricevi(s)
		if a.arrivata and not era and a.bot == null and _primo_arrivo < 0.0:
			_primo_arrivo = tempo


## Un giocatore è uscito: la sua macchina sparisce.
func togli_peer(peer: int) -> void:
	for a in auto:
		if is_instance_valid(a) and a.peer == peer and a.bot == null and a != mia:
			a.queue_free()
			messaggio.emit("%s è uscito" % a.nome, 2.5)


## Righe per la classifica (HUD): posizione, nome, numero, colore, tempo o distacco, giro migliore.
func righe() -> Array:
	var out := []
	var primo: Node = classifica[0] if not classifica.is_empty() else null
	for a in classifica:
		var tempo_txt := ""
		if a.arrivata:
			tempo_txt = tempo_testo(a.tempo_arrivo)
			if primo and a != primo:
				tempo_txt += "  (+%s)" % tempo_testo(a.tempo_arrivo - primo.tempo_arrivo)
		elif primo:
			var dietro: float = primo.progresso - a.progresso
			var lung: float = pista.lunghezza
			tempo_txt = "+%d GIRI" % int(dietro / lung) if dietro >= lung else "+%d m" % int(dietro)
			if stato == "fine":
				tempo_txt = "NON ARRIVATO" if dietro > 0.0 else "--"
		var migliore := INF
		for t in a.tempi_giro:
			migliore = minf(migliore, float(t))
		out.append({"pos": a.posizione, "nome": a.nome, "numero": a.numero_gara, "colore": a.colore,
				"tempo": tempo_txt, "migliore": tempo_testo(migliore) if migliore < INF else "--",
				"io": a == mia, "bot": a.bot != null and a != mia, "giro": clampi(a.giro, 0, giri)})
	return out


static func tempo_testo(t: float) -> String:
	if t == INF or t < 0.0:
		return "--:--.---"
	var m := int(t / 60.0)
	var s := t - m * 60.0
	return "%d:%06.3f" % [m, s]
