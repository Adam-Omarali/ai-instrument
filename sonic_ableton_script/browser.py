"""Browser traversal and plugin loading for Ableton Live."""


def _walk(item, path=""):
    """Recursively walk a BrowserItem tree, yielding (item, path) for each node."""
    current_path = path + "/" + item.name if path else item.name
    yield item, current_path
    if item.is_folder:
        for child in item.children:
            for result in _walk(child, current_path):
                yield result


def list_instruments(browser):
    """Return a flat list of loadable Ableton stock instruments."""
    results = []
    for item, path in _walk(browser.instruments):
        if item.is_loadable:
            results.append({"name": item.name, "path": path, "uri": item.uri})
    return results


def list_plugins(browser):
    """Return all plugins grouped by format (AUv2, VST, VST3) with full traversal."""
    result = {}
    for format_item in browser.plugins.children:
        format_name = format_item.name  # "AUv2", "VST", "VST3"
        plugins = []
        if format_item.is_folder:
            for item, path in _walk(format_item):
                if item.is_loadable:
                    plugins.append({
                        "name": item.name,
                        "path": path,
                        "uri": item.uri,
                    })
        result[format_name] = plugins
    return result


def find_instrument(browser, query):
    """
    Search for a stock Ableton instrument by name (case-insensitive substring match).
    Returns the first matching BrowserItem, or None.
    """
    q = query.lower()
    for child in browser.instruments.children:
        if child.is_loadable and q in child.name.lower():
            return child, child.name
        # Also walk subfolders
        if child.is_folder:
            for item, path in _walk(child):
                if item.is_loadable and q in item.name.lower():
                    return item, path
    return None, None


def find_sample(browser, query):
    """
    Search for a sample file in the browser by name (case-insensitive substring).
    Searches user_library and user_folders.
    Returns the first matching BrowserItem, or None.
    """
    q = query.lower()
    # Search user library samples
    try:
        samples = None
        for child in browser.user_library.children:
            if child.name == "Samples":
                samples = child
                break
        if samples:
            for item, path in _walk(samples):
                if item.is_loadable and q in item.name.lower():
                    return item, path
    except Exception:
        pass

    # Search user folders
    try:
        for folder in browser.user_folders:
            for item, path in _walk(folder):
                if item.is_loadable and q in item.name.lower():
                    return item, path
    except Exception:
        pass

    return None, None


def find_plugin(browser, query):
    """
    Search for a plugin by name (case-insensitive substring match).
    Returns the first matching BrowserItem, or None.
    """
    q = query.lower()
    for format_item in browser.plugins.children:
        if format_item.is_folder:
            for item, path in _walk(format_item):
                if item.is_loadable and q in item.name.lower():
                    return item, path
    return None, None


def browse_path(browser, path):
    """
    Walk a dot-separated path into the browser tree.
    e.g. "plugins.AUv2.Native Instruments.Massive X"
    Returns children at that path.
    """
    parts = path.split(".")
    current = getattr(browser, parts[0], None)
    if current is None:
        return {"error": "No browser property '%s'" % parts[0]}

    for part in parts[1:]:
        found = False
        if hasattr(current, "children"):
            for child in current.children:
                if child.name == part:
                    current = child
                    found = True
                    break
        if not found:
            return {"error": "Could not find '%s' in path" % part}

    result = {
        "name": current.name,
        "uri": current.uri,
        "is_folder": current.is_folder,
        "is_loadable": current.is_loadable,
    }
    if hasattr(current, "children"):
        children = list(current.children)
        result["children_count"] = len(children)
        result["children"] = []
        for c in children:
            entry = {
                "name": c.name,
                "uri": c.uri,
                "is_folder": c.is_folder,
                "is_loadable": c.is_loadable,
            }
            if c.is_folder and hasattr(c, "children"):
                entry["children_count"] = len(list(c.children))
            result["children"].append(entry)
    return result


def inspect_device(song, track_index, device_index):
    """Inspect a device on a track — returns parameters, name, class."""
    tracks = song.tracks
    if track_index < 0 or track_index >= len(tracks):
        return {"error": "Track index %d out of range" % track_index}
    track = tracks[track_index]
    devices = track.devices
    if device_index < 0 or device_index >= len(devices):
        return {"error": "Device index %d out of range" % device_index}
    device = devices[device_index]

    params = []
    for p in device.parameters:
        params.append({
            "name": p.name,
            "value": p.value,
            "min": p.min,
            "max": p.max,
        })

    result = {
        "name": device.name,
        "class_name": device.class_name,
        "parameter_count": len(params),
        "parameters": params[:50],  # cap at 50 to avoid huge responses
    }

    # Check for presets property
    if hasattr(device, "presets"):
        result["presets"] = list(device.presets)

    return result


def load_plugin(browser, song, query):
    """
    Find a plugin by name and load it onto a new MIDI track.
    Returns info about what was loaded.
    """
    item, path = find_plugin(browser, query)
    if item is None:
        return {"error": "No plugin found matching '%s'" % query}

    # Create a new MIDI track at the end
    song.create_midi_track(-1)
    tracks = song.tracks
    track = tracks[-1]

    # Load the plugin onto the new track via browser
    browser.load_item(item)

    return {
        "plugin": item.name,
        "path": path,
        "uri": item.uri,
        "track_index": list(tracks).index(track),
        "track_name": track.name,
    }
