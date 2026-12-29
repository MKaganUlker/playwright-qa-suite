# playwright-qa-suite

End-to-end and API test automation with **Playwright** and **pytest**, against a small
to-do web app that ships in this repository so the suite runs anywhere.

## What it covers

| Layer | File | Examples |
|---|---|---|
| UI, login | `tests/test_login.py` | valid login, parametrized invalid logins, protected page redirect, logout |
| UI, to-do flow | `tests/test_todos.py` | add/complete/delete, counter, reload persistence, blank-title validation, HTML injection rendered as text |
| API | `tests/test_api.py` | CRUD through Playwright's request context, validation (422), unknown ids (404) |

## Design

- **Page objects** (`tests/pages.py`): tests use `LoginPage` / `TodoPage`, never raw selectors.
- **Stable selectors**: `data-testid` attributes via `get_by_test_id`, no CSS chains.
- **Web-first assertions**: `expect(...)` auto-waits, so there are no sleeps.
- **Isolated tests**: an autouse fixture resets app state through the API before each test.
- **The app is started by the suite** on a free port (`tests/conftest.py`), no manual setup.
- **Failure evidence**: traces and screenshots are kept for failing tests (`pytest.ini`)
  and uploaded as CI artifacts.

## Run

```bash
pip install -r requirements.txt
playwright install chromium
pytest -q                 # headless
pytest -q --headed        # watch it
```

CI runs the suite on every push (GitHub Actions, free).

## Not covered yet

Mobile (Appium) and cross-browser runs (Firefox/WebKit) are not part of this suite.

## How it was built

Written with AI coding agents (Claude Code).
