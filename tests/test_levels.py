import os
import sys
import unittest

import pygame as pg


ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')


class LevelDataTests(unittest.TestCase):
    def test_all_levels_validate(self):
        from data import levels
        levels.validate_all_levels()
        self.assertIn('1-1', levels.LEVELS)
        self.assertIn('1-2', levels.LEVELS)

    def test_progression_order(self):
        from data import levels
        self.assertEqual(levels.FIRST_LEVEL, '1-1')
        self.assertEqual(levels.get_next_level('1-1'), '1-2')
        self.assertIsNone(levels.get_next_level('1-2'))

    def test_level_two_is_not_a_copy_of_level_one_terrain(self):
        from data import levels
        level_one = levels.LEVELS['1-1']
        level_two = levels.LEVELS['1-2']
        self.assertEqual(level_two['background'], 'generated')
        self.assertNotEqual(level_one['ground'], level_two['ground'])
        self.assertNotEqual(level_one['pipes'], level_two['pipes'])
        self.assertNotEqual(
            level_one['flagpole']['flag'], level_two['flagpole']['flag'])

    def test_json_ground_token_expands_to_ground_height(self):
        from data import constants as c
        from data import levels
        for rect in levels.LEVELS['1-1']['ground']:
            self.assertEqual(rect[1], c.GROUND_HEIGHT)

    def test_invalid_wave_is_rejected(self):
        from data import levels
        from data.levels import LevelConfigError

        bad = dict(levels.LEVELS['1-1'])
        bad = {**bad, 'id': 'bad', 'checkpoints': [
            {'x': 10, 'name': 'flagpole'},
            {'x': 20, 'name': 'castle'},
            {'x': 5, 'name': 'broken', 'wave': 99},
        ]}
        with self.assertRaises(LevelConfigError):
            levels.validate_level(bad)


class GameFlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from data import setup
        setup.ensure_initialized()

    def _persist(self, level_id='1-1', lives=3):
        from data import constants as c
        return {
            c.COIN_TOTAL: 0,
            c.SCORE: 0,
            c.LIVES: lives,
            c.TOP_SCORE: 0,
            c.CURRENT_TIME: 0.0,
            c.LEVEL_STATE: None,
            c.CAMERA_START_X: 0,
            c.MARIO_DEAD: False,
            c.CURRENT_LEVEL: level_id,
        }

    def test_both_levels_start(self):
        from data import constants as c
        from data.states.level import Level

        for level_id in ('1-1', '1-2'):
            state = Level()
            state.startup(0, self._persist(level_id))
            self.assertEqual(state.level_config['id'], level_id)
            self.assertGreater(state.level_rect.width, c.SCREEN_WIDTH)
            state.update(pg.display.get_surface(), pg.key.get_pressed(), 16)

    def test_clear_advances_or_returns_to_menu(self):
        from data import constants as c
        from data.states.level import Level

        state = Level()
        state.startup(0, self._persist('1-1'))
        state.mario.dead = False
        state.set_game_info_values()
        self.assertEqual(state.next, c.LOAD_SCREEN)
        self.assertEqual(state.persist[c.CURRENT_LEVEL], '1-2')

        state = Level()
        state.startup(0, self._persist('1-2'))
        state.mario.dead = False
        state.set_game_info_values()
        self.assertEqual(state.next, c.MAIN_MENU)

    def test_death_retries_current_level(self):
        from data import constants as c
        from data.states.level import Level

        state = Level()
        state.startup(0, self._persist('1-2', lives=3))
        state.mario.dead = True
        state.overhead_info_display.time = 200
        state.set_game_info_values()
        self.assertEqual(state.next, c.LOAD_SCREEN)
        self.assertEqual(state.persist[c.CURRENT_LEVEL], '1-2')
        self.assertEqual(state.persist[c.LIVES], 2)

    def test_load_screen_routes_to_level_state(self):
        from data import constants as c
        from data.states.load_screen import LoadScreen

        screen = LoadScreen()
        screen.startup(0, self._persist('1-2'))
        self.assertEqual(screen.next, c.LEVEL)


class PhysicsConstantTests(unittest.TestCase):
    def test_run_is_faster_but_bounded(self):
        from data import constants as c
        self.assertLess(c.MAX_WALK_SPEED, c.MAX_RUN_SPEED)
        self.assertLess(c.MAX_RUN_SPEED, 20)
        self.assertLess(c.RUN_ACCEL, 1)
        self.assertEqual(c.BACKGROUND_MULTIPLER, c.BACKGROUND_MULTIPLIER)


class GraphicsHelperTests(unittest.TestCase):
    def test_crop_sheet_keys_and_scales(self):
        from data import graphics
        from data import constants as c

        sheet = pg.Surface((16, 16))
        sheet.fill((0, 255, 0))
        sheet.set_at((0, 0), c.BLACK)
        image = graphics.crop_sheet(sheet, 0, 0, 8, 8, scale=2)
        self.assertEqual(image.get_size(), (16, 16))

    def test_mario_palette_lengths(self):
        from data import setup
        from data.components import mario

        setup.ensure_initialized()
        player = mario.Mario()
        self.assertEqual(len(player.right_small_normal_frames), 11)
        self.assertEqual(len(player.left_small_normal_frames), 11)
        self.assertEqual(len(player.right_small_green_frames), 6)
        self.assertEqual(len(player.right_big_normal_frames), 11)
        self.assertEqual(len(player.right_big_green_frames), 8)
        self.assertEqual(len(player.right_fire_frames), 11)

    def test_level_score_helper_offsets_by_camera(self):
        from data import constants as c
        from data.states.level import Level

        state = Level()
        state.startup(0, {
            c.COIN_TOTAL: 0,
            c.SCORE: 0,
            c.LIVES: 3,
            c.TOP_SCORE: 0,
            c.CURRENT_TIME: 0.0,
            c.LEVEL_STATE: None,
            c.CAMERA_START_X: 0,
            c.MARIO_DEAD: False,
            c.CURRENT_LEVEL: '1-1',
        })
        state.viewport.x = 100
        state.add_score(200, 150, 40)
        self.assertEqual(state.game_info[c.SCORE], 200)
        self.assertEqual(state.moving_score_list[-1].x, 50)


if __name__ == '__main__':
    unittest.main()
