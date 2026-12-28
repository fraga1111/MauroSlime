extends Camera3D
## TELECAMERA DELLA GARA. Due modi (tasto C):
##   ESTERNA  dietro la macchina, poco sopra: la segue con un po' di ritardo; a tutta velocità la visuale si allarga
##   DRONE    alta sopra la macchina (come un drone che la insegue): si vede la strada che arriva
## Q tenuto = guarda dietro. Non entra nei palazzi (raggio contro le facciate vicine: config LAYER_PALAZZI).
## Numeri in config.gd, sezione "telecamere".

const Config := preload("res://scripts/config.gd")

enum Modo { ESTERNA, DRONE }

var bersaglio: Node3D = null      # la macchina da seguire (scripts/auto/auto.gd)
var modo: int = Modo.ESTERNA
var _yaw := 0.0
var _pos := Vector3.ZERO
var _guarda := Vector3.ZERO
var _trema := 0.0
var _urto_prima := 0.0
var _t := 0.0
var _pronta := false


static func nome_modo(m: int) -> String:
	return "DRONE" if m == Modo.DRONE else "ESTERNA"


func cambia() -> void:
	modo = Modo.DRONE if modo == Modo.ESTERNA else Modo.ESTERNA


func segui(b: Node3D) -> void:
	bersaglio = b
	_pronta = false


func _physics_process(delta: float) -> void:
	if bersaglio == null or not is_instance_valid(bersaglio):
		return
	var yaw_auto: float = bersaglio.get("yaw")
	var v: float = bersaglio.get("v_avanti")
	# in derapata la telecamera guarda un po' dove VA la macchina, non solo dove punta il muso
	var vv: Variant = bersaglio.get("vel")
	if modo == Modo.ESTERNA and vv is Vector3:
		var vel3: Vector3 = vv
		if vel3.length() > 6.0:
			var va := atan2(-vel3.x, -vel3.z)
			if absf(angle_difference(yaw_auto, va)) < 1.4:          # (non in retromarcia)
				yaw_auto = lerp_angle(yaw_auto, va, Config.CAM_SEGUE_STRADA)
	if Input.is_action_pressed("guarda_dietro"):
		yaw_auto += PI
	var bp := bersaglio.global_position
	if not _pronta:
		_yaw = yaw_auto
	var rapid := 4.0 if modo == Modo.ESTERNA else 2.2
	_yaw = lerp_angle(_yaw, yaw_auto, clampf(delta * rapid, 0.0, 1.0))
	var dietro := Vector3(sin(_yaw), 0.0, cos(_yaw))         # il muso guarda verso -dietro
	var vel_k := clampf(absf(v) / 44.0, 0.0, 1.2)
	var voluta: Vector3
	var guarda: Vector3
	if modo == Modo.ESTERNA:
		var dist := Config.CAM_DIETRO + vel_k * 1.2
		voluta = bp + dietro * dist + Vector3.UP * Config.CAM_ALTA
		guarda = bp - dietro * 4.0 + Vector3.UP * 1.1
		# non dentro i muri: se tra la macchina e la telecamera c'è una facciata, si avvicina
		var da := bp + Vector3.UP * 1.5
		var q := PhysicsRayQueryParameters3D.create(da, voluta, Config.LAYER_PALAZZI)
		var r := get_world_3d().direct_space_state.intersect_ray(q)
		if r:
			voluta = da.lerp(Vector3(r["position"]), 0.85)
		fov = lerpf(fov, lerpf(Config.CAM_FOV, Config.CAM_FOV_VELOCE, clampf(vel_k, 0.0, 1.0)), clampf(delta * 3.0, 0.0, 1.0))
	else:
		voluta = bp + dietro * Config.DRONE_DIETRO + Vector3.UP * Config.DRONE_ALTO
		guarda = bp - dietro * (10.0 + vel_k * 12.0)
		fov = lerpf(fov, Config.DRONE_FOV, clampf(delta * 3.0, 0.0, 1.0))
	if not _pronta:
		_pos = voluta
		_guarda = guarda
		_pronta = true
	var k := clampf(delta * (10.0 if modo == Modo.ESTERNA else 4.0), 0.0, 1.0)
	_pos = _pos.lerp(voluta, k)
	_guarda = _guarda.lerp(guarda, clampf(delta * 12.0, 0.0, 1.0))
	# botte: la telecamera trema un attimo. Solo per una botta nuova e forte (non mentre si striscia la
	# transenna o si sta attaccati a un'altra macchina), e con un'onda morbida, non a scatti a ogni fotogramma
	var u: float = bersaglio.get("urto")
	if u > _urto_prima + Config.CAM_TREMA_SOGLIA:
		_trema = maxf(_trema, minf((u - _urto_prima) / 15.0, 1.0))
	_urto_prima = u
	_trema = maxf(_trema - delta * 3.0, 0.0)
	_t += delta
	# la strada si sente: tremolio leggero che cresce con la velocità, e un colpetto sulle buche
	var strada := Vector3(sin(_t * 23.0 + 0.7) * 0.6, sin(_t * 31.0) + sin(_t * 53.0) * 0.5, 0.0) * Config.CAM_STRADA * vel_k * vel_k
	var molla: Variant = bersaglio.get("_molla")
	if molla is Vector3 and modo == Modo.ESTERNA:
		strada.y += (molla as Vector3).z * 0.5
	var scossa := strada + Vector3(sin(_t * 37.0), sin(_t * 29.0 + 1.3), sin(_t * 41.0 + 2.1)) * _trema * Config.CAM_TREMA
	global_position = _pos + scossa
	if global_position.distance_to(_guarda) > 0.1:
		look_at(_guarda, Vector3.UP)

