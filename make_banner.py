from PIL import Image, ImageDraw, ImageFont

W, H = 1200, 420
img = Image.new("RGB", (W, H), (7, 12, 8))
d = ImageDraw.Draw(img)

# gradient strip on left edge
for y in range(H):
    t = y / H
    r = int(255 * (1 - t) + 34 * t)
    g = int(212 * (1 - t) + 197 * t)
    b = int(0 * (1 - t) + 94 * t)
    d.rectangle([0, y, 16, y + 1], fill=(r, g, b))

# soft corner glows
d.ellipse([W - 380, -220, W + 220, 380], fill=(18, 40, 26))
d.ellipse([-160, H - 220, 260, H + 160], fill=(40, 36, 8))

d.rounded_rectangle([44, 40, W - 44, H - 40], radius=28, fill=(13, 21, 15), outline=(34, 197, 94), width=2)


def font(name, size):
    for f in (name, "C:/Windows/Fonts/" + name):
        try:
            return ImageFont.truetype(f, size)
        except Exception:
            continue
    return ImageFont.load_default()


fb = font("arialbd.ttf", 120)
fm = font("arialbd.ttf", 34)
fs = font("arial.ttf", 24)
ft = font("arialbd.ttf", 22)

d.rounded_rectangle([84, 112, 274, 302], radius=34, fill=(255, 212, 0))
d.text((116, 125), "B", font=fb, fill=(11, 18, 0))

d.text((314, 118), "BOSS TRADER", font=fm, fill=(255, 212, 0))
d.text((316, 170), "Lightweight Upstox auto-trader", font=fs, fill=(233, 245, 236))
d.text((316, 208), "Fixed amount  •  Momentum pick  •  Risk limits", font=fs, fill=(148, 179, 161))

pills = [("PAPER MODE", (34, 197, 94)), ("PYTHON + TKINTER", (255, 212, 0)), ("MIT LICENSE", (148, 179, 161))]
x = 316
for txt, col in pills:
    tw = d.textlength(txt, font=ft)
    d.rounded_rectangle([x, 260, x + tw + 34, 308], radius=24, outline=col, width=2)
    d.text((x + 17, 272), txt, font=ft, fill=col)
    x += tw + 48

d.rectangle([84, 338, W - 84, 342], fill=(34, 197, 94))
d.text((84, 354), "No profit is guaranteed. Trade at your own risk.", font=fs, fill=(217, 185, 90))

img.save("banner.png")
print("banner ok")
