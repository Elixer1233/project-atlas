"""ATLAS-6R Level 1 controller (simple version).
Idea: for every move, try a short list of routes (direct, lift-over, go-around)
and use the first one that the free checkCollision tool approves."""
import sys
import math
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "sdk" / "python"))
from atlas_client import AtlasClient  # noqa: E402

FAST, SLOW = 1.0, 1.0            # speedScale values (must stay <= 1.0)
HOVER = 0.12                     # hover height above pick/place point
CLEAR = 0.01                     # clearance demanded on transit routes (empty gripper)
XS = (0.50, 0.42, 0.60, 0.30, 0.72)    # try station-line x=0.50 before pulling in/out
ZS = (0.38, 0.48, 0.58, 0.70, 0.90)    # candidate transit heights (0.38/0.48 fit efficiency_corridor)

def d(r):
    return r.get("data", r)


class Arm:
    def __init__(self, c):
        self.c = c
        # While holding the module, the box touches the gripper jaws, so the
        # reported clearance is ~0. Real collisions are still caught by "colliding".
        self.clear = CLEAR

    def state(self):
        return d(self.c.get_robot_state())

    def ik(self, pos, yaw, seed):
        pose = d(self.c.create_top_down_pose(list(pos), yaw))
        res = self.c.solve_ik(pose, {"seedJoints": list(seed)})
        if not res.get("ok"):
            return None
        best, bd = None, 1e9
        for s in d(res).get("allSolutions", []):
            j = s["joints"]
            if abs(j[3]) > 1.0:              # skip flipped-wrist solution
                continue
            dist = math.dist(j, seed)
            if dist < bd:
                best, bd = j, dist
        return best

    def safe(self, a, b, need):
        r = self.c.check_collision({"fromJoints": list(a), "toJoints": list(b)})
        if not r.get("ok"):
            return False, str(r)[:200]
        x = d(r)
        clr = x.get("minClearance")
        ok = (not x.get("colliding")) and (clr is None or clr >= need)
        return ok, f"colliding={x.get('colliding')} minClearance={clr}"

    def routes(self, cur, goal):
        yield []                                             # 1. straight there (1 move)
        for x in XS:                                         # 2. via a middle point (2 moves)
            for z in ZS:
                yield [(x, 0.0, z)]
        for z in ZS:                                         # 3. lift, cross over, lower (3 moves)
            yield [(cur[0], cur[1], z), (goal[0], goal[1], z)]
        for x in XS:                                         # 4. lift, go around, lower (4 moves)
            for z in ZS:
                yield [(cur[0], cur[1], z), (x, 0.0, z), (goal[0], goal[1], z)]

    def go(self, goal, yaw, speed=FAST, direct_only=False):
        """direct_only = short vertical move (descend/lift): only 'colliding' must be False."""
        start = self.state()
        cur = start["endEffectorPose"]["position"]
        need = 0.0 if direct_only else self.clear
        why = "no IK solution"
        for via in self.routes(cur, goal):
            if direct_only and via:
                break
            chain, ok = [start["joints"]], True
            for p in list(via) + [goal]:
                j = self.ik(p, yaw, chain[-1])
                if j is None:
                    ok = False
                    break
                chain.append(j)
            if not ok:
                continue
            results = [self.safe(a, b, need) for a, b in zip(chain, chain[1:])]
            if all(r[0] for r in results):
                for j in chain[1:]:
                    r = self.c.move_joints(j, {"speedScale": speed})
                    if not r.get("ok"):
                        print("  move failed:", r.get("code"), r.get("message"), flush=True)
                        return False
                if via:
                    print(f"  route used {len(via)} via point(s)", flush=True)
                return True
            why = next(r[1] for r in results if not r[0])
        if direct_only:
            print("  [why refused]", why, "| goal", [round(v, 3) for v in goal], flush=True)
        return False


def read_object(c, oid, n=5):
    """Average several scans so bounded sensor noise does not bias the grasp."""
    P, Y = [], []
    for _ in range(n):
        for o in d(c.scan_environment())["objects"]:
            if o["id"] == oid:
                P.append(o["position"])
                Y.append(o.get("yaw") or 0.0)
    pos = [sum(p[i] for p in P) / len(P) for i in range(3)]
    yaw = sum(Y) / len(Y)
    yaw = (yaw + math.pi / 4) % (math.pi / 2) - math.pi / 4   # box is 90-degree symmetric
    return pos, yaw


def holding(c, oid):
    return d(c.inspect_gripper()).get("holdingObjectId") == oid


def run_mission(c: AtlasClient) -> None:
    arm = Arm(c)
    env = d(c.scan_environment())
    oid = env["objects"][0]["id"]
    dest = env["destination"]["position"]
    print(f"[mission] {env['scenarioId']} | obstacles: {len(env['obstacles'])}", flush=True)

    # ---------------- PICK (approach once, retry slip in-place) ----------------
    arm.clear = CLEAR
    pos, yaw = read_object(c, oid)
    hover = [pos[0], pos[1], pos[2] + HOVER]
    print(f"[pick] object at {[round(v, 3) for v in pos]}", flush=True)
    if not arm.go(hover, yaw):
        print("[pick] no safe route to hover point", flush=True)
        return
    if not arm.go(pos, yaw, SLOW, direct_only=True):
        print("[pick] cannot descend safely", flush=True)
        return

    held = False
    for attempt in range(1, 5):
        r = c.close_gripper()
        print(f"[pick] attempt {attempt} closeGripper ->", r.get("code"), flush=True)
        if r.get("ok") and holding(c, oid):
            arm.clear = 0.0                      # box now touches the jaws
            arm.go(hover, yaw, SLOW, direct_only=True)
            if holding(c, oid):
                held = True
                break
        print("[pick] grip failed -> reopen and retry in-place", flush=True)
        c.open_gripper()
        pos, yaw = read_object(c, oid)
        tcp_now = arm.state()["endEffectorPose"]["position"]
        if math.dist(tcp_now, pos) > 0.005:
            arm.go(pos, yaw, SLOW, direct_only=True)
    if not held:
        print("[error] could not pick the object", flush=True)
        return

    # ---------------- where is the object relative to the TCP? ----------------
    tcp = arm.state()["endEffectorPose"]["position"]
    obj = [o for o in d(c.scan_environment())["objects"] if o["id"] == oid][0]["position"]
    off = [obj[i] - tcp[i] for i in range(3)]
    if any(abs(v) > 0.1 for v in off):
        off = [0.0, 0.0, 0.0]
    print("[place] object offset from TCP:", [round(v, 3) for v in off], flush=True)

    # ---------------- PLACE ----------------
    base = [dest[i] - off[i] for i in range(3)]
    if not arm.go([base[0], base[1], base[2] + HOVER], yaw):
        print("[error] no safe route to place hover point", flush=True)
        return
    placed = False
    for extra in (0.005, 0.012, 0.02):
        if arm.go([base[0], base[1], base[2] + extra], yaw, SLOW, direct_only=True):
            placed = True
            break
    if not placed:
        print("[error] cannot descend to place", flush=True)
        return
    r = c.open_gripper()
    print("[place] openGripper ->", r.get("code"), flush=True)
    print("[done]", d(c.get_mission_status()).get("reason"), flush=True)


if __name__ == "__main__":
    client = AtlasClient()
    try:
        run_mission(client)
    finally:
        client.close()
