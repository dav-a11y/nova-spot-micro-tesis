"""Genera un QR escaneable con título debajo. Uso: hacer_qr.py URL TITULO SALIDA.png"""
import sys, qrcode
from PIL import Image, ImageDraw, ImageFont
url, titulo, salida = sys.argv[1:4]
qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_H, box_size=20, border=4)
qr.add_data(url); qr.make(fit=True)
img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
w, h = img.size
lienzo = Image.new("RGB", (w, h + 160), "white"); lienzo.paste(img, (0, 0))
d = ImageDraw.Draw(lienzo)
def f(t): return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if t else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 52 if t else 26)
for txt, y, fn in ((titulo, h - 10, f(True)), (url.replace("https://", ""), h + 70, f(False))):
    tw = d.textlength(txt, font=fn); d.text(((w - tw) / 2, y), txt, fill="black", font=fn)
lienzo.save(salida); print(salida, lienzo.size)
