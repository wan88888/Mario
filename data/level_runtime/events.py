import pygame as pg

from .. import constants as c
from .. import levels
from ..components import castle_flag
from ..components import coin_box


class LevelEvents:
    """Checkpoints, flag pole, death and end-of-level state transitions."""

    def __init__(self, context, hud, sound_manager):
        self.context = context
        self.hud = hud
        self.sound_manager = sound_manager

    def handle_checkpoints(self):
        """Detect if checkpoint collision occurs, delete checkpoint,
        add enemies to the active enemy group"""
        context = self.context
        mario = context.mario
        hit = pg.sprite.spritecollideany(mario, context.check_point_group)
        if not hit:
            return

        hit.kill()

        if hit.wave is not None:
            context.enemy_group.add(context.enemy_group_list[hit.wave])

        if hit.name == 'flagpole':
            mario.state = c.FLAGPOLE
            mario.invincible = False
            mario.flag_pole_right = hit.rect.right
            if mario.rect.bottom < context.flag.rect.y:
                mario.rect.bottom = context.flag.rect.y
            context.flag.state = c.SLIDE_DOWN
            self.hud.create_flag_points()

        elif hit.name == 'castle':
            context.state = c.IN_CASTLE
            mario.kill()
            mario.state = c.STAND
            mario.in_castle = True
            self.hud.overhead_info_display.state = c.FAST_COUNT_DOWN

        elif hit.name == 'secret_mushroom' and mario.y_vel < 0:
            mushroom_box = coin_box.Coin_box(hit.rect.x,
                                             hit.rect.bottom - 40,
                                             '1up_mushroom',
                                             context.powerup_group)
            mushroom_box.start_bump(context.moving_score_list)
            context.coin_box_group.add(mushroom_box)

            mario.y_vel = 7
            mario.rect.y = mushroom_box.rect.bottom
            mario.state = c.FALL

        context.mario_and_enemy_group.add(context.enemy_group)

    def check_if_mario_in_transition_state(self):
        """If mario is in a transition state, the level will be in a FREEZE
        state"""
        context = self.context
        if context.mario.in_transition_state:
            context.set_level_state(c.FROZEN, c)
        elif context.mario.in_transition_state == False:
            if context.state == c.FROZEN:
                context.set_level_state(c.NOT_FROZEN, c)

    def check_flag(self):
        """Adjusts mario's state when the flag is at the bottom"""
        context = self.context
        if (context.flag.state == c.BOTTOM_OF_POLE
                and context.mario.state == c.FLAGPOLE):
            context.mario.set_state_to_bottom_of_pole()

    def check_for_mario_death(self):
        """Restarts the level if Mario is dead"""
        context = self.context
        mario = context.mario
        if mario.rect.y > c.SCREEN_HEIGHT and not mario.in_castle:
            mario.dead = True
            mario.x_vel = 0
            context.state = c.FROZEN
            context.game_info[c.MARIO_DEAD] = True

        if mario.dead:
            self.play_death_song()

    def play_death_song(self):
        context = self.context
        if context.death_timer == 0:
            context.death_timer = context.current_time
        elif (context.current_time - context.death_timer) > 3000:
            self.set_game_info_values()
            context.finish()

    def set_game_info_values(self):
        """Update persistent values after death or level completion."""
        context = self.context
        game_info = context.game_info
        persist = context.persist

        if game_info[c.SCORE] > persist[c.TOP_SCORE]:
            persist[c.TOP_SCORE] = game_info[c.SCORE]

        if context.mario.dead:
            persist[c.LIVES] -= 1

            if persist[c.LIVES] == 0:
                context.request_transition(c.GAME_OVER)
                game_info[c.CAMERA_START_X] = 0
            elif self.hud.overhead_info_display.time == 0:
                context.request_transition(c.TIME_OUT)
            else:
                respawn = context.level_config['respawn']
                if (context.mario.rect.x > respawn['threshold_x']
                        and game_info[c.CAMERA_START_X] == 0):
                    game_info[c.CAMERA_START_X] = respawn['camera_x']
                context.request_transition(c.LOAD_SCREEN)
        else:
            next_level = levels.get_next_level(game_info[c.CURRENT_LEVEL])
            game_info[c.CAMERA_START_X] = 0
            if next_level is None:
                context.request_transition(c.MAIN_MENU)
            else:
                game_info[c.CURRENT_LEVEL] = next_level
                context.request_transition(c.LOAD_SCREEN)

    def check_if_time_out(self):
        """Check if time has run down to 0"""
        context = self.context
        if self.hud.overhead_info_display.time <= 0 \
                and not context.mario.dead \
                and not context.mario.in_castle:
            context.state = c.FROZEN
            context.mario.start_death_jump(context.game_info)

    def check_castle_countdown(self):
        """Raise the castle flag once the end-of-level count down finishes"""
        context = self.context
        if self.hud.overhead_info_display.state == c.END_OF_LEVEL:
            context.state = c.FLAG_AND_FIREWORKS
            context.flag_pole_group.add(castle_flag.Flag(
                *context.level_config['flagpole']['castle_flag']))

    def end_game(self):
        """End the game"""
        context = self.context
        if context.flag_timer == 0:
            context.flag_timer = context.current_time
        elif (context.current_time - context.flag_timer) > 2000:
            self.set_game_info_values()
            self.sound_manager.stop_music()
            context.finish()
