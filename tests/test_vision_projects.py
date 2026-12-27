import numpy as np
import pytest
cv2=pytest.importorskip("cv2",reason="Install optional vision requirements")
from projects.industrial_vision.geometry import planar_measurement,contour_measurement,calibrate
from projects.industrial_vision.data import generate


def test_geometry():
    assert planar_measurement()["measured_mm"]==pytest.approx(50,abs=.001)
    assert contour_measurement()["measured_mm"]==pytest.approx(16,abs=.01)
    assert calibrate()["heldout_pose_reprojection_rms_px"]<.5


def test_masks_and_labels():
    for x,m,y in generate(counts=(10,10,10)):
        assert x.shape==m.shape==(10,1,64,64)
        assert np.isin(m,[0,1]).all()
        np.testing.assert_array_equal(m.sum((1,2,3))>0,y.astype(bool))


def test_unet_and_box_matching():
    torch=pytest.importorskip("torch")
    pytest.importorskip("torchvision")
    from projects.industrial_vision.segmentation import TinyUNet,metric,detection_overlap
    assert TinyUNet()(torch.zeros(2,1,64,64)).shape==(2,1,64,64)
    mask=np.zeros((1,1,64,64),dtype=bool)
    mask[:,:,20:25,20:27]=True
    assert metric(mask,mask)=={"dice":1.,"iou":1.}
    assert detection_overlap(mask,mask)["box_recall_at_iou50"]==1.


def test_yolo_coco_format_export(tmp_path):
    import json
    from projects.industrial_vision.dataset_export import export,runs_rle
    target=tmp_path/"surface"
    export(target,counts=(12,8,8))
    for split,count in (("train",12),("val",8),("test",8)):
        data=json.loads((target/f"{split}.coco.json").read_text())
        assert len(data["images"])==count
        assert len(list((target/"images"/split).glob("*.png")))==count
        for a in data["annotations"]:
            r=a["segmentation"]
            assert sum(r["counts"])==64*64
            assert sum(r["counts"][1::2])==a["area"]
        for p in (target/"labels"/split).glob("*.txt"):
            for line in p.read_text().splitlines():
                cls,*box=line.split()
                assert cls=="0" and all(0<float(v)<=1 for v in box)
    assert runs_rle(np.array([[1,0],[0,1]],dtype=bool))["counts"]==[0,1,2,1]
    with pytest.raises(FileExistsError):
        export(target,counts=(1,1,1))
