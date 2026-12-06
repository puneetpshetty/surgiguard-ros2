# Dual articulated prototype — v0.17.0

Original synthetic geometry derived from the repository's isolated v0.16 single-arm model. No third-party assets or commercial geometry. The original models are unchanged.

Two fixed-pivot RCM assemblies, 180 mm apart, each have seven scalar joints and named motors. Every primitive in each assembly receives a distinct cross-arm collision mask, including proximal frames and distal jaws. Same-arm contact remains disabled; engine exclusions for fixed bodies still apply.

Paired experiment: identical insertion, wrist and jaw commands, with crossing versus reduced proximal yaw reference. Native stepping records actual contact count, peak instantaneous contact-force norm, reference and measured joints at each 2 ms step. Camera MP4 uses synchronized actual native scenes and discrete engine-reported all-cross-pair distance at 25 fps. This is a scripted reference comparison, not an adaptive collision avoidance controller, swept-volume guarantee, or clinical evaluation.

Reproduce: `pip install '.[test,visual,physics]'`; `python -m pytest -q tests/test_dual_articulated.py`; `MUJOCO_GL=egl python -m surgiguard.dual_articulated`. Outputs results/dual_articulated/{crossing.csv,separated.csv,summary.json} and media/dual_articulated/v0.17.0_dual_articulated.mp4.

Native tests, metrics and rendering pending push CI. Local MuJoCo unavailable: pip install mujoco==3.3.7 returned No matching distribution found. No new performance claims. Next ticket: measured full-link clearance traces and predictive coordinated reference governor, with held-out seeds and a paired baseline.

Initial v0.17 push CI 47597335441 failed during test collection because of invalid chained assignment to a negated expression. Corrected mirrored wrist-yaw assignment in follow-up commit; native verification pending new CI.
