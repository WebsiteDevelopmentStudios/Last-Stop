import os
import sys
import math
import random
import pygame

WIDTH, HEIGHT = 960, 640
FPS = 60
WALK_SPEED = 110
SPRINT_SPEED = 190
ANIMATION_STEP = 0.25
SPRINT_ANIMATION_STEP = 0.20
PLAYER_SIZE = 64
TRAIN_TOP = 112
TRAIN_BOTTOM = 528
PLAYER_MIN_Y = TRAIN_TOP + 64
PLAYER_MAX_Y = TRAIN_BOTTOM - 38
CARRIAGE_WIDTH = 480
PLAYER_HIT_W = 28
PLAYER_HIT_H = 28

def resource_path(relative):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, relative)

SPRITES = {
    "down":  {"idle": "Kriko_Idle.png",       "walk": ["Kriko_Walk_1.png", "Kriko_Walk_2.png"]},
    "up":    {"idle": "Kriko_idle_back.png",  "walk": ["Kriko_walk_1_back.png", "Kriko_walk_2_back.png"]},
    "left":  {"idle": "Kriko_Idle_left.png",  "walk": ["Kriko_Walk_1_left.png", "Kriko_Walk_2_left.png"]},
    "right": {"idle": "Kriko_idle_right.png", "walk": ["Kriko_Walk_1_right.png", "Kriko_Walk_2_right.png"]},
}
KEY_DIRECTIONS = {
    pygame.K_w: "up", pygame.K_UP: "up",
    pygame.K_s: "down", pygame.K_DOWN: "down",
    pygame.K_a: "left", pygame.K_LEFT: "left",
    pygame.K_d: "right", pygame.K_RIGHT: "right",
}

def load_sprites():
    result = {}
    for direction, frames in SPRITES.items():
        result[direction] = {
            "idle": pygame.image.load(resource_path("assets/" + frames["idle"])).convert_alpha(),
            "walk": [pygame.image.load(resource_path("assets/" + name)).convert_alpha()
                     for name in frames["walk"]],
        }
    return result

def player_hitbox(pos):
    return pygame.Rect(round(pos.x - PLAYER_HIT_W / 2),
                       round(pos.y + 5 - PLAYER_HIT_H / 2),
                       PLAYER_HIT_W, PLAYER_HIT_H)

def obstacles_near(x):
    # Seats block movement. Dividers have a central doorway, so the aisle stays traversable.
    obstacles = []
    first = math.floor((x - WIDTH) / CARRIAGE_WIDTH) - 1
    last = math.floor((x + WIDTH) / CARRIAGE_WIDTH) + 1
    for index in range(first, last + 1):
        left = index * CARRIAGE_WIDTH
        for sx in (left + 76, left + 276):
            obstacles.append(pygame.Rect(sx, TRAIN_TOP + 22, 86, 42))
            obstacles.append(pygame.Rect(sx, TRAIN_BOTTOM - 64, 86, 42))
        # Solid carriage partition with a doorway opening in the middle.
        divider_x = left + CARRIAGE_WIDTH - 10
        obstacles.append(pygame.Rect(divider_x, TRAIN_TOP, 20, 158))
        obstacles.append(pygame.Rect(divider_x, TRAIN_TOP + 258, 20, TRAIN_BOTTOM - (TRAIN_TOP + 258)))
    return obstacles

def move_player(player, dx, dy):
    obstacles = obstacles_near(player.x)
    # Resolve each axis separately to prevent clipping through corners or walls.
    player.x += dx
    hit = player_hitbox(player)
    for obstacle in obstacles:
        if hit.colliderect(obstacle):
            if dx > 0:
                player.x = obstacle.left - PLAYER_HIT_W / 2
            elif dx < 0:
                player.x = obstacle.right + PLAYER_HIT_W / 2
            hit = player_hitbox(player)
    player.y += dy
    player.y = max(PLAYER_MIN_Y, min(PLAYER_MAX_Y, player.y))
    hit = player_hitbox(player)
    for obstacle in obstacles_near(player.x):
        if hit.colliderect(obstacle):
            if dy > 0:
                player.y = obstacle.top - 5 - PLAYER_HIT_H / 2
            elif dy < 0:
                player.y = obstacle.bottom - 5 + PLAYER_HIT_H / 2
            hit = player_hitbox(player)

