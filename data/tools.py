import os
import sys

import pygame as pg

from . import constants as c


def project_root():
    """Directory that contains resources/ and data/.

    PyInstaller copies those folders into sys._MEIPASS; a normal
    checkout uses the repository root two levels above this file.
    """
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        return sys._MEIPASS
    return os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))


PROJECT_ROOT = project_root()
RESOURCES_DIR = os.path.join(PROJECT_ROOT, 'resources')

keybinding = {
    'action': pg.K_s,
    'jump': pg.K_a,
    'left': pg.K_LEFT,
    'right': pg.K_RIGHT,
    'down': pg.K_DOWN,
}


def resource_path(*parts):
    """Absolute path to a file or directory under resources/."""
    return os.path.join(RESOURCES_DIR, *parts)


class Control:
    """Game loop, event routing, and state transitions."""

    def __init__(self, caption):
        self.screen = pg.display.get_surface()
        self.done = False
        self.clock = pg.time.Clock()
        self.caption = caption
        self.fps = c.SIM_HZ
        self.show_fps = False
        self.current_time = float(pg.time.get_ticks())
        self.accumulator_ms = 0.0
        self.keys = pg.key.get_pressed()
        self.state_dict = {}
        self.state_name = None
        self.state = None

    def setup_states(self, state_dict, start_state):
        self.state_dict = state_dict
        self.state_name = start_state
        self.state = self.state_dict[self.state_name]

    def simulate_step(self):
        """Advance the active state by one fixed 60 Hz simulation step."""
        if self.state.quit:
            self.done = True
            return
        elif self.state.done:
            self.flip_state()
        self.current_time += c.FIXED_STEP_MS
        self.state.simulate(self.keys, self.current_time)

    def advance_simulation(self, elapsed_ms):
        """Consume wall time using bounded fixed-size simulation steps."""
        self.accumulator_ms += min(elapsed_ms, c.MAX_FRAME_TIME_MS)
        steps = 0
        while (self.accumulator_ms >= c.FIXED_STEP_MS
               and steps < c.MAX_SIM_STEPS
               and not self.done):
            self.simulate_step()
            self.accumulator_ms -= c.FIXED_STEP_MS
            steps += 1

        if steps == c.MAX_SIM_STEPS:
            # Do not carry a multi-frame backlog forever after a long stall.
            self.accumulator_ms %= c.FIXED_STEP_MS
        return steps

    def update(self):
        """Compatibility helper: simulate one step and render once."""
        self.simulate_step()
        if not self.done:
            self.state.render(self.screen)

    def flip_state(self):
        previous, self.state_name = self.state_name, self.state.next
        persist = self.state.cleanup()
        self.state = self.state_dict[self.state_name]
        self.state.startup(self.current_time, persist)
        self.state.previous = previous

    def event_loop(self):
        for event in pg.event.get():
            if event.type == pg.QUIT:
                self.done = True
            elif event.type == pg.KEYDOWN:
                self.keys = pg.key.get_pressed()
                self.toggle_show_fps(event.key)
            elif event.type == pg.KEYUP:
                self.keys = pg.key.get_pressed()
            self.state.get_event(event)

    def toggle_show_fps(self, key):
        if key == pg.K_F5:
            self.show_fps = not self.show_fps
            if not self.show_fps:
                pg.display.set_caption(self.caption)

    def main(self):
        while not self.done:
            elapsed_ms = self.clock.tick(self.fps)
            self.event_loop()
            self.advance_simulation(elapsed_ms)
            if self.done:
                break
            self.state.render(self.screen)
            pg.display.update()
            if self.show_fps:
                fps = self.clock.get_fps()
                pg.display.set_caption(
                    "{} - {:.2f} FPS".format(self.caption, fps))


class _State:
    def __init__(self):
        self.start_time = 0.0
        self.current_time = 0.0
        self.done = False
        self.quit = False
        self.next = None
        self.previous = None
        self.persist = {}

    def get_event(self, event):
        pass

    def startup(self, current_time, persistant):
        self.persist = persistant
        self.start_time = current_time

    def cleanup(self):
        self.done = False
        return self.persist

    def simulate(self, keys, current_time):
        pass

    def render(self, surface):
        pass

    def update(self, surface, keys, current_time):
        """Run one simulation step and draw once for tests/legacy callers."""
        self.simulate(keys, current_time)
        self.render(surface)


def load_all_gfx(directory, colorkey=(255, 0, 255), accept=('.png', '.jpg', '.bmp')):
    graphics = {}
    for pic in os.listdir(directory):
        name, ext = os.path.splitext(pic)
        if ext.lower() in accept:
            img = pg.image.load(os.path.join(directory, pic))
            if img.get_alpha():
                img = img.convert_alpha()
            else:
                img = img.convert()
                img.set_colorkey(colorkey)
            graphics[name] = img
    return graphics


def load_all_music(directory, accept=('.wav', '.mp3', '.ogg', '.midi')):
    songs = {}
    for song in os.listdir(directory):
        name, ext = os.path.splitext(song)
        if ext.lower() in accept:
            songs[name] = os.path.join(directory, song)
    return songs


def load_all_fonts(directory, accept=('.ttf',)):
    return load_all_music(directory, accept)


def load_all_sfx(directory, accept=('.wav', '.mp3', '.ogg', '.midi')):
    effects = {}
    for fx in os.listdir(directory):
        name, ext = os.path.splitext(fx)
        if ext.lower() in accept:
            effects[name] = pg.mixer.Sound(os.path.join(directory, fx))
    return effects
