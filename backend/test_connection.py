import socket
import json
import sys


def send_command(command, host="localhost", port=9877, timeout=30.0):
    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client.settimeout(timeout)
    try:
        client.connect((host, port))
        client.sendall(json.dumps(command).encode("utf-8"))

        buffer = b""
        while True:
            data = client.recv(8192)
            if not data:
                break
            buffer += data
            try:
                return json.loads(buffer.decode("utf-8"))
            except json.JSONDecodeError:
                continue
    finally:
        client.close()


def test_list_plugins():
    print("=== Listing all plugins ===")
    resp = send_command({"type": "list_plugins", "params": {}})
    if resp.get("status") != "success":
        print("Error:", resp.get("message"))
        return

    plugins = resp["result"]["plugins"]
    for format_name, items in plugins.items():
        print("\n%s (%d plugins):" % (format_name, len(items)))
        for p in items:
            print("  %s  [%s]" % (p["name"], p["uri"]))


def test_load_plugin(query):
    print("\n=== Loading plugin: %s ===" % query)
    resp = send_command({"type": "load_plugin", "params": {"query": query}})
    if resp.get("status") != "success":
        print("Error:", resp.get("message"))
    else:
        r = resp["result"]
        print("Loaded: %s" % r["plugin"])
        print("  Path: %s" % r["path"])
        print("  Track: %s (index %d)" % (r["track_name"], r["track_index"]))



def test_load_preset_ui(plugin, preset):
    """Load a plugin via socket, then load its preset via UI automation."""
    import time
    from src.services.ui_automation import screen, get_plugin_automator

    print("\n=== Loading preset via UI: %s -> %s ===" % (plugin, preset))

    # Step 1: Load plugin via socket
    print("Loading plugin...")
    resp = send_command({"type": "load_plugin", "params": {"query": plugin}}, timeout=60.0)
    if resp.get("status") != "success":
        print("Error loading plugin:", resp.get("message"))
        return
    r = resp["result"]
    print("Plugin loaded: %s on track %s" % (r["plugin"], r["track_name"]))

    # Step 2: Wait for plugin UI to open, activate Ableton
    print("Waiting for plugin UI...")
    time.sleep(3)
    screen.activate_app("Ableton Live 11 Suite")
    time.sleep(1)

    # Step 3: UI automation to load preset
    automator = get_plugin_automator(plugin)
    print("Loading preset '%s'..." % preset)
    success = automator.load_preset(preset)

    if success:
        current = automator.get_current_preset_name()
        print("Success! Current preset: %s" % current)
    else:
        print("Failed to load preset via UI automation")

    # Switch back to terminal
    screen.activate_app("Warp")


if __name__ == "__main__":
    try:
        if "--preset-ui" in sys.argv:
            idx = sys.argv.index("--preset-ui")
            plugin = sys.argv[idx + 1]
            preset = sys.argv[idx + 2]
            test_load_preset_ui(plugin, preset)
        else:
            test_list_plugins()
            if "--load" in sys.argv:
                query = sys.argv[sys.argv.index("--load") + 1]
                test_load_plugin(query)
    except ConnectionRefusedError:
        print("Connection refused - make sure Ableton is running with sonic_ableton_script enabled")
    except socket.timeout:
        print("Timed out waiting for response")
