from scene import *
import time
sel=sys.argv[1] if len(sys.argv)>1 else 'GABC'
n=0;fs=[]
for z in sel.replace('X','').replace('P',''):
    for i,(nm,p,q) in enumerate(VIEWS[z]):
        if len(sys.argv)>2 and i>int(sys.argv[2]): continue
        t=time.time();f=f'/home/claude/w/pv/{z}{i}.jpg';shot(f,(p[0],p[1],ZH[z]+p[2]+1.62),(q[0],q[1],ZH[z]+q[2]),82,40,(720,460));print(nm,round(time.time()-t));fs.append(f)
if 'X' in sel:
    for nm,p,q in(('x1',(13.5,-11,2.6),(6.5,0,5.6)),('x2',(-7,16,13),(5,3.5,6)),('x3',(12,4.5,4.4),(5,-14,4))): f=f'/home/claude/w/pv/{nm}.jpg';shot(f,p,q,60 if nm!='x3' else 80,24,(720,460),0 if nm!='x3' else 1);fs.append(f)
if 'P' in sel:
    sys.path.insert(0,'/home/claude/b');os.chdir('/home/claude/b');import fit;os.chdir('/home/claude/w')
    for im in 'CD':
        i,h_,p_,f_=fit.IM[im];c=fit.C[i];d=fit.rays([(605.5,454)],h_+c[3],p_,f_)[0]
        e=math.atan(.036);ox,oy=-9.05,.62+.036*-9.05
        T=lambda x,y,z:((x-ox)*math.cos(e)+(y-oy)*math.sin(e),-(x-ox)*math.sin(e)+(y-oy)*math.cos(e),z-50.2)
        a=T(*c[:3]);b=T(*(np.array(c[:3])+d));f=f'pv/pano{im}.jpg'
        cam=2*math.degrees(math.atan(math.tan(math.radians(f_)/2)*1211/908));shot(f,a,b,cam,24,(1211,908),0)
        s=1
s=Image.new('RGB',(1440,460*((len(fs)+1)//2)))
for i,f in enumerate(fs): s.paste(Image.open(f),(i%2*720,i//2*460))
s.save('/home/claude/w/pv/all.jpg',quality=88)
