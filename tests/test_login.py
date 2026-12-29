import re

import pytest
from playwright.sync_api import Page, expect

from demo_app.app import DEMO_PASSWORD, DEMO_USER
from tests.pages import LoginPage, TodoPage


def test_valid_login_opens_todo_page(page: Page):
    LoginPage(page).open().sign_in(DEMO_USER, DEMO_PASSWORD)
    expect(page).to_have_url(re.compile(r"/todos$"))
    expect(page.get_by_role("heading")).to_have_text("Hello, demo")


@pytest.mark.parametrize(
    "username,password",
    [(DEMO_USER, "wrong"), ("nobody", DEMO_PASSWORD), ("", "")],
    ids=["wrong-password", "unknown-user", "empty"],
)
def test_invalid_login_shows_error(page: Page, username, password):
    login = LoginPage(page).open()
    login.sign_in(username, password)
    expect(login.error).to_have_text("Invalid username or password")
    expect(page).to_have_url(re.compile(r"/\?error="))


def test_todo_page_requires_session(page: Page):
    page.goto("/todos")
    expect(page).to_have_url(re.compile(r"/$"))


def test_logout_ends_session(page: Page):
    LoginPage(page).open().sign_in(DEMO_USER, DEMO_PASSWORD)
    TodoPage(page).logout.click()
    page.goto("/todos")
    expect(page).to_have_url(re.compile(r"/$"))
