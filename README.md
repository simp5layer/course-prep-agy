# course-prep

An Antigravity CLI (`agy`) plugin that automates setting up a local, exam-ready active-learning workspace for any Coursera or university STEM course and pairs seamlessly with the [`learn`](https://github.com/simp5layer/learn) plugin.

## Quick Install (Antigravity CLI)

Install both [`learn`](https://github.com/simp5layer/learn) and `course-prep` locally from GitHub:

```bash
git clone https://github.com/simp5layer/learn.git
git clone https://github.com/simp5layer/course-prep-agy.git course-prep
agy plugin install ./learn
agy plugin install ./course-prep
agy plugin list
```

Then run `/learn-setup` once inside `agy` to point `learn` at your default Obsidian vault and verify the self-test.

## What It Automates

1. **`/course-init`** — Given a Coursera (or syllabus) URL in a fresh course directory:
   - Verifies that `learn` and your Obsidian config are ready.
   - Extracts the public syllabus & textbook mentions via `parse_coursera_public.py`.
   - Uses `/browser` (read-only) to verify `Course Info`, exact textbook links, all graded quiz URLs, due dates, passing thresholds, and attempt policies.
   - Verifies textbook count & exact edition before downloading open-access PDFs and splitting chapters into `sources/chapters/` via `split_pdf_chapters.py`.
   - Delegates chapter indexing to `source-indexer` (`model: flash`) and scaffolds `COURSE-SYLLABUS.md`, `AGENTS.md`, `quizzes/README.md`, and `Vault/`.
2. **`/module-init`** — One-command launcher for a **~30-minute** quiz-first module sprint:
   - Detects the next unfinished module in `COURSE-SYLLABUS.md`.
   - Extracts `quizzes/mod-XX-blueprint.md` via `/browser` (strictly read-only — never selects answers or clicks Submit).
   - Creates `<workspace>/Vault/Module <K>.md`, links `learn`'s real-time mirror (`md_log.py link`), and automatically registers & opens `<workspace>/Vault` directly to `Module <K>.md` in Obsidian via `scripts/open_obsidian.py`.
   - Launches `/teach` with a tight 5–7 node dependency map (~15–20 min concept prep + ~10 min independent quiz).
3. **`/quiz-diagnose`** — Strict read-only `/browser` workflow to inspect pre-attempt policies or convert **completed** graded quiz feedback into conceptual diagnostics (`quizzes/mod-XX-diagnostic.md`) for `/teach`.

## Automatic Obsidian Vault & Note Launching (`scripts/open_obsidian.py`)

Each course workspace keeps its own self-contained `<workspace>/Vault/` folder (`Vault/Module 1.md`, `Vault/Module 2.md`, ...). Instead of making you open Obsidian manually, browse to the workspace folder, and create notes by hand, `scripts/open_obsidian.py`:

- Ensures `<workspace>/Vault/.obsidian/` and the target Markdown note exist.
- Looks up the course vault's absolute path in Obsidian's global `obsidian.json` (macOS, Linux, Windows).
- If the vault is brand new, registers it in `obsidian.json` with a unique 16-character hex ID (gracefully restarting Obsidian once only if it is already running so Obsidian loads the new registration cleanly without overwriting it in memory).
- Launches `obsidian://open?vault=<vault_id>&file=<note>` so Obsidian opens directly to that course's vault and exact module note.

Run standalone anytime:

```bash
python3 ~/.gemini/config/plugins/course-prep/scripts/open_obsidian.py \
  --vault "/path/to/course/Vault" \
  --note "/path/to/course/Vault/Module 1.md"
```

## Inline Figures & Diagrams (`scripts/extract_pdf_figure.py`)

When a lesson node or quiz check depends on interpreting a figure, graph, free-body diagram, circuit, or spectrum, `course-prep` bakes the visual directly into `<workspace>/Vault/assets/<slug>.png` and embeds it inline via `![[assets/<slug>.png]]` so it renders right inside Obsidian before you answer:

```bash
# Find the page of a textbook figure
python3 ~/.gemini/config/plugins/course-prep/scripts/extract_pdf_figure.py \
  --pdf "sources/textbook.pdf" \
  --find "Figure 6.7"

# Extract embedded raster figure(s) from that page into Vault/assets/
python3 ~/.gemini/config/plugins/course-prep/scripts/extract_pdf_figure.py \
  --pdf "sources/textbook.pdf" \
  --page 91 \
  --out-dir "Vault/assets" \
  --prefix "cds-fig-6-7"

# Render and crop a vector diagram (requires pdftoppm + Pillow)
python3 ~/.gemini/config/plugins/course-prep/scripts/extract_pdf_figure.py \
  --pdf "sources/textbook.pdf" \
  --page 91 \
  --out-dir "Vault/assets" \
  --prefix "fbd-example" \
  --render --crop 0.1,0.2,0.9,0.6
```

When no local PDF figure exists (e.g., Mechanics FBDs or fresh practice plots), the tutor generates a clean labeled PNG via Python (`matplotlib` / Pillow) into `Vault/assets/` and embeds it the same way.

## Automatic Model Routing (Neon ↔ Hydrogen)

Antigravity CLI supports multi-model routing at three levels, all wired into this plugin:

1. **Native Automatic Switching — `Orchestrator (Neon)` (`gemini-pro-orchestrator-neon`):**
   - Select `/model` → **`Orchestrator (Neon)`** (or launch via `./scripts/agy-course auto`).
   - Antigravity automatically pairs **Gemini 4 Neon** (heavy planning, architecture, tough reasoning) with **Gemini 4 Hydrogen** (fast, cost-efficient execution) within the same session.
2. **Automatic Subagent Tiering (`agents/source-indexer.md`):**
   - Mechanical work (chapter-to-module indexing, syllabus summarization, quiz brief formatting) automatically delegates to `source-indexer` pinned to `model: flash`, keeping Neon's quota strictly for high-value thinking.
3. **Phase-Aware Model Advisor Hook (`hooks.json` + `scripts/model_phase_advisor.py`):**
   - Watches the linked `learn` Obsidian note's YAML `phase:` and displays a one-time inline cue (zero model tokens) at phase boundaries when running a single fixed model.

### Quick Launcher (`scripts/agy-course`)

```bash
./scripts/agy-course auto   # Default: Orchestrator (Neon) — auto Neon + Hydrogen
./scripts/agy-course study  # Gemini 4 Hydrogen (Medium) — cost-efficient Phase 3 tutoring
./scripts/agy-course deep   # Gemini 4 Neon (High) — tough derivations & Phase 0-2
```

## Layout

```text
course-prep/
├── plugin.json
├── hooks.json                      # Phase-aware model advisor hook (zero model tokens)
├── LICENSE
├── README.md
├── agents/
│   └── source-indexer.md           # Fast/flash subagent for mechanical reading & indexing
├── rules/
│   └── AGENTS.md                   # Cross-course guardrails & model-routing rules
├── scripts/
│   ├── open_obsidian.py            # Registers & opens course Vault/ and Module K.md in Obsidian
│   ├── extract_pdf_figure.py       # Finds & extracts/renders PDF textbook figures to Vault/assets/
│   ├── model_phase_advisor.py      # Reads linked `learn` note phase & advises on switches
│   └── agy-course                  # One-command model-tier launcher (auto / study / deep)
└── skills/
    ├── course-init/
    │   ├── SKILL.md
    │   ├── scripts/
    │   │   ├── parse_coursera_public.py
    │   │   └── split_pdf_chapters.py
    │   └── resources/
    │       ├── COURSE-SYLLABUS.template.md
    │       └── WORKSPACE-AGENTS.template.md
    ├── module-init/
    │   └── SKILL.md
    └── quiz-diagnose/
        └── SKILL.md
```

## License

MIT
