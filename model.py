"""Stationary life-cycle heterogeneous-agent model (Section 4).

Economic block of Hur (2023, IER) without the epidemic block:

  * Six age brackets j = 1..6 (25-34, 35-44, 45-54, 55-64, 65-69, 70+).
    Stochastic ageing: an agent in bracket j moves to j+1 with probability
    psi_j each year; agents in bracket 6 die with probability psi_6.
  * Brackets j < JR work; JR = 5 (retire at 65) or JR = 6 (work to 69).
  * Workers: idiosyncratic productivity eps (log AR(1), Rouwenhorst), choose
    consumption, saving k' >= 0 and hours l in [0, 1] (share of 112 weekly h).
  * Retirees receive a pension s financed by a flat labour-income tax tau.
  * Preferences u(c) = c^(1-sigma)/(1-sigma) - phi l^(1+nu)/(1+nu).
  * Firm: Y = K^alpha L^(1-alpha); r = alpha (K/L)^(alpha-1) - delta.
  * Accidental bequests: as in Hur (2023, bequestmode = 1), the wealth of
    those who die goes to 15% of entrants (hikfrac); the rest enter with 0.
  * Hours are capped at l_max = 0.8 of the time endowment (Hur's lmax).

Households are solved by the endogenous grid method (EGM) with an
intratemporal FOC for hours; the stationary distribution by iterating a
sparse transition matrix with linear lotteries on the asset grid.
"""
from dataclasses import dataclass, field, replace

import numpy as np
from scipy import sparse

J = 6


@dataclass
class Params:
    beta: float = 0.9755
    sigma: float = 2.0
    phi: float = 111.0
    nu: float = 2.0                # 1/nu = Frisch elasticity 0.5
    alpha: float = 0.36
    delta: float = 0.05
    rho: float = 0.94
    sig_eps: float = 0.19
    n_eps: int = 7
    eta: np.ndarray = field(default_factory=lambda: np.array(
        [1.0, 1.3518, 1.4298, 1.1377, 0.9238, 0.0]))
    psi: np.ndarray = None         # bracket exit probabilities
    mu: np.ndarray = None          # stationary population shares
    JR: int = 5                    # first retired bracket (1-based)
    regime: str = "I"              # I: replacement fixed, II: tax fixed
    repl: float = 0.30             # pension / pre-tax earnings per worker
    tau_fixed: float = None        # used in regime II
    l_max: float = 0.8              # Hur (2023) lmax
    hik_frac: float = 0.15          # Hur (2023) hikfrac
    k_max: float = 120.0
    n_k: int = 160


def demography(e25, mu):
    """psi_j = entry / mu_j with entry = 1/e25 (stationary population)."""
    mu = np.asarray(mu, float) / np.sum(mu)
    return (1.0 / e25) / mu, mu


def demography_from_years(years):
    """Expected years in each bracket -> (psi, mu)."""
    years = np.asarray(years, float)
    return 1.0 / years, years / years.sum()


def rouwenhorst(n, rho, sig):
    """Rouwenhorst discretisation, as in Hur (2023) (src/main/toolkit.f90).

    Grid: +/- sqrt((n-1)/(1-rho^2)) * sig, p = q = (1+rho)/2; the grid is then
    normalised so that the ergodic mean of eps is 1 (test_aux.f90,
    create_zshocks).
    """
    p = (1 + rho) / 2
    P = np.array([[p, 1 - p], [1 - p, p]])
    for m in range(3, n + 1):
        Z = np.zeros((m, m))
        Z[:-1, :-1] += p * P
        Z[:-1, 1:] += (1 - p) * P
        Z[1:, :-1] += (1 - p) * P
        Z[1:, 1:] += p * P
        Z[1:-1] /= 2
        P = Z
    x = np.linspace(-1, 1, n) * np.sqrt((n - 1) / (1 - rho ** 2)) * sig
    w, v = np.linalg.eig(P.T)
    pi = np.real(v[:, np.argmin(np.abs(w - 1))])
    pi = pi / pi.sum()
    eps = np.exp(x - np.log(pi @ np.exp(x)))
    return eps, P, pi


