# Level 2 — Engineering Answers

### 1. Black Box Design
I chose a persistent JSON handover (`candidate/black-box/handover.json`) supported by a Python lookup utility (`lookup.py`). JSON provides a structured way to separate verified facts, outdated claims, unchecked claims, workcell changes, code references and next actions. The lookup utility allows a new engineer or AI assistant to retrieve this information without reading all seven shift records.

### 2. Contradictions Caught
One outdated claim stated that the central barrier was 0.28 m tall; MC-412 and simulator environment data confirmed that it had been replaced with a 0.42 m barrier. Another claim restricted speedScale to 0.80, but `packages/robot-model/index.js` confirms the permitted range is 0.05–1.0. I also identified that the reported gripping problem was a transient `GRIPPER_SLIP_FAULT`, not an IK accuracy issue, using REC-06 and the simulator trace.

### 3. Optimization Hypothesis & Result
My hypothesis was that higher permitted movement speeds, shorter hover distances and more efficient route ordering could reduce cycle time and unnecessary TCP movement. I changed FAST/SLOW from 0.7/0.4 to 1.0/1.0, reduced HOVER from 0.20 m to 0.12 m, adjusted route candidates and grip retry behaviour, and removed an unnecessary post-placement retreat command.

The corrected benchmark covered all six required scenarios with five runs per scenario. Average simulation time improved from 8.7205 s to 5.3297 s (38.88% faster). Average joint movement decreased from 10.5614 rad to 9.4278 rad (10.72% reduction). Average TCP path length decreased from 2.3938 m to 1.8645 m (22.11% reduction). Average command count decreased from 10.5 to 8.5 (19.05% reduction). All 30 runs passed.

### 4. Trade-Offs & Continuity
The shorter hover distance and faster movement reduce cycle time but also reduce the approach margin and slower-motion protection near pick and place operations. The corrected benchmark recorded 30/30 successful runs, zero collisions, zero constraint violations and zero placement error across the six scenarios. These results provide stronger reliability evidence but do not establish reliability across every possible scenario and seed.

The Black Box separates verified facts from outdated and unchecked claims and provides a lookup script and code map. A separate fresh-AI handover test has not yet been performed.