def draw_train(screen, camera_x, light_level):
    # Reference-inspired side-cutaway carriage: warm metal panels, teal upholstery,
    # chunky dark outlines, repeated windows and modular carriage connections.
    screen.fill((24, 28, 37))
    first = math.floor(camera_x / CARRIAGE_WIDTH) - 1
    last = math.floor((camera_x + WIDTH) / CARRIAGE_WIDTH) + 1

    for index in range(first, last + 1):
        world_left = index * CARRIAGE_WIDTH
        x = round(world_left - camera_x)

        # Carriage shell and warm patterned floor.
        pygame.draw.rect(screen, (44, 49, 59), (x, 0, CARRIAGE_WIDTH, HEIGHT))
        pygame.draw.rect(screen, (122, 91, 69), (x + 8, TRAIN_TOP, CARRIAGE_WIDTH - 16, TRAIN_BOTTOM - TRAIN_TOP))
        pygame.draw.rect(screen, (166, 119, 83), (x + 13, TRAIN_TOP + 8, CARRIAGE_WIDTH - 26, TRAIN_BOTTOM - TRAIN_TOP - 16))
        for py in range(TRAIN_TOP + 16, TRAIN_BOTTOM - 12, 12):
            pygame.draw.line(screen, (151, 105, 75), (x + 14, py), (x + CARRIAGE_WIDTH - 14, py), 1)
        for px in range(x + 18, x + CARRIAGE_WIDTH - 16, 18):
            pygame.draw.line(screen, (158, 111, 79), (px, TRAIN_TOP + 10), (px, TRAIN_BOTTOM - 10), 1)

        # Heavy upper and lower carriage walls with inset windows.
        pygame.draw.rect(screen, (58, 66, 77), (x, 0, CARRIAGE_WIDTH, TRAIN_TOP))
        pygame.draw.rect(screen, (58, 66, 77), (x, TRAIN_BOTTOM, CARRIAGE_WIDTH, HEIGHT - TRAIN_BOTTOM))
        pygame.draw.rect(screen, (117, 125, 132), (x, TRAIN_TOP - 8, CARRIAGE_WIDTH, 12))
        pygame.draw.rect(screen, (117, 125, 132), (x, TRAIN_BOTTOM - 4, CARRIAGE_WIDTH, 12))
        pygame.draw.line(screen, (32, 38, 47), (x, TRAIN_TOP + 2), (x + CARRIAGE_WIDTH, TRAIN_TOP + 2), 4)
        pygame.draw.line(screen, (32, 38, 47), (x, TRAIN_BOTTOM - 2), (x + CARRIAGE_WIDTH, TRAIN_BOTTOM - 2), 4)

        for wx in (x + 22, x + 162, x + 302):
            for wy in (14, 552):
                pygame.draw.rect(screen, (27, 34, 44), (wx, wy, 112, 68), border_radius=5)
                pygame.draw.rect(screen, (79, 128, 151), (wx + 5, wy + 5, 102, 58), border_radius=3)
                pygame.draw.line(screen, (151, 177, 185), (wx + 56, wy + 7), (wx + 56, wy + 61), 2)
                pygame.draw.line(screen, (46, 82, 104), (wx + 8, wy + 49), (wx + 104, wy + 49), 2)

        # Teal bench seats, arm rests, and table details along both sides.
        for sy in (TRAIN_TOP + 28, TRAIN_BOTTOM - 72):
            for sx in (x + 38, x + 248):
                pygame.draw.rect(screen, (67, 40, 43), (sx - 5, sy - 5, 154, 54), border_radius=7)
                pygame.draw.rect(screen, (36, 91, 91), (sx, sy, 144, 44), border_radius=5)
                pygame.draw.rect(screen, (54, 132, 124), (sx + 5, sy + 5, 134, 32), border_radius=3)
                pygame.draw.line(screen, (111, 173, 157), (sx + 12, sy + 7), (sx + 132, sy + 7), 2)
                pygame.draw.rect(screen, (92, 69, 55), (sx + 62, sy + 43, 18, 9))

        # Warm ceiling lamps and small wall fittings.
        lamp = (255, int(205 * light_level), int(145 * light_level))
        for lx in (x + 104, x + 344):
            pygame.draw.rect(screen, (63, 48, 39), (lx - 3, TRAIN_TOP - 17, 62, 13), border_radius=5)
            pygame.draw.rect(screen, lamp, (lx, TRAIN_TOP - 15, 56, 8), border_radius=4)
            pygame.draw.rect(screen, (63, 48, 39), (lx - 3, TRAIN_BOTTOM + 4, 62, 13), border_radius=5)
            pygame.draw.rect(screen, lamp, (lx, TRAIN_BOTTOM + 6, 56, 8), border_radius=4)

        # End bulkhead and doorway opening between connected cars.
        divider_x = x + CARRIAGE_WIDTH - 10
        pygame.draw.rect(screen, (34, 40, 49), (divider_x, TRAIN_TOP, 20, TRAIN_BOTTOM - TRAIN_TOP))
        pygame.draw.rect(screen, (136, 125, 112), (divider_x + 4, TRAIN_TOP, 4, TRAIN_BOTTOM - TRAIN_TOP))
        pygame.draw.rect(screen, (25, 31, 40), (divider_x - 3, TRAIN_TOP + 158, 26, 100))
        pygame.draw.rect(screen, (165, 121, 84), (divider_x - 1, TRAIN_TOP + 158, 3, 100))

    # Flicker dims the whole carriage while keeping the palette readable.
    shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    shade.fill((5, 8, 14, int(38 + (1.0 - light_level) * 115)))
    screen.blit(shade, (0, 0))

