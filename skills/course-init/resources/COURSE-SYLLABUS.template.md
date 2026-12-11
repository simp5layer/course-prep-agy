---
course: "{{COURSE_TITLE}}"
provider: "{{PROVIDER}}"
program: "{{PROGRAM_NAME}}"
course_url: "{{COURSE_URL}}"
grading: "{{GRADING_SUMMARY}}"
primary_textbook: "{{PRIMARY_TEXTBOOK}}"
supplementary_textbook: "{{SUPPLEMENTARY_TEXTBOOK}}"
status: ready
---

# {{COURSE_TITLE}} — Course Syllabus & Study Tracker

> [!abstract] Program & Exam Context
> - **Program:** {{PROGRAM_NAME}}
> - **Goal:** Pass all graded assessments ({{PASS_THRESHOLD}}) AND build derivable mastery for the real-life exam.
> - **Grading & Attempt Policy:** {{GRADING_DETAILS}}

---

## Primary & Supplementary References

1. **Primary Textbook / Notes (Local):** `sources/` (split chapters in `sources/chapters/`)
2. **Optional Supplement:** {{SUPPLEMENTARY_TEXTBOOK}}

---

## Module, Source & Quiz Map

| Mod | Module Title | Local Source Files | Graded Assessment (Due) | Triage | Score | Obsidian Lesson |
| :-: | :--- | :--- | :--- | :---: | :---: | :--- |
| 1 | ... | ... | ... | `[ ]` | — | |

---

## Workspace Layout

```text
.
├── AGENTS.md              # Auto-loaded workspace rules for Antigravity CLI
├── COURSE-SYLLABUS.md     # This tracker & module-to-source map
├── sources/
│   └── chapters/          # Extracted per-chapter markdown files
├── quizzes/               # Quiz concept blueprints & post-attempt gap diagnostics
└── Vault/                 # Local Obsidian vault (Module 1.md, Module 2.md, ...)
    └── assets/            # Baked inline figures & diagrams (![[assets/...]])
```
