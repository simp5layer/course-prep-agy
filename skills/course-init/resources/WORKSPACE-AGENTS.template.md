# {{COURSE_TITLE}} Workspace — Agent Guidelines

This workspace is dedicated to **{{COURSE_TITLE}}** (`{{COURSE_URL}}`) for **{{PROGRAM_NAME}}**.
- **Passing Requirement:** {{GRADING_SUMMARY}} + real-life exam readiness.

## Primary Sources in This Workspace

- **`COURSE-SYLLABUS.md`** — Master tracker mapping every module and graded assessment to exact local source files. Keep it updated as modules are triaged, taught, and passed.
- **`sources/chapters/`** — Extracted primary textbook/reference chapters. Treat these as the primary source and record their paths in `sources:` frontmatter when running `/teach`.
- **`quizzes/`** — Quiz policies and post-attempt missed-question diagnostics captured selectively via `/browser`.

- **`Vault/`** — Local Obsidian vault for this course (`Vault/Module 1.md`, `Vault/Module 2.md`, ...), keeping all notes inside this workspace.

## Learning & Tutoring Workflow (Quiz-First 30-Minute Module Sprint)

1. **One-Command Module Start (`/module-init`):** Use `/module-init` to detect the next module, extract `quizzes/mod-XX-blueprint.md` via `/browser` (without selecting answers or clicking Submit), create and link `Vault/Module N.md`, automatically open it in Obsidian, and start `/teach`.
2. **Target ~30 Minutes Per Module:** Budget ~15–20 min for focused concept prep and ~10 min for the learner to solve the graded quiz independently. Explicitly **skip** textbook/video material not needed for the quiz.
3. **Tight, Quiz-Aligned `/teach` Loop:** Keep dependency maps compact (**5–7 high-leverage nodes max**) in `Vault/Module N.md`, citing both `sources/chapters/*.md` and `quizzes/mod-XX-blueprint.md` in `sources:` frontmatter. Never dump answer keys or solve active quizzes live.
4. **Post-Attempt Patch & Sync:** If any attempt misses items, log conceptual gaps in `quizzes/mod-XX-diagnostic.md` (Mode C), patch only those gaps, and keep `COURSE-SYLLABUS.md` synced.
5. **Bake Visuals Inline (`Vault/assets/`):** Never just reference figures, graphs, or diagrams in prose; extract textbook figures (`extract_pdf_figure.py`) or plot clean practice diagrams into `Vault/assets/<slug>.png`, verify with `read_file`, and embed `![[assets/<slug>.png]]` directly in your reply so they render inside Obsidian before quiz checks.
