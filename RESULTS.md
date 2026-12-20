# `code-red` Multi-Platform Benchmark Results

This document records live runs of the `code-red` three-agent security workflow (**Red Team → Mediator → Blue Team → Verification → Re-Attack**) against two intentionally vulnerable OWASP benchmark applications, plus the repository's built-in synthetic benchmark.

---

## Summary Comparison

| Metric | OWASP NodeGoat (`app/routes/`) | OWASP Juice Shop (`routes/`, v20.5.0) | OWASP VAmPI (Full Repo, Python) | `vulnerable-notes-app` (Synthetic) |
| :--- | :--- | :--- | :--- | :--- |
| **Rounds Used** | 1 / 3 | 2 / 3 | 3 / 3 | 1 |
| **Vulnerabilities Found** | **10** (3 Critical, 5 High, 2 Medium) | **13** (6 Critical, 7 High) | **29** (6 Critical, 5 High, 12 Medium, 6 Low) | **3 / 3** (SQLi, Path Traversal, Weak Hash) |
| **Fixed / Bypassed** | **10 Fixed** / 0 Bypassed | **13 Fixed** / 0 Bypassed | **23 Fixed** *(static)* / 4 Open / 2 Needs Verification | **3 Fixed** / 0 Bypassed |
| **Security Tests Added** | **10** (`routes-security.spec.js`) | **14** (`codeRedRound1.unit.test.ts`, `codeRedRound2.unit.test.ts`) | `tests/test_security.py` + `run_pure_tests.py` (**6/6** pure tests) | **3** (`patched/test_notes_service.py`) |
| **Old Code Verification** | 0 passing, 10 failing (4m — `CR-006` triggered ReDoS) | Round 1 tests (7/7) verified failing on stashed original code | Full Flask suite blocked on Python 3.13 (`SQLAlchemy==2.0.2`)* | 3 / 6 failing (0.046s) |
| **Patched Code Verification** | **10 passing (20ms)**, 0 JSHint warnings | `test:server`: **447 passed**, 5 skipped, 5 failed* (of 457) | **6 / 6** pure tests (`0.078s`), static/OpenAPI checks PASS* | **6 / 6 passing** (0.686s) |

*\*In OWASP Juice Shop, all 5 `test:server` failures are pre-existing tests (`b2bOrder.unit.test.ts`, `fileServer.unit.test.ts`) that explicitly assert intentional CTF challenge exploits. In OWASP VAmPI, `SQLAlchemy==2.0.2` fails to import on host Python 3.13.1 (`TypingOnly.__init_subclass__`), so `tests/test_security.py` requires Python 3.11 (matching `Dockerfile` & CI) for full runtime verification.*

---

## 1. OWASP NodeGoat (`app/routes/`) — 1 Round

- **Execution Mode:** Single-context sequential execution on branch `code-red/2026-12-15` (Google Docs logging: disabled).
- **Critical (3 / 3 Fixed):**
  - `CR-001` (`contributions.js`): Server-Side JS Injection via `eval()` → replaced with strict `/^\d+$/` integer parsing.
  - `CR-002` (`index.js`, `benefits.js`): Broken Function-Level Access Control on `/benefits` → enforced `isAdmin` middleware and string type checks.
  - `CR-003` (`research.js`): SSRF & Reflected XSS → allowlisted `https://finance.yahoo.com/quote/`, validated symbol (`^[A-Za-z0-9.-]{1,10}$`), handled request errors, and HTML-escaped output.
- **High (5 / 5 Fixed):**
  - `CR-004` (`allocations.js`): IDOR & NoSQLi sink → switched to `req.session.userId` and validated threshold (`/^\d{1,2}$/`).
  - `CR-005` (`index.js`): Open Redirect in `/learn` → restricted redirects to safe relative paths or allowlisted external URLs.
  - `CR-006` (`profile.js`): ReDoS → replaced `/([0-9]+)+\#/` with `/^[0-9]+#$/`.
  - `CR-007` (`session.js`): Session fixation, username enumeration, log injection, weak password policy, and NoSQL operator injection → added `req.session.regenerate()`, unified login error message, CR/LF log sanitization, `typeof === "string"` checks, and strong `PASS_RE`.
  - `CR-008` (`memos.js`): Stored XSS → added string/length validation and HTML entity escaping before storage.
