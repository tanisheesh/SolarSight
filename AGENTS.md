# SolarSight — Agent Development Guidelines

Follow these rules on every file you create or modify in **SolarSight**.

---

## 1. File Organization & Architecture

- **File naming:** `snake_case` in Python, `kebab-case` in `web/`, except where Next.js needs a name.
- **File size limit:** under 300 lines. Split into cohesive modules before that.
- **Python layers.** `sources/` talks to the network and returns checked data. `buildings`, `solar`, `shading`, `money`
  and `scoring` compute and never open a connection. `pipeline` joins them. `api/`, `cli` and `exports/` only use the
  result of `pipeline`.
- **Earth Engine is imported only in `sources/earth_engine.py`.**
- **Website:** `components/ui/` holds plain primitives, `components/features/` composes them. Anything used twice
  becomes one.

---

## 2. Research Rules

- **No invented values.** A missing source gives a warning or an error, never a default that looks like data.
- **Every number in the docs comes from `results/`.** After `uv run solarsight study`, update the copies in
  `web/public/demo/` and `web/src/data/`. A test compares them.
- **Protocol first.** Questions, places and rules live in `docs/PROTOCOL.md`. If one changes, add a dated entry
  saying why.
- **Report what does not fit.** Do not drop a place or an area because it looks bad.
- **Wording:** "estimate", never "measured" or "accurate", for the energy of a roof.
- **Units in names:** `annual_kwh`, `roof_area_m2`. Areas and distances are computed in UTM, never in degrees.

---

## 3. Code Style & Strictness

- Python: typed, `mypy --strict` and `ruff` clean, 100-column lines.
- TypeScript: no `any`, `@ts-ignore`, `@ts-expect-error` or `@ts-nocheck`. Use `===` and `async/await`.
- No dead code, commented-out blocks or stray prints.
- Comments explain why, not what.
- Check every value from outside with Pydantic or a parser before using it.

---

## 4. API & Security

- New inputs get a limit. Every route that calls a data source goes through the hourly limit.
- Errors shown to a visitor never contain a key, a project name or the original text of a provider.
- No secret gets a `NEXT_PUBLIC_` name. New variables go into `.env.example` without a value.
- `/api/health` is never cached.
- Never commit `.env`, `service-account-key.json` or anything in `runs/`.

---

## 5. Website Rules (`web/`)

- Use **pnpm**. Pin exact versions. Server components by default.
- Views that load data handle loading, empty, error and populated.
- Colours come from the variables in `web/src/app/globals.css`. No gradients, glows, glass effects or decorative cards.
- Every page needs one `h1`, its own title, a description and a canonical address. A new page also goes into
  `sitemap.ts` and `llms.txt`.
- Works at 375 px and 1280 px, in light and dark mode, with the keyboard, and without accessibility violations.

---

## 6. Testing & Verification

- New logic needs a normal case and edge cases. Bug fixes need a regression test.
- Tests never use the network. Replace `Sources` in Python and the API in Playwright.
- Never delete, skip or weaken a test to get a pass.

```bash
uv run ruff format --check . && uv run ruff check . && uv run mypy && uv run pytest
cd web && pnpm lint && pnpm format:check && pnpm typecheck && pnpm build && pnpm test && pnpm test:e2e
```

---

## 7. Git & Commit Rules

- **Atomic commits:** `<emoji> [#issue] [scope:] <present tense lowercase message>` (see `CONTRIBUTING.md`).
- **PRs:** titles follow the commit format. Include docs, results and tests in the same PR.
- **Safety:** never force-push or run `git reset --hard` on `main`.

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
