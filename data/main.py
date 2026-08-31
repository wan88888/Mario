from . import setup, tools
from . import levels
from .states import main_menu, load_screen, level
from . import constants as c


def main():
    """Initialize resources and run the state machine."""
    setup.ensure_initialized()
    levels.validate_all_levels()

    run_it = tools.Control(setup.ORIGINAL_CAPTION)
    state_dict = {
        c.MAIN_MENU: main_menu.Menu(),
        c.LOAD_SCREEN: load_screen.LoadScreen(),
        c.TIME_OUT: load_screen.TimeOut(),
        c.GAME_OVER: load_screen.GameOver(),
        c.LEVEL: level.Level(),
    }

    run_it.setup_states(state_dict, c.MAIN_MENU)
    run_it.main()
