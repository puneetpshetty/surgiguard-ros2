"""Original 16-axis articulated research twin and URDF parity audit.

No manufacturer CAD or clinical calibration. The v0.30 model remains frozen.
URDF represents the robot only; moving obstacle bodies belong to the simulator.
"""
import argparse
import json
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np

MODEL=Path("models/modular_dual.xml")
JOINTS=("yaw","pitch","insertion","roll","wrist_pitch","wrist_yaw","jaw_right","jaw_left")
NAMES=tuple(f"{p}_{j}" for p in ("a","b") for j in JOINTS)
HOME=np.tile([0.,0.,.105,0.,0.,0.,.15,.15],2)
KP=np.tile([1.5,1.5,65.,.2,.12,.12,.035,.035],2)
KD=np.tile([.15,.15,7.,.02,.009,.009,.003,.003],2)

def setup(model_path=MODEL):
    import mujoco as mj
    m=mj.MjModel.from_xml_path(str(model_path))
    names=tuple(mj.mj_id2name(m,mj.mjtObj.mjOBJ_JOINT,i) for i in range(m.njnt))
    if (m.nq,m.nv,m.nu,m.nmocap)!=(16,16,16,2) or names!=NAMES:
        raise ValueError("unexpected modular model layout")
    if not np.array_equal(m.actuator_trnid[:,0],np.arange(16)) or not np.allclose(m.actuator_gear[:,0],1):
        raise ValueError("incorrect actuator mapping")
    return mj,m

def fmt(x):
    return " ".join(f"{float(z):.12g}" for z in np.atleast_1d(x))

def rotation(quat):
    from scipy.spatial.transform import Rotation
    q=np.asarray(quat,float)
    return Rotation.from_quat(q[[1,2,3,0]])

def origin(parent,xyz,quat=(1.,0.,0.,0.)):
    ET.SubElement(parent,"origin",xyz=fmt(xyz),rpy=fmt(rotation(quat).as_euler("xyz")))

def export_urdf(mj,m,path):
    root=ET.Element("robot",name="surgiguard_modular")
    ET.SubElement(root,"link",name="world")
    bname=lambda i: mj.mj_id2name(m,mj.mjtObj.mjOBJ_BODY,int(i)) if i else "world"
    for i in range(1,m.nbody):
        if m.body_mocapid[i]>=0:continue
        name=bname(i)
        link=ET.SubElement(root,"link",name=name)
        if m.body_mass[i]>0:
            inert=ET.SubElement(link,"inertial")
            origin(inert,m.body_ipos[i],m.body_iquat[i])
            ET.SubElement(inert,"mass",value=fmt(m.body_mass[i]))
            x,y,z=m.body_inertia[i]
            ET.SubElement(inert,"inertia",ixx=fmt(x),iyy=fmt(y),izz=fmt(z),ixy="0",ixz="0",iyz="0")
        for g in range(m.body_geomadr[i],m.body_geomadr[i]+m.body_geomnum[i]):
            kind=mj.mjtGeom(int(m.geom_type[g]))
            size=m.geom_size[g]
            # URDF capsule = cylinder and two endpoint spheres, with the
            # exact native compiled local orientation and dimensions.
            shapes=[]
            if kind==mj.mjtGeom.mjGEOM_BOX:shapes=[("box",{"size":fmt(2*size)},0.)]
            elif kind==mj.mjtGeom.mjGEOM_CYLINDER:shapes=[("cylinder",{"radius":fmt(size[0]),"length":fmt(2*size[1])},0.)]
            elif kind==mj.mjtGeom.mjGEOM_SPHERE:shapes=[("sphere",{"radius":fmt(size[0])},0.)]
            elif kind==mj.mjtGeom.mjGEOM_CAPSULE:
                shapes=[("cylinder",{"radius":fmt(size[0]),"length":fmt(2*size[1])},0.)]+[("sphere",{"radius":fmt(size[0])},s*size[1]) for s in (-1,1)]
            else:raise ValueError("unsupported native geometry")
            for k,(tag,attrs,offset) in enumerate(shapes):
                p=m.geom_pos[g]+rotation(m.geom_quat[g]).apply([0.,0.,offset])
                for role in ("visual","collision"):
                    el=ET.SubElement(link,role,name=f"geom_{g}_{k}_{role}")
                    origin(el,p,m.geom_quat[g])
                    ET.SubElement(ET.SubElement(el,"geometry"),tag,**attrs)
                    if role=="visual":
                        ET.SubElement(ET.SubElement(el,"material",name=f"material_{g}_{k}"),"color",rgba=fmt(m.geom_rgba[g]))
        if m.body_jntnum[i]>1:raise ValueError("one joint per body required")
        j=int(m.body_jntadr[i]) if m.body_jntnum[i] else None
        if j is not None and not np.allclose(m.jnt_pos[j],0.):raise ValueError("nonzero joint origin unsupported")
        typ="fixed" if j is None else ("prismatic" if m.jnt_type[j]==mj.mjtJoint.mjJNT_SLIDE else "revolute")
        joint=ET.SubElement(root,"joint",name=f"{name}_fixed" if j is None else NAMES[j],type=typ)
        ET.SubElement(joint,"parent",link=bname(m.body_parentid[i]));ET.SubElement(joint,"child",link=name)
        origin(joint,m.body_pos[i],m.body_quat[i])
        if j is not None:
            ET.SubElement(joint,"axis",xyz=fmt(m.jnt_axis[j]))
            lo,hi=m.jnt_range[j];eff=max(abs(m.actuator_ctrlrange[j]))
            # Research reference velocities, not manufacturer ratings.
            ET.SubElement(joint,"limit",lower=fmt(lo),upper=fmt(hi),effort=fmt(eff),velocity="0.04" if typ=="prismatic" else "1.0")
            ET.SubElement(joint,"dynamics",damping=fmt(m.dof_damping[j]),friction=fmt(m.dof_frictionloss[j]))
    for s in range(m.nsite):
        name=mj.mj_id2name(m,mj.mjtObj.mjOBJ_SITE,s)
        ET.SubElement(root,"link",name=name)
        joint=ET.SubElement(root,"joint",name=f"{name}_site_fixed",type="fixed")
        ET.SubElement(joint,"parent",link=bname(m.site_bodyid[s]));ET.SubElement(joint,"child",link=name)
        origin(joint,m.site_pos[s],m.site_quat[s])
    ET.indent(root)
    path.parent.mkdir(parents=True,exist_ok=True)
    ET.ElementTree(root).write(path,encoding="utf-8",xml_declaration=True)

