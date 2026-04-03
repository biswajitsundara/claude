# Style guide

Loaded during Pass 4. Apply the section that matches the language being
reviewed. If the language is not listed, apply the General section.

---

## General (all languages)

**Naming**
- Variables and functions: describe what they *are* or *do*, not how they work
- Booleans: prefix with `is`, `has`, `can`, `should` — e.g. `isActive`, `hasPermission`
- Avoid abbreviations unless they are universally understood (`id`, `url`, `http`)
- Single-letter names are only acceptable as loop counters (`i`, `j`) or
  lambda parameters in trivial expressions

**Function design**
- One function, one responsibility. If you need "and" to describe what it
  does, it should be two functions.
- Flag functions over 40 lines as candidates for splitting
- Parameters: more than 4 parameters is a smell — consider a config object

**Comments**
- Comment *why*, not *what*. `// increment i` is noise. `// skip the first
  row because it's always a header` is useful.
- TODO comments must include a ticket reference or owner. Bare `// TODO` is
  not actionable.
- Outdated comments that contradict the code are worse than no comments.

**Dead code**
- Flag unused imports, unreachable branches, commented-out code blocks
- Exception: commented-out code with a clear explanation ("disabled until
  feature X is complete — see ticket Y") is acceptable

---

## Python

Follow PEP 8 with these specifics:

**Naming**
- `snake_case` for variables, functions, modules
- `PascalCase` for classes
- `UPPER_SNAKE_CASE` for module-level constants
- Private attributes: single leading underscore `_name`

**Patterns to flag**
- Mutable default arguments: `def fn(data=[])` — always a bug
- Bare `except:` — must catch a specific exception type
- `except Exception as e: pass` — silently swallows errors
- String formatting with `%` or `.format()` — prefer f-strings (Python 3.6+)
- `type(x) == int` — use `isinstance(x, int)` instead
- `global` keyword — flag for review; usually indicates a design problem

**Idioms to encourage**
- Context managers (`with`) for file and connection handling
- List/dict/set comprehensions over `map`/`filter` for simple cases
- `pathlib.Path` over `os.path` for file system operations
- `dataclasses` or `TypedDict` for structured data instead of raw dicts
- Type hints on all public function signatures

---

## JavaScript / TypeScript

Follow Airbnb style with these specifics:

**Naming**
- `camelCase` for variables and functions
- `PascalCase` for classes and React components
- `UPPER_SNAKE_CASE` for true constants
- Event handlers: prefix with `handle` — `handleClick`, `handleSubmit`

**Patterns to flag**
- `var` — use `const` by default, `let` only when reassignment is needed
- `==` instead of `===` — always use strict equality
- `any` type in TypeScript — flag every use; it defeats the type system
- `console.log` left in production code
- `.then().catch()` mixed with `async/await` in the same function
- Mutating function arguments — always treat params as immutable
- `!important` in CSS — flag for review

**Async patterns**
- Prefer `async/await` over raw Promise chains for readability
- Unhandled promise rejections — every `async` function call must be awaited
  or have a `.catch()` attached
- Parallel requests: use `Promise.all()` rather than sequential awaits when
  requests are independent

**TypeScript specifics**
- `as unknown as T` double cast — almost always a bug or lazy workaround
- Non-null assertion `!` — flag every use; add a null check instead
- Enums: prefer `const` enums or string union types over numeric enums

---

## Go

Follow Effective Go and the Google Go Style Guide:

**Naming**
- Exported names: `PascalCase`. Unexported: `camelCase`.
- Acronyms: `HTTPClient`, `URLParser`, not `HttpClient`, `UrlParser`
- Interface names: single-method interfaces are named by the method + `-er`
  (`io.Reader`, `fmt.Stringer`)
- Error variables: prefix with `Err` (`ErrNotFound`, `ErrTimeout`)

**Patterns to flag**
- `panic` in library code — panic is for unrecoverable programmer errors only
- Ignoring errors: `result, _ := fn()` — every error must be handled
- Goroutine leak — goroutines started but no mechanism to stop them
- Passing large structs by value — use pointers for structs over ~64 bytes
- `init()` functions — flag for review; they make startup order unpredictable

**Idioms to encourage**
- Error wrapping: `fmt.Errorf("context: %w", err)` for stack traces
- `defer` for cleanup — file closes, mutex unlocks
- Table-driven tests — `[]struct{ input, want }` pattern
- `context.Context` as the first parameter of functions that do I/O
