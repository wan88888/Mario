import os
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')

import pygame as pg

from data import constants as c
from data import levels
from data import setup
from data import tools
from data.components import mario
from data.states.level import Level


def persist(level_id='1-1'):
    return {
        c.COIN_TOTAL: 0,
        c.SCORE: 0,
        c.LIVES: 3,
        c.TOP_SCORE: 0,
        c.CURRENT_TIME: 0.0,
        c.LEVEL_STATE: None,
        c.CAMERA_START_X: 0,
        c.MARIO_DEAD: False,
        c.CURRENT_LEVEL: level_id,
    }


class CountingState(tools._State):
    def __init__(self):
        super().__init__()
        self.simulation_times = []
        self.render_count = 0

    def simulate(self, keys, current_time):
        self.simulation_times.append(current_time)

    def render(self, surface):
        self.render_count += 1


class FixedTimestepTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        setup.ensure_initialized()

    def make_control(self):
        state = CountingState()
        control = tools.Control('test')
        control.setup_states({'test': state}, 'test')
        control.current_time = 0.0
        return control, state

    def test_accumulator_runs_exact_fixed_steps(self):
        control, state = self.make_control()
        steps = control.advance_simulation(c.FIXED_STEP_MS * 3.5)

        self.assertEqual(steps, 3)
        self.assertEqual(len(state.simulation_times), 3)
        self.assertAlmostEqual(
            state.simulation_times[-1], c.FIXED_STEP_MS * 3)
        self.assertLess(control.accumulator_ms, c.FIXED_STEP_MS)

    def test_accumulator_caps_catch_up_and_drops_backlog(self):
        control, state = self.make_control()
        steps = control.advance_simulation(c.MAX_FRAME_TIME_MS)

        self.assertEqual(steps, c.MAX_SIM_STEPS)
        self.assertEqual(len(state.simulation_times), c.MAX_SIM_STEPS)
        self.assertLess(control.accumulator_ms, c.FIXED_STEP_MS)

    def test_simulation_does_not_render(self):
        control, state = self.make_control()
        control.advance_simulation(c.FIXED_STEP_MS)
        self.assertEqual(state.render_count, 0)

        state.render(control.screen)
        self.assertEqual(state.render_count, 1)


class EnemyWorldCoordinateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        setup.ensure_initialized()

    def test_every_enemy_has_valid_world_x(self):
        for level in levels.LEVELS.values():
            for wave in level['enemy_waves']:
                for definition in wave:
                    self.assertIsInstance(definition['x'], int)
                    self.assertGreaterEqual(definition['x'], 0)

    def test_missing_enemy_x_is_rejected(self):
        bad = dict(levels.LEVELS['1-1'])
        waves = [list(wave) for wave in bad['enemy_waves']]
        waves[0] = [{'type': c.GOOMBA}]
        bad['enemy_waves'] = waves

        with self.assertRaises(levels.LevelConfigError):
            levels.validate_level(bad)

    def test_checkpoint_activation_preserves_authored_x(self):
        state = Level()
        state.startup(0, persist())
        first_checkpoint = next(
            item for item in state.context.check_point_group
            if item.wave == 0)
        expected_positions = [
            enemy.rect.x for enemy in state.context.enemy_group_list[0]]

        state.viewport.x = 2000
        state.mario.rect.x = first_checkpoint.rect.x
        state.mario.rect.y = first_checkpoint.rect.y
        state.events.handle_checkpoints()

        actual_positions = [
            enemy.rect.x for enemy in state.context.enemy_group]
        self.assertEqual(actual_positions, expected_positions)


class RuntimeSubsystemTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        setup.ensure_initialized()

    def test_camera_stays_within_level(self):
        state = Level()
        state.startup(0, persist())
        state.mario.rect.centerx = state.level_rect.right + 100
        state.mario.x_vel = c.MAX_RUN_SPEED
        state.camera.update(state.mario)
        self.assertLessEqual(
            state.viewport.x, state.level_rect.w - state.viewport.w)

    def test_stomping_enemy_scores_and_bounces(self):
        state = Level()
        state.startup(0, persist())
        enemy = next(iter(state.context.enemy_group_list[0]))
        state.context.enemy_group.add(enemy)
        start_score = state.game_info[c.SCORE]
        state.mario.y_vel = 5
        state.mario.rect.bottom = enemy.rect.top + 1

        state.physics.adjust_mario_for_y_enemy_collisions(enemy)

        self.assertEqual(state.game_info[c.SCORE], start_score + 100)
        self.assertEqual(state.mario.state, c.JUMP)
        self.assertEqual(state.mario.y_vel, -7)
        self.assertIn(enemy, state.context.sprites_about_to_die_group)

    def test_ground_collision_stops_fall(self):
        state = Level()
        state.startup(0, persist())
        ground = next(iter(state.context.ground_group))
        state.mario.state = c.FALL
        state.mario.y_vel = 6
        state.mario.rect.bottom = ground.rect.top + 2

        state.physics.adjust_mario_for_y_ground_pipe_collisions(ground)

        self.assertEqual(state.mario.rect.bottom, ground.rect.top)
        self.assertEqual(state.mario.y_vel, 0)
        self.assertEqual(state.mario.state, c.WALK)


