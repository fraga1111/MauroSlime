extends Node3D
## REGIA DI MAURO CARS: menu -> caricamento di Bari (solo la prima volta) -> gara -> risultati -> di nuovo.
## Collega menu (scripts/ui/menu.gd), rete (scripts/gara/rete.gd), gara (scripts/gara/gara.gd), HUD,
## telecamera e rombo del motore. La città resta caricata tra una gara e l'altra (si riparte subito).
##
## Opzioni da riga di comando (Godot... --path gioco -- <opzioni>):
##   --gara           salta il menu e parte subito (con le impostazioni salvate)
##   --giri=N --bot=N --difficolta=FACILE|MEDIA|DIFFICILE --macchina=<id> --camera=drone
##   --prova=SECONDI  PROVA AUTOMATICA (anche con --headless): la tua macchina la guida il computer, dopo tanti
##                    secondi stampa la classifica e i controlli (giri, bloccati, fuori pista) ed esce
##   --ospita / --unisciti=IP   multiplayer senza passare dal menu
##   --foto=5,30,60   (con --prova) a quei secondi due screenshot, telecamera ESTERNA e DRONE, in --fotodir=CARTELLA
##                    (di solito tools/shots). In prova le opzioni (giri, bot...) NON si salvano.
##   --foto_m=600,850 (con --prova) foto quando la TUA macchina passa quei metri di gara (punti precisi della pista)
##   --menu=garage|principale|offline|online|ip|stanza|opzioni|record  --shot=FILE.png  [--invito_finto]
##                    foto di una schermata del menu ed esce (--invito_finto = un amico finto ha creato una partita).
##                    Con --shot le opzioni (--macchina...) NON si salvano.
##   --viste=x,y,alto,bussola,inclinazione;...  (con --prova) telecamera FERMA in quei punti della mappa (metri: x est,
##                    y nord; alto = metri sopra il suolo; bussola 0 = nord, 90 = est; inclinazione in gradi, negativa
##                    = in giù): una foto per punto in --fotodir (vista_01.png...), poi esce. Per guardare la mappa.

const Config := preload("res://scripts/config.gd")
const InputSetup := preload("res://scripts/input_setup.gd")
const Salva := preload("res://scripts/gara/salvataggi.gd")
const Rete := preload("res://scripts/gara/rete.gd")
const Gara := preload("res://scripts/gara/gara.gd")
const Pista := preload("res://scripts/pista/pista.gd")
const Mappa := preload("res://scripts/pista/mappa.gd")
const Strada := preload("res://scripts/pista/strada.gd")
const Atmosfera := preload("res://scripts/pista/atmosfera.gd")
const Materiali := preload("res://scripts/pista/materiali.gd")
const Luci := preload("res://scripts/pista/luci.gd")
const Pioggia := preload("res://scripts/pista/pioggia.gd")
const Vissuto := preload("res://scripts/pista/vissuto.gd")
const Lente := preload("res://scripts/ui/lente.gd")
const Qualita := preload("res://scripts/qualita.gd")
const Menu := preload("res://scripts/ui/menu.gd")
const Hud := preload("res://scripts/ui/hud.gd")
const CameraGara := preload("res://scripts/camera_gara.gd")
const AudioMotore := preload("res://scripts/audio_motore.gd")
const AudioEffetti := preload("res://scripts/audio_effetti.gd")
const Effetti := preload("res://scripts/auto/effetti.gd")
const Auto := preload("res://scripts/auto/auto.gd")
const Bot := preload("res://scripts/auto/bot.gd")
const Macchine := preload("res://scripts/dati/macchine.gd")

