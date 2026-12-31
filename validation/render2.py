import sys
from PIL import Image, ImageDraw, ImageFont
from netlist import PINS, ROT
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
DEF={'res':{0:(36,40),3:(36,76)},'cap':{0:(24,8),3:(24,56)},'voltage':{0:(24,16),3:(24,96)},'ind':{0:(36,40),3:(36,76)},'OpAmps\\\\opamp':{0:(0,32)}}
def render(fn,out,sc=0.55):
    W=[];F=[];S=[];T=[];RC=[]
    for L in open(fn,newline='').read().split('\r\n'):
        t=L.split(' ')
        if t[0]=='WIRE': W.append(((int(t[1]),int(t[2])),(int(t[3]),int(t[4]))))
        elif t[0]=='FLAG': F.append(((int(t[1]),int(t[2])),t[3]))
        elif t[0]=='SYMBOL': S.append({'kind':t[1],'x':int(t[2]),'y':int(t[3]),'rot':t[4],'win':{},'attr':{}})
        elif t[0]=='WINDOW': S[-1]['win'][int(t[1])]=(int(t[2]),int(t[3]),t[4])
        elif L.startswith('SYMATTR '): S[-1]['attr'][t[1]]=L.split(' ',2)[2]
        elif t[0]=='RECTANGLE': RC.append(tuple(int(v) for v in t[2:6]))
        elif t[0]=='TEXT': T.append((int(t[1]),int(t[2]),int(t[4]),' '.join(t[5:])))
    xs=[p[0] for w in W for p in w]+[r[0] for r in RC]+[r[2] for r in RC]; ys=[p[1] for w in W for p in w]+[r[1] for r in RC]+[r[3] for r in RC]+[t[1] for t in T]
    x0,y0=min(xs)-40,min(ys)-60; X1,Y1=max(xs)+400,max(ys)+200
    im=Image.new('RGB',(int((X1-x0)*sc),int((Y1-y0)*sc)),'white'); d=ImageDraw.Draw(im)
    P=lambda p:((p[0]-x0)*sc,(p[1]-y0)*sc)
    f2=ImageFont.truetype(FONT,int(18*sc)); f3=ImageFont.truetype(FONT,int(26*sc))
    for r in RC: d.rectangle([P(r[:2]),P(r[2:])],outline=(120,120,120),width=1)
    for a,b in W: d.line([P(a),P(b)],fill=(0,0,190),width=2)
    for s in S:
        ps=[tuple(p+q for p,q in zip((s['x'],s['y']),ROT[s['rot']](*pp))) for pp in PINS[s['kind']]]
        if s['kind'] in('res','cap'):
            a,b=P(ps[0]),P(ps[1]); col=(170,0,0) if s['kind']=='res' else (0,120,0); d.line([a,b],fill=col,width=2)
            mx,my=(a[0]+b[0])/2,(a[1]+b[1])/2; hz=abs(a[0]-b[0])>1
            d.rectangle([mx-(14 if hz else 5),my-(5 if hz else 14),mx+(14 if hz else 5),my+(5 if hz else 14)],outline=col,fill='white',width=2)
            name,val=s['attr'].get('InstName',''),s['attr'].get('Value','')
            if hz:
                for txt,dy in ((name,-34),(val,22)):
                    w=d.textlength(txt,font=f2); d.text((mx-w/2,my+dy*sc-8*sc),txt,fill=col,font=f2)
            else:
                for k,txt in ((0,name),(3,val)):
                    wx,wy,just=s['win'].get(k,(*DEF[s['kind']][k],'Left'))
                    px,py=P((s['x']+wx,s['y']+wy)); w=d.textlength(txt,font=f2)
                    d.text((px-w if just=='Right' else px,py-9*sc),txt,fill=col,font=f2)
        elif 'opamp' in s['kind']:
            x,y=s['x'],s['y']; d.polygon([P((x-32,y+32)),P((x+32,y+64)),P((x-32,y+96))],outline='black',width=2)
            q=P((x,y+32)); d.text((q[0],q[1]-9*0.55),s['attr'].get('InstName',''),fill='black',font=f2)
        else:
            a,b=P(ps[0]),P(ps[1]); d.ellipse([a[0]-12,(a[1]+b[1])/2-12,a[0]+12,(a[1]+b[1])/2+12],outline='black',width=2); d.line([a,b],fill='black')
            d.text((a[0]+16,a[1]+4),s['attr'].get('Value',''),fill='black',font=f2)
    for p,n in F:
        q=P(p); d.text((q[0]+4,q[1]+2),'GND' if n=='0' else n,fill=(210,110,0),font=f2)
    for x,y,sz,t in T:
        col=(0,0,0) if t.startswith('!') else (0,0,200); fnt=f3 if sz==3 else f2
        for i,l in enumerate(t[1:].split('\\n')): d.text(P((x,y-10+i*29)),l,fill=col,font=fnt)
    im.save(out)
for fn in sys.argv[1:]: render(fn, fn.replace('.asc', '_preview.png'))
