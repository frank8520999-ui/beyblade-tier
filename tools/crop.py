import sys, os
from PIL import Image
src, dst = sys.argv[1], sys.argv[2]
# manual boxes for set photos (several beys in one picture): keep the top one
MANUAL = {"BX14": (100,35,285,232), "UX15": (90,30,295,245), "UX16": (110,70,270,225), "CX06": (95,40,285,235)}
SKIP = {"BX16","BX36","UX07","UX21"}  # unsure which bey in the set is the named one
for f in sorted(os.listdir(src)):
    if not f.endswith(".png"): continue
    code = f[:-4]
    if code in SKIP: continue
    im = Image.open(os.path.join(src,f)).convert("RGBA")
    bg = im.getpixel((2,2))
    if code in MANUAL:
        box = MANUAL[code]
    else:
        # starter photos: bey sits upper-left, launcher lower-right -> look only there
        reg = im.crop((0,0,int(im.width*.85),int(im.height*.74)))
        px = reg.load(); xs=[]; ys=[]
        for y in range(reg.height):
            for x in range(reg.width):
                p = px[x,y]
                if p[3] > 20 and sum(abs(p[i]-bg[i]) for i in range(3)) > 40:
                    xs.append(x); ys.append(y)
        l,t=min(xs),min(ys)
        # width from the upper part of the bey only (launcher hangs below-right)
        r=max(x for x,y in zip(xs,ys) if y<t+110)+1
        box=(l,t,r,t+int((r-l)*.92))
    l,t,r,b = box; s = max(r-l,b-t); cx=(l+r)/2; cy=(t+b)/2
    crop = im.crop((int(cx-s/2),int(cy-s/2),int(cx+s/2),int(cy+s/2)))
    # make background white-transparent: replace near-bg pixels with transparent
    crop = crop.resize((160,160), Image.LANCZOS)
    crop.save(os.path.join(dst, code.lower()+".webp"), "WEBP", quality=82)
    print(code, box)
