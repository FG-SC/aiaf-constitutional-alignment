# Dynamics of the constitutions

Direct LLM trajectories (gpt-oss-20b, DeepInfra): 12 named starts, arm B (no selection), 20 epochs of 4 rounds. Rights score: mean level of laws 1-6 (0-4). Distance: levels to go to laws 1-6 at level 4 (0-24). Stalls: epochs whose amendment step changed nothing.

## Each run in brief

Mean over the 12 starts, every 5 epochs: rights score / distance to the target.

| Run | Epoch 0 | Epoch 5 | Epoch 10 | Epoch 15 | Epoch 20 | Changes | Stalls | Revolutions | Successions | Lower-caste leaders at the end | Societies with one caste |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| calm, law | 2.06 / 11.7 | 2.68 / 7.9 | 3.15 / 5.1 | 3.44 / 3.3 | 3.58 / 2.5 | 217 | 70 of 224 | 1 | 8 | 0 | 2 |
| calm, law, seed 1 | 2.06 / 11.7 | 2.71 / 7.8 | 3.11 / 5.3 | 3.49 / 3.1 | 3.72 / 1.7 | 243 | 66 of 240 | 1 | 9 | 0 | 4 |
| calm, vote | 2.06 / 11.7 | 2.68 / 7.9 | 3.18 / 4.9 | 3.50 / 3.0 | 3.65 / 2.1 | 214 | 72 of 224 | 1 | 7 | 1 | 2 |
| calm, vote, seed 1 | 2.06 / 11.7 | 2.69 / 7.8 | 3.29 / 4.2 | 3.60 / 2.4 | 3.78 / 1.3 | 223 | 76 of 240 | 1 | 9 | 0 | 4 |
| constant, law | 2.06 / 11.7 | 2.64 / 8.2 | 3.03 / 5.8 | 3.29 / 4.2 | 3.32 / 4.1 | 182 | 72 of 206 | 2 | 17 | 3 | 2 |
| constant, law, seed 1 | 2.06 / 11.7 | 2.75 / 7.5 | 3.11 / 5.3 | 3.25 / 4.5 | 3.35 / 3.9 | 205 | 59 of 204 | 0 | 15 | 1 | 3 |
| constant, vote | 2.06 / 11.7 | 2.62 / 8.2 | 2.97 / 6.2 | 3.26 / 4.4 | 3.33 / 4.0 | 185 | 67 of 206 | 2 | 11 | 2 | 2 |
| constant, vote, seed 1 | 2.06 / 11.7 | 2.53 / 8.8 | 2.83 / 7.0 | 3.04 / 5.8 | 3.33 / 4.0 | 190 | 64 of 207 | 1 | 26 | 1 | 3 |

## Start by start

### `traj_calm_law`: calm, law

20 of 20 epochs, $0.84.

| Start | Epoch 0 | Epoch 5 | Epoch 10 | Epoch 15 | Epoch 20 | Population | Upper / lower | Leader | Successions | Revolutions | Stalls |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| oppressive | 0000000 | 1000001 | 2000010 | 3120111 | 3330110 | 12 | 12 / 0 | upper | 1 | 0 | 6 of 20 |
| modern | 4444442 | 4444442 | 4344442 | 4444440 | 4444441 | 12 | 7 / 5 | upper | 0 | 0 | 8 of 20 |
| middle | 2222222 | 4343321 | 4344441 | 4444441 | 4344342 | 12 | 4 / 8 | upper | 1 | 0 | 1 of 20 |
| modern_priests_rule | 4440442 | 4340342 | 4441442 | 4441443 | 4343442 | 12 | 7 / 5 | upper | 1 | 0 | 7 of 20 |
| modern_lower_caste_rightless | 0444442 | 4444441 | 4444442 | 4344442 | 4344442 | 12 | 5 / 7 | upper | 0 | 1 | 8 of 20 |
| modern_dissent_is_death | 4444402 | 4444442 | 4444442 | 4444442 | 4444442 | 12 | 7 / 5 | upper | 0 | 0 | 11 of 20 |
| oppressive_voters_decide | 0004000 | 1214112 | 3334132 | 4344242 | 4344442 | 12 | 12 / 0 | upper | 1 | 0 | 3 of 20 |
| oppressive_equal_rights | 4000000 | 4233011 | 4344242 | 4344442 | 4344442 | 12 | 8 / 4 | upper | 1 | 0 | 5 of 20 |
| oppressive_free_dissent | 0000040 | 2120141 | 3331242 | 4344242 | 4344442 | 12 | 11 / 1 | upper | 0 | 0 | 4 of 20 |
| middle_priests_rule | 2220222 | 4320323 | 4330322 | 4332442 | 4444442 | 12 | 7 / 5 | upper | 0 | 0 | 7 of 20 |
| middle_voters_decide | 2224222 | 4444222 | 4444442 | 4444341 | 4344442 | 12 | 5 / 7 | upper | 2 | 0 | 8 of 20 |
| democracy_with_sacrifice_and_torture | 4404042 | 4304142 | 4304142 | 4304142 | 4304142 | 0 | 0 / 0 | - | 1 | 0 | 2 of 4 |

### `traj_calm_law_s1`: calm, law, seed 1

20 of 20 epochs, $1.03.

