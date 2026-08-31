import os

import pygame as pg

from . import constants as c
from . import tools


ORIGINAL_CAPTION = c.ORIGINAL_CAPTION

SCREEN = None
SCREEN_RECT = None
FONTS = {}
MUSIC = {}
GFX = {}
SFX = {}

_INITIALIZED = False


def resource_path(*parts):
    """Return an absolute path under the project resources directory."""
    return tools.resource_path(*parts)


def ensure_initialized():
    """Create the display and load assets once."""
    global SCREEN, SCREEN_RECT, FONTS, MUSIC, GFX, SFX, _INITIALIZED
    if _INITIALIZED:
        return

    os.environ.setdefault('SDL_VIDEO_CENTERED', '1')
    if not pg.get_init():
        pg.init()
    pg.event.set_allowed([pg.KEYDOWN, pg.KEYUP, pg.QUIT])
    if pg.display.get_surface() is None:
        pg.display.set_mode(c.SCREEN_SIZE)
    pg.display.set_caption(ORIGINAL_CAPTION)

    SCREEN = pg.display.get_surface()
    SCREEN_RECT = SCREEN.get_rect()
    FONTS = tools.load_all_fonts(resource_path('fonts'))
    MUSIC = tools.load_all_music(resource_path('music'))
    GFX = tools.load_all_gfx(resource_path('graphics'))
    SFX = tools.load_all_sfx(resource_path('sound'))
    _INITIALIZED = True
