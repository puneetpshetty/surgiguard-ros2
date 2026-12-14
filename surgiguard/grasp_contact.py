"""Free-needle transport against a compliant surrogate; simulation only."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import tempfile
import xml.etree.ElementTree as ET

from .articulated_grasp import DT, TOTAL, NEEDLE_POSITION, build_model, run, summarize

MODES = ('open', 'closed', 'limited')
LIMIT_N = .10
OFFSETS = {'near': .010, 'far': .040}


def build_contact_model(source, destination, *, scenario='near'):
    if scenario not in OFFSETS:
        raise ValueError('unknown contact scenario')
    destination = Path(destination)
    if destination.exists() or Path(source).resolve() == destination.resolve():
        raise ValueError('fresh model path required')
    with tempfile.TemporaryDirectory() as tmp:
        derived = Path(tmp)/'grasp.xml'
        build_model(source, derived)
        root = ET.parse(derived).getroot()
    world = root.find('worldbody')
    needle = world.find(".//geom[@name='free_needle_geom']")
    needle.set('contype', '24'); needle.set('conaffinity', '24')
    x,y,z = NEEDLE_POSITION
    mount = ET.SubElement(world,'body',name='grasp_mount',pos=f'{x} {y} {z+OFFSETS[scenario]}',gravcomp='1')
    ET.SubElement(mount,'joint',name='grasp_mount_slide',type='slide',axis='0 0 1',range='0 .012',limited='true',stiffness='80',damping='.4')
    ET.SubElement(mount,'geom',name='grasp_contact_surrogate',type='sphere',size='.003',mass='.01',contype='16',conaffinity='16',rgba='.9 .3 .2 .7')
    destination.parent.mkdir(parents=True,exist_ok=True)
    ET.ElementTree(root).write(destination,encoding='unicode')


def guarded_target(requested, current, force, *, limited):
    if type(limited) is not bool or not all(math.isfinite(v) for v in (requested,current,force)) or force < 0:
        raise ValueError('invalid feedback state')
    return min(requested,current) if limited and force >= LIMIT_N else requested


def contact_summary(rows):
    result = summarize(rows)
    forces = [r['surrogate_N'] for r in rows]
    displacement = [r['mount_m'] for r in rows]
    if not all(math.isfinite(v) for v in forces+displacement) or min(forces)<0:
        raise ValueError('invalid contact telemetry')
    observed = [i for i,f in enumerate(forces) if f>0]
    active = [i for i in observed if rows[i]['phase'] in ('carry','load')]
    bilateral = [i for i in active if rows[i]['left_N']>0 and rows[i]['right_N']>0]
    result.update(peak_surrogate_N=max(forces), force_impulse_N_s=DT*math.fsum(forces),
                  force_exceedance_samples=sum(f>LIMIT_N+1e-9 for f in forces),
                  contact_samples=len(observed), transport_contact_samples=len(active),
                  simultaneous_grasp_contact_samples=len(bilateral),
                  peak_mount_displacement_m=max(map(abs,displacement)),
                  final_surrogate_N=forces[-1], guard_samples=sum(r['guarded'] for r in rows))
    return result


def run_trial(mj, model, *, mode):
    import numpy as np
    if mode not in MODES:
        raise ValueError('unknown mode')
    geom=lambda name:mj.mj_name2id(model,mj.mjtObj.mjOBJ_GEOM,name)
    needle, surrogate = geom('free_needle_geom'),geom('grasp_contact_surrogate')
    if min(needle,surrogate)<0:
        raise ValueError('missing contact geometry')
    def measure(d):
        force=0.
        for i in range(d.ncon):
            c=d.contact[i]
            if {c.geom1,c.geom2}=={needle,surrogate}:
                wrench=np.zeros(6); mj.mj_contactForce(model,d,i,wrench)
                if not np.isfinite(wrench).all(): raise RuntimeError('nonfinite contact wrench')
                force+=max(0.,float(wrench[0]))
        return force
    observations=[]; guards=[]
    def guard(k,m,d,requested):
        current=float(d.qpos[2]); applied=guarded_target(requested,current,measure(d),limited=mode=='limited')
        # Soft joint limits may permit small excursions; keep requested target in range.
        applied=float(np.clip(applied,m.jnt_range[2,0],m.jnt_range[2,1]))
        guards.append(applied<requested)
        return applied
    def frame(k,m,d):
        observations.append(dict(surrogate_N=measure(d),mount_m=float(d.qpos[-1]),guarded=guards[k]))
    rows=run(mj,model,mode='open' if mode=='open' else 'closed',contact_mount=True,target_guard=guard,frame=frame)
    if len(rows)!=len(observations) or len(rows)!=TOTAL:
        raise RuntimeError('incomplete contact trace')
    return [dict(row,**extra) for row,extra in zip(rows,observations)]


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path); p.add_argument('--source-sha',required=True)
    p.add_argument('--model',type=Path,default=Path('models/modular_dual.xml'))
    a=p.parse_args(argv)
    if not re.fullmatch(r'[0-9a-f]{40}',a.source_sha): p.error('full lowercase source SHA required')
    import mujoco as mj
    a.output.mkdir(parents=True,exist_ok=False)
    digest=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
    result=dict(source_sha=a.source_sha,provenance='caller_asserted',base_model_sha256=digest(a.model),
                scope='free capsule, compliant sphere, sampled insertion inhibition',cases={},clinical_validation='not_assessed')
    for scenario in OFFSETS:
        folder=a.output/scenario; folder.mkdir()
        model=folder/'contact.xml'; build_contact_model(a.model,model,scenario=scenario)
        m=mj.MjModel.from_xml_path(str(model))
        case=dict(model_sha256=digest(model),metrics={},telemetry_sha256={})
        for mode in MODES:
            rows=run_trial(mj,m,mode=mode); path=folder/f'{mode}.csv'
            with path.open('w',newline='',encoding='utf-8') as stream:
                writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n'); writer.writeheader(); writer.writerows(rows)
            case['metrics'][mode]=contact_summary(rows); case['telemetry_sha256'][mode]=digest(path)
        result['cases'][scenario]=case
    (a.output/'summary.json').write_text(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+'\n',encoding='utf-8')
    return 0


if __name__=='__main__':
    raise SystemExit(main())
