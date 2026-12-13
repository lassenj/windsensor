"""render a KiCad PDF plot of a small board (A4 page) cropped to the board, to PNG: board_png.py in.pdf out.png [px_per_pt]"""
import sys
import pypdfium2 as p

pdf, out = sys.argv[1], sys.argv[2]
k = float(sys.argv[3]) if len(sys.argv) > 3 else 40
pg = p.PdfDocument(pdf)[0]
w, h = pg.get_size()
img = pg.render(scale=4).to_pil()
bb = img.convert("L").point(lambda v: 255 if v < 250 else 0).getbbox()
l, t, r, b = (c / 4 for c in bb)
m = 1.0
img = pg.render(scale=k, crop=(l - m, h - b - m, w - r - m, t - m)).to_pil()
img.save(out)
print(out, img.size)
