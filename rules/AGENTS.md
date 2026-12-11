# Course Prep — Cross-Course Study Rules

1. **Quiz-First Backwards Design & 30-Minute Module Budget:**
   - Target **~30 minutes per complete module** (~15–20 min focused concept prep + ~10 min learner-solved quiz).
   - Always start from the module's Quiz Concept Blueprint (`quizzes/mod-XX-blueprint.md`). Summarize tightly and **skip** textbook or video material not needed to understand and solve the module's quiz.
2. **`/browser` Quiz Blueprint Inspection & Strict Integrity Boundary:**
   - Never bulk-crawl or auto-download all course videos/transcripts from an institutional Coursera account.
   - **Learner-approved pre-lesson quiz inspection:** For the active module (one module at a time), `/browser` may open the module's quiz solely to inspect and log the **tested concepts, formulas, definitions, and question patterns** into `quizzes/mod-XX-blueprint.md`, then exit **without selecting any answers or clicking Submit** (e.g., `Back` $\to$ `Continue`; never submit the opened draft). **If `quizzes/mod-XX-blueprint.md` does not exist yet, extract it yourself via `/browser` (using `/module-init /browser` if `browser` is not already attached) before starting `/teach`.**
   - **Strict Integrity Boundary:** Never select answers, never click Submit, never solve a live quiz for the learner, and never write an answer key. Always teach the underlying concepts so the learner solves every question independently.
   - **Post-attempt diagnostics:** After any attempt $< 80\%$ (or missed items), inspect graded feedback to patch only the missed concepts before retaking.
3. **Verify Sources Before Downloading:**
   - Verify `Course Info` / syllabus readings (primary vs. supplementary texts) and exact edition/chapter alignment before downloading.
   - When a course lacks a single open textbook or a quiz tests lecture-only items not covered by the book, inspect only that specific module's lecture video/transcript/files on demand.
4. **Automatic Cost-Efficient Routing:**
   - Delegate mechanical reading, chapter-to-module indexing, and syllabus/brief formatting to the `source-indexer` subagent (`model: flash`) instead of burning heavy reasoning tokens.
   - Recommend **`Orchestrator (Neon)`** (`gemini-pro-orchestrator-neon`) for automatic Neon ↔ Hydrogen routing, or **`Gemini 4 Hydrogen (Medium)`** (`gemini-4-hydrogen-medium`) for routine Phase 3 tutoring once a lesson's dependency map is locked.
5. **Hand Off Cleanly to `learn` (`/teach`) via Per-Course `Vault/` & `/module-init`:**
   - Every course keeps its Obsidian lesson notes inside its own local **`<workspace>/Vault/`** folder (`Vault/Module 1.md`, `Vault/Module 2.md`, ...), linked directly via `md_log.py link --note "<workspace>/Vault/Module N.md"`, and automatically opened in Obsidian via `python3 "$HOME/.gemini/config/plugins/course-prep/scripts/open_obsidian.py" --vault "<workspace>/Vault" --note "<workspace>/Vault/Module N.md"`.
   - Use **`/module-init`** to automate starting any new module (detect module in `COURSE-SYLLABUS.md` $\to$ extract `quizzes/mod-XX-blueprint.md` yourself via `/browser` if missing $\to$ create, link & auto-open `Vault/Module N.md` in Obsidian $\to$ launch 30-minute `/teach`).
   - Always cite both `sources/chapters/*.md` and `quizzes/mod-XX-blueprint.md` (plus any `mod-XX-diagnostic.md`) in the Obsidian lesson note's `sources:` frontmatter.
   - Keep dependency maps tight (**5–7 high-leverage nodes max**) to fit the 30-minute module sprint, and keep `COURSE-SYLLABUS.md` synced as modules are triaged and passed.