def main():
    pygame.init()
    pygame.display.set_caption("Last Stop | Kriko Movement Test")
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 25)
    small = pygame.font.Font(None, 19)
    sprites = load_sprites()
    player = pygame.Vector2(0, (TRAIN_TOP + TRAIN_BOTTOM) / 2)
    facing = "down"
    held_directions = []
    anim_time = 0.0
    anim_step = 0
    running = True

    bump_timer = random.uniform(7.0, 14.0)
    bump_left = 0.0
    bump_duration = 0.0
    flicker_timer = random.uniform(4.0, 10.0)
    flicker_left = 0.0
    flicker_duration = 0.0
    light_level = 1.0

    while running:
        dt = min(clock.tick(FPS) / 1000.0, 0.05)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key in KEY_DIRECTIONS:
                    if event.key in held_directions:
                        held_directions.remove(event.key)
                    held_directions.append(event.key)
            elif event.type == pygame.KEYUP and event.key in KEY_DIRECTIONS:
                if event.key in held_directions:
                    held_directions.remove(event.key)

        bump_timer -= dt
        if bump_timer <= 0:
            bump_duration = random.uniform(0.45, 0.95)
            bump_left = bump_duration
            bump_timer = random.uniform(8.0, 17.0)
        bump_left = max(0.0, bump_left - dt)
        bump_offset = 0
        if bump_left > 0:
            progress = 1.0 - bump_left / bump_duration
            bump_offset = round(math.sin(progress * math.pi * 6) * 5 * (1.0 - progress * 0.35))

        flicker_timer -= dt
        if flicker_timer <= 0:
            flicker_duration = random.uniform(0.18, 0.55)
            flicker_left = flicker_duration
            flicker_timer = random.uniform(5.0, 13.0)
        flicker_left = max(0.0, flicker_left - dt)
        light_level = random.uniform(0.48, 0.72) if flicker_left > 0 else 1.0

        direction_name = KEY_DIRECTIONS[held_directions[-1]] if held_directions else None
        moving = direction_name is not None
        keys = pygame.key.get_pressed()
        sprinting = keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]
        move_speed = SPRINT_SPEED if sprinting else WALK_SPEED
        animation_step = SPRINT_ANIMATION_STEP if sprinting else ANIMATION_STEP

        if moving:
            facing = direction_name
            dx = -move_speed * dt if facing == "left" else move_speed * dt if facing == "right" else 0
            dy = -move_speed * dt if facing == "up" else move_speed * dt if facing == "down" else 0
            move_player(player, dx, dy)
            anim_time += dt
            while anim_time >= animation_step:
                anim_time -= animation_step
                anim_step = (anim_step + 1) % 4
        else:
            anim_time = 0.0
            anim_step = 0

        camera_x = player.x - WIDTH / 2
        draw_train(screen, camera_x, light_level)

        if moving and anim_step in (0, 2):
            frame = sprites[facing]["walk"][0 if anim_step == 0 else 1]
        else:
            frame = sprites[facing]["idle"]
        rendered = pygame.transform.scale(frame, (PLAYER_SIZE, PLAYER_SIZE))
        rect = rendered.get_rect(midbottom=(WIDTH // 2, round(player.y + 18 + bump_offset)))
        screen.blit(rendered, rect)

        screen.blit(font.render("LAST STOP  |  TRAIN TEST", True, (238, 238, 244)), (22, 18))
        screen.blit(small.render("WASD / Arrows: move   SHIFT: sprint   ESC: quit", True, (220, 225, 232)), (22, 47))
        state = f"Facing: {facing.upper()}   {'SPRINT' if moving and sprinting else ('WALK' if moving else 'IDLE')}"
        screen.blit(small.render(state, True, (220, 225, 232)), (22, HEIGHT - 28))
        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()
