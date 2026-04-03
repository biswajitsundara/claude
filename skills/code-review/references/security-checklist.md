# Security checklist

This file is loaded during Pass 2 of every code review. Work through each
category that applies to the language and context of the code being reviewed.

---

## Injection attacks

- [ ] **SQL injection** — are all database inputs parameterised? Flag any
  f-string, string concatenation, or `.format()` used to build a SQL query.
- [ ] **Command injection** — does the code call `subprocess`, `exec`, `eval`,
  `os.system`, or shell=True with any user-supplied input?
- [ ] **XSS** — is user input rendered into HTML without escaping? Check
  template rendering and any use of `innerHTML`, `dangerouslySetInnerHTML`.
- [ ] **Path traversal** — does the code open files using user-supplied paths?
  Is `..` sanitised?

## Authentication and authorisation

- [ ] **Hardcoded secrets** — API keys, passwords, tokens in source code or
  committed config files. Flag any string that looks like a secret.
- [ ] **Missing auth checks** — are routes or functions that should be
  protected actually checking authentication before proceeding?
- [ ] **Privilege escalation** — can a low-privilege user trigger a code path
  meant for admins?
- [ ] **Insecure direct object reference (IDOR)** — does the code fetch a
  record by ID from user input without verifying the requesting user owns it?

## Cryptography

- [ ] **Weak hashing** — MD5 or SHA-1 used for passwords. Must be bcrypt,
  argon2, or scrypt.
- [ ] **Hardcoded IV or salt** — any cryptographic salt or IV that is constant
  rather than randomly generated per operation.
- [ ] **Insecure random** — `Math.random()`, `random.random()`, or similar
  used for security-sensitive values (tokens, session IDs). Must use
  `secrets` (Python), `crypto.randomBytes` (Node), etc.

## Data handling

- [ ] **Sensitive data in logs** — passwords, tokens, PII written to logs or
  error messages.
- [ ] **Unvalidated input** — is external data (HTTP params, file contents,
  env vars) validated for type, length, and format before use?
- [ ] **Insecure deserialisation** — `pickle.loads`, `yaml.load` (unsafe),
  `eval(json)` on untrusted data.

## Dependencies

- [ ] **Pinned versions** — are dependency versions pinned? Unpinned
  dependencies can silently upgrade to malicious versions.
- [ ] **Known CVEs** — if `scripts/analyze.py` flagged any dependencies,
  check whether they appear in a known vulnerability database.

## Error handling

- [ ] **Stack traces to users** — are full stack traces returned in API
  responses? These leak internal structure.
- [ ] **Silent failure** — are errors caught and discarded with bare `except:`
  or empty catch blocks? This hides security events.

---

## How to report security findings

All security findings are 🔴 Critical or 🟠 High by default.
Downgrade to 🟡 Medium only if the vulnerable code path cannot be reached
from untrusted input (and explain why in your finding).

Format each finding as:

```
🔴 Critical — SQL injection risk
Location: Line 42, function `get_user()`
Issue: User input `username` is interpolated directly into the SQL string.
Fix: Use a parameterised query:
  cursor.execute("SELECT * FROM users WHERE username = %s", (username,))
```
