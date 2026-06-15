import tomllib
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional


CONFIG_FILENAMES = ["bookstack_config.toml", "bookstack_config.yaml", "bookstack_config.yml"]


@dataclass
class BookStackConfig:
    base_url: str
    token_id: str
    token_secret: str


@dataclass
class SyncConfig:
    mode: str = "incremental"
    output_dir: str = "./output"
    chunk_size: int = 512
    chunk_overlap: int = 64
    state_file: str = "./sync_state.json"


@dataclass
class Config:
    bookstack: BookStackConfig = field(default_factory=lambda: BookStackConfig("", "", ""))
    sync: SyncConfig = field(default_factory=SyncConfig)


def _find_config_file(path: Optional[Path]) -> Optional[Path]:
    if path is not None:
        return path if path.exists() else None
    for name in CONFIG_FILENAMES:
        p = Path(name)
        if p.exists():
            return p
    return None


def _load_toml(path: Path) -> Config:
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    bs = raw.get("bookstack", {})
    sc = raw.get("sync", {})

    return Config(
        bookstack=BookStackConfig(
            base_url=bs.get("base_url", "").rstrip("/"),
            token_id=bs.get("token_id", ""),
            token_secret=bs.get("token_secret", ""),
        ),
        sync=SyncConfig(
            mode=sc.get("mode", "incremental"),
            output_dir=sc.get("output_dir", "./output"),
            chunk_size=sc.get("chunk_size", 512),
            chunk_overlap=sc.get("chunk_overlap", 64),
            state_file=sc.get("state_file", "./sync_state.json"),
        ),
    )


def _load_yaml(path: Path) -> Config:
    try:
        import yaml
    except ImportError:
        raise ImportError("PyYAML is required for YAML config files. Install with: pip install pyyaml")
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    bs = raw.get("bookstack", {})
    sc = raw.get("sync", {})

    return Config(
        bookstack=BookStackConfig(
            base_url=bs.get("base_url", "").rstrip("/"),
            token_id=bs.get("token_id", ""),
            token_secret=bs.get("token_secret", ""),
        ),
        sync=SyncConfig(
            mode=sc.get("mode", "incremental"),
            output_dir=sc.get("output_dir", "./output"),
            chunk_size=sc.get("chunk_size", 512),
            chunk_overlap=sc.get("chunk_overlap", 64),
            state_file=sc.get("state_file", "./sync_state.json"),
        ),
    )


def load_config(path: Optional[str] = None) -> Config:
    config_path = _find_config_file(Path(path) if path else None)
    if config_path is None:
        raise FileNotFoundError(
            f"Config file not found. Tried: {path or ', '.join(CONFIG_FILENAMES)}"
        )

    suffix = config_path.suffix.lower()
    if suffix == ".toml":
        return _load_toml(config_path)
    elif suffix in (".yaml", ".yml"):
        return _load_yaml(config_path)
    else:
        raise ValueError(f"Unsupported config file format: {suffix}")
