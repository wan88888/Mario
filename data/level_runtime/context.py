class LevelContext:
    """Mutable runtime data shared by level subsystems.

    The object intentionally accepts attributes created by the loader.  Pygame
    groups and sprites have different lifetimes, so forcing optional dataclass
    fields for every group would make the lifecycle harder to see.
    """

    def __init__(self, game_info, level_config, current_time):
        self.game_info = game_info
        self.persist = game_info
        self.level_config = level_config
        self.current_time = current_time
        self.state = None
        self.death_timer = 0
        self.flag_timer = 0
        self.flag_score = None
        self.flag_score_total = 0
        self.moving_score_list = []
        self.last_x_position = 0
        self.done = False
        self.next_state = None

    def set_level_state(self, state, constants):
        self.state = state
        self.game_info[constants.LEVEL_STATE] = state

    def request_transition(self, next_state):
        """Ask the owning state to hand control to another game state."""
        self.next_state = next_state

    def finish(self):
        self.done = True
