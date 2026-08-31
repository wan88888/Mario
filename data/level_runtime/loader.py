import pygame as pg

from .. import constants as c
from ..components import bricks
from ..components import checkpoint
from ..components import coin_box
from ..components import enemies
from ..components import flagpole
from ..components import mario as mario_component
from . import groups


ENEMY_TYPES = {
    c.GOOMBA: enemies.Goomba,
    c.KOOPA: enemies.Koopa,
}


def build_level(context):
    """Create every sprite the level config describes on the context.

    The camera must already exist because Mario spawns relative to the
    viewport.
    """
    build_terrain(context)
    build_bricks(context)
    build_coin_boxes(context)
    build_flag_pole(context)
    build_enemies(context)
    build_mario(context)
    build_checkpoints(context)
    build_spritegroups(context)


def build_terrain(context):
    """Creates collideable, invisible rectangles over the ground, pipes and
    steps for sprites to walk on"""
    config = context.level_config
    context.ground_group = groups.build_collider_group(config['ground'])
    context.pipe_group = groups.build_collider_group(config['pipes'])
    context.step_group = groups.build_collider_group(config['steps'])


def build_bricks(context):
    """Creates all the breakable bricks for the level.  Coin and powerup
    groups are created first so they can be passed to bricks."""
    context.coin_group = pg.sprite.Group()
    context.powerup_group = pg.sprite.Group()
    context.brick_pieces_group = pg.sprite.Group()

    brick_sprites = []
    for definition in context.level_config['bricks']:
        x, y = definition[:2]
        contents = definition[2] if len(definition) > 2 else None
        brick_sprites.append(
            bricks.Brick(x, y, contents, contents_group(context, contents)))
    context.brick_group = pg.sprite.Group(*brick_sprites)


def build_coin_boxes(context):
    """Creates all the coin boxes and puts them in a sprite group"""
    box_sprites = [
        coin_box.Coin_box(x, y, contents, contents_group(context, contents))
        for x, y, contents in context.level_config['coin_boxes']
    ]
    context.coin_box_group = pg.sprite.Group(*box_sprites)


def contents_group(context, contents):
    """Return the runtime group used by an interactive block's contents."""
    if contents in (c.COIN, c.SIXCOINS):
        return context.coin_group
    if contents is not None:
        return context.powerup_group
    return None


def build_flag_pole(context):
    """Creates the flag pole at the end of the level"""
    config = context.level_config['flagpole']
    context.flag = flagpole.Flag(*config['flag'])
    poles = [flagpole.Pole(config['pole_x'], y) for y in config['pole_ys']]
    finial = flagpole.Finial(*config['finial'])
    context.flag_pole_group = pg.sprite.Group(context.flag, finial, *poles)


def build_enemies(context):
    """Creates all the enemies and stores them in a list of waves."""
    context.enemy_group_list = []
    for wave in context.level_config['enemy_waves']:
        wave_sprites = []
        for definition in wave:
            enemy_class = ENEMY_TYPES[definition['type']]
            wave_sprites.append(enemy_class(
                x=definition['x'],
                y=definition.get('y', c.GROUND_HEIGHT),
                direction=definition.get('direction', c.LEFT)))
        context.enemy_group_list.append(pg.sprite.Group(*wave_sprites))


def build_mario(context):
    """Places Mario at the beginning of the level"""
    context.mario = mario_component.Mario()
    context.mario.rect.x = (
        context.viewport.x + context.level_config['mario_spawn_x'])
    context.mario.rect.bottom = c.GROUND_HEIGHT


def build_checkpoints(context):
    """Creates invisible checkpoints that when collided will trigger the
    creation of enemies from context.enemy_group_list"""
    checkpoint_sprites = []
    for definition in context.level_config['checkpoints']:
        item = checkpoint.Checkpoint(
            definition['x'],
            definition['name'],
            definition.get('y', 0),
            definition.get('width', 10),
            definition.get('height', 600))
        item.wave = definition.get('wave')
        checkpoint_sprites.append(item)
    context.check_point_group = pg.sprite.Group(*checkpoint_sprites)


def build_spritegroups(context):
    """Sprite groups created for convenience"""
    context.sprites_about_to_die_group = pg.sprite.Group()
    context.shell_group = pg.sprite.Group()
    context.enemy_group = pg.sprite.Group()

    context.ground_step_pipe_group = pg.sprite.Group(
        context.ground_group, context.pipe_group, context.step_group)

    context.mario_and_enemy_group = pg.sprite.Group(
        context.mario, context.enemy_group)
