"""Plans cotés par niveau (SVG) depuis core/generated : python3 scripts/plans_svg.py -> docs/plans/*.svg"""
from commun import *
def plan(n):
    B=lire('core/data/building.json');E=B['enveloppe'];W,D=E['largeur'],E['profondeur'];K=100;mx,my=1.4,1.2
    N=lire('core/generated/navigation.json');P=[p for p in lire('core/generated/pieces.json')['pieces'] if p['niveau']==n];nv=next(x for x in lire('core/generated/niveaux.json')['niveaux'] if x['id']==n)
    X=lambda x:round((x+mx)*K,1);Y=lambda y:round((D-y+my)*K,1);o=[]
    def r(b,f,s='none',w=1,e=''): o.append(f'<rect x="{X(b[0])}" y="{Y(b[3])}" width="{round((b[2]-b[0])*K,1)}" height="{round((b[3]-b[1])*K,1)}" fill="{f}" stroke="{s}" stroke-width="{w}"{e}/>')
    def t(x,y,s,z=15,a='middle',c='#20302b',ro=0,g=400): o.append(f'<text x="{X(x)}" y="{Y(y)}" font-size="{z}" text-anchor="{a}" fill="{c}" font-weight="{g}"'+(f' transform="rotate({ro} {X(x)} {Y(y)})"' if ro else '')+f'>{s}</text>')
    def cote(x0,y0,x1,y1,s):
        o.append(f'<path d="M{X(x0)} {Y(y0)}L{X(x1)} {Y(y1)}" stroke="#a8552a" stroke-width="1.2" marker-start="url(#f)" marker-end="url(#f)"/>');v=x0==x1;t((x0+x1)/2-(.08 if v else 0),(y0+y1)/2+(0 if v else .08),s,14,c='#a8552a',ro=-90 if v else 0)
    r((0,0,W,D),'#fff')
    for p in P:
        for q in p['rectangles']: r(q,'#f4efe6')
    for s in N['surfaces']:
        if s['type']=='rampe' and n in('n2','combles'):
            for m in lire('core/generated/escaliers.json')['escaliers'][0]['marches']: r((m['x0'],3.64,m['x1'],4.49),'none','#9a8f80',.8)
    for q in N['obstacles']:
        if q['niveau']!=n: continue
        mur=q['classe'] in('mur-exterieur','cloison');r(q['boite'],'#33473e' if mur else '#d9cdb8','none' if mur else '#a99c85')
    for d in N['portes']:
        if d['objet'].startswith(n+'-'): r(d['boite'],'#f0b98a')
    for k,q in B['ouvertures'].items():
        if q['niveau']!=n or q['mur']=='toiture': continue
        a,b,z0,z1=q['rect'];e=E['epaisseur_murs'];r({'sud':(a,0,b,e),'nord':(a,D-e,b,D),'est':(W-e,a,W,b),'ouest':(0,a,e,b)}[q['mur']],'#bfe0ea','#33473e',1.5);s=f'{b-a:.2f} × {z1-z0:.2f}'
        if q['mur'] in('sud','nord'): t((a+b)/2,-.22 if q['mur']=='sud' else D+.1,s,12)
        else: t(W+.12,(a+b)/2,s,12,'start')
    for p in P:
        q=max(p['rectangles'],key=lambda q:(q[2]-q[0])*(q[3]-q[1]));cx,cy=(q[0]+q[2])/2,(q[1]+q[3])/2;t(cx,cy+.05,p['nom'],17,g=700);t(cx,cy-.18,f"{p['surface_m2']:.1f} m²"+(' au sol' if n=='combles' else ''),14);t(cx,cy-.38,f'{q[2]-q[0]:.2f} × {q[3]-q[1]:.2f} m',12,c='#4c5d56')
    cote(0,-.65,W,-.65,f'{W:.2f} m');cote(-.65,0,-.65,D,f'{D:.2f} m');t(0,D+.75,f"{nv['nom']} (sol à {nv['z_sol']:.2f} m)",21,'start',g=700);t(W+1.2,-.95,'Nord en haut. Ouvertures : largeur × hauteur.',12,'end','#4c5d56')
    w,h=(W+2*mx)*K,(D+2*my)*K
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} {h:.0f}" font-family="system-ui,sans-serif"><defs><marker id="f" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="7" markerHeight="7"><path d="M1 9L9 1" stroke="#a8552a" stroke-width="1.6"/></marker></defs><rect width="100%" height="100%" fill="#faf8f3"/>'+''.join(o)+'</svg>'
if __name__=='__main__':
    os.makedirs(R+'docs/plans',exist_ok=True)
    for n in('rdc','n1','n2','combles'): open(R+f'docs/plans/plan-{n}.svg','w').write(plan(n))
    print('4 plans')
