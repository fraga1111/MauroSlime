extends RefCounted
## TASTI DI MAURO CARS (tasti fisici: WASD va con qualsiasi tastiera) e JOYPAD.
## Per cambiare un comando basta cambiare il tasto qui.

const TASTI := {
	"gas": [KEY_W, KEY_UP],
	"freno": [KEY_S, KEY_DOWN],               # freno; da fermo, retromarcia
	"sinistra": [KEY_A, KEY_LEFT],
	"destra": [KEY_D, KEY_RIGHT],
	"freno_mano": [KEY_SPACE],                # derapata
	"nitro": [KEY_SHIFT],
	"camera": [KEY_C],                        # ESTERNA <-> DRONE
	"rientra": [KEY_R],                       # torna in pista (sulla linea, fermo)
	"classifica": [KEY_TAB],
	"fari": [KEY_L],
	"guarda_dietro": [KEY_Q],
	"entra_partita": [KEY_E],                 # un amico ha creato una partita online: entra (scritta lampeggiante)
}

## Joypad: pulsanti e assi (grilletti e levetta sinistra)
const PULSANTI := {
	"freno_mano": [JOY_BUTTON_A],
	"nitro": [JOY_BUTTON_X],
	"camera": [JOY_BUTTON_Y],
	"rientra": [JOY_BUTTON_BACK],
	"classifica": [JOY_BUTTON_RIGHT_SHOULDER],
	"guarda_dietro": [JOY_BUTTON_LEFT_SHOULDER],
}
const ASSI := {
	"gas": [JOY_AXIS_TRIGGER_RIGHT, 1.0],
	"freno": [JOY_AXIS_TRIGGER_LEFT, 1.0],
	"sinistra": [JOY_AXIS_LEFT_X, -1.0],
	"destra": [JOY_AXIS_LEFT_X, 1.0],
}


static func setup() -> void:
	for azione in TASTI:
		if InputMap.has_action(azione):
			continue
		InputMap.add_action(azione, 0.15)
		for k in TASTI[azione]:
			var e := InputEventKey.new()
			e.physical_keycode = k
			InputMap.action_add_event(azione, e)
	for azione in PULSANTI:
		for b in PULSANTI[azione]:
			var e := InputEventJoypadButton.new()
			e.button_index = b
			InputMap.action_add_event(azione, e)
	for azione in ASSI:
		var a: Array = ASSI[azione]
		var e := InputEventJoypadMotion.new()
		e.axis = a[0]
		e.axis_value = a[1]
		InputMap.action_add_event(azione, e)
	# START del joypad = ESC (pausa e menu)
	var start := InputEventJoypadButton.new()
	start.button_index = JOY_BUTTON_START
	InputMap.action_add_event("ui_cancel", start)
