"""Debug/inspection utilities for exploring the Live API over the socket."""


def _inspect(obj, label=""):
    """Return a dict describing type, attributes, and values of a Live API object."""
    info = {"label": label, "type": str(type(obj)), "attrs": {}}
    for attr in sorted(a for a in dir(obj) if not a.startswith("_")):
        try:
            val = getattr(obj, attr)
            if callable(val):
                info["attrs"][attr] = "callable"
            else:
                info["attrs"][attr] = {"value": repr(val), "type": type(val).__name__}
        except Exception as e:
            info["attrs"][attr] = {"error": str(e)}
    return info


def _inspect_item(item):
    """Return a summary dict for a BrowserItem."""
    return {
        "name": item.name,
        "is_folder": item.is_folder,
        "is_loadable": item.is_loadable,
        "uri": item.uri,
    }


def inspect_browser(browser):
    """Inspect the full browser object and return structured data over the socket."""
    result = {}

    result["browser"] = _inspect(browser, "Browser")

    browser_items = [
        "instruments", "audio_effects", "midi_effects", "drums",
        "sounds", "packs", "plugins", "samples", "clips",
        "user_library", "current_project", "user_folders", "colors",
    ]
    for name in browser_items:
        try:
            item = getattr(browser, name)
            entry = {"type": str(type(item))}
            if hasattr(item, "name"):
                entry["name"] = item.name
            if hasattr(item, "uri"):
                entry["uri"] = item.uri
            if hasattr(item, "children"):
                children = list(item.children)
                entry["children_count"] = len(children)
                entry["children"] = [_inspect_item(c) for c in children[:10]]
            else:
                entry["value"] = repr(item)
            result[name] = entry
        except Exception as e:
            result[name] = {"error": str(e)}

    # User library deep dive
    try:
        ul = browser.user_library
        ul_data = {"children": []}
        for child in ul.children:
            child_data = _inspect_item(child)
            if child.is_folder:
                child_data["sub_children"] = [_inspect_item(s) for s in list(child.children)[:10]]
            ul_data["children"].append(child_data)
        result["user_library_deep"] = ul_data
    except Exception as e:
        result["user_library_deep"] = {"error": str(e)}

    # Plugins deep dive
    try:
        pl = browser.plugins
        pl_data = {"children": []}
        for child in pl.children:
            child_data = _inspect_item(child)
            if child.is_folder:
                child_data["sub_children"] = [_inspect_item(s) for s in list(child.children)[:10]]
            pl_data["children"].append(child_data)
        result["plugins_deep"] = pl_data
    except Exception as e:
        result["plugins_deep"] = {"error": str(e)}

    return result