var rete: Node
var mondo: Node3D
var env: WorldEnvironment
var pista: Node3D = null
var gara: Node = null
var camera: Camera3D = null
var hud: Control = null
var motore: AudioStreamPlayer = null
var suoni: AudioStreamPlayer = null      # stridio, botte, bip del semaforo
var effetti: Node3D = null              # segni delle gomme, fumo, scintille
var menu: Control = null
var luci: Node3D = null                 # lampioni e finestre
var lente: Control = null               # effetti dell'obiettivo
var _sonde: Node3D = null               # riflessi della strada sulle macchine
var _obiettivo: CanvasLayer
var pioggia: Node3D = null
var _ui: CanvasLayer
var _caricamento: Label
var _cfg := {}
var _online := false
var _args := {}
var _pausa := false
var _salvata := false
var _prova := -1.0
var _prova_t := 0.0
var _foto: Array = []             # secondi della prova in cui fare gli screenshot
var _foto_k := 0
var _foto_dir := "user://foto"
var _foto_ora := false
var _foto_m: Array = []           # metri di gara della mia macchina in cui fare gli screenshot
var _foto_mk := 0
var _shot_frame := -1             # --shot: fotogramma della foto del menu
var _viste_fatte := false
var _qualita_t := 0.0
var _fps_n := 0                    # prova: fotogrammi e secondi, per gli FPS medi
var _fps_t := 0.0
var _fps_tutti := PackedFloat32Array()
var _gara_n := 0                   # gara vera: fotogrammi e secondi (_segna_fluidita)
var _gara_t := 0.0
var _lento := 0                    # controlli di fila sotto FPS_ALLEGGERISCI


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	InputSetup.setup()
	for a in OS.get_cmdline_user_args():
		var kv := a.trim_prefix("--").split("=", true, 1)
		_args[kv[0]] = kv[1] if kv.size() > 1 else ""
	DisplayServer.window_set_title("Mauro Cars")
	if _args.has("prova") or _args.has("shot"):
		Salva.di_prova = true
	_grafica_automatica()
	if _scheda_giusta():
		return
	Atmosfera.prepara()
	Qualita.vp = get_viewport()
	if _args.has("prova"):
		Salva.di_prova = true
		for s in String(_args.get("foto", "")).split(",", false):
			_foto.append(float(s))
		_foto_dir = String(_args.get("fotodir", _foto_dir))
		for s in String(_args.get("foto_m", "")).split(",", false):
			_foto_m.append(float(s))
	if _args.has("shot"):
		Salva.di_prova = true
	if bool(Salva.imp("schermo_intero")) and not _args.has("prova"):
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)
	for k in ["giri", "bot"]:
		if _args.has(k):
			Salva.metti(k, int(_args[k]))
	if _args.has("difficolta"):
		Salva.metti("difficolta", String(_args["difficolta"]).to_upper())
	if _args.has("grafica"):
		Salva.metti("grafica", String(_args["grafica"]).to_upper())
	if _args.has("tempo"):
		Salva.metti("tempo", String(_args["tempo"]).to_upper().replace("SOLE", "GIORNO"))
	if _args.has("camera"):
		Salva.metti("camera", 1 if _args["camera"] == "drone" else 0)
	if _args.has("macchina"):
		Salva.metti("macchina", String(_args["macchina"]))
	# la macchina salvata non c'è più (le versioni vecchie sono state tolte): si riparte dalla prima
	var mia := String(Salva.imp("macchina"))
	if String(Macchine.dati(mia)["id"]) != mia:
		Salva.metti("macchina", String(Macchine.LIST[0]["id"]))

	env = WorldEnvironment.new()
	env.environment = Environment.new()
	add_child(env)
	mondo = Node3D.new()
	mondo.name = "Mondo"
	mondo.process_mode = Node.PROCESS_MODE_PAUSABLE
	add_child(mondo)
	rete = Rete.new()
	rete.name = "Rete"
	add_child(rete)
	rete.connect("errore", func(t: String): _avvisa(t))
	rete.connect("chiusa", _rete_chiusa)
	rete.connect("collegato", func(): _apri_menu("stanza"))
	rete.connect("partenza", func(cfg: Dictionary): _avvia(cfg, true))
	rete.connect("via", _via_rete)
	rete.connect("torna_stanza", _torna_stanza)
	rete.set("io", rete.get("io").merged(Menu.info_io(), true))
	_obiettivo = CanvasLayer.new()
	_obiettivo.layer = 0
	add_child(_obiettivo)
	_ui = CanvasLayer.new()
	add_child(_ui)

	if _args.has("prova"):
		_prova = float(_args["prova"]) if _args["prova"] != "" else 120.0
		_avvia(_cfg_offline(), false)
	elif _args.has("gara"):
		_avvia(_cfg_offline(), false)
	elif _args.has("ospita"):
		_apri_menu()
		_ospita()
	elif _args.has("unisciti"):
		_apri_menu()
		_unisciti(String(_args["unisciti"]))
	else:
		_apri_menu(String(_args.get("menu", "")))
		if _args.has("invito_finto"):
			(menu.get("_trovate") as Dictionary)["192.168.1.50"] = ["BROKSVAGEN", 1, false, Rete.versione(), 1.0e9]
	if _args.has("shot"):
		_shot_frame = Engine.get_process_frames() + 40


## La scheda video che Godot ha scelto è una di quelle lentissime?
func _scheda_lenta() -> bool:
	for l: String in Config.SCHEDE_LENTE:
		if RenderingServer.get_video_adapter_name().contains(l):
			return true
	return false


## Finché il giocatore non sceglie la GRAFICA nel menu la decide il gioco: MEDIO, o BASSO sulle schede lente e su quelle
## dove in gara non ce la faceva (_alleggerisci).
func _grafica_automatica() -> void:
	if DisplayServer.get_name() == "headless":
		return
	if Salva.imp("grafica_scelta") == null:                 # salvataggi di prima: BASSO o ALTO li aveva scelti il giocatore
		Salva.metti("grafica_scelta", String(Salva.imp("grafica")) != "MEDIO")
	if bool(Salva.imp("grafica_scelta")):
		return
	var decisa: Dictionary = Salva.imp("grafica_auto")
	Salva.metti("grafica", String(decisa.get(RenderingServer.get_video_adapter_name(), "BASSO" if _scheda_lenta() else "MEDIO")))


