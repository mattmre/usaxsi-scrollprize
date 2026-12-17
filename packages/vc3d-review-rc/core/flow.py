"""Estimate local material orientation without following an intensity maximum."""
import numpy as np
from scipy.ndimage import gaussian_filter as smooth
def tensor(rows,x=7.,y=8.,kernel=(1.2,.85),mode='normal'):
    im=(rows[:,0].astype(float)*2+rows[:,1]+rows[:,2])/4
    s=(0,*kernel)
    xu=smooth(im,s,order=(0,1,0))
    xd=smooth(im,s,order=(0,0,1))
    jxx,jdd,jxd=(smooth(a,(0,x,y))for a in (xu*xu,xd*xd,xu*xd))
    if mode=='ls':r=-jxd/(jdd+1.e-6)
    elif mode=='normal':
        delta=jdd-jxx
        r=-2*jxd/np.maximum(1.e-7,delta+np.hypot(delta,2*jxd))
    else:raise ValueError('bad method')
    return np.clip(r,-.8,.8)
def sample(a,p):
    d=np.clip(p+80.,0.,159.9999999)
    lo=d.astype('int64')
    i=np.arange(len(a))[:,None]
    return a[i,lo]+(a[i,lo+1]-a[i,lo])*(d-lo)
def integrate(u,start):
    n,length,w=u.shape
    out=np.empty((length,)+start.shape,float)
    out[0]=start
    for i in range(1,length):
        p=out[i-1]
        s=sample(u[:,i-1],p)
        t=sample(u[:,i],p+s)
        out[i]=np.clip(p+.5*(s+t),-80,80)
    return out.transpose(1,0,2)
def bridge(u,start,end):
    t=np.linspace(0.,1.,u.shape[1])[None,:,None]
    p=integrate(u,start)
    q=integrate(-u[:,::-1],end)[:,::-1]
    return p,q,(1-t)*p+t*q
def chord(length,start,end):
    t=np.linspace(0.,1.,length)[None,:,None]
    return start[:,None]*(1-t)+t*end[:,None]


