from app.memory.session import SessionStore


def test_session_store_create_get():
    store = SessionStore(ttl_seconds=60)
    s = store.create("abc")
    assert store.get("abc") is s


def test_session_store_delete():
    store = SessionStore(ttl_seconds=60)
    store.create("xyz")
    store.delete("xyz")
    assert store.get("xyz") is None


def test_session_store_ttl_expiry():
    import time
    store = SessionStore(ttl_seconds=0)
    store.create("ttl")
    time.sleep(0.01)
    assert store.get("ttl") is None
