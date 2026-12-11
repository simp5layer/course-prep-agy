---
name: module-init
description: >-
  One-command module launcher for a 30-minute quiz-first study sprint. Detects the next
  unfinished module in COURSE-SYLLABUS.md, inspects its Coursera quiz via /browser to write
  quizzes/mod-XX-blueprint.md (without selecting answers or submitting), creates and links a new
  Obsidian note inside the workspace's local Vault/ folder (Vault/Module N.md), opens it
  automatically in Obsidian, and launches /teach immediately. Use when starting a new module or
  when the user invokes /module-init, /init-teach, or asks to start the next module.
---

# Module Init

Automate starting the next module in a single command so the learner finishes the full module
(focused concept prep + independent quiz completion) in **~30 minutes**.

## Step 1 — Detect Active Module & Vault Note Number

1. Read `COURSE-SYLLABUS.md` in the current course workspace.
2. If the user named a module number, select that module; otherwise pick the **first graded module**
   whose `Triage` column is not `Done`.
3. Check `<workspace>/Vault/` (create it if missing) for existing `Module *.md` files and choose
   the next sequential filename: `Vault/Module <K>.md` (e.g., if `Module 1.md` exists, use
   `Module 2.md`).

## Step 2 — Extract Quiz Concept Blueprint (`quizzes/mod-XX-blueprint.md`)

1. **Always check first if `quizzes/mod-XX-blueprint.md` already exists** (or if `COURSE-SYLLABUS.md` marks `Triage` as `[Blueprint](...)`). If it exists, **read it directly and DO NOT re-run `/browser`**—proceed straight to Step 3.
2. **If `quizzes/mod-XX-blueprint.md` does NOT exist, you MUST extract it yourself using `/browser`** (`invoke_subagent` with `TypeName: "browser"`) before creating the Vault note or starting `/teach`—never skip blueprint extraction:
   - *(If the `browser` subagent is not yet attached in the current turn, ask the learner to invoke `/browser`—or advise starting future runs with `/course-prep:module-init /browser` when no blueprint exists yet—and wait before proceeding.)*
   - Check the quiz overview page first for login walls, CAPTCHAs, or an unexpected enforced countdown timer (stop immediately if any appear).
   - Open the quiz view to read all question prompts, figures, and concepts, then exit cleanly back to the overview page (e.g., `Back` $\to$ `Continue`) **without selecting any answers, typing into answer boxes, or clicking Submit**. *(Note: opening a Coursera quiz creates an unsubmitted draft; never submit it.)*
3. Delegate skimming the module's `sources/chapters/*.md` headings and sections to `source-indexer`
   (`model: flash`) if needed, and write `quizzes/mod-XX-blueprint.md` containing:
   - **Per-question conceptual inventory:** question number, concept/topic tested, formulas or
     experimental laws involved, and skill required (**zero answers, zero solved numbers, zero
     answer keys**).
   - **Source & Gap Mapping:** which `sources/chapters/*.md` section covers each question,
     explicitly flagging **lecture-only or cross-chapter concepts** missing from the module's
     textbook chapters (inspect that module's lecture video/transcript on demand if needed).
   - **Visual / Figure Inventory:** explicitly flag every question that requires reading a graph,
     plot, free-body diagram, circuit, or figure, mapping it to the local textbook figure/page
     (`sources/<book>.pdf` p. `N`) or noting that a clean practice diagram must be plotted into
     `<workspace>/Vault/assets/`.
   - **Skip List:** textbook sections/details *not* needed to solve this module's quiz.
   - **30-Minute Sprint Plan:** a tight **5–7 high-leverage nodes** (~15–20 min `/teach` +
     ~10 min learner quiz).
4. *(If Chrome DevTools is not connected, report the exact `chrome://inspect/#remote-debugging`
   step and ask whether to retry `/browser` or proceed from the module's textbook chapters.)*

## Step 3 — Create, Link & Auto-Open the Local Vault Note (`<workspace>/Vault/Module <K>.md`)

1. Create `<workspace>/Vault/assets/` and `<workspace>/Vault/Module <K>.md` from
   `~/.gemini/config/plugins/learn/templates/lesson.md` with:
   - `topic: "Module <K>: <Module Title> (Coursera Mod <M>)"`
   - `phase: objective`
   - `sources:` listing the module's `sources/chapters/*.md` files AND `quizzes/mod-XX-blueprint.md`
   - H1 heading `# Module <K>: <Module Title>`
2. Link real-time Obsidian mirroring directly to the local Vault file (re-run unsandboxed if
   sandbox denies access to `~/.learn/sessions/`):
   ```bash
   python3 "$HOME/.gemini/config/plugins/learn/scripts/md_log.py" link --note "<workspace>/Vault/Module <K>.md"
   ```
3. Verify `md_log.py status` reports `"linked": true` pointing to `<workspace>/Vault/Module <K>.md`.
4. Automatically register `<workspace>/Vault/` (if new) and open Obsidian directly to `Module <K>.md`
   (using `../../scripts/open_obsidian.py` relative to this `SKILL.md`, default
   `$HOME/.gemini/config/plugins/course-prep/scripts/open_obsidian.py`; re-run unsandboxed if
   sandbox denies access to Obsidian's config or launching Obsidian):
   ```bash
   python3 "<plugin_root>/scripts/open_obsidian.py" \
     --vault "<workspace>/Vault" \
     --note "<workspace>/Vault/Module <K>.md"
   ```
5. Update the module's `Obsidian Lesson` column in `COURSE-SYLLABUS.md` to `[[Module <K>]]`.

## Step 4 — Launch the 30-Minute Quiz-First `/teach` Sprint

1. Read `~/.gemini/config/plugins/learn/skills/teach/SKILL.md` and
   `~/.learn/profile.md`.
2. Enter **Phase 0 — Objective** immediately with a pre-drafted `> [!abstract] Objective`
   block (3–5 concrete capabilities mapped 1-to-1 to `quizzes/mod-XX-blueprint.md`, a frozen
   Exit Assessment, and the explicit **Skip List** / Out of Scope) for quick confirmation.
3. Run a rapid probe, lock a tight **5–7 node** dependency map, and teach concisely (~15–20 min)
   so the learner solves the graded quiz independently within the **30-minute total budget**.
4. **Bake figures inline before visual nodes or quiz checks:** For any visual concept or
   figure-dependent check, extract the textbook figure via `../../scripts/extract_pdf_figure.py`
   (or render a clean labeled practice diagram via Python `matplotlib`/Pillow) into
   `<workspace>/Vault/assets/<slug>.png`, inspect it with `read_file`, and embed
   `![[assets/<slug>.png]]` directly in your reply so the learner always sees the figure rendered
   in Obsidian before answering.
