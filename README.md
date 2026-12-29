# playwright-qa-suite

[![e2e](https://github.com/MKaganUlker/playwright-qa-suite/actions/workflows/ci.yml/badge.svg)](https://github.com/MKaganUlker/playwright-qa-suite/actions/workflows/ci.yml)

End-to-end and API test automation with **Playwright** and **pytest**, against a small
to-do web app that ships in this repository so the suite runs anywhere.

<img src="docs/demo.gif" width="560" alt="The demo app driven by the suite's page objects: a failed login, a login, adding, completing and deleting to-dos, and a rejected blank title">

*The app under test, driven by the same page objects the tests use.*

## What it covers

| Layer | File | Examples |
|---|---|---|
| UI, login | `tests/test_login.py` | valid login, parametrized invalid logins, protected page redirect, logout |
| UI, to-do flow | `tests/test_todos.py` | add/complete/delete, counter, reload persistence, blank-title validation, HTML injection rendered as text, typing during a slow save |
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
pytest -q --browser firefox --browser webkit   # after: playwright install firefox webkit
```

CI runs the suite on every push in Chromium, Firefox and WebKit (GitHub Actions, free).

## A bug this suite found

The first CI run failed although the suite passed locally: on a slower machine a to-do went
missing. The app cleared the input when the server answered, wiping whatever the user had typed
in the meantime. The app was fixed, and `test_text_typed_while_saving_is_kept` holds the
response back to reproduce the timing on every run.

## Not covered yet

Native mobile apps (Appium) are not part of this suite.

## How it was built

Written with AI coding agents (Claude Code).