class NoKeys:
    def __getitem__(self, key):
        return False


class MarioVisibilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        setup.ensure_initialized()

    @staticmethod
    def advance(player, duration_ms, start=0.0):
        current = start
        game_info = {c.CURRENT_TIME: current}
        keys = NoKeys()
        while current < start + duration_ms:
            current += c.FIXED_STEP_MS
            game_info[c.CURRENT_TIME] = current
            player.update(keys, game_info, [])
        return current

    def test_hurt_blink_never_leaves_a_transparent_frame(self):
        player = mario.Mario()
        player.current_time = 0
        player.become_big()
        player.fire = True
        player.hurt_invincible = True
        player.state = c.WALK

        self.advance(player, 4000)

        alphas = {image.get_alpha()
                  for frames in player.all_images for image in frames}
        self.assertEqual(player.image.get_alpha(), 255)
        self.assertTrue(alphas <= {255, None}, alphas)

    def test_second_fire_flower_still_completes(self):
        player = mario.Mario()
        player.current_time = 0
        player.become_big()

        player.state = c.BIG_TO_FIRE
        end = self.advance(player, 1500)
        self.assertNotEqual(player.state, c.BIG_TO_FIRE)

        player.state = c.BIG_TO_FIRE
        self.advance(player, 1500, end)
        self.assertNotEqual(player.state, c.BIG_TO_FIRE)
        self.assertFalse(player.in_transition_state)

    def test_shrinking_finishes_even_with_a_stale_timer(self):
        player = mario.Mario()
        player.current_time = 0
        player.become_big()
        player.transition_timer = 1
        player.state = c.BIG_TO_SMALL

        self.advance(player, 1500, start=90000)

        self.assertFalse(player.big)
        self.assertFalse(player.in_transition_state)
        self.assertNotEqual(player.state, c.BIG_TO_SMALL)


class MarioHitAndPowerupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        setup.ensure_initialized()

    def test_shell_hit_clears_fire_and_uses_small_frames(self):
        from data.components import enemies as enemy_mod

        state = Level()
        state.startup(0, persist())
        mario_sprite = state.mario
        mario_sprite.become_big()
        mario_sprite.fire = True

        shell = enemy_mod.Koopa(x=mario_sprite.rect.x + 20)
        shell.state = c.SHELL_SLIDE
        shell.direction = c.LEFT
        state.context.shell_group.add(shell)
        state.physics.adjust_mario_for_x_shell_collisions(shell)

        self.assertEqual(mario_sprite.state, c.BIG_TO_SMALL)
        self.assertFalse(mario_sprite.fire)
        self.assertTrue(mario_sprite.in_transition_state)

        keys = NoKeys()
        current = 0.0
        while current < 1500:
            current += c.FIXED_STEP_MS
            state.simulate(keys, current)

        self.assertFalse(mario_sprite.big)
        self.assertFalse(mario_sprite.fire)
        self.assertLess(mario_sprite.image.get_height(), 60)

    def test_landing_on_mushroom_collects_it(self):
        from data.components import powerups

        state = Level()
        state.startup(0, persist())
        mushroom = powerups.Mushroom(
            state.mario.rect.centerx, state.mario.rect.bottom - 20)
        mushroom.state = c.SLIDE
        state.context.powerup_group.add(mushroom)
        state.mario.y_vel = 5
        state.mario.rect.bottom = mushroom.rect.top + 2

        state.physics.check_mario_y_collisions()

        self.assertFalse(mushroom.alive())
        self.assertEqual(state.mario.state, c.SMALL_TO_BIG)

    def test_mushroom_while_already_big_does_not_replay_grow(self):
        from data.components import powerups

        state = Level()
        state.startup(0, persist())
        state.mario.become_big()
        mushroom = powerups.Mushroom(state.mario.rect.centerx, state.mario.rect.y)
        state.context.powerup_group.add(mushroom)
        mushroom.rect.topleft = state.mario.rect.topleft

        state.physics.handle_mario_x_powerup(mushroom)

        self.assertNotEqual(state.mario.state, c.SMALL_TO_BIG)
        self.assertTrue(state.mario.big)
        self.assertFalse(mushroom.alive())


if __name__ == '__main__':
    unittest.main()
