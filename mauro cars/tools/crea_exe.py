"""MAURO CARS IN UN FILE SOLO, per gli amici: build/MauroCars.exe (gioco + mappa dentro, ~430 MB).
Doppio clic e si gioca: niente .bat, niente Godot da scaricare, niente cartelle da copiare.

Come funziona (senza i "modelli d'esportazione" di Godot, che pesano 1 GB):
1. Godot impacchetta il gioco in un .pck (preset "Windows" di gioco/export_presets.cfg; script come testo, così la
   versione per la rete è la stessa di chi gioca dalla cartella con "Gioca Mauro Cars.bat");
2. il .pck si attacca in fondo a una copia di Godot (..\\Godot\\Godot_v4.7.2-stable_win64.exe): Godot, appena parte,
   trova il gioco attaccato a sé stesso e lo avvia.

AGGIORNAMENTO AUTOMATICO (scripts/avvio.gd): oltre all'exe fa tre pacchetti, build/gioco.pck (script e pista,
1-2 MB), build/modelli.pck (macchine e piloti, ~80 MB) e build/mappa.pck (Bari, ~170 MB), e build/versione.json con l'impronta di ognuno (md5 dei file di gioco/).
La stessa versione.json va DENTRO l'exe: l'exe, quando parte, la confronta con quella su GitHub e scarica solo i
pacchetti cambiati. Così gli amici scaricano l'exe una volta sola.

Con --carica mette tutto su GitHub, nella Release "mauro-cars-gioco" (gratis, file fino a 2 GB, non appesantisce il
repo): solo i pezzi cambiati rispetto alla versione.json che c'è già lì, e versione.json per ultima (così nessuno
vede una versione nuova coi pacchetti vecchi). L'exe si ricarica solo se cambiano avvio.gd/avvio.tscn/project.godot
(non si aggiornano da soli) o la mappa (per chi lo scarica nuovo); --exe = ricaricalo comunque. Con la mappa va su
anche bari_pista.glb (la scarica "Gioca Mauro Cars.bat" se manca). Il link per gli amici resta sempre lo stesso.

Uso (cartella "mauro cars"):  python tools/crea_exe.py [--carica] [--exe]
Dopo ogni modifica va rifatto con --carica: gli amici hanno l'aggiornamento alla prossima partenza.
"""
import hashlib
import json
import time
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
PCK_GIOCO = BUILD / "gioco.pck"
PCK_MAPPA = BUILD / "mappa.pck"
PCK_MODELLI = BUILD / "modelli.pck"
VERSIONE = BUILD / "versione.json"
VERSIONE_GIOCO = GIOCO / "versione.json"      # c'è solo durante l'esportazione (avvio.gd la cerca nell'exe)
AVVIO = ["scripts/avvio.gd", "avvio.tscn", "project.godot"]   # questi non si aggiornano da soli

REPO = "fraga1111/MauroSlime"
TAG = "mauro-cars-gioco"
TITOLO = "Mauro Cars: scarica e gioca"
NOTE = """## Come si gioca (Windows)

1. Qui sotto, in **Assets**, clicca **MauroCars.exe** e aspetta che finisca di scaricare (circa 430 MB).
   Se il browser chiede se tenerlo, scegli **Mantieni** / **Conserva**.
2. Fai **doppio clic** sul file scaricato. Fine: niente da installare. Si **aggiorna da solo**: quando parte
   controlla qui se c'è una versione nuova e la scarica (circa 100 MB). L'exe non va più riscaricato.
3. Se compare **"Windows ha protetto il PC"**: clicca **Ulteriori informazioni** e poi **Esegui comunque**
   (succede con tutti i giochi fatti in casa: il file non ha la "firma" a pagamento di Microsoft).
4. La prima volta Windows chiede se Mauro Cars può usare la rete: rispondi **Consenti** (serve per giocare insieme).

**Online con gli amici**: dovete essere sulla stessa rete (stesso Wi-Fi di casa o dell'ufficio) e avere tutti
l'ultimo MauroCars.exe. Uno sceglie GIOCA ONLINE e CREA PARTITA: agli altri compare una scritta lampeggiante,
basta cliccarla per entrare.

**Crediti foto**: molte facciate (Largo Chiurlia, Piazza della Libertà, ex mercato del pesce, Via Sparano, Via Calefati,
Corso Cavour, Via Cognetti, Corso Vittorio Emanuele 22) sono ricavate da foto di Chabe01, GiovanniPen ed Enric (Wikimedia Commons,
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)), modificate:
[elenco](https://github.com/fraga1111/MauroSlime/blob/main/mauro%20cars/gioco/facciate/CREDITI.md).

(bari_pista.glb serve solo a chi gioca dalla cartella del progetto: gli amici non devono scaricarlo.)
"""


