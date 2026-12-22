extends RefCounted
## STILE DEL MENU: caratteri, colori e la scritta al neon. Lo usano menu.gd e pulsante.gd.
## Il colore di accento non è fisso: è quello della macchina scelta ("neon" in scripts/dati/macchine.gd).

const FONDO := Color(0.02, 0.021, 0.028)
const SPENTO := Color(1, 1, 1, 0.42)          # voci non scelte
const GRIGIO := Color(1, 1, 1, 0.46)          # titoletti piccoli (offline, online...)
const AMICO := Color(1.0, 0.18, 0.72)         # un amico in rete: stesso rosa nel menu, sulla minimappa e sulla freccia in gara

static var _grande: Font
static var _voce: Font
static var _piccolo: Font


## Nome dell'auto: stretto, grasso, inclinato e largo tra le lettere.
static func grande() -> Font:
	if _grande == null:
		_grande = _variante(700, 0.2, 7)
	return _grande


## Voci e numeri del menu.
static func voce() -> Font:
	if _voce == null:
		_voce = _variante(700, 0.0, 2)
	return _voce


## Titoletti e note.
static func piccolo() -> Font:
	if _piccolo == null:
		_piccolo = _variante(400, 0.0, 2)
	return _piccolo


static func _variante(peso: int, inclina: float, spazio: int) -> Font:
	var f := SystemFont.new()
	f.font_names = PackedStringArray(["Bahnschrift", "Impact", "Arial"])
	f.font_weight = peso
	f.font_stretch = 75
	var v := FontVariation.new()
	v.base_font = f
	v.variation_transform = Transform2D(Vector2(1, inclina), Vector2(0, 1), Vector2.ZERO)
	v.spacing_glyph = spazio
	return v


static func larghezza(f: Font, testo: String, dim: int) -> float:
	return f.get_string_size(testo, HORIZONTAL_ALIGNMENT_LEFT, -1, dim).x


## Scritta centrata in c.x con la base in c.y; "luce" (0..1) = quanto è acceso l'alone al neon.
static func scritta(ci: CanvasItem, f: Font, testo: String, c: Vector2, dim: int, col: Color, neon := Color.WHITE, luce := 0.0) -> void:
	var p := Vector2(c.x - larghezza(f, testo, dim) / 2.0, c.y)
	if luce > 0.01:
		for k in [[0.34, 0.05], [0.2, 0.08], [0.09, 0.2]]:
			ci.draw_string_outline(f, p, testo, HORIZONTAL_ALIGNMENT_LEFT, -1, dim, int(dim * float(k[0])), Color(neon, float(k[1]) * luce))
	ci.draw_string(f, p, testo, HORIZONTAL_ALIGNMENT_LEFT, -1, dim, col)
