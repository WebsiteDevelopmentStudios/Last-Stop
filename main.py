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
    screen.fill((17, 20, 27))
    pygame.draw.rect(screen, (67, 63, 58), (0, TRAIN_TOP, WIDTH, TRAIN_BOTTOM - TRAIN_TOP))
    pygame.draw.rect(screen, (91, 84, 73), (0, TRAIN_TOP + 8, WIDTH, TRAIN_BOTTOM - TRAIN_TOP - 16))
    for y in range(TRAIN_TOP + 20, TRAIN_BOTTOM - 12, 48):
        pygame.draw.line(screen, (78, 72, 64), (0, y), (WIDTH, y), 1)

    first = math.floor(camera_x / CARRIAGE_WIDTH) - 1
    last = math.floor((camera_x + WIDTH) / CARRIAGE_WIDTH) + 1
    for index in range(first, last + 1):
        world_left = index * CARRIAGE_WIDTH
        x = round(world_left - camera_x)
        pygame.draw.rect(screen, (39, 47, 59), (x, 0, CARRIAGE_WIDTH, TRAIN_TOP))
        pygame.draw.rect(screen, (39, 47, 59), (x, TRAIN_BOTTOM, CARRIAGE_WIDTH, HEIGHT - TRAIN_BOTTOM))
        pygame.draw.rect(screen, (105, 116, 129), (x, TRAIN_TOP - 9, CARRIAGE_WIDTH, 12))
        pygame.draw.rect(screen, (105, 116, 129), (x, TRAIN_BOTTOM - 3, CARRIAGE_WIDTH, 12))

        # Cool blue windows and warm ceiling lamps.
        for wx in (x + 34, x + 174, x + 314):
            pygame.draw.rect(screen, (18, 29, 42), (wx, 22, 104, 66), border_radius=5)
            pygame.draw.rect(screen, (66, 119, 150), (wx + 5, 27, 94, 56), border_radius=3)
            pygame.draw.line(screen, (142, 177, 192), (wx + 52, 29), (wx + 52, 81), 2)
            pygame.draw.rect(screen, (18, 29, 42), (wx, 552, 104, 66), border_radius=5)
            pygame.draw.rect(screen, (66, 119, 150), (wx + 5, 557, 94, 56), border_radius=3)
        lamp_color = (255, int(205 * light_level), int(132 * light_level))
        for lx in (x + 115, x + 355):
            pygame.draw.rect(screen, lamp_color, (lx, 96, 54, 8), border_radius=4)
            pygame.draw.rect(screen, lamp_color, (lx, 536, 54, 8), border_radius=4)

        for sx in (x + 76, x + 276):
            pygame.draw.rect(screen, (67, 36, 43), (sx, TRAIN_TOP + 22, 86, 42), border_radius=8)
            pygame.draw.rect(screen, (112, 60, 63), (sx + 5, TRAIN_TOP + 27, 76, 30), border_radius=6)
            pygame.draw.rect(screen, (67, 36, 43), (sx, TRAIN_BOTTOM - 64, 86, 42), border_radius=8)
            pygame.draw.rect(screen, (112, 60, 63), (sx + 5, TRAIN_BOTTOM - 59, 76, 30), border_radius=6)
        pygame.draw.rect(screen, (28, 34, 43), (x + CARRIAGE_WIDTH - 10, TRAIN_TOP, 20, TRAIN_BOTTOM - TRAIN_TOP))
        pygame.draw.rect(screen, (124, 133, 143), (x + CARRIAGE_WIDTH - 8, TRAIN_TOP, 5, TRAIN_BOTTOM - TRAIN_TOP))

    # Subtle ambient shadow with a warm center glow.
    shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    shade.fill((5, 8, 14, int(65 + (1.0 - light_level) * 115)))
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
