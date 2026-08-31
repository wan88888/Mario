import pygame as pg

from . import constants as c


def crop_sheet(sheet, x, y, width, height, scale=c.SIZE_MULTIPLIER,
               colorkey=c.BLACK, convert=False):
    """Cut one frame from a sprite sheet, key out a color, and scale it."""
    image = pg.Surface((width, height))
    if convert:
        image = image.convert()
    image.blit(sheet, (0, 0), (x, y, width, height))
    image.set_colorkey(colorkey)
    if scale:
        rect = image.get_rect()
        image = pg.transform.scale(
            image,
            (int(rect.width * scale), int(rect.height * scale)))
    return image


def crop_frames(sheet, boxes, scale=c.SIZE_MULTIPLIER, colorkey=c.BLACK,
                convert=False):
    """Crop many (x, y, width, height) boxes from the same sheet."""
    return [
        crop_sheet(sheet, x, y, width, height, scale, colorkey, convert)
        for x, y, width, height in boxes
    ]


def flip_frames(frames):
    """Horizontal mirrors, preserving frame order."""
    return [pg.transform.flip(frame, True, False) for frame in frames]


def crop_at(sheet, x, y, width, height, dest, scale, colorkey=c.BLACK):
    """Crop a frame and place its rect at dest (x, y)."""
    image = crop_sheet(sheet, x, y, width, height, scale, colorkey)
    rect = image.get_rect()
    rect.x, rect.y = dest
    return image, rect