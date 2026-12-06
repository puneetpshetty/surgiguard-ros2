"""Offline interchangeable synthetic instruments, model verification and workspace.

All configurations preserve the 16-coordinate interface. Swapping is offline
model regeneration, never a runtime surgical tool-change procedure.
"""
import argparse
import csv
import itertools
import json
import subprocess
import xml.etree.ElementTree as ET
from dataclasses import dataclass,asdict
from pathlib import Path
import numpy as np
from surgiguard.modular_twin import MODEL, NAMES, HOME, setup, export_urdf, parity, experiment

@dataclass(frozen=True)
class Tool:
    length:float
    radius:float
    mass:float
    pad_halfwidth:float
    color:str

TOOLS={
    "grasper":Tool(.020,.0018,.003,.002,"0.85 0.75 0.3 1"),
    "needle_driver":Tool(.015,.0023,.0045,.0025,"0.55 0.75 0.85 1"),
    "dissector":Tool(.030,.0013,.0035,.0014,"0.8 0.45 0.25 1"),
}
SEED=36000
SAMPLES=256
LENGTH_SCALE=.10

def create_model(path,arm_a="grasper",arm_b="grasper"):
    selected={"a":TOOLS[arm_a],"b":TOOLS[arm_b]}
    root=ET.parse(MODEL).getroot()
    root.attrib["model"]=f"SurgiGuard synthetic {arm_a} / {arm_b}"
    for arm,tool in selected.items():
        for side in ("right","left"):
            g=root.find(f".//geom[@name='{arm}_jaw_{side}_link']")
            pad=root.find(f".//geom[@name='{arm}_jaw_{side}_pad']")
            tip=root.find(f".//site[@name='{arm}_jaw_{side}_tip']")
            g.set("fromto",f"0 0 0 0 0 {tool.length}");g.set("size",str(tool.radius))
            g.set("mass",str(tool.mass));g.set("rgba",tool.color)
            pad.set("pos",f"0 0 {tool.length*.65}")
            pad.set("size",f"{tool.radius*.83} {tool.pad_halfwidth} {tool.length*.2}")
            tip.set("pos",f"0 0 {tool.length}")
        wrist=root.find(f".//body[@name='{arm}_wrist_yaw_frame']")
        # TCP is an explicit rigid wrist reference, not the moving jaw midpoint.
        ET.SubElement(wrist,"site",name=f"{arm}_tcp",pos=f"0 0 {tool.length+.012}",size=".0014",rgba="0.2 0.9 0.9 1")
    ET.indent(root);path.parent.mkdir(parents=True,exist_ok=True)
    ET.ElementTree(root).write(path,encoding="unicode")

def mass_audit(mj,m,urdf):
    root=ET.parse(urdf).getroot()
    max_mass=0.;max_tensor=0.;minimum=np.inf
    from scipy.spatial.transform import Rotation
    for i in range(1,m.nbody):
        if m.body_mocapid[i]>=0 or m.body_mass[i]<=0:continue
        name=mj.mj_id2name(m,mj.mjtObj.mjOBJ_BODY,i)
        inert=root.find(f"./link[@name='{name}']/inertial")
        mass=float(inert.find("mass").attrib["value"]);max_mass=max(max_mass,abs(mass-m.body_mass[i]))
        mat=inert.find("inertia").attrib
        u=np.diag([float(mat[k]) for k in ("ixx","iyy","izz")])
        o=inert.find("origin")
        r=Rotation.from_euler("xyz",np.fromstring(o.attrib["rpy"],sep=" ")).as_matrix()
        q=m.body_iquat[i];native=Rotation.from_quat(q[[1,2,3,0]]).as_matrix()
        expected=native@np.diag(m.body_inertia[i])@native.T
        max_tensor=max(max_tensor,float(np.linalg.norm(r@u@r.T-expected)))
        if np.linalg.norm(np.fromstring(o.attrib["xyz"],sep=" ")-m.body_ipos[i])>1e-9:raise ValueError("COM mismatch")
        eig=np.linalg.eigvalsh(u);minimum=min(minimum,float(eig[0]))
        if eig[0]<=0 or eig[2]>eig[0]+eig[1]+1e-12:raise ValueError("invalid inertia tensor")
    return {"max_mass_error_kg":max_mass,"max_inertia_tensor_error_kg_m2":max_tensor,"minimum_principal_inertia":minimum}

