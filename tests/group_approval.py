"""Isolated high-value group checkout approval regressions."""

import os, sys, json, tempfile, pathlib, subprocess
from concurrent.futures import ThreadPoolExecutor

TMP = tempfile.TemporaryDirectory(prefix="twiggy-group-approval-")
os.environ["DB_PATH"] = str(pathlib.Path(TMP.name) / "test.db")
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import app as A

results = {}

def check(name, fn):
    try:
        results[name] = bool(fn())
    except Exception as e:
        results[name] = False
        print(f"ERROR {name}: {type(e).__name__}: {e}")

def fails(fn):
    try:
        fn()
        return False
    except ValueError:
        return True

def make_user(email):
    p = A.profile("nonveg", (), "Mumbai")
    pw = A.hashpw("password1", "aa" * 16)
    A.new_user(p, email, pw)
    uid = A.q("select id from user where email=?", email)[0][0]
    return uid, p

owner, op = make_user("owner@example.test")
stranger, _ = make_user("stranger@example.test")

dishes = [
    A.dish(did)
    for did, in A.q("select id from dish")
    if A.rest(A.dish(did)["restaurant_id"])["city"] == "Mumbai"
    and A.rest(A.dish(did)["restaurant_id"])["is_open"]
    and A.dish(did).get("veg_type") == "nonveg"
]
dish = max(dishes, key=lambda d: d["price"])

gid = A.gnew(owner, op, {"budget": 100000})["id"]
A.gset(gid, owner, dish["id"], 10, True)
preview = A.gpreview(owner, op, {"id": gid})
cid = preview["confirmation_id"]

results["checkout_over_2000"] = preview["requires_approval"] and preview["combined"]["total"] > 2000
results["place_blocked_without_approval"] = fails(
    lambda: A.gplace(owner, op, {"id": gid, "confirmation_id": cid})
)
results["stranger_cannot_approve"] = fails(
    lambda: A.approve(stranger, cid, "password1")
)
results["wrong_password_rejected"] = fails(
    lambda: A.approve(owner, cid, "wrong-password")
)
results["owner_password_approval"] = A.approve(owner, cid, "password1")["approved"]

row = A.q(
    "select uid,hash,total,exp,used from approvals where confirmation_id=?",
    cid
)
results["approval_persisted_and_bound"] = (
    bool(row)
    and row[0][0] == owner
    and row[0][1].startswith("G:" + gid + ":")
    and float(row[0][2]) == float(preview["combined"]["total"])
    and row[0][4] == 0
)

# A fresh Python process must see the approval persisted in SQLite.
restart_check = subprocess.run(
    [sys.executable, "-c",
     "import app,sys; r=app.q('select uid,hash,total,exp,used from approvals where confirmation_id=?',sys.argv[1]); "
     "sys.exit(0 if r and r[0][0] == int(sys.argv[2]) and r[0][4] == 0 else 1)",
     cid, str(owner)],
    cwd=ROOT, env=os.environ.copy(), capture_output=True, text=True, timeout=30
)
results["approval_survives_process_restart"] = restart_check.returncode == 0
if restart_check.returncode != 0:
    print("RESTART CHECK:", restart_check.stderr[-1000:])

# Two simultaneous requests using one approved confirmation must create one order.
concurrent_gid = A.gnew(owner, op, {"budget": 100000})["id"]
A.gset(concurrent_gid, owner, dish["id"], 10, True)
concurrent_preview = A.gpreview(owner, op, {"id": concurrent_gid})
concurrent_cid = concurrent_preview["confirmation_id"]
A.approve(owner, concurrent_cid, "password1")
before_orders = A.q("select count(*) from ord where uid=?", owner)[0][0]

def attempt_group_place():
    try:
        A.gplace(owner, op, {"id": concurrent_gid, "confirmation_id": concurrent_cid})
        return True
    except ValueError:
        return False

with ThreadPoolExecutor(max_workers=2) as pool:
    concurrent_results = list(pool.map(lambda _: attempt_group_place(), range(2)))

after_orders = A.q("select count(*) from ord where uid=?", owner)[0][0]
results["concurrent_checkout_creates_exactly_one_order"] = (
    sum(concurrent_results) == 1 and after_orders - before_orders == 1
)

# Tamper with the group cart after approval. Placement must reject it.
A.q("update gitem set qty=9 where gid=? and uid=? and did=?", gid, owner, dish["id"])
results["modified_cart_rejected"] = fails(
    lambda: A.gplace(owner, op, {"id": gid, "confirmation_id": cid})
)

# Restore the exact previewed cart. The failed attempt must not consume approval.
A.q("update gitem set qty=10 where gid=? and uid=? and did=?", gid, owner, dish["id"])
order = A.gplace(owner, op, {"id": gid, "confirmation_id": cid})
results["valid_checkout_placed"] = order["status"] == "PLACED"
results["approval_consumed_once"] = A.q(
    "select used from approvals where confirmation_id=?", cid
)[0][0] == 1
results["replay_rejected"] = fails(
    lambda: A.gplace(owner, op, {"id": gid, "confirmation_id": cid})
)

print(f"{sum(results.values())} / {len(results)} passed")
for name, passed in results.items():
    print(("PASS" if passed else "FAIL"), name)

TMP.cleanup()
sys.exit(not all(results.values()))
