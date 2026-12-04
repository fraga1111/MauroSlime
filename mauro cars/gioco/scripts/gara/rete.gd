extends Node
## MULTIPLAYER IN RETE LOCALE (stessa rete: casa, ufficio).
## Uno OSPITA (porta Config.PORTA), gli altri si UNISCONO (il menu trova le partite da solo grazie al "faro",
## oppure si scrive l'IP). Prima della gara si sta nella STANZA: chi ospita sceglie giri, bot e difficoltà e
## preme PARTI; tutti costruiscono la stessa griglia (cfg), dicono "pronto", e chi ospita accende il semaforo.
## In gara ognuno manda 20 volte al secondo lo stato della SUA macchina (chi ospita anche quello dei bot); con
## server_relay di Godot i messaggi passano da chi ospita, quindi tutti vedono tutti.
## Questo nodo si chiama sempre "Rete" ed è figlio di Main (le rpc cercano lo stesso percorso ovunque).

signal stanza_cambiata                 # giocatori o opzioni della stanza cambiati
signal collegato                       # client: entrato nella stanza
signal errore(testo: String)
signal chiusa(testo: String)           # la partita è finita (chi ospitava è uscito...)
signal partenza(cfg: Dictionary)       # costruire la gara
signal via                             # tutti pronti: semaforo!
signal torna_stanza                    # dopo la gara, di nuovo nella stanza

const Config := preload("res://scripts/config.gd")
const TAG := "MAUROCARS"

var online := false
var ospito := false
var io := {}                           # {"nome", "pilota", "macchina", "colore", "ver"}
var giocatori := {}                    # id di rete -> info (lo tiene chi ospita e lo manda a tutti)
var opzioni := {"giri": Config.GIRI, "bot": 3, "difficolta": "MEDIA"}
var in_gara := false
var gara: Node = null                  # scripts/gara/gara.gd durante la gara
var _pronti := {}
var _attesa_pronti := -1.0
var _faro: PacketPeerUDP
var _faro_t := 0.0
static var _versione := ""


func _ready() -> void:
	io["ver"] = versione()
	multiplayer.peer_disconnected.connect(_uscito)
	multiplayer.connected_to_server.connect(_collegato)
	multiplayer.connection_failed.connect(func(): errore.emit("Non riesco a collegarmi."); esci())
	multiplayer.server_disconnected.connect(func(): _chiudi("Chi ospitava ha chiuso la partita."))


func ospita() -> int:
	var peer := ENetMultiplayerPeer.new()
	var err := peer.create_server(Config.PORTA, Config.POSTI)
	if err != OK:
		return err
	multiplayer.multiplayer_peer = peer
	online = true
	ospito = true
	in_gara = false
	giocatori = {1: io.duplicate()}
	_faro = PacketPeerUDP.new()
	_faro.set_broadcast_enabled(true)
	_faro.set_dest_address("255.255.255.255", Config.PORTA_FARO)
	stanza_cambiata.emit()
	return OK


func unisciti(ip: String) -> int:
	var peer := ENetMultiplayerPeer.new()
	var err := peer.create_client(ip.strip_edges(), Config.PORTA)
	if err != OK:
		return err
	multiplayer.multiplayer_peer = peer
	online = true
	ospito = false
	return OK


func esci() -> void:
	if multiplayer.multiplayer_peer:
		multiplayer.multiplayer_peer.close()
	multiplayer.multiplayer_peer = null
	online = false
	ospito = false
	in_gara = false
	giocatori.clear()
	if _faro:
		_faro.close()
		_faro = null


func _chiudi(testo: String) -> void:
	esci()
	chiusa.emit(testo)


func _collegato() -> void:
	_presentati.rpc_id(1, io)


func _uscito(id: int) -> void:
	giocatori.erase(id)
	_pronti.erase(id)
	if gara:
		gara.call("togli_peer", id)
	if ospito:
		_manda_stanza()


## Il mio nome, pilota, macchina o colore sono cambiati (nel menu della stanza).
func cambia_io(info: Dictionary) -> void:
	for k in info:
		io[k] = info[k]
	if not online:
		return
	if ospito:
		giocatori[1] = io.duplicate()
		_manda_stanza()
	else:
		_presentati.rpc_id(1, io)


## Chi ospita cambia giri, bot o difficoltà.
func cambia_opzioni(o: Dictionary) -> void:
	for k in o:
		opzioni[k] = o[k]
	if ospito:
		_manda_stanza()


