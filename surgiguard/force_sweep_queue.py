"""Finite, pre-registered synthetic load sweep; no autonomous source editing."""
import argparse
import json
import subprocess
from pathlib import Path
import numpy as np
from surgiguard.needle_force_control import run, disturbance_metrics, disturbance_load, matched_trace_metrics

CASES = (("zero",0.),("neg040",-.04),("pos040",.04),("neg080",-.08),("pos080",.08),("neg120",-.12),("pos120",.12))
LEDGER=Path("research/force_sweep_v0470")
OUTPUT=Path("results/force_sweep_v0470")

def next_case(ledger):
    return next((case for case in CASES if not (ledger/(case[0]+".json")).exists()), None)

def paired_metrics(mj, model, loaded, load):
    """Use a fresh same-model zero-load run, never a stale ledger trace."""
    control = run(mj, model, disturbance=True, pulse_load=0.) if load != 0 else loaded
    return control, matched_trace_metrics(control, loaded, model.opt.timestep)

def execute(case, output, ledger, source_sha):
    from surgiguard.needle_mount import contact_model
    name,load=case
    output.mkdir(parents=True,exist_ok=True)
    ledger.mkdir(parents=True,exist_ok=True)
    mj,m=contact_model(output/"model.xml")
    cam=mj.MjvCamera(); mj.mjv_defaultCamera(cam)
    cam.lookat[:]=[-.09,0,.12]; cam.distance=.30; cam.azimuth=90; cam.elevation=-15
    renderer=mj.Renderer(m,height=600,width=800)
    video=output/("v0.47.0_"+name+".mp4")
    proc=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s","800x600","-r","25","-i","-","-an","-c:v","libx264","-pix_fmt","yuv420p",str(video)],stdin=subprocess.PIPE)
    try:
        def frame(d):
            renderer.update_scene(d,camera=cam); proc.stdin.write(renderer.render().tobytes())
        a=run(mj,m,frame,disturbance=True,pulse_load=load)
    finally:
        renderer.close(); proc.stdin.close(); status=proc.wait()
    if status or not video.is_file() or video.stat().st_size==0: raise RuntimeError("video failed")
    if a.shape!=(4500,5) or not np.isfinite(a).all(): raise RuntimeError("bad trace")
    if np.max(np.abs(a[:,3]))>.004+1e-12 or np.max(np.abs(np.diff(a[:,3])))>.008*m.opt.timestep+1e-12: raise RuntimeError("offset bounds violated")
    np.savetxt(output/"trace.csv",np.column_stack((a,[disturbance_load(k,load) for k in range(len(a))])),delimiter=",",header="time_s,target_N,force_N,offset_m,mount_m,applied_load_N",comments="")
    summary=dict(case=name,pulse_load_N=load,source_sha=source_sha,samples=len(a),timestep_s=float(m.opt.timestep),scope="registered synthetic experiment, not clinical or force tracking acceptance")
    from surgiguard.haptic_cue import trace_cue
    control, paired = paired_metrics(mj, m, a, load)
    np.savetxt(output/"matched_control.csv", control, delimiter=",",
               header="time_s,target_N,force_N,offset_m,mount_m", comments="")
    np.savetxt(output/"haptic_trace.csv",
               np.column_stack((a[:,0], trace_cue(control[:,2], m.opt.timestep),
                                trace_cue(a[:,2], m.opt.timestep))),
               delimiter=",", header="time_s,control_cue_N,loaded_cue_N", comments="")
    summary.update(disturbance_metrics(a,m.opt.timestep))
    summary.update(paired)
    summary["matched_control_source_sha"] = source_sha
    (output/"summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")
    with (ledger/(name+".json")).open("x") as f: json.dump(summary,f,indent=2,allow_nan=False); f.write("\n")
    print(json.dumps(summary))


PAIR_KEYS = ("pulse_force_delta_rmse_N", "post_force_delta_rmse_N",
             "pulse_cue_delta_rmse_N", "post_cue_delta_rmse_N")