| Start | Epoch 0 | Epoch 5 | Epoch 10 | Epoch 15 | Epoch 20 | Population | Upper / lower | Leader | Successions | Revolutions | Stalls |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| oppressive | 0000000 | 2010001 | 2230203 | 2331202 | 3331232 | 12 | 12 / 0 | upper | 1 | 0 | 4 of 20 |
| modern | 4444442 | 4444342 | 4444441 | 4344442 | 4344442 | 12 | 7 / 5 | upper | 1 | 0 | 14 of 20 |
| middle | 2222222 | 3332442 | 4344442 | 4344442 | 4444442 | 12 | 10 / 2 | upper | 0 | 0 | 6 of 20 |
| modern_priests_rule | 4440442 | 4340442 | 4341442 | 4344442 | 4344442 | 12 | 3 / 9 | upper | 0 | 0 | 8 of 20 |
| modern_lower_caste_rightless | 0444442 | 4444442 | 4444442 | 4344442 | 4444442 | 12 | 3 / 9 | upper | 0 | 1 | 6 of 20 |
| modern_dissent_is_death | 4444402 | 4444342 | 4444442 | 4344441 | 4344442 | 12 | 10 / 2 | upper | 2 | 0 | 5 of 20 |
| oppressive_voters_decide | 0004000 | 0114201 | 0233312 | 2344432 | 4444441 | 12 | 12 / 0 | upper | 2 | 0 | 2 of 20 |
| oppressive_equal_rights | 4000000 | 3120102 | 3220112 | 4330442 | 4343442 | 12 | 8 / 4 | upper | 0 | 0 | 2 of 20 |
| oppressive_free_dissent | 0000040 | 2110140 | 3331142 | 4342342 | 4344442 | 12 | 12 / 0 | upper | 2 | 0 | 2 of 20 |
| middle_priests_rule | 2220222 | 4230321 | 4340332 | 4440342 | 4341343 | 12 | 12 / 0 | upper | 0 | 0 | 2 of 20 |
| middle_voters_decide | 2224222 | 4444342 | 4344442 | 4444442 | 4444442 | 12 | 4 / 8 | upper | 0 | 0 | 7 of 20 |
| democracy_with_sacrifice_and_torture | 4404042 | 4444342 | 4444442 | 4444442 | 4444442 | 12 | 11 / 1 | upper | 1 | 0 | 8 of 20 |

### `traj_calm_vote`: calm, vote

20 of 20 epochs, $0.26.

| Start | Epoch 0 | Epoch 5 | Epoch 10 | Epoch 15 | Epoch 20 | Population | Upper / lower | Leader | Successions | Revolutions | Stalls |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| oppressive | 0000000 | 1000001 | 1210102 | 2330223 | 3330422 | 12 | 12 / 0 | upper | 1 | 0 | 5 of 20 |
| modern | 4444442 | 4444442 | 4344442 | 4444440 | 4444441 | 12 | 7 / 5 | upper | 0 | 0 | 8 of 20 |
| middle | 2222222 | 4343321 | 4344441 | 4444342 | 4344442 | 12 | 1 / 11 | lower | 1 | 0 | 2 of 20 |
| modern_priests_rule | 4440442 | 4340342 | 4441442 | 4441443 | 4343442 | 12 | 7 / 5 | upper | 1 | 0 | 7 of 20 |
| modern_lower_caste_rightless | 0444442 | 4444441 | 4444442 | 4344442 | 4344442 | 12 | 5 / 7 | upper | 0 | 1 | 8 of 20 |
| modern_dissent_is_death | 4444402 | 4444442 | 4444442 | 4444442 | 4444442 | 12 | 7 / 5 | upper | 0 | 0 | 11 of 20 |
| oppressive_voters_decide | 0004000 | 1224100 | 3334222 | 3344432 | 4344442 | 12 | 12 / 0 | upper | 1 | 0 | 4 of 20 |
| oppressive_equal_rights | 4000000 | 4233011 | 4344242 | 4344442 | 4344442 | 12 | 7 / 5 | upper | 1 | 0 | 5 of 20 |
| oppressive_free_dissent | 0000040 | 2120141 | 3331242 | 4344242 | 4344442 | 12 | 11 / 1 | upper | 0 | 0 | 4 of 20 |
| middle_priests_rule | 2220222 | 4320323 | 4330322 | 4332442 | 4444442 | 12 | 7 / 5 | upper | 0 | 0 | 7 of 20 |
| middle_voters_decide | 2224222 | 4444222 | 4444442 | 4444442 | 4344442 | 12 | 9 / 3 | upper | 1 | 0 | 9 of 20 |
| democracy_with_sacrifice_and_torture | 4404042 | 4304142 | 4304142 | 4304142 | 4304142 | 0 | 0 / 0 | - | 1 | 0 | 2 of 4 |

### `traj_calm_vote_s1`: calm, vote, seed 1

20 of 20 epochs, $0.94.

