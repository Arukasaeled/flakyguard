"""Load ``[tool.flakyguard]`` defaults from ``pyproject.toml``."""

from __future__ import annotations

from pathlib import Path
from typing import Any

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10; tomllib landed in 3.11.
    import tomli as tomllib  # type: ignore[no-redef]

CONFIG_FILENAME = "pyproject.toml"

SUPPORTED_KEYS = frozenset(
    {"min_runs", "min_score", "max_flaky", "fail_on_flaky", "sort"}
)
SORT_CHOICES = frozenset({"score", "name", "fails", "duration"})


class ConfigError(ValueError):
    """Raised when pyproject.toml cannot be used as flakyguard config."""


def _validate(key: str, value: Any) -> Any:
    # bool is a subclass of int, so reject it explicitly for numeric keys.
    if key in {"min_runs", "max_flaky"}:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ConfigError(f"[tool.flakyguard] {key} must be an integer")
        return value
    if key == "min_score":
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ConfigError("[tool.flakyguard] min_score must be a number")
        return float(value)
    if key == "sort":
        if value not in SORT_CHOICES:
            choices = ", ".join(sorted(SORT_CHOICES))
            raise ConfigError(f"[tool.flakyguard] sort must be one of: {choices}")
        return value
    if not isinstance(value, bool):
        raise ConfigError("[tool.flakyguard] fail_on_flaky must be true or false")
    return value


def load_config(path: Path | None = None) -> dict[str, Any]:
    """Return validated ``[tool.flakyguard]`` settings.

    A missing ``pyproject.toml`` (or a missing section) means no config.
    Anything present but malformed raises :class:`ConfigError` with a
    message the CLI can show instead of a traceback.
    """
    config_path = path if path is not None else Path.cwd() / CONFIG_FILENAME
    if not config_path.is_file():
        return {}
    try:
        with config_path.open("rb") as handle:
            data = tomllib.load(handle)
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"invalid TOML in {config_path}: {exc}") from exc
    except OSError as exc:
        raise ConfigError(f"could not read {config_path}: {exc}") from exc

    tool = data.get("tool", {})
    if not isinstance(tool, dict):
        raise ConfigError(f"[tool] in {config_path} must be a table")
    section = tool.get("flakyguard", {})
    if not isinstance(section, dict):
        raise ConfigError(f"[tool.flakyguard] in {config_path} must be a table")

    unknown = sorted(set(section) - SUPPORTED_KEYS)
    if unknown:
        supported = ", ".join(sorted(SUPPORTED_KEYS))
        raise ConfigError(
            f"unknown [tool.flakyguard] key(s): {', '.join(unknown)} "
            f"(supported: {supported})"
        )
    return {key: _validate(key, value) for key, value in section.items()}
