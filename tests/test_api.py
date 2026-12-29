"""API-level tests with Playwright's request context: fast, no browser."""


def test_create_list_and_delete(api):
    created = api.post("/api/todos", data={"title": "api item"})
    assert created.status == 201
    todo = created.json()
    assert todo == {"id": 1, "title": "api item", "done": False}

    assert api.get("/api/todos").json() == [todo]

    assert api.delete(f"/api/todos/{todo['id']}").status == 204
    assert api.get("/api/todos").json() == []


def test_patch_marks_done(api):
    todo = api.post("/api/todos", data={"title": "x"}).json()
    r = api.patch(f"/api/todos/{todo['id']}", data={"done": True})
    assert r.ok and r.json()["done"] is True


def test_validation_errors(api):
    assert api.post("/api/todos", data={"title": ""}).status == 422
    assert api.post("/api/todos", data={"title": "x" * 81}).status == 422
    assert api.post("/api/todos", data={}).status == 422


def test_unknown_ids_return_404(api):
    assert api.delete("/api/todos/999").status == 404
    assert api.patch("/api/todos/999", data={"done": True}).status == 404
