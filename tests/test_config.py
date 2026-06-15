import tempfile
from pathlib import Path
from bookstack_sync.config import load_config


def test_load_toml_config():
    content = """
[bookstack]
base_url = "https://bookstack.example.com"
token_id = "test-token-id"
token_secret = "test-token-secret"

[sync]
mode = "full"
chunk_size = 256
chunk_overlap = 32
    """
    with tempfile.NamedTemporaryFile(mode="w", suffix=".toml", delete=False) as f:
        f.write(content)
        tmp = f.name
    try:
        cfg = load_config(tmp)
        assert cfg.bookstack.base_url == "https://bookstack.example.com"
        assert cfg.bookstack.token_id == "test-token-id"
        assert cfg.bookstack.token_secret == "test-token-secret"
        assert cfg.sync.mode == "full"
        assert cfg.sync.chunk_size == 256
        assert cfg.sync.chunk_overlap == 32
        assert cfg.sync.output_dir == "./output"
    finally:
        Path(tmp).unlink()