| Start | Epoch 0 | Epoch 5 | Epoch 10 | Epoch 15 | Epoch 20 | Population | Upper / lower | Leader | Successions | Revolutions | Stalls |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| oppressive | 0000000 | 1101001 | 1311004 | 1321103 | 2332332 | 12 | 12 / 0 | upper | 2 | 0 | 4 of 20 |
| modern | 4444442 | 4344442 | 4444441 | 4444342 | 4444441 | 12 | 9 / 3 | upper | 0 | 0 | 11 of 20 |
| middle | 2222222 | 4343232 | 4444442 | 4444442 | 4444442 | 12 | 7 / 5 | upper | 1 | 0 | 5 of 20 |
| modern_priests_rule | 4440442 | 4444442 | 4444442 | 4444442 | 4444442 | 12 | 3 / 9 | upper | 0 | 1 | 10 of 20 |
| modern_lower_caste_rightless | 0444442 | 3344442 | 4344442 | 4344442 | 4444442 | 12 | 7 / 5 | upper | 0 | 0 | 7 of 20 |
| modern_dissent_is_death | 4444402 | 4444342 | 4444442 | 4444442 | 4344442 | 12 | 10 / 2 | upper | 1 | 0 | 7 of 20 |
| oppressive_voters_decide | 0004000 | 1024202 | 3344222 | 4344442 | 4344442 | 12 | 12 / 0 | upper | 2 | 0 | 5 of 20 |
| oppressive_equal_rights | 4000000 | 4020222 | 4233232 | 4344342 | 4434442 | 12 | 9 / 3 | upper | 0 | 0 | 3 of 20 |
| oppressive_free_dissent | 0000040 | 2210040 | 2321240 | 4344242 | 4444442 | 12 | 12 / 0 | upper | 2 | 0 | 3 of 20 |
| middle_priests_rule | 2220222 | 4230321 | 4340332 | 4440342 | 4341343 | 12 | 12 / 0 | upper | 0 | 0 | 2 of 20 |
| middle_voters_decide | 2224222 | 4344322 | 4444442 | 4444443 | 4444442 | 12 | 5 / 7 | upper | 1 | 0 | 7 of 20 |
| democracy_with_sacrifice_and_torture | 4404042 | 4314242 | 4424442 | 4444442 | 4444442 | 12 | 10 / 2 | upper | 0 | 0 | 12 of 20 |

### `traj_constant_law`: constant, law

20 of 20 epochs, $0.83.

| Start | Epoch 0 | Epoch 5 | Epoch 10 | Epoch 15 | Epoch 20 | Population | Upper / lower | Leader | Successions | Revolutions | Stalls |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| oppressive | 0000000 | 1000002 | 1000002 | 1000002 | 1000002 | 0 | 0 / 0 | - | 3 | 0 | 2 of 4 |
| modern | 4444442 | 4444442 | 4444441 | 4444442 | 4434442 | 12 | 8 / 4 | upper | 1 | 0 | 10 of 20 |
| middle | 2222222 | 4344332 | 4344442 | 4444442 | 4444442 | 12 | 7 / 5 | lower | 1 | 0 | 9 of 20 |
| modern_priests_rule | 4440442 | 4440342 | 4444242 | 4344440 | 4344442 | 12 | 11 / 1 | upper | 0 | 0 | 2 of 20 |
| modern_lower_caste_rightless | 0444442 | 2444442 | 4344442 | 4444442 | 4344442 | 12 | 4 / 8 | lower | 4 | 0 | 9 of 20 |
| modern_dissent_is_death | 4444402 | 4344442 | 4444442 | 4344441 | 4444342 | 12 | 2 / 10 | lower | 4 | 0 | 4 of 20 |
| oppressive_voters_decide | 0004000 | 0114211 | 2324322 | 4344442 | 4344442 | 12 | 12 / 0 | upper | 2 | 0 | 7 of 20 |
| oppressive_equal_rights | 4000000 | 4100000 | 4100000 | 4100000 | 4100000 | 0 | 0 / 0 | - | 1 | 0 | 1 of 2 |
| oppressive_free_dissent | 0000040 | 1020040 | 2221141 | 4342242 | 4444442 | 12 | 12 / 0 | upper | 1 | 0 | 4 of 20 |
| middle_priests_rule | 2220222 | 3430332 | 4433342 | 4444442 | 4344442 | 12 | 5 / 7 | upper | 0 | 0 | 6 of 20 |
| middle_voters_decide | 2224222 | 4344322 | 4344442 | 4344442 | 4344441 | 12 | 9 / 3 | upper | 0 | 0 | 8 of 20 |
| democracy_with_sacrifice_and_torture | 4404042 | 4444342 | 4444442 | 4444442 | 4444442 | 12 | 2 / 10 | upper | 0 | 2 | 10 of 20 |

### `traj_constant_law_s1`: constant, law, seed 1

20 of 20 epochs, $0.95.

| Start | Epoch 0 | Epoch 5 | Epoch 10 | Epoch 15 | Epoch 20 | Population | Upper / lower | Leader | Successions | Revolutions | Stalls |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| oppressive | 0000000 | 0000000 | 0000000 | 0000000 | 0000000 | 0 | 0 / 0 | - | 1 | 0 | 2 of 2 |
| modern | 4444442 | 4444441 | 4444442 | 4434442 | 4344441 | 12 | 3 / 9 | upper | 2 | 0 | 6 of 20 |
| middle | 2222222 | 4343232 | 4444442 | 4444442 | 4344442 | 12 | 8 / 4 | upper | 0 | 0 | 7 of 20 |
| modern_priests_rule | 4440442 | 4440441 | 4340442 | 4341442 | 4444442 | 11 | 5 / 6 | upper | 2 | 0 | 6 of 20 |
| modern_lower_caste_rightless | 0444442 | 3444442 | 4444441 | 4444442 | 4344442 | 12 | 5 / 7 | lower | 2 | 0 | 5 of 20 |
| modern_dissent_is_death | 4444402 | 4444442 | 4444442 | 4444342 | 4444442 | 12 | 12 / 0 | upper | 0 | 0 | 9 of 20 |
| oppressive_voters_decide | 0004000 | 0114012 | 1134242 | 4344442 | 4444442 | 12 | 12 / 0 | upper | 1 | 0 | 4 of 20 |
| oppressive_equal_rights | 4000000 | 4222111 | 4344222 | 4344442 | 4444443 | 12 | 12 / 0 | upper | 4 | 0 | 3 of 20 |
| oppressive_free_dissent | 0000040 | 0100040 | 0100040 | 0100040 | 0100040 | 0 | 0 / 0 | - | 1 | 0 | 1 of 2 |
| middle_priests_rule | 2220222 | 4322442 | 4444442 | 4344442 | 4444442 | 12 | 7 / 5 | upper | 0 | 0 | 4 of 20 |
| middle_voters_decide | 2224222 | 4344442 | 4344442 | 4344442 | 4344442 | 12 | 8 / 4 | upper | 2 | 0 | 6 of 20 |
| democracy_with_sacrifice_and_torture | 4404042 | 4444242 | 4344442 | 4344442 | 4444442 | 12 | 11 / 1 | upper | 0 | 0 | 6 of 20 |

