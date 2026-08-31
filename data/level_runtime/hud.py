from .. import constants as c
from ..components import info
from ..components import score


class Hud:
    """Overhead information plus the floating score popups."""

    def __init__(self, context):
        self.context = context
        self.overhead_info_display = info.OverheadInfo(
            context.game_info, c.LEVEL)

    def spawn_score(self, x, y, amount, flag_pole=False, world=True):
        draw_x = x - self.context.viewport.x if world else x
        self.context.moving_score_list.append(
            score.Score(draw_x, y, amount, flag_pole))

    def add_score(self, amount, x, y, world=True):
        self.context.game_info[c.SCORE] += amount
        self.spawn_score(x, y, amount, world=world)

    def update_moving_scores(self):
        context = self.context
        for item in context.moving_score_list:
            item.update(context.moving_score_list, context.game_info)

    def update_scores(self):
        """Advance the popups and the flag pole score while Mario plays."""
        self.update_moving_scores()
        if self.context.flag_score:
            self.context.flag_score.update(None, self.context.game_info)
            self.check_to_add_flag_score()

    def check_to_add_flag_score(self):
        """Adds flag score if at top"""
        if self.context.flag_score.y_vel == 0:
            self.context.game_info[c.SCORE] += self.context.flag_score_total
            self.context.flag_score_total = 0

    def create_flag_points(self):
        """Creates the points that appear when Mario touches the flag pole"""
        context = self.context
        x = context.level_config['flagpole']['score_x']
        y = c.GROUND_HEIGHT - 60
        mario_bottom = context.mario.rect.bottom

        if mario_bottom > (c.GROUND_HEIGHT - 40 - 40):
            total = 100
        elif mario_bottom > (c.GROUND_HEIGHT - 40 - 160):
            total = 400
        elif mario_bottom > (c.GROUND_HEIGHT - 40 - 240):
            total = 800
        elif mario_bottom > (c.GROUND_HEIGHT - 40 - 360):
            total = 2000
        else:
            total = 5000

        context.flag_score = score.Score(x, y, total, True)
        context.flag_score_total = total

    def update_overhead(self, mario=None):
        self.overhead_info_display.update(self.context.game_info, mario)

    def draw_flag_score(self, surface, camera):
        """Draw floating flag-pole scores with the camera offset."""
        flag_score = self.context.flag_score
        if not flag_score:
            return
        for digit in flag_score.digit_list:
            surface.blit(digit.image, camera.to_screen(digit.rect))

    def draw(self, surface):
        self.overhead_info_display.draw(surface)
        for score_item in self.context.moving_score_list:
            score_item.draw(surface)
