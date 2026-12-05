from PIL import Image, ImageDraw, ImageFont

size = 256
img = Image.new("RGBA", (size, size), (10, 15, 11, 255))
d = ImageDraw.Draw(img)

# outer badge (yellow -> green split)
d.rounded_rectangle([14, 14, 170, 242], radius=46, fill=(255, 212, 0, 255))
d.rounded_rectangle([86, 14, 242, 242], radius=46, fill=(34, 197, 94, 255))
d.rounded_rectangle([30, 30, 226, 226], radius=34, fill=(10, 15, 11, 255))


def font(name, size):
    for f in (name, "C:/Windows/Fonts/" + name):
        try:
            return ImageFont.truetype(f, size)
        except Exception:
            continue
    return ImageFont.load_default()


fb = font("arialbd.ttf", 140)
f2 = font("arialbd.ttf", 24)

text = "B"
bbox = d.textbbox((0, 0), text, font=fb)
w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
d.text(((size - w) / 2 - bbox[0], (size - h) / 2 - bbox[1] - 12), text, font=fb, fill=(255, 212, 0, 255))

# green accent bar
d.rounded_rectangle([88, 190, 168, 198], radius=4, fill=(34, 197, 94, 255))

t2 = "BOSS"
bb2 = d.textbbox((0, 0), t2, font=f2)
d.text(((size - (bb2[2] - bb2[0])) / 2, 204), t2, font=f2, fill=(255, 212, 0, 255))

img.save("logo.png")
print("logo ok")