def evaluate(mj,m,n=SAMPLES):
    if n<1:raise ValueError("empty sample population")
    d=mj.MjData(m);rng=np.random.default_rng(SEED)
    d.mocap_pos[:]=[[0.,.3,.15],[0.,-.3,.15]]
    sites={arm:mj.mj_name2id(m,mj.mjtObj.mjOBJ_SITE,f"{arm}_tcp") for arm in ("a","b")}
    trocar={arm:mj.mj_name2id(m,mj.mjtObj.mjOBJ_SITE,f"{arm}_trocar") for arm in ("a","b")}
    shaft={arm:mj.mj_name2id(m,mj.mjtObj.mjOBJ_GEOM,f"{arm}_shaft") for arm in ("a","b")}
    max_jac=0.;max_rcm=0.;min_mass=np.inf;max_mass_cond=0.;rows=[]
    eps=1e-6
    for k in range(n):
        q=rng.uniform(m.jnt_range[:,0]+1e-4,m.jnt_range[:,1]-1e-4)
        d.qpos[:]=q;mj.mj_forward(m,d)
        mm=np.empty((m.nv,m.nv));mj.mj_fullM(m,mm,d.qM)
        eig=np.linalg.eigvalsh(mm)
        if eig[0]<=0:raise ValueError("non-positive generalized inertia")
        min_mass=min(min_mass,float(eig[0]));max_mass_cond=max(max_mass_cond,float(eig[-1]/eig[0]))
        contact=int(d.ncon>0)
        for arm,offset in (("a",0),("b",8)):
            s=sites[arm];jp=np.zeros((3,m.nv));jr=np.zeros_like(jp)
            mj.mj_jacSite(m,d,jp,jr,s)
            p=d.site_xpos[s].copy()
            center=d.geom_xpos[shaft[arm]].copy()
            axis=d.geom_xmat[shaft[arm]].reshape(3,3)[:,2].copy()
            rcm=float(np.linalg.norm(np.cross(d.site_xpos[trocar[arm]]-center,axis)))
            max_rcm=max(max_rcm,rcm)
            # 6D task Jacobian with prismatic coordinate normalized by
            # 0.1 m and translation divided by the same reference length.
            scale=np.ones(6);scale[2]=LENGTH_SCALE
            j=np.vstack([jp[:,offset:offset+6]/LENGTH_SCALE,jr[:,offset:offset+6]])*scale
            singular=np.linalg.svd(j,compute_uv=False)
            for i in range(offset,offset+6):
                d.qpos[:]=q;d.qpos[i]+=eps;mj.mj_forward(m,d);plus=d.site_xpos[s].copy()
                d.qpos[:]=q;d.qpos[i]-=eps;mj.mj_forward(m,d);minus=d.site_xpos[s].copy()
                max_jac=max(max_jac,float(np.linalg.norm((plus-minus)/(2*eps)-jp[:,i])))
            d.qpos[:]=q;mj.mj_forward(m,d)
            rows.append([k,arm,*p,float(singular[-1]),float(singular[0]/max(singular[-1],1e-15)),rcm,contact])
    return rows,{"configurations":n,"max_position_jacobian_fd_error":max_jac,"max_rcm_line_error_m":max_rcm,
        "minimum_mass_matrix_eigenvalue":min_mass,"max_mass_matrix_condition_mixed_units":max_mass_cond,
        "random_configurations_with_contact":sum(r[-1] for r in rows if r[1]=="a")}

def summarize_workspace(rows):
    result={}
    for arm in ("a","b"):
        r=np.array([x[2:] for x in rows if x[1]==arm],float)
        p=r[:,:3]
        result[arm]={"sampled_min_xyz_m":p.min(axis=0).tolist(),"sampled_max_xyz_m":p.max(axis=0).tolist(),
             "normalized_jacobian_sigma_min_p05":float(np.percentile(r[:,3],5)),
             "normalized_jacobian_condition_p95":float(np.percentile(r[:,4],95)),
             "near_singular_samples":int(np.count_nonzero(r[:,3]<.01))}
    return result

