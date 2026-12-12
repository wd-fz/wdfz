"""Small numpy rasterizers: silhouettes and z-buffers for orthographic views."""
import numpy as np
import cv2



import ctypes as c
from pathlib import Path
import os
lib=c.CDLL(os.getenv("APPROVED_RASTER_LIB", str(Path(__file__).parent/"_fast.so")))
lib.rasterize.restype=None
def ptr(a): return a.ctypes.data_as(c.c_void_p)
def silhouette(uv,tris,shape,sub=4):
    h,w=map(int,shape)
    img=np.zeros((h*sub,w*sub), np.uint8)
    u=np.ascontiguousarray(uv*sub,np.float64)
    t=np.ascontiguousarray(tris,np.int32)
    lib.rasterize(ptr(u),None,ptr(t),len(t),h*sub,w*sub,None,None,None,ptr(img))
    if sub==1: return img
    return cv2.resize(img,(w,h),interpolation=cv2.INTER_AREA)
def zbuffer(uv,depth,tris,shape,attr=None):
    h,w=map(int,shape)
    z=np.full(shape,np.inf,np.float32)
    f=np.full(shape,-1,np.int32)
    b=np.zeros((*shape,3),np.float32)
    u=np.ascontiguousarray(uv,np.float64)
    t=np.ascontiguousarray(tris,np.int32)
    dd=np.ascontiguousarray(depth,np.float64)
    lib.rasterize(ptr(u),ptr(dd),ptr(t),len(t),h,w,ptr(z),ptr(f),ptr(b),None)
    return z,f,b
