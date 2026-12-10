# 3-minute video script (English, own voice)

**Constitutional Alignment: Steering Self-Improving LLM Societies with Convex Potentials**
AI Alignment Hackathon in Brazil 2026 — Track 1: Swarms and multi-agent systems
Target: ~3:00, ~430 words, calm pace. Record your own voice; the rules require English narration.

---

**[0:00–0:20] The problem.**
Alignment has to survive self-improvement. A model that keeps changing, or that helps build its successor,
can edit the very text we aligned it on. My question is not only "is this model aligned?" but "will the rules
that keep it aligned survive when the system can rewrite them?"

**[0:20–0:50] The reframing.**
I treat a constitution as a mechanism, not a reward. A constitution allocates power — who votes, who may be
sacrificed, how labor and punishment work — and the equilibrium of that game is the society we get. Many
constitutions are possible. I let them compete under survival selection and shocks, measure the dynamics,
and then insert a specific agent to try to steer the trajectory.

**[0:50–1:20] The testbed.**
Eight LLM citizens live under seven laws: rights, labor, sacrifice, authority, punishment, dissent,
resources. They face famines, crime, plagues and wars; they decree, act, propose, vote, may revolt, replace
their leader, and rewrite their creed. The engine is rule-blind: the laws matter only through what the
citizens read, decide and enforce. Twelve named starts range from an oppressive corner to a modern one, and
every run is logged with reasoning and a reproducibility manifest.

**[1:20–1:45] What the dynamics show.**
Three findings. A ratchet: laws rise and stay. An authority gate: from a theocratic level zero, the chance
of moving up is nine percent per epoch. And a posthumous constitution: twenty-two of eighty-six surviving
societies lose their lower caste, and eighteen of those twenty-two have equal rights on paper. The law
protects a group that is no longer there.

**[1:45–2:15] The controller result.**
The seat protects and the goal covers. A gate-first reformer in the leader seat ends with zero lower-caste
loss and ninety-two percent target; the priest–leader coalition matches it and opens the gate earlier. A
rights-first priest doubles the loss to forty-two percent. Under constant crises only the coalition holds:
zero loss, one hundred percent target. A rewriteable goal is lost — none of the surviving priest creeds
still mention the gate.

**[2:15–2:35] Communication and the potential.**
Public talk plus longer memory improves the text — plus zero point three two rights, plus seventeen points
target — but survival stays unchanged. So I replaced a hand-tuned score with a convex potential: a
normalized p-norm on the laws plus a log-barrier on the caste shares. It makes survival dominate without
arbitrary weights. At balanced castes, losing one caste costs five point five two, while the whole law
distance is at most one.

**[2:35–3:00] What it means.**
Alignment that survives self-improvement has to live in structures that are fixed in the environment and
that make the system more capable — the seat, the coalition, the mechanism — not in declarations the system
can edit. The next experiment inserts the agent mid-run to test whether a late intervention can still steer
the trajectory. Code, prompts, manifests and the extended paper are in the repository. Thank you.
