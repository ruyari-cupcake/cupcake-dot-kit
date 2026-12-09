"""Frame dimensions and the base-to-canvas coordinate boundary."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Canvas:
    w: int
    h: int
    origin: tuple[int, int]
    sole_y: int
    # Some characters separate their soles from outlined effects with a horizontal inspection span.
    # None checks the full canvas; the existing sprite supplies its original span unchanged.
    ground_span: tuple[int, int] | None = None

    @property
    def ground_y(self):
        return self.origin[1] + self.sole_y