def esegui(cmd, **kw):
    print(">", " ".join(str(c) for c in cmd))
    return subprocess.run([str(c) for c in cmd], **kw)


def impronta(file):
    h = hashlib.md5()
    for f in sorted(file):
        h.update(str(f.relative_to(GIOCO)).replace("\\", "/").encode())
        h.update(f.read_bytes())
    return h.hexdigest()[:12]


def versioni():
    """Impronte di gioco, mappa e avvio (dai file sorgente di gioco/, non dalla cache di Godot)."""
    tutti = [f for f in GIOCO.rglob("*") if f.is_file() and ".godot" not in f.parts
             and f.name not in ("override.cfg", "versione.json")]
    mappa = [f for f in tutti if f.relative_to(GIOCO).parts[0] == "mappa"]
    modelli = [f for f in tutti if f.relative_to(GIOCO).parts[0] == "modelli"]
    gioco = [f for f in tutti if f not in mappa and f not in modelli]
    return {"gioco": impronta(gioco), "modelli": impronta(modelli), "mappa": impronta(mappa), "avvio": impronta([GIOCO / a for a in AVVIO]),
            "data": time.strftime("%Y-%m-%d %H:%M")}


def esporta(preset, uscita):
    r = esegui([GODOT_CONSOLE, "--headless", "--path", GIOCO, "--export-pack", preset, uscita])
    if r.returncode != 0 or not uscita.exists():
        sys.exit("Godot non è riuscito a impacchettare " + preset)
    print("  %s: %d MB" % (uscita.name, uscita.stat().st_size // 1_000_000))


def crea_exe():
    if not MAPPA.exists():
        sys.exit("Manca la mappa %s (la fa tools/ritaglia_mappa.py)" % MAPPA)
    BUILD.mkdir(exist_ok=True)
    v = versioni()
    testo = json.dumps(v, indent=1)
    VERSIONE.write_text(testo, encoding="utf-8")
    VERSIONE_GIOCO.write_text(testo, encoding="utf-8")
    try:
        esporta("Windows", PCK)
        esporta("Gioco", PCK_GIOCO)
        esporta("Modelli", PCK_MODELLI)
        esporta("Mappa", PCK_MAPPA)
    finally:
        VERSIONE_GIOCO.unlink()
    print("versione:", v)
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
    v = json.loads(VERSIONE.read_text(encoding="utf-8"))
    c = esegui(["gh", "release", "view", TAG, "--repo", REPO, "--json", "assets"], capture_output=True, text=True)
    if c.returncode == 0:
        nomi = [a["name"] for a in json.loads(c.stdout)["assets"]]
        su = {}
        if "versione.json" in nomi:
            tmp = Path(tempfile.gettempdir()) / "mauro_cars_versione_su.json"
            esegui(["gh", "release", "download", TAG, "--repo", REPO, "-p", "versione.json", "-O", tmp, "--clobber"])
            su = json.loads(tmp.read_text(encoding="utf-8"))
        print("su GitHub:", su or "(niente versione.json)")
        file = []
        if v["gioco"] != su.get("gioco") or "gioco.pck" not in nomi:
            file.append(PCK_GIOCO)
        if v["modelli"] != su.get("modelli") or "modelli.pck" not in nomi:
            file.append(PCK_MODELLI)
        if v["mappa"] != su.get("mappa") or "mappa.pck" not in nomi:
            file += [PCK_MAPPA, MAPPA]
        if "--exe" in sys.argv or v["avvio"] != su.get("avvio") or v["mappa"] != su.get("mappa") \
                or "MauroCars.exe" not in nomi or "versione.json" not in nomi:
            file.append(EXE)
        r = esegui(["gh", "release", "upload", TAG, *file, "--repo", REPO, "--clobber"]) if file else None
        if r is None or r.returncode == 0:
            r = esegui(["gh", "release", "upload", TAG, VERSIONE, "--repo", REPO, "--clobber"])   # per ultima
        if r.returncode == 0:
            esegui(["gh", "release", "edit", TAG, "--repo", REPO, "--title", TITOLO, "--notes-file", note])
            print("caricati:", ", ".join(f.name for f in file + [VERSIONE]))
    else:
        file = [PCK_GIOCO, PCK_MODELLI, PCK_MAPPA, MAPPA, EXE, VERSIONE]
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
