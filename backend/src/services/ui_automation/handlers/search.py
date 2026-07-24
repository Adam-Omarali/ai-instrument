"""Generic search-based preset loader. Works for any plugin with a search bar."""

import time
from typing import Optional

import pyautogui

from ..base_plugin_ui import PluginUIAutomator
from .. import screen


class SearchPluginUI(PluginUIAutomator):
    """Config-driven preset loader for plugins with a search bar."""

    def __init__(self, config: dict):
        super().__init__()
        self._config = config
        win = config.get("window", {})
        self._title = win.get("title_substring", config["display_name"])
        self._max_width = win.get("max_width", 1400)
        self._process = win.get("process_name", "Live")

        search = config.get("search", {})
        self._search_text = search.get("search_text", "Search")
        self._fallback_tab = search.get("fallback_tab")
        self._pre_click_tab = search.get("pre_click_tab")
        self._search_click_offset_x = search.get("search_click_offset_x", 0)
        self._search_click_offset_y = search.get("search_click_offset_y", 0)
        self._results_offset_y = search.get("results_offset_y", 50)
        self._wait_after_type = search.get("wait_after_type", 1.0)

        verify = config.get("verification", {})
        self._verify_height = verify.get("region_height", 60)
        self._exclude_labels = {
            l.lower() for l in verify.get("exclude_labels", [])
        }

    def find_plugin_window(self) -> tuple[int, int, int, int]:
        return self._find_plugin_window_generic(
            self._title, self._max_width, self._process
        )

    def load_preset(self, preset_name: str) -> bool:
        wx, wy, ww, wh = self.find_plugin_window()

        # Click a pre-determined location if needed (e.g. Explore sidebar for Analog Lab)
        pre_click = self._config.get("search", {}).get("pre_click_offset")
        if pre_click:
            screen.click(wx + pre_click[0], wy + pre_click[1])
            time.sleep(1.0)
        elif self._pre_click_tab:
            self.click_text(self._pre_click_tab)
            time.sleep(1.0)

        # Detect and dismiss popups (e.g. Analog Lab "Start Page" dialog)
        self._dismiss_popup()

        # Find search field via OCR (retry once if not found)
        search_bbox = self.find_text_in_window(self._search_text)
        if search_bbox is None:
            if self._fallback_tab:
                self.click_text(self._fallback_tab)
            time.sleep(1.0)
            search_bbox = self.find_text_in_window(self._search_text)

        if search_bbox is None:
            # Last resort: click near top-left of window
            search_bbox = (wx + 100, wy + 160, 60, 15)

        # Click search field (with optional offset from anchor)
        sx, sy, sw, sh = search_bbox
        click_x = sx + sw // 2 + self._search_click_offset_x
        click_y = sy + sh // 2 + self._search_click_offset_y
        screen.click(click_x, click_y)
        time.sleep(0.3)

        # Clear and type
        pyautogui.hotkey("command", "a")
        time.sleep(0.1)
        screen.type_text(preset_name)
        time.sleep(self._wait_after_type)

        # Find matching result below the search field
        results_min_y = sy + sh + self._results_offset_y
        results = self.ocr_window()
        preset_bbox = None
        for text, bbox in results:
            if preset_name.lower() in text.lower() and bbox[1] > results_min_y:
                preset_bbox = bbox
                break

        if preset_bbox is None:
            return False

        # Double-click to load
        px, py, pw, ph = preset_bbox
        screen.double_click(px + pw // 2, py + ph // 2)
        time.sleep(1.0)

        # Verify: check if preset name appears anywhere in the window
        if self._verify_preset_loaded(preset_name):
            return True

        # Fallback: single click
        screen.click(px + pw // 2, py + ph // 2)
        time.sleep(1.0)
        return self._verify_preset_loaded(preset_name)

    def _verify_preset_loaded(self, preset_name: str) -> bool:
        """Check if the preset name appears anywhere in the plugin window."""
        results = self.ocr_window()
        for text, _ in results:
            if preset_name.lower() in text.lower():
                return True
        return False

    def _is_excluded(self, text: str) -> bool:
        """Check if text matches any exclude label (substring match)."""
        lower = text.lower().strip("- _•").strip()
        if not lower or len(lower) <= 1:
            return True
        for label in self._exclude_labels:
            if label in lower or lower in label:
                return True
        return False

    def get_current_preset_name(self) -> Optional[str]:
        if self._window_bounds is None:
            self.find_plugin_window()
        wx, wy, ww, wh = self._window_bounds
        results = screen.ocr_region_logical(wx, wy, ww, self._verify_height)
        for text, bbox in results:
            if "/" in text:
                continue
            if not self._is_excluded(text):
                return text
        return None
