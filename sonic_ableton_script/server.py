import socket
import json
import threading
from .browser import list_instruments, list_plugins, find_plugin, find_instrument, find_sample, browse_path, inspect_device


class CommandServer:
    def __init__(self, script, port):
        self._script = script
        self._port = port
        self._running = False
        self._sock = None

    def run(self):
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind(("localhost", self._port))
        self._sock.listen(5)
        self._running = True

        while self._running:
            try:
                conn, _ = self._sock.accept()
                threading.Thread(target=self._handle_client, args=(conn,), daemon=True).start()
            except Exception:
                break

    def stop(self):
        self._running = False
        if self._sock:
            self._sock.close()

    def _handle_client(self, conn):
        try:
            buffer = b""
            while True:
                chunk = conn.recv(4096)
                if not chunk:
                    break
                buffer += chunk
                try:
                    command = json.loads(buffer.decode("utf-8"))
                    response = self._dispatch(command)
                    conn.sendall(json.dumps(response).encode("utf-8"))
                    break
                except json.JSONDecodeError:
                    continue
        except Exception as e:
            conn.sendall(json.dumps({"status": "error", "message": str(e)}).encode("utf-8"))
        finally:
            conn.close()

    def _dispatch(self, command):
        cmd_type = command.get("type")
        params = command.get("params", {})

        handlers = {
            "list_instruments": lambda _: self._list_instruments(),
            "list_plugins": lambda _: self._list_plugins(),
            "load_plugin": self._load_plugin,
            "load_instrument": self._load_instrument,
            "load_sample": self._load_sample,
            "browse_path": self._browse_path,
            "inspect_device": self._inspect_device,
            "create_midi_track": lambda p: self._create_track(p, is_midi=True),
            "create_audio_track": lambda p: self._create_track(p, is_midi=False),
            "start_playing": lambda _: self._transport("play"),
            "stop_playing": lambda _: self._transport("stop"),
            "start_recording": lambda _: self._transport("record"),
            "stop_recording": lambda _: self._transport("stop_record"),
            "get_transport": lambda _: self._get_transport(),
        }

        handler = handlers.get(cmd_type)
        if not handler:
            return {"status": "error", "message": "Unknown command: %s" % cmd_type}

        try:
            return handler(params)
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def _browse_path(self, params):
        path = params.get("path", "")
        if not path:
            return {"status": "error", "message": "Missing 'path' parameter"}
        browser = self._script.application().browser
        result = browse_path(browser, path)
        if "error" in result:
            return {"status": "error", "message": result["error"]}
        return {"status": "success", "result": result}

    def _inspect_device(self, params):
        track_index = params.get("track_index", 0)
        device_index = params.get("device_index", 0)
        song = self._script.song()
        result = inspect_device(song, track_index, device_index)
        if "error" in result:
            return {"status": "error", "message": result["error"]}
        return {"status": "success", "result": result}

    def _list_instruments(self):
        browser = self._script.application().browser
        instruments = list_instruments(browser)
        return {"status": "success", "result": {"instruments": instruments}}

    def _list_plugins(self):
        browser = self._script.application().browser
        plugins = list_plugins(browser)
        return {"status": "success", "result": {"plugins": plugins}}

    def _load_plugin(self, params):
        query = params.get("query", "")
        if not query:
            return {"status": "error", "message": "Missing 'query' parameter"}
        browser = self._script.application().browser
        item, path = find_plugin(browser, query)
        if item is None:
            return {"status": "error", "message": "No plugin found matching '%s'" % query}

        # Schedule on main thread — browser.load_item and song mutations crash from bg threads
        def do_load():
            song = self._script.song()
            song.create_midi_track(-1)
            browser.load_item(item)
            tracks = song.tracks
            track = tracks[-1]
            return {
                "plugin": item.name,
                "path": path,
                "uri": item.uri,
                "track_index": list(tracks).index(track),
                "track_name": track.name,
            }

        result, error = self._script.schedule(do_load)
        if error:
            return {"status": "error", "message": error}
        return {"status": "success", "result": result}

    def _load_instrument(self, params):
        query = params.get("query", "")
        if not query:
            return {"status": "error", "message": "Missing 'query' parameter"}
        browser = self._script.application().browser
        item, path = find_instrument(browser, query)
        if item is None:
            return {"status": "error", "message": "No instrument found matching '%s'" % query}

        def do_load():
            song = self._script.song()
            song.create_midi_track(-1)
            browser.load_item(item)
            tracks = song.tracks
            track = tracks[-1]
            return {
                "instrument": item.name,
                "path": path,
                "uri": item.uri,
                "track_index": list(tracks).index(track),
                "track_name": track.name,
            }

        result, error = self._script.schedule(do_load)
        if error:
            return {"status": "error", "message": error}
        return {"status": "success", "result": result}

    def _load_sample(self, params):
        query = params.get("query", "")
        if not query:
            return {"status": "error", "message": "Missing 'query' parameter"}
        browser = self._script.application().browser
        item, path = find_sample(browser, query)
        if item is None:
            return {"status": "error", "message": "No sample found matching '%s'" % query}

        def do_load():
            song = self._script.song()
            song.create_midi_track(-1)
            browser.load_item(item)
            tracks = song.tracks
            track = tracks[-1]
            return {
                "sample": item.name,
                "path": path,
                "uri": item.uri,
                "track_index": list(tracks).index(track),
                "track_name": track.name,
            }

        result, error = self._script.schedule(do_load)
        if error:
            return {"status": "error", "message": error}
        return {"status": "success", "result": result}

    def _create_track(self, params, is_midi=True):
        def do_create():
            song = self._script.song()
            index = params.get("index", -1)
            if is_midi:
                song.create_midi_track(index)
            else:
                song.create_audio_track(index)
            tracks = song.tracks
            track = tracks[index] if index >= 0 else tracks[-1]
            return {"index": list(tracks).index(track), "name": track.name}

        result, error = self._script.schedule(do_create)
        if error:
            return {"status": "error", "message": error}
        return {"status": "success", "result": result}

    def _get_transport(self):
        def do_get():
            song = self._script.song()
            return {
                "is_playing": song.is_playing,
                "record_mode": song.record_mode,
                "current_song_time": song.current_song_time,
                "tempo": song.tempo,
            }

        result, error = self._script.schedule(do_get)
        if error:
            return {"status": "error", "message": error}
        return {"status": "success", "result": result}

    def _transport(self, action):
        def do_transport():
            song = self._script.song()
            if action == "play":
                song.start_playing()
            elif action == "stop":
                song.stop_playing()
            elif action == "record":
                song.record_mode = True
                if not song.is_playing:
                    song.start_playing()
            elif action == "stop_record":
                song.record_mode = False
            return {
                "action": action,
                "is_playing": song.is_playing,
                "record_mode": song.record_mode,
            }

        result, error = self._script.schedule(do_transport)
        if error:
            return {"status": "error", "message": error}
        return {"status": "success", "result": result}
