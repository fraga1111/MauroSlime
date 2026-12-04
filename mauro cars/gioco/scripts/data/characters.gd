extends RefCounted
## PERSONAGGI GIOCABILI. Ogni voce di LIST = una scheda nel menu (l'ordine è quello del menu).
## Per aggiungere un personaggio: copia un blocco { ... }, cambia i valori. Nient'altro da toccare.
## Tutti i personaggi sono UGUALI come abilità (vita, velocità, salto in config.gd)
## e possono usare tutte le armi (data/weapons.gd): l'arma si sceglie nel menu dopo il personaggio
## (la seconda arriva dal forziere di fine ondata). Cambia solo l'aspetto.
## I nemici delle ondate sono questi stessi omini, ma mai quelli usati dai giocatori.
##
## Testi:     name (nome nella scheda del menu)
## Aspetto:   hat        copricapo: "helmet" | "bandana" | "hardhat"  (nuovi in actors/character_model.gd)
##            scale      grandezza dell'omino (1 = 1,8 m di gioco; solo aspetto)
##            skin, uniform (busto/braccia), uniform2 (gambe/zaino), vest (giubbotto),
##            hat_color, accent (colore del personaggio in menu e dettagli)
##            look       (al posto di hat/skin/uniform...) persona vera: chiave di data/looks.gd

const LIST := [
	{
		# scansione 3D della sola TESTA (persongg/Mauro/Mauro.glb); corpo MakeHuman, giacca nera e jeans
		# -> modelli/mauro.glb (tools/blender_scan.py --look=mauro). Alto 1,62 m: scale 0.9
		"name": "MAURO",
		"look": "mauro", "scale": 0.9,
		"accent": Color(0.35, 0.95, 0.4),
	},
	{
		# scansione 3D fatta col telefono (persongg/Antonino) -> modelli/antonino.glb (tools/blender_scan.py)
		"name": "ANTONINO",
		"look": "antonino", "scale": 1.0,
		"accent": Color(1.0, 0.3, 0.3),
	},
	{
		"name": "JESN",
		"hat": "hardhat", "scale": 1.12,
		"skin": Color(0.62, 0.44, 0.32),
		"uniform": Color(0.3, 0.33, 0.4), "uniform2": Color(0.22, 0.24, 0.3),
		"vest": Color(1.0, 0.5, 0.05), "hat_color": Color(1.0, 0.82, 0.1),
		"accent": Color(1.0, 0.65, 0.15),
	},
	{
		"name": "MATTEO",
		"look": "matteo", "scale": 1.06,
		"accent": Color(0.6, 0.85, 0.55),
	},
	{
		"name": "BROSKI",
		"look": "broski", "scale": 1.0,
		"accent": Color(0.45, 0.75, 1.0),
	},
	{
		# scansione 3D fatta col telefono (persongg/Maripa) -> modelli/maripa.glb (tools/blender_scan.py)
		"name": "MARIPA",
		"look": "maripa", "scale": 0.97,
		"accent": Color(1.0, 0.55, 0.75),
	},
	{
		# modello 3D completo (persongg/mikelino.glb) -> modelli/mikelino.glb (tools/blender_scan.py --look=mikelino)
		"name": "MICHELINO",
		"look": "mikelino", "scale": 1.0,
		"accent": Color(0.95, 0.75, 0.2),
	},
]
