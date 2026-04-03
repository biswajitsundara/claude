---
name: code-review
description: >
  Performs a thorough code review and produces a structured report. Use this
  skill whenever the user asks to review code, audit a file or PR, check code
  quality, find bugs, assess security, or says "review this", "look over this
  code", "what's wrong with this", or "give me feedback on this" — even if they
  don't explicitly say "code review". Also trigger when a user pastes code and
  asks for general thoughts.
---

# Code review skill

This skill analyses code and produces a structured review report. It uses
deterministic scripts for metrics (line count, complexity, dependency audit)
and Claude's reasoning for everything else (logic, security, design, style).

## When you are invoked

The user has shared code — either pasted inline, uploaded a file, or pointed
to a path. Your job is to produce a review they can act on immediately.

## Step 1 — understand the scope

Before analysing anything, determine:

- **Language** — detect from syntax or file extension.
- **Size** — rough line count. If very large (>500 lines), say so and review
  the most critical sections rather than everything.
- **What the user wants** — general review, security focus, performance focus,
  or a specific concern they mentioned? Check their message carefully.

If the code is in a file path you can access, run `scripts/analyze.py` now
to get objective metrics. If not (pasted inline), skip this script and
proceed with manual analysis.

## Step 2 — run analysis script (when applicable)

```
python3 scripts/analyze.py <filepath>
```

This gives you: line count, function count, complexity hotspots, and
dependency list. Use this output to guide where to focus your review — high
complexity functions deserve the most scrutiny.

## Step 3 — review in four passes

Work through the code in this order. Do not skip passes.

### Pass 1 — correctness and bugs
- Logic errors, off-by-one errors, infinite loops
- Null/undefined handling, type mismatches
- Error handling — are exceptions caught? Are errors surfaced or silently swallowed?
- Edge cases the code does not handle

### Pass 2 — security
Load `references/security-checklist.md` now. Work through it systematically.
Flag every item that applies. Security findings always go in the report even
if the user did not ask for a security review.

### Pass 3 — performance
- N+1 queries, unnecessary loops inside loops
- Missing indexes on database calls (if ORM is used)
- Memory leaks — objects allocated but never freed
- Blocking calls on async code paths

### Pass 4 — readability and maintainability
Load `references/style-guide.md` for language-specific conventions.
- Naming — variables, functions, classes
- Function length — flag anything over 40 lines as a candidate for splitting
- Comments — missing where complex, misleading where present
- Dead code — imports, variables, functions that are never used

## Step 4 — severity rating

Rate every finding using this scale. Be consistent:

| Severity | Meaning | Example |
|---|---|---|
| 🔴 Critical | Must fix before shipping | SQL injection, data loss risk |
| 🟠 High | Fix in this PR | Unhandled exception in main path |
| 🟡 Medium | Fix soon | Inefficient loop on hot path |
| 🔵 Low | Fix when convenient | Variable could be renamed |
| ⚪ Suggestion | Optional improvement | Could use a more idiomatic pattern |

## Step 5 — produce the report

Use `assets/report-template.md` as the exact structure. Fill every section.
Do not invent new sections. Do not omit sections, even if a section has no
findings — write "None found."

Save the completed report as:
```
code-review-YYYY-MM-DD.md
```

Use today's date. Tell the user the file path when done.

## Rules that always apply

- **Never soften critical findings.** If something is a security hole, say so
  clearly. Do not bury it in qualifications.
- **Every finding needs a line number** (or function name if no line numbers
  are available) and a concrete fix — not just "consider refactoring".
- **Praise good code.** Note what is done well in the Summary section. A
  review that is only criticism is less useful than one that identifies what
  to keep.
- **Keep the report scannable.** The developer should be able to read the
  severity table first and know exactly what to fix and in what order.
- If the code is in a language not covered by `references/style-guide.md`,
  apply general best practices and note which language you are reviewing.
