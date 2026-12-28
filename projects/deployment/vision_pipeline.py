"""CPU camera ingestion exercise: synthetic JPEG -> OpenCV -> advisory score.

No trained detector is claimed: a dark-region rule is the transparent baseline.
Replace it with the qualified detector of Volume 05 and a runtime adapter.
"""
from dataclasses import dataclass
import json
import time
import cv2
import numpy as np

@dataclass(frozen=True)
class Frame:
    camera:str
    sequence:int
    captured_at:float
    jpeg:bytes

class CameraPipeline:
    def __init__(self,allowed_cameras):
        self.cameras=set(allowed_cameras);self.last={}
    def inspect(self,frame,now):
        if (frame.camera not in self.cameras or type(frame.sequence) is not int
            or frame.sequence<0 or frame.sequence<=self.last.get(frame.camera,-1)
            or not 0<=now-frame.captured_at<=2 or len(frame.jpeg)>200_000):
            raise ValueError("untrusted, stale, duplicate or oversized frame")
        start=time.perf_counter_ns()
        # Fixed lab image size; production requires decode sandbox and input
        # dimension bounds before allocation to defend against decompression bombs.
        bgr=cv2.imdecode(np.frombuffer(frame.jpeg,np.uint8),cv2.IMREAD_COLOR)
        if bgr is None or bgr.shape!=(96,128,3):raise ValueError("wrong/corrupt image")
        decoded=time.perf_counter_ns()
        rgb=cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB)
        # Fixture region is a known part surface, not arbitrary video background.
        roi=rgb[12:84,16:112]
        score=float(np.mean(roi.mean(axis=2)<80))
        self.last[frame.camera]=frame.sequence
        finish=time.perf_counter_ns()
        return {"camera":frame.camera,"sequence":frame.sequence,"score":score,
                "review_recommended":score>.025,"decode_ms":(decoded-start)/1e6,
                "preprocess_score_ms":(finish-decoded)/1e6}


def fixture(defect,seed):
    r=np.random.default_rng(seed)
    image=np.clip(r.normal(180,8,(96,128,3)),0,255).astype(np.uint8)
    if defect:image[40:60,48:72]=25
    success,jpeg=cv2.imencode(".jpg",image)
    if not success:raise RuntimeError("encode failed")
    return jpeg.tobytes()


def run():
    from sklearn.metrics import precision_score,recall_score
    p=CameraPipeline(["line-1","line-2"]);results=[];truth=[]
    for i in range(100):
        defect=i%7==0;truth.append(defect)
        results.append(p.inspect(Frame("line-1" if i%2 else "line-2",i,100,fixture(defect,i)),100.1))
    decision=[r["review_recommended"] for r in results]
    return {"frames":len(results),"cv2":cv2.__version__,"precision":precision_score(truth,decision),
            "recall":recall_score(truth,decision),"decode_p95_ms":float(np.percentile([r["decode_ms"] for r in results],95)),
            "score_p95_ms":float(np.percentile([r["preprocess_score_ms"] for r in results],95)),
            "note":"Easy artificial defect; no real-camera accuracy claim."}
if __name__=="__main__":print(json.dumps(run(),indent=2))
