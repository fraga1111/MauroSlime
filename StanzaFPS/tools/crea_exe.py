"""MAURO OF DUTY IN UN FILE SOLO, per gli amici: build/MauroOfDuty.exe (gioco + zona Piccolo dentro).
Doppio clic e si gioca: niente Gioca.bat (che scaricato dal browser arrivava come .txt), niente Godot da scaricare.

Come funziona (come "mauro cars/tools/crea_exe.py", senza i "modelli d'esportazione" di Godot, che pesano 1 GB):
1. Godot impacchetta il gioco in un .pck (preset "Windows" di StanzaFPS/export_presets.cfg). Gli script restano
   testo (script_export_mode=0): la versione per la rete (versione() di game/rete.gd, impronta degli script) è la
   stessa di chi gioca dalla cartella con Gioca.bat, così si gioca insieme. include_filter = i dati letti con
   FileAccess (mappe/*/punti_gioco.json e atmosfera.json); fuori: tools/, archivi, e la mappa di Bari intera
   (mappe/largo_adua/largo_adua.glb, 160 MB, solo modo LIBERO: senza, il menu non la mostra);
2. il .pck si attacca in fondo a una copia di Godot (..\\Godot\\Godot_v4.7.2-stable_win64.exe): Godot, appena parte,
   trova il gioco attaccato a sé stesso e lo avvia.

Con --prova lo avvia SENZA FINESTRE (--headless) per due partite brevi (ondate nell'ufficio, deathmatch nella zona
Piccolo) e dice se ci sono errori. Con --carica lo mette su GitHub, nella Release "mauro-of-duty-gioco" (gratis,
file fino a 2 GB, non appesantisce il repo); se c'è già sostituisce il file: il link per gli amici resta lo stesso.

Uso (cartella StanzaFPS):  python tools/crea_exe.py [--prova] [--carica]
Dopo ogni modifica agli script va rifatto (sennò online gli amici risultano "versione diversa").
"""
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

GIOCO = Path(__file__).resolve().parent.parent          # cartella StanzaFPS (progetto Godot)
RADICE = GIOCO.parent
GODOT_DIR = RADICE / "Godot"
GODOT = GODOT_DIR / "Godot_v4.7.2-stable_win64.exe"
GODOT_CONSOLE = GODOT_DIR / "Godot_v4.7.2-stable_win64_console.exe"
BUILD = RADICE / "build"
EXE = BUILD / "MauroOfDuty.exe"
PCK = BUILD / "MauroOfDuty.pck"
# solo per --prova: il "lanciatore da console" di Godot cerca l'exe col suo nome senza ".console" e ne mostra i messaggi
EXE_CONSOLE = BUILD / "MauroOfDuty.console.exe"

REPO = "fraga1111/MauroSlime"
TAG = "mauro-of-duty-gioco"
TITOLO = "Mauro of Duty: scarica e gioca"
NOTE = """## Come si gioca (Windows)

1. Qui sotto, in **Assets**, clicca **MauroOfDuty.exe** e aspetta che finisca di scaricare (circa %d MB).
   Se il browser chiede se tenerlo, scegli **Mantieni** / **Conserva**.
2. Fai **doppio clic** sul file scaricato. Fine: niente da installare.
3. Se compare **"Windows ha protetto il PC"**: clicca **Ulteriori informazioni** e poi **Esegui comunque**
   (succede con tutti i giochi fatti in casa: il file non ha la "firma" a pagamento di Microsoft).
4. La prima volta Windows chiede se il gioco può usare la rete (può comparire il nome **Godot Engine**):
   rispondi **Consenti** (reti private). Serve per giocare insieme.

**Online con gli amici**: dovete essere sulla stessa rete (stesso Wi-Fi di casa o dell'ufficio) e avere tutti
l'ultimo MauroOfDuty.exe. Uno va in **MODO DI GIOCO** → **MULTIPLAYER** e sceglie **OSPITA PARTITA**: agli altri
il menu scrive "IN RETE!" e basta entrare nella partita trovata (oppure scrivere l'IP di chi ospita e premere
**UNISCITI**).

Nel file c'è l'ufficio e la ZONA PICCOLO BAR di Bari (deathmatch 3 contro 3 con i bot). Bari intera (modo LIBERO)
è troppo grande e resta solo sul PC di chi sviluppa il gioco.
"""


def esegui(cmd, **kw):
    print(">", " ".join(str(c) for c in cmd))
    return subprocess.run([str(c) for c in cmd], **kw)


