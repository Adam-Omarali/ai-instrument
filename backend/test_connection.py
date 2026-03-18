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


if __name__ == "__main__":
    try:
        test_list_plugins()
        if "--load" in sys.argv:
            query = sys.argv[sys.argv.index("--load") + 1]
            test_load_plugin(query)
    except ConnectionRefusedError:
        print("Connection refused - make sure Ableton is running with sonic_ableton_script enabled")
    except socket.timeout:
        print("Timed out waiting for response")
