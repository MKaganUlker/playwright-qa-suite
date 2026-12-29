import pytest
from playwright.sync_api import Page, expect

from demo_app.app import DEMO_PASSWORD, DEMO_USER
from tests.pages import LoginPage, TodoPage


@pytest.fixture
def todos(page: Page) -> TodoPage:
    LoginPage(page).open().sign_in(DEMO_USER, DEMO_PASSWORD)
    return TodoPage(page)


def test_add_items_keeps_order_and_count(todos: TodoPage):
    for title in ["write tests", "run CI", "ship"]:
        todos.add(title)
    todos.expect_titles("write tests", "run CI", "ship")
    expect(todos.counter).to_have_text("3 open")


def test_text_typed_while_saving_is_kept(todos: TodoPage, page: Page):
    """Regression: the input used to be cleared when the response arrived, losing the next title."""
    held = []
    page.route(
        "**/api/todos", lambda route: held.append(route) if route.request.method == "POST" else route.continue_()
    )
    todos.new_todo.fill("first")
    with page.expect_request(lambda r: r.method == "POST"):
        page.get_by_test_id("add").click()
    todos.new_todo.fill("second")
    held[0].continue_()
    todos.expect_titles("first")
    expect(todos.new_todo).to_have_value("second")


def test_complete_item_updates_counter(todos: TodoPage):
    todos.add("a")
    todos.add("b")
    todos.toggle("a")
    expect(todos.counter).to_have_text("1 open")
    expect(todos.item("a").get_by_test_id("toggle")).to_be_checked()


def test_delete_item(todos: TodoPage):
    todos.add("keep")
    todos.add("remove")
    todos.delete("remove")
    todos.expect_titles("keep")


def test_items_survive_reload(todos: TodoPage, page: Page):
    todos.add("persisted")
    page.reload()
    todos.expect_titles("persisted")


@pytest.mark.parametrize("title", ["", "   "], ids=["empty", "spaces"])
def test_blank_title_is_rejected(todos: TodoPage, title):
    todos.add(title)
    expect(todos.error).to_have_text("Title must be 1-80 characters")
    expect(todos.items).to_have_count(0)


def test_title_is_rendered_as_text_not_html(todos: TodoPage):
    todos.add("<b>bold</b>")
    expect(todos.item("<b>bold</b>")).to_have_count(1)
    expect(todos.page.locator("[data-testid=todo-list] b")).to_have_count(0)
