"""Public, character-independent dot composition, validation and export API."""
from .base import base_grid, load_base, mask_part, rows_span
from .canvas import Canvas
from .character import Anim, Character
from .export import rows_to_image, save_gif, upscale
from .frame import Frame, Layer, patch_from_text
from .grid import Grid, OUTLINE, TRANSPARENT, outline_of
from .shapes import shear
from .validate import changed_dots, is_pure_shift, validate

__all__ = ['Anim', 'Character', 'Canvas', 'Grid', 'Layer', 'Frame', 'OUTLINE', 'TRANSPARENT', 'outline_of',
           'load_base', 'base_grid', 'mask_part', 'rows_span', 'patch_from_text', 'validate', 'is_pure_shift',
           'changed_dots', 'shear', 'rows_to_image', 'upscale', 'save_gif']
