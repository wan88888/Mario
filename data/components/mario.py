import pygame as pg
from .. import setup, tools
from .. import constants as c
from .. import graphics
from . import powerups


def _small_walk_boxes(y, walk3_width=15):
    return (
        (178, y, 12, 16),
        (80, y, 15, 16),
        (96, y, 16, 16),
        (112, y, walk3_width, 16),
        (144, y, 16, 16),
        (130, y, 14, 16),
    )


def _big_body_boxes(y):
    return (
        (176, y, 16, 32),
        (81, y, 16, 32),
        (97, y, 15, 32),
        (113, y, 15, 32),
        (144, y, 16, 32),
        (128, y, 16, 32),
        (336, y, 16, 32),
        (160, y + 10, 16, 22),
    )


# Grow animation: (start_ms, end_ms, pose). Last band finishes the transition.
_GROW_TIMELINE = (
    (135, 200, 'middle'),
    (200, 365, 'small'),
    (365, 430, 'middle'),
    (430, 495, 'small'),
    (495, 560, 'middle'),
    (560, 625, 'big'),
    (625, 690, 'small'),
    (690, 755, 'middle'),
    (755, 820, 'big'),
    (820, 885, 'small'),
    (885, 950, 'big'),
)

# Fire flash after the 65–130ms special band: (elapsed_end, frame_index, done).
_FIRE_TIMELINE = (
    (195, 1, False),
    (260, 2, False),
    (325, 3, False),
    (390, 0, False),
    (455, 1, False),
    (520, 2, False),
    (585, 3, False),
    (650, 0, False),
    (715, 1, False),
    (780, 2, False),
    (845, 3, False),
    (910, 0, False),
    (975, 1, False),
    (1040, 2, True),
)

# Shrink: (elapsed_end, frame_index, done). Last band skips the blink flicker.
_SHRINK_TIMELINE = (
    (265, 0, False),
    (330, 1, False),
    (395, 2, False),
    (460, 1, False),
    (525, 2, False),
    (590, 1, False),
    (655, 2, False),
    (720, 1, False),
    (785, 2, False),
    (850, 1, False),
    (915, 2, True),
)

_ANIMATION_LOCKED_STATES = frozenset((
    c.DEATH_JUMP, c.SMALL_TO_BIG, c.BIG_TO_FIRE,
    c.BIG_TO_SMALL, c.FLAGPOLE, c.BOTTOM_OF_POLE,
))


