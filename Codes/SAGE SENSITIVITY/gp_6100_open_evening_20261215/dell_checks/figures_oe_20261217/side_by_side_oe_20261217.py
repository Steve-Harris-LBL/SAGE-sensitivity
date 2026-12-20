"""Copy the new PNGs to new_figures/ with descriptive names and build old|new side-by-side images and one comparison PDF."""
import shutil
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
H = Path(__file__).resolve().parent
FIGS = [("main1", "media_main/image1.png", "main_Figure1_effects_oe_20261217.png", "Main Figure 1"),
        ("main2", "media_main/image2.png", "main_Figure2_calendar_oe_20261217.png", "Main Figure 2"),
        ("main3", "media_main/image3.png", "main_Figure3_pairs_oe_20261217.png", "Main Figure 3"),
        ("si1", "media_si/image1.png", "SI_FigureS1_holdout_oe_20261217.png", "SI Figure S1"),
        ("si2", "media_si/image2.png", "SI_FigureS2_projections_oe_20261217.png", "SI Figure S2")]
font = ImageFont.truetype("arial.ttf", 36)
pages = []
for fig, old, name, title in FIGS:
    shutil.copyfile(H / "out/oe" / fig / "figure.png", H / "new_figures" / name)
    a, b = Image.open(H / old).convert("RGB"), Image.open(H / "new_figures" / name).convert("RGB")
    w, h = a.width + b.width + 60, max(a.height, b.height) + 80
    c = Image.new("RGB", (w, h), "white"); d = ImageDraw.Draw(c)
    d.text((10, 15), f"{title}: OLD (embedded, October inputs)", fill="black", font=font)
    d.text((a.width + 50, 15), "NEW (open-evening evolving inputs)", fill="black", font=font)
    c.paste(a, (0, 80)); c.paste(b, (a.width + 60, 80)); d.line([(a.width + 30, 80), (a.width + 30, h)], fill=(150, 150, 150), width=3)
    c.save(H / "compare" / f"compare_{fig}.png"); pages.append(c)
pages[0].save(H / "compare" / "FIGURES_old_vs_new_oe_20261217.pdf", save_all=True, append_images=pages[1:], resolution=150)
print("ok")