def urdf_fk(path,positions):
    from scipy.spatial.transform import Rotation
    root=ET.parse(path).getroot()
    transforms={"world":np.eye(4)}
    pending=list(root.findall("joint"))
    while pending:
        remaining=[]
        for j in pending:
            parent=j.find("parent").attrib["link"];child=j.find("child").attrib["link"]
            if parent not in transforms:remaining.append(j);continue
            o=j.find("origin")
            t=np.eye(4);t[:3,3]=np.fromstring(o.attrib["xyz"],sep=" ")
            t[:3,:3]=Rotation.from_euler("xyz",np.fromstring(o.attrib["rpy"],sep=" ")).as_matrix()
            motion=np.eye(4)
            if j.attrib["type"]!="fixed":
                axis=np.fromstring(j.find("axis").attrib["xyz"],sep=" ")
                value=positions[j.attrib["name"]]
                if j.attrib["type"]=="prismatic":motion[:3,3]=axis*value
                else:motion[:3,:3]=Rotation.from_rotvec(axis*value).as_matrix()
            transforms[child]=transforms[parent]@t@motion
        if len(remaining)==len(pending):raise ValueError("disconnected URDF")
        pending=remaining
    return transforms

def parity(mj,m,path,n=128):
    rng=np.random.default_rng(3100);d=mj.MjData(m)
    maximum=0.;orientation=0.
    for _ in range(n):
        q=rng.uniform(m.jnt_range[:,0],m.jnt_range[:,1])
        d.qpos[:]=q;mj.mj_forward(m,d)
        fk=urdf_fk(path,dict(zip(NAMES,q)))
        for i in range(m.nsite):
            name=mj.mj_id2name(m,mj.mjtObj.mjOBJ_SITE,i)
            maximum=max(maximum,float(np.linalg.norm(fk[name][:3,3]-d.site_xpos[i])))
            orientation=max(orientation,float(np.linalg.norm(fk[name][:3,:3]-d.site_xmat[i].reshape(3,3))))
    return {"configurations":n,"max_site_position_error_m":maximum,"max_rotation_matrix_error":orientation}

def target(t):
    a=2*np.pi*t/4.
    q=HOME.copy()
    q[0::8]=[-.12*np.sin(a)**2,.12*np.sin(a)**2]
    q[1::8]=.08*np.sin(a)
    q[2::8]=.105+.008*np.sin(a)
    q[3::8]=[.7*np.sin(a),-.7*np.sin(a)]
    q[4::8]=.30*np.sin(a)
    q[5::8]=.25*np.sin(2*a)
    q[6::8]=q[7::8]=.2+.15*np.sin(a)**2
    return q

