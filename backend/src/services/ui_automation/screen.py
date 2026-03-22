"""Display primitives: screenshots, OCR, window finding, click/type actions.

All public APIs use logical (point-based) coordinates.
Physical pixel conversions happen only inside this module.
"""

import time
import subprocess
from typing import Optional

import pyautogui
from PIL import Image
from AppKit import NSScreen
from Quartz import (
    CGWindowListCopyWindowInfo,
    kCGWindowListOptionAll,
    kCGNullWindowID,
    CGEventCreateMouseEvent,
    CGEventPost,
    kCGEventLeftMouseDown,
    kCGEventLeftMouseUp,
    kCGHIDEventTap,
    CGPoint,
)
import Vision
from Foundation import NSURL, NSData


_retina_scale: Optional[float] = None


def get_retina_scale() -> float:
    """Get the display scale factor (2.0 on Retina, 1.0 on standard)."""
    global _retina_scale
    if _retina_scale is None:
        screen = NSScreen.mainScreen()
        _retina_scale = float(screen.backingScaleFactor())
    return _retina_scale


def find_window(
    process_name: str, title_substring: str = ""
) -> Optional[tuple[int, int, int, int]]:
    """Find a window by process name and optional title substring.

    Returns (x, y, width, height) in logical coordinates, or None.
    """
    windows = CGWindowListCopyWindowInfo(kCGWindowListOptionAll, kCGNullWindowID)
    for win in windows:
        owner = win.get("kCGWindowOwnerName", "")
        name = win.get("kCGWindowName", "")
        if process_name.lower() not in owner.lower():
            continue
        if title_substring and title_substring.lower() not in (name or "").lower():
            continue
        bounds = win.get("kCGWindowBounds")
        if bounds:
            return (
                int(bounds["X"]),
                int(bounds["Y"]),
                int(bounds["Width"]),
                int(bounds["Height"]),
            )
    return None


def list_windows(process_name: str) -> list[dict]:
    """List all windows for a process. Useful for debugging."""
    results = []
    windows = CGWindowListCopyWindowInfo(kCGWindowListOptionAll, kCGNullWindowID)
    for win in windows:
        owner = win.get("kCGWindowOwnerName", "")
        if process_name.lower() not in owner.lower():
            continue
        bounds = win.get("kCGWindowBounds")
        results.append({
            "name": win.get("kCGWindowName", ""),
            "owner": owner,
            "layer": win.get("kCGWindowLayer", -1),
            "bounds": bounds,
        })
    return results


def screenshot_full() -> Image.Image:
    """Take a full-screen screenshot. Returns PIL Image in physical pixels."""
    return pyautogui.screenshot()


def screenshot_region(x: int, y: int, w: int, h: int) -> Image.Image:
    """Screenshot a region specified in logical coordinates.

    Returns PIL Image in physical pixels.
    """
    scale = get_retina_scale()
    # pyautogui.screenshot region expects logical coordinates
    return pyautogui.screenshot(region=(x, y, w, h))


def ocr_image(image: Image.Image) -> list[tuple[str, tuple[float, float, float, float]]]:
    """Run OCR on a PIL Image using Apple Vision framework.

    Returns list of (text, (x, y, width, height)) where coordinates are
    in the image's pixel space (physical pixels).
    """
    # Convert PIL Image to PNG bytes
    import io
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    png_data = buf.getvalue()

    ns_data = NSData.dataWithBytes_length_(png_data, len(png_data))

    handler = Vision.VNImageRequestHandler.alloc().initWithData_options_(ns_data, None)
    request = Vision.VNRecognizeTextRequest.alloc().init()
    request.setRecognitionLevel_(Vision.VNRequestTextRecognitionLevelAccurate)

    success = handler.performRequests_error_([request], None)

    results = []
    if success:
        for observation in request.results():
            text = observation.topCandidates_(1)[0].string()
            bbox = observation.boundingBox()
            # Vision returns normalized coords (0-1) with origin at bottom-left
            # Convert to top-left origin pixel coords
            img_w, img_h = image.size
            x = bbox.origin.x * img_w
            y = (1.0 - bbox.origin.y - bbox.size.height) * img_h
            w = bbox.size.width * img_w
            h = bbox.size.height * img_h
            results.append((text, (x, y, w, h)))

    return results


def ocr_region_logical(
    x: int, y: int, w: int, h: int
) -> list[tuple[str, tuple[int, int, int, int]]]:
    """OCR a screen region. Input and output coordinates are logical.

    Returns list of (text, (logical_x, logical_y, logical_w, logical_h))
    where coordinates are absolute screen positions.
    """
    image = screenshot_region(x, y, w, h)
    ocr_results = ocr_image(image)

    logical_results = []
    # pyautogui.screenshot(region=...) returns a 1x image on macOS Retina
    # (same pixel dimensions as the logical region), so OCR pixel coords
    # are already in logical space — just add the region offset.
    for text, (px, py, pw, ph) in ocr_results:
        lx = int(px) + x
        ly = int(py) + y
        lw = int(pw)
        lh = int(ph)
        logical_results.append((text, (lx, ly, lw, lh)))

    return logical_results


def click(x: int, y: int):
    """Click at logical coordinates."""
    pyautogui.click(x, y)


def double_click(x: int, y: int):
    """Double-click at logical coordinates."""
    pyautogui.doubleClick(x, y)


def type_text(text: str, interval: float = 0.02):
    """Type text. Falls back to clipboard paste if typewrite fails."""
    try:
        pyautogui.typewrite(text, interval=interval)
    except Exception:
        # Fallback: clipboard paste for non-ASCII or custom text fields
        subprocess.run(["pbcopy"], input=text.encode(), check=True)
        pyautogui.hotkey("command", "v")


def activate_app(app_name: str):
    """Bring an application to the front."""
    subprocess.run(
        ["osascript", "-e", f'tell application "{app_name}" to activate'],
        capture_output=True,
    )
    time.sleep(0.5)
