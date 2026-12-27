"""Original synthetic surface images and exact defect masks; no external data."""
import cv2
import numpy as np

SIZE=64


def generate(seed=42,counts=(300,90,120),prevalences=(.7,.5,.5)):
    rng=np.random.default_rng(seed)
    yy,xx=np.mgrid[:SIZE,:SIZE]
    splits=[]
    for cohort,(count,prevalence) in enumerate(zip(counts,prevalences)):
        images,masks,labels=[],[],[]
        for _ in range(count):
            # Artificial later-batch lighting drift and texture. Four dark
            # rivet-like markers are valid product features, not defects.
            gray=(.58+.045*cohort+rng.uniform(-.08,.08)
                  +rng.uniform(-.0015,.0015)*(xx-32)
                  +rng.uniform(-.0015,.0015)*(yy-32)
                  +rng.normal(0,.025,(SIZE,SIZE))).astype(np.float32)
            for center in ((10,10),(54,10),(10,54),(54,54)):
                cv2.circle(gray,center,3,.21,-1)
            mask=np.zeros((SIZE,SIZE),np.uint8)
            defect=rng.random()<prevalence
            if defect:
                cx,cy=rng.integers(15,49,2)
                if rng.random()<.65:
                    end=(int(np.clip(cx+rng.integers(-13,14),6,57)),
                         int(np.clip(cy+rng.integers(-13,14),6,57)))
                    cv2.line(mask,(int(cx),int(cy)),end,1,int(rng.integers(1,4)))
                else:
                    cv2.circle(mask,(int(cx),int(cy)),int(rng.integers(3,7)),1,-1)
                # Both dark scratches and bright surface blemishes.
                gray[mask==1]+=rng.choice([-1.,1.])*rng.uniform(.13,.35)
            images.append(np.clip(gray,0,1)[None])
            masks.append(mask[None].astype(np.float32))
            labels.append(int(defect))
        splits.append((np.stack(images),np.stack(masks),np.asarray(labels)))
    return splits
