from .. import setup, tools
from .. import constants as c
from .. import game_sound
from ..components import info


class LoadScreen(tools._State):
    def __init__(self):
        super().__init__()

    def startup(self, current_time, persist):
        setup.ensure_initialized()
        self.start_time = current_time
        self.persist = persist
        self.game_info = self.persist
        self.next = self.set_next_state()

        info_state = self.set_overhead_info_state()

        self.overhead_info = info.OverheadInfo(self.game_info, info_state)
        self.sound_manager = game_sound.Sound(self.overhead_info)

    def set_next_state(self):
        """Always enter the shared configurable level state."""
        return c.LEVEL

    def set_overhead_info_state(self):
        """sets the state to send to the overhead info object"""
        return c.LOAD_SCREEN

    def simulate(self, keys, current_time):
        """Advance the loading-screen timeline."""
        self.current_time = current_time
        elapsed = current_time - self.start_time
        if elapsed < 2400:
            self.overhead_info.update(self.game_info)
        elif elapsed >= 2635:
            self.done = True

    def render(self, surface):
        elapsed = self.current_time - self.start_time
        if elapsed < 2400:
            surface.fill(c.BLACK)
            self.overhead_info.draw(surface)
        elif elapsed < 2600:
            surface.fill(c.BLACK)
        elif elapsed < 2635:
            surface.fill((106, 150, 252))


class GameOver(LoadScreen):
    """A loading screen with Game Over"""

    def set_next_state(self):
        return c.MAIN_MENU

    def set_overhead_info_state(self):
        return c.GAME_OVER

    def simulate(self, keys, current_time):
        self.current_time = current_time
        self.sound_manager.update(self.persist, None)
        elapsed = self.current_time - self.start_time
        if elapsed < 7000:
            self.overhead_info.update(self.game_info)
        elif elapsed >= 7235:
            self.done = True

    def render(self, surface):
        elapsed = self.current_time - self.start_time
        if elapsed < 7000:
            surface.fill(c.BLACK)
            self.overhead_info.draw(surface)
        elif elapsed < 7200:
            surface.fill(c.BLACK)
        elif elapsed < 7235:
            surface.fill((106, 150, 252))


class TimeOut(LoadScreen):
    """Loading Screen with Time Out"""

    def set_next_state(self):
        if self.persist[c.LIVES] == 0:
            return c.GAME_OVER
        return c.LOAD_SCREEN

    def set_overhead_info_state(self):
        return c.TIME_OUT

    def simulate(self, keys, current_time):
        self.current_time = current_time
        if (self.current_time - self.start_time) < 2400:
            self.overhead_info.update(self.game_info)
        else:
            self.done = True

    def render(self, surface):
        if (self.current_time - self.start_time) < 2400:
            surface.fill(c.BLACK)
            self.overhead_info.draw(surface)