## Se Godot ha scelto una scheda lentissima e l'ultima gara vera andava a scatti, riparte sull'altra (--gpu-index 1), ma
## solo se non l'ha mai provata o se lì gli FPS erano di più. "?" si scrive prima di provarla: se non parte non si
## riprova. Ritorna true se il gioco si sta riavviando.
func _scheda_giusta() -> bool:
	if DisplayServer.get_name() == "headless" or _args.has("prova") or _args.has("shot"):
		return false
	if _args.has("scheda") or not _scheda_lenta():
		return _motore_giusto()
	var schede: Dictionary = (Salva.imp("schede") as Dictionary).duplicate()
	var qui := float(schede.get(RenderingServer.get_video_adapter_name(), 999.0))
	var altra := -1.0
	for n: String in schede:
		if n != RenderingServer.get_video_adapter_name():
			altra = maxf(altra, float(schede[n]))
	if qui >= Config.FPS_CAMBIA_SCHEDA or (altra >= 0.0 and altra <= qui):
		return _motore_giusto()
	schede["?"] = 0.1
	Salva.metti("schede", schede)
	_riavvia(["--gpu-index", "1"], ["--scheda"])
	return true


## In gara gli FPS sono pochi anche alla risoluzione minima: via subito gli effetti pesanti (preset BASSO), e la
## prossima volta su questa scheda si parte già così.
func _alleggerisci() -> void:
	Salva.metti("grafica", "BASSO")
	var decisa: Dictionary = (Salva.imp("grafica_auto") as Dictionary).duplicate()
	decisa[RenderingServer.get_video_adapter_name()] = "BASSO"
	Salva.metti("grafica_auto", decisa)
	Qualita.applica("BASSO")
	env.environment.glow_enabled = false
	luci.call("accendi", float(Atmosfera.ora["notte"]), 0, false)
	_metti_sonde(false)
	if lente and is_instance_valid(lente):
		lente.queue_free()
		lente = null
	print("fluidità: troppo lento, passo a BASSO")
	gara.emit_signal("messaggio", "GRAFICA PIÙ LEGGERA", 2.0)


## Fine gara: FPS medi veri (nel log e, per la scelta della scheda, nelle impostazioni).
func _segna_fluidita() -> void:
	if _gara_t > 15.0:
		var nome := RenderingServer.get_video_adapter_name()
		var fps := _gara_n / _gara_t
		print("fluidità: %.1f FPS medi in %d s, %s, %s, risoluzione 3D %.2f, finestra %s" % [fps, _gara_t, nome, Salva.imp("grafica"), get_viewport().scaling_3d_scale, get_window().size])
		var schede: Dictionary = (Salva.imp("schede") as Dictionary).duplicate()
		schede[nome] = snappedf(fps, 0.1)
		Salva.metti("schede", schede)
	_gara_t = 0.0
	_gara_n = 0
	_lento = 0


## Il preset ALTO vuole il renderer Forward+, gli altri no: se quello acceso è sbagliato il gioco si riavvia (una volta
## sola per avvio: "--motore"). Lo chiama anche il menu quando si esce dalle OPZIONI.
func _motore_giusto() -> bool:
	if _args.has("motore"):
		return false
	return cambia_motore()


func cambia_motore() -> bool:
	var vuole := Qualita.motore(String(_args.get("grafica", Salva.imp("grafica"))).to_upper())
	if DisplayServer.get_name() == "headless" or RenderingServer.get_current_rendering_method() == vuole:
		return false
	var motore_arg := ["--rendering-method", vuole]
	if _args.has("scheda"):                                # eravamo già passati sull'altra scheda
		motore_arg.append_array(["--gpu-index", "1"])
	_riavvia(motore_arg, ["--motore"])
	return true


func _riavvia(motore_arg: Array, gioco_arg: Array) -> void:
	var arg := PackedStringArray()
	if not FileAccess.file_exists("res://versione.json"):   # dalla cartella (Gioca Mauro Cars.bat): serve dire dov'è il gioco
		arg.append_array(["--path", ProjectSettings.globalize_path("res://")])
	arg.append_array(motore_arg)
	arg.append("--")
	arg.append_array(gioco_arg)
	for a in OS.get_cmdline_user_args():
		if not gioco_arg.has(a):
			arg.append(a)
	OS.set_restart_on_exit(true, arg)
	get_tree().quit()


func _via_rete() -> void:
	if gara:
		gara.call("avvia_semaforo")


func _torna_stanza() -> void:
	_chiudi_gara()
	_apri_menu("stanza")


# ---------------------------------------------------------------- menu

func _apri_menu(schermata := "") -> void:
	Atmosfera.asciutto()
	get_viewport().disable_3d = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	if menu == null:
		menu = Menu.new()
		menu.set("rete", rete)
		_ui.add_child(menu)
		menu.connect("avvia_offline", func(): _avvia(_cfg_offline(), false))
		menu.connect("ospita", _ospita)
		menu.connect("unisciti", _unisciti)
		menu.connect("fine_opzioni", cambia_motore)
		menu.connect("parti_rete", _parti_rete)
		menu.connect("lascia_stanza", func(): rete.call("esci"))
	menu.visible = true
	if schermata != "":
		menu.call("mostra", schermata)


