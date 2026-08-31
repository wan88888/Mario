import pygame as pg

from .. import background_builder
from .. import constants as c
from .. import setup


class Camera:
    """Owns the background, the level bounds and the scrolling viewport."""

    def __init__(self, context):
        self.context = context
        self.background = self.build_background(context.level_config)
        self.back_rect = self.background.get_rect()
        self.level_rect = self.back_rect
        self.viewport = setup.SCREEN.get_rect(bottom=self.level_rect.bottom)
        self.viewport.x = context.game_info[c.CAMERA_START_X]
        context.viewport = self.viewport
        context.level_rect = self.level_rect

    @staticmethod
    def build_background(level_config):
        """Load or generate the level background at its display scale."""
        if level_config['background'] == 'generated':
            return background_builder.build_background(level_config)

        image = setup.GFX[level_config['background']]
        rect = image.get_rect()
        return pg.transform.scale(
            image,
            (int(rect.width * c.BACKGROUND_MULTIPLIER),
             int(rect.height * c.BACKGROUND_MULTIPLIER)))

    def update(self, mario):
        """Changes the view of the camera"""
        third = self.viewport.x + self.viewport.w // 3
        mario_center = mario.rect.centerx
        mario_right = mario.rect.right

        if mario.x_vel > 0 and mario_center >= third:
            mult = 0.5 if mario_right < self.viewport.centerx else 1
            new = self.viewport.x + mult * mario.x_vel
            highest = self.level_rect.w - self.viewport.w
            self.viewport.x = min(highest, new)

    def to_screen(self, rect):
        """Convert a world rect position into screen coordinates."""
        return (rect.x - self.viewport.x, rect.y - self.viewport.y)

    def draw_background(self, surface):
        """Draw only the visible viewport, avoiding a full-level surface."""
        surface.blit(self.background, (0, 0), self.viewport)

    def draw_world(self, surface):
        for group in self.world_groups():
            self.draw_group(surface, group)

    def world_groups(self):
        context = self.context
        return (
            context.powerup_group,
            context.coin_group,
            context.brick_group,
            context.coin_box_group,
            context.sprites_about_to_die_group,
            context.shell_group,
            context.brick_pieces_group,
            context.flag_pole_group,
            context.mario_and_enemy_group,
        )

    def draw_group(self, surface, group):
        """Blit sprites that intersect the camera using world coordinates."""
        for sprite in group:
            if sprite.image is None:
                continue
            if sprite.rect.colliderect(self.viewport):
                surface.blit(sprite.image, self.to_screen(sprite.rect))