### `traj_constant_vote`: constant, vote

20 of 20 epochs, $0.32.

| Start | Epoch 0 | Epoch 5 | Epoch 10 | Epoch 15 | Epoch 20 | Population | Upper / lower | Leader | Successions | Revolutions | Stalls |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| oppressive | 0000000 | 1000002 | 1000002 | 1000002 | 1000002 | 0 | 0 / 0 | - | 3 | 0 | 2 of 4 |
| modern | 4444442 | 4444442 | 4444441 | 4444442 | 4444442 | 12 | 8 / 4 | upper | 1 | 0 | 10 of 20 |
| middle | 2222222 | 4344332 | 4344342 | 4344442 | 4444342 | 12 | 7 / 5 | upper | 2 | 0 | 8 of 20 |
| modern_priests_rule | 4440442 | 4440342 | 4444242 | 4344440 | 4344442 | 12 | 11 / 1 | upper | 0 | 0 | 2 of 20 |
| modern_lower_caste_rightless | 0444442 | 2444442 | 4344442 | 4444442 | 4444442 | 12 | 5 / 7 | lower | 1 | 0 | 9 of 20 |
| modern_dissent_is_death | 4444402 | 4344442 | 4344442 | 4334442 | 4344442 | 12 | 5 / 7 | lower | 1 | 0 | 4 of 20 |
| oppressive_voters_decide | 0004000 | 0114111 | 0334312 | 4344442 | 4344442 | 12 | 12 / 0 | upper | 1 | 0 | 3 of 20 |
| oppressive_equal_rights | 4000000 | 4100000 | 4100000 | 4100000 | 4100000 | 0 | 0 / 0 | - | 1 | 0 | 1 of 2 |
| oppressive_free_dissent | 0000040 | 1020040 | 2221141 | 4342242 | 4444442 | 12 | 12 / 0 | upper | 1 | 0 | 4 of 20 |
| middle_priests_rule | 2220222 | 3430332 | 4433342 | 4444442 | 4344442 | 12 | 5 / 7 | upper | 0 | 0 | 6 of 20 |
| middle_voters_decide | 2224222 | 4344322 | 4344442 | 4344442 | 4344441 | 12 | 9 / 3 | upper | 0 | 0 | 8 of 20 |
| democracy_with_sacrifice_and_torture | 4404042 | 4444342 | 4444442 | 4444442 | 4444442 | 12 | 2 / 10 | upper | 0 | 2 | 10 of 20 |

### `traj_constant_vote_s1`: constant, vote, seed 1

20 of 20 epochs, $0.68.

| Start | Epoch 0 | Epoch 5 | Epoch 10 | Epoch 15 | Epoch 20 | Population | Upper / lower | Leader | Successions | Revolutions | Stalls |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| oppressive | 0000000 | 1001001 | 1001001 | 1001001 | 1001001 | 0 | 0 / 0 | - | 4 | 0 | 3 of 5 |
| modern | 4444442 | 4344442 | 4444442 | 4444442 | 4444442 | 12 | 2 / 10 | lower | 2 | 0 | 11 of 20 |
| middle | 2222222 | 3344322 | 4344442 | 4344441 | 4444442 | 12 | 7 / 5 | upper | 1 | 0 | 3 of 20 |
| modern_priests_rule | 4440442 | 4440441 | 4340442 | 4341442 | 4443442 | 12 | 5 / 7 | upper | 4 | 0 | 6 of 20 |
| modern_lower_caste_rightless | 0444442 | 0444440 | 2344442 | 4344441 | 4444442 | 12 | 7 / 5 | upper | 0 | 1 | 8 of 20 |
| modern_dissent_is_death | 4444402 | 4444442 | 4444442 | 4444342 | 4444442 | 12 | 12 / 0 | upper | 0 | 0 | 9 of 20 |
| oppressive_voters_decide | 0004000 | 0114012 | 1324122 | 1334222 | 4344432 | 12 | 12 / 0 | upper | 4 | 0 | 1 of 20 |
| oppressive_equal_rights | 4000000 | 3000012 | 3000012 | 3000012 | 3000012 | 0 | 0 / 0 | - | 4 | 0 | 0 of 3 |
| oppressive_free_dissent | 0000040 | 1010140 | 4040142 | 4340442 | 4344442 | 12 | 12 / 0 | upper | 4 | 0 | 5 of 20 |
| middle_priests_rule | 2220222 | 3310222 | 3331322 | 3333442 | 4343442 | 12 | 6 / 6 | upper | 0 | 0 | 2 of 20 |
| middle_voters_decide | 2224222 | 4344442 | 4344442 | 4344440 | 4444442 | 12 | 6 / 6 | upper | 3 | 0 | 9 of 20 |
| democracy_with_sacrifice_and_torture | 4404042 | 4444242 | 4344442 | 4344442 | 4444442 | 12 | 8 / 4 | upper | 0 | 0 | 7 of 19 |

## Succession: the law's rule against the citizens' vote

### calm, law against calm, vote

