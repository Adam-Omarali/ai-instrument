"""Generic category-browse preset loader. For plugins without a search bar."""

import time
from typing import Optional

from difflib import SequenceMatcher

from ..base_plugin_ui import PluginUIAutomator
from .. import screen


def _fuzzy_match(target: str, ocr_text: str, threshold: float = 0.8) -> bool:
    """Check if OCR text matches target, tolerating common OCR errors."""
    t = target.lower()
    o = ocr_text.lower()
    if t in o or o in t:
        return True
    return SequenceMatcher(None, t, o).ratio() >= threshold


class CategoryBrowsePluginUI(PluginUIAutomator):
    """Config-driven preset loader for plugins that use category tabs + arrows."""

    def __init__(self, config: dict):
        super().__init__()
        self._config = config
        win = config.get("window", {})
        self._title = win.get("title_substring", config["display_name"])
        self._max_width = win.get("max_width", 1400)
        self._process = win.get("process_name", "Live")

        self._categories = config.get("categories", [])

        nav = config.get("navigation", {})
        self._next_arrow = nav.get("next_arrow", {"x": 0, "y": 0})
        self._prev_arrow = nav.get("prev_arrow", {"x": 0, "y": 0})
        self._wait = nav.get("wait_between_clicks", 0.5)

        region = config.get("preset_name_region", {})
        self._name_region = (
            region.get("x", 0),
            region.get("y", 0),
            region.get("w", 400),
            region.get("h", 30),
        )

        verify = config.get("verification", {})
        self._verify_height = verify.get("region_height", 80)
        self._exclude_labels = {
            l.lower() for l in verify.get("exclude_labels", [])
        }

    def find_plugin_window(self) -> tuple[int, int, int, int]:
        return self._find_plugin_window_generic(
            self._title, self._max_width, self._process
        )

    def _read_preset_name(self) -> Optional[str]:
        """OCR the preset name region (window-relative)."""
        if self._window_bounds is None:
            self.find_plugin_window()
        wx, wy, _, _ = self._window_bounds
        rx, ry, rw, rh = self._name_region
        results = screen.ocr_region_logical(wx + rx, wy + ry, rw, rh)
        for text, _ in results:
            # Strip common OCR noise prefixes
            cleaned = text.strip("- _•}").strip()
            if len(cleaned) > 1:
                return cleaned
        return None

    def _click_next(self):
        """Click the next-preset arrow (window-relative)."""
        wx, wy, _, _ = self._window_bounds
        screen.click(wx + self._next_arrow["x"], wy + self._next_arrow["y"])

    def _click_prev(self):
        """Click the prev-preset arrow (window-relative)."""
        wx, wy, _, _ = self._window_bounds
        screen.click(wx + self._prev_arrow["x"], wy + self._prev_arrow["y"])

    def _search_in_category(self, category: str, target: str) -> bool:
        """Click a category tab, then cycle through presets looking for target."""
        if not self.click_text(category):
            return False
        time.sleep(self._wait)

        first_preset = self._read_preset_name()
        if first_preset and _fuzzy_match(target, first_preset):
            return True

        # Cycle through all presets in this category
        max_cycles = 200  # safety limit
        for _ in range(max_cycles):
            self._click_next()
            time.sleep(self._wait)
            current = self._read_preset_name()
            if current is None:
                continue
            if _fuzzy_match(target, current):
                return True
            # Detect wrap-around: exact match on first preset (strict)
            if first_preset and current.lower() == first_preset.lower():
                break

        return False

    def _search_no_category(self, target: str) -> bool:
        """Cycle through all presets without clicking a category tab."""
        first_preset = self._read_preset_name()
        if first_preset and _fuzzy_match(target, first_preset):
            return True

        max_cycles = 200
        for _ in range(max_cycles):
            self._click_next()
            time.sleep(self._wait)
            current = self._read_preset_name()
            if current is None:
                continue
            if _fuzzy_match(target, current):
                return True
            # Exact match for wrap-around detection
            if first_preset and current.lower() == first_preset.lower():
                break
        return False

    def load_preset(self, preset_name: str) -> bool:
        """Load a preset by category browsing.

        preset_name can be "category:name" (e.g. "pads:abstract departure")
        or just "name" (cycles through all presets).
        """
        self.find_plugin_window()

        # Parse category prefix
        if ":" in preset_name and self._categories:
            category, name = preset_name.split(":", 1)
            categories_to_try = [category.strip()]
            name = name.strip()
        else:
            name = preset_name
            categories_to_try = self._categories

        # No categories configured — just cycle arrows
        if not categories_to_try:
            return self._search_no_category(name)

        for category in categories_to_try:
            if self._search_in_category(category, name):
                return True

        return False

    def get_current_preset_name(self) -> Optional[str]:
        return self._read_preset_name()
