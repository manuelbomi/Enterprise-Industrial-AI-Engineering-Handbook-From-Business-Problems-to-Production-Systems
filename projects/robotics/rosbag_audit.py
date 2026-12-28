"""Actual ROS 2 Jazzy message-schema/CDR/rosbag2 roundtrip using rosbags.

No ROS installation, running DDS graph or bag playback to a network. Only
a temporary synthetic SQLite bag is generated, read and deleted. Bag record
time is receipt time in this simulation; acquisitions use message headers.
"""
from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from rosbags.rosbag2 import Writer,Reader
from rosbags.typesys import Stores,get_typestore

SCAN="sensor_msgs/msg/LaserScan"
IMU="sensor_msgs/msg/Imu"
NANO=1_000_000_000


def stamp_ns(header):
    stamp=header.stamp
    if stamp.sec<0 or not 0<=stamp.nanosec<NANO:
        raise ValueError("Invalid ROS time")
    return int(stamp.sec)*NANO+int(stamp.nanosec)


class BagAudit:
    """Contract checking only: no trust in file content or replay as live data."""
    def __init__(self):
        self.last_stamp={}
        self.accepted=Counter();self.rejected=Counter()
        self.rejection_details=[]

    def inspect(self,topic,record_ns,message):
        expected={"/lab/scan":("laser",SCAN),"/lab/imu":("imu_link",IMU)}
        reasons=[]
        if topic not in expected:
            self.rejected["unknown_topic"]+=1;return False
        frame,kind=expected[topic]
        if getattr(message,"__msgtype__",None)!=kind:
            self.rejected["schema_or_frame"]+=1
            self.rejection_details.append({"topic":topic,"reasons":["schema_or_frame"]})
            return False
        if message.header.frame_id!=frame:
            reasons.append("schema_or_frame")
        try:
            acquired=stamp_ns(message.header)
            if acquired>record_ns or record_ns-acquired>200_000_000:
                reasons.append("timestamp_age")
            if acquired<=self.last_stamp.get(topic,-1):
                reasons.append("duplicate_or_reordered")
        except ValueError:
            acquired=None;reasons.append("invalid_stamp")
        if kind==SCAN:
            # ROS scan ranges may be +Inf for no return; distinguish it from
            # NaN, negative infinity or a finite return outside declared range.
            r=message.ranges
            finite=np.isfinite(r)
            if (len(r)!=5 or np.isnan(r).any() or np.isneginf(r).any()
                    or not np.isfinite([message.range_min,message.range_max,message.angle_min,message.angle_max,message.angle_increment]).all()
                    or not 0<message.range_min<message.range_max or message.angle_increment<=0
                    or not np.isclose(message.angle_min+(len(r)-1)*message.angle_increment,message.angle_max,atol=1e-5)
                    or np.any((r[finite]<message.range_min)|(r[finite]>message.range_max))):
                reasons.append("range_contract")
        else:
            vec=message.angular_velocity;cov=message.angular_velocity_covariance.reshape(3,3)
            if (not np.isfinite([vec.x,vec.y,vec.z]).all() or not np.isfinite(cov).all()
                    or not np.allclose(cov,cov.T) or np.linalg.eigvalsh(cov).min()<0):
                reasons.append("imu_contract")
        if reasons:
            self.rejected.update(reasons)
            self.rejection_details.append({"topic":topic,"reasons":reasons})
            return False
        self.last_stamp[topic]=acquired
        self.accepted[topic]+=1
        return True


def generate_and_audit(path):
    store=get_typestore(Stores.ROS2_JAZZY);types=store.types
    def header(ns,frame):
        return types["std_msgs/msg/Header"](types["builtin_interfaces/msg/Time"](ns//NANO,ns%NANO),frame)
    def laser(ns,frame="laser",bad=False):
        ranges=np.array([1.2,1.5,np.inf,2.1,2.2],dtype=np.float32)
        if bad: ranges[1]=np.nan
        return types[SCAN](header(ns,frame),-.4,.4,.2,0.,.1,.1,6.,ranges,np.array([],dtype=np.float32))
    def imu(ns):
        # orientation unknown per sensor_msgs covenant (-1 first covariance);
        # angular velocity is the only validated/consumed signal here.
        unknown=np.zeros(9,dtype=np.float64);unknown[0]=-1.
        vector=types["geometry_msgs/msg/Vector3"]
        return types[IMU](header(ns,"imu_link"),types["geometry_msgs/msg/Quaternion"](0.,0.,0.,1.),
                          unknown,vector(0.,0.,.08),np.eye(3,dtype=np.float64).ravel()*.0025,
                          vector(0.,0.,0.),unknown.copy())
    with Writer(path,version=9) as writer:
        scan_conn=writer.add_connection("/lab/scan",SCAN,typestore=store)
        imu_conn=writer.add_connection("/lab/imu",IMU,typestore=store)
        def write(connection,acquired,arrival,msg):
            writer.write(connection,arrival,store.serialize_cdr(msg,connection.msgtype))
        for i in range(12):
            ns=NANO+i*100_000_000
            write(scan_conn,ns,ns+10_000_000,laser(ns))
            write(imu_conn,ns,ns+20_000_000,imu(ns))
        last=NANO+11*100_000_000
        write(scan_conn,last,last+50_000_000,laser(last))  # duplicate
        write(scan_conn,last+100_000_000,last+600_000_000,laser(last+100_000_000)) # delayed
        write(scan_conn,last+700_000_000,last+710_000_000,laser(last+700_000_000,"wrong_frame"))
        write(scan_conn,last+800_000_000,last+810_000_000,laser(last+800_000_000,bad=True))
        write(scan_conn,last+900_000_000,last+850_000_000,laser(last+900_000_000)) # future header
    audit=BagAudit();total=0
    with Reader(path) as reader:
        for connection,arrival,raw in reader.messages():
            msg=store.deserialize_cdr(raw,connection.msgtype)
            audit.inspect(connection.topic,arrival,msg);total+=1
        topics=sorted(c.topic for c in reader.connections)
    assert total==29 and sum(audit.accepted.values())==24 and len(audit.rejection_details)==5
    return {"synthetic":True,"format":"rosbag2 SQLite / CDR / ROS2 Jazzy type definitions (offline rosbags)",
            "topics":topics,"total_records":total,"accepted":dict(audit.accepted),"rejected_records":len(audit.rejection_details),
            "rejection_reasons":dict(audit.rejected),"details":audit.rejection_details}


def run():
    with TemporaryDirectory(prefix="handbook-rosbag-") as work:
        return generate_and_audit(Path(work)/"fixture")


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