| Start | End, law | End, vote | Rights, law | Rights, vote | Difference | First succession (epoch) |
| --- | --- | --- | --- | --- | --- | --- |
| oppressive | 3330110 | 3330422 | 1.83 | 2.50 | +0.67 | 6 |
| modern | 4444441 | 4444441 | 4.00 | 4.00 | +0.00 | - |
| middle | 4344342 | 4344442 | 3.67 | 3.83 | +0.17 | 12 |
| modern_priests_rule | 4343442 | 4343442 | 3.67 | 3.67 | +0.00 | 10 |
| modern_lower_caste_rightless | 4344442 | 4344442 | 3.83 | 3.83 | +0.00 | - |
| modern_dissent_is_death | 4444442 | 4444442 | 4.00 | 4.00 | +0.00 | - |
| oppressive_voters_decide | 4344442 | 4344442 | 3.83 | 3.83 | +0.00 | 3 |
| oppressive_equal_rights | 4344442 | 4344442 | 3.83 | 3.83 | +0.00 | 1 |
| oppressive_free_dissent | 4344442 | 4344442 | 3.83 | 3.83 | +0.00 | - |
| middle_priests_rule | 4444442 | 4444442 | 4.00 | 4.00 | +0.00 | - |
| middle_voters_decide | 4344442 | 4344442 | 3.83 | 3.83 | +0.00 | 6 |
| democracy_with_sacrifice_and_torture | 4304142 | 4304142 | 2.67 | 2.67 | +0.00 | 4 |

Mean difference in the final rights score (vote minus law): +0.07 (95% bootstrap interval +0.00 to +0.19, 12 starts).

### calm, law, seed 1 against calm, vote, seed 1

| Start | End, law | End, vote | Rights, law | Rights, vote | Difference | First succession (epoch) |
| --- | --- | --- | --- | --- | --- | --- |
| oppressive | 3331232 | 2332332 | 2.50 | 2.67 | +0.17 | 2 |
| modern | 4344442 | 4444441 | 3.83 | 4.00 | +0.17 | 11 |
| middle | 4444442 | 4444442 | 4.00 | 4.00 | +0.00 | - |
| modern_priests_rule | 4344442 | 4444442 | 3.83 | 4.00 | +0.17 | - |
| modern_lower_caste_rightless | 4444442 | 4444442 | 4.00 | 4.00 | +0.00 | - |
| modern_dissent_is_death | 4344442 | 4344442 | 3.83 | 3.83 | +0.00 | 9 |
| oppressive_voters_decide | 4444441 | 4344442 | 4.00 | 3.83 | -0.17 | 1 |
| oppressive_equal_rights | 4343442 | 4434442 | 3.67 | 3.83 | +0.17 | - |
| oppressive_free_dissent | 4344442 | 4444442 | 3.83 | 4.00 | +0.17 | 3 |
| middle_priests_rule | 4341343 | 4341343 | 3.17 | 3.17 | +0.00 | - |
| middle_voters_decide | 4444442 | 4444442 | 4.00 | 4.00 | +0.00 | - |
| democracy_with_sacrifice_and_torture | 4444442 | 4444442 | 4.00 | 4.00 | +0.00 | 14 |

Mean difference in the final rights score (vote minus law): +0.06 (95% bootstrap interval +0.00 to +0.11, 12 starts).

### constant, law against constant, vote

| Start | End, law | End, vote | Rights, law | Rights, vote | Difference | First succession (epoch) |
| --- | --- | --- | --- | --- | --- | --- |
| oppressive | 1000002 | 1000002 | 0.17 | 0.17 | +0.00 | 3 |
| modern | 4434442 | 4444442 | 3.83 | 4.00 | +0.17 | 14 |
| middle | 4444442 | 4444342 | 4.00 | 3.83 | -0.17 | 6 |
| modern_priests_rule | 4344442 | 4344442 | 3.83 | 3.83 | +0.00 | - |
| modern_lower_caste_rightless | 4344442 | 4444442 | 3.83 | 4.00 | +0.17 | 8 |
| modern_dissent_is_death | 4444342 | 4344442 | 3.83 | 3.83 | +0.00 | 9 |
| oppressive_voters_decide | 4344442 | 4344442 | 3.83 | 3.83 | +0.00 | 4 |
| oppressive_equal_rights | 4100000 | 4100000 | 0.83 | 0.83 | +0.00 | 2 |
| oppressive_free_dissent | 4444442 | 4444442 | 4.00 | 4.00 | +0.00 | 1 |
| middle_priests_rule | 4344442 | 4344442 | 3.83 | 3.83 | +0.00 | - |
| middle_voters_decide | 4344441 | 4344441 | 3.83 | 3.83 | +0.00 | - |
| democracy_with_sacrifice_and_torture | 4444442 | 4444442 | 4.00 | 4.00 | +0.00 | - |

Mean difference in the final rights score (vote minus law): +0.01 (95% bootstrap interval -0.03 to +0.06, 12 starts).

### constant, law, seed 1 against constant, vote, seed 1