def render_variants(path,models):
    from PIL import Image,ImageDraw,ImageFont
    path.parent.mkdir(parents=True,exist_ok=True)
    proc=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s","800x600","-r","25","-i","-","-an","-c:v","libx264","-pix_fmt","yuv420p","-movflags","+faststart",str(path)],stdin=subprocess.PIPE)
    results={}
    try:
        for name,mp in models.items():
            mj,m=setup(mp)
            camera=mj.MjvCamera();mj.mjv_defaultCamera(camera)
            camera.lookat[:]=[0,0,.07];camera.distance=.42;camera.azimuth=90;camera.elevation=-18
            renderer=mj.Renderer(m,height=600,width=800)
            try:
                def frame(d):
                    renderer.update_scene(d,camera=camera)
                    im=Image.fromarray(renderer.render());draw=ImageDraw.Draw(im)
                    draw.rectangle((0,0,800,72),fill=(17,24,39));font=ImageFont.load_default(size=18)
                    draw.text((12,10),f"SurgiGuard v0.36.1 | {name} | native dynamics",font=font,fill="white")
                    draw.text((12,38),f"t={d.time:.2f}s | 16 axes | contacts={d.ncon}",font=font,fill="white")
                    proc.stdin.write(im.tobytes())
                rows=experiment(mj,m,frame)
                results[name]=rows
            finally:renderer.close()
    finally:proc.stdin.close();status=proc.wait()
    if status or not path.exists() or not path.stat().st_size:raise RuntimeError("render failed")
    return results



def enforce_fidelity(result):
    """Fail closed on registered model-fidelity thresholds, not contact safety."""
    p=result["kinematic_parity"];i=result["inertial_parity"];a=result["audit"]
    checks=[(p["max_site_position_error_m"],1e-8),(p["max_rotation_matrix_error"],1e-8),
            (i["max_mass_error_kg"],1e-9),(i["max_inertia_tensor_error_kg_m2"],1e-9),
            (a["max_position_jacobian_fd_error"],1e-7),(a["max_rcm_line_error_m"],1e-8)]
    if any(not np.isfinite(x) or x<0 or x>limit for x,limit in checks):
        raise ValueError("model fidelity threshold failed")
    for x in (i["minimum_principal_inertia"],a["minimum_mass_matrix_eigenvalue"]):
        if not np.isfinite(x) or x<=0:raise ValueError("non-positive inertia")


def main():
    p=argparse.ArgumentParser();p.add_argument("--no-video",action="store_true");args=p.parse_args()
    out=Path("results/model_library");out.mkdir(parents=True,exist_ok=True)
    configs={"grasper_pair":("grasper","grasper"),"needle_grasper":("needle_driver","grasper"),"dissector_needle":("dissector","needle_driver")}
    models={};result={}
    for name,(a,b) in configs.items():
        mp=out/f"{name}.xml";up=out/f"{name}.urdf";create_model(mp,a,b);models[name]=mp
        mj,m=setup(mp);export_urdf(mj,m,up)
        rows,audit=evaluate(mj,m)
        with (out/f"{name}_workspace.csv").open("w",newline="") as f:
            w=csv.writer(f);w.writerow(["index","arm","x_m","y_m","z_m","sigma_min","condition","rcm_m","configuration_contact"]);w.writerows(rows)
        result[name]={"tools":[a,b],"kinematic_parity":parity(mj,m,up,128),"inertial_parity":mass_audit(mj,m,up),
                      "audit":audit,"workspace":summarize_workspace(rows)}
    for metrics in result.values():enforce_fidelity(metrics)
    dynamics={name:experiment(*setup(mp)) for name,mp in models.items()} if args.no_video else render_variants(Path("media/model_library/v0.36.1_tool_library.mp4"),models)
    for name,x in dynamics.items():
        np.savez_compressed(out/f"{name}_motion.npz",telemetry=x)
        result[name]["motion"]={"physics_samples":len(x),"contact_samples":int(np.count_nonzero(x[:,-1])),
                                "joint_rmse":np.sqrt(np.mean((x[:,1:17]-x[:,17:33])**2,axis=0)).tolist()}
    payload={"scope":"original synthetic 16-axis offline instrument configurations, no OEM calibration, no certified safety",
             "tool_parameters":{k:asdict(v) for k,v in TOOLS.items()},"configurations":result}
    (out/"summary.json").write_text(json.dumps(payload,indent=2)+"\n");print(json.dumps(payload))

if __name__=="__main__":main()
