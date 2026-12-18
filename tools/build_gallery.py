#!/usr/bin/env python3
"""Build gallery/index.html + thumbnails from experiment/*.png renders.

Read-only with respect to source PNGs: writes only into gallery/.
Idempotent — safe to re-run. Groups frames by experiment subdir (arm).
"""
import os
import glob
import html
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXP = os.path.join(ROOT, "experiment")
RDR = os.path.join(ROOT, "render")
GAL = os.path.join(ROOT, "gallery")
THUMB = os.path.join(GAL, "thumb")
IMG = os.path.join(GAL, "img")

THUMB_SIZE = (320, 180)  # 16:9 to match 640x360 renders


def main():
    os.makedirs(THUMB, exist_ok=True)
    os.makedirs(IMG, exist_ok=True)

    pngs = sorted(glob.glob(os.path.join(EXP, "**", "*.png"), recursive=True))
    pngs += sorted(glob.glob(os.path.join(RDR, "**", "*.png"), recursive=True))
    # group by (experiment_subdir, arm)
    arms = {}  # subdir -> {arm -> [relative png path]}
    for p in pngs:
        rel = os.path.relpath(p, ROOT)                 # experiment/<sub>/<name>.png or render/<name>.png
        parts = rel.split(os.sep)
        sub = parts[0]                                  # experiment | render
        if sub == "experiment":
            sub = parts[1]                              # <sub>
        fname = os.path.basename(p)
        # arm = filename up to last '_fDD.png' token
        base = fname
        if base.endswith(".png"):
            base = base[:-4]
        # strip trailing frame token like _f00.._f07
        arm = base.rsplit("_f", 1)[0] if "_f" in base else base
        arms.setdefault(sub, {}).setdefault(arm, []).append(rel)

    sections = []
    total = 0
    for sub in sorted(arms):
        armblocks = []
        for arm in sorted(arms[sub]):
            files = arms[sub][arm]
            cells = []
            for rel in files:
                src = rel
                # thumbnail + full-size copy
                stem = os.path.splitext(rel)[0].replace(os.sep, "__")
                tpath = os.path.join(THUMB, stem + ".jpg")
                # generate thumbnail if missing; full-res link points at the
                # original render PNG (relative from gallery/ up into experiment/)
                if not os.path.exists(tpath):
                    im = Image.open(os.path.join(ROOT, rel)).convert("RGB")
                    im.thumbnail(THUMB_SIZE)
                    im.save(tpath, "JPEG", quality=82)
                trel = os.path.relpath(tpath, GAL)
                irel = os.path.relpath(os.path.join(ROOT, rel), GAL)
                fname = os.path.basename(rel)
                cells.append(
                    f'<a href="{html.escape(irel)}" target="_blank" '
                    f'title="{html.escape(rel)}"><img src="{html.escape(trel)}" '
                    f'alt="{html.escape(fname)}" loading="lazy"><span>{html.escape(fname)}</span></a>'
                )
                total += 1
            armblocks.append(
                f'<section class="arm"><h3>{html.escape(arm)} '
                f'<em>({len(files)})</em></h3><div class="grid">'
                + "\n".join(cells)
                + "</div></section>"
            )
        sections.append(
            f'<section class="sub"><h2>{html.escape(sub)}</h2>'
            + "\n".join(armblocks)
            + "</section>"
        )

    html_doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Rainbow Lab — render gallery</title>
<style>
  body {{ font-family: -apple-system, Segoe UI, Roboto, sans-serif; margin: 0;
         background: #0d0d12; color: #e6e6ef; }}
  header {{ padding: 1.5rem 2rem; border-bottom: 1px solid #26263a; }}
  header h1 {{ margin: 0; font-size: 1.4rem; }}
  header p {{ margin: .25rem 0 0; color: #9aa; font-size: .9rem; }}
  main {{ padding: 1.5rem 2rem 4rem; }}
  .sub h2 {{ font-size: 1.15rem; color: #ffce6b; border-left: 4px solid #ffce6b;
             padding-left: .6rem; margin: 2rem 0 .75rem; }}
  .arm h3 {{ font-size: .95rem; color: #c9c9d9; margin: 1.2rem 0 .4rem; }}
  .arm h3 em {{ color: #667; font-style: normal; font-size: .85rem; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(160px, 1fr));
           gap: .6rem; }}
  .grid a {{ display: block; text-decoration: none; color: inherit;
             background: #15151f; border: 1px solid #262639; border-radius: 6px;
             overflow: hidden; }}
  .grid img {{ width: 100%; display: block; aspect-ratio: 16/9; object-fit: cover; }}
  .grid span {{ display: block; padding: .3rem .5rem; font-size: .72rem;
                color: #99a; white-space: nowrap; overflow: hidden;
                text-overflow: ellipsis; }}
  .grid a:hover {{ border-color: #ffce6b; }}
  footer {{ padding: 1rem 2rem; color: #556; font-size: .8rem; }}
</style>
</head>
<body>
<header>
  <h1>🌈 Rainbow Lab — render gallery</h1>
  <p>{total} rendered frames across the chirality/treofoil experiment arms.</p>
  <p><a href="./lens.html" style="color:#ffce6b;text-decoration:none;border:1px solid #ffce6b55;border-radius:7px;padding:7px 12px;display:inline-block;margin-top:10px">🔭 Open the Lens — interactive viewer</a></p>
</header>
<main>
{chr(10).join(sections)}
</main>
<footer>Generated by tools/build_gallery.py — thumbnails in gallery/thumb/, full-res sources in experiment/.</footer>
</body>
</html>
"""
    with open(os.path.join(GAL, "index.html"), "w") as f:
        f.write(html_doc)
    print(f"wrote gallery/index.html with {total} frames across "
          f"{len(arms)} subdirs")


if __name__ == "__main__":
    main()
