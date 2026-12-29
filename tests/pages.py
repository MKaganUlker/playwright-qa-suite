"""Page objects: tests talk to these, never to raw selectors."""

from playwright.sync_api import Locator, Page, expect


class LoginPage:
    def __init__(self, page: Page):
        self.page = page
        self.username = page.get_by_test_id("username")
        self.password = page.get_by_test_id("password")
        self.submit = page.get_by_test_id("login")
        self.error = page.get_by_test_id("error")

    def open(self) -> "LoginPage":
        self.page.goto("/")
        return self

    def sign_in(self, username: str, password: str) -> None:
        self.username.fill(username)
        self.password.fill(password)
        self.submit.click()


class TodoPage:
    def __init__(self, page: Page):
        self.page = page
        self.new_todo = page.get_by_test_id("new-todo")
        self.items = page.get_by_test_id("todo-item")
        self.counter = page.get_by_test_id("counter")
        self.error = page.get_by_test_id("todo-error")
        self.logout = page.get_by_test_id("logout")

    def add(self, title: str) -> None:
        """Submits a title and waits for the server's answer, so the next step starts from a known state."""
        self.new_todo.fill(title)
        with self.page.expect_response(lambda r: r.url.endswith("/api/todos") and r.request.method == "POST"):
            self.page.get_by_test_id("add").click()

    def item(self, title: str) -> Locator:
        return self.items.filter(has_text=title)

    def toggle(self, title: str) -> None:
        self.item(title).get_by_test_id("toggle").check()

    def delete(self, title: str) -> None:
        self.item(title).get_by_test_id("delete").click()

    def expect_titles(self, *titles: str) -> None:
        expect(self.page.get_by_test_id("todo-title")).to_have_text(list(titles))
