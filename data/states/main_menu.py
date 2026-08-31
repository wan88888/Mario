import pygame as pg

from .. import setup, tools
from .. import constants as c
from .. import levels
from .. import graphics
from ..components import info, mario


class Menu(tools._State):
    def __init__(self):
        """Initializes the state"""
        super().__init__()
        persist = {
            c.COIN_TOTAL: 0,
            c.SCORE: 0,
            c.LIVES: 3,
            c.TOP_SCORE: 0,
            c.CURRENT_TIME: 0.0,
            c.LEVEL_STATE: None,
            c.CAMERA_START_X: 0,
            c.MARIO_DEAD: False,
            c.CURRENT_LEVEL: levels.FIRST_LEVEL,
        }
        self.startup(0.0, persist)

    def startup(self, current_time, persist):
        """Called every time the game's state becomes this one."""
        setup.ensure_initialized()
        self.next = c.LOAD_SCREEN
        self.persist = persist
        self.game_info = persist
        self.overhead_info = info.OverheadInfo(self.game_info, c.MAIN_MENU)

        self.sprite_sheet = setup.GFX['title_screen']
        self.setup_background()
        self.setup_mario()
        self.setup_cursor()

    def setup_cursor(self):
        """Creates the mushroom cursor for the single-player start option."""
        self.cursor = pg.sprite.Sprite()
        dest = (220, 358)
        self.cursor.image, self.cursor.rect = self.get_image(
            24, 160, 8, 8, dest, setup.GFX['item_objects'])
        self.cursor.state = c.PLAYER1

    def setup_mario(self):
        """Places Mario on the title screen."""
        self.mario = mario.Mario()
        self.mario.rect.x = 110
        self.mario.rect.bottom = c.GROUND_HEIGHT

    def setup_background(self):
        """Setup the background image to blit"""
        self.background = setup.GFX['level_1']
        self.background_rect = self.background.get_rect()
        self.background = pg.transform.scale(
            self.background,
            (int(self.background_rect.width * c.BACKGROUND_MULTIPLIER),
             int(self.background_rect.height * c.BACKGROUND_MULTIPLIER)))
        self.viewport = setup.SCREEN.get_rect(bottom=setup.SCREEN_RECT.bottom)

        self.image_dict = {}
        self.image_dict['GAME_NAME_BOX'] = self.get_image(
            1, 60, 176, 88, (170, 100), setup.GFX['title_screen'])

    def get_image(self, x, y, width, height, dest, sprite_sheet):
        """Returns images and rects to blit onto the screen"""
        if sprite_sheet == setup.GFX['title_screen']:
            scale, colorkey = c.SIZE_MULTIPLIER, (255, 0, 220)
        else:
            scale, colorkey = 3, c.BLACK
        return graphics.crop_at(
            sprite_sheet, x, y, width, height, dest, scale, colorkey)

    def simulate(self, keys, current_time):
        """Advance menu input and animation state."""
        self.current_time = current_time
        self.game_info[c.CURRENT_TIME] = self.current_time
        self.update_cursor(keys)
        self.overhead_info.update(self.game_info)

    def render(self, surface):
        """Draw the title screen once per visual frame."""
        surface.blit(self.background, self.viewport, self.viewport)
        surface.blit(self.image_dict['GAME_NAME_BOX'][0],
                     self.image_dict['GAME_NAME_BOX'][1])
        surface.blit(self.mario.image, self.mario.rect)
        surface.blit(self.cursor.image, self.cursor.rect)
        self.overhead_info.draw(surface)

    def update_cursor(self, keys):
        """Start the game when the player confirms 1 Player."""
        self.cursor.rect.y = 358
        for key in (pg.K_RETURN, pg.K_a, pg.K_s):
            if keys[key]:
                self.reset_game_info()
                self.done = True
                break

    def reset_game_info(self):
        """Resets the game info in case of a Game Over and restart"""
        self.game_info[c.COIN_TOTAL] = 0
        self.game_info[c.SCORE] = 0
        self.game_info[c.LIVES] = 3
        self.game_info[c.CURRENT_TIME] = 0.0
        self.game_info[c.LEVEL_STATE] = None
        self.game_info[c.CAMERA_START_X] = 0
        self.game_info[c.MARIO_DEAD] = False
        self.game_info[c.CURRENT_LEVEL] = levels.FIRST_LEVEL
        self.persist = self.game_info