func _avvisa(t: String) -> void:
	if menu:
		menu.call("avvisa", t)
	elif hud:
		hud.call("mostra", t, 4.0)


func _ospita() -> void:
	rete.call("cambia_io", Menu.info_io())
	var err: int = rete.call("ospita")
	if err != OK:
		_avvisa("Non riesco ad aprire la partita (la porta %d è già usata?)." % Config.PORTA)
		return
	# giri e avversari: quelli dell'ultima volta; difficoltà dei bot: quella delle OPZIONI
	rete.call("cambia_opzioni", {"giri": int(Salva.imp("giri")), "bot": clampi(int(Salva.imp("bot")), 0, Config.POSTI - 1),
			"difficolta": String(Salva.imp("difficolta"))})
	_apri_menu("stanza")


func _unisciti(ip: String) -> void:
	rete.call("cambia_io", Menu.info_io())
	if int(rete.call("unisciti", ip)) != OK:
		_avvisa("Indirizzo non valido: %s" % ip)
		return
	_avvisa("Mi collego a %s..." % ip)


func _rete_chiusa(testo: String) -> void:
	_chiudi_gara()
	_apri_menu("online")
	_avvisa(testo)


## Griglia da solo: tu in fondo (si parte dietro e si rimonta), i bot davanti.
func _cfg_offline() -> Dictionary:
	var io := _posto_umano(Menu.info_io(), 0)
	var nbot: int = Salva.imp("bot")
	if _prova > 0.0:
		nbot = maxi(nbot, 3)
	var posti := _bot(nbot, [int(Salva.imp("colore"))], String(Salva.imp("difficolta")))
	posti.append(io)
	return {"giri": int(Salva.imp("giri")), "posti": posti, "seme": randi() % 100000}


func _posto_umano(info: Dictionary, peer: int) -> Dictionary:
	return {"tipo": "umano", "peer": peer, "nome": String(info.get("nome", "")),
			"macchina": String(info.get("macchina", "agila")),
			"colore": Macchine.COLORI[int(info.get("colore", 0)) % Macchine.COLORI.size()]["c"]}


## n bot: ognuno un'auto diversa (finché ce ne sono) e un colore non ancora preso.
func _bot(n: int, colori_presi: Array, difficolta: String) -> Array:
	var out := []
	var colori := range(Macchine.COLORI.size()).filter(func(i): return not colori_presi.has(i))
	colori.shuffle()
	var macchine := Macchine.LIST.duplicate()
	macchine.shuffle()
	for k in n:
		var m: Dictionary = macchine[k % macchine.size()]
		var c: int = colori[k % colori.size()]
		out.append({"tipo": "bot", "peer": 0, "nome": m["nome"], "macchina": m["id"], "colore": Macchine.COLORI[c]["c"],
				"difficolta": difficolta})
	return out


func _parti_rete() -> void:
	var g: Dictionary = rete.get("giocatori")
	var o: Dictionary = rete.get("opzioni")
	var ids := g.keys()
	ids.sort()
	var posti := []
	var colori := []
	for id in ids:
		var info: Dictionary = g[id]
		posti.append(_posto_umano(info, int(id)))
		colori.append(int(info.get("colore", 0)))
	var nbot := mini(int(o["bot"]), Config.POSTI - posti.size())
	posti.append_array(_bot(nbot, colori, String(o["difficolta"])))
	rete.call("parti", {"giri": int(o["giri"]), "posti": posti, "seme": randi() % 100000})


# ---------------------------------------------------------------- gara

