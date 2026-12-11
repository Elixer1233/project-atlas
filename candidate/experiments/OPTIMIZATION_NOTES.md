# Level 2 — Optimization Notes

## 1. Baseline

The original Level 1 controller was benchmarked across all six required scenarios using 2 seeded runs per scenario, starting at seed 100.

Source: `candidate/experiments/baseline_metrics.json`

| Metric | Original Baseline |
|---|---:|
| Successful runs | 12/12 |
| Average simulation time | 8.7205 s |
| Average joint movement | 10.5614 rad |
| Average TCP path length | 2.3938 m |
| Average command count | 10.5 |
| Collisions | 0 |
| Constraint violations | 0 |

## 2. Optimization Hypothesis

The controller could reduce cycle time and unnecessary movement by:
- Using the permitted maximum movement speedScale.
- Reducing unnecessary hover travel.
- Improving route candidate ordering.
- Avoiding repeated approach movements during gripper-slip recovery.

## 3. Changes Implemented

- FAST and SLOW speedScale changed from 0.7/0.4 to 1.0/1.0.
- HOVER reduced from 0.20 m to 0.12 m.
- Route candidate ordering and candidate X/Z values adjusted.
- Gripper retry logic changed to retry in place after rescanning the object.
- Post-placement retreat command removed.
- Restored the Atlas client reference (`self.c = c`).
- Added the Python executable entry point to initialize the client, execute `run_mission()`, and close the connection.

No collision detection code or package files were intentionally modified.

## 4. Corrected Before-and-After Results

The corrected controller was benchmarked across all six required scenarios using 5 seeded runs per scenario, starting at seed 100.

Source: `logs/benchmark_2026-12-11T07-29-47-638Z.json`

| Metric | Original Baseline | Corrected Optimized | Improvement |
|---|---:|---:|---:|
| Average simulation time | 8.7205 s | 5.329 s | 38.89% faster |
| Average joint movement | 10.5614 rad | 9.4278 rad | 10.73% reduction |
| Average TCP path length | 2.3938 m | 1.8645 m | 22.11% reduction |
| Average command count | 10.5 | 8.5 | 19.05% reduction |
| Successful runs | 12/12 | 30/30 | 100% |
| Collisions | 0 | 0 | No increase |
| Constraint violations | 0 | 0 | No increase |

### Per-scenario reliability

| Scenario | Successful runs | Average time |
|---|---:|---:|
| baseline | 5/5 | 4.4874 s |
| obstacle_barrier | 5/5 | 5.0195 s |
| obstacle_pillar_shifted | 5/5 | 6.1524 s |
| obstacle_inner_block | 5/5 | 5.0452 s |
| efficiency_corridor | 5/5 | 5.5339 s |
| soak_test_fault | 5/5 | 5.7356 s |

## 5. Debugging and Verification

An initial extended benchmark reported 0/30 successes. Investigation identified that the Python controller lacked an executable entry point, so `run_mission()` was never called. The Atlas client reference was also restored.

After correcting these issues, the baseline scenario passed and the full six-scenario benchmark achieved 30/30 successful runs.

The corrected benchmark recorded zero collisions and zero constraint violations.

## 6. Trade-offs and Limitations

The optimization improved simulation time, joint movement, TCP path length, and command count. However, using speedScale 1.0 for both FAST and SLOW and reducing hover distance reduces the movement safety margin.

The 30 successful seeded runs provide stronger reliability evidence than the initial two-run comparison, but do not establish long-term reliability across every possible scenario and seed.

## 7. Next Verification

- Run `npm run validate -- --level 2`.
- Confirm the Level 2 validation result.
- Review the final Git changes.
- Commit the required candidate artifacts and `assessment/results.json`.
