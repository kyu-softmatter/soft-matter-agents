"""Feasibility probe: Stokeslet boundary-element mobility of a rigid sphere near a
no-slip plane wall, using Blake's image system as the Green's function so only
the sphere surface is discretised. Units: a = 1, eta = 1/(6 pi) so mu0 = 1.
Not a run and not a result: a measurement of whether the method converges."""
import numpy as np, sys, json, time, warnings
warnings.filterwarnings("ignore")
from scipy.linalg import lu_factor, lu_solve

def mesh(h, lmin_fac=0.3, lmax=0.12, grade=0.35):
    gap = h - 1.0
    lmin = min(lmax, max(lmin_fac * gap, 0.004))
    # polar angle from the south pole (the gap side)
    th = [0.0]; pts = [(0, 0, -1)]; area = []
    t = 0.0; rings = []
    while True:
        l = min(lmax, lmin + grade * t)
        t_new = t + l
        if t_new >= np.pi - 0.5 * l:
            break
        rings.append((t, t_new)); t = t_new
    rings.append((t, np.pi))
    P = []; A = []
    # first band: pole cap point
    for k, (t0, t1) in enumerate(rings):
        band = 2 * np.pi * (np.cos(t0) - np.cos(t1))
        if k == 0 or k == len(rings) - 1:
            tc = 0.0 if k == 0 else np.pi
            P.append((0.0, 0.0, -np.cos(tc))); A.append(band); continue
        tm = 0.5 * (t0 + t1)
        l = t1 - t0
        n = max(3, int(round(2 * np.pi * np.sin(tm) / l)))
        ph = (np.arange(n) + 0.5 * (k % 2)) * 2 * np.pi / n
        for p in ph:
            P.append((np.sin(tm) * np.cos(p), np.sin(tm) * np.sin(p), -np.cos(tm)))
            A.append(band / n)
    return np.array(P), np.array(A)

def blake(x, y, hy):
    """G_ij(x; y) such that u_i = G_ij F_j/(8 pi eta); wall z=0, source height hy.
    x: (M,3) field, y: (M,3) sources, hy: (M,). Returns (M,3,3)."""
    r = x - y
    R = x - y * np.array([1, 1, -1])
    def S(v):
        d = np.linalg.norm(v, axis=-1)[..., None, None]
        return np.eye(3) / d + v[..., :, None] * v[..., None, :] / d**3
    Rn = np.linalg.norm(R, axis=-1)[..., None, None]
    Ri = R[..., :, None]; Rk = R[..., None, :]; R3 = R[..., 2][..., None, None]
    I = np.eye(3); e3 = np.zeros(3); e3[2] = 1
    h = hy[..., None, None]
    D = (h * (I / Rn**3 - 3 * Ri * Rk / Rn**5)
         + e3[:, None] * Rk / Rn**3
         - (I * R3 + Ri * e3[None, :]) / Rn**3
         + 3 * Ri * R3 * Rk / Rn**5)
    M = np.diag([1.0, 1.0, -1.0])
    return S(r) - S(R) + 2 * h * D @ M

def image_only(x, y, hy):
    R = x - y * np.array([1, 1, -1])
    Rn = np.linalg.norm(R, axis=-1)[..., None, None]
    Ri = R[..., :, None]; Rk = R[..., None, :]; R3 = R[..., 2][..., None, None]
    I = np.eye(3); e3 = np.zeros(3); e3[2] = 1; h = hy[..., None, None]
    SR = I / Rn + Ri * Rk / Rn**3
    D = (h * (I / Rn**3 - 3 * Ri * Rk / Rn**5) + e3[:, None] * Rk / Rn**3
         - (I * R3 + Ri * e3[None, :]) / Rn**3 + 3 * Ri * R3 * Rk / Rn**5)
    return -SR + 2 * h * D @ np.diag([1.0, 1.0, -1.0])

def solve(h, wall=True, **kw):
    P, A = mesh(h, **kw)
    N = len(P)
    X = P + np.array([0, 0, h])
    eta = 1 / (6 * np.pi)
    K = np.zeros((3 * N, 3 * N))
    for i in range(N):
        xi = np.repeat(X[i:i + 1], N, axis=0)
        if wall:
            G = blake(xi, X, X[:, 2])
        else:
            r = xi - X; d = np.linalg.norm(r, axis=1)[:, None, None]
            with np.errstate(divide='ignore', invalid='ignore'):
                G = np.eye(3) / d + r[:, :, None] * r[:, None, :] / d**3
        G[i] = 0.0
        if wall:
            G[i] = image_only(X[i:i + 1], X[i:i + 1], X[i:i + 1, 2])[0]
        G = G * A[:, None, None] / (8 * np.pi * eta)
        # self disc term: (rho/(8 eta)) (3I - nn), on top of image part
        rho = np.sqrt(A[i] / np.pi); n = P[i]
        G[i] += rho / (8 * eta) * (3 * np.eye(3) - np.outer(n, n))
        K[3 * i:3 * i + 3, :] = G.transpose(1, 0, 2).reshape(3, 3 * N)
    lu = lu_factor(K)
    rel = P  # position relative to centre
    Rm = np.zeros((6, 6))
    for m in range(6):
        U = np.zeros(3); W = np.zeros(3)
        if m < 3: U[m] = 1
        else: W[m - 3] = 1
        u = U + np.cross(W, rel)
        f = lu_solve(lu, u.ravel()).reshape(N, 3)
        F = (f * A[:, None]).sum(0); T = np.cross(rel, f * A[:, None]).sum(0)
        Rm[:3, m] = F; Rm[3:, m] = T
    Mob = np.linalg.inv(Rm)
    return N, Mob[0, 0], Mob[2, 2], Rm[0, 0], Rm[2, 2]

if __name__ == '__main__':
    import platform, scipy
    hs = json.loads(sys.argv[1]); ss = json.loads(sys.argv[2])
    print(json.dumps(dict(python=sys.version.split()[0], numpy=np.__version__, scipy=scipy.__version__, machine=platform.node())), flush=True)
    for h in hs:
        for s in ss:
            t = time.time()
            if h is None:
                N, mx, mz, rx, rz = solve(10.0, wall=False, lmax=0.12*s, lmin_fac=1, grade=0)
            else:
                N, mx, mz, rx, rz = solve(h, lmax=0.12*s, lmin_fac=0.2*s, grade=0.35*s)
            print(json.dumps(dict(h=h, s=s, N=N, mu_par=mx, mu_perp=mz, sec=round(time.time()-t,1))), flush=True)
