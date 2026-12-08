"""Isolated synthetic free-needle contact fixture, not an OEM gripper."""
from math import isfinite


def build_fixture(*, jaw_half_gap_m: float = .0018, friction: float = .5):
    """Return MJCF with a free capsule and two fixed opposing jaw surfaces."""
    if not isfinite(jaw_half_gap_m) or jaw_half_gap_m <= 0:
        raise ValueError("invalid jaw gap")
    if not isfinite(friction) or friction < 0:
        raise ValueError("invalid friction")
    x = jaw_half_gap_m + .002
    return f"""<mujoco model="synthetic_pinch">
      <compiler angle="radian"/>
      <option timestep=".002" gravity="0 0 0"/>
      <worldbody>
        <geom name="left_jaw" type="box" pos="{-x} 0 0" size=".002 .01 .01" friction="{friction} .005 .0001"/>
        <geom name="right_jaw" type="box" pos="{x} 0 0" size=".002 .01 .01" friction="{friction} .005 .0001"/>
        <body name="free_needle">
          <freejoint/>
          <geom name="needle" type="capsule" size=".002 .006" mass=".002" friction="{friction} .005 .0001"/>
        </body>
      </worldbody>
    </mujoco>"""


def contact_normals(mj, model, data):
    """Sum solver normal magnitudes by named jaw, excluding unrelated contacts."""
    needle = mj.mj_name2id(model, mj.mjtObj.mjOBJ_GEOM, "needle")
    jaws = [mj.mj_name2id(model, mj.mjtObj.mjOBJ_GEOM, n)
            for n in ("left_jaw", "right_jaw")]
    if min([needle, *jaws]) < 0:
        raise ValueError("missing fixture geometry")
    import numpy as np
    totals = [0., 0.]
    for i in range(data.ncon):
        c = data.contact[i]
        for j, jaw in enumerate(jaws):
            if {c.geom1, c.geom2} == {needle, jaw}:
                wrench = np.zeros(6)
                mj.mj_contactForce(model, data, i, wrench)
                if not isfinite(wrench[0]):
                    raise ValueError("nonfinite contact force")
                totals[j] += max(0., float(wrench[0]))
    return tuple(totals)