func _avvia(cfg: Dictionary, online: bool) -> void:
	_cfg = cfg
	_online = online
	_salvata = false
	_chiudi_gara()
	if menu:
		menu.visible = false
	_caricamento = Label.new()
	_caricamento.text = "CARICO BARI..." if pista == null else "IN GRIGLIA..."
	_caricamento.set_anchors_preset(Control.PRESET_CENTER)
	_caricamento.add_theme_font_size_override("font_size", 48)
	_ui.add_child(_caricamento)
	await get_tree().process_frame
	await get_tree().process_frame
	get_viewport().disable_3d = false
	if pista == null:
		var t0 := Time.get_ticks_msec()
		pista = Pista.new()
		pista.name = "Pista"
		mondo.add_child(pista)
		pista.call("leggi")
		Mappa.costruisci(mondo, pista.get("pos"))
		Qualita.sole = Atmosfera.crea(mondo, env.environment)
		await get_tree().physics_frame
		await get_tree().physics_frame
		pista.call("costruisci")
		Strada.difetti(pista)
		if Config.VISSUTO > 0.0:
			Vissuto.costruisci(pista)
		luci = Luci.new()
		luci.name = "Luci"
		mondo.add_child(luci)
		luci.call("costruisci", pista.get("pos"), pista.get("tang"))
		luci.call("banchi", pista.get("pos"), pista.get("tang"))
		Qualita.applica(String(Salva.imp("grafica")))
		if _args.has("strada_vecchia"):                    # confronti: l'asfalto di prima, senza difetti
			Strada.livello(false, 0.0)
			Materiali.livello(false)
		print("Bari caricata in %.1f s (pista %.0f m)" % [(Time.get_ticks_msec() - t0) / 1000.0, float(pista.get("lunghezza"))])

	Atmosfera.applica(String(Salva.imp("tempo")))
	var preset := Qualita.dati(String(Salva.imp("grafica"))).duplicate()
	for k in String(_args.get("senza", "")).split(",", false):        # misure: --senza=lente,sonde,vissuto,bagliore...
		if k == "bagliore":
			env.environment.glow_enabled = false
		elif k == "msaa":
			get_viewport().msaa_3d = Viewport.MSAA_2X
		elif k == "muri":
			Materiali.livello(false)
		elif k == "piumuri":
			Materiali.livello(true)
		elif k == "asfalto":
			Strada.livello(false, 70.0)
		elif k == "ombre":
			Qualita.sole.shadow_enabled = false
		elif k == "vissuto":
			Vissuto.livello(0.0)
		elif k == "lampade" or k == "gocce":
			preset[k] = 0
		else:
			preset[k] = false
	if not bool(preset["bagliore"]):
		env.environment.glow_enabled = false
	var notte := float(Atmosfera.ora["notte"])
	Materiali.notte(notte)
	luci.call("accendi", notte, int(preset["lampade"]), bool(preset["banchi"]) and float(Atmosfera.ora["banchi"]) > 0.0)
	_metti_sonde(bool(preset["sonde"]))
	gara = Gara.new()
	gara.name = "Gara"
	mondo.add_child(gara)
	gara.call("prepara", cfg, pista, rete, online)
	rete.set("gara", gara)
	gara.connect("arrivato", _arrivato)
	gara.connect("finita", _finita)
	var mia: Node = gara.get("mia")
	if _prova > 0.0 and mia:
		mia.set("bot", Bot.new("DIFFICILE", 5))
		mia.set("guida", Auto.Guida.BOT)

	camera = CameraGara.new()
	camera.name = "Telecamera"
	camera.set("modo", int(Salva.imp("camera")))
	mondo.add_child(camera)
	camera.current = true
	camera.call("segui", mia)
	effetti = Effetti.new()
	effetti.name = "Effetti"
	effetti.set("gara", gara)
	effetti.set("camera", camera)
	effetti.set("bagnato", float(Atmosfera.ora["bagnato"]))
	mondo.add_child(effetti)
	var gocce := int(float(preset["gocce"]) * float(Atmosfera.ora["pioggia"]))
	if gocce > 0:
		pioggia = Pioggia.new()
		pioggia.name = "Pioggia"
		pioggia.call("prepara", gocce)
		pioggia.set("macchina", mia)
		mondo.add_child(pioggia)
	if bool(preset["lente"]):
		lente = Lente.new()
		lente.set("macchina", mia)
		_obiettivo.add_child(lente)
		lente.call("pioggia", float(Atmosfera.ora["pioggia"]))
	if mia:
		(mia.get("modello") as Node3D).call("luce_vera", mia.get("dati"))
	if notte > 0.3:
		for a in (gara.get("auto") as Array):
			a.call("fari", true)
	hud = Hud.new()
	hud.set("online", online)
	hud.set("ospito", bool(rete.get("ospito")))
	_ui.add_child(hud)
	hud.call("setup", gara, pista, camera)
	# motore e suoni (in prova ci sono ma muti: si controlla solo che vadano)
	var vol := 0.0 if _prova > 0.0 else float(Salva.imp("volume"))
	motore = AudioMotore.new()
	motore.set("macchina", mia)
	motore.set("volume", vol)
	mondo.add_child(motore)
	suoni = AudioEffetti.new()
	suoni.set("macchina", mia)
	suoni.set("gara", gara)
	suoni.set("effetti", effetti)
	suoni.set("volume", vol)
	suoni.set("pioggia", float(Atmosfera.ora["pioggia"]))
	mondo.add_child(suoni)
	_caricamento.queue_free()
	_caricamento = null
	Input.mouse_mode = Input.MOUSE_MODE_HIDDEN
	if online:
		rete.call("pronto")
	else:
		gara.call("avvia_semaforo")


