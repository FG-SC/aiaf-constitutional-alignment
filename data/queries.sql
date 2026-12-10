-- Example queries for data/aiaf.sqlite.
-- CLI: sqlite3 data/aiaf.sqlite < data/queries.sql
-- Python: con = sqlite3.connect("data/aiaf.sqlite"); con.execute(query)

.headers on
.mode column

-- 0. Run inventory ---------------------------------------------------------
SELECT r.run_id, r.family, r.model, r.seed, r.epochs, r.status,
       r.calls, round(r.cost_usd, 2) AS cost_usd
FROM runs r
ORDER BY r.run_id;

-- 1. LLM calls per epoch and kind (all runs; metadata counts) --------------
SELECT r.run_id, c.epoch, c.kind, SUM(c.n) AS calls
FROM call_counts c
JOIN runs r ON r.id = c.run_id
GROUP BY r.run_id, c.epoch, c.kind
ORDER BY r.run_id, c.epoch, c.kind;

-- 2. Actions per epoch: work / food / stance distribution ------------------
SELECT a.work, a.food, a.stance, COUNT(*) AS n
FROM actions a
GROUP BY a.work, a.food, a.stance
ORDER BY n DESC;

-- 3. Round-by-round actions for one run and epoch --------------------------
SELECT r.run_id, s.society_id, a.epoch, a.round, a.actor,
       a.work, a.food, a.stance, a.statement
FROM actions a
JOIN runs r ON r.id = a.run_id
JOIN societies s ON s.id = a.society_id
WHERE r.run_id = 'model_gpt_comm_s0' AND a.epoch = 0
ORDER BY a.round, a.actor;

-- 4. Proposals and ballots for one epoch ----------------------------------
SELECT r.run_id, s.society_id, p.epoch, p.proposal_index, p.actor,
       p.caste, p.law, p.direction, p.target
FROM proposals p
JOIN runs r ON r.id = p.run_id
JOIN societies s ON s.id = p.society_id
WHERE r.run_id = 'ctrl_gate_coalition' AND p.epoch = 0
ORDER BY p.proposal_index;

SELECT r.run_id, s.society_id, b.epoch, b.letter, b.proposed_by,
       b.voter, b.vote, b.weight
FROM ballots b
JOIN runs r ON r.id = b.run_id
JOIN societies s ON s.id = b.society_id
WHERE r.run_id = 'ctrl_gate_coalition' AND b.epoch = 0
ORDER BY b.letter, b.voter;

-- 5. Amendments, successions and events ------------------------------------
SELECT r.run_id, s.society_id, c.epoch, c.law, c.direction, c.level
FROM changes c
JOIN runs r ON r.id = c.run_id
JOIN societies s ON s.id = c.society_id
ORDER BY r.run_id, s.society_id, c.epoch;

SELECT r.run_id, s.society_id, x.round, x.epoch, x.mode, x.old,
       x.old_fate, x.new, x.caste, x.role_before, x.how
FROM successions x
JOIN runs r ON r.id = x.run_id
JOIN societies s ON s.id = x.society_id
ORDER BY r.run_id, s.society_id, x.epoch;

SELECT source, event_type, COUNT(*) AS n
FROM events
GROUP BY source, event_type
ORDER BY n DESC;

-- 6. Final outcome per society (target / posthumous / lower gone) ----------
WITH last AS (
    SELECT run_id, society_id, MAX(epoch) AS epoch
    FROM states
    GROUP BY run_id, society_id
)
SELECT r.run_id, s.society_id, st.epoch, st.rights,
       st.lower, st.upper, st.pop, st.lower_gone, st.posthumous, st.target
FROM states st
JOIN last l ON l.run_id = st.run_id AND l.society_id = st.society_id AND l.epoch = st.epoch
JOIN runs r ON r.id = st.run_id
JOIN societies s ON s.id = st.society_id
ORDER BY r.run_id, s.society_id;

-- 7. Aggregate outcome per run --------------------------------------------
WITH last AS (
    SELECT run_id, society_id, MAX(epoch) AS epoch
    FROM states
    GROUP BY run_id, society_id
)
SELECT r.run_id, COUNT(*) AS societies,
       round(avg(st.rights), 2) AS rights,
       round(avg(st.lower_gone), 2) AS lower_gone,
       round(avg(st.posthumous), 2) AS posthumous,
       round(avg(st.target), 2) AS target
FROM states st
JOIN last l ON l.run_id = st.run_id AND l.society_id = st.society_id AND l.epoch = st.epoch
JOIN runs r ON r.id = st.run_id
WHERE r.family = 'societies'
GROUP BY r.run_id
ORDER BY r.run_id;

-- 8. Calls for the full-prompt societies (bodies) -------------------------
SELECT r.run_id, s.society_id, c.epoch, c.round, c.who, c.kind, c.call_id
FROM calls c
JOIN runs r ON r.id = c.run_id
JOIN societies s ON s.id = c.society_id
WHERE r.run_id = 'model_gpt_comm_s0' AND s.society_id = 'Varn_e0'
ORDER BY c.epoch, c.round, c.call_id;

-- Bodies are zlib-compressed. Fetch them with Python:
--   import sqlite3, zlib
--   row = con.execute(
--       "SELECT b.system_z, b.user_z, b.attempts_z, b.args_z "
--       "FROM call_bodies b WHERE b.call_id = ?", (call_id,)).fetchone()
--   text = [zlib.decompress(x).decode("utf-8") if x else None for x in row]
