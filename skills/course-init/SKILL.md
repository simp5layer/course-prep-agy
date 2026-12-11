---
name: course-init
description: >-
  Initializes a new course workspace for active, exam-focused study using open-access
  textbooks, read-only /browser Coursera syllabus/quiz inspection, and the `learn` plugin
  (/teach) in Obsidian. Use when starting a new Coursera or university STEM course directory
  (e.g., Mechanics, Physics 102, Materials Science) or when the user invokes /course-init.
---

# Course Init

Automate setting up a clean, self-contained course workspace so the learner can skip
re-watching lectures on settled ground and jump straight into probe-first active learning
with the `learn` plugin (`/teach`).

## Step 1 — Verify `learn` Plugin & Obsidian Config

1. Confirm `learn` is installed (`agy plugin list`) and check for `~/.learn/config.json` or
   `~/.claude/learn/config.json`.
2. If `learn` is missing, tell the user how to install it from GitHub (`git clone https://github.com/simp5layer/learn.git && agy plugin install ./learn`).
   If the Obsidian config is missing, run `/learn-setup` first.

## Step 2 — Extract Course Syllabus & Verify Textbooks

Given a Coursera course URL (e.g., `https://www.coursera.org/learn/<slug>`):

1. **Public Syllabus Extraction (no login needed):**
   Run [parse_coursera_public.py](./scripts/parse_coursera_public.py):
   ```bash
   python3 "<skill_dir>/scripts/parse_coursera_public.py" "<coursera_course_url>"
   ```
   *(If sandboxed, fetch the HTML with `curl` outside the sandbox into a temp/scratch file and
   pass `--html <file>` to the script.)*
   This prints the full course description, all modules, every lecture/reading/assessment title,
   and any textbook references mentioned publicly.

2. **Read-Only `/browser` Verification (if Chrome remote debugging is active):**
   Invoke the `browser` subagent (strictly **read-only** — NEVER click *Start*, *Resume*, or
   *Submit* on any quiz!) to inspect:
   - `/home/assignments` (Grades page): exact titles, weights, due dates, current status, and
     direct URLs for every graded quiz/assignment.
   - Module 1 `Course Info` / syllabus readings: confirm the **complete** list of assigned and
     optional textbooks, formula sheets, and grading pass thresholds.
   - 1–2 representative quiz overview pages (without starting): record passing grade, attempt
     policy (attempts per interval, cooldown, highest vs. latest), timer (`allowedDuration`),
     and feedback visibility.
   - 1 lecture page briefly: note whether the right-edge `Files` tab offers downloadable slides,
     readings, or transcripts (do **not** bulk-download them).

3. **Double-Check Textbook Count & Exact Edition:**
   Before downloading anything, verify:
   - Are there **one** or **multiple** textbooks (primary vs. supplementary)?
   - Does the candidate open-access edition match the course's exact module/chapter list
     (watch out for older LibreTexts/Connexions editions that drop or renumber chapters)?

## Step 3 — Acquire & Split Local Primary Sources (`sources/`)

Create `sources/chapters/`, `quizzes/`, and `Vault/` in the workspace root (and optionally
pre-register/open `<workspace>/Vault` in Obsidian via `../../scripts/open_obsidian.py` relative to
`SKILL.md`, default `$HOME/.gemini/config/plugins/course-prep/scripts/open_obsidian.py`):
```bash
python3 "<plugin_root>/scripts/open_obsidian.py" --vault "<workspace>/Vault"
```

- **If open-access textbook(s) exist** (OpenStax, Internet Archive `metadata/<id>`, Rice/Caltech
  repositories, LibreTexts, MIT OCW):
  1. Download the verified PDF(s) into `sources/`.
  2. Split each PDF by its bookmarks/outline into clean per-chapter markdown files using
     [split_pdf_chapters.py](./scripts/split_pdf_chapters.py):
     ```bash
     python3 "<skill_dir>/scripts/split_pdf_chapters.py" \
       --pdf "sources/<textbook>.pdf" \
       --out-dir "sources/chapters" \
       --prefix "ch"
     ```
  3. Spot-check one extracted chapter file to confirm clean text (not garbled OCR), then
     delegate chapter-to-module mapping and chapter pre-briefs to the `source-indexer` subagent
     (`model: flash`) so heavy Neon tokens are reserved for planning and probing.
- **If the course has no single open textbook** (e.g., relies on instructor lecture notes/slides
  or a paid textbook):
  - Map the nearest open-access equivalent (e.g., OpenStax *University Physics* for Mechanics /
    E&M) as baseline reference in `sources/`, and keep lecture `Files`/transcripts **on-demand**
    only for modules where the learner actually discovers gaps during triage.

## Step 4 — Scaffold Workspace Files

Generate three files in the course directory from the templates in `resources/`:

1. **`COURSE-SYLLABUS.md`** (from [COURSE-SYLLABUS.template.md](./resources/COURSE-SYLLABUS.template.md))
   — Fill in the program context, verified grading policy, textbook links, and full Module →
   Local Source → Graded Quiz URL → Triage / Score / Obsidian Lesson table.
2. **`AGENTS.md`** (from [WORKSPACE-AGENTS.template.md](./resources/WORKSPACE-AGENTS.template.md))
   — Tailor the course title, passing threshold, primary source paths, and probe-first `/teach`
   workflow so every future `agy` session in this directory loads it automatically.
3. **`quizzes/README.md`** — Document the verified Coursera attempt policy, feedback mode, and
   the post-attempt diagnostic loop (`/quiz-diagnose` → `/teach`).

## Step 5 — Blueprint & Hand Off to `/module-init` (30-Minute Module Sprint)

Once setup is verified, summarize what was built and use **`/module-init`** as the one-command launcher for every module:
1. **Run `/module-init`:** Detects the next unfinished module in `COURSE-SYLLABUS.md`, inspects its quiz via `/browser` (without selecting answers or submitting) to build `quizzes/mod-XX-blueprint.md`, creates & links `<workspace>/Vault/Module N.md`, automatically opens `<workspace>/Vault` and `Module N.md` in Obsidian via `scripts/open_obsidian.py`, and launches a focused **~30-minute** `/teach` sprint (5–7 nodes, skipping non-quiz textbook fluff).
2. **Learner Solves the Quiz Independently (~10 min):** Take the graded quiz cleanly from genuine understanding.
3. **Post-Attempt Surgical Patch (Mode C of `/quiz-diagnose`):** If any items are missed, log them in `quizzes/mod-XX-diagnostic.md`, patch only those gaps, and update `COURSE-SYLLABUS.md`.
