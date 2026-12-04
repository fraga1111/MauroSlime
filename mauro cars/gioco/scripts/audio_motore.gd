extends AudioStreamPlayer
## ROMBO DEL MOTORE della tua macchina, fatto col codice (niente file audio): un'onda a dente di sega più un
## po' di rumore, più acuta quando i giri salgono. Le marce cambiano da sole (MARCE: velocità di ogni cambio).
## Volume nelle OPZIONI del menu (0 = muto).

const MARCE := [0.0, 11.0, 20.0, 29.0, 38.0, 70.0]   # m/s dove cambia marcia
const FREQ := 22050.0

var macchina: Node = null
var volume := 0.7
var _fase := 0.0
var _fase2 := 0.0
var _giri := 0.2
var _rumore := 0.0
var _gen: AudioStreamGeneratorPlayback


func _ready() -> void:
	var s := AudioStreamGenerator.new()
	s.mix_rate = FREQ
	s.buffer_length = 0.1
	stream = s
	volume_db = -8.0
	play()
	_gen = get_stream_playback() as AudioStreamGeneratorPlayback


func _process(delta: float) -> void:
	if _gen == null:
		return
	var v := 0.0
	var gas := 0.0
	var nitro := false
	if macchina and is_instance_valid(macchina):
		v = absf(float(macchina.get("v_avanti")))
		gas = float(macchina.get("in_gas"))
		nitro = bool(macchina.get("nitro_on"))
	# giri del motore dentro la marcia (0 = minimo, 1 = limitatore)
	var voluti := 0.15 + gas * 0.25
	for m in range(1, MARCE.size()):
		if v < float(MARCE[m]):
			var a := float(MARCE[m - 1])
			voluti = maxf(voluti, 0.25 + 0.75 * (v - a) / (float(MARCE[m]) - a))
			break
	_giri = lerpf(_giri, voluti, clampf(delta * 8.0, 0.0, 1.0))
	var f := 38.0 + 120.0 * _giri + (14.0 if nitro else 0.0)
	var vol := (0.18 + 0.22 * gas + 0.1 * _giri) * volume
	var n := _gen.get_frames_available()
	for i in n:
		_fase = fmod(_fase + f / FREQ, 1.0)
		_fase2 = fmod(_fase2 + f * 0.5 / FREQ, 1.0)
		_rumore = lerpf(_rumore, randf_range(-1.0, 1.0), 0.25)
		var s := (_fase * 2.0 - 1.0) * 0.55 + (absf(_fase2 * 2.0 - 1.0) * 2.0 - 1.0) * 0.35 + _rumore * (0.1 + gas * 0.15)
		s *= vol
		_gen.push_frame(Vector2(s, s))
