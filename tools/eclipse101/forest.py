# SPDX-License-Identifier: GPL-3.0-or-later
"""Parallax, optional in-camera blur, thin strokes, stationary foreground and game overlay."""
import cv2 as cv,numpy as np,sys
cv.setNumThreads(2)
W,H=4000,1140
rng=np.random.default_rng(42)
def tex(far):
 a=np.zeros((H,W,4),np.uint8)
 if far:
  a[:]=[127,181,209,255]
  a[510:]=[105,125,50,255]
  path=np.array([[0,655],[1600,632],[2000,561],[2070,561],[1980,650],[2400,940],[2400,1140],[2140,1140],[1730,763],[0,732]])
  cv.fillPoly(a,[path],(219,180,129,255))
  for k in range(165):
   x=rng.integers(0,W);r=int(rng.uniform(3,10));y=int(505+rng.uniform(-29,48))
   c=tuple(int(x) for x in rng.uniform([54,44,31],[112,75,60]))+(255,)
   cv.line(a,(x,y),(x+r,0),c,r)
   for i in range(68):
    s=(int(rng.normal(x,104)),int(rng.normal(120,116)))
    cv.ellipse(a,s,(int(rng.uniform(8,50)),int(rng.uniform(4,26))),rng.uniform(-60,60),0,360,(int(rng.uniform(30,75)),int(rng.uniform(58,148)),int(rng.uniform(33,74)),255),-1)
  z=rng.normal(0,13,(H,W)).astype('f')
  for f in (3,10,50,120):
   z+=cv.resize(rng.normal(0,12,(H//f,W//f)).astype('f'),(W,H),interpolation=cv.INTER_CUBIC)
  a[:,:,:3]=np.clip(a[:,:,:3]+z[:,:,None],0,255)
 else:
  for i in range(7):
   cv.line(a,(0,621+i*8),(W,503+i*8),(167,115,89,255),3)
  for x in range(0,W,103):
   y=744-int(x*.03)
   cv.line(a,(x+4,y),(x,y-155),(83,52,30,255),10)
   cv.line(a,(x+6,y),(x+3,y-155),(223,199,147,255),2)
  for j in range(16500):
   x,y=rng.integers(0,W),rng.integers(745,1160)
   if 1700<x<2300 and y<1020: continue
   cv.line(a,(x,y),(x+rng.integers(-19,18),y-rng.integers(18,115)),(int(rng.uniform(54,151)),int(rng.uniform(71,161)),33,255),int(rng.uniform(1,5)))
  for x in (1320,1500,2550,2770):
   cv.line(a,(x,728),(x-28,0),(55,44,36,255),48)
   cv.line(a,(x+14,724),(x-15,0),(131,102,64,255),12)
   for i in range(260):
    s=(int(rng.normal(x,134)),int(rng.normal(120,136)))
    cv.line(a,s,(s[0]+rng.integers(-50,51),s[1]+rng.integers(-20,21)),(int(rng.uniform(19,80)),int(rng.uniform(40,120)),int(rng.uniform(16,54)),255),int(rng.integers(3,19)))
 return a
back=tex(True);front=tex(False)
y,x=np.ogrid[-400:400,-640:640];x=x.astype('f');y=y.astype('f')
hero=np.zeros((800,1280,4),np.uint8)
cv.ellipse(hero,(539,313),(51,63),0,0,360,(211,204,182,255),-1)
cv.fillPoly(hero,[np.array([[476,362],[611,356],[653,475],[602,507],[616,696],[585,795],[479,799],[442,721],[476,526],[420,460]])],(52,54,51,255))
for i in range(11):cv.line(hero,(462,409+17*i),(594,434+17*i),(99,77,52,255),2)
for i in (0,39):
 cv.line(hero,(433+i,587),(587+i,209),(39,25,24,255),13)
 cv.line(hero,(433+i,587),(587+i,209),(193,197,196,255),3)
 cv.line(hero,(552+i,245),(588+i,259),(22,18,18,255),8)
cv.putText(hero,'NORTH   *   87',(1020,91),0,.76,(244,248,255,255),2)
cv.circle(hero,(640,400),2,(255,255,255,255),-1)
m=hero[:,:,3]>0
for j in range(39):
 t=j-18
 def project(a,px):
  # Pitched camera yaw around a vertical in world space with closer fence.
  theta=.23
  r=px*t/775.;c=np.cos(r);s=np.sin(r);d=np.cos(theta);e=np.sin(theta)
  v=775*d-y*e
  z=775/((x*(-s)+v*c)*d+(775*e+y*d)*e)
  return cv.remap(a, (2000+(x*c+v*s)*z).astype('f'),(560+((775*e+y*d)*d-(-x*s+v*c)*e)*z).astype('f'),cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT)
 far=project(back,22); near=project(front,28)
 img=np.clip(far.astype('f')*(1-near[:,:,3,None]/255.)+near,0,255).astype('uint8')
 if '--shutter' in sys.argv:img=cv.blur(img,(9,1))
 img[m]=hero[m]
 img.tofile(sys.stdout.buffer)
