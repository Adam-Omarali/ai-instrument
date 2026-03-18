from abc import ABC, abstractmethod


class DAWInterface(ABC):
    @abstractmethod
    def list_instruments(self) -> list[dict]:
        """Return all loadable instruments from the DAW browser."""
        pass
