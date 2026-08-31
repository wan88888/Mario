import pygame as pg

from . import constants as c
from . import setup


TILE = 16
SCALE = c.BRICK_SIZE_MULTIPLIER
SCALED = int(TILE * SCALE)

# Source rectangles in resources/graphics/tile_set.png
GROUND_TOP = (0, 0)
GROUND_FILL = (0, 16)
PIPE_TOP_LEFT = (0, 128)
PIPE_TOP_RIGHT = (16, 128)
PIPE_BODY_LEFT = (0, 144)
PIPE_BODY_RIGHT = (16, 144)
STAIR = (0, 16)
CASTLE = (80, 272)
CLOUD = (8, 320)
BUSH = (184, 144)


def _tile(sheet, coords, colorkey=c.BLACK):
    image = pg.Surface((TILE, TILE)).convert()
    image.blit(sheet, (0, 0), (*coords, TILE, TILE))
    image.set_colorkey(colorkey)
    return pg.transform.scale(image, (SCALED, SCALED))


def _blit_row(surface, tile, x, y, width):
    end = x + width
    while x < end:
        surface.blit(tile, (x, y))
        x += SCALED


def _draw_ground(surface, ground_top, ground_fill, rectangles):
    for x, y, width, height in rectangles:
        _blit_row(surface, ground_top, x, y, width)
        fill_y = y + SCALED
        while fill_y < y + height:
            _blit_row(surface, ground_fill, x, fill_y, width)
            fill_y += SCALED


def _draw_pipe(surface, top_left, top_right, body_left, body_right, rect):
    x, y, width, height = rect
    surface.blit(top_left, (x, y))
    surface.blit(top_right, (x + SCALED, y))
    body_y = y + SCALED
    while body_y < y + height:
        surface.blit(body_left, (x, body_y))
        surface.blit(body_right, (x + SCALED, body_y))
        body_y += SCALED


def _draw_steps(surface, stair, rectangles):
    for x, y, width, height in rectangles:
        fill_y = y
        while fill_y < y + height:
            _blit_row(surface, stair, x, fill_y, width)
            fill_y += SCALED


def _draw_castle(surface, castle_tile, base_x, ground_y):
    """Simple castle silhouette for the end of an overworld stage."""
    widths = (4, 4, 6, 2)
    heights = (4, 5, 7, 3)
    offsets = (0, SCALED * 2, -SCALED, SCALED * 5)
    for width_tiles, height_tiles, offset in zip(widths, heights, offsets):
        for row in range(height_tiles):
            for col in range(width_tiles):
                surface.blit(
                    castle_tile,
                    (base_x + offset + col * SCALED,
                     ground_y - (row + 1) * SCALED))


def _draw_decor(surface, cloud, bush, width):
    for x in range(120, width - 200, 520):
        surface.blit(cloud, (x, 80 + (x // 180) % 3 * 20))
    for x in range(300, width - 400, 640):
        surface.blit(bush, (x, c.GROUND_HEIGHT - SCALED))


def build_background(level_config):
    """Paint a background that matches the level's collision layout."""
    setup.ensure_initialized()
    sheet = setup.GFX['tile_set']
    width = level_config.get('width')
    if width is None:
        width = max(
            (x + w for x, _, w, _ in level_config['ground']),
            default=c.SCREEN_WIDTH)
        width = max(width, level_config['flagpole']['flag'][0] + 400)

    sky = level_config.get('sky', c.SKY_BLUE)
    surface = pg.Surface((width, c.SCREEN_HEIGHT)).convert()
    surface.fill(sky)

    ground_top = _tile(sheet, GROUND_TOP)
    ground_fill = _tile(sheet, GROUND_FILL)
    stair = _tile(sheet, STAIR)
    pipe_tl = _tile(sheet, PIPE_TOP_LEFT)
    pipe_tr = _tile(sheet, PIPE_TOP_RIGHT)
    pipe_bl = _tile(sheet, PIPE_BODY_LEFT)
    pipe_br = _tile(sheet, PIPE_BODY_RIGHT)
    castle = _tile(sheet, CASTLE)
    cloud = _tile(sheet, CLOUD)
    bush = _tile(sheet, BUSH)

    _draw_decor(surface, cloud, bush, width)
    _draw_ground(surface, ground_top, ground_fill, level_config['ground'])
    for pipe in level_config['pipes']:
        _draw_pipe(surface, pipe_tl, pipe_tr, pipe_bl, pipe_br, pipe)
    _draw_steps(surface, stair, level_config['steps'])

    castle_x = level_config['flagpole'].get(
        'castle_flag', (width - 300, 322))[0] - 80
    _draw_castle(surface, castle, castle_x, c.GROUND_HEIGHT)
    return surface
