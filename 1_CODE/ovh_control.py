"""15.12: overhead (camera -90) slide push from the user's offset in the picture. One place, so it can be tested alone.
e    = offset from the picture centre, share of the picture (-0.5 .. 0.5)
dead = no push inside +-dead (stops jitter around the centre)
k    = gain, mx = max stick (cap)
mn   = MINIMUM push (dead-zone compensation, 15.12): the Neo ignores sticks below ~0.10, so with mn > 0 any offset
       outside the dead band starts at mn and grows with k. mn = 0 = the old rule (push = k * (|e| - dead))."""


def ovh_push(e, k, dead, mx, mn=0.0):
    if abs(e) <= dead:
        return 0.0
    s = 1.0 if e > 0 else -1.0
    p = mn + k * (abs(e) - dead)
    return s * min(p, mx)