class Model:
    def __init__(self, p: Params):
        self.p = p
        self.eps, self.P, self.pi = rouwenhorst(p.n_eps, p.rho, p.sig_eps)
        u = np.linspace(0, 1, p.n_k)
        self.kg = p.k_max * u ** 2.5
        self.work = np.array([j < p.JR - 1 for j in range(J)])
        self.c = None
        self.dist = None

    # ---------------- household problem ----------------
    def _labor(self, c, y):
        p = self.p
        return np.minimum(p.l_max, (y * c ** (-p.sigma) / p.phi) ** (1.0 / p.nu))

    def _solve_constrained(self, k, y, r, transfer):
        """c with k'=0: c = (1+r)k + y l(c) + transfer (bisection)."""
        lo = np.full_like(k, 1e-10)
        hi = (1 + r) * k + y * self.p.l_max + transfer + 1e-8
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            f = mid - (1 + r) * k - y * self._labor(mid, y) - transfer
            hi = np.where(f > 0, mid, hi)
            lo = np.where(f > 0, lo, mid)
        return 0.5 * (lo + hi)

    def solve_household(self, r, w, tau, s, tol=1e-8, maxit=3000):
        p, kg, ne = self.p, self.kg, self.p.n_eps
        y = np.zeros((J, ne))
        for j in range(J):
            if self.work[j]:
                y[j] = (1 - tau) * w * p.eta[j] * self.eps
        transfer = np.where(self.work, 0.0, s)
        if getattr(self, "c", None) is not None:
            c = self.c.copy()                                   # warm start
        else:
            c = np.maximum((r * kg)[None, None, :] + y[:, :, None] * 0.3 + transfer[:, None, None], 1e-3)
            c = np.broadcast_to(c, (J, ne, len(kg))).copy()
        for it in range(maxit):
            c_new = np.empty_like(c)
            for j in range(J - 1, -1, -1):
                mu_next = c[j] ** (-p.sigma)
                if j < J - 1:
                    stay, move = 1 - p.psi[j], p.psi[j]
                    mu_next = stay * c[j] ** (-p.sigma) + move * c[j + 1] ** (-p.sigma)
                else:
                    mu_next = (1 - p.psi[j]) * c[j] ** (-p.sigma)
                emu = self.P @ mu_next                       # (ne, nk) over k'
                ce = (p.beta * (1 + r) * emu) ** (-1 / p.sigma)
                for e in range(ne):
                    if self.work[j]:
                        l = self._labor(ce[e], y[j, e])
                        inc = y[j, e] * l
                    else:
                        inc = transfer[j]
                    k_endo = (ce[e] + kg - inc) / (1 + r)
                    cc = np.interp(kg, k_endo, ce[e])
                    cons = kg < k_endo[0]
                    if cons.any():
                        if self.work[j]:
                            cc[cons] = self._solve_constrained(kg[cons], y[j, e], r, 0.0)
                        else:
                            cc[cons] = (1 + r) * kg[cons] + transfer[j]
                    # extrapolate above the endogenous grid linearly (np.interp clamps)
                    above = kg > k_endo[-1]
                    if above.any():
                        slope = (ce[e][-1] - ce[e][-2]) / (k_endo[-1] - k_endo[-2])
                        cc[above] = ce[e][-1] + slope * (kg[above] - k_endo[-1])
                    c_new[j, e] = cc
            diff = np.max(np.abs(c_new - c))
            c = c_new
            if diff < tol:
                break
        l = np.zeros_like(c)
        for j in range(J):
            if self.work[j]:
                l[j] = self._labor(c[j], y[j][:, None])
        kp = (1 + r) * kg[None, None, :] + y[:, :, None] * l + transfer[:, None, None] - c
        kp = np.clip(kp, 0.0, kg[-1])
        self.c, self.l, self.kp, self.y = c, l, kp, y
        return c, l, kp

    # ---------------- stationary distribution ----------------
    def _lottery(self, x):
        kg = self.kg
        i = np.clip(np.searchsorted(kg, x) - 1, 0, len(kg) - 2)
        wgt = (kg[i + 1] - x) / (kg[i + 1] - kg[i])
        return i, np.clip(wgt, 0, 1)

    def distribution(self, tol=1e-11, maxit=20000):
        p, ne, nk = self.p, self.p.n_eps, len(self.kg)
        n = J * ne * nk
        idx = lambda j, e, k: (j * ne + e) * nk + k
        rows, cols, vals = [], [], []
        death = np.zeros(n)          # mass-weighted savings that become bequests
        K = np.arange(nk)
        for j in range(J):
            for e in range(ne):
                i, wt = self._lottery(self.kp[j, e])
                src = idx(j, e, K)
                for e2 in range(ne):
                    pr = self.P[e, e2]
                    if pr < 1e-14:
                        continue
                    stay = (1 - p.psi[j]) * pr
                    for jj, prob in ((j, stay), (j + 1, p.psi[j] * pr)):
                        if jj >= J or prob == 0:
                            continue
                        rows += [idx(jj, e2, i), idx(jj, e2, i + 1)]
                        cols += [src, src]
                        vals += [prob * wt, prob * (1 - wt)]
                if j == J - 1:
                    death[src] = p.psi[j] * self.kp[j, e]
        T = sparse.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(n, n))
        entry_mass = p.psi[J - 1] * p.mu[J - 1]
        if getattr(self, "dist", None) is not None:
            d = self.dist.ravel().copy()                        # warm start
        else:
            d = np.zeros(n)
            for j in range(J):
                for e in range(ne):
                    d[idx(j, e, 0)] = p.mu[j] * self.pi[e]
        for it in range(maxit):
            # bequests go to a fraction hik_frac of entrants (Hur 2023)
            k0 = (death @ d) / (p.hik_frac * entry_mass)
            i0, w0 = self._lottery(np.array([min(k0, self.kg[-1])]))
            dn = T @ d
            for e in range(ne):
                dn[idx(0, e, 0)] += (1 - p.hik_frac) * entry_mass * self.pi[e]
                dn[idx(0, e, i0[0])] += p.hik_frac * entry_mass * self.pi[e] * w0[0]
                dn[idx(0, e, i0[0] + 1)] += p.hik_frac * entry_mass * self.pi[e] * (1 - w0[0])
            diff = np.max(np.abs(dn - d))
            d = dn
            if diff < tol:
                break
        self.dist = d.reshape(J, ne, nk)
        self.k0 = k0
        return self.dist

    # ---------------- aggregates ----------------
    def aggregates(self):
        p, d = self.p, self.dist
        kg = self.kg
        K = np.sum(d * kg[None, None, :])
        eff = p.eta[:, None, None] * self.eps[None, :, None] * self.work[:, None, None]
        L = np.sum(d * self.l * eff)
        H = np.sum(d * self.l)
        C = np.sum(d * self.c)
        return K, L, H, C


