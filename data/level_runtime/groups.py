import pygame as pg

from ..components import collider


def build_collider_group(rectangles):
    """Build a sprite group from (x, y, width, height) definitions."""
    return pg.sprite.Group(
        *(collider.Collider(*rectangle) for rectangle in rectangles))


def joined_group(*groups):
    """Return a temporary union for collision queries."""
    return pg.sprite.Group(*groups)


def fireball_solids(context):
    return joined_group(
        context.ground_group,
        context.pipe_group,
        context.step_group,
        context.coin_box_group,
        context.brick_group,
    )


def ground_and_blocks(context):
    return joined_group(
        context.ground_step_pipe_group,
        context.brick_group,
        context.coin_box_group,
    )
