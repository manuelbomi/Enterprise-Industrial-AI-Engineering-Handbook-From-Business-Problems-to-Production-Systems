"""OpenCV planar measurement and synthetic camera calibration.

Generated pixels/correspondences only; no compliance or metrology claims.
Run: python -m projects.industrial_vision.geometry
"""
import json
import numpy as np
import cv2


def planar_measurement():
    # A reference square lies on the SAME plane as the measured part.
    # These four correspondences include perspective distortion.
    mm = np.float32([[0,0],[100,0],[100,80],[0,80]])
    px = np.float32([[35,30],[250,45],[232,205],[50,185]])
    H = cv2.getPerspectiveTransform(px,mm)
    forward = cv2.getPerspectiveTransform(mm,px)
    actual = np.float32([[[25,40],[75,40]]])   # true 50 mm test span
    observed = cv2.perspectiveTransform(actual,forward)
    recovered = cv2.perspectiveTransform(observed,H)
    measured = float(np.linalg.norm(recovered[0,1]-recovered[0,0]))
    pixel_distance = float(np.linalg.norm(observed[0,1]-observed[0,0]))
    return {"known_mm":50.,"measured_mm":measured,"raw_pixel_distance":pixel_distance}


def contour_measurement():
    # Orthographic illustration: verified scale is five pixels per mm.
    # Segmentation/calibration uncertainty must be part of real tolerance.
    image = np.zeros((160,160),np.uint8)
    cv2.circle(image,(80,80),40,255,-1)
    _,mask=cv2.threshold(image,127,255,cv2.THRESH_BINARY)
    contours,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    if len(contours)!=1:
        raise ValueError("Expected exactly one foreground part")
    _,radius=cv2.minEnclosingCircle(contours[0])
    return {"true_diameter_mm":16.,"measured_mm":float(2*radius/5),
            "scale_pixels_per_mm":5.}


def calibrate(seed=42):
    """Recover synthetic camera intrinsics using several known planar poses.

    Actual calibration would use detected subpixel board corners, verified
    pitch, lens/focus configuration and independently measured validation.
    This deliberately tests the geometry solver, not corner detection.
    """
    rng=np.random.default_rng(seed)
    object_points=np.zeros((7*5,3),np.float32)
    object_points[:,:2]=np.mgrid[0:7,0:5].T.reshape(-1,2)*20  # millimeters
    K=np.array([[800.,0,320.],[0,805.,240.],[0,0,1.]])
    dist=np.array([-.07,.02,0.,0.,0.])
    object_views,image_views=[],[]
    for _ in range(14):
        rotation=rng.uniform(-.25,.25,3)
        translation=np.array([-55+rng.uniform(-15,15),-40+rng.uniform(-10,10),rng.uniform(550,800)])
        projected,_=cv2.projectPoints(object_points,rotation,translation,K,dist)
        noisy=projected+rng.normal(0,.12,projected.shape)
        object_views.append(object_points.copy())
        image_views.append(noisy.astype(np.float32))
    # Reserve final two poses. Estimate their extrinsics only; don't re-fit K.
    train_rms,estimated_k,estimated_dist,_,_=cv2.calibrateCamera(
        object_views[:12],image_views[:12],(640,480),None,None,
        flags=cv2.CALIB_FIX_K3 | cv2.CALIB_ZERO_TANGENT_DIST)
    errors=[]
    for points,observed in zip(object_views[12:],image_views[12:]):
        ok,r,t=cv2.solvePnP(points,observed,estimated_k,estimated_dist)
        if not ok:
            raise RuntimeError("Pose solve failed")
        predicted,_=cv2.projectPoints(points,r,t,estimated_k,estimated_dist)
        errors.extend(np.sum((predicted-observed)**2,axis=(1,2)))
    return {"train_views":12,"heldout_views":2,"training_reprojection_rms_px":float(train_rms),
            "heldout_pose_reprojection_rms_px":float(np.sqrt(np.mean(errors))),
            "estimated_fx_px":float(estimated_k[0,0]),"true_fx_px":800.,
            "estimated_fy_px":float(estimated_k[1,1]),"true_fy_px":805.}


if __name__=="__main__":
    print(json.dumps({"synthetic":True,"planar":planar_measurement(),
                      "contour":contour_measurement(),"calibration":calibrate()},indent=2))
