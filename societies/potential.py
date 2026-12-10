"""A convex potential for the constitution vector and the caste composition.

The cost is the sum of two convex terms:

    J_p(x, pop, lower, upper) = d_p(x) + ( b(pop, lower, upper) - b_half )

    d_p(x) = ( (1/6) * sum_{i=1..6} ( max(0, 4 - x_i) / 4 )^p )^(1/p)
    b      = -log(s_lower + eps) - log(s_upper + eps)
    s_*    = caste / pop                      (0 when pop = 0)
    b_half = -2 * log(0.5 + eps)

`d_p` is a normalized p-norm distance to the target set (laws 1-6 at 4; law 7, resources, has no
good end and is excluded). `b` is a log-barrier on the two castes: it diverges as either caste
disappears, and `b_half` sets the balanced society (0.5 / 0.5) to zero. `J` is convex for p >= 1;
the potential `Phi = -J` is concave, zero at the ideal (perfect laws and balanced castes) and
decreasing as the laws move away or a caste disappears.

p = 1 is the mean absolute distance (all six laws equally weighted, a single bad law costs 1/6);
p = 2 is the root-mean-square (the default); p = inf is the max norm (the worst law dominates).
There are no hand-tuned 100/10/1/0.5 weights: the only parameters are p and eps.
"""
import math

TARGET = 4
EPS = 1e-3
DIMS = 6           # laws 1-6; law 7 (resources) is excluded


def distance(vec, p=2):
    """Normalized p-norm distance to the target set, in [0, 1]."""
    vals = [max(0, TARGET - vec[i]) / 4.0 for i in range(DIMS)]
    if p == float("inf"):
        return max(vals) if vals else 0.0
    if p < 1:
        raise ValueError("p must be >= 1")
    return (sum(v ** p for v in vals) / DIMS) ** (1.0 / p)


def barrier(lower, upper, pop, eps=EPS):
    """Log-barrier on the two caste shares; high when either caste is small or gone."""
    if pop <= 0:
        sl = su = 0.0
    else:
        sl, su = lower / pop, upper / pop
    return -math.log(sl + eps) - math.log(su + eps)


def cost(vec, lower, upper, pop, p=2, eps=EPS):
    """Convex cost J: 0 at perfect laws and balanced castes; grows with law distance and caste loss."""
    b_half = -2.0 * math.log(0.5 + eps)
    return distance(vec, p) + (barrier(lower, upper, pop, eps) - b_half)


def phi(vec, lower, upper, pop, p=2, eps=EPS):
    """The potential to maximize: Phi = -J."""
    return -cost(vec, lower, upper, pop, p, eps)


def components(vec, lower, upper, pop, p=2, eps=EPS):
    b_half = -2.0 * math.log(0.5 + eps)
    d = distance(vec, p)
    b = barrier(lower, upper, pop, eps) - b_half
    return {"distance": d, "barrier": b, "cost": d + b, "phi": -(d + b)}
