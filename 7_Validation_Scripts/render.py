import sys
from PIL import Image,ImageDraw
from ascheck import parse
def render(fn,out):
    W,F,S,T=parse(fn)
    xs=[p[0] for w in W for p in w]+[q[0] for s in S for q in s['pins']]; ys=[p[1] for w in W for p in w]+[q[1] for s in S for q in s['pins']]
    x0,y0=min(xs)-60,min(ys)-60; sc=1.2
    im=Image.new('RGB',(int((max(xs)-x0+120)*sc),int((max(ys)-y0+120)*sc)),'white'); d=ImageDraw.Draw(im)
    P=lambda p:((p[0]-x0)*sc,(p[1]-y0)*sc)
    for a,b in W: d.line([P(a),P(b)],fill=(0,0,180),width=2)
    for s in S:
        ps=s['pins']
        if s['kind'] in('res','cap'):
            a,b=P(ps[0]),P(ps[1]); mx,my=(a[0]+b[0])/2,(a[1]+b[1])/2
            col=(160,0,0) if s['kind']=='res' else (0,120,0)
            d.line([a,b],fill=col,width=2)
            if abs(a[0]-b[0])>1: d.rectangle([mx-22,my-7,mx+22,my+7],outline=col,fill='white',width=2)
            else: d.rectangle([mx-7,my-22,mx+7,my+22],outline=col,fill='white',width=2)
            d.text((mx+10,my-20),f"{s['name']} {s.get('val','')}",fill=col)
        elif 'opamp' in s['kind']:
            x,y=s['x'],s['y']; d.polygon([P((x-32,y+32)),P((x+32,y+64)),P((x-32,y+96))],outline='black',width=2)
            d.text(P((x-26,y+40)),'-',fill='black'); d.text(P((x-26,y+72)),'+',fill='black'); d.text(P((x-10,y+20)),s['name'],fill='black')
        else:
            a,b=P(ps[0]),P(ps[1]); d.ellipse([a[0]-15,(a[1]+b[1])/2-15,a[0]+15,(a[1]+b[1])/2+15],outline='black',width=2); d.line([a,b],fill='black')
        for p in ps: q=P(p); d.ellipse([q[0]-3,q[1]-3,q[0]+3,q[1]+3],fill='red')
    for p,n in F:
        q=P(p); d.text((q[0]+4,q[1]+2),'GND' if n=='0' else n,fill=(200,100,0))
    im.save(out)
for fn in sys.argv[1:]: render(fn,fn.replace('.asc','.png'))
