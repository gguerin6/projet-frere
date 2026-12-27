import sys,json,time,mimetypes,os
from playwright.sync_api import sync_playwright
# usage: shot.py '[["nom","js"],...]' largeur hauteur mobile
S=json.loads(sys.argv[1]);w,h=int(sys.argv[2]),int(sys.argv[3]);mob=len(sys.argv)>4
def route(r):
    u=r.request.url
    if 'jsdelivr' in u: p='/home/claude/w/three/'+u.split('three@0.170.0/')[1]
    elif 'local.test' in u: p='/home/claude/w/site/'+(u.split('local.test/')[1] or 'index.html')
    else: return r.abort()
    r.fulfill(path=p,content_type=mimetypes.guess_type(p)[0] or 'application/octet-stream') if os.path.exists(p) else r.fulfill(status=404)
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    c=b.new_context(viewport=dict(width=w,height=h),device_scale_factor=1,has_touch=mob,is_mobile=mob);p=c.new_page()
    p.on('console',lambda m:print('C',m.text[:400]) if m.type in('error','warning') and 'GPU stall' not in m.text and 'ReadPixels' not in m.text else None);p.on('pageerror',lambda e:print('ERR',str(e)[:600]))
    p.add_init_script("window.__fige=true");p.route('**/*',route);t=time.time();p.goto('https://local.test/',timeout=120000)
    p.wait_for_function('window.V&&!document.getElementById("load")',timeout=400000);print('chargé',round(time.time()-t))
    for n,js in S:
        r=p.evaluate("(js)=>{const o=(0,eval)('(()=>{'+js+'})()');for(let i=0;i<60;i++)V.pas(.05,i*50);V.R.render(V.S,V.cam);return o??[V.R.info.render.calls,V.R.info.render.triangles]}",js);print(n,json.dumps(r)[:900]);p.screenshot(path=f'pv/s_{n}.jpg',type='jpeg',quality=88,timeout=120000)
    b.close()
