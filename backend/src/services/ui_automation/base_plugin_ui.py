"""Abstract base class for plugin UI automation."""

from abc import ABC, abstractmethod
from typing import Optional

from . import screen


class PluginUIAutomator(ABC):
    """Base class for automating a plugin's internal preset browser."""

    def __init__(self):
        self._window_bounds: Optional[tuple[int, int, int, int]] = None

    @abstractmethod
    def find_plugin_window(self) -> tuple[int, int, int, int]:
        """Find the plugin's floating window.

        Returns (x, y, width, height) in logical coordinates.
        Raises RuntimeError if the window is not found.
        """

    @abstractmethod
    def load_preset(self, preset_name: str) -> bool:
        """Navigate the plugin's preset browser to load a preset.

        Returns True if the preset was loaded successfully.
        """

    @abstractmethod
    def get_current_preset_name(self) -> Optional[str]:
        """Read the currently loaded preset name via OCR.

        Returns the preset name, or None if it can't be determined.
        """

    def _find_plugin_window_generic(
        self,
        title_substring: str,
        max_width: int = 1400,
        process_name: str = "Live",
    ) -> tuple[int, int, int, int]:
        """Find a plugin's floating window by title substring.

        Filters out the main Ableton window (typically full-width) by
        rejecting windows wider than max_width.
        """
        windows = screen.list_windows(process_name)
        # Collect all matching windows; pick the one with the highest track
        # number (most recently created). Window titles follow the format
        # "PluginName/TrackNum-PluginName".
        best_match = None
        best_track = -1
        for win in windows:
            name = win.get("name", "")
            bounds = win.get("bounds")
            if not bounds:
                continue
            if title_substring.lower() in name.lower():
                w = int(bounds["Width"])
                h = int(bounds["Height"])
                if w < max_width:
                    # Extract track number from "Plugin/N-Plugin" format
                    track_num = -1
                    if "/" in name:
                        after_slash = name.split("/", 1)[1]
                        dash_idx = after_slash.find("-")
                        if dash_idx > 0:
                            try:
                                track_num = int(after_slash[:dash_idx])
                            except ValueError:
                                pass
                    if track_num > best_track:
                        best_track = track_num
                        best_match = (
                            int(bounds["X"]),
                            int(bounds["Y"]),
                            w,
                            h,
                        )
        if best_match:
            self._window_bounds = best_match
            return self._window_bounds
        raise RuntimeError(
            "Could not find '%s' plugin window. "
            "Make sure the plugin UI is open in Ableton." % title_substring
        )

    def click_relative(self, offset_x: int, offset_y: int):
        """Click at an offset from the plugin window's top-left corner."""
        if self._window_bounds is None:
            self._window_bounds = self.find_plugin_window()
        wx, wy, _, _ = self._window_bounds
        screen.click(wx + offset_x, wy + offset_y)

    def ocr_window(self) -> list[tuple[str, tuple[int, int, int, int]]]:
        """OCR the entire plugin window. Returns text with logical screen coords."""
        if self._window_bounds is None:
            self._window_bounds = self.find_plugin_window()
        x, y, w, h = self._window_bounds
        return screen.ocr_region_logical(x, y, w, h)

    def find_text_in_window(
        self, target: str, exact: bool = False
    ) -> Optional[tuple[int, int, int, int]]:
        """Find text in the plugin window via OCR.

        Returns (x, y, w, h) in logical screen coords, or None.
        """
        results = self.ocr_window()
        target_lower = target.lower()
        for text, bbox in results:
            if exact and text.lower() == target_lower:
                return bbox
            if not exact and target_lower in text.lower():
                return bbox
        return None

    def _dismiss_popup(self):
        """Detect and dismiss popup dialogs by clicking Yes/OK/Accept."""
        import time
        results = self.ocr_window()
        # Look for common popup button text
        popup_buttons = ["yes", "ok", "accept", "got it", "continue", "close"]
        for text, bbox in results:
            if text.lower().strip() in popup_buttons:
                x, y, w, h = bbox
                screen.click(x + w // 2, y + h // 2)
                time.sleep(1.0)
                return True
        return False

    def click_text(self, target: str, exact: bool = False) -> bool:
        """Find text via OCR and click its center. Returns True if found."""
        bbox = self.find_text_in_window(target, exact=exact)
        if bbox is None:
            return False
        x, y, w, h = bbox
        screen.click(x + w // 2, y + h // 2)
        return True