@rpc("any_peer", "reliable")
func _presentati(info: Dictionary) -> void:
	if not ospito:
		return
	var chi := multiplayer.get_remote_sender_id()
	if String(info.get("ver", "")) != String(io["ver"]):
		_rifiuta.rpc_id(chi, "Avete versioni diverse del gioco (tu %s, chi ospita %s): aggiornate tutti e due." % [info.get("ver", "?"), io["ver"]])
		return
	if in_gara and not giocatori.has(chi):
		_rifiuta.rpc_id(chi, "La gara è già partita: aspetta la prossima.")
		return
	if giocatori.size() >= Config.POSTI and not giocatori.has(chi):
		_rifiuta.rpc_id(chi, "La partita è piena.")
		return
	giocatori[chi] = info
	_manda_stanza()


@rpc("authority", "reliable")
func _rifiuta(testo: String) -> void:
	_chiudi(testo)


func _manda_stanza() -> void:
	_stanza.rpc(giocatori, opzioni)
	stanza_cambiata.emit()


@rpc("authority", "reliable")
func _stanza(g: Dictionary, o: Dictionary) -> void:
	var primo := giocatori.is_empty()
	giocatori = g
	opzioni = o
	if primo:
		collegato.emit()
	stanza_cambiata.emit()


## Chi ospita: PARTI. Griglia: prima i giocatori (chi ospita in pole), poi i bot.
func parti(cfg: Dictionary) -> void:
	if not ospito:
		return
	in_gara = true
	_pronti.clear()
	_attesa_pronti = 60.0
	_parti.rpc(cfg)
	_parti(cfg)


@rpc("authority", "reliable")
func _parti(cfg: Dictionary) -> void:
	in_gara = true
	partenza.emit(cfg)


## Questo computer ha costruito la gara.
func pronto() -> void:
	if ospito:
		_sono_pronto_da(1)
	else:
		_sono_pronto.rpc_id(1)


@rpc("any_peer", "reliable")
func _sono_pronto() -> void:
	_sono_pronto_da(multiplayer.get_remote_sender_id())


func _sono_pronto_da(id: int) -> void:
	if not ospito:
		return
	_pronti[id] = true
	var tutti := true
	for g in giocatori:
		if not _pronti.has(g):
			tutti = false
	if tutti:
		_attesa_pronti = -1.0
		_via.rpc()
		via.emit()


@rpc("authority", "reliable")
func _via() -> void:
	via.emit()


## Chi ospita, a gara finita: tutti di nuovo nella stanza.
func di_nuovo_stanza() -> void:
	if not ospito:
		return
	in_gara = false
	_di_nuovo.rpc()
	torna_stanza.emit()
	_manda_stanza()


@rpc("authority", "reliable")
func _di_nuovo() -> void:
	in_gara = false
	torna_stanza.emit()


## Stato di una macchina (posto in griglia slot) a tutti gli altri.
func invia(slot: int, s: Array) -> void:
	_stato.rpc(slot, s)


@rpc("any_peer", "unreliable_ordered")
func _stato(slot: int, s: Array) -> void:
	if gara:
		gara.call("ricevi_stato", slot, s)


func _process(delta: float) -> void:
	if _faro and ospito:
		_faro_t -= delta
		if _faro_t <= 0.0:
			_faro_t = 1.0
			var nome := String(io.get("nome", "?"))
			var msg := "%s|%s|%d|%d|%s" % [TAG, nome.replace("|", " "), giocatori.size(), 1 if in_gara else 0, io["ver"]]
			_faro.put_packet(msg.to_utf8_buffer())
	if _attesa_pronti > 0.0:
		_attesa_pronti -= delta
		if _attesa_pronti <= 0.0:                 # qualcuno ci mette troppo: si parte lo stesso
			_via.rpc()
			via.emit()


## Indirizzi IPv4 di rete locale di questo computer (da dare agli amici).
static func ip_locali() -> PackedStringArray:
	var out := PackedStringArray()
	for a in IP.get_local_addresses():
		if a.begins_with("192.168.") or a.begins_with("10."):
			out.append(a)
		elif a.begins_with("172."):
			var b := int(a.split(".")[1])
			if b >= 16 and b <= 31:
				out.append(a)
	return out


## Codice della versione: impronta degli script. Due computer con codici diversi non giocano insieme.
static func versione() -> String:
	if _versione != "":
		return _versione
	var ctx := HashingContext.new()
	ctx.start(HashingContext.HASH_MD5)
	var files := PackedStringArray()
	_raccogli("res://scripts", files)
	files.sort()
	for f in files:
		ctx.update(FileAccess.get_file_as_bytes(f))
	_versione = ctx.finish().hex_encode().substr(0, 6) if files.size() > 0 else "?"
	return _versione


static func _raccogli(dir: String, out: PackedStringArray) -> void:
	var d := DirAccess.open(dir)
	if d == null:
		return
	for f in d.get_files():
		if f.ends_with(".gd") or f.ends_with(".gdc"):
			out.append(dir + "/" + f)
	for s in d.get_directories():
		_raccogli(dir + "/" + s, out)