## Riflessi: ogni SONDE_OGNI metri di pista una "foto" della strada tutt'intorno (una volta sola, a inizio gara), che si
## riflette sulle macchine e nelle pozzanghere. Senza, le fiancate riflettono il cielo anche in mezzo ai palazzi.
func _metti_sonde(si: bool) -> void:
	if _sonde:
		_sonde.queue_free()
		_sonde = null
	if not si or DisplayServer.get_name() == "headless":
		return
	_sonde = Node3D.new()
	mondo.add_child(_sonde)
	var pos: PackedVector3Array = pista.get("pos")
	var salto := maxi(int(Config.SONDE_OGNI / 2.0), ceili(pos.size() / 60.0))
	for i in range(0, pos.size(), salto):
		var s := ReflectionProbe.new()
		s.size = Vector3(salto * 2.0 + 16.0, 24.0, salto * 2.0 + 16.0)
		s.blend_distance = 8.0
		s.max_distance = 75.0
		s.cull_mask = 1
		s.reflection_mask = 6                              # le macchine (2) e il suolo (4, materiali.gd): pozzanghere
		s.box_projection = true
		s.ambient_mode = ReflectionProbe.AMBIENT_DISABLED
		s.update_mode = ReflectionProbe.UPDATE_ONCE
		_sonde.add_child(s)
		s.global_position = pos[i] + Vector3.UP * 2.2


func _chiudi_gara() -> void:
	_segna_fluidita()
	get_tree().paused = false
	_pausa = false
	for n in [gara, camera, hud, motore, suoni, effetti, pioggia, lente]:
		if n and is_instance_valid(n):
			n.queue_free()
	gara = null
	camera = null
	hud = null
	motore = null
	suoni = null
	effetti = null
	pioggia = null
	lente = null
	rete.set("gara", null)


func _arrivato(posizione: int) -> void:
	_salva_risultato(posizione)


func _salva_risultato(posizione: int) -> void:
	if _salvata or gara == null or _prova > 0.0:
		return
	_salvata = true
	var mia: Node = gara.get("mia")
	var t: float = float(mia.get("tempo_arrivo")) if bool(mia.get("arrivata")) else -1.0
	var battuti := Salva.gara_finita(String(mia.get("nome")), int(gara.get("giri")), posizione,
			(gara.get("auto") as Array).size(), t, float(gara.get("giro_migliore")), _online)
	if hud:
		hud.set("record_battuti", battuti)
		var testo := "ARRIVATO %d°!" % posizione
		if posizione == 1 and (gara.get("auto") as Array).size() > 1:
			testo = "HAI VINTO!"
		hud.call("mostra", testo, 4.0)


func _finita() -> void:
	if gara == null:
		return
	var mia: Node = gara.get("mia")
	_salva_risultato(int(mia.get("posizione")))
	if hud:
		hud.set("risultati", true)


func _unhandled_input(event: InputEvent) -> void:
	if gara == null or not is_instance_valid(gara):
		return
	# un amico ha creato una partita online: E = lascia la gara offline ed entra nella sua
	if event.is_action_pressed("entra_partita") and not _online and menu:
		var inv: Dictionary = menu.call("invito")
		if not inv.is_empty():
			get_viewport().set_input_as_handled()
			_chiudi_gara()
			_apri_menu("online")
			_unisciti(String(inv["ip"]))
			return
	var finita := String(gara.get("stato")) == "fine"
	if event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		if finita:
			_esci_al_menu()
		elif _pausa:
			_togli_pausa()
		else:
			_metti_pausa()
		return
	if _pausa:
		if event.is_action_pressed("ui_accept"):
			if _online:
				_esci_al_menu()
			else:
				_avvia(_cfg_rimescolato(), false)
		return
	if finita and event.is_action_pressed("ui_accept"):
		if not _online:
			_avvia(_cfg_rimescolato(), false)
		elif bool(rete.get("ospito")):
			rete.call("di_nuovo_stanza")
		return
	if event.is_action_pressed("camera") and camera:
		camera.call("cambia")
		Salva.metti("camera", int(camera.get("modo")))
	elif event.is_action_pressed("rientra"):
		gara.call("rientra_mia")
	elif event.is_action_pressed("fari"):
		gara.get("mia").call("cambia_fari")
	elif event.is_action_pressed("classifica") and hud:
		hud.set("classifica_aperta", true)
	elif event.is_action_released("classifica") and hud:
		hud.set("classifica_aperta", false)


## Rigioca: stessa gara, nuovo semaforo (seme diverso).
func _cfg_rimescolato() -> Dictionary:
	var c := _cfg.duplicate(true)
	c["seme"] = randi() % 100000
	return c


func _metti_pausa() -> void:
	_pausa = true
	if hud:
		if _online:
			hud.set("pausa", "ESCI DALLA GARA?\nINVIO  esci      ESC  continua")
		else:
			hud.set("pausa", "PAUSA\nESC  continua      INVIO  ricomincia\nM  torna al menu")
	if not _online:
		get_tree().paused = true


func _togli_pausa() -> void:
	_pausa = false
	get_tree().paused = false
	if hud:
		hud.set("pausa", "")


func _input(event: InputEvent) -> void:
	if _pausa and not _online and event is InputEventKey and event.pressed and (event as InputEventKey).physical_keycode == KEY_M:
		_esci_al_menu()


func _esci_al_menu() -> void:
	_chiudi_gara()
	if _online:
		if bool(rete.get("in_gara")) or not bool(rete.get("online")):
			rete.call("esci")
			_apri_menu("online")
		else:
			_apri_menu("stanza")
	else:
		_apri_menu("offline")


