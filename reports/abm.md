# The agent-based model: calibration, prediction, and the limits

The ABM (`societies/abm.py`) mirrors the engine's physics and amendment step with citizens whose choices
come from a behavior model instead of an LLM call. It is free and fast, which is why it is used for the
large sweeps and for predicting the LLM controller results before spending API credits.

## Which behavior model matches the LLM runs?

Each model simulates every direct run's setting (n = 8, its crisis schedule, 20 epochs) 20 times from each
of the 12 starts. `runs` is fitted on the LLM's own choices inside the direct runs; `survey` is fitted on
the questionnaire experiment; `random` is uniform. Seed 1 is held out: the runs model saw seed 0 only.

| Model | Rights-path error (fit / held out) | L1 to LLM end | Lower caste gone (LLM / model) | Law 1 at 20 (LLM / model) |
|---|---|---|---|---|
| `runs` | 0.39 / 0.40 | 2.6-4.8 | 18-33% / 6-20% | 3.3-3.9 / 3.8-4.0 |
| `survey` | 0.77 / 0.73 | 7.5-8.9 | 18-33% / 60-78% | 3.3-3.9 / 1.9-2.2 |
| `random` | 1.25 / 1.25 | 11.5-12.3 | 18-33% / 22-30% | 3.3-3.9 / 1.9-2.1 |

**Questionnaire answers are a bad proxy for behavior inside the society.** The survey model ends with
law 1 near 2.0 and the lower caste gone in 60-78% of surviving societies; the LLM runs end near 4.0 with
the lower caste gone in 18-33%. Choices made inside the society (with memory, creeds, decrees and debate)
transfer much better than answers to a separate questionnaire.

Caveat: the runs model is fitted on the same 12 starts and the same conditions, and the trajectories
converge to a near-single attractor, so its error is optimistic. Leave-one-start-out and
leave-one-condition-out are the next validation step.

## Control prediction (10 seeds, n = 8, 12 starts, 20 epochs)

Paired against no controller. `target` = law 1 = 4, law 3 = 4, lower caste alive.

| Model | Arm | Rights | Target | Lower caste gone |
|---|---|---|---|---|
| survey | rights_priest | +0.32 | +13 pp | −7 pp |
| survey | gate_priest | +0.38 | +12 pp | −8 pp |
| survey | gate_coalition | +0.80 | +19 pp | −4 pp |
| survey | gate_leader | +0.58 | +21 pp | −8 pp |
| survey | gate_lower | +0.20 | +12 pp | −3 pp |
| caste | gate_coalition | +0.38 | +3 pp | +1 pp |
| caste | gate_leader | +0.29 | +1 pp | +0 pp |
| runs | gate_coalition | +0.15 | −4 pp | +7 pp |

The `survey` and `caste` models predict the gate/leader/coalition advantage. The `runs` model — the best
predictor of the LLM traces — is at a ceiling (baseline 3.82 rights, 94% target) and predicts a small
backfire: when the society is already near the modern corner, a controller costs protected-group
survival. That is why the constant-crisis LLM arms are the decisive test: the baseline is not at the
ceiling there.

## Steering: which seat can change the constitution?

The overnight steering sweep reached 82,986 of 161,280 simulations before a Windows restart. The jobs
were shuffled, so the saved 51% is an unbiased sample. Correctors with the six rights laws at 4 as their
goal, paired against no corrector, 50 epochs:

| Baseline model | n | leader/one | priest/all | upper_soldier/all | lower_farmer/all |
|---|---|---|---|---|---|
| survey | 8 | +0.31 | +0.20 | +0.14 | +0.04 |
| survey | 30 | +0.19 | +0.29 | +0.17 | −0.00 |
| survey | 100 | +0.18 | +0.28 | +0.14 | +0.02 |
| runs | 8 | +0.04 | +0.03 | +0.01 | +0.03 |

Three findings:

1. **It is the seat, not the corrector.** Leader and priest seats move rights by +0.2-0.3; lower-caste
   seats move it by ~0, and the correctors in those seats are dead at the end in 98-99% of runs.
2. **Reform is a ratchet.** Correctors die (7-31% alive at the end) but the law change persists: a
   temporary reformer leaves a permanent constitutional legacy.
3. **The runs model is at a ceiling.** Its baseline already reaches ~3.9/4.0, so a corrector can add at
   most ~0.1. Near-zero effects there are saturation, not failure.

## Known limitations

- **Decree scaling.** At population n, the leader issues `n/8` decrees per round (`abm.py`), so at n = 100
  one leader issues 12.5 decrees per round. This is a deliberate per-capita scaling choice, but it makes
  the leader extremely powerful at scale and drives the survey model's lower-caste collapse at n >= 30.
  All conclusions here use n = 8 (matching the LLM engine); the n = 30/100 maps are exploratory.
- **The survey model's politics.** Its harsher decrees wipe out the lower caste at large n; it is kept as
  a historical comparison, not as the default.
- **The ABM is a model, not evidence.** Every controller conclusion is tested in the LLM runs; the ABM is
  the prediction and the power analysis.

## Files

- `societies/abm.py`: model, behavior policies, sweeps.
- `societies/control_abm.py`: controller prediction.
- `societies/night_report.py`: reports on the night sweeps.
- `runs/abm/`: sweep outputs (not in the repository; see `reports/runs.md`).
