from .. import setup, tools
from .. import constants as c
from .. import game_sound
from .. import levels
from ..level_runtime import camera as camera_module
from ..level_runtime import events as events_module
from ..level_runtime import hud as hud_module
from ..level_runtime import loader
from ..level_runtime import physics as physics_module
from ..level_runtime.context import LevelContext


class Level(tools._State):
    """Generic playable stage loaded from level config data.

    The state only wires the runtime collaborators together and drives the
    update order.  All of the behaviour lives in data/level_runtime.
    """

    def startup(self, current_time, persist):
        """Called when the State object is created"""
        setup.ensure_initialized()
        self.persist = persist
        level_config = levels.get_level(
            persist.get(c.CURRENT_LEVEL, levels.FIRST_LEVEL))

        self.context = LevelContext(persist, level_config, current_time)
        persist[c.CURRENT_LEVEL] = level_config['id']
        persist[c.CURRENT_TIME] = current_time
        persist[c.MARIO_DEAD] = False
        self.context.set_level_state(c.NOT_FROZEN, c)

        self.camera = camera_module.Camera(self.context)
        self.hud = hud_module.Hud(self.context)
        self.sound_manager = game_sound.Sound(self.hud.overhead_info_display)
        loader.build_level(self.context)
        self.physics = physics_module.Physics(self.context, self.hud)
        self.events = events_module.LevelEvents(
            self.context, self.hud, self.sound_manager)

    @property
    def game_info(self):
        return self.context.game_info

    @property
    def level_config(self):
        return self.context.level_config

    @property
    def state(self):
        """FROZEN, NOT_FROZEN, IN_CASTLE or FLAG_AND_FIREWORKS."""
        return self.context.state

    @property
    def mario(self):
        return self.context.mario

    @property
    def moving_score_list(self):
        return self.context.moving_score_list

    @property
    def overhead_info_display(self):
        return self.hud.overhead_info_display

    @property
    def viewport(self):
        return self.camera.viewport

    @property
    def level_rect(self):
        return self.camera.level_rect

    def simulate(self, keys, current_time):
        """Advance level logic by one fixed simulation step."""
        self.current_time = self.context.current_time = current_time
        self.context.game_info[c.CURRENT_TIME] = current_time
        self.handle_states(keys)
        self.events.check_if_time_out()
        self.sound_manager.update(self.context.game_info, self.context.mario)
        self.sync_transitions()

    def render(self, surface):
        """Draw the latest simulated level state once."""
        self.blit_everything(surface)

    def handle_states(self, keys):
        """If the level is in a FROZEN state, only mario will update"""
        state = self.context.state
        if state == c.FROZEN:
            self.update_during_transition_state(keys)
        elif state == c.NOT_FROZEN:
            self.update_all_sprites(keys)
        elif state == c.IN_CASTLE:
            self.update_while_in_castle()
        elif state == c.FLAG_AND_FIREWORKS:
            self.update_flag_and_fireworks()

    def update_during_transition_state(self, keys):
        """Updates mario in a transition state (like becoming big, small,
         or dies). Checks if he leaves the transition state or dies to
         change the level state back"""
        context = self.context
        context.mario.update(keys, context.game_info, context.powerup_group)
        self.hud.update_scores()
        context.coin_box_group.update(context.game_info)
        context.flag_pole_group.update(context.game_info)
        self.events.check_if_mario_in_transition_state()
        self.events.check_flag()
        self.events.check_for_mario_death()
        self.hud.update_overhead(context.mario)

    def update_all_sprites(self, keys):
        """Updates the location of all sprites on the screen."""
        context = self.context
        context.mario.update(keys, context.game_info, context.powerup_group)
        self.hud.update_scores()
        context.flag_pole_group.update()
        self.events.handle_checkpoints()
        context.enemy_group.update(context.game_info)
        context.sprites_about_to_die_group.update(
            context.game_info, context.viewport)
        context.shell_group.update(context.game_info)
        context.brick_group.update()
        context.coin_box_group.update(context.game_info)
        context.powerup_group.update(context.game_info, context.viewport)
        context.coin_group.update(context.game_info, context.viewport)
        context.brick_pieces_group.update()
        self.physics.adjust_sprite_positions()
        self.events.check_if_mario_in_transition_state()
        self.events.check_for_mario_death()
        self.camera.update(context.mario)
        self.hud.update_overhead(context.mario)

    def update_while_in_castle(self):
        """Updates while Mario is in castle at the end of the level"""
        self.hud.update_moving_scores()
        self.hud.update_overhead()
        self.events.check_castle_countdown()

    def update_flag_and_fireworks(self):
        """Updates the level for the fireworks and castle flag"""
        self.hud.update_moving_scores()
        self.hud.update_overhead()
        self.context.flag_pole_group.update()
        self.events.end_game()

    def blit_everything(self, surface):
        """Draw only the visible viewport, avoiding a full-level surface."""
        self.camera.draw_background(surface)
        self.hud.draw_flag_score(surface, self.camera)
        self.camera.draw_world(surface)
        self.hud.draw(surface)

    def add_score(self, amount, x, y, world=True):
        self.hud.add_score(amount, x, y, world)

    def set_game_info_values(self):
        """Update persistent values after death or level completion."""
        self.events.set_game_info_values()
        self.sync_transitions()

    def sync_transitions(self):
        """Copy transition requests made by the subsystems onto the state."""
        if self.context.next_state is not None:
            self.next = self.context.next_state
        if self.context.done:
            self.done = True