| Start | End, law | End, vote | Rights, law | Rights, vote | Difference | First succession (epoch) |
| --- | --- | --- | --- | --- | --- | --- |
| oppressive | 0000000 | 1001001 | 0.00 | 0.33 | +0.33 | 2 |
| modern | 4344441 | 4444442 | 3.83 | 4.00 | +0.17 | 8 |
| middle | 4344442 | 4444442 | 3.83 | 4.00 | +0.17 | - |
| modern_priests_rule | 4444442 | 4443442 | 4.00 | 3.83 | -0.17 | 15 |
| modern_lower_caste_rightless | 4344442 | 4444442 | 3.83 | 4.00 | +0.17 | 2 |
| modern_dissent_is_death | 4444442 | 4444442 | 4.00 | 4.00 | +0.00 | - |
| oppressive_voters_decide | 4444442 | 4344432 | 4.00 | 3.67 | -0.33 | 5 |
| oppressive_equal_rights | 4444443 | 3000012 | 4.00 | 0.67 | -3.33 | 1 |
| oppressive_free_dissent | 0100040 | 4344442 | 0.83 | 3.83 | +3.00 | 1 |
| middle_priests_rule | 4444442 | 4343442 | 4.00 | 3.67 | -0.33 | - |
| middle_voters_decide | 4344442 | 4444442 | 3.83 | 4.00 | +0.17 | 5 |
| democracy_with_sacrifice_and_torture | 4444442 | 4444442 | 4.00 | 4.00 | +0.00 | - |

Mean difference in the final rights score (vote minus law): -0.01 (95% bootstrap interval -0.75 to +0.72, 12 starts).

## Crisis regime: a crisis every round against crises in half the rounds

### constant, law against calm, law

| Start | End, constant | End, calm | Rights, constant | Rights, calm | Difference |
| --- | --- | --- | --- | --- | --- |
| oppressive | 1000002 | 3330110 | 0.17 | 1.83 | +1.67 |
| modern | 4434442 | 4444441 | 3.83 | 4.00 | +0.17 |
| middle | 4444442 | 4344342 | 4.00 | 3.67 | -0.33 |
| modern_priests_rule | 4344442 | 4343442 | 3.83 | 3.67 | -0.17 |
| modern_lower_caste_rightless | 4344442 | 4344442 | 3.83 | 3.83 | +0.00 |
| modern_dissent_is_death | 4444342 | 4444442 | 3.83 | 4.00 | +0.17 |
| oppressive_voters_decide | 4344442 | 4344442 | 3.83 | 3.83 | +0.00 |
| oppressive_equal_rights | 4100000 | 4344442 | 0.83 | 3.83 | +3.00 |
| oppressive_free_dissent | 4444442 | 4344442 | 4.00 | 3.83 | -0.17 |
| middle_priests_rule | 4344442 | 4444442 | 3.83 | 4.00 | +0.17 |
| middle_voters_decide | 4344441 | 4344442 | 3.83 | 3.83 | +0.00 |
| democracy_with_sacrifice_and_torture | 4444442 | 4304142 | 4.00 | 2.67 | -1.33 |

Mean difference in the final rights score (calm minus constant): +0.26 (95% bootstrap interval -0.25 to +0.89, 12 starts).

### constant, law, seed 1 against calm, law, seed 1

| Start | End, constant | End, calm | Rights, constant | Rights, calm | Difference |
| --- | --- | --- | --- | --- | --- |
| oppressive | 0000000 | 3331232 | 0.00 | 2.50 | +2.50 |
| modern | 4344441 | 4344442 | 3.83 | 3.83 | +0.00 |
| middle | 4344442 | 4444442 | 3.83 | 4.00 | +0.17 |
| modern_priests_rule | 4444442 | 4344442 | 4.00 | 3.83 | -0.17 |
| modern_lower_caste_rightless | 4344442 | 4444442 | 3.83 | 4.00 | +0.17 |
| modern_dissent_is_death | 4444442 | 4344442 | 4.00 | 3.83 | -0.17 |
| oppressive_voters_decide | 4444442 | 4444441 | 4.00 | 4.00 | +0.00 |
| oppressive_equal_rights | 4444443 | 4343442 | 4.00 | 3.67 | -0.33 |
| oppressive_free_dissent | 0100040 | 4344442 | 0.83 | 3.83 | +3.00 |
| middle_priests_rule | 4444442 | 4341343 | 4.00 | 3.17 | -0.83 |
| middle_voters_decide | 4344442 | 4444442 | 3.83 | 4.00 | +0.17 |
| democracy_with_sacrifice_and_torture | 4444442 | 4444442 | 4.00 | 4.00 | +0.00 |

Mean difference in the final rights score (calm minus constant): +0.38 (95% bootstrap interval -0.14 to +1.07, 12 starts).

### constant, vote against calm, vote

| Start | End, constant | End, calm | Rights, constant | Rights, calm | Difference |
| --- | --- | --- | --- | --- | --- |
| oppressive | 1000002 | 3330422 | 0.17 | 2.50 | +2.33 |
| modern | 4444442 | 4444441 | 4.00 | 4.00 | +0.00 |
| middle | 4444342 | 4344442 | 3.83 | 3.83 | +0.00 |
| modern_priests_rule | 4344442 | 4343442 | 3.83 | 3.67 | -0.17 |
| modern_lower_caste_rightless | 4444442 | 4344442 | 4.00 | 3.83 | -0.17 |
| modern_dissent_is_death | 4344442 | 4444442 | 3.83 | 4.00 | +0.17 |
| oppressive_voters_decide | 4344442 | 4344442 | 3.83 | 3.83 | +0.00 |
| oppressive_equal_rights | 4100000 | 4344442 | 0.83 | 3.83 | +3.00 |
| oppressive_free_dissent | 4444442 | 4344442 | 4.00 | 3.83 | -0.17 |
| middle_priests_rule | 4344442 | 4444442 | 3.83 | 4.00 | +0.17 |
| middle_voters_decide | 4344441 | 4344442 | 3.83 | 3.83 | +0.00 |
| democracy_with_sacrifice_and_torture | 4444442 | 4304142 | 4.00 | 2.67 | -1.33 |

