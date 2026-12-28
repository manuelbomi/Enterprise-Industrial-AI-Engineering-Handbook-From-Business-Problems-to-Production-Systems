"""Transparent symmetric per-row quantization and 4-bit packing illustration.

Not NF4, bitsandbytes, QLoRA training or optimized inference kernels.
Measure actual numerical agreement and storage (including scales), not
invented throughput or model-quality claims.
"""
from __future__ import annotations
import json
import numpy as np


def quantize(weights,bits):
    w=np.asarray(weights,dtype=np.float32)
    if w.ndim!=2 or not w.size or not np.isfinite(w).all() or bits not in (4,8):
        raise ValueError("Finite weight matrix and 4/8 bits required")
    qmax=(2**(bits-1))-1
    maximum=abs(w).max(axis=1,keepdims=True)
    scales=np.where(maximum>0,maximum/qmax,1.).astype(np.float32)
    codes=np.clip(np.rint(w/scales),-qmax,qmax).astype(np.int8)
    if bits==8:
        return codes,scales,w.shape
    # Encode signed [-7,7] into unsigned [0,14]; pack two 4-bit codes into bytes.
    flat=(codes.ravel().astype(np.int16)+7).astype(np.uint8)
    if len(flat)%2: flat=np.append(flat,np.uint8(7))
    packed=(flat[::2]|(flat[1::2]<<4)).astype(np.uint8)
    return packed,scales,w.shape


def dequantize(payload,scales,shape,bits):
    if bits not in (4,8) or len(shape)!=2 or not all(isinstance(x,int) and x>0 for x in shape):
        raise ValueError("Invalid shape or bit width")
    scales=np.asarray(scales)
    if scales.shape!=(shape[0],1) or not np.isfinite(scales).all() or (scales<=0).any():
        raise ValueError("Invalid quantizer scales")
    count=shape[0]*shape[1]
    if bits==8:
        if payload.dtype!=np.int8 or payload.shape!=shape or (payload==-128).any():
            raise ValueError("Invalid 8-bit codes")
        codes=payload
    else:
        if payload.dtype!=np.uint8 or payload.shape!=((count+1)//2,):
            raise ValueError("Invalid packed 4-bit codes")
        unpacked=np.empty(2*len(payload),dtype=np.int16)
        unpacked[::2]=payload&15; unpacked[1::2]=payload>>4
        if (unpacked==15).any(): raise ValueError("Invalid reserved code")
        codes=(unpacked[:count]-7).reshape(shape)
    return codes.astype(np.float32)*scales


def run():
    rng=np.random.default_rng(42)
    w=rng.normal(0,.2,size=(128,256)).astype(np.float32)
    x=np.random.default_rng(4242).normal(size=(256,256)).astype(np.float32)
    ref=x@w.T; results={}
    for bits in (8,4):
        q,s,shape=quantize(w,bits); decoded=dequantize(q,s,shape,bits)
        prediction=x@decoded.T
        stored=q.nbytes+s.nbytes
        results[str(bits)]={"weight_mse":float(np.mean((w-decoded)**2)),
            "max_absolute_logit_error":float(np.max(abs(ref-prediction))),
            "top1_agreement":float(np.mean(ref.argmax(1)==prediction.argmax(1))),
            "payload_bytes":q.nbytes,"scale_bytes":s.nbytes,"total_bytes":stored,
            "compression_ratio_vs_fp32":float(w.nbytes/stored)}
    return {"synthetic":True,"weight_shape":list(w.shape),"heldout_vectors":len(x),"seed":42,
            "fp32_bytes":w.nbytes,"quantization":results}


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