- **Medium (2 / 2 Fixed):**
  - `CR-009` (`error.js`): Verbose error/stack exposure → hid raw `Error` objects outside `NODE_ENV === "development"`.
  - `CR-010` (`profile.js`, `session.js`, `contributions.js`): Missing null/type guards and URL encoding context.
- **Verification Proof:**
  - Baseline (`npm test`): `0` unit tests existed (`No files to check...OK`).
  - Stashed unpatched `app/routes`: `0 passing (4m), 10 failing` (`CR-006` triggered ~4m ReDoS backtracking).
  - Patched `app/routes`: `10 passing (20ms)` and `0` JSHint warnings/errors (`npx jshint app/routes`).
- **Needs Verification:** `npm audit` could not reach `registry.npmjs.org` (`ECONNRESET` in offline sandbox).

---

## 2. OWASP Juice Shop (`routes/`, v20.5.0) — 2 Rounds

- **Execution Mode:** Branch `code-red/2026-12-15`, 2 / 3 rounds used (Google Docs logging: disabled).
- **Critical (6 / 6 Fixed):**
  - `CR-001` (`userProfile.ts`): Removed `eval(code)` SSTI/RCE, replaced raw `_username_` interpolation with Pug-escaped `#{username}`, validated `profileImage` in CSP, and removed `'unsafe-eval'`.
  - `CR-002` (`login.ts`): Replaced string-interpolated SQL with parameterized replacements and string type checks.
  - `CR-003` (`search.ts`): Replaced string-interpolated `LIKE` SQL with parameterized replacements and escaped `LIKE` wildcards.
  - `CR-004` (`fileUpload.ts`): Enforced canonical `path.relative(baseDir, targetPath)` containment in `extractZipBuffer()` (blocking Zip Slip) and disabled XML/YAML parsing in deprecated handlers.
  - `CR-005` (`b2bOrder.ts`): Removed `vm`/`notevil` (`safeEval`) and replaced with strict `JSON.parse()`.
  - `CR-013` (`passkey.ts`): Rejected unverified assertions (`!verification.verified`) with `401` in `loginVerify()`.
