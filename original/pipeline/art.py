import cairocffi as c,math,random
for n,(sky,sun,L) in enumerate([(('#efe3d0','#e8c9a4'),'#d9713c',['#c9b39a','#97a39a','#5d7068','#2f423d']),(('#e9ebe6','#cfd8d6'),'#f6efe2',['#a9bab9','#7b9394','#4b6466','#22373b']),(('#f1e7da','#e9dccb'),'#c98a4b',['#d9b795','#b9825b','#7c4f3b','#3c2f2c'])],1):
    s=c.ImageSurface(c.FORMAT_RGB24,512,384);x=c.Context(s);h=lambda q:[int(q[i:i+2],16)/255 for i in(1,3,5)]
    g=c.LinearGradient(0,0,0,384);g.add_color_stop_rgb(0,*h(sky[0]));g.add_color_stop_rgb(1,*h(sky[1]));x.set_source(g);x.paint()
    random.seed(n*7);x.arc(140+n*90,110,34,0,7);x.set_source_rgb(*h(sun));x.fill()
    for i,col in enumerate(L):
        b=170+i*52;x.move_to(-5,400);p=[random.uniform(0,6) for _ in range(5)]
        for u in range(-5,520,4):
            y=b+(46-6*i)*(.6*math.sin(u/90+p[0])+.35*abs(math.sin(u/37+p[1]))*-1.4+.12*math.sin(u/13+p[2]));x.line_to(u,y)
        x.line_to(520,400);x.set_source_rgb(*h(col));x.fill()
    s.write_to_png(f'art{n}.png')
