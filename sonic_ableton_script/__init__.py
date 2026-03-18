import threading
import Live
from .server import CommandServer

try:
    import queue
except ImportError:
    import Queue as queue


class AiInstrumentScript:
    def __init__(self, c_instance):
        self._c_instance = c_instance
        self._task_queue = queue.Queue()
        self._server = CommandServer(self, port=9877)
        self._server_thread = threading.Thread(target=self._server.run, daemon=True)
        self._server_thread.start()

    def disconnect(self):
        self._server.stop()

    def application(self):
        return Live.Application.get_application()

    def song(self):
        return self.application().get_document()

    def schedule(self, fn):
        """Schedule fn to run on Ableton's main thread. Blocks until complete.
        Returns (result, error_string_or_None)."""
        event = threading.Event()
        result = [None, None]  # [value, error]
        self._task_queue.put((fn, event, result))
        event.wait(timeout=10)
        if not event.is_set():
            return None, "Timed out waiting for main thread"
        return result[0], result[1]

    def update_display(self):
        while not self._task_queue.empty():
            try:
                fn, event, result = self._task_queue.get_nowait()
                try:
                    result[0] = fn()
                except Exception as e:
                    result[1] = str(e)
                finally:
                    event.set()
            except Exception:
                break

    def connect_script_instances(self, instanciated_scripts):
        pass

    def can_lock_to_devices(self):
        return False

    def lock_to_device(self, device):
        pass

    def unlock_from_device(self, device):
        pass

    def toggle_lock(self):
        pass

    def suggest_input_port(self):
        return ""

    def suggest_output_port(self):
        return ""

    def suggest_map_mode(self, cc_no, channel):
        return -1

    def restore_bank(self, bank):
        pass

    def build_midi_map(self, midi_map_handle):
        pass

    def receive_midi(self, midi_bytes):
        pass

    def refresh_state(self):
        pass


def create_instance(c_instance):
    return AiInstrumentScript(c_instance)
