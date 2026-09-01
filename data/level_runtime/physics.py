import pygame as pg

from .. import constants as c
from .. import setup
from ..components import bricks
from . import groups


class Physics:
    """Moves Mario, enemies, shells and powerups and resolves collisions."""

    def __init__(self, context, hud):
        self.context = context
        self.hud = hud

    def first_collision(self, sprite, handlers):
        """Run the first matching group handler. Order is the original if/elif."""
        for group, handler in handlers:
            hit = pg.sprite.spritecollideany(sprite, group)
            if hit:
                handler(hit)
                return hit
        return None

    def knock_out(self, enemy, direction, points=None, score_at=None, sfx='kick'):
        if sfx:
            setup.SFX[sfx].play()
        if points is not None:
            x, y = score_at
            self.hud.add_score(points, x, y)
        enemy.kill()
        self.context.sprites_about_to_die_group.add(enemy)
        enemy.start_death_jump(direction)

    def knock_out_from(self, enemy, origin, points=None, sfx='kick'):
        direction = (
            c.RIGHT if self.context.mario.rect.centerx > origin.rect.centerx
            else c.LEFT)
        score_at = (enemy.rect.centerx, enemy.rect.y) if points else None
        self.knock_out(enemy, direction, points, score_at, sfx)

    def swap_block_contents(self, old, new):
        for group in (self.context.brick_group, self.context.coin_box_group):
            for block in group:
                if block.contents == old:
                    block.contents = new

    def convert_mushrooms_to_fireflowers(self):
        """When Mario becomes big, converts mushrooms waiting in blocks."""
        self.swap_block_contents(c.MUSHROOM, c.FIREFLOWER)

    def convert_fireflowers_to_mushrooms(self):
        """When Mario becomes small, converts fireflowers waiting in blocks."""
        self.swap_block_contents(c.FIREFLOWER, c.MUSHROOM)

    def adjust_sprite_positions(self):
        """Adjusts sprites by their x and y velocities and collisions"""
        self.adjust_mario_position()
        self.adjust_enemy_position()
        self.adjust_shell_position()
        self.adjust_powerup_position()

    def adjust_mario_position(self):
        """Adjusts Mario's position based on his x, y velocities and
        potential collisions"""
        context = self.context
        mario = context.mario
        context.last_x_position = mario.rect.right
        mario.rect.x += round(mario.x_vel)
        self.check_mario_x_collisions()

        if mario.in_transition_state == False:
            mario.rect.y += round(mario.y_vel)
            self.check_mario_y_collisions()

        if mario.rect.x < (context.viewport.x + 5):
            mario.rect.x = (context.viewport.x + 5)

    def check_mario_x_collisions(self):
        """Check for collisions after Mario is moved on the x axis"""
        context = self.context
        self.first_collision(context.mario, (
            (context.coin_box_group, self.adjust_mario_for_x_collisions),
            (context.brick_group, self.adjust_mario_for_x_collisions),
            (context.ground_step_pipe_group,
             self.adjust_mario_for_x_collisions),
            (context.enemy_group, self.handle_mario_x_enemy),
            (context.shell_group, self.adjust_mario_for_x_shell_collisions),
            (context.powerup_group, self.handle_mario_x_powerup),
        ))

    def start_shrink(self):
        """Big Mario was hit: shrink, drop fire, and freeze the stage."""
        mario = self.context.mario
        setup.SFX['pipe'].play()
        mario.fire = False
        mario.y_vel = -1
        mario.state = c.BIG_TO_SMALL
        mario.in_transition_state = True
        self.convert_fireflowers_to_mushrooms()

    def handle_mario_x_enemy(self, enemy):
        context = self.context
        mario = context.mario
        if mario.invincible:
            self.knock_out(
                enemy, c.RIGHT, 100, (mario.rect.right, mario.rect.y))
        elif mario.big:
            self.start_shrink()
        elif not mario.hurt_invincible:
            mario.start_death_jump(context.game_info)
            context.state = c.FROZEN

    def handle_mario_x_powerup(self, powerup):
        context = self.context
        mario = context.mario
        if powerup.name == c.STAR:
            self.hud.add_score(1000, mario.rect.centerx, mario.rect.y)
            mario.invincible = True
            mario.invincible_start_timer = context.current_time
        elif powerup.name == c.MUSHROOM:
            setup.SFX['powerup'].play()
            self.hud.add_score(1000, mario.rect.centerx, mario.rect.y - 20)
            if not mario.big:
                mario.y_vel = -1
                mario.state = c.SMALL_TO_BIG
                mario.in_transition_state = True
                self.convert_mushrooms_to_fireflowers()
        elif powerup.name == c.LIFE_MUSHROOM:
            self.hud.spawn_score(powerup.rect.right, powerup.rect.y, c.ONEUP)
            context.game_info[c.LIVES] += 1
            setup.SFX['one_up'].play()
        elif powerup.name == c.FIREFLOWER:
            setup.SFX['powerup'].play()
            self.hud.add_score(1000, mario.rect.centerx, mario.rect.y)
            if mario.big and mario.fire == False:
                mario.state = c.BIG_TO_FIRE
                mario.in_transition_state = True
            elif mario.big == False:
                mario.state = c.SMALL_TO_BIG
                mario.in_transition_state = True
                self.convert_mushrooms_to_fireflowers()

        if powerup.name != c.FIREBALL:
            powerup.kill()

    def adjust_mario_for_x_collisions(self, collider):
        """Puts Mario flush next to the collider after moving on the x axis"""
        mario = self.context.mario
        if mario.rect.x < collider.rect.x:
            mario.rect.right = collider.rect.left
        else:
            mario.rect.left = collider.rect.right

        mario.x_vel = 0

    def adjust_mario_for_x_shell_collisions(self, shell):
        """Deals with Mario if he hits a shell moving on the x axis"""
        context = self.context
        mario = context.mario
        if shell.state == c.JUMPED_ON:
            if mario.rect.x < shell.rect.x:
                self.hud.add_score(400, shell.rect.centerx, shell.rect.y)
                mario.rect.right = shell.rect.left
                shell.direction = c.RIGHT
                shell.x_vel = 5
                shell.rect.x += 5

            else:
                mario.rect.left = shell.rect.right
                shell.direction = c.LEFT
                shell.x_vel = -5
                shell.rect.x += -5

            shell.state = c.SHELL_SLIDE

        elif shell.state == c.SHELL_SLIDE:
            if mario.big and not mario.invincible:
                self.start_shrink()
            elif mario.invincible:
                self.knock_out(
                    shell, c.RIGHT, 200, (shell.rect.right, shell.rect.y))
            else:
                if not mario.hurt_invincible and not mario.invincible:
                    context.state = c.FROZEN
                    mario.start_death_jump(context.game_info)

    def check_mario_y_collisions(self):
        """Checks for collisions when Mario moves along the y-axis"""
        context = self.context
        mario = context.mario
        ground_step_or_pipe = pg.sprite.spritecollideany(
            mario, context.ground_step_pipe_group)
        enemy = pg.sprite.spritecollideany(mario, context.enemy_group)
        shell = pg.sprite.spritecollideany(mario, context.shell_group)
        brick = pg.sprite.spritecollideany(mario, context.brick_group)
        box = pg.sprite.spritecollideany(mario, context.coin_box_group)
        powerup = pg.sprite.spritecollideany(mario, context.powerup_group)

        brick, box = self.prevent_collision_conflict(brick, box)

        if box:
            self.adjust_mario_for_y_coin_box_collisions(box)

        elif brick:
            self.adjust_mario_for_y_brick_collisions(brick)

        elif ground_step_or_pipe:
            self.adjust_mario_for_y_ground_pipe_collisions(ground_step_or_pipe)

        elif enemy:
            if mario.invincible:
                self.knock_out(enemy, c.RIGHT)
            else:
                self.adjust_mario_for_y_enemy_collisions(enemy)

        elif shell:
            self.adjust_mario_for_y_shell_collisions(shell)

        elif powerup:
            self.handle_mario_x_powerup(powerup)

        self.test_if_mario_is_falling()

    def prevent_collision_conflict(self, obstacle1, obstacle2):
        """Allows collisions only for the item closest to marios centerx"""
        mario = self.context.mario
        if obstacle1 and obstacle2:
            obstacle1_distance = mario.rect.centerx - obstacle1.rect.centerx
            if obstacle1_distance < 0:
                obstacle1_distance *= -1
            obstacle2_distance = mario.rect.centerx - obstacle2.rect.centerx
            if obstacle2_distance < 0:
                obstacle2_distance *= -1

            if obstacle1_distance < obstacle2_distance:
                obstacle2 = False
            else:
                obstacle1 = False

        return obstacle1, obstacle2

    def adjust_mario_for_y_coin_box_collisions(self, coin_box):
        """Mario collisions with coin boxes on the y-axis"""
        context = self.context
        mario = context.mario
        if mario.rect.y > coin_box.rect.y:
            if coin_box.state == c.RESTING:
                if coin_box.contents == c.COIN:
                    context.game_info[c.SCORE] += 200
                    coin_box.start_bump(context.moving_score_list)
                    if coin_box.contents == c.COIN:
                        context.game_info[c.COIN_TOTAL] += 1
                else:
                    coin_box.start_bump(context.moving_score_list)

            setup.SFX['bump'].play()
            mario.y_vel = 7
            mario.rect.y = coin_box.rect.bottom
            mario.state = c.FALL
        else:
            mario.y_vel = 0
            mario.rect.bottom = coin_box.rect.top
            mario.state = c.WALK

    def adjust_mario_for_y_brick_collisions(self, brick):
        """Mario collisions with bricks on the y-axis"""
        context = self.context
        mario = context.mario
        if mario.rect.y > brick.rect.y:
            if brick.state == c.RESTING:
                if mario.big and brick.contents is None:
                    setup.SFX['brick_smash'].play()
                    self.check_if_enemy_on_brick(brick)
                    brick.kill()
                    context.brick_pieces_group.add(
                        bricks.BrickPiece(brick.rect.x,
                                          brick.rect.y - (brick.rect.height/2),
                                          -2, -12),
                        bricks.BrickPiece(brick.rect.right,
                                          brick.rect.y - (brick.rect.height/2),
                                          2, -12),
                        bricks.BrickPiece(brick.rect.x,
                                          brick.rect.y,
                                          -2, -6),
                        bricks.BrickPiece(brick.rect.right,
                                          brick.rect.y,
                                          2, -6))
                else:
                    setup.SFX['bump'].play()
                    if brick.coin_total > 0:
                        context.game_info[c.COIN_TOTAL] += 1
                        context.game_info[c.SCORE] += 200
                    self.check_if_enemy_on_brick(brick)
                    brick.start_bump(context.moving_score_list)
            elif brick.state == c.OPENED:
                setup.SFX['bump'].play()
            mario.y_vel = 7
            mario.rect.y = brick.rect.bottom
            mario.state = c.FALL

        else:
            mario.y_vel = 0
            mario.rect.bottom = brick.rect.top
            mario.state = c.WALK

    def check_if_enemy_on_brick(self, brick):
        """Kills enemy if on a bumped or broken brick"""
        brick.rect.y -= 5

        enemy = pg.sprite.spritecollideany(brick, self.context.enemy_group)

        if enemy:
            self.knock_out_from(enemy, brick, 100)

        brick.rect.y += 5

    def adjust_mario_for_y_ground_pipe_collisions(self, collider):
        """Mario collisions with pipes on the y-axis"""
        mario = self.context.mario
        if collider.rect.bottom > mario.rect.bottom:
            mario.y_vel = 0
            mario.rect.bottom = collider.rect.top
            if mario.state == c.END_OF_LEVEL_FALL:
                mario.state = c.WALKING_TO_CASTLE
            else:
                mario.state = c.WALK
        elif collider.rect.top < mario.rect.top:
            mario.y_vel = 7
            mario.rect.top = collider.rect.bottom
            mario.state = c.FALL

    def test_if_mario_is_falling(self):
        """Changes Mario to a FALL state if more than a pixel above a pipe,
        ground, step or box"""
        mario = self.context.mario
        mario.rect.y += 1
        test_collide_group = groups.ground_and_blocks(self.context)

        if pg.sprite.spritecollideany(mario, test_collide_group) is None:
            if mario.state != c.JUMP \
                and mario.state != c.DEATH_JUMP \
                and mario.state != c.SMALL_TO_BIG \
                and mario.state != c.BIG_TO_FIRE \
                and mario.state != c.BIG_TO_SMALL \
                and mario.state != c.FLAGPOLE \
                and mario.state != c.WALKING_TO_CASTLE \
                and mario.state != c.END_OF_LEVEL_FALL:
                mario.state = c.FALL
            elif mario.state == c.WALKING_TO_CASTLE or \
                mario.state == c.END_OF_LEVEL_FALL:
                mario.state = c.END_OF_LEVEL_FALL

        mario.rect.y -= 1

    def adjust_mario_for_y_enemy_collisions(self, enemy):
        """Mario collisions with all enemies on the y-axis"""
        context = self.context
        mario = context.mario
        if mario.y_vel > 0:
            setup.SFX['stomp'].play()
            self.hud.add_score(100, enemy.rect.centerx, enemy.rect.y)
            enemy.state = c.JUMPED_ON
            enemy.kill()
            if enemy.name == c.GOOMBA:
                enemy.death_timer = context.current_time
                context.sprites_about_to_die_group.add(enemy)
            elif enemy.name == c.KOOPA:
                context.shell_group.add(enemy)

            mario.rect.bottom = enemy.rect.top
            mario.state = c.JUMP
            mario.y_vel = -7

    def adjust_mario_for_y_shell_collisions(self, shell):
        """Mario collisions with Koopas in their shells on the y axis"""
        mario = self.context.mario
        if mario.y_vel > 0:
            self.hud.add_score(400, mario.rect.centerx, mario.rect.y)
            if shell.state == c.JUMPED_ON:
                setup.SFX['kick'].play()
                shell.state = c.SHELL_SLIDE
                if mario.rect.centerx < shell.rect.centerx:
                    shell.direction = c.RIGHT
                    shell.rect.left = mario.rect.right + 5
                else:
                    shell.direction = c.LEFT
                    shell.rect.right = mario.rect.left - 5
            else:
                shell.state = c.JUMPED_ON

    def adjust_enemy_position(self):
        """Moves all enemies along the x, y axes and check for collisions"""
        for enemy in self.context.enemy_group:
            enemy.rect.x += enemy.x_vel
            self.check_enemy_x_collisions(enemy)

            enemy.rect.y += enemy.y_vel
            self.check_enemy_y_collisions(enemy)
            self.delete_if_off_screen(enemy)

    def check_enemy_x_collisions(self, enemy):
        """Enemy collisions along the x axis.  Removes enemy from enemy group
        in order to check against all other enemies then adds it back."""
        context = self.context
        enemy.kill()

        collider = pg.sprite.spritecollideany(
            enemy, context.ground_step_pipe_group)
        enemy_collider = pg.sprite.spritecollideany(enemy, context.enemy_group)

        if collider:
            if enemy.direction == c.RIGHT:
                enemy.rect.right = collider.rect.left
                enemy.direction = c.LEFT
                enemy.x_vel = -2
            elif enemy.direction == c.LEFT:
                enemy.rect.left = collider.rect.right
                enemy.direction = c.RIGHT
                enemy.x_vel = 2

        elif enemy_collider:
            if enemy.direction == c.RIGHT:
                enemy.rect.right = enemy_collider.rect.left
                enemy.direction = c.LEFT
                enemy_collider.direction = c.RIGHT
                enemy.x_vel = -2
                enemy_collider.x_vel = 2
            elif enemy.direction == c.LEFT:
                enemy.rect.left = enemy_collider.rect.right
                enemy.direction = c.RIGHT
                enemy_collider.direction = c.LEFT
                enemy.x_vel = 2
                enemy_collider.x_vel = -2

        context.enemy_group.add(enemy)
        context.mario_and_enemy_group.add(context.enemy_group)

    def check_enemy_y_collisions(self, enemy):
        """Enemy collisions on the y axis"""
        context = self.context
        collider = pg.sprite.spritecollideany(
            enemy, context.ground_step_pipe_group)
        brick = pg.sprite.spritecollideany(enemy, context.brick_group)
        box = pg.sprite.spritecollideany(enemy, context.coin_box_group)

        if collider:
            if enemy.rect.bottom > collider.rect.bottom:
                enemy.y_vel = 7
                enemy.rect.top = collider.rect.bottom
                enemy.state = c.FALL
            elif enemy.rect.bottom < collider.rect.bottom:

                enemy.y_vel = 0
                enemy.rect.bottom = collider.rect.top
                enemy.state = c.WALK

        elif brick:
            if brick.state == c.BUMPED:
                self.knock_out_from(enemy, brick)

            elif enemy.rect.x > brick.rect.x:
                enemy.y_vel = 7
                enemy.rect.top = brick.rect.bottom
                enemy.state = c.FALL
            else:
                enemy.y_vel = 0
                enemy.rect.bottom = brick.rect.top
                enemy.state = c.WALK

        elif box:
            if box.state == c.BUMPED:
                self.knock_out_from(enemy, box, 100)

            elif enemy.rect.x > box.rect.x:
                enemy.y_vel = 7
                enemy.rect.top = box.rect.bottom
                enemy.state = c.FALL
            else:
                enemy.y_vel = 0
                enemy.rect.bottom = box.rect.top
                enemy.state = c.WALK

        else:
            enemy.rect.y += 1
            test_group = groups.ground_and_blocks(context)
            if pg.sprite.spritecollideany(enemy, test_group) is None:
                if enemy.state != c.JUMP:
                    enemy.state = c.FALL

            enemy.rect.y -= 1

    def adjust_shell_position(self):
        """Moves any koopa in a shell along the x, y axes and checks for
        collisions"""
        for shell in self.context.shell_group:
            shell.rect.x += shell.x_vel
            self.check_shell_x_collisions(shell)

            shell.rect.y += shell.y_vel
            self.check_shell_y_collisions(shell)
            self.delete_if_off_screen(shell)

    def check_shell_x_collisions(self, shell):
        """Shell collisions along the x axis"""
        context = self.context
        collider = pg.sprite.spritecollideany(
            shell, context.ground_step_pipe_group)
        enemy = pg.sprite.spritecollideany(shell, context.enemy_group)

        if collider:
            setup.SFX['bump'].play()
            if shell.x_vel > 0:
                shell.direction = c.LEFT
                shell.rect.right = collider.rect.left
            else:
                shell.direction = c.RIGHT
                shell.rect.left = collider.rect.right

        if enemy:
            self.knock_out(
                enemy, shell.direction, 100, (enemy.rect.right, enemy.rect.y))

    def check_shell_y_collisions(self, shell):
        """Shell collisions along the y axis"""
        ground_step_pipe_group = self.context.ground_step_pipe_group
        collider = pg.sprite.spritecollideany(shell, ground_step_pipe_group)

        if collider:
            shell.y_vel = 0
            shell.rect.bottom = collider.rect.top
            shell.state = c.SHELL_SLIDE

        else:
            shell.rect.y += 1
            if pg.sprite.spritecollideany(
                    shell, ground_step_pipe_group) is None:
                shell.state = c.FALL
            shell.rect.y -= 1

    def adjust_powerup_position(self):
        """Moves mushrooms, stars and fireballs along the x, y axes"""
        for powerup in self.context.powerup_group:
            if powerup.name == c.MUSHROOM:
                self.adjust_mushroom_position(powerup)
            elif powerup.name == c.STAR:
                self.adjust_star_position(powerup)
            elif powerup.name == c.FIREBALL:
                self.adjust_fireball_position(powerup)
            elif powerup.name == '1up_mushroom':
                self.adjust_mushroom_position(powerup)

    def adjust_mushroom_position(self, mushroom):
        """Moves mushroom along the x, y axes."""
        if mushroom.state != c.REVEAL:
            mushroom.rect.x += mushroom.x_vel
            self.check_mushroom_x_collisions(mushroom)

            mushroom.rect.y += mushroom.y_vel
            self.check_mushroom_y_collisions(mushroom)
            self.delete_if_off_screen(mushroom)

    def check_mushroom_x_collisions(self, mushroom):
        """Mushroom collisions along the x axis"""
        context = self.context
        collider = pg.sprite.spritecollideany(
            mushroom, context.ground_step_pipe_group)
        brick = pg.sprite.spritecollideany(mushroom, context.brick_group)
        box = pg.sprite.spritecollideany(mushroom, context.coin_box_group)

        if collider:
            self.adjust_mushroom_for_collision_x(mushroom, collider)

        elif brick:
            self.adjust_mushroom_for_collision_x(mushroom, brick)

        elif box:
            self.adjust_mushroom_for_collision_x(mushroom, box)

    def check_mushroom_y_collisions(self, mushroom):
        """Mushroom collisions along the y axis"""
        context = self.context
        collider = pg.sprite.spritecollideany(
            mushroom, context.ground_step_pipe_group)
        brick = pg.sprite.spritecollideany(mushroom, context.brick_group)
        box = pg.sprite.spritecollideany(mushroom, context.coin_box_group)

        if collider:
            self.adjust_mushroom_for_collision_y(mushroom, collider)
        elif brick:
            self.adjust_mushroom_for_collision_y(mushroom, brick)
        elif box:
            self.adjust_mushroom_for_collision_y(mushroom, box)
        else:
            self.check_if_falling(mushroom, context.ground_step_pipe_group)
            self.check_if_falling(mushroom, context.brick_group)
            self.check_if_falling(mushroom, context.coin_box_group)

    def adjust_mushroom_for_collision_x(self, item, collider):
        """Changes mushroom direction if collision along x axis"""
        if item.rect.x < collider.rect.x:
            item.rect.right = collider.rect.x
            item.direction = c.LEFT
        else:
            item.rect.x = collider.rect.right
            item.direction = c.RIGHT

    def adjust_mushroom_for_collision_y(self, item, collider):
        """Changes mushroom state to SLIDE after hitting ground from fall"""
        item.rect.bottom = collider.rect.y
        item.state = c.SLIDE
        item.y_vel = 0

    def adjust_star_position(self, star):
        """Moves invincible star along x, y axes and checks for collisions"""
        if star.state == c.BOUNCE:
            star.rect.x += star.x_vel
            self.check_mushroom_x_collisions(star)
            star.rect.y += star.y_vel
            self.check_star_y_collisions(star)
            star.y_vel += star.gravity
            self.delete_if_off_screen(star)

    def check_star_y_collisions(self, star):
        """Invincible star collisions along y axis"""
        context = self.context
        collider = pg.sprite.spritecollideany(
            star, context.ground_step_pipe_group)
        brick = pg.sprite.spritecollideany(star, context.brick_group)
        box = pg.sprite.spritecollideany(star, context.coin_box_group)

        if collider:
            self.adjust_star_for_collision_y(star, collider)
        elif brick:
            self.adjust_star_for_collision_y(star, brick)
        elif box:
            self.adjust_star_for_collision_y(star, box)

    def adjust_star_for_collision_y(self, star, collider):
        """Allows for a star bounce off the ground and on the bottom of a
        box"""
        if star.rect.y > collider.rect.y:
            star.rect.y = collider.rect.bottom
            star.y_vel = 0
        else:
            star.rect.bottom = collider.rect.top
            star.start_bounce(-8)

    def adjust_fireball_position(self, fireball):
        """Moves fireball along the x, y axes and checks for collisions"""
        if fireball.state == c.FLYING:
            fireball.rect.x += fireball.x_vel
            self.check_fireball_x_collisions(fireball)
            fireball.rect.y += fireball.y_vel
            self.check_fireball_y_collisions(fireball)
        elif fireball.state == c.BOUNCING:
            fireball.rect.x += fireball.x_vel
            self.check_fireball_x_collisions(fireball)
            fireball.rect.y += fireball.y_vel
            self.check_fireball_y_collisions(fireball)
            fireball.y_vel += fireball.gravity
        self.delete_if_off_screen(fireball)

    def bounce_fireball(self, fireball):
        """Simulates fireball bounce off ground"""
        fireball.y_vel = -8
        if fireball.direction == c.RIGHT:
            fireball.x_vel = 15
        else:
            fireball.x_vel = -15

        if fireball in self.context.powerup_group:
            fireball.state = c.BOUNCING

    def check_fireball_x_collisions(self, fireball):
        """Fireball collisions along x axis"""
        collide_group = groups.fireball_solids(self.context)

        collider = pg.sprite.spritecollideany(fireball, collide_group)

        if collider:
            fireball.kill()
            self.context.sprites_about_to_die_group.add(fireball)
            fireball.explode_transition()

    def check_fireball_y_collisions(self, fireball):
        """Fireball collisions along y axis"""
        context = self.context
        collide_group = groups.fireball_solids(context)

        collider = pg.sprite.spritecollideany(fireball, collide_group)
        enemy = pg.sprite.spritecollideany(fireball, context.enemy_group)
        shell = pg.sprite.spritecollideany(fireball, context.shell_group)

        if collider and (fireball in context.powerup_group):
            fireball.rect.bottom = collider.rect.y
            self.bounce_fireball(fireball)

        elif enemy:
            self.fireball_kill(fireball, enemy)

        elif shell:
            self.fireball_kill(fireball, shell)

    def fireball_kill(self, fireball, enemy):
        """Kills enemy if hit with fireball"""
        self.knock_out(
            enemy, fireball.direction, 100, (enemy.rect.centerx, enemy.rect.y))
        fireball.kill()
        self.context.sprites_about_to_die_group.add(fireball)
        fireball.explode_transition()

    def check_if_falling(self, sprite, sprite_group):
        """Checks if sprite should enter a falling state"""
        sprite.rect.y += 1

        if pg.sprite.spritecollideany(sprite, sprite_group) is None:
            if sprite.state != c.JUMP:
                sprite.state = c.FALL

        sprite.rect.y -= 1

    def delete_if_off_screen(self, enemy):
        """Removes enemy from sprite groups if 500 pixels left off the screen,
         underneath the bottom of the screen, or right of the screen if shell"""
        viewport = self.context.viewport
        if enemy.rect.x < (viewport.x - 300):
            enemy.kill()

        elif enemy.rect.y > (viewport.bottom):
            enemy.kill()

        elif enemy.state == c.SHELL_SLIDE:
            if enemy.rect.x > (viewport.right + 500):
                enemy.kill()