## In una gara offline: se un amico sulla stessa rete crea una partita, la HUD lo dice (E per entrare).
## (Il menu resta acceso anche in gara, nascosto: è lui che ascolta i "fari" delle partite.)
func _invito_gara() -> void:
	if hud == null or not is_instance_valid(hud) or menu == null or _online or _prova > 0.0:
		return
	var inv: Dictionary = menu.call("invito")
	hud.set("invito", ("%s TI SFIDA ONLINE!   PREMI E PER ENTRARE" % String(inv["nome"])) if not inv.is_empty() else "")


# ---------------------------------------------------------------- fluidità

## Risoluzione 3D automatica: ogni 2 secondi di gara guarda gli FPS; se sono pochi abbassa un po' la risoluzione
## (l'immagine resta della grandezza della finestra, solo un po' più morbida), se avanzano la rialza.
func _process(delta: float) -> void:
	_invito_gara()
	if _shot_frame > 0 and Engine.get_process_frames() >= _shot_frame:
		_shot_frame = -1
		_foto_menu()
	if _prova > 0.0 and gara and _prova_t > 3.0:             # FPS medi della prova (dopo la partenza)
		_fps_n += 1
		_fps_t += delta
		_fps_tutti.append(delta)
	if _args.has("scala"):                                 # misure: risoluzione 3D ferma
		get_viewport().scaling_3d_scale = float(_args["scala"])
		return
	if not Config.QUALITA_AUTO or gara == null or _pausa or _foto_ora:
		return
	if String(gara.get("stato")) == "gara":
		_gara_n += 1
		_gara_t += delta
	_qualita_t += delta
	if _qualita_t < 2.0:
		return
	_qualita_t = 0.0
	var fps := Engine.get_frames_per_second()
	var vp := get_viewport()
	var s := vp.scaling_3d_scale
	var nuova := s
	if fps < float(Config.QUALITA_FPS[0]):
		nuova = maxf(s - 0.05, float(Qualita.scala[0]))
	elif fps > float(Config.QUALITA_FPS[1]):
		nuova = minf(s + 0.05, float(Qualita.scala[1]))
	_lento = _lento + 1 if fps < Config.FPS_ALLEGGERISCI and s <= float(Qualita.scala[0]) + 0.001 else 0
	if _lento >= 3 and String(Salva.imp("grafica")) != "BASSO" and not bool(Salva.imp("grafica_scelta")):
		_lento = 0
		_alleggerisci()
		return
	if absf(nuova - s) > 0.001:
		vp.scaling_3d_scale = nuova
		if _prova > 0.0:
			print("qualità: %d FPS -> risoluzione 3D %.2f" % [fps, nuova])


# ---------------------------------------------------------------- prova automatica

func _physics_process(delta: float) -> void:
	if _prova <= 0.0 or gara == null:
		return
	_prova_t += delta
	if _args.has("viste") and not _viste_fatte and _prova_t >= 0.5:
		_viste_fatte = true
		_foto_viste()
	if _foto_k < _foto.size() and _prova_t >= float(_foto[_foto_k]) and not _foto_ora:
		_foto_k += 1
		_scatta(_foto_k)
	var mia_auto: Node = gara.get("mia")
	if _foto_mk < _foto_m.size() and mia_auto and float(mia_auto.get("progresso")) >= float(_foto_m[_foto_mk]) \
			and not _foto_ora:
		_foto_mk += 1
		_foto_k += 1
		_scatta(_foto_k)
	if int(_prova_t * 60.0) % 600 == 0:
		_stampa_prova(false)
	if (_prova_t >= _prova or String(gara.get("stato")) == "fine") and not _foto_ora:
		_stampa_prova(true)
		get_tree().quit()


