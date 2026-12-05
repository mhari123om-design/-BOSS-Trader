"""Generates LinkedIn carousel slides (1080x1350) + a PDF document post."""
from PIL import Image, ImageDraw, ImageFont
import os

W, H = 1080, 1350
OUT = "linkedin"

BG = (7, 12, 8)
PANEL = (17, 26, 20)
YELLOW = (255, 212, 0)
GREEN = (34, 197, 94)
TEXT = (233, 245, 236)
MUTED = (148, 179, 161)
DIM = (90, 115, 100)


def font(name, size):
    for f in (name, "C:/Windows/Fonts/" + name):
        try:
            return ImageFont.truetype(f, size)
        except Exception:
            continue
    return ImageFont.load_default()


def new_slide():
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.ellipse([W - 460, -300, W + 300, 460], fill=(16, 36, 23))
    d.ellipse([-340, H - 380, 320, H + 260], fill=(44, 39, 8))
    for y in range(H):
        t = y / H
        r = int(255 * (1 - t) + 34 * t)
        g = int(212 * (1 - t) + 197 * t)
        b = int(0 * (1 - t) + 94 * t)
        d.rectangle([0, y, 10, y + 1], fill=(r, g, b))
    return img, d


def header(d, idx):
    d.rounded_rectangle([60, 60, 132, 132], radius=20, fill=YELLOW)
    d.text((80, 70), "B", font=font("arialbd.ttf", 62), fill=(11, 18, 0))
    d.text((152, 68), "BOSS", font=font("arialbd.ttf", 30), fill=YELLOW)
    d.text((152, 102), "TRADER", font=font("arialbd.ttf", 30), fill=GREEN)
    d.text((W - 130, 84), f"{idx}/4", font=font("arialbd.ttf", 26), fill=DIM)


def wrap(d, text, f, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if d.textlength(test, font=f) <= maxw:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def card(d, x, y, w, h, title, body, accent=GREEN, big=False):
    d.rounded_rectangle([x, y, x + w, y + h], radius=20, fill=PANEL, outline=(30, 46, 34), width=2)
    d.rounded_rectangle([x, y, x + 8, y + h], radius=4, fill=accent)
    tf = font("arialbd.ttf", 34 if big else 29)
    bf = font("arial.ttf", 27 if big else 24)
    d.text((x + 30, y + 22), title, font=tf, fill=TEXT)
    yy = y + 22 + (56 if big else 46)
    for ln in wrap(d, body, bf, w - 60):
        d.text((x + 30, yy), ln, font=bf, fill=MUTED)
        yy += 36 if big else 32


# ---------- slide 1: cover ----------
img, d = new_slide()
header(d, 1)
d.text((60, 240), "LIGHT", font=font("arialbd.ttf", 30), fill=MUTED)
d.text((60, 300), "auto-trader", font=font("arialbd.ttf", 110), fill=TEXT)
d.text((60, 420), "built to stay", font=font("arial.ttf", 44), fill=MUTED)
d.text((60, 486), "tiny.", font=font("arialbd.ttf", 96), fill=YELLOW)

y = 650
for t, b, c in [
    ("Python + Tkinter", "~30 KB desktop app. No Electron. Runs on any PC.", GREEN),
    ("Paper trading first", "Full simulation. No real money, no API key needed.", YELLOW),
    ("Risk controls", "Target, stop-loss, daily loss/profit caps, instant stop.", GREEN),
]:
    card(d, 60, y, W - 120, 150, t, b, c)
    y += 172

d.rounded_rectangle([60, 1170, W - 60, 1250], radius=16, fill=(20, 30, 23), outline=(34, 197, 94), width=2)
d.text((88, 1188), "Not financial advice - markets can lose money.", font=font("arialbd.ttf", 26), fill=(217, 185, 90))
img.save(os.path.join(OUT, "01_cover.png"))

# ---------- slide 2: features ----------
img, d = new_slide()
header(d, 2)
d.text((60, 220), "What it does", font=font("arialbd.ttf", 72), fill=YELLOW)
d.text((60, 310), "Fixed amount in. Rules out.", font=font("arial.ttf", 32), fill=MUTED)

feats = [
    ("Fixed amount (INR)", "Same amount, default 100 rupees, per trade cycle - no over-trading."),
    ("Momentum pick", "Picks the strongest affordable stock from your watchlist."),
    ("Auto cycle", "BUY -> hold -> SELL on target, stop-loss or time exit."),
    ("Daily limits", "Stops itself at max daily loss or profit. You stay in control."),
    ("PAPER mode", "Simulate everything with zero risk before going live."),
    ("Upstox API", "Optional real orders after OAuth token setup."),
]
y = 400
for i, (t, b) in enumerate(feats):
    card(d, 60, y, W - 120, 138, t, b, GREEN if i % 2 == 0 else YELLOW)
    y += 152
img.save(os.path.join(OUT, "02_features.png"))

# ---------- slide 3: how it works ----------
img, d = new_slide()
header(d, 3)
d.text((60, 220), "The loop", font=font("arialbd.ttf", 72), fill=YELLOW)

steps = [
    ("1", "REFRESH", "Pull latest prices for your watchlist."),
    ("2", "SELECT", "Highest momentum stock that fits the budget."),
    ("3", "BUY", "Fixed amount -> whole shares only."),
    ("4", "MANAGE", "Exit on +target %, -stop-loss %, or time."),
    ("5", "REPEAT", "Until daily loss/profit cap hits."),
]
y = 330
for num, t, b in steps:
    d.rounded_rectangle([60, y, W - 60, y + 150], radius=20, fill=PANEL, outline=(30, 46, 34), width=2)
    d.ellipse([84, y + 42, 148, y + 106], fill=YELLOW)
    d.text((107, y + 56), num, font=font("arialbd.ttf", 34), fill=(11, 18, 0))
    d.text((172, y + 32), t, font=font("arialbd.ttf", 30), fill=GREEN)
    d.text((172, y + 78), b, font=font("arial.ttf", 24), fill=MUTED)
    y += 164

d.text((60, 1180), "Automation is easy. Risk control is the product.", font=font("arialbd.ttf", 30), fill=YELLOW)
img.save(os.path.join(OUT, "03_loop.png"))

# ---------- slide 4: CTA ----------
img, d = new_slide()
header(d, 4)
d.text((60, 300), "Try it.", font=font("arialbd.ttf", 120), fill=YELLOW)
d.text((60, 440), "It's open source.", font=font("arial.ttf", 44), fill=MUTED)

card(d, 60, 560, W - 120, 200, "GitHub repo", "github.com/mhari123om-design/-BOSS-Trader", GREEN, big=True)
card(d, 60, 780, W - 120, 200, "Live demo", "mhari123om-design.github.io/-BOSS-Trader", YELLOW, big=True)
card(d, 60, 1000, W - 120, 160, "Author", "linkedin.com/in/mr-hariom-mishra-51a9332a8", GREEN)

d.text((60, 1210), "Like - Comment - Share if you find it useful.", font=font("arialbd.ttf", 26), fill=TEXT)
img.save(os.path.join(OUT, "04_cta.png"))

# ---------- PDF (document post) ----------
names = ["01_cover.png", "02_features.png", "03_loop.png", "04_cta.png"]
imgs = [Image.open(os.path.join(OUT, n)).convert("RGB") for n in names]
imgs[0].save(os.path.join(OUT, "BOSS_TRADER.pdf"), save_all=True, append_images=imgs[1:], resolution=150)

print("slides + pdf ok")
