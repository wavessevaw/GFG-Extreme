"""Analytic wood grain, twill and brushed-metal targets with matched shutter times."""
import numpy as np
from PIL import Image

def frame(width, tick):
    height=width*5//8
    accum=np.zeros((height,width,3),np.float32)
    for dy in (.25,.75):
        for dx in (.25,.75):
            y=(np.arange(height,dtype=np.float32)[:,None]+dy)*800/height+.24*tick
            x=(np.arange(width,dtype=np.float32)[None,:]+dx)*1280/width+.68*tick
            grain=np.sin(.61*x+.045*y+2.6*np.sin(.018*y)+1.2*np.sin(.031*x+.011*y))
            wood=.56+.12*grain+.075*np.sin(2.1*x+.19*y+.7*grain)
            warp=np.cos(1.05*x+.045*y);weft=np.cos(1.26*y+.074*x)
            twill=.48+.16*warp+.13*weft+.14*warp*weft+.04*np.sin(2.10*x+.09*y)
            metal=.53+.07*np.sin(2.1*y+.092*x)+.075*np.sin(1.65*y+.052*x)+.09*np.cos(.011*x)
            for value,color,start,end in [(wood,[1,.65,.41],0,width//3),
                                        (twill,[.63,.8,1],width//3,2*width//3),
                                        (metal,[.93,.96,1],2*width//3,width)]:
                accum[:,start:end]+=value[:,start:end,None]*np.array(color,dtype=np.float32)
    return Image.fromarray(np.uint8(np.rint(np.clip(accum*.25,0,1)*255)))