def benchmark_rows(ledger):
    """Report every registered case without inventing missing measurements."""
    rows = []
    for name, load in CASES:
        path = ledger / (name + ".json")
        row = dict(case=name, pulse_load_N=load, status="missing")
        if path.exists():
            data = json.loads(path.read_text())
            if data.get("case") != name or data.get("pulse_load_N") != load:
                raise ValueError("ledger case mismatch: " + name)
            sha = data.get("source_sha")
            if isinstance(sha, str) and sha:
                row["source_sha"] = sha
            if not isinstance(sha, str) or not sha or data.get("matched_control_source_sha") != sha:
                row["status"] = "unpaired"
            else:
                metrics = {key: data.get(key) for key in PAIR_KEYS}
                if any(isinstance(x, bool) or not isinstance(x, (int, float))
                       or not np.isfinite(x) or x < 0 for x in metrics.values()):
                    raise ValueError("invalid paired metrics: " + name)
                row.update(metrics, source_sha=sha, status="paired")
        rows.append(row)
    return rows


def benchmark_svg(rows):
    """Render paired RMSE in mN; missing evidence has no numeric mark."""
    from xml.sax.saxutils import escape
    values = [r[k]*1000 for r in rows if r["status"] == "paired" for k in PAIR_KEYS]
    scale = max(values + [1.])
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="760" height="340" viewBox="0 0 760 340">',
             '<rect width="760" height="340" fill="white"/>',
             '<g font-family="sans-serif" font-size="12" fill="black">',
             '<text x="12" y="20">Paired force and cue RMSE (mN); descriptive across revisions</text>']
    for j, key in enumerate(PAIR_KEYS):
        x = 130 + 155*j
        parts.append(f'<text x="{x}" y="44">{escape(key.replace("_delta_rmse_N", "").replace("_", " "))}</text>')
    for i, row in enumerate(rows):
        y = 65 + 36*i
        parts.append(f'<text x="12" y="{y+12}">{escape(row["case"])} ({row["pulse_load_N"]*1000:g})</text>')
        for j, key in enumerate(PAIR_KEYS):
            x = 130 + 155*j
            if row["status"] != "paired":
                parts.append(f'<text x="{x}" y="{y+12}">{escape(row["status"])}</text>')
                continue
            v = row[key]*1000
            parts.append(f'<rect x="{x}" y="{y}" width="{100*v/scale:.6g}" height="8" fill="#287d8e"/>')
            parts.append(f'<text x="{x}" y="{y+23}">{v:.4g}</text>')
    parts.append('</g></svg>')
    return "\n".join(parts) + "\n"


def benchmark_csv(rows):
    """Machine-readable paired evidence; absent metrics remain empty."""
    import csv
    import io
    stream = io.StringIO(newline="")
    fields = ("case", "pulse_load_N", "status", "source_sha", *PAIR_KEYS)
    writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({key: row.get(key, "") for key in fields})
    return stream.getvalue()


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--source-sha")
    parser.add_argument("--benchmark", action="store_true")
    parser.add_argument("--benchmark-svg", type=Path)
    parser.add_argument("--benchmark-csv", type=Path)
    args=parser.parse_args()
    if args.benchmark_csv is not None:
        args.benchmark_csv.write_text(benchmark_csv(benchmark_rows(LEDGER)))
        return
    if args.benchmark_svg is not None:
        args.benchmark_svg.write_text(benchmark_svg(benchmark_rows(LEDGER)))
        return
    if args.benchmark:
        print(json.dumps(benchmark_rows(LEDGER), indent=2, allow_nan=False))
        return
    if not args.source_sha:
        parser.error('--source-sha is required for simulation')
    case=next_case(LEDGER)
    if case is None:
        print("Registered queue complete; no new experiment or commit.")
        return
    execute(case,OUTPUT/case[0],LEDGER,args.source_sha)

if __name__=="__main__": main()
