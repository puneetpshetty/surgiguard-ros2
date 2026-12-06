# Synthetic needle baseline v0.39.0
Original 12 mm radius semicircular needle, 16 capsule segments, rigid virtual grasp on needle-driver wrist. Four-second joint-space reference, independent native FK target and measured tip telemetry, 2000 physics steps, 5 mm RMSE regression gate, native MP4. Needle contacts deliberately disabled; no grasp mechanics, puncture, tissue, suturing or safety claim. CI pending. Next add physical contact and independently defined task targets.


## v0.40.0
v0.39.0 native run 47646932493: 2 tests passed, 2000 samples, tip RMSE 2.836049 mm, maximum 4.071312 mm, zero contact samples with needle contacts disabled. Artifact 15986790739; general run 47646932597 succeeded. New independent world-frame closed path and bounded damped least-squares IK on six arm-A axes; 5 mm RMSE gate and nontrivial motion test. Native CI pending; rigid grasp remains, no tissue or physical grasp claim. Next contact-enabled grasp and tissue surrogate.