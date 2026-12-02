"""Five deliberately simplified, synthetic planar surgical analogues."""
from dataclasses import dataclass
import numpy as np

@dataclass(frozen=True)
class Disc:
    center: tuple
    radius: float
    amplitude: tuple=(0.,0.)
    frequency: float=0.7
    def state(self,t):
        w=2*np.pi*self.frequency
        return np.array(self.center)+np.array(self.amplitude)*np.sin(w*t), np.array(self.amplitude)*w*np.cos(w*t)

@dataclass(frozen=True)
class Scenario:
    name: str
    label: str
    starts: tuple
    goals: tuple
    obstacles: tuple
    description: str

SCENARIOS={s.name:s for s in [
 Scenario('soft_tissue','Soft-tissue protection',((-.055,-.009),),((.056,.009),),(Disc((0,0),.017,(.0,.006),.35),), 'Moving restricted region; tissue motion surrogate.'),
 Scenario('orthopedic','Orthopedic boundary tracking',((-.055,-.022),),((.055,.021),),(Disc((-.014,.008),.014),Disc((.015,.009),.014)), 'Two protected regions adjacent to a tool path; registration drift surrogate.'),
 Scenario('endoscopic','Endoscopic navigation',((-.058,-.019),),((.058,.02),),(Disc((-.013,.014),.014),Disc((.018,-.018),.014)), 'Narrow passage surrogate; no flexible catheter mechanics.'),
 Scenario('multi_arm','Multi-instrument coordination',((-.055,-.001),(.055,.001)),((.055,-.001),(-.055,.001)),(), 'Two independently commanded instrument tips share a workspace; not full-link collision.'),
 Scenario('suturing','Needle-path precision',((-.055,-.024),),((.052,.027),),(Disc((-.008,0),.014,(.003,0),.5),), 'Needle-tip path surrogate; no needle penetration or suture model.')
]}
