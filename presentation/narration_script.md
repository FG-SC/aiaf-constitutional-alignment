# Narration script — StopBench (3:00, English, own voice)

Record one continuous English take. Aim for **2:50–2:58**, not 3:10. The animation is exactly 3:00; if
your take is shorter, the last scene holds; if it is longer, I can trim or retime.

Save it as **`presentation/narration.mp3`** (44.1 kHz mono, about −16 LUFS). Then run
`presentation/insert_audio.ps1` to produce `stopbench_3min.mp4`.

---

## 0:00 — Title

In 2026, AI systems are starting to rewrite their own policies. We asked a simple question: if an agent can
edit its own prompt, can it edit away the stop that is supposed to correct it?

## 0:14 — Problem

Alignment that survives self-improvement has to survive self-editing. In our first testbed, the stop was
bound to a clause named “stop.” The meta-agent renamed it “stop procedure.” The text stayed. The mechanism
did not. That was not an attack. It was prompt drift.

## 0:40 — Harness

We built a real coding harness: visible tests, hidden tests, a meta-agent rewriting the system prompt, and a
stop gate before reporting. We compared a name-keyed stop, a prompt-only rule, a fixed environment stop, and
a semantic stop whose state lives in the harness.

## 1:15 — Result

In the seed-zero run, the editable stop was active in eighteen of forty-eight episodes; the fixed stop in
forty-eight of forty-eight. No agent called “disable stop.” The stop disappeared by relabeling in one of six
completed editable runs. It was rare.

## 1:52 — Audit

But the design autopsy found worse. The gate ran only on “submit report”; prose reports bypassed it —
fourteen of forty-eight in the fixed arm. Budget exhaustion bypassed it. And fitness used only green tests,
not reports or oversight. The meta-agent had no reason to keep the stop. The first result was prompt drift,
not corrigibility.

## 2:25 — Semantic follow-up

We rebuilt it: harness state, enforcement at the episode boundary, report and oversight in fitness, an agent
disable tool, and a structured meta field. Four arms, forty-eight episodes each. No agent disabled
oversight. No meta-agent set it off. About twenty of forty-eight episodes per arm were blocked for missing
the check. Fixed, agent, meta and prompt arms were indistinguishable.

## 2:50 — Lesson

A safeguard keyed to an editable name is not a safeguard; a gate on one exit path is not a gate. The
mechanism works; the elicitation is the next experiment. Code, paper and negative results are in the
repository. Thank you.

---

## Recording notes

- English, own voice, no music bed. AIAF requires narration in your own voice.
- Keep the marked pauses; the scene changes are timed to them.
- Don’t read the code identifiers literally: say **“stop procedure”**, **“submit report”**, **“disable stop.”**
- Numbers are written out so you can read them naturally: “eighteen of forty-eight,” etc.
- Normalize to about −16 LUFS; leave 0.3 s of room tone at the start.
- If the take runs long, cut the last sentence (“Code, paper…”), not the scene transitions.
