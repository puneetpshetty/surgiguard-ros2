# Synthetic contact force audit

## v0.43.0 physics-rate force audit
Native v0.42.1 run 47676415580 and general run 47676415592 succeeded. Artifact 15999052860: 30/100 contact frames, peak sampled normal force 0.131207965 N, peak mount displacement 2.493294 mm, tip RMSE 2.431965 mm. New opt-in physics-rate audit retains 25 Hz video and prior default sampling, records 2000 post-step solver samples, normal magnitude time integral, spring load proxy and distant negative control. Not a net wrench, tissue model or force controller. New runtime pending. Next validate audit then closed-loop synthetic force regulation.
