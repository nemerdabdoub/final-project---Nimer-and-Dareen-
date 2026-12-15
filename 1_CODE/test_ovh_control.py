"""15.12: checks for ovh_control.ovh_push (python test_ovh_control.py)"""
from ovh_control import ovh_push as P
K, D, MX = 0.5, 0.08, 0.15
ok = 0; n = 0
def check(name, cond):
    global ok, n
    n += 1; ok += bool(cond); print(("PASS " if cond else "FAIL ") + name)
# old rule kept exactly when mn = 0
for e in (-0.45, -0.3, -0.2, -0.1, -0.05, 0, 0.05, 0.1, 0.2, 0.3, 0.45):
    old = 0.0 if abs(e) <= D else max(-MX, min(MX, K * (e - (1 if e > 0 else -1) * D)))
    check(f"mn=0 same as old code at e={e}", abs(P(e, K, D, MX) - old) < 1e-12)
# dead band: no push even with mn
check("inside dead band -> 0 (mn 0.10)", P(0.07, K, D, MX, 0.10) == 0 and P(-0.08, K, D, MX, 0.10) == 0)
# just outside: starts at the minimum
check("just outside -> ~0.10", abs(P(0.081, K, D, MX, 0.10) - 0.1005) < 1e-9)
# direction kept (user right -> + side)
check("sign follows the error", P(0.2, K, D, MX, 0.10) > 0 and P(-0.2, K, D, MX, 0.10) < 0)
# grows with the error, never above the cap
vals = [P(e / 100, K, D, MX, 0.10) for e in range(9, 50)]
check("never shrinks as the error grows", all(b >= a for a, b in zip(vals, vals[1:])))
check("never above the cap 0.15", max(vals) <= MX + 1e-12)
check("cap 0.30 respected", P(0.49, 1.0, D, 0.30, 0.10) <= 0.30)
# the 9.12 case: after a step she is ~15-20 % off centre
check("15 % off: old 0.035 (Neo ignores) -> new 0.135", abs(P(0.15, K, D, MX) - 0.035) < 1e-9 and abs(P(0.15, K, D, MX, 0.10) - 0.135) < 1e-9)
print(f"{ok}/{n} PASS")
