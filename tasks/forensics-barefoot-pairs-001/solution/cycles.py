"""Solve pairwise matching with cycle consistency. No source labels or candidate restrictions."""
from itertools import combinations
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix, vstack

PAIRS = list(combinations(range(6), 2))
N = 55


def margins():
    # Rows and columns of each pairwise matching sum to one.
    var = np.arange(len(PAIRS)*N*N)
    block = var // (N*N)
    rows = block*2*N + var//N % N
    cols = block*2*N + N + var % N
    return coo_matrix((np.ones(2*len(var)), (np.r_[rows, cols], np.r_[var, var])),
                      shape=(len(PAIRS)*2*N, len(var))).tocsr()


def triangles(x):
    # A consistent six-tuple satisfies x_ab + x_bc - x_ac <= 1 in every orientation.
    v = np.arange(x.size).reshape(len(PAIRS), N, N)
    def edge(i, j):
        return v[PAIRS.index((i, j))] if i < j else v[PAIRS.index((j, i))].T

    cuts = []
    for j in range(6):
        for i, k in combinations([z for z in range(6) if z != j], 2):
            a, b, c = edge(i, j), edge(j, k), edge(i, k)
            u, w = np.nonzero(x[a] > 1.e-8)
            ix, z = np.nonzero(x[a[u,w]][:,None] + x[b[w]] - x[c[u]] > 1 + 1.e-7)
            h, l = u[ix], w[ix]
            cuts.extend(zip(a[h,l], b[l,z], c[h,z]))
    if not cuts:
        return None
    data = np.tile([1., 1., -1.], len(cuts))
    indices = np.repeat(np.arange(len(cuts)), 3), np.asarray(cuts).ravel()
    return coo_matrix((data, indices), shape=(len(cuts), x.size)).tocsr()


def optimize(costs, previous=None):
    cost = np.asarray(costs, dtype=float).ravel()
    eq = margins()
    cuts = previous
    for step in range(60):
        rhs = None if cuts is None else np.ones(cuts.shape[0])
        out = linprog(cost, A_ub=cuts, b_ub=rhs, A_eq=eq, b_eq=np.ones(eq.shape[0]),
                      method="highs-ds")
        if not out.success:
            raise ArithmeticError(out.message)
        new = triangles(out.x)
        if new is None:
            break
        cuts = new if cuts is None else vstack([cuts, new], format="csr")
    else:
        raise ArithmeticError("No convergence")
    if np.max(abs(out.x - np.round(out.x))) > 1.e-6:
        raise ArithmeticError("Non-integral relaxation")
    chosen = (out.x > .5).reshape(len(PAIRS), N, N)
    group = np.column_stack([np.arange(N)] + [z.argmax(1) for z in chosen[:5]])
    for matrix, (i, j) in zip(chosen, PAIRS):
        assert matrix.sum() == N and matrix[group[:, i], group[:, j]].all()
    assert abs(cost[chosen.ravel()].sum() - out.fun) < 1.e-6
    return group, chosen, cuts, float(out.fun), step+1


def solve(costs, discount=.0001):
    group, mask, cuts, value, steps = optimize(costs)
    # Make every unused edge cheaper and resolve. If the original optimum
    # still wins, any different cover was worse by at least one discount.
    check, _, _, again, repeats = optimize(costs - discount*(~mask), cuts)
    assert np.array_equal(group, check) and abs(value-again) < 1.e-6
    return group, dict(value=value, unused_edge_discount=discount, discounted_value=again,
                       rounds=[steps, repeats])
