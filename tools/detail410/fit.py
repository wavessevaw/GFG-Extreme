"""Fit phase-specific SDR luminance predictors from paired samples."""
import argparse
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from numpy.lib.stride_tricks import sliding_window_view

rng = np.random.default_rng(411)
gram = np.zeros((3,3,68,68))
rhs = np.zeros((3,3,68))
target_energy = np.zeros((3,3))

def accumulate(low, high):
    yy = rng.integers(6, high.shape[0]-6, 8000)
    xx = rng.integers(6, high.shape[1]-6, 8000)
    # Pixel centres in tenths of a source pixel, exact for 5:4.
    ix, fx = np.divmod(xx*8-1,10)
    iy, fy = np.divmod(yy*8-1,10)
    patch = sliding_window_view(low,(6,6))[iy-2,ix-2].copy()
    patch[fx>5] = patch[fx>5,:,::-1]
    patch[fy>5] = patch[fy>5,::-1,:]
    core = patch[:,1:5,1:5].copy()
    # Centred differences over the four pixels bracketing the output.
    gx = core[:,1:3,2:4]-core[:,1:3,0:2]
    gy = core[:,2:4,1:3]-core[:,0:2,1:3]
    xx2 = (gx*gx).sum((1,2))
    yy2 = (gy*gy).sum((1,2))
    norm = xx2+yy2+0.0025
    a = (xx2-yy2)/norm
    b = 2*(gx*gy).sum((1,2))/norm
    center = patch[:,2,2].copy()
    outer = patch.reshape(-1,36)-center[:,None]
    inner = core.reshape(-1,16)-center[:,None]
    design = np.column_stack((outer,inner*a[:,None],inner*b[:,None]))
    target = high[yy,xx]-center
    for j in range(3):
        for i in range(3):
            use=(np.minimum(fx,10-fx)==2*i+1)&(np.minimum(fy,10-fy)==2*j+1)
            x=design[use]
            gram[j,i]+=x.T@x
            rhs[j,i]+=x.T@target[use]
            target_energy[j,i]+=target[use]@target[use]

def resized(im, size, method):
    return np.asarray(im.resize(size,method),dtype=float)/255

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("photos",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--prefilter",type=float,default=0.0,help="additional native-domain Gaussian sigma for half of photo inputs")
    args=parser.parse_args()
    images=[Image.open(p).convert("L") for p in sorted(args.photos.glob("*.png"))]
    for k in range(180):
        if k%3:
            im=images[(k//3*2+k%3-1)%len(images)]
            size=5*rng.integers(40,76)
            high=resized(im,(size,size),Image.Resampling.LANCZOS)
            im=Image.fromarray(np.uint8(np.rint(high*255)))
            method=[Image.Resampling.LANCZOS,Image.Resampling.BICUBIC,Image.Resampling.BILINEAR][k%5%3]
            if k%2 and args.prefilter:
                im=im.filter(ImageFilter.GaussianBlur(args.prefilter))
            low=resized(im,(size*4//5,)*2,method)
        else:
            # Independently integrate an oriented texture in both footprints.
            angle=rng.uniform(0,np.pi)
            freq=rng.uniform(.025,.43)
            phase=rng.uniform(0,6.28)
            steep=rng.choice([1.,2.,6.])
            def raster(n):
                y,x=np.mgrid[:n,:n]
                value=0
                for oy in (.25,.75):
                    for ox in (.25,.75):
                        u=((x+ox)*np.cos(angle)+(y+oy)*np.sin(angle))*250/n
                        value+=.5+.42*np.tanh(steep*np.sin(2*np.pi*freq*u+phase))
                return np.rint(value*255/4)/255
            high,low=raster(250),raster(200)
        accumulate(low,high)
    for count,name in [(36,"linear"),(68,"steered")]:
        w=np.linalg.solve(gram[:,:,:count,:count]+.15*np.eye(count),rhs[:,:,:count,None])[...,0]
        np.save(args.output/name,w)
        if name=="steered":
            # Constrained second-moment calibration of the phase residual.
            # Only the component explained by LR samples is present at run time.
            base=np.zeros_like(w)
            for j in range(3):
                for i in range(3):
                    x,y=(2*i+1)*.1,(2*j+1)*.1
                    base[j,i,[14,15,20,21]]=[(1-x)*(1-y),x*(1-y),(1-x)*y,x*y]
            def quadratic(v):
                return np.einsum("...i,...ij,...j->...",v,gram,v)
            target=target_energy-2*(base*rhs).sum(-1)+quadratic(base)
            pred=quadratic(w-base)
            scale=np.minimum(np.sqrt(target/pred),1.5)
            np.save(args.output/"moment",base+(w-base)*scale[...,None])
            print("Phase residual scales",scale)
if __name__=="__main__":
    main()
