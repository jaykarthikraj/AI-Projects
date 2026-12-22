from tools.grep_tool import GREP
from tools.list_dir_tool import LIST_DIR
from tools.read_file_tool import READ_FILE
from tools.workspace import set_workspace
from tools.registry import Registry, ToolSpec
from tools.write_file_tool import WRITE_FILE


def test_unknown_tool_returns_failure_not_exception():
    reg = Registry()
    reg.register(READ_FILE)
    r = reg.call("delete_everything", {})
    assert r.ok is False
    assert r.error.code == "not_found"
    assert r.error.retryable is False
    assert "read_file" in r.error.remediation or "available" in r.error.message


def test_write_tool_is_denied_in_read_only_mode():
    ran = {"write": False}

    def write_fn(args):
        ran["write"] = True
        return "wrote"

    reg = Registry()
    reg.register(ToolSpec("write_file", "write", "write", write_fn))
    result = reg.call("write_file", {"path": "notes.txt", "content": "no"})
    assert result.ok is False
    assert result.error.code == "permission_denied"
    assert ran["write"] is False


def test_read_outside_workspace_is_permission_denied(tmp_path):
    set_workspace(tmp_path)
    (tmp_path / "notes.txt").write_text("inside", encoding="utf-8")
    outside = tmp_path.parent / "outside-round-b.txt"
    outside.write_text("outside", encoding="utf-8")
    reg = Registry()
    reg.register(READ_FILE)

    inside = reg.call("read_file", {"path": "notes.txt"})
    denied = reg.call("read_file", {"path": str(outside)})

    assert inside.ok is True
    assert inside.value == "inside"
    assert denied.ok is False
    assert denied.error.code == "permission_denied"
    assert denied.error.remediation == "use a path inside the workspace"


def test_list_and_write_stay_inside_the_workspace(tmp_path):
    set_workspace(tmp_path)
    (tmp_path / "notes.txt").write_text("inside", encoding="utf-8")
    outside = tmp_path.parent / "outside-write.txt"
    reg = Registry(allowed_permissions={"read", "write"})
    reg.register(LIST_DIR)
    reg.register(WRITE_FILE)

    listed = reg.call("list_dir", {"path": "."})
    wrote = reg.call("write_file", {"path": "answer.txt", "content": "summary"})
    denied = reg.call("write_file", {"path": str(outside), "content": "no"})

    assert listed.ok is True
    assert "notes.txt" in listed.value
    assert wrote.ok is True
    assert (tmp_path / "answer.txt").read_text(encoding="utf-8") == "summary"
    assert denied.ok is False
    assert denied.error.code == "permission_denied"
    assert not outside.exists()


def test_grep_finds_a_line_and_refuses_an_outside_path(tmp_path):
    set_workspace(tmp_path)
    (tmp_path / "notes.txt").write_text(
        "Linear algebra: vectors, matrices, eigenvalues.\n", encoding="utf-8"
    )
    (tmp_path / "other.txt").write_text("no match here\n", encoding="utf-8")
    outside = tmp_path.parent / "outside-grep"
    outside.mkdir(exist_ok=True)
    (outside / "secret.txt").write_text("eigenvalues outside\n", encoding="utf-8")

    reg = Registry()
    reg.register(GREP)
    found = reg.call("grep", {"pattern": "eigenvalues"})
    missed = reg.call("grep", {"pattern": "photosynthesis"})
    denied = reg.call("grep", {"pattern": "eigenvalues", "path": str(outside)})

    assert found.ok is True
    assert "notes.txt" in found.value
    assert "eigenvalues" in found.value
    assert missed.ok is True
    assert '"matches": []' in missed.value
    assert denied.ok is False
    assert denied.error.code == "permission_denied"

