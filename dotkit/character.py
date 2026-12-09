"""Character inputs are data; the engine never imports a sprite package."""
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from .canvas import Canvas
from .frame import Frame
from .grid import Grid


@dataclass
class Anim:
    id: str
    title: str
    note: str
    make: Callable[[], list[Frame]]
    stage_speed: float = 0


@dataclass
class Character:
    id: str
    title: str
    note: str
    folder: Path
    base_path: Path
    source_path: Path
    canvas: Canvas
    palette: dict[str, tuple[int, int, int]]
    rows: list[str]
    parts: dict[str, Grid]
    draw_order: list[str]
    anims: list[Anim]
    next_up: list[str]
    extract: dict
