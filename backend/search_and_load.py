"""End-to-end demo: search for a sound by description, load top result into Ableton."""

import sys
import time

from src.services.search.search import search
from test_connection import send_command
from src.services.ui_automation import screen, get_plugin_automator


def search_and_load(query: str, auto_load: bool = False):
    """Search for presets matching query and optionally load the top result."""
    print(f'Searching for: "{query}"\n')

    results = search(query, top_k=5)
    if not results:
        print("No results found.")
        return

    for i, r in enumerate(results, 1):
        print(f"{i}. {r['name']} ({r['plugin_name']})")
        print(f"   Type: {r.get('instrument_type', 'N/A')}")
        print(f"   Score: {r['score']:.4f}")
        print()

    if not auto_load:
        choice = input("Load preset # (or Enter to skip): ").strip()
        if not choice:
            return
        idx = int(choice) - 1
    else:
        idx = 0
        print(f"Auto-loading top result: {results[0]['name']}")

    preset = results[idx]
    plugin_name = preset["plugin_name"]
    preset_name = preset["name"]

    # Load plugin into Ableton
    print(f"\nLoading {plugin_name}...")
    resp = send_command({"type": "load_plugin", "params": {"query": plugin_name}}, timeout=60.0)
    if resp.get("status") != "success":
        print(f"Error loading plugin: {resp.get('message')}")
        return
    print(f"Plugin loaded: {resp['result']['plugin']}")

    # Wait for UI, then load preset
    print("Waiting for plugin UI...")
    time.sleep(3)
    screen.activate_app("Ableton Live 11 Suite")
    time.sleep(1)

    automator = get_plugin_automator(plugin_name)
    print(f"Loading preset '{preset_name}'...")
    success = automator.load_preset(preset_name)

    if success:
        current = automator.get_current_preset_name()
        print(f"\nLoaded: {current}")
    else:
        print("Failed to load preset via UI automation")

    screen.activate_app("Warp")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python search_and_load.py <query> [--auto]")
        print('Example: python search_and_load.py "gritty bass"')
        sys.exit(1)

    auto = "--auto" in sys.argv
    args = [a for a in sys.argv[1:] if a != "--auto"]
    query = " ".join(args)
    search_and_load(query, auto_load=auto)