class Mario(pg.sprite.Sprite):
    def __init__(self):
        pg.sprite.Sprite.__init__(self)
        self.sprite_sheet = setup.GFX['mario_bros']

        self.setup_timers()
        self.setup_state_booleans()
        self.setup_forces()
        self.setup_counters()
        self.load_images_from_sheet()

        self.state = c.WALK
        self.image = self.right_frames[self.frame_index]
        self.rect = self.image.get_rect()
        self.mask = pg.mask.from_surface(self.image)

        self.key_timer = 0
        self._state_handlers = {
            c.STAND: self.standing,
            c.WALK: self.walking,
            c.JUMP: self.jumping,
            c.FALL: self.falling,
            c.DEATH_JUMP: self.jumping_to_death,
            c.SMALL_TO_BIG: self.changing_to_big,
            c.BIG_TO_FIRE: self.changing_to_fire,
            c.BIG_TO_SMALL: self.changing_to_small,
            c.FLAGPOLE: self.flag_pole_sliding,
            c.BOTTOM_OF_POLE: self.sitting_at_bottom_of_pole,
            c.WALKING_TO_CASTLE: self.walking_to_castle,
            c.END_OF_LEVEL_FALL: self.falling_at_end_of_level,
        }
        # Timers a state owns. They restart on entry so a leftover value from
        # an interrupted transition cannot stall the next one.
        self._entry_timers = {
            c.SMALL_TO_BIG: ('transition_timer',),
            c.BIG_TO_FIRE: ('fire_transition_timer',),
            c.BIG_TO_SMALL: ('transition_timer', 'hurt_invisible_timer'),
            c.DEATH_JUMP: ('death_timer',),
            c.FLAGPOLE: ('flag_pole_timer',),
            c.BOTTOM_OF_POLE: ('flag_pole_timer',),
        }
        self._last_state = self.state

    def setup_timers(self):
        """Sets up timers for animations"""
        self.walking_timer = 0
        self.invincible_animation_timer = 0
        self.invincible_start_timer = 0
        self.fire_transition_timer = 0
        self.death_timer = 0
        self.transition_timer = 0
        self.last_fireball_time = 0
        self.hurt_invisible_timer = 0
        self.hurt_invisible_timer2 = 0
        self.flag_pole_timer = 0

    def setup_state_booleans(self):
        """Sets up booleans that affect Mario's behavior"""
        self.facing_right = True
        self.allow_jump = True
        self.dead = False
        self.invincible = False
        self.big = False
        self.fire = False
        self.allow_fireball = True
        self.in_transition_state = False
        self.hurt_invincible = False
        self.in_castle = False
        self.crouching = False
        self.losing_invincibility = False

    def setup_forces(self):
        """Sets up forces that affect Mario's velocity"""
        self.x_vel = 0
        self.y_vel = 0
        self.max_x_vel = c.MAX_WALK_SPEED
        self.max_y_vel = c.MAX_Y_VEL
        self.x_accel = c.WALK_ACCEL
        self.jump_vel = c.JUMP_VEL
        self.gravity = c.GRAVITY

    def setup_counters(self):
        """These keep track of various total for important values"""
        self.frame_index = 0
        self.invincible_index = 0
        self.fire_transition_index = 0
        self.fireball_count = 0
        self.flag_pole_right = 0

    def load_images_from_sheet(self):
        """Load facing pairs from crop tables on the Mario sheet."""
        small_normal_extra = (
            (160, 32, 15, 16),
            (320, 8, 16, 24),
            (241, 33, 16, 16),
            (194, 32, 12, 16),
            (210, 33, 12, 16),
        )
        big_normal_extra = (
            (272, 2, 16, 29),
            (193, 2, 16, 30),
            (209, 2, 16, 29),
        )
        fire_extra = (
            (0, 0, 0, 0),
            (193, 50, 16, 29),
            (209, 50, 16, 29),
        )

        palettes = {
            'small_normal': _small_walk_boxes(32, 16) + small_normal_extra,
            'small_green': _small_walk_boxes(224),
            'small_red': _small_walk_boxes(272),
            'small_black': _small_walk_boxes(176),
            'big_normal': _big_body_boxes(0) + big_normal_extra,
            'big_green': _big_body_boxes(192),
            'big_red': _big_body_boxes(240),
            'big_black': _big_body_boxes(144),
            'fire': _big_body_boxes(48) + fire_extra,
        }

        pairs = {
            name: self._facing_pair(boxes)
            for name, boxes in palettes.items()
        }

        self.right_small_normal_frames, self.left_small_normal_frames = pairs['small_normal']
        self.right_small_green_frames, self.left_small_green_frames = pairs['small_green']
        self.right_small_red_frames, self.left_small_red_frames = pairs['small_red']
        self.right_small_black_frames, self.left_small_black_frames = pairs['small_black']
        self.right_big_normal_frames, self.left_big_normal_frames = pairs['big_normal']
        self.right_big_green_frames, self.left_big_green_frames = pairs['big_green']
        self.right_big_red_frames, self.left_big_red_frames = pairs['big_red']
        self.right_big_black_frames, self.left_big_black_frames = pairs['big_black']
        self.right_fire_frames, self.left_fire_frames = pairs['fire']

        self.normal_small_frames = [
            self.right_small_normal_frames, self.left_small_normal_frames]
        self.green_small_frames = [
            self.right_small_green_frames, self.left_small_green_frames]
        self.red_small_frames = [
            self.right_small_red_frames, self.left_small_red_frames]
        self.black_small_frames = [
            self.right_small_black_frames, self.left_small_black_frames]
        self.invincible_small_frames_list = [
            self.normal_small_frames, self.green_small_frames,
            self.red_small_frames, self.black_small_frames]

        self.normal_big_frames = [
            self.right_big_normal_frames, self.left_big_normal_frames]
        self.green_big_frames = [
            self.right_big_green_frames, self.left_big_green_frames]
        self.red_big_frames = [
            self.right_big_red_frames, self.left_big_red_frames]
        self.black_big_frames = [
            self.right_big_black_frames, self.left_big_black_frames]
        self.fire_frames = [self.right_fire_frames, self.left_fire_frames]
        self.invincible_big_frames_list = [
            self.normal_big_frames, self.green_big_frames,
            self.red_big_frames, self.black_big_frames]

        self.all_images = [
            self.right_big_normal_frames, self.right_big_black_frames,
            self.right_big_red_frames, self.right_big_green_frames,
            self.right_small_normal_frames, self.right_small_green_frames,
            self.right_small_red_frames, self.right_small_black_frames,
            self.left_big_normal_frames, self.left_big_black_frames,
            self.left_big_red_frames, self.left_big_green_frames,
            self.left_small_normal_frames, self.left_small_red_frames,
            self.left_small_green_frames, self.left_small_black_frames,
            self.right_fire_frames, self.left_fire_frames]

        self.right_frames = self.normal_small_frames[0]
        self.left_frames = self.normal_small_frames[1]

    def _facing_pair(self, boxes):
        right = graphics.crop_frames(self.sprite_sheet, boxes)
        return right, graphics.flip_frames(right)

    def get_image(self, x, y, width, height):
        return graphics.crop_sheet(self.sprite_sheet, x, y, width, height)

    def _key(self, keys, name):
        return keys[tools.keybinding[name]]

    def _facing(self, right_frames, left_frames):
        return right_frames if self.facing_right else left_frames

    def _anchor_image(self, image, centerx=False):
        bottom = self.rect.bottom
        x = self.rect.centerx if centerx else self.rect.x
        self.rect = image.get_rect()
        self.rect.bottom = bottom
        if centerx:
            self.rect.centerx = x
        else:
            self.rect.x = x

    def _elapsed_since(self, attr):
        started = getattr(self, attr)
        if started == 0:
            setattr(self, attr, self.current_time)
            return None
        return self.current_time - started

    def _try_shoot_fireball(self, keys, fire_group):
        if self._key(keys, 'action') and self.fire and self.allow_fireball:
            self.shoot_fireball(fire_group)

    def _steer_air(self, keys):
        if self._key(keys, 'left'):
            if self.x_vel > -self.max_x_vel:
                self.x_vel -= self.x_accel
        elif self._key(keys, 'right'):
            if self.x_vel < self.max_x_vel:
                self.x_vel += self.x_accel

    def _play_jump_sound(self):
        setup.SFX['big_jump' if self.big else 'small_jump'].play()

    def update(self, keys, game_info, fire_group):
        """Updates Mario's states and animations once per frame"""
        self.current_time = game_info[c.CURRENT_TIME]
        self.handle_state(keys, fire_group)
        self.check_for_special_state()
        self.animation()

    def handle_state(self, keys, fire_group):
        """Dispatch to the handler for the current movement/transition state."""
        if self.state != self._last_state:
            for timer in self._entry_timers.get(self.state, ()):
                setattr(self, timer, 0)
            self._last_state = self.state
        self._state_handlers[self.state](keys, fire_group)

    def standing(self, keys, fire_group):
        """This function is called if Mario is standing still"""
        self.check_to_allow_jump(keys)
        self.check_to_allow_fireball(keys)

        self.frame_index = 0
        self.x_vel = 0
        self.y_vel = 0

        self._try_shoot_fireball(keys, fire_group)

        if self._key(keys, 'down'):
            self.crouching = True

        if self._key(keys, 'left'):
            self.facing_right = False
            self.get_out_of_crouch()
            self.state = c.WALK
        elif self._key(keys, 'right'):
            self.facing_right = True
            self.get_out_of_crouch()
            self.state = c.WALK
        elif self._key(keys, 'jump') and self.allow_jump:
            self._play_jump_sound()
            self.state = c.JUMP
            self.y_vel = c.JUMP_VEL
        else:
            self.state = c.STAND

        if not self._key(keys, 'down'):
            self.get_out_of_crouch()

    def get_out_of_crouch(self):
        """Get out of crouch"""
        self._anchor_image(self._facing(self.right_frames, self.left_frames)[0])
        self.crouching = False

    def check_to_allow_jump(self, keys):
        """Check to allow Mario to jump"""
        if not self._key(keys, 'jump'):
            self.allow_jump = True

    def check_to_allow_fireball(self, keys):
        """Check to allow the shooting of a fireball"""
        if not self._key(keys, 'action'):
            self.allow_fireball = True

    def shoot_fireball(self, powerup_group):
        """Shoots fireball, allowing no more than two to exist at once"""
        setup.SFX['fireball'].play()
        self.fireball_count = self.count_number_of_fireballs(powerup_group)

        if (self.current_time - self.last_fireball_time) > 200:
            if self.fireball_count < 2:
                self.allow_fireball = False
                powerup_group.add(
                    powerups.FireBall(self.rect.right, self.rect.y, self.facing_right))
                self.last_fireball_time = self.current_time

                self.frame_index = 6
                self.image = self._facing(self.right_frames, self.left_frames)[
                    self.frame_index]

    def count_number_of_fireballs(self, powerup_group):
        """Count number of fireballs that exist in the level"""
        return sum(1 for powerup in powerup_group if powerup.name == c.FIREBALL)

    def walking(self, keys, fire_group):
        """This function is called when Mario is in a walking state
        It changes the frame, checks for holding down the run button,
        checks for a jump, then adjusts the state if necessary"""

        self.check_to_allow_jump(keys)
        self.check_to_allow_fireball(keys)

        if self.frame_index == 0:
            self.frame_index += 1
            self.walking_timer = self.current_time
        elif (self.current_time - self.walking_timer >
                self.calculate_animation_speed()):
            self.frame_index = self.frame_index + 1 if self.frame_index < 3 else 1
            self.walking_timer = self.current_time

        running = self._key(keys, 'action')
        if running:
            self.max_x_vel = c.MAX_RUN_SPEED
            self.x_accel = c.RUN_ACCEL
            if self.fire and self.allow_fireball:
                self.shoot_fireball(fire_group)
        else:
            self.max_x_vel = c.MAX_WALK_SPEED
            self.x_accel = c.WALK_ACCEL

        if self._key(keys, 'jump') and self.allow_jump:
            self._play_jump_sound()
            self.state = c.JUMP
            self.y_vel = c.JUMP_VEL - .5 if abs(self.x_vel) > 4.5 else c.JUMP_VEL

        if self._key(keys, 'left'):
            self.get_out_of_crouch()
            self.facing_right = False
            if self.x_vel > 0:
                self.frame_index = 5
                self.x_accel = c.SMALL_TURNAROUND
            else:
                self.x_accel = c.RUN_ACCEL if running else c.WALK_ACCEL

            if self.x_vel > -self.max_x_vel:
                self.x_vel -= self.x_accel
                if self.x_vel > -0.5:
                    self.x_vel = -0.5
            elif self.x_vel < -self.max_x_vel:
                self.x_vel += self.x_accel

        elif self._key(keys, 'right'):
            self.get_out_of_crouch()
            self.facing_right = True
            if self.x_vel < 0:
                self.frame_index = 5
                self.x_accel = c.SMALL_TURNAROUND
            else:
                self.x_accel = c.RUN_ACCEL if running else c.WALK_ACCEL

            if self.x_vel < self.max_x_vel:
                self.x_vel += self.x_accel
                if self.x_vel < 0.5:
                    self.x_vel = 0.5
            elif self.x_vel > self.max_x_vel:
                self.x_vel -= self.x_accel

        else:
            slowing = self.x_vel > 0 if self.facing_right else self.x_vel < 0
            if slowing:
                self.x_vel -= self.x_accel if self.facing_right else -self.x_accel
            else:
                self.x_vel = 0
                self.state = c.STAND

    def calculate_animation_speed(self):
        """Used to make walking animation speed be in relation to
        Mario's x-vel"""
        return 130 - abs(self.x_vel) * 13

    def jumping(self, keys, fire_group):
        """Called when Mario is in a JUMP state."""
        self.allow_jump = False
        self.frame_index = 4
        self.gravity = c.JUMP_GRAVITY
        self.y_vel += self.gravity
        self.check_to_allow_fireball(keys)

        if self.y_vel >= 0 and self.y_vel < self.max_y_vel:
            self.gravity = c.GRAVITY
            self.state = c.FALL

        self._steer_air(keys)

        if not self._key(keys, 'jump'):
            self.gravity = c.GRAVITY
            self.state = c.FALL

        self._try_shoot_fireball(keys, fire_group)

    def falling(self, keys, fire_group):
        """Called when Mario is in a FALL state"""
        self.check_to_allow_fireball(keys)
        if self.y_vel < c.MAX_Y_VEL:
            self.y_vel += self.gravity

        self._steer_air(keys)
        self._try_shoot_fireball(keys, fire_group)

    def jumping_to_death(self, keys=None, fire_group=None):
        """Called when Mario is in a DEATH_JUMP state"""
        elapsed = self._elapsed_since('death_timer')
        if elapsed is not None and elapsed > 500:
            self.rect.y += self.y_vel
            self.y_vel += self.gravity

    def start_death_jump(self, game_info):
        """Used to put Mario in a DEATH_JUMP state"""
        self.dead = True
        game_info[c.MARIO_DEAD] = True
        self.y_vel = -11
        self.gravity = .5
        self.frame_index = 6
        self.image = self.right_frames[self.frame_index]
        self.state = c.DEATH_JUMP
        self.in_transition_state = True

    def changing_to_big(self, keys=None, fire_group=None):
        """Changes Mario's image attribute based on time while
        transitioning to big"""
        self.in_transition_state = True
        elapsed = self._elapsed_since('transition_timer')
        if elapsed is None:
            return

        poses = {
            'middle': self.set_mario_to_middle_image,
            'small': self.set_mario_to_small_image,
            'big': self.set_mario_to_big_image,
        }
        for start, end, pose in _GROW_TIMELINE:
            if start <= elapsed < end:
                poses[pose]()
                if end == _GROW_TIMELINE[-1][1]:
                    self._finish_growing()
                return

        if elapsed >= _GROW_TIMELINE[-1][1]:
            self.set_mario_to_big_image()
            self._finish_growing()

    def _finish_growing(self):
        self.state = c.WALK
        self.in_transition_state = False
        self.transition_timer = 0
        self.become_big()
        self.restore_visibility()

    def set_mario_to_middle_image(self):
        """During a change from small to big, sets mario's image to the
        transition/middle size"""
        self._anchor_image(self._facing(*self.normal_small_frames)[7], centerx=True)

    def set_mario_to_small_image(self):
        """During a change from small to big, sets mario's image to small"""
        self._anchor_image(self._facing(*self.normal_small_frames)[0], centerx=True)

    def set_mario_to_big_image(self):
        """During a change from small to big, sets mario's image to big"""
        self._anchor_image(self._facing(*self.normal_big_frames)[0], centerx=True)

    def become_big(self):
        self.big = True
        self.right_frames = self.right_big_normal_frames
        self.left_frames = self.left_big_normal_frames
        self._anchor_image(self.right_frames[0])

    def changing_to_fire(self, keys=None, fire_group=None):
        """Called when Mario is in a BIG_TO_FIRE state (i.e. when
        he obtains a fire flower"""
        self.in_transition_state = True
        frames = [
            self._facing(self.right_fire_frames, self.left_fire_frames)[3],
            self._facing(self.right_big_green_frames, self.left_big_green_frames)[3],
            self._facing(self.right_big_red_frames, self.left_big_red_frames)[3],
            self._facing(self.right_big_black_frames, self.left_big_black_frames)[3],
        ]

        elapsed = self._elapsed_since('fire_transition_timer')
        if elapsed is None:
            return
        if 65 < elapsed < 130:
            self.image = frames[0]
            return
        for end, index, done in _FIRE_TIMELINE:
            if elapsed < end:
                self.image = frames[index]
                if done:
                    self._finish_fire_change()
                return

        self.image = frames[_FIRE_TIMELINE[-1][1]]
        self._finish_fire_change()

    def _finish_fire_change(self):
        self.fire = True
        self.in_transition_state = False
        self.state = c.WALK
        self.fire_transition_timer = 0
        self.restore_visibility()

    def changing_to_small(self, keys=None, fire_group=None):
        """Mario's state and animation when he shrinks from big to small
        after colliding with an enemy"""
        self.in_transition_state = True
        self.hurt_invincible = True
        self.state = c.BIG_TO_SMALL
        frames = [
            self._facing(self.right_big_normal_frames, self.left_big_normal_frames)[4],
            self._facing(self.right_big_normal_frames, self.left_big_normal_frames)[8],
            self._facing(self.right_small_normal_frames, self.left_small_normal_frames)[8],
        ]

        elapsed = self._elapsed_since('transition_timer')
        if elapsed is None:
            return
        for end, index, done in _SHRINK_TIMELINE:
            if elapsed < end:
                self.image = frames[index]
                if not done:
                    self.hurt_invincible_check()
                self.adjust_rect()
                if done:
                    self._finish_shrinking()
                return

        self.image = frames[_SHRINK_TIMELINE[-1][1]]
        self.adjust_rect()
        self._finish_shrinking()

    def _finish_shrinking(self):
        self.in_transition_state = False
        self.state = c.WALK
        self.big = False
        self.transition_timer = 0
        self.hurt_invisible_timer = 0
        self.become_small()
        self.restore_visibility()

    def adjust_rect(self):
        """Makes sure new Rect has the same bottom and left
        location as previous Rect"""
        self._anchor_image(self.image)

    def become_small(self):
        self.big = False
        self.fire = False
        self.right_frames = self.right_small_normal_frames
        self.left_frames = self.left_small_normal_frames
        self._anchor_image(self.right_frames[0])

    def flag_pole_sliding(self, keys=None, fire_group=None):
        """State where Mario is sliding down the flag pole"""
        self.state = c.FLAGPOLE
        self.in_transition_state = True
        self.x_vel = 0
        self.y_vel = 0

        elapsed = self._elapsed_since('flag_pole_timer')
        if elapsed is None:
            return

        if self.rect.bottom < 493:
            if elapsed < 65:
                self.image = self.right_frames[9]
            elif elapsed < 130:
                self.image = self.right_frames[10]
            else:
                self.flag_pole_timer = self.current_time

            self.rect.right = self.flag_pole_right
            self.y_vel = 5
            self.rect.y += self.y_vel

            if self.rect.bottom >= 488:
                self.flag_pole_timer = self.current_time
        else:
            self.image = self.right_frames[10]

    def sitting_at_bottom_of_pole(self, keys=None, fire_group=None):
        """State when mario is at the bottom of the flag pole"""
        elapsed = self._elapsed_since('flag_pole_timer')
        if elapsed is None:
            self.image = self.left_frames[10]
            return
        if elapsed < 210:
            self.image = self.left_frames[10]
            return
        self.in_transition_state = False
        self.state = (
            c.END_OF_LEVEL_FALL if self.rect.bottom < 485
            else c.WALKING_TO_CASTLE)

    def set_state_to_bottom_of_pole(self):
        """Sets Mario to the BOTTOM_OF_POLE state"""
        self.image = self.left_frames[9]
        right = self.rect.right
        self.rect.x = right
        if self.big:
            self.rect.x -= 10
        self.flag_pole_timer = 0
        self.state = c.BOTTOM_OF_POLE

    def walking_to_castle(self, keys=None, fire_group=None):
        """State when Mario walks to the castle to end the level"""
        self.max_x_vel = 5
        self.x_accel = c.WALK_ACCEL

        if self.x_vel < self.max_x_vel:
            self.x_vel += self.x_accel

        if (self.walking_timer == 0 or
                (self.current_time - self.walking_timer) > 200):
            self.walking_timer = self.current_time
        elif (self.current_time - self.walking_timer) > \
                self.calculate_animation_speed():
            self.frame_index = self.frame_index + 1 if self.frame_index < 3 else 1
            self.walking_timer = self.current_time

    def falling_at_end_of_level(self, keys=None, fire_group=None):
        """State when Mario is falling from the flag pole base"""
        self.y_vel += c.GRAVITY

    def check_for_special_state(self):
        """Determines if Mario is invincible, Fire Mario or recently hurt"""
        self.check_if_invincible()
        self.check_if_fire()
        self.check_if_hurt_invincible()
        self.check_if_crouching()

    def check_if_invincible(self):
        if not self.invincible:
            if self.big:
                self.right_frames = self.right_big_normal_frames
                self.left_frames = self.left_big_normal_frames
            else:
                self.right_frames = self.invincible_small_frames_list[0][0]
                self.left_frames = self.invincible_small_frames_list[0][1]
            return

        elapsed = self.current_time - self.invincible_start_timer
        if elapsed < 10000:
            self.losing_invincibility = False
            self.change_frame_list(30)
        elif elapsed < 12000:
            self.losing_invincibility = True
            self.change_frame_list(100)
        else:
            self.losing_invincibility = False
            self.invincible = False

    def change_frame_list(self, frame_switch_speed):
        if (self.current_time - self.invincible_animation_timer) > frame_switch_speed:
            self.invincible_index += 1
            if self.invincible_index >= len(self.invincible_small_frames_list):
                self.invincible_index = 0

            frames = (self.invincible_big_frames_list if self.big
                      else self.invincible_small_frames_list)[self.invincible_index]
            self.right_frames = frames[0]
            self.left_frames = frames[1]
            self.invincible_animation_timer = self.current_time

    def check_if_fire(self):
        if self.fire and self.invincible == False:
            self.right_frames = self.fire_frames[0]
            self.left_frames = self.fire_frames[1]

    def check_if_hurt_invincible(self):
        """Check if Mario is still temporarily invincible after getting hurt"""
        if self.hurt_invincible and self.state != c.BIG_TO_SMALL:
            elapsed = self._elapsed_since('hurt_invisible_timer2')
            if elapsed is None:
                return
            if elapsed < 2000:
                self.hurt_invincible_check()
            else:
                self.hurt_invincible = False
                self.hurt_invisible_timer = 0
                self.hurt_invisible_timer2 = 0
                self.restore_visibility()

    def restore_visibility(self):
        """Undo the blink transparency on every frame Mario can display."""
        for frames in self.all_images:
            for image in frames:
                image.set_alpha(255)

    def hurt_invincible_check(self):
        """Makes Mario invincible on a fixed interval"""
        elapsed = self._elapsed_since('hurt_invisible_timer')
        if elapsed is None:
            return
        if elapsed < 35:
            self.image.set_alpha(0)
        else:
            # Any longer gap (lag spike, skipped frame) restarts the blink
            # visible, so Mario can never stay transparent.
            self.image.set_alpha(255)
            self.hurt_invisible_timer = self.current_time

    def check_if_crouching(self):
        """Checks if mario is crouching"""
        if self.crouching and self.big:
            self._anchor_image(
                self._facing(self.right_frames, self.left_frames)[7])

    def animation(self):
        """Adjusts Mario's image for animation"""
        if self.state in _ANIMATION_LOCKED_STATES or self.crouching:
            return
        self.image = self._facing(self.right_frames, self.left_frames)[
            self.frame_index]
