from ask import build_registry


def test_prompt_registry_has_the_four_workspace_tools():
    registry = build_registry()
    assert set(registry.tools) == {"list_dir", "read_file", "grep", "write_file"}
    assert "write" in registry.allowed_permissions