- **High (7 / 7 Fixed):**
  - `CR-006` (`dataErasure.ts`): Removed `...req.body` spread into `res.render()`, preventing `req.body.layout` local file read.
  - `CR-007` (`profileImageUrlUpload.ts`): Added `validatePublicImageUrl()` (HTTP/HTTPS only, rejects private/loopback/link-local IPs and DNS resolutions), set `redirect: 'error'`, and removed raw URL fallback.
  - `CR-008` (`fileServer.ts`, `keyServer.ts`, `logfileServer.ts`, `quarantineServer.ts`): Blocked `/`, `\`, `\0`, and `%00` up front and enforced `path.relative` containment.
  - `CR-009` (`trackOrder.ts`, `showProductReviews.ts`, `updateProductReviews.ts`): Removed `$where` interpolation, enforced integer `productId`, required auth + string types + author ownership + `{ multi: false }`.
  - `CR-010` (`passkey.ts`): Enforced `existing.UserId === user.id` in `registerVerify()`.
  - `CR-011` (`changePassword.ts`): Required non-empty `currentPassword` matching `loggedInUser.data.password`.
  - `CR-012` (`deluxe.ts`, `wallet.ts`): Derived `userId` from `security.authenticatedUsers.from(req)`, required `'wallet'` or `'card'` payment mode, and rejected non-positive wallet top-up amounts.
- **Verification Proof:**
  - Baseline `npm run test:server`: `443` total — `438` passed, `0` failed, `5` skipped.
  - Final `npm run test:server`: `457` total — `447` passed, `5` skipped, `5` failed (pre-existing intentional-exploit tests), including `codeRedRound1.unit.test.ts` (7/7 passing; verified `CR-001`–`CR-005` & `CR-010` fail on stashed original code) and `codeRedRound2.unit.test.ts` (7/7 passing).
- **Needs Verification:**
  - `npx eslint routes` failed due to a pre-existing `ERR_REQUIRE_ESM` error in `neostandard` on the Node.js runtime.
  - `npm run rsn` reported 30 `data/static/codefixes/` files out of sync because intentional challenge vulnerabilities in `routes/` were remediated.
  - `npm run test:api`, `npm run test:e2e`, and `npm audit` were not run.

---

## 3. OWASP VAmPI (Full Repo, Python / Flask) — 3 Rounds

- **Execution Mode:** Branch `code-red/2026-12-20`, 3 / 3 rounds used (no commits or pushes, `master` untouched).
- **Critical (6 / 6 Fixed statically):**
  - `CR-001` (`User.get_user`): SQL Injection → ORM parameterized lookup, single DB call.
  - `CR-002` (`config.py`): Hardcoded weak `SECRET_KEY` → env var or 32-byte CSPRNG fallback.
  - `CR-003`: Unauthenticated `/users/v1/_debug` → env-gated + admin JWT; `password` omitted.
  - `CR-004`: Unauthenticated `GET /createdb` → `POST`, auth/admin before env flag.
  - `CR-005`: BOLA arbitrary password reset → owner check + `current_password` + `token_version` bump.
  - `CR-006`: Mass assignment (`admin` flag) → `admin=False` hardcoded + `additionalProperties: false`.
- **High (4 Fixed statically, 1 Open partial):**
  - `CR-007` (Plaintext passwords & default accounts → Werkzeug salted hash, constant-time verify, CSPRNG defaults), `CR-008` (Books BOLA & `IntegrityError` → unconditional owner filter + `409`), `CR-010` (ReDoS & flawed email validation → linear-time `re.fullmatch`, `<=254`), `CR-011` (Broken JWT lifecycle & `x-bearerInfoFunc` → fail-closed `None`, `sub=user.id`, `ver`, `isascii()`, null guards).
  - `CR-009` (Open partial): `debug=False` and `127.0.0.1` fixed; `Dockerfile` still runs `python app.py` instead of Gunicorn.
- **Medium & Low (13 Fixed, 3 Open, 2 Needs Verification):**
  - Fixed (`CR-012`–`CR-014`, `CR-016`–`CR-017`, `CR-020`–`CR-026`, `CR-028`): Bounded LRU rate limiter, pagination caps, 1 MiB body limit, uniform `401` + dummy hash, auth/owner scoping, CRLF-sanitized audit logging, `after_request` security headers, OpenAPI schema alignment, and `secrets.token_hex`.
  - Open (`CR-019`, `CR-027`, `CR-029`) & Needs Verification (`CR-015`, `CR-018`): CI supply-chain hardening, cross-user `book_title` `409` oracle, rate-limiter NAT/lockout tradeoff, container `read_only` runtime test, and offline `pip-audit`.
- **Secrets Flagged for Rotation (`file:line` in original `master` — values omitted):**
  - `config.py:13` (Flask/JWT `SECRET_KEY`), `models/user_model.py:99-101` (default account passwords), `openapi_specs/openapi3.yml:193` (embedded example JWT string).
- **Verification Proof:**
  - Pure-Python security tests (`verify-pure.txt`): **6 / 6 passing** (`0.078s`).
  - Static checks (`verify-2.txt`, `verify-ultra-final.txt`): `py_compile` (12 files), YAML parses, Connexion spec load (12 paths), 14/14 `operationId`s, Draft-7 JSON schemas, and `.code-red/scan.py` (`0` `[SECRET_LITERAL]` hits) all **PASS**.
  - Live `unittest` (`tests/test_security.py`): **Blocked** on host Python `3.13.1` because `SQLAlchemy==2.0.2` fails on import (`TypingOnly.__init_subclass__`); needs Python `3.11` (matching `Dockerfile` & CI).

---

## Honest Limitations

- NodeGoat and Juice Shop runs were scoped to route handlers (`app/routes/` in NodeGoat, `routes/` in Juice Shop) and verified via static review + local unit tests, not full live DAST or E2E browser exploitation.
- The VAmPI run covered the full Python repository statically and passed 6/6 pure-Python unit tests, while `tests/test_security.py` requires Python 3.11 to import `SQLAlchemy==2.0.2`.
- All fixes remain on local `code-red/<date>` branches in each benchmark repository for manual review.
