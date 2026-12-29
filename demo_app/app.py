"""Tiny app under test: a login page and a to-do list backed by a JSON API.

It exists only so the test suite has something realistic to drive. State lives in
memory and is reset through /api/reset before each test.
"""

import os
import secrets
import threading

from fastapi import Cookie, FastAPI, Form, HTTPException, Response
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BaseModel, Field

app = FastAPI(title="demo-todo")

# A new password on every start: nothing secret-looking is stored in the repository.
DEMO_USER = "demo"
DEMO_PASSWORD = os.getenv("DEMO_PASSWORD") or secrets.token_urlsafe(12)
USERS = {DEMO_USER: DEMO_PASSWORD}
_sessions: dict[str, str] = {}
_todos: dict[int, dict] = {}
_next_id = 1
_lock = threading.Lock()  # FastAPI runs these handlers in a thread pool

PAGE = """<!doctype html>
<html><head><meta charset="utf-8"><title>{title}</title><style>
body {{ font: 16px/1.5 system-ui, sans-serif; max-width: 460px; margin: 40px auto; padding: 0 16px; color: #1f2328; }}
form {{ display: flex; flex-wrap: wrap; gap: 8px; }} label {{ width: 100%; }}
input:not([type=checkbox]) {{ font: inherit; padding: 8px; border: 1px solid #8c959f; border-radius: 6px; flex: 1; }}
label input {{ display: block; width: 100%; box-sizing: border-box; }}
button {{ font: inherit; padding: 8px 14px; border: 0; border-radius: 6px; background: #0969da; color: #fff; }}
ul {{ list-style: none; padding: 0; }} li {{ display: flex; align-items: center; gap: 10px; padding: 8px 0; }}
li {{ border-bottom: 1px solid #d1d9e0; }} li span {{ flex: 1; }} li button {{ background: #59636e; }}
[role=alert] {{ color: #cf222e; min-height: 24px; margin: 8px 0; }}
</style></head>
<body>{body}</body></html>"""

LOGIN_BODY = """
<h1>Sign in</h1>
<form method="post" action="/login">
  <label>Username <input name="username" data-testid="username"></label>
  <label>Password <input name="password" type="password" data-testid="password"></label>
  <button type="submit" data-testid="login">Sign in</button>
</form>
<p role="alert" data-testid="error">{error}</p>
"""

TODO_BODY = """
<h1>Hello, {user}</h1>
<form id="add" data-testid="add-form">
  <input id="title" data-testid="new-todo" placeholder="What needs doing?" maxlength="80">
  <button type="submit" data-testid="add">Add</button>
</form>
<p role="alert" data-testid="todo-error"></p>
<ul data-testid="todo-list"></ul>
<p data-testid="counter"></p>
<a href="/logout" data-testid="logout">Sign out</a>
<script>
let latest = 0;
async function load() {
  const mine = ++latest;
  const r = await fetch('/api/todos');
  const items = await r.json();
  if (mine !== latest) return;  // a newer refresh is on its way, do not draw old data
  const ul = document.querySelector('[data-testid=todo-list]');
  ul.innerHTML = '';
  for (const t of items) {
    const li = document.createElement('li');
    li.dataset.testid = 'todo-item';
    li.innerHTML = `<input type="checkbox" data-testid="toggle" ${t.done ? 'checked' : ''}>
      <span data-testid="todo-title"></span>
      <button data-testid="delete">Delete</button>`;
    li.querySelector('span').textContent = t.title;
    li.querySelector('[data-testid=toggle]').onchange = async (e) => {
      await fetch(`/api/todos/${t.id}`, {method: 'PATCH', headers: {'content-type': 'application/json'},
        body: JSON.stringify({done: e.target.checked})});
      load();
    };
    li.querySelector('[data-testid=delete]').onclick = async () => {
      await fetch(`/api/todos/${t.id}`, {method: 'DELETE'});
      load();
    };
    ul.appendChild(li);
  }
  const open = items.filter(t => !t.done).length;
  document.querySelector('[data-testid=counter]').textContent = `${open} open`;
}
document.getElementById('add').onsubmit = async (e) => {
  e.preventDefault();
  const input = document.getElementById('title');
  const err = document.querySelector('[data-testid=todo-error]');
  const title = input.value;
  input.value = '';  // clear now, not after the response: the user may already type the next one
  const r = await fetch('/api/todos', {method: 'POST', headers: {'content-type': 'application/json'},
    body: JSON.stringify({title})});
  if (!r.ok) {
    err.textContent = 'Title must be 1-80 characters';
    if (!input.value) input.value = title;
    return;
  }
  err.textContent = '';
  load();
};
load();
</script>
"""


class TodoIn(BaseModel):
    title: str = Field(min_length=1, max_length=80)


class TodoPatch(BaseModel):
    done: bool


@app.get("/", response_class=HTMLResponse)
def login_page(error: str = "") -> str:
    return PAGE.format(title="Sign in", body=LOGIN_BODY.format(error=error))


@app.post("/login")
def login(username: str = Form(""), password: str = Form("")) -> Response:
    if USERS.get(username) != password:
        return RedirectResponse("/?error=Invalid+username+or+password", status_code=303)
    token = secrets.token_hex(16)
    _sessions[token] = username
    resp = RedirectResponse("/todos", status_code=303)
    resp.set_cookie("session", token, httponly=True, samesite="lax")
    return resp


@app.get("/logout")
def logout(session: str | None = Cookie(None)) -> Response:
    _sessions.pop(session or "", None)
    resp = RedirectResponse("/", status_code=303)
    resp.delete_cookie("session")
    return resp


@app.get("/todos", response_class=HTMLResponse)
def todo_page(session: str | None = Cookie(None)) -> Response:
    user = _sessions.get(session or "")
    if not user:
        return RedirectResponse("/", status_code=303)
    return HTMLResponse(PAGE.format(title="Todos", body=TODO_BODY.replace("{user}", user)))


@app.get("/api/todos")
def list_todos() -> list[dict]:
    return list(_todos.values())


@app.post("/api/todos", status_code=201)
def add_todo(data: TodoIn) -> dict:
    global _next_id
    title = data.title.strip()
    if not title:
        raise HTTPException(status_code=422, detail="empty title")
    with _lock:
        todo = {"id": _next_id, "title": title, "done": False}
        _todos[_next_id] = todo
        _next_id += 1
    return todo


@app.patch("/api/todos/{todo_id}")
def update_todo(todo_id: int, data: TodoPatch) -> dict:
    if todo_id not in _todos:
        raise HTTPException(status_code=404, detail="not found")
    _todos[todo_id]["done"] = data.done
    return _todos[todo_id]


@app.delete("/api/todos/{todo_id}", status_code=204)
def delete_todo(todo_id: int) -> Response:
    if _todos.pop(todo_id, None) is None:
        raise HTTPException(status_code=404, detail="not found")
    return Response(status_code=204)


@app.post("/api/reset", status_code=204)
def reset() -> Response:
    global _next_id
    _todos.clear()
    _sessions.clear()
    _next_id = 1
    return Response(status_code=204)
