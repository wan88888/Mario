import os
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')

import pygame as pg

from data import constants as c
from data import levels
from data import setup
from data import tools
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


if __name__ == '__main__':
    unittest.main()
