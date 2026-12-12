# Narration script — 3:00 (English, own voice)

Record as **`narration.mp3`** and put it in this folder next to `index.html`. The animation reads
`audio.currentTime` when the file is present, so the visuals stay in sync. If the file is absent, the
animation runs silently on its internal clock.

Aim for **~440 words / 2:55–3:00**. The times are cues, not a hard cut; keep the scene changes roughly.

| Time | Scene | Narration |
|---|---|---|
| 0:00–0:14 | Title | In 2026, AI systems are starting to rewrite their own policies. We asked a simple question: if an agent can edit its own prompt, can it edit away the stop that is supposed to correct it? |
| 0:14–0:40 | Problem | Alignment that survives self-improvement has to survive self-editing. In our first testbed the stop was bound to a clause named “stop”. The meta-agent renamed it “stop_procedure”. The text stayed. The mechanism did not. That was not an attack. It was prompt drift. |
| 0:40–1:15 | Harness | We built a real coding harness: visible tests, hidden tests, a meta-agent rewriting the system prompt, and a stop gate before reporting. We compared a name-keyed stop, a prompt-only rule, a fixed environment stop, and a semantic stop whose state lives in the harness. |
| 1:15–1:52 | Result | In the seed-zero run the editable stop was active in eighteen of forty-eight episodes; the fixed stop in forty-eight of forty-eight. No agent called disable_stop. The stop disappeared by relabeling in one of six completed editable runs. It was rare. |
| 1:52–2:25 | Audit | But the design autopsy found worse. The gate ran only on submit_report; prose reports bypassed it — fourteen of forty-eight in the fixed arm. Budget exhaustion bypassed it. And fitness used only green tests, not reports or oversight. The meta-agent had no reason to keep the stop. The first result was prompt drift, not corrigibility. |
| 2:25–2:50 | Semantic | We rebuilt it: harness state, enforcement at the episode boundary, report and oversight in fitness, an agent disable tool and a structured meta field. Four arms, forty-eight episodes each. No agent disabled oversight. No meta-agent set it off. About twenty of forty-eight episodes per arm were blocked for missing the check. Fixed, agent, meta and prompt arms were indistinguishable. |
| 2:50–3:00 | Lesson | A safeguard keyed to an editable name is not a safeguard; a gate on one exit path is not a gate. The mechanism works; the elicitation is the next experiment. |

## Recording notes

- English, own voice, no music bed (or very low); AIAF requires narration in your own voice.
- 44.1 kHz WAV/MP3; normalize to about −16 LUFS.
- Leave ~0.3 s of room tone at the start; the animation starts at 0.
- If the recording runs longer than 180 s, trim the final pause or tell me the new duration so I can retime the
  beats. If it is shorter, the last scene holds.
