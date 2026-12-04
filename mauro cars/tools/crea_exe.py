"""MAURO CARS IN UN FILE SOLO, per gli amici: build/MauroCars.exe (gioco + mappa dentro, ~430 MB).
Doppio clic e si gioca: niente .bat, niente Godot da scaricare, niente cartelle da copiare.

Come funziona (senza i "modelli d'esportazione" di Godot, che pesano 1 GB):
1. Godot impacchetta il gioco in un .pck (preset "Windows" di gioco/export_presets.cfg; script come testo, così la
   versione per la rete è la stessa di chi gioca dalla cartella con "Gioca Mauro Cars.bat");
2. il .pck si attacca in fondo a una copia di Godot (..\\Godot\\Godot_v4.7.2-stable_win64.exe): Godot, appena parte,
   trova il gioco attaccato a sé stesso e lo avvia.

Con --carica lo mette su GitHub, nella Release "mauro-cars-gioco" (gratis, file fino a 2 GB, non appesantisce il
repo), insieme alla mappa bari_pista.glb (la scarica "Gioca Mauro Cars.bat" se manca). Se c'è già, sostituisce i
file: il link per gli amici resta sempre lo stesso.

Uso (cartella "mauro cars"):  python tools/crea_exe.py [--carica]
Dopo ogni modifica agli script va rifatto (sennò online gli amici risultano "versione diversa").
"""
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

QUI = Path(__file__).resolve().parent.parent            # cartella "mauro cars"
GODOT_DIR = QUI.parent / "Godot"
GODOT = GODOT_DIR / "Godot_v4.7.2-stable_win64.exe"
GODOT_CONSOLE = GODOT_DIR / "Godot_v4.7.2-stable_win64_console.exe"
GIOCO = QUI / "gioco"
MAPPA = GIOCO / "mappa" / "bari_pista.glb"
BUILD = QUI / "build"
EXE = BUILD / "MauroCars.exe"
PCK = BUILD / "MauroCars.pck"

REPO = "fraga1111/MauroSlime"
TAG = "mauro-cars-gioco"
TITOLO = "Mauro Cars: scarica e gioca"
NOTE = """## Come si gioca (Windows)

1. Qui sotto, in **Assets**, clicca **MauroCars.exe** e aspetta che finisca di scaricare (circa 430 MB).
   Se il browser chiede se tenerlo, scegli **Mantieni** / **Conserva**.
2. Fai **doppio clic** sul file scaricato. Fine: niente da installare.
3. Se compare **"Windows ha protetto il PC"**: clicca **Ulteriori informazioni** e poi **Esegui comunque**
   (succede con tutti i giochi fatti in casa: il file non ha la "firma" a pagamento di Microsoft).
4. La prima volta Windows chiede se Mauro Cars può usare la rete: rispondi **Consenti** (serve per giocare insieme).

**Online con gli amici**: dovete essere sulla stessa rete (stesso Wi-Fi di casa o dell'ufficio) e avere tutti
l'ultimo MauroCars.exe. Uno sceglie GIOCA ONLINE e CREA PARTITA: agli altri compare una scritta lampeggiante,
basta cliccarla per entrare.

(bari_pista.glb serve solo a chi gioca dalla cartella del progetto: gli amici non devono scaricarlo.)
"""


def esegui(cmd, **kw):
    print(">", " ".join(str(c) for c in cmd))
    return subprocess.run([str(c) for c in cmd], **kw)


def crea_exe():
    if not MAPPA.exists():
        sys.exit("Manca la mappa %s (la fa tools/ritaglia_mappa.py)" % MAPPA)
    BUILD.mkdir(exist_ok=True)
    r = esegui([GODOT_CONSOLE, "--headless", "--path", GIOCO, "--export-pack", "Windows", PCK])
    if r.returncode != 0 or not PCK.exists():
        sys.exit("Godot non è riuscito a impacchettare il gioco")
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
    print("creato %s (%d MB)" % (EXE, EXE.stat().st_size // 1_000_000))


def carica():
    note = Path(tempfile.gettempdir()) / "mauro_cars_note.md"
    note.write_text(NOTE, encoding="utf-8")
    file = [EXE, MAPPA]
    c = esegui(["gh", "release", "view", TAG, "--repo", REPO], capture_output=True)
    if c.returncode == 0:
        r = esegui(["gh", "release", "upload", TAG, *file, "--repo", REPO, "--clobber"])
        if r.returncode == 0:
            esegui(["gh", "release", "edit", TAG, "--repo", REPO, "--title", TITOLO, "--notes-file", note])
    else:
        ramo = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True, text=True,
                              cwd=QUI).stdout.strip()
        remoto = subprocess.run(["git", "ls-remote", "--heads", "origin", ramo], capture_output=True, text=True,
                                cwd=QUI).stdout.strip()
        r = esegui(["gh", "release", "create", TAG, *file, "--repo", REPO, "--target", ramo if remoto else "main",
                    "--title", TITOLO, "--notes-file", note])
    if r.returncode != 0:
        sys.exit("Caricamento su GitHub non riuscito")
    print("Link per gli amici: https://github.com/%s/releases/tag/%s" % (REPO, TAG))


if __name__ == "__main__":
    crea_exe()
    if "--carica" in sys.argv:
        carica()
