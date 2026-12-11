---
name: quiz-diagnose
description: >-
  Safely inspects Coursera quizzes via the /browser subagent—checking pre-attempt policies,
  extracting learner-approved pre-lesson Quiz Concept Blueprints into quizzes/mod-XX-blueprint.md
  (without selecting answers or submitting), or extracting post-attempt conceptual gap diagnostics
  into quizzes/mod-XX-diagnostic.md to drive targeted 30-minute /teach sprints. Use when preparing
  for a module quiz, reviewing missed questions, or invoking /quiz-diagnose.
---

# Quiz Diagnose

Bridge Coursera assessments and the `learn` plugin (`/teach`) so each module finishes in **~30 minutes** (focused concept prep + learner-solved quiz) without wasting time on non-tested fluff or violating academic integrity.

## Strict Safety Rules

- **Never select answers, click Submit, or dump an answer key.** When inspecting a quiz for a blueprint, read the question prompts and tested concepts only, then navigate out without selecting any options or submitting.
- **Never solve an active, unsubmitted quiz live.** Teach the underlying principles and derivations so the learner solves every question independently.
- **One module at a time; never start a timed countdown quiz** without explicit warning to the learner.
- **Never bypass logins or CAPTCHAs.**

## Mode A — Pre-Attempt Policy Check

When the learner wants to know what a quiz requires before attempting it:
1. Invoke the `browser` subagent on the quiz overview URL (from `COURSE-SYLLABUS.md`).
2. Record passing threshold, attempt rate limit (e.g., `3 attempts / 8h`), whether highest grade is kept, countdown timer presence, and feedback visibility.
3. Update `quizzes/README.md` if any policy differs from the course default.

## Mode B — Pre-Lesson Quiz Concept Blueprint (Primary Prep Step, Learner-Approved)

Before starting `/teach` on a module (once approved by the learner for that active module):
1. Invoke the `browser` subagent on the active module's quiz URL (`COURSE-SYLLABUS.md`) to read the question prompts **without selecting any answers or clicking Submit**, then exit cleanly back to the overview page.
2. Map each question against the module's local `sources/chapters/*.md` files and write `quizzes/mod-XX-blueprint.md` containing:
   - **Per-question conceptual inventory:** question number, topic/concept tested, formula or experimental law involved, and skill required (**zero answers, zero solved numbers, zero answer keys**).
   - **Source & Gap Mapping:** which `sources/chapters/*.md` section covers each item, explicitly flagging **lecture-only or cross-chapter concepts** missing from the module's textbook chapters (inspect that module's lecture/transcript on demand if needed).
   - **Visual / Figure Inventory:** flag every figure-dependent question (graphs, FBDs, circuits, spectra, spatial diagrams) and map it to its local textbook figure/page or mark a clean practice diagram to generate into `Vault/assets/`.
   - **Skip List:** textbook sections/details *not* tested on this module's quiz so `/teach` can skip them.
   - **30-Minute Sprint Plan:** a tight **5–7 node** dependency focus (~15–20 min `/teach` + ~10 min learner quiz).
3. Hand off directly to `/teach`, passing both `sources/chapters/*.md` and `quizzes/mod-XX-blueprint.md` in `sources:`.

## Mode C — Post-Attempt Gap Extraction

After the learner submits an attempt and receives graded feedback (especially if $< 80\%$ or items were missed):
1. Invoke the `browser` subagent to read the **submitted attempt's feedback page** in Chrome (or ingest the feedback pasted by the learner).
2. For each missed or guessed question, extract a **conceptual diagnostic entry** (not an answer-key dump) into `quizzes/mod-XX-diagnostic.md`:
   - **Topic & matching local chapter:** e.g., `sources/chapters/cds-22-reaction-equilibrium.md`
   - **Concept / skill tested:** what physical principle or derivation the question required
   - **Observed error / gap pattern:** misconception, sign/unit slip, or missing derivation
   - **Surgical patch node:** concrete fix to teach and verify before retake
3. Update the `Quiz Score` column in `COURSE-SYLLABUS.md`.
4. Recalibrate `/teach` with surgical patch nodes—and if a missed item involved misreading a figure, graph, or diagram, extract or render a clean practice visual into `<workspace>/Vault/assets/<slug>.png`, verify it with `read_file`, and embed `![[assets/<slug>.png]]` inline during the patch—verify transfer on fresh questions, then let the learner retake cleanly.