def experiment(mj,m,frame=None):
    d=mj.MjData(m);mj.mj_resetDataKeyframe(m,d,0)
    d.mocap_pos[:]=[[0.,.3,.15],[0.,-.3,.15]]
    mj.mj_forward(m,d)
    rows=[]
    for k in range(round(4/m.opt.timestep)):
        q=target(d.time+m.opt.timestep)
        effort=d.qfrc_bias-d.qfrc_passive+KP*(q-d.qpos)-KD*d.qvel
        d.ctrl[:]=np.clip(effort,m.actuator_ctrlrange[:,0],m.actuator_ctrlrange[:,1])
        mj.mj_step(m,d);mj.mj_forward(m,d)
        row=np.r_[d.time,q,d.qpos,d.qvel,d.actuator_force,d.ncon]
        if not np.isfinite(row).all():raise RuntimeError("nonfinite simulation")
        rows.append(row)
        if frame is not None and k%20==19:frame(d)
    return np.asarray(rows)

def main():
    from .evidence_inventory import _valid_sha
    from .native_evidence import native_manifest
    p=argparse.ArgumentParser();p.add_argument("--no-video",action="store_true")
    p.add_argument("--source-sha", help="caller-asserted full source revision")
    args=p.parse_args()
    if args.source_sha is not None and not _valid_sha(args.source_sha):
        p.error("full lowercase source SHA required")
    out=Path("results/modular_twin");media=Path("media/modular_twin")
    out.mkdir(parents=True,exist_ok=True);media.mkdir(parents=True,exist_ok=True)
    # Avoid leaving a previous run manifest beside newly generated outputs.
    (out/"native_manifest.json").unlink(missing_ok=True)
    mj,m=setup();urdf=out/"surgiguard_modular.urdf"
    export_urdf(mj,m,urdf);result=parity(mj,m,urdf)
    if args.no_video:rows=experiment(mj,m)
    else:
        from PIL import Image,ImageDraw,ImageFont
        camera=mj.MjvCamera();mj.mjv_defaultCamera(camera)
        camera.lookat[:]=[0,0,.045];camera.distance=.52;camera.azimuth=90;camera.elevation=-18
        renderer=mj.Renderer(m,height=600,width=800)
        path=media/"v0.31.0_modular_twin.mp4"
        proc=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s","800x600","-r","25","-i","-","-an","-c:v","libx264","-pix_fmt","yuv420p","-movflags","+faststart",str(path)],stdin=subprocess.PIPE)
        try:
            def frame(d):
                renderer.update_scene(d,camera=camera)
                im=Image.fromarray(renderer.render());draw=ImageDraw.Draw(im)
                draw.rectangle((0,0,800,65),fill=(17,24,39))
                font=ImageFont.load_default(size=18)
                draw.text((12,8),f"SurgiGuard v0.31 | original 16-axis modular twin | {d.time:.2f}s",font=font,fill="white")
                draw.text((12,34),f"Roll A/B: {d.qpos[3]:+.2f}, {d.qpos[11]:+.2f} rad | contacts: {d.ncon}",font=font,fill="white")
                proc.stdin.write(im.tobytes())
            rows=experiment(mj,m,frame)
        finally:
            renderer.close();proc.stdin.close();status=proc.wait()
        if status or not path.exists() or not path.stat().st_size:raise RuntimeError("video failed")
    result.update({"scope":"original synthetic model, nominal motion; no OEM or safety equivalence",
        "joint_names":list(NAMES),"dof":m.nq,"physics_samples":len(rows),
        "joint_rmse":np.sqrt(np.mean((rows[:,1:17]-rows[:,17:33])**2,axis=0)).tolist(),
        "contact_samples":int(np.count_nonzero(rows[:,-1])),
        "peak_actuator_force":np.max(np.abs(rows[:,49:65]),axis=0).tolist()})
    np.savetxt(out/"motion.csv",rows,delimiter=",",header="time_s,"+",".join(f"{p}_{n}" for p in ("target","position","velocity","effort") for n in NAMES)+",contact_count",comments="")
    if args.source_sha is not None:
        result["source_sha"] = args.source_sha
    (out/"summary.json").write_text(json.dumps(result,indent=2)+"\n", encoding="utf-8")
    if args.source_sha is not None:
        manifest = native_manifest(out, source_sha=args.source_sha)
        (out/"native_manifest.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n", encoding="utf-8")
    print(json.dumps(result))

if __name__=="__main__":main()