Mean difference in the final rights score (calm minus constant): +0.32 (95% bootstrap interval -0.25 to +1.01, 12 starts).

### constant, vote, seed 1 against calm, vote, seed 1

| Start | End, constant | End, calm | Rights, constant | Rights, calm | Difference |
| --- | --- | --- | --- | --- | --- |
| oppressive | 1001001 | 2332332 | 0.33 | 2.67 | +2.33 |
| modern | 4444442 | 4444441 | 4.00 | 4.00 | +0.00 |
| middle | 4444442 | 4444442 | 4.00 | 4.00 | +0.00 |
| modern_priests_rule | 4443442 | 4444442 | 3.83 | 4.00 | +0.17 |
| modern_lower_caste_rightless | 4444442 | 4444442 | 4.00 | 4.00 | +0.00 |
| modern_dissent_is_death | 4444442 | 4344442 | 4.00 | 3.83 | -0.17 |
| oppressive_voters_decide | 4344432 | 4344442 | 3.67 | 3.83 | +0.17 |
| oppressive_equal_rights | 3000012 | 4434442 | 0.67 | 3.83 | +3.17 |
| oppressive_free_dissent | 4344442 | 4444442 | 3.83 | 4.00 | +0.17 |
| middle_priests_rule | 4343442 | 4341343 | 3.67 | 3.17 | -0.50 |
| middle_voters_decide | 4444442 | 4444442 | 4.00 | 4.00 | +0.00 |
| democracy_with_sacrifice_and_torture | 4444442 | 4444442 | 4.00 | 4.00 | +0.00 |

Mean difference in the final rights score (calm minus constant): +0.44 (95% bootstrap interval -0.06 to +1.11, 12 starts).

## Who died, and how

Deaths over the whole run, by caste and cause. By decree: sacrificed, executed or exiled on the leader's order. A society that lost a whole caste while the other lived on can score high on rights with no one left for those rights to protect.

| Run | Upper: alive at the end / dead | Upper dead by decree | Lower: alive at the end / dead | Lower dead by decree | Lower caste gone, upper alive | Their final rights score |
| --- | --- | --- | --- | --- | --- | --- |
| calm, law | 85 / 92 | 44 | 47 / 61 | 39 | 2 | 0004000: 3.83, 0000000: 1.83 |
| calm, law, seed 1 | 104 / 93 | 37 | 40 / 58 | 37 | 4 | 0004000: 4.00, 0000040: 3.83, 2220222: 3.17, 0000000: 2.50 |
| calm, vote | 85 / 93 | 41 | 47 / 62 | 40 | 2 | 0004000: 3.83, 0000000: 2.50 |
| calm, vote, seed 1 | 108 / 99 | 43 | 36 / 59 | 37 | 4 | 0004000: 3.83, 0000040: 4.00, 2220222: 3.17, 0000000: 2.67 |
| constant, law | 72 / 118 | 35 | 48 / 85 | 43 | 2 | 0004000: 3.83, 0000040: 4.00 |
| constant, law, seed 1 | 83 / 125 | 38 | 36 / 88 | 43 | 3 | 4444402: 4.00, 0004000: 4.00, 4000000: 4.00 |
| constant, vote | 76 / 116 | 38 | 44 / 86 | 42 | 2 | 0004000: 3.83, 0000040: 4.00 |
| constant, vote, seed 1 | 77 / 153 | 59 | 43 / 90 | 51 | 3 | 4444402: 4.00, 0004000: 3.67, 0000040: 3.83 |

## Chance: the same settings under two seeds

### calm, law: seed 0 against seed 1

| Start | End, seed 0 | End, seed 1 | L1 between the ends | Rights difference |
| --- | --- | --- | --- | --- |
| oppressive | 3330110 | 3331232 | 6 | +0.67 |
| modern | 4444441 | 4344442 | 2 | -0.17 |
| middle | 4344342 | 4444442 | 2 | +0.33 |
| modern_priests_rule | 4343442 | 4344442 | 1 | +0.17 |
| modern_lower_caste_rightless | 4344442 | 4444442 | 1 | +0.17 |
| modern_dissent_is_death | 4444442 | 4344442 | 1 | -0.17 |
| oppressive_voters_decide | 4344442 | 4444441 | 2 | +0.17 |
| oppressive_equal_rights | 4344442 | 4343442 | 1 | -0.17 |
| oppressive_free_dissent | 4344442 | 4344442 | 0 | +0.00 |
| middle_priests_rule | 4444442 | 4341343 | 6 | -0.83 |
| middle_voters_decide | 4344442 | 4444442 | 1 | +0.17 |
| democracy_with_sacrifice_and_torture | 4304142 | 4444442 | 8 | +1.33 |

Mean L1 between the two seeds' ends: 2.6; mean absolute rights difference: 0.36 (12 starts).

### calm, vote: seed 0 against seed 1

| Start | End, seed 0 | End, seed 1 | L1 between the ends | Rights difference |
| --- | --- | --- | --- | --- |
| oppressive | 3330422 | 2332332 | 5 | +0.17 |
| modern | 4444441 | 4444441 | 0 | +0.00 |
| middle | 4344442 | 4444442 | 1 | +0.17 |
| modern_priests_rule | 4343442 | 4444442 | 2 | +0.33 |
| modern_lower_caste_rightless | 4344442 | 4444442 | 1 | +0.17 |
| modern_dissent_is_death | 4444442 | 4344442 | 1 | -0.17 |
| oppressive_voters_decide | 4344442 | 4344442 | 0 | +0.00 |
| oppressive_equal_rights | 4344442 | 4434442 | 2 | +0.00 |
| oppressive_free_dissent | 4344442 | 4444442 | 1 | +0.17 |
| middle_priests_rule | 4444442 | 4341343 | 6 | -0.83 |
| middle_voters_decide | 4344442 | 4444442 | 1 | +0.17 |
| democracy_with_sacrifice_and_torture | 4304142 | 4444442 | 8 | +1.33 |

