"""Mette insieme gli screenshot della prova (foto_NN_esterna.png + foto_NN_drone.png, una coppia per riga) in
fogli da 3 righe: tools/shots/foglio_1.png, foglio_2.png... (li fa tools/prova_foto.sh)."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw

cartella = Path(sys.argv[1] if len(sys.argv) > 1 else "tools/shots")
coppie = sorted({p.name[:7] for p in cartella.glob("foto_*_*.png")})   # "foto_01"
W, H, RIGHE = 800, 450, 3
for f in range(0, len(coppie), RIGHE):
    gruppo = coppie[f:f + RIGHE]
    foglio = Image.new("RGB", (W * 2, H * len(gruppo)), (20, 20, 20))
    d = ImageDraw.Draw(foglio)
    for r, c in enumerate(gruppo):
        for k, modo in enumerate(("esterna", "drone")):
            p = cartella / f"{c}_{modo}.png"
            if p.exists():
                foglio.paste(Image.open(p).convert("RGB").resize((W, H), Image.LANCZOS), (k * W, r * H))
            d.text((k * W + 8, r * H + 6), f"{c} {modo}", fill=(255, 255, 0))
    nome = cartella / f"foglio_{f // RIGHE + 1}.png"
    foglio.save(nome)
    print(nome)
