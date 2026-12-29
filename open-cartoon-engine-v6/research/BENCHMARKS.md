# Benchmark suite and acceptance criteria

These are proposed production tests. Passing the included metadata validator is necessary but not sufficient. Rendered artwork and performance must be evaluated by a human or qualified visual reviewer. Never call a sample "generative quality" solely because it decodes, is 3D, or uses a cel shader.

| ID | Test clip | Required visible evidence | Automatic tests | Failure example |
|---|---|---|---|---|
| B01 | 5s held dialogue, two actors | Emotional intent, listener reaction, full-body planted hold, distinct faces | Rig/root/hand tracks static where declared; mouth event bounded | Every hand oscillates or whole head bobs |
| B02 | 5s cup handoff | Visible approach, finger closure, transfer, owner change, response | Contacts and handoff state, no prop teleport | Floating cup or hand never touches it |
| B03 | 6s sit down | Anticipation, hip lowering, seat support, feet planted, garment folds | Floor/seat collision, planted foot drift | Character slides down vertically |
| B04 | 6s walk and stop | Weight transfer, foot roll, stop settles | Contact windows, root motion, no loop after stop | Infinite walk in place |
| B05 | 5s facial reaction | Gaze before head, asymmetrical brow and mouth, emotional shift | Event timeline, stable character ID | Static frontal avatar plus one blink |
| B06 | 10s room coverage | Reverse angle and close-up consistent layout, window and shadows | Same location asset hash and prop ledger | Room layout or shirt changes on cut |
| B07 | 8s street view | Modeled depth, vehicles on road, perspective, buildings and background layers | Collision, transform continuity, fixed seed | Car floats or buildings reset |
| B08 | 8s hybrid stylization | Shape readability, stable line art, cloth/hair details | Line flicker and color drift on hold; inspect optical flow | Crawling strokes or flat shader sphere |
| B09 | 15s narrative edit | Establishment, action, reaction, clear motivation for cut | Exact shot coverage; ledger across cut | Random cemetery or new room inserted |
| B10 | 30s flashback and return | Visually marked separate context, original scene resumes, audio aligns | Context stack; explicit return and original prop state | Unexplained scene reset |
| B11 | 4s physical still | A true held pose is allowed; environmental motion only if intended | Exact hold per channel, no scale pulse | 90-unit vertical hand oscillation |
| B12 | 5s image-to-rig turnaround | Stable face identity and plausible new angle | Asset provenance, matching named controls | Flat raster face stretched across head |

Score each rendered clip 0–4 in each category: visual design, anatomy, face/emotion, environment, lighting, motion/weight, contact/occlusion, continuity, camera, audio/edit (if applicable). 0 missing; 1 broken/primitive; 2 recognizable but stiff; 3 believable and intentional; 4 polished. Use two reviewers when possible; retain the actual movie, timestamped observations and settings. Require no critical errors and at least 3 in each applicable category before expanding to long scenes. This threshold is a proposed project policy, not a calibrated industry benchmark. Never count archived failures as passing examples.

Comparison protocol: same script, duration, camera goals and character count. Show clips in random order without renderer/model name. Evaluate first silent, then with sound. Review at phone resolution and frame step. Report individual failure timestamps, not only average scores. Track objective metrics alongside human scores; do not replace artistic assessment with CLIP, FID, optical flow or a single scalar. Reference videos are visual target only; do not redistribute or train on them without rights.

Regression controls: intentionally wiggle hands, move a planted foot, teleport prop, reset location on cut, omit frames, provide a static avatar for an action scene, use duplicate camera crop, and alter character clothing between shots. Automated validator must reject applicable structural errors. Visual review must reject visually wrong but structurally legal clips. Re-run the same test after code or asset changes.