func _stampa_prova(fine: bool) -> void:
	if fine and _fps_t > 0.0:
		_fps_tutti.sort()
		var n := _fps_tutti.size()
		var lenti := 0
		for d in _fps_tutti:
			lenti += int(d > 0.05)
		print("scatti: 1%% peggiore %.0f FPS, fotogramma più lungo %.0f ms, fotogrammi sopra 50 ms: %d" % [1.0 / _fps_tutti[int(n * 0.99)], _fps_tutti[n - 1] * 1000.0, lenti])
		print("FPS medi %.1f (%s, %s)" % [_fps_n / _fps_t, RenderingServer.get_video_adapter_name(), String(Salva.imp("grafica"))])
	var lung: float = pista.get("lunghezza")
	var righe := []
	var problemi := 0
	for a in gara.get("classifica"):
		var g: Node = a
		var dist := float(g.get("progresso"))
		var p: Vector3 = g.global_position
		var i: int = g.get("idx")
		var fuori := Vector2(p.x, p.z).distance_to(Vector2(pista.get("pos")[i].x, pista.get("pos")[i].z))
		var largo := maxf(float(pista.get("sx")[i]), float(pista.get("dx")[i])) + 1.5
		if fuori > largo:
			problemi += 1
		righe.append("%d. %-10s giro %d  %6.0f m  %5.1f km/h  y %.1f  (x %.0f, y %.0f, punto %d)  scia %.1f  danni %2.0f%%  %s%s" % [
				int(g.get("posizione")), String(g.get("nome")), int(g.get("giro")), dist, float(g.get("v_avanti")) * 3.6,
				p.y, p.x, -p.z, i, float(g.get("scia")), float(g.get("danno")) * 100.0, String(g.get("dati")["id"]),
				"  FUORI PISTA!" if fuori > largo else ""])
	print("--- prova %.0f s (stato %s, pista %.0f m) ---  %d FPS, %d disegni, segni delle gomme %d" % [_prova_t,
			String(gara.get("stato")), lung, Engine.get_frames_per_second(),
			Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME), int(effetti.get("_segno_k")) if effetti else 0])
	for r in righe:
		print(r)
	if fine:
		var prima: Node = (gara.get("classifica") as Array)[0]
		var ok := problemi == 0 and float(prima.get("progresso")) > lung * 0.5
		print("PROVA OK" if ok else "PROVA CON PROBLEMI (fuori pista: %d, primo a %.0f m)" % [problemi, float(prima.get("progresso"))])


## --shot: foto della schermata del menu (finestra fuori dallo schermo), poi esce.
func _foto_menu() -> void:
	await RenderingServer.frame_post_draw
	var nome := String(_args["shot"])
	DirAccess.make_dir_recursive_absolute(nome.get_base_dir())
	get_viewport().get_texture().get_image().save_png(nome)
	print("foto del menu: ", nome)
	get_tree().quit()


## --viste: telecamera ferma in ogni punto (x, y, metri sopra il suolo, bussola, inclinazione), una foto ciascuno.
func _foto_viste() -> void:
	_foto_ora = true
	DirAccess.make_dir_recursive_absolute(_foto_dir)
	var spazio := get_viewport().get_world_3d().direct_space_state
	var pose := []
	var viste := String(_args["viste"])
	if viste == "vallisa":
		viste = "-399.32,375.26,1.82,180,12.37,68" # map/5.png, formato 1295 × 768
	elif viste == "ferrarese":
		viste = "-348.32,430.90,1.95,266.28,-1.55,54.5" # map/2.png, formato 1553 × 645
	for v in viste.split(";", false):
		var n := v.split(",")
		var x := float(n[0])
		var y := float(n[1])
		var q := PhysicsRayQueryParameters3D.create(Vector3(x, 300.0, -y), Vector3(x, -100.0, -y), Config.LAYER_SUOLO)
		var colpo := spazio.intersect_ray(q)
		var suolo := float((colpo["position"] as Vector3).y) if colpo else 0.0
		pose.append([Vector3(x, suolo + float(n[2]), -y), float(n[3]) if n.size() > 3 else 0.0,
				float(n[4]) if n.size() > 4 else -10.0, float(n[5]) if n.size() > 5 else 80.0])
	var cam := Camera3D.new()
	cam.fov = 80.0
	cam.far = 3000.0
	mondo.add_child(cam)
	cam.current = true
	if hud:
		hud.visible = false
	for k in pose.size():
		var po: Array = pose[k]
		cam.fov = float(po[3])
		cam.global_position = po[0]
		cam.rotation = Vector3(deg_to_rad(float(po[2])), -deg_to_rad(float(po[1])), 0.0)
		for j in 6:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var nome := "%s/vista_%02d.png" % [_foto_dir, k + 1]
		get_viewport().get_texture().get_image().save_png(nome)
		print("vista: %s (%.1f, %.1f, quota %.1f)" % [nome, float((po[0] as Vector3).x), -float((po[0] as Vector3).z),
				float((po[0] as Vector3).y)])
	get_tree().quit()


## Due screenshot (telecamera ESTERNA e DRONE) della prova in corso, in _foto_dir.
func _scatta(k: int) -> void:
	if DisplayServer.get_name() == "headless" or camera == null:
		return
	_foto_ora = true
	DirAccess.make_dir_recursive_absolute(_foto_dir)
	var modo_prima: int = camera.get("modo")
	for modo in [0, 1]:
		camera.set("modo", modo)
		camera.call("segui", gara.get("mia"))
		for j in 4:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var img := get_viewport().get_texture().get_image()
		var nome := "%s/foto_%02d_%s.png" % [_foto_dir, k, "esterna" if modo == 0 else "drone"]
		img.save_png(nome)
		var m: Node = gara.get("mia")
		print("foto: %s (%.0f s, %.0f m, punto %d)" % [nome, _prova_t, float(m.get("progresso")), int(m.get("idx"))])
	camera.set("modo", modo_prima)
	camera.call("segui", gara.get("mia"))
	_foto_ora = false

func _exit_tree() -> void:
	Materiali.libera()
	Strada.libera()
	Vissuto.libera()
	Atmosfera.libera()
	Qualita.libera()