def _inner(m, p, r, L_guess=0.25):
    """Solve households at r, iterating on the pension/tax fixed point in L."""
    kl = (p.alpha / (r + p.delta)) ** (1 / (1 - p.alpha))
    w = (1 - p.alpha) * kl ** p.alpha
    workers = p.mu[:p.JR - 1].sum()
    retirees = 1 - workers
    for _ in range(50):
        if p.regime == "I":
            s = p.repl * w * L_guess / workers
            tau = s * retirees / (w * L_guess)
        else:
            tau = p.tau_fixed
            s = tau * w * L_guess / retirees
        m.solve_household(r, w, tau, s)
        m.distribution()
        K, L, H, C = m.aggregates()
        if abs(L / L_guess - 1) < 1e-8:
            break
        L_guess = L
    return dict(r=r, w=w, tau=tau, s=s, K=K, L=L, H=H, C=C, kl=kl)


def steady_state(p: Params, bracket=(-0.015, 0.04), verbose=False, model=None):
    """General equilibrium: find r such that household K/L equals firm K/L."""
    from scipy.optimize import brentq
    m = model if model is not None else Model(p)
    m.p = p
    store = {}

    def excess(r):
        out = _inner(m, p, r, store.get("L", 0.25))
        store.update(out)
        if verbose:
            print(f"    r={r:.6f}  K/L household={out['K']/out['L']:.5f}  firm={out['kl']:.5f}")
        return np.log(out["K"] / out["L"]) - np.log(out["kl"])

    try:
        r = brentq(excess, *bracket, xtol=1e-9, rtol=1e-10)
    except ValueError:
        # robust fallback: scan for a sign change, then refine
        grid = np.linspace(bracket[0], bracket[1], 14)
        m.c = None; m.dist = None
        vals = [excess(x) for x in grid]
        i = next(i for i in range(len(grid) - 1) if vals[i] < 0 <= vals[i + 1])
        r = brentq(excess, grid[i], grid[i + 1], xtol=1e-9, rtol=1e-10)
    out = _inner(m, p, r, store.get("L", 0.25))
    out.update(summary(m, p, out))
    return m, out


