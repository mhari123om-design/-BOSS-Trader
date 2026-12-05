from PIL import Image, ImageDraw, ImageFont

size = 256
img = Image.new('RGBA', (size, size), (20, 24, 28, 255))
d = ImageDraw.Draw(img)
# background badge
d.rounded_rectangle([16,16,240,240], radius=48, fill=(245, 197, 24, 255))
# inner
d.rounded_rectangle([32,32,224,224], radius=36, fill=(20,24,28,255))
# Draw a big B
try:
    font = ImageFont.truetype('arialbd.ttf', 150)
except:
    font = ImageFont.load_default()
text = 'B'
bbox = d.textbbox((0,0), text, font=font)
w = bbox[2]-bbox[0]
h = bbox[3]-bbox[1]
x = (size-w)/2 - bbox[0]
y = (size-h)/2 - bbox[1] - 5
d.text((x,y), text, font=font, fill=(245,197,24,255))
# small label
try:
    font2 = ImageFont.truetype('arialbd.ttf', 26)
except:
    font2 = ImageFont.load_default()
t2 = 'BOSS'
bb2 = d.textbbox((0,0), t2, font=font2)
w2 = bb2[2]-bb2[0]
d.text(((size-w2)/2, 192), t2, font=font2, fill=(245,197,24,255))
img.save('logo.png')
print('logo ok')
