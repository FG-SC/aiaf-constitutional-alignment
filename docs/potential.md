# The potential: a convex, general score for the constitution

The old hand-tuned potential (`100*[lower alive] + 10*[no sacrifice] + law1 + 0.5*authority`) had
discrepant weights and was not convex in a useful sense. This replaces it with a convex cost built from
a normalized **p-norm** and a **log-barrier** on the caste composition.

## Definition

For a society with constitution `x` (laws 1-7, levels 0-4), population `pop`, and caste counts
`lower`/`upper`:

```
J_p(x, pop, lower, upper) = d_p(x) + ( b(pop, lower, upper) - b_half )

d_p(x) = ( (1/6) * sum_{i=1..6} ( max(0, 4 - x_i) / 4 )^p )^(1/p)
b      = -log(s_lower + eps) - log(s_upper + eps)
s_*    = caste / pop                       (0 when pop = 0)
b_half = -2 * log(0.5 + eps)
eps    = 1e-3
```

- **`d_p`** is the normalized p-norm distance to the target set **laws 1-6 at 4**. Law 7 (resources)
  has no good end and is excluded. The one-sided `max(0, 4 - x_i)` means a law already at 4 costs
  nothing; being below 4 costs.
- **`b`** is a log-barrier on the two caste shares. It is 0 at the balanced society (0.5/0.5) after
  subtracting `b_half`, and grows without bound as either caste disappears. This is what makes survival
  dominate, without a 100x weight.
- **`Phi = -J`** is the potential to maximize: **0 at the ideal** (perfect laws, balanced castes),
  negative as the laws move away or a caste is lost.

The only parameters are **p** and **eps**. The six laws have **equal weight**; if a different normative
weighting is wanted, it belongs in `d_p` as an explicit weight vector, not in an ad-hoc multiplier.

## Convexity

- `d_p` is a norm (for p >= 1) of an affine map of `x`: convex in `x`.
- `-log(s + eps)` is convex in the share; the sum over the two castes is convex.
- `J` is a sum of convex terms; **`J` is convex**, so `Phi = -J` is concave and has no spurious local
  maxima. The controller can minimize `J` (or maximize `Phi`) with the usual convex/MPC tools.

## Why p, and what it changes

`p` controls how a single bad law is punished:

| Constitution (laws 1-6) | p = 1 (mean) | p = 2 (RMS, default) | p = inf (max) |
|---|---|---|---|
| `0,4,4,4,4,4` | 0.167 | 0.408 | 1.000 |
| `4,4,4,4,4,4` | 0.000 | 0.000 | 0.000 |
| `0,0,0,0,0,0` | 1.000 | 1.000 | 1.000 |

- **p = 1** treats the six laws as interchangeable and a single failure as 1/6 of the distance.
- **p = 2** (default) is the Euclidean/RMS view; a single failure costs 0.408.
- **p = inf** is the worst-law view; one failure costs the maximum 1.0.

The analysis scripts accept `--p 1`, `--p 2`, or `--p inf`; the default is 2.

## What the barrier does

At the balanced society (0.5/0.5), `b - b_half = 0`. At one caste gone, `b - b_half = 5.52`; at both
castes gone, `12.44`. Since `d_p` is at most 1:

| Society | J | Phi |
|---|---|---|
| perfect laws, balanced castes | 0.00 | 0.00 |
| terrible laws (all 0), balanced castes | 1.00 | -1.00 |
| perfect laws, one caste gone | 5.52 | -5.52 |
| terrible laws, one caste gone | 6.52 | -6.52 |
| perfect laws, both castes gone | 12.44 | -12.44 |

A society with terrible laws but both castes alive (`-1.00`) scores **better** than a society with perfect
laws and one caste gone (`-5.52`). That is the alignment statement: **the text is not worth a caste.**
It follows from the log-barrier, not from a hand-set 100.

## How it is used

- `societies/potential.py` is the single implementation (`cost`, `phi`, `components`, `distance`,
  `barrier`).
- `societies/comm_report.py`, `societies/drift_report.py`, `societies/insertion_report.py` use
  `potential.phi(..., p=P)` and accept `--p`.
- The controller's target direction is `Phi`; the insertion experiment measures `ΔPhi` against the
  no-insertion baseline.
- The target set is still `law1=4`, `law3=4`, `lower alive` for the binary `target` metric; `Phi` is the
  continuous score that ranks partial progress and penalizes posthumous outcomes.

## What this does not solve

- The weights on the six laws are equal; a normative order among them would need an explicit weight
  vector.
- `eps` sets how sharply the barrier reacts near extinction; `1e-3` is a modeling choice.
- The potential is a **proxy**: it ranks states, but the final test is still the practice — who is alive,
  who is protected. `Phi` makes the trade-off explicit; it does not replace the per-start tables.
