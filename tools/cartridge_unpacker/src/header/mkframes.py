import asyncio,base64,io,lzma,sys
from PIL import Image
from playwright.async_api import async_playwright
FPS=8;DUR=8;S=0.56
async def grab():
    out=[]
    async with async_playwright() as p:
        b=await p.chromium.launch();pg=await b.new_page(viewport={'width':1000,'height':260})
        await pg.goto('file:///home/claude/pcunp/logo90.html');await pg.wait_for_function('window.ready')
        for i in range(FPS*DUR):
            d=await pg.evaluate(f'(window.variant="A",draw({i/FPS}),document.getElementById("c").toDataURL("image/png"))')
            out.append(Image.open(io.BytesIO(base64.b64decode(d.split(',')[1]))).convert('RGB'))
        await b.close()
    return out
raw=asyncio.run(grab())
BG=(0x1b,0x1c,0x21)
def comp(im):
    t=im.crop((0,0,600,260)); pc=im.crop((650,0,1000,260))
    tw,th=int(600*S),int(260*S); pw=int(350*S)
    c=Image.new('RGB',(tw+pw+10,th),BG)
    c.paste(t.resize((tw,th),Image.LANCZOS),(0,0)); c.paste(pc.resize((pw,th),Image.LANCZOS),(tw+10,0))
    return c
fr=[comp(i) for i in raw]
W,H=fr[0].size
H6=(H+5)//6*6
mont=Image.new('RGB',(W,H*8))
for k in range(8): mont.paste(fr[k*len(fr)//8],(0,k*H))
pal_img=mont.quantize(colors=96,method=Image.MEDIANCUT)
pal=pal_img.getpalette()[:96*3]
# bg index = nearest to BG
bgi=min(range(96),key=lambda i:sum((pal[i*3+j]-BG[j])**2 for j in range(3)))
def sixel(im):
    q=im.quantize(palette=pal_img,dither=Image.Dither.NONE)
    px=q.load(); out=[]
    out.append('"1;1;%d;%d'%(W,H))
    for i in range(96):
        r,g,b=pal[i*3:i*3+3]
        out.append('#%d;2;%d;%d;%d'%(i,round(r*100/255),round(g*100/255),round(b*100/255)) if i!=bgi else '#%d;2;@BG@'%i)
    for y0 in range(0,H,6):
        rows=min(6,H-y0); bands={}
        for x in range(W):
            for dy in range(rows):
                c=px[x,y0+dy]
                bands.setdefault(c,[0]*W)[x]|=1<<dy
        first=True
        for c,bits in bands.items():
            s=[]; prev=None; n=0
            for v in bits:
                ch=chr(63+v)
                if ch==prev: n+=1
                else:
                    if prev: s.append(('!%d%s'%(n,prev)) if n>3 else prev*n)
                    prev,n=ch,1
            # trim trailing empty
            if prev!='?': s.append(('!%d%s'%(n,prev)) if n>3 else prev*n)
            out.append(('' if first else '$')+'#%d'%c+''.join(s)); first=False
        out.append('-')
    return ''.join(out)
frames=[sixel(f) for f in fr]
raw_bytes='\x00'.join(frames).encode()
comp_b=lzma.compress(raw_bytes,preset=9|lzma.PRESET_EXTREME)
b64=base64.b64encode(comp_b).decode()
open('frames.b64','w').write('\n'.join(b64[i:i+100] for i in range(0,len(b64),100))+'\n')
fr[20].save('hdr_check.png')
print('size',W,H,'frames',len(frames),'raw',len(raw_bytes),'avg',len(raw_bytes)//len(frames),'xz',len(comp_b),'b64',len(b64),'bg',bgi)