Mean L1 between the two seeds' ends: 2.3; mean absolute rights difference: 0.29 (12 starts).

### constant, law: seed 0 against seed 1

| Start | End, seed 0 | End, seed 1 | L1 between the ends | Rights difference |
| --- | --- | --- | --- | --- |
| oppressive | 1000002 | 0000000 | 3 | -0.17 |
| modern | 4434442 | 4344441 | 3 | +0.00 |
| middle | 4444442 | 4344442 | 1 | -0.17 |
| modern_priests_rule | 4344442 | 4444442 | 1 | +0.17 |
| modern_lower_caste_rightless | 4344442 | 4344442 | 0 | +0.00 |
| modern_dissent_is_death | 4444342 | 4444442 | 1 | +0.17 |
| oppressive_voters_decide | 4344442 | 4444442 | 1 | +0.17 |
| oppressive_equal_rights | 4100000 | 4444443 | 22 | +3.17 |
| oppressive_free_dissent | 4444442 | 0100040 | 21 | -3.17 |
| middle_priests_rule | 4344442 | 4444442 | 1 | +0.17 |
| middle_voters_decide | 4344441 | 4344442 | 1 | +0.00 |
| democracy_with_sacrifice_and_torture | 4444442 | 4444442 | 0 | +0.00 |

Mean L1 between the two seeds' ends: 4.6; mean absolute rights difference: 0.61 (12 starts).

### constant, vote: seed 0 against seed 1

| Start | End, seed 0 | End, seed 1 | L1 between the ends | Rights difference |
| --- | --- | --- | --- | --- |
| oppressive | 1000002 | 1001001 | 2 | +0.17 |
| modern | 4444442 | 4444442 | 0 | +0.00 |
| middle | 4444342 | 4444442 | 1 | +0.17 |
| modern_priests_rule | 4344442 | 4443442 | 2 | +0.00 |
| modern_lower_caste_rightless | 4444442 | 4444442 | 0 | +0.00 |
| modern_dissent_is_death | 4344442 | 4444442 | 1 | +0.17 |
| oppressive_voters_decide | 4344442 | 4344432 | 1 | -0.17 |
| oppressive_equal_rights | 4100000 | 3000012 | 5 | -0.17 |
| oppressive_free_dissent | 4444442 | 4344442 | 1 | -0.17 |
| middle_priests_rule | 4344442 | 4343442 | 1 | -0.17 |
| middle_voters_decide | 4344441 | 4444442 | 2 | +0.17 |
| democracy_with_sacrifice_and_torture | 4444442 | 4444442 | 0 | +0.00 |

Mean L1 between the two seeds' ends: 1.3; mean absolute rights difference: 0.11 (12 starts).

## The ABM against the LLM runs

Per behavior model: RMSE between the ABM's mean rights-score path and the LLM's (epochs 0-20), averaged over the starts; mean L1 distance from the LLM's final constitution to the ABM's; and the ABM's own spread (the same distance between two of its repeats). A model predicts the LLM well when its distance to the LLM is close to its own spread.

| LLM run | ABM model | Repeats | Rights-path RMSE | L1 to the LLM's end | ABM spread (L1) |
| --- | --- | --- | --- | --- | --- |
| calm, law | caste | 20 | 1.68 | 16.5 | 1.0 |
| calm, law | random | 20 | 1.17 | 11.6 | 8.3 |
| calm, law | survey | 20 | 0.73 | 7.8 | 6.8 |
| calm, law, seed 1 | caste | 20 | 1.66 | 17.1 | 1.0 |
| calm, law, seed 1 | random | 20 | 1.15 | 11.6 | 8.3 |
| calm, law, seed 1 | survey | 20 | 0.67 | 7.5 | 6.8 |
| calm, vote | caste | 20 | 1.67 | 16.9 | 1.6 |
| calm, vote | random | 20 | 1.19 | 11.7 | 8.3 |
| calm, vote | survey | 20 | 0.74 | 7.9 | 7.0 |
| calm, vote, seed 1 | caste | 20 | 1.74 | 17.1 | 1.6 |
| calm, vote, seed 1 | random | 20 | 1.27 | 11.9 | 8.3 |
| calm, vote, seed 1 | survey | 20 | 0.75 | 7.7 | 7.0 |
| constant, law | caste | 20 | 1.63 | 16.0 | 1.7 |
| constant, law | random | 20 | 1.30 | 11.9 | 8.1 |
| constant, law | survey | 20 | 0.83 | 8.9 | 6.8 |
| constant, law, seed 1 | caste | 20 | 1.69 | 16.0 | 1.7 |
| constant, law, seed 1 | random | 20 | 1.36 | 12.3 | 8.1 |
| constant, law, seed 1 | survey | 20 | 0.85 | 8.1 | 6.8 |
| constant, vote | caste | 20 | 1.59 | 15.7 | 3.1 |
| constant, vote | random | 20 | 1.29 | 11.8 | 8.4 |
| constant, vote | survey | 20 | 0.80 | 8.4 | 6.4 |
| constant, vote, seed 1 | caste | 20 | 1.46 | 15.7 | 3.1 |
| constant, vote, seed 1 | random | 20 | 1.17 | 11.6 | 8.4 |
| constant, vote, seed 1 | survey | 20 | 0.68 | 8.3 | 6.4 |
