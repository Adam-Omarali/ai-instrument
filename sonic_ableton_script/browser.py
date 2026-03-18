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
