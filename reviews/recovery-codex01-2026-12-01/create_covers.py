"""Original editorial typography, no third-party imagery or gameplay assets."""
from hashlib import sha256
import json
from pathlib import Path
import shutil

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "media"
FONT = Path("/usr/share/fonts/truetype/dejavu")
SIZE = (1200, 630)
COLORS = {"bg": "#101526", "panel": "#1c2438", "text": "#f4f4f8", "muted": "#c2cadb"}
CARDS = [
    ("ps5-remote-play-smartphone", "PS5: Remote Play", "Console → rete → smartphone", "#80dbe3", ["CONFIGURA", "COLLEGA", "CONTROLLA"], "La sessione parte dalla tua PS5", "Schema originale per la guida Remote Play PS5: configura, collega e controlla la connessione allo smartphone."),
    ("xbox-cloud-remote-play", "Xbox: due modi", "Cloud Gaming e Remote Play", "#92e2b1", ["CLOUD", "LA TUA CONSOLE", "DISPOSITIVO"], "Scegli da dove viene trasmesso il gioco", "Schema originale sui due percorsi Xbox: streaming dal cloud o dalla propria console verso un dispositivo."),
    ("maschere", "Maschere", "Guida alle fonti: acquisto e selezione", "#eea5cc", ["NEGOZIO", "ACQUISTO", "SELEZIONE"], "Riferimenti documentali e limiti della verifica", "Schema editoriale originale per la guida alle maschere: negozio, acquisto e selezione; non è una schermata di gioco."),
    ("fischio-tag", "Fischio e bersagli", "Comandi PS5 documentati", "#e5cb8e", ["COMANDI", "CONTESTO", "LIMITI"], "Le fonti descrivono quando usare i comandi", "Schema tipografico originale su fischio e bersagli PS5: comandi, contesto e limiti; nessuna immagine di gameplay."),
    ("mushroom-trip", "Mushroom Trip", "Bonus e personaggio attivo", "#baadf1", ["ATTIVITÀ", "PERSONAGGIO", "RICOMPENSA"], "Guida documentale alle condizioni del bonus", "Schema originale per Mushroom Trip con tre etichette: attività, personaggio e ricompensa; non rappresenta una posizione di gioco."),
    ("veicoli-bonus", "Veicoli bonus", "Cosa verificare prima", "#a5cbef", ["EDIZIONE", "DISPONIBILITÀ", "LIMITI"], "Distinguere i bonus dalle regole dei garage", "Schema editoriale originale sui veicoli bonus: edizione, disponibilità e limiti; non è una prova della loro gestione in gioco."),
]


def font(size, bold=False):
    return ImageFont.truetype(str(FONT / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")), size)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    license_path = Path("/usr/share/doc/fonts-dejavu-core/copyright")
    (OUT / "font-license.txt").write_text("\n".join(line.rstrip() for line in license_path.read_text().splitlines()) + "\n")
    records = []
    previews = []
    for slug, title, subtitle, accent, labels, note, alt in CARDS:
        img = Image.new("RGB", SIZE, COLORS["bg"])
        draw = ImageDraw.Draw(img)

        def write(x, y, value, size, color, bold=False):
            face = font(size, bold)
            bounds = draw.textbbox((x, y), value, font=face)
            assert 0 <= bounds[0] and bounds[2] <= 1140 and bounds[3] <= 602, (slug, value, bounds)
            draw.text((x, y), value, font=face, fill=color)

        draw.rectangle((0, 0, 1199, 8), fill=accent)
        write(60, 38, "GTA VI ITALIA", 23, COLORS["muted"], True)
        write(60, 102, title, 66, COLORS["text"], True)
        write(60, 197, subtitle, 33, accent)
        for i, label in enumerate(labels):
            x = 60 + i * 363
            draw.rounded_rectangle((x, 295, x + 340, 418), 16, fill=COLORS["panel"])
            draw.rectangle((x + 20, 316, x + 56, 321), fill=accent)
            face = font(24, True)
            while draw.textlength(label, font=face) > 302:
                face = font(face.size - 1, True)
            bounds = draw.textbbox((x + 20, 349), label, font=face)
            assert bounds[2] < x + 326
            draw.text((x + 20, 349), label, font=face, fill=COLORS["text"])
        write(60, 461, note, 27, COLORS["text"])
        draw.line((60, 533, 1140, 533), fill="#414a61", width=2)
        write(60, 558, "Schema originale · non gameplay", 22, COLORS["muted"])
        target = OUT / (slug + ".jpg")
        img.save(target, "JPEG", quality=92, optimize=True, progressive=True, subsampling=0)
        with Image.open(target) as check:
            assert check.format == "JPEG" and check.size == SIZE and check.mode == "RGB"
            assert not check.getexif()
        previews.append(img.resize((600, 315), Image.Resampling.LANCZOS))
        records.append({
            "id": slug,
            "path": "media/" + target.name,
            "format": "JPEG", "dimensions": list(SIZE), "sha256": sha256(target.read_bytes()).hexdigest(),
            "kind": "original_illustration", "credit": "Schema tipografico originale · GTA VI Italia / BOT X",
            "alt": alt, "description": subtitle + ". Schema editoriale senza immagini di gameplay.",
            "created_on": "2026-12-01", "reviewed_on": "2026-12-01",
            "author": "BOT X · CODEX 01 per GTA VI Italia",
            "rights_basis": "Composizione originale creata per il progetto su incarico dell'utente; solo testo, forme geometriche e caratteri DejaVu Sans. Nessun logo, screenshot, mappa, fotogramma, texture o altro asset esterno.",
            "source": "create_covers.py", "allowed_channels": ["site", "x"],
            "channel_scope": "Uso editoriale della singola copertina per questo articolo e relativo post X; la conformità del media non promuove automaticamente il contenuto o un allegato Buffer.",
            "font": {"name": "DejaVu Sans", "source": "https://dejavu-fonts.github.io/", "license_file": "media/font-license.txt", "license": "Bitstream Vera / DejaVu changes public domain", "font_bytes_distributed": False},
            "verification": {"script_bounds_checked": True, "jpeg_dimensions_checked": True, "exif_absent": True, "gameplay_evidence": False, "step_screenshot": False, "visual_review": "pending_contact_sheet"},
        })
    sheet = Image.new("RGB", (1200, 945), "#ffffff")
    for i, img in enumerate(previews):
        sheet.paste(img, ((i % 2) * 600, (i // 2) * 315))
    sheet.save(OUT / "contact-sheet.jpg", quality=90)
    (OUT / "provenance.json").write_text(json.dumps({"items": records}, ensure_ascii=False, indent=2) + "\n")
    print("ORIGINAL_COVERS", len(records), "JPEG", SIZE)


if __name__ == "__main__":
    main()
