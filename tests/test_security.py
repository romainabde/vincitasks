from pathlib import Path


def test_search_rejects_sql_injection(client):
    client.post("/tasks", json={"title": "Tâche légitime"})
    resp = client.get("/tasks/search", query_string={"q": "' OR '1'='1"})
    assert resp.status_code == 200
    assert resp.get_json() == []


def test_import_yaml_rejects_python_object(client):
    payload = "!!python/object/apply:os.system []\n"
    resp = client.post(
        "/tasks/import", data=payload, content_type="application/x-yaml"
    )
    assert resp.status_code == 400


def test_dev_server_not_exposed():
    source = Path("wsgi.py").read_text(encoding="utf-8")
    assert "debug=True" not in source
    assert "0.0.0.0" not in source
