# SPDX-License-Identifier: GPL-3.0-or-later
"""Overlay independently animated test props on the market's native pan.
Run in a replay working directory. The alpha masks are scoring data only."""
import numpy as np
import cv2 as cv
import sys
from pathlib import Path
from replay102 import frames

cv.setNumThreads(1)
def prop(kind):
    im=np.zeros((800,1280,4),np.uint8)
    def face(c,*points):
        cv.fillPoly(im,[np.array(points,np.int32)],tuple(bytes.fromhex(c))+(255,),lineType=cv.LINE_8)
    def bar(c,x,y,w,h):
        face(c,(x,y),(x+w,y),(x+w,y+h),(x,y+h))
    # Forearms, cuff and visible gloved hand.
    face('373f45',(575,810),(626,677),(778,569),(850,664),(820,825))
    face('61685b',(578,817),(630,680),(690,646),(721,720),(692,830))
    face('232528',(1200,820),(1018,635),(882,589),(824,669),(995,821))
    face('7b7662',(1174,820),(1010,653),(950,719),(1066,824))
    face('aa734b',(642,661),(686,568),(753,538),(847,594),(856,682),(776,753),(701,739))
    for j in range(4):
        y=585+28*j
        face('412e32',(657,y+56),(701,y),(774,y-23),(788,y-10),(714,y+14),(670,y+62))
    if kind=='pistol':
        face('1b1b20',(688,470),(748,451),(895,533),(901,607),(852,696),(782,681),(770,608),(699,559))
        face('545b64',(690,465),(740,447),(881,521),(789,548))
        face('393d48',(690,465),(789,548),(790,611),(690,550))
        for x in range(744,784,7):bar('202833',x,515+(x-744)//2,3,44)
        face('10131d',(786,548),(885,517),(896,598),(790,617))
        bar('222732',708,435,10,26)
        bar('efa44e',711,438,5,9)
        for x,y in [(785,520),(844,502)]:
            bar('1a1e22',x,y,20,27)
            bar('e3dcb6',x+6,y+5,7,5)
    else:
        face('17191e',(670,459),(710,435),(1154,711),(1208,831),(914,827),(725,581))
        face('555d5d',(670,459),(710,435),(1144,692),(1011,750))
        face('262731',(670,459),(1005,735),(978,792),(699,564))
        for j in range(13):
            x=715+j*16
            y=477+j*12
            face('0c1115',(x,y),(x+31,y-18),(x+40,y-12),(x+8,y+7))
        for x in (677,704):bar('191a21',x,416,6,36)
        bar('151518',692,426,4,26)
        bar('222526',677,445,38,10)
        for x in (824,935):bar('232431',x,475,18,119)
        bar('232431',832,464,112,17)
        bar('181c21',833,573,112,37)
        bar('fc6431',884,524,5,4)
        face('905936',(1023,683),(1119,679),(1260,820),(1061,837))
    return im

def draw(input_path,folder,kind,hz,count):
    im=prop(kind)
    src=frames(input_path)
    with open(folder/(kind+str(hz)+'.raw'),'wb') as rgb,open(folder/(kind+str(hz)+'.alpha'),'wb') as mask:
        for i in range(min(count,len(src))):
            # Dead still, breathing, short kick and recovery, then return to rest.
            t=i*90/hz
            j=max(0.,t-12.)
            kick=max(0,min((t-24.)/3.,(37.-t)/10.,1.))
            M=cv.getRotationMatrix2D((911.,670.),-3.6*kick,1.)
            M[:,2]+=[6*np.sin(j*.16),3*np.sin(j*.22)-9*kick]
            layer=cv.warpAffine(im,M,(1280,800))
            a=layer[:,:,3].astype(np.uint16)
            base=src[i].copy()
            base[:,:,:3]=np.minimum(255,layer[:,:,:3]+(base[:,:,:3].astype(np.uint16)*(255-a[:,:,None])+127)//255)
            base.tofile(rgb)
            layer[:,:,3].tofile(mask)

if __name__=='__main__':
    draw(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3],int(sys.argv[4]),int(sys.argv[5]))
