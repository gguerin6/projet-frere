import sys
from PIL import Image
f=[Image.open(f'pv/s_{n}.jpg') for n in sys.argv[2:]];c=int(sys.argv[1]);w,h=f[0].size
s=Image.new('RGB',(w*c,h*((len(f)+c-1)//c)));[s.paste(i,(k%c*w,k//c*h)) for k,i in enumerate(f)];s.save('pv/sheet.jpg',quality=88)
