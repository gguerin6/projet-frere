import numpy as np
from scipy.optimize import least_squares
from pyproj import Transformer
T=Transformer.from_crs(4326,2154,always_xy=True).transform
P0=(1017676.47,6340437.97)
def loc(lat,lon): x,y=T(lon,lat);return x-P0[0],y-P0[1]
c1=loc(44.091018,6.9687112);c2=loc(44.0910211,6.9688417);c3=loc(44.0912126,6.9688078)
import math
conv=(6.9687-3)*math.sin(math.radians(46.5)) # convergence des méridiens Lambert 93
print(c1,c2,c3,'conv',conv)
def rays(px,h,p,fov):
    px=np.atleast_2d(px).astype(float);f=454/np.tan(np.radians(fov)/2)
    u=(px[:,0]-605.5)/f;v=(454-px[:,1])/f
    p=np.radians(p);h=np.radians(h-0)
    F=np.array([math.sin(h)*math.cos(p),math.cos(h)*math.cos(p),math.sin(p)]);R=np.array([math.cos(h),-math.sin(h),0]);Uu=np.cross(R,F)
    d=F+u[:,None]*R+v[:,None]*Uu;return d/np.linalg.norm(d,axis=1)[:,None]
IM=dict(A=(0,345,12,75),B=(0,333,18,90),C=(1,318,16,80),D=(2,200,5,90))
# ancres LiDAR (x,y,z-1500) : bords de toit
SW,AP,SE,NE,AN,NW=(-10.05,-.40,59.35),(-4.05,-.2,61.85),(2.05,.02,59.4),(2.0,8.15,59.35),(-4.1,8.3,61.9),(-9.9,8.3,59.35)
obs=[('A',(465,155),SW),('B',(585,285),SW),('B',(815,112),AP),('C',(427,357),SW),('C',(547,213),AP),('C',(757,180),SE),('C',(880,335),NE),('D',(585,330),NE),('D',(941,217),AN),('D',(1162,408),NW)]
obs+=[('D',(533,640),(1.3,7.2,53.0)) ] if 0 else []
def cams(q): return [(c[0]+q[4*i],c[1]+q[4*i+1],[52.9,52.9,57.7][i]+q[4*i+2],q[4*i+3]) for i,c in enumerate((c1,c2,c3))]
def res(q):
    C=cams(q);r=[]
    for im,px,X in obs:
        i,h,p,f=IM[im];c=C[i];d=rays(px,h+c[3]*1-conv*-1*0+0,p,f)[0];e=np.array(X)-c[:3];n=np.linalg.norm(e);r+=list((d-e/n)*n)
    w=np.array([.7,.7,.7,.15]*3);return np.r_[r,q*w*.35]
q=least_squares(res,np.zeros(12)).x
print('cam',np.round(q.reshape(3,4),2));print('résidus',np.round(res(q)[:3*len(obs)].reshape(-1,3),2))
C=cams(q)
# plan façade sud : passe par y=y0+.036*(x)
def S(im,px,y0=.62,s=.036):
    i,h,p,f=IM[im];c=C[i];d=rays(px,h+c[3],p,f);t=(y0+s*c[0]-c[1])/(d[:,1]-s*d[:,0]);return np.round(np.array(c[:3])+d*t[:,None],2)[:,[0,2]]
if __name__=='__main__':
    for n,a in dict(coinSO=[(632,300)],coinSE=[(1165,150)],F1=[(688,303),(737,345)],F2=[(811,260),(879,318)],F3=[(970,205),(1055,273)],D1=[(690,410),(752,480)],D2=[(833,388),(905,480)],D3=[(1015,355),(1105,450)],luc=[(810,178),(838,206)],bardG=[(630,298)],bardD=[(1150,135)]).items(): print('B',n,S('B',a).tolist())
    for n,a in dict(coinSO=[(456,372)],coinSE=[(724,240),(738,520),(740,665)],F1=[(485,370),(510,408)],F2=[(546,338),(579,384)],F3=[(627,296),(667,352)],D1=[(478,460),(503,497)],D2=[(549,443),(577,505)],D3=[(633,420),(670,490)],luc=[(554,264),(567,287)],gar=[(612,548),(693,667)],gar2=[(745,527),(890,677)],gar3=[(902,503),(1158,698)],terr=[(740,517),(1140,475)]).items(): print('C',n,S('C',a).tolist())
    for n,a in dict(coin=[(537,430),(1088,420)],porte=[(711,433),(829,590)],fen=[(894,445),(935,515)]).items():print('D',n,S('D',a,7.75).tolist())
    i,h,p,f=IM['D'];c=C[2];d=rays([(592,445),(612,520),(580,620),(600,735),(615,640),(632,745)],h+c[3],p,f);t=(1.05-c[0])/d[:,0];print('D est (y,z)',np.round(np.array(c[:3])+d*t[:,None],2)[:,1:].tolist())
    i,h,p,f=IM['C'];c=C[1];d=rays([(815,347),(831,393),(820,455),(836,490),(843,455),(851,487)],h+c[3],p,f);t=(1.05-c[0])/d[:,0];print('C est (y,z)',np.round(np.array(c[:3])+d*t[:,None],2)[:,1:].tolist())