def gini(x, w):
    o = np.argsort(x)
    x, w = x[o], w[o]
    cw = np.cumsum(w) / w.sum()
    cx = np.cumsum(x * w) / np.sum(x * w)
    return 1 - np.sum((cx[1:] + cx[:-1]) * np.diff(cw)) - cx[0] * cw[0]


def summary(m, p, eq):
    d = m.dist
    K, L, H = eq["K"], eq["L"], eq["H"]
    Y = K ** p.alpha * L ** (1 - p.alpha)
    nw_fixed = p.mu[:4].sum()                      # 25-64
    nw_stage = p.mu[:p.JR - 1].sum()               # all working brackets
    hours_2564 = np.sum(d[:4] * m.l[:4]) / nw_fixed
    wealth = np.broadcast_to(m.kg, d.shape).ravel()
    out = dict(Y=Y, K_Y=K / Y, Y_N=Y, Y_NW=Y / nw_fixed, Y_NW_stage=Y / nw_stage,
               NW_N=nw_fixed, NW_N_stage=nw_stage, H_NW=H / nw_fixed,
               H_NW_stage=H / nw_stage, L_H=L / H, KY_term=(K / Y) ** (p.alpha / (1 - p.alpha)),
               hours_2564=hours_2564, hours_2564_weekly=hours_2564 * 112,
               k0=m.k0, gini_wealth=gini(wealth, d.ravel()),
               zero_wealth=d[:, :, 0].sum(),
               labor_tax=eq["tau"], pension=eq["s"])
    return out


def calibrate(p: Params, ky_target, hours_target, verbose=True):
    """Choose beta and phi so that K/Y and hours per person 25-64 hit targets.

    With K/Y fixed at its target, r and w are known (r = alpha/(K/Y) - delta),
    so only the household side is solved. Two equations in (beta, ln phi),
    solved with a quasi-Newton root finder.
    """
    from scipy.optimize import root
    r = p.alpha / ky_target - p.delta
    kl = (p.alpha / (r + p.delta)) ** (1 / (1 - p.alpha))
    m = Model(p)
    store = {}

    def resid(x):
        q = replace(p, beta=x[0], phi=np.exp(x[1]))
        m.p = q
        out = _inner(m, q, r, store.get("L", 0.25))
        store.update(out)
        hours = np.sum(m.dist[:4] * m.l[:4]) / q.mu[:4].sum()
        res = np.array([np.log(out["K"] / out["L"] / kl), np.log(hours / hours_target)])
        if verbose:
            print(f"    beta={x[0]:.6f} phi={np.exp(x[1]):.3f} resid={res}")
        return res

    sol = root(resid, [p.beta, np.log(p.phi)], method="hybr", options=dict(xtol=1e-9))
    q = replace(p, beta=sol.x[0], phi=float(np.exp(sol.x[1])))
    return q
