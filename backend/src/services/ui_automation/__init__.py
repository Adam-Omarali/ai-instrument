"""UI automation for loading plugin presets via screenshot + OCR.

Plugins are registered via JSON config files in configs/.
Custom Python overrides can be registered in plugins/.
"""

import json
from pathlib import Path

from .base_plugin_ui import PluginUIAutomator
from .handlers.search import SearchPluginUI
from .handlers.category_browse import CategoryBrowsePluginUI

_HANDLER_TYPES: dict[str, type[PluginUIAutomator]] = {
    "search": SearchPluginUI,
    "category_browse": CategoryBrowsePluginUI,
}

# Registry maps plugin_name -> config dict or custom class
_PLUGIN_REGISTRY: dict[str, dict | type[PluginUIAutomator]] = {}


def _discover_configs():
    """Scan configs/ for JSON plugin definitions."""
    configs_dir = Path(__file__).parent / "configs"
    if not configs_dir.exists():
        return
    for config_path in sorted(configs_dir.glob("*.json")):
        with open(config_path) as f:
            config = json.load(f)
        _PLUGIN_REGISTRY[config["plugin_name"]] = config


_discover_configs()


def get_plugin_automator(plugin_name: str) -> PluginUIAutomator:
    """Get the UI automator for a plugin by name.

    Looks up by plugin_name (underscore-separated), then falls back
    to substring matching against display_name.
    """
    key = plugin_name.lower().replace(" ", "_")

    # Exact match on plugin_name
    entry = _PLUGIN_REGISTRY.get(key)

    # Substring match
    if entry is None:
        for k, v in _PLUGIN_REGISTRY.items():
            display = v.get("display_name", k) if isinstance(v, dict) else k
            if k in key or key in k or display.lower() in plugin_name.lower():
                entry = v
                break

    if entry is None:
        available = list(_PLUGIN_REGISTRY.keys())
        raise ValueError(
            f"No UI automator for '{plugin_name}'. Available: {available}"
        )

    if isinstance(entry, dict):
        handler_cls = _HANDLER_TYPES[entry["type"]]
        return handler_cls(entry)
    else:
        return entry()
