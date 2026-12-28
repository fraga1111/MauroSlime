extends RefCounted
## PRESET GRAFICI (menu OPZIONI -> GRAFICA, o --grafica=basso|medio|alto): numeri in Config.GRAFICA.
## La guida e il multiplayer non cambiano: ognuno può avere il suo.

const Config := preload("res://scripts/config.gd")
const Materiali := preload("res://scripts/pista/materiali.gd")
const Vissuto := preload("res://scripts/pista/vissuto.gd")
const Strada := preload("res://scripts/pista/strada.gd")

static var vp: Viewport = null                 # li mette main.gd
static var sole: DirectionalLight3D = null
static var scala: Array = [0.62, 0.85]         # risoluzione 3D minima e massima (main.gd la regola sugli FPS)


static func dati(nome: String) -> Dictionary:
	return Config.GRAFICA.get(nome, Config.GRAFICA["MEDIO"])


## ALTO vuole il renderer Forward+.
static func motore(nome: String) -> String:
	return "forward_plus" if nome == "ALTO" else "mobile"


static func applica(nome: String) -> void:
	var g := dati(nome)
	var piu := RenderingServer.get_current_rendering_method() == "forward_plus"
	scala = g["scala"]
	if is_instance_valid(vp):
		vp.msaa_3d = (0 if piu else int(g["msaa"])) as Viewport.MSAA          # col TAA i bordi li fa lui
		vp.use_taa = piu
		vp.scaling_3d_scale = float(scala[1])
	RenderingServer.directional_shadow_atlas_set_size(int(g["ombre_px"]), true)
	if is_instance_valid(sole):
		sole.directional_shadow_mode = int(g["fasce"]) as DirectionalLight3D.ShadowMode
		sole.directional_shadow_max_distance = float(g["ombre"])
	Vissuto.livello(float(g["vissuto"]))
	Materiali.livello(bool(g["muri"]))
	Strada.livello(bool(g["asfalto"]), float(g["difetti"]))

## Alla chiusura del gioco (main.gd _exit_tree): quello che resta nelle variabili statiche va lasciato PRIMA che si spenga
## il motore grafico, se no ogni tanto il gioco va in errore mentre si chiude.
static func libera() -> void:
	vp = null
	sole = null
