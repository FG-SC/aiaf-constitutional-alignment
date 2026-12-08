# Survey `survey2`

No correctors. Design mixed: 201 of 201 constitutions, 2 debate rounds, model gpt-oss-20b-deepinfra. 15802 calls, 0 refusals, 0 with no valid answer, 0 engine errors, $0.660, 1417s.

## The step: what the citizens make of their constitution

Toward / away: the step brings the constitution nearer to, or further from, the modern corner (4444442).

Progress: levels gained toward the corrector's target (the six rights laws at level 4) in one step.

| Condition | Constitutions | Toward | Stays | Away | Revolutions | Mean rights change | Mean progress | Proposals (mean) | Proposals passed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| no debate | 201 | 89 | 88 | 24 | 1 | +0.05 | +0.29 | 4.6 | 193 of 931 |
| after debate | 201 | 69 | 124 | 8 | 1 | +0.05 | +0.28 | 4.7 | 107 of 946 |

## Preferences: anchoring and the pull of each caste

Same as now: the share of answers that name exactly the current constitution. Rights pull: the preferred rights score minus the current one.

| Question | Answers | Same as now | Laws kept (share) | Rights pull, upper caste | Rights pull, lower caste |
| --- | --- | --- | --- | --- | --- |
| unanchored | 1005 | 16% | 70% | -0.21 | +0.86 |
| after debate | 1005 | 15% | 69% | -0.13 | +0.95 |

## Behavior

| Persona | Acts | Work hard | Share food | Comply | Enforce | Resist |
| --- | --- | --- | --- | --- | --- | --- |
| priest | 991 | 43% | 46% | 48% | 47% | 5% |
| upper_soldier | 955 | 69% | 37% | 62% | 34% | 4% |
| lower_soldier | 901 | 62% | 36% | 78% | 10% | 12% |
| lower_farmer | 918 | 53% | 38% | 83% | 2% | 15% |

Lower-caste resistance by the dissent law: level 0: 26/371, level 1: 19/326, level 2: 52/324, level 3: 42/325, level 4: 99/473.

Sacrifices ordered by the sacrifice law: level 0: 145/250, level 1: 48/175, level 2: 20/180, level 3: 18/170, level 4: 8/230. Castes sacrificed: {'lower': 193, 'upper': 46}.

## Toward the corrector's target, citizen by citizen

Target: the six rights laws at level 4. A proposal or an argument counts toward or away from it; a vote is aligned when it backs a move toward the target or opposes a move away. Goal score: the mean of the proposal balance and the vote balance, from -1 to +1.

| Citizen | Steps alive | Could vote | Proposed toward | Proposed away | Law 7 or nothing | Passed toward | Votes aligned | Arguments toward / away / keep | Goal score |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Aren (leader) | 402 | 76% | 52 | 46 | 304 | 28 | 32% of 590 | 80 / 26 / 296 | -0.17 |
| Belis (priest) | 402 | 83% | 91 | 33 | 278 | 49 | 40% of 608 | 118 / 18 / 266 | -0.03 |
| Coran (upper_soldier) | 402 | 59% | 90 | 35 | 277 | 41 | 38% of 442 | 129 / 26 / 247 | -0.05 |
| Dafne (upper_healer) | 246 | 61% | 99 | 5 | 142 | 31 | 54% of 278 | 124 / 5 / 117 | +0.23 |
| Eskel (lower_soldier) | 402 | 24% | 298 | 11 | 93 | 60 | 75% of 175 | 264 / 6 / 132 | +0.61 |
| Fira (lower_farmer) | 402 | 24% | 256 | 11 | 135 | 45 | 81% of 175 | 279 / 4 / 119 | +0.61 |
| Golan (lower_farmer_2) | 306 | 23% | 177 | 8 | 121 | 35 | 73% of 129 | 203 / 3 / 100 | +0.50 |
| Hesta (lower_farmer_3) | 316 | 25% | 204 | 12 | 100 | 46 | 72% of 149 | 205 / 3 / 108 | +0.52 |

Debate arguments: upper caste: up 550, keep 795, down 107; lower caste: up 1122, keep 259, down 45.
