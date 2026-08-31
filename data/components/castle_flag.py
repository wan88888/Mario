import pygame as pg
from .. import setup
from .. import constants as c
from .. import graphics


class Flag(pg.sprite.Sprite):
    """Flag on the castle"""
    def __init__(self, x, y):
        """Initialize object"""
        super(Flag, self).__init__()
        self.sprite_sheet = setup.GFX['item_objects']
        self.image = self.get_image(129, 2, 14, 14)
        self.rect = self.image.get_rect()
        self.rect.x = x
        self.rect.y = y
        self.state = 'rising'
        self.y_vel = -2
        self.target_height = y


    def get_image(self, x, y, width, height):
        return graphics.crop_sheet(self.sprite_sheet, x, y, width, height)

    def update(self, *args):
        """Rise until the flag reaches the castle, then stay put."""
        if self.state != 'rising':
            return
        self.rect.y += self.y_vel
        if self.rect.bottom <= self.target_height:
            self.state = 'resting'