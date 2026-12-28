extends AudioStreamPlayer
## SUONI DELLA GARA fatti col codice, come il rombo del motore (audio_motore.gd), niente file audio:
## - STRIDIO delle gomme quando la tua macchina derapa (quanto, lo dice effetti.gd: stridio_mio);
## - BOTTA quando sbatti (transenne, altre macchine): più forte l'urto, più forte il colpo;
## - PIOGGIA: fruscio continuo quando piove, più forte in velocità;
## - BIP del semaforo: uno per ogni luce rossa, uno lungo e acuto al VIA.
## Volume nelle OPZIONI del menu (lo stesso del motore). Lo crea main.gd (_avvia).

const FREQ := 22050.0

var macchina: Node = null         # la tua macchina (scripts/auto/auto.gd)
var gara: Node = null             # scripts/gara/gara.gd (semaforo)
var effetti: Node = null          # scripts/auto/effetti.gd
var volume := 0.7
var pioggia := 0.0                # 0..1 (atmosfera)

var _gen: AudioStreamGeneratorPlayback
var _stridio := 0.0
var _fase_s := 0.0
var _rumore := 0.0
var _acqua := 0.0
var _acqua2 := 0.0
var _botta := 0.0                 # inviluppo del colpo: 1 -> 0
var _botta_forza := 0.0
var _fase_b := 0.0
var _bip_t := 0.0                 # secondi di bip che restano
var _bip_f := 0.0
var _fase_bip := 0.0
var _urto_prima := 0.0
var _luci_prima := 0
var _stato_prima := ""


func _ready() -> void:
	var s := AudioStreamGenerator.new()
	s.mix_rate = FREQ
	s.buffer_length = 0.1
	stream = s
	volume_db = -6.0
	play()
	_gen = get_stream_playback() as AudioStreamGeneratorPlayback


func _process(delta: float) -> void:
	if _gen == null:
		return
	if gara and is_instance_valid(gara):
		var luci := int(gara.get("luci"))
		var st := String(gara.get("stato"))
		if st == "semaforo" and luci > _luci_prima:
			_bip(660.0, 0.22)
		if st == "gara" and _stato_prima == "semaforo":
			_bip(1320.0, 0.75)
		_luci_prima = luci
		_stato_prima = st
	var voluto := 0.0
	if effetti and is_instance_valid(effetti):
		voluto = float(effetti.get("stridio_mio"))
	_stridio = lerpf(_stridio, voluto, clampf(delta * 10.0, 0.0, 1.0))
	if macchina and is_instance_valid(macchina):
		var u := float(macchina.get("urto"))
		if u > _urto_prima + 2.0 and u > 3.0:
			_botta = 1.0
			_botta_forza = clampf(u / 15.0, 0.3, 1.0)
		_urto_prima = u

	var scroscio := 0.0
	if pioggia > 0.0:
		var v := absf(float(macchina.get("v_avanti"))) if macchina and is_instance_valid(macchina) else 0.0
		scroscio = pioggia * (0.10 + 0.16 * clampf(v / 40.0, 0.0, 1.0))
	var dt := 1.0 / FREQ
	var n := _gen.get_frames_available()
	for i in n:
		var s := 0.0
		if _stridio > 0.01:                         # fischio che trema (gomma che slitta)
			_rumore = lerpf(_rumore, randf_range(-1.0, 1.0), 0.5)
			_fase_s = fmod(_fase_s + (1050.0 + 140.0 * _rumore) * dt, 1.0)
			s += sin(_fase_s * TAU) * (0.5 + 0.5 * absf(_rumore)) * _stridio * 0.3
		if scroscio > 0.0:                          # rumore bianco addolcito
			_acqua = lerpf(_acqua, randf_range(-1.0, 1.0), 0.55)
			_acqua2 = lerpf(_acqua2, _acqua, 0.08)
			s += (_acqua - _acqua2) * scroscio
		if _botta > 0.001:                          # tonfo basso più un po' di rumore, che si spegne
			_fase_b = fmod(_fase_b + (55.0 + 60.0 * _botta) * dt, 1.0)
			s += (sin(_fase_b * TAU) * 0.8 + randf_range(-1.0, 1.0) * 0.5 * _botta) * _botta * _botta_forza * 0.9
			_botta = maxf(_botta - dt / 0.35, 0.0)
		if _bip_t > 0.0:                            # onda quadra, con la fine morbida
			_fase_bip = fmod(_fase_bip + _bip_f * dt, 1.0)
			s += (0.22 if _fase_bip < 0.5 else -0.22) * minf(_bip_t * 30.0, 1.0)
			_bip_t -= dt
		s = clampf(s * volume, -1.0, 1.0)
		_gen.push_frame(Vector2(s, s))


func _bip(f: float, durata: float) -> void:
	_bip_f = f
	_bip_t = durata
