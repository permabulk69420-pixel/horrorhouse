from PIL import Image, ImageDraw

im = Image.new("RGB", (1024, 1024), "#121a21")
d = ImageDraw.Draw(im)
g = "#dfa760"
d.ellipse((152, 152, 872, 872), fill="#d99545", outline="#fae5a5", width=18)
d.ellipse((85, 122, 852, 772), fill="#f9cd75")
d.polygon([(96, 881), (96, 557), (306, 356), (483, 506), (723, 420), (889, 511), (914, 881)], "#10141b")
d.polygon([(482, 470), (663, 118), (850, 465)], "#10141b")
d.line([(143, 561), (304, 395), (464, 561)], g, 17)
d.line([(526, 503), (665, 458), (837, 503)], g, 17)
d.ellipse((256, 507, 349, 603), fill=g)
d.line([(302, 482), (302, 616)], "#10141b", 14)
d.line([(252, 555), (352, 555)], "#10141b", 14)
for x in [232, 329, 556, 655, 754]:
    y = 535 if x > 500 else 657
    d.rectangle((x, y, x + 52, y + 126), g)
    d.line([(x, y + 55), (x + 52, y + 55)], "#10141b", 11)
d.line([(164, 857), (865, 857)], g, 10)
im.resize((432, 432), Image.Resampling.LANCZOS).save("art/icon.png")