def crea_exe():
    BUILD.mkdir(exist_ok=True)
    r = esegui([GODOT_CONSOLE, "--headless", "--path", GIOCO, "--export-pack", "Windows", PCK])
    if r.returncode != 0 or not PCK.exists():
        sys.exit("Godot non è riuscito a impacchettare il gioco")
    file = elenco_pck(PCK)
    vietati = [f for f in file if "largo_adua.glb" in f or "/.claude/" in f or "/tools/" in f]
    if vietati:
        sys.exit("Nel pacchetto è finito qualcosa che non deve andare agli amici: %s" % ", ".join(vietati[:5]))
    for dato in ("mappe/largo_adua/punti_gioco.json", "mappe/largo_adua/atmosfera.json"):
        if "res://" + dato not in file:
            sys.exit("Nel pacchetto manca %s (include_filter di export_presets.cfg)" % dato)
    # copia di Godot + gioco attaccato in fondo + (dimensione, "GDPC"): così lo cerca Godot quando parte
    with open(EXE, "wb") as f:
        f.write(GODOT.read_bytes())
        f.write(b"\0" * ((8 - f.tell() % 8) % 8))
        inizio = f.tell()
        with open(PCK, "rb") as p:
            while True:
                pezzo = p.read(1 << 24)
                if not pezzo:
                    break
                f.write(pezzo)
        f.write(b"\0" * ((8 - (f.tell() + 12) % 8) % 8))
        f.write(struct.pack("<Q", f.tell() - inizio))
        f.write(b"GDPC")
    PCK.unlink()
    print("creato %s (%d MB, %d file del gioco)" % (EXE, EXE.stat().st_size // 1_000_000, len(file)))


def elenco_pck(pck):
    """Nomi dei file dentro un .pck di Godot 4 (formato 2 o 3), per controllare cosa c'è finito dentro."""
    with open(pck, "rb") as f:
        magia, formato = struct.unpack("<II", f.read(8))
        if magia != 0x43504447:                          # "GDPC"
            sys.exit("%s non è un pacchetto di Godot" % pck)
        f.read(12)                                       # versione di Godot
        bandiere = struct.unpack("<I", f.read(4))[0]
        f.read(8)                                        # inizio dei file
        if bandiere & 1:
            sys.exit("Pacchetto cifrato: non si può controllare")
        if formato >= 3:
            f.seek(struct.unpack("<Q", f.read(8))[0])
        else:
            f.read(64)                                   # riservati
        nomi = []
        for _ in range(struct.unpack("<I", f.read(4))[0]):
            lung = struct.unpack("<I", f.read(4))[0]
            nome = f.read(lung).rstrip(b"\0").decode("utf-8")
            nomi.append(nome if nome.startswith("res://") else "res://" + nome)
            f.read(8 + 8 + 16 + 4)                       # posizione, dimensione, md5, bandiere
        return nomi


def prova():
    """Due partite brevi SENZA FINESTRE dall'exe (ondate nell'ufficio, deathmatch nella zona Piccolo)."""
    EXE_CONSOLE.write_bytes(GODOT_CONSOLE.read_bytes())
    errori = False
    partite = [("ondate nell'ufficio", ["--autostart"]),
               ("deathmatch nella zona Piccolo", ["--autostart", "--deathmatch", "--mappa=piccolo"])]
    for nome, opzioni in partite:
        r = esegui([EXE_CONSOLE, "--headless", "--max-fps", "60", "--quit-after", "600", "--", *opzioni, "--nosalva"],
                   capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
        testo = r.stdout + r.stderr
        brutti = [riga for riga in testo.splitlines() if re.search(r"SCRIPT ERROR|ERROR:|Parse Error", riga)]
        if r.returncode != 0 or brutti:
            errori = True
            print("  [ERRORE] %s (uscita %d)" % (nome, r.returncode))
            print("\n".join(brutti[:20]))
        else:
            print("  [ok] %s" % nome)
    if errori:
        sys.exit("L'exe ha dato errori: non caricarlo")
    print("PROVA OK")


def carica():
    note = Path(tempfile.gettempdir()) / "mauro_of_duty_note.md"
    note.write_text(NOTE % (EXE.stat().st_size // 1_000_000), encoding="utf-8")
    c = esegui(["gh", "release", "view", TAG, "--repo", REPO], capture_output=True)
    if c.returncode == 0:
        r = esegui(["gh", "release", "upload", TAG, EXE, "--repo", REPO, "--clobber"])
        if r.returncode == 0:
            esegui(["gh", "release", "edit", TAG, "--repo", REPO, "--title", TITOLO, "--notes-file", note])
    else:
        ramo = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True, text=True,
                              cwd=GIOCO).stdout.strip()
        remoto = subprocess.run(["git", "ls-remote", "--heads", "origin", ramo], capture_output=True, text=True,
                                cwd=GIOCO).stdout.strip()
        r = esegui(["gh", "release", "create", TAG, EXE, "--repo", REPO, "--target", ramo if remoto else "main",
                    "--title", TITOLO, "--notes-file", note])
    if r.returncode != 0:
        sys.exit("Caricamento su GitHub non riuscito")
    print("Link per gli amici: https://github.com/%s/releases/tag/%s" % (REPO, TAG))


if __name__ == "__main__":
    crea_exe()
    if "--prova" in sys.argv:
        prova()
    if "--carica" in sys.argv:
        carica()
