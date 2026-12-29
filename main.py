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
TRAIN_TOP = 190
TRAIN_BOTTOM = 450
PLAYER_MIN_Y = TRAIN_TOP + 38
PLAYER_MAX_Y = TRAIN_BOTTOM - 32
CARRIAGE_WIDTH = 480
CARRIAGE_GAP = 84
CARRIAGE_PITCH = CARRIAGE_WIDTH + CARRIAGE_GAP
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

def carriage_index(world_x):
    return math.floor(world_x / CARRIAGE_PITCH)

def is_outside_gap(world_x):
    local_x = world_x - carriage_index(world_x) * CARRIAGE_PITCH
    return CARRIAGE_WIDTH <= local_x < CARRIAGE_PITCH

def obstacles_near(x):
    obstacles = []
    first = math.floor((x - WIDTH) / CARRIAGE_PITCH) - 1
    last = math.floor((x + WIDTH) / CARRIAGE_PITCH) + 1
    for index in range(first, last + 1):
        left = index * CARRIAGE_PITCH
        for sx in (left + 42, left + 252):
            obstacles.append(pygame.Rect(sx, TRAIN_TOP + 18, 108, 34))
            obstacles.append(pygame.Rect(sx, TRAIN_BOTTOM - 48, 108, 34))
        doorway_top = TRAIN_TOP + 94
        doorway_bottom = TRAIN_TOP + 166
        for edge_x in (left - 8, left + CARRIAGE_WIDTH - 8):
            obstacles.append(pygame.Rect(edge_x, TRAIN_TOP, 16, doorway_top - TRAIN_TOP))
            obstacles.append(pygame.Rect(edge_x, doorway_bottom, 16, TRAIN_BOTTOM - doorway_bottom))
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

def draw_forest_window(screen, rect, camera_x, parallax):
    # Distant tree line drifts slowly; foreground bushes move faster for depth.
    pygame.draw.rect(screen, (102, 143, 126), rect)
    offset_far = int(camera_x * parallax * 0.22) % 420
    offset_near = int(camera_x * parallax * 0.78) % 300
    horizon = rect.bottom - 12
    pygame.draw.rect(screen, (79, 119, 94), (rect.left, horizon - 20, rect.width, 32))
    for i in range(-1, 4):
        tx = rect.left + i * 140 - offset_far
        pygame.draw.polygon(screen, (42, 82, 67), [(tx, horizon), (tx + 32, rect.top + 8), (tx + 64, horizon)])
        pygame.draw.polygon(screen, (53, 99, 74), [(tx + 42, horizon), (tx + 78, rect.top + 17), (tx + 112, horizon)])
    pygame.draw.rect(screen, (67, 104, 70), (rect.left, horizon + 3, rect.width, 9))
    for i in range(-1, 5):
        bx = rect.left + i * 78 - offset_near
        pygame.draw.ellipse(screen, (34, 83, 54), (bx, horizon - 15, 62, 28))
        pygame.draw.ellipse(screen, (48, 111, 66), (bx + 12, horizon - 22, 48, 32))
    pygame.draw.rect(screen, (150, 180, 165), (rect.left, rect.top, rect.width, 2))

def draw_train(screen, camera_x, light_level, roof_alpha=0):
    # Compact side-cutaway carriage with a forest passing outside the windows.
    screen.fill((24, 28, 37))
    first = math.floor(camera_x / CARRIAGE_PITCH) - 1
    last = math.floor((camera_x + WIDTH) / CARRIAGE_PITCH) + 1

    for index in range(first, last + 1):
        world_left = index * CARRIAGE_PITCH
        x = round(world_left - camera_x)
        pygame.draw.rect(screen, (17, 25, 34), (x + CARRIAGE_WIDTH, 0, CARRIAGE_GAP, HEIGHT))
        pygame.draw.rect(screen, (44, 49, 59), (x, 0, CARRIAGE_WIDTH, HEIGHT))
        pygame.draw.rect(screen, (122, 91, 69), (x + 8, TRAIN_TOP, CARRIAGE_WIDTH - 16, TRAIN_BOTTOM - TRAIN_TOP))
        pygame.draw.rect(screen, (166, 119, 83), (x + 13, TRAIN_TOP + 8, CARRIAGE_WIDTH - 26, TRAIN_BOTTOM - TRAIN_TOP - 16))
        for py in range(TRAIN_TOP + 16, TRAIN_BOTTOM - 12, 12):
            pygame.draw.line(screen, (151, 105, 75), (x + 14, py), (x + CARRIAGE_WIDTH - 14, py), 1)
        for px in range(x + 18, x + CARRIAGE_WIDTH - 16, 18):
            pygame.draw.line(screen, (158, 111, 79), (px, TRAIN_TOP + 10), (px, TRAIN_BOTTOM - 10), 1)

        pygame.draw.rect(screen, (58, 66, 77), (x, 0, CARRIAGE_WIDTH, TRAIN_TOP))
        pygame.draw.rect(screen, (58, 66, 77), (x, TRAIN_BOTTOM, CARRIAGE_WIDTH, HEIGHT - TRAIN_BOTTOM))
        pygame.draw.rect(screen, (117, 125, 132), (x, TRAIN_TOP - 8, CARRIAGE_WIDTH, 12))
        pygame.draw.rect(screen, (117, 125, 132), (x, TRAIN_BOTTOM - 4, CARRIAGE_WIDTH, 12))

        # Windows show two parallax forest layers.
        for wx in (x + 22, x + 162, x + 302):
            for wy in (42, 542):
                window = pygame.Rect(wx + 5, wy + 5, 102, 48)
                pygame.draw.rect(screen, (27, 34, 44), (wx, wy, 112, 58), border_radius=5)
                draw_forest_window(screen, window, camera_x, 1.0)
                pygame.draw.rect(screen, (37, 49, 57), window, 3, border_radius=2)
                pygame.draw.line(screen, (151, 177, 185), (wx + 56, wy + 7), (wx + 56, wy + 51), 2)

        # Smaller individual seats along the upper and lower walls, leaving a clear aisle.
        for sy in (TRAIN_TOP + 18, TRAIN_BOTTOM - 48):
            for sx in (x + 42, x + 252):
                pygame.draw.rect(screen, (54, 34, 39), (sx - 4, sy - 4, 116, 42), border_radius=6)
                pygame.draw.rect(screen, (36, 91, 91), (sx, sy, 108, 34), border_radius=4)
                pygame.draw.rect(screen, (54, 132, 124), (sx + 4, sy + 4, 100, 24), border_radius=3)
                pygame.draw.line(screen, (111, 173, 157), (sx + 10, sy + 6), (sx + 98, sy + 6), 2)
                pygame.draw.rect(screen, (75, 54, 45), (sx + 46, sy + 34, 16, 7))

        lamp = (255, int(205 * light_level), int(145 * light_level))
        for lx in (x + 104, x + 344):
            pygame.draw.rect(screen, (63, 48, 39), (lx - 3, TRAIN_TOP - 17, 62, 13), border_radius=5)
            pygame.draw.rect(screen, lamp, (lx, TRAIN_TOP - 15, 56, 8), border_radius=4)
            pygame.draw.rect(screen, (63, 48, 39), (lx - 3, TRAIN_BOTTOM + 4, 62, 13), border_radius=5)
            pygame.draw.rect(screen, lamp, (lx, TRAIN_BOTTOM + 6, 56, 8), border_radius=4)

        doorway_top = TRAIN_TOP + 94
        doorway_bottom = TRAIN_TOP + 166
        for edge_x in (x, x + CARRIAGE_WIDTH - 8):
            pygame.draw.rect(screen, (34, 40, 49), (edge_x, TRAIN_TOP, 16, TRAIN_BOTTOM - TRAIN_TOP))
            pygame.draw.rect(screen, (136, 125, 112), (edge_x + 4, TRAIN_TOP, 4, TRAIN_BOTTOM - TRAIN_TOP))
            pygame.draw.rect(screen, (17, 25, 34), (edge_x - 1, doorway_top, 18, doorway_bottom - doorway_top))

    # A short overhead connector roof fades in while Kriko is between cars.
    # It is drawn only across the exposed gap, leaving the falling snow visible below.
    if roof_alpha > 0:
        roof_layer = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for index in range(first, last + 1):
            gap_x = round(index * CARRIAGE_PITCH + CARRIAGE_WIDTH - camera_x)
            roof_rect = pygame.Rect(gap_x, TRAIN_TOP - 64, CARRIAGE_GAP, 74)
            pygame.draw.rect(roof_layer, (43, 53, 65, int(roof_alpha)), roof_rect)
            pygame.draw.rect(roof_layer, (132, 143, 151, int(roof_alpha)), (gap_x, TRAIN_TOP - 64, CARRIAGE_GAP, 7))
            pygame.draw.line(roof_layer, (184, 194, 199, int(roof_alpha)), (gap_x + 8, TRAIN_TOP - 49), (gap_x + CARRIAGE_GAP - 8, TRAIN_TOP - 49), 2)
            pygame.draw.rect(roof_layer, (29, 36, 45, int(roof_alpha)), (gap_x + 5, TRAIN_TOP - 4, 5, 15))
            pygame.draw.rect(roof_layer, (29, 36, 45, int(roof_alpha)), (gap_x + CARRIAGE_GAP - 10, TRAIN_TOP - 4, 5, 15))
        screen.blit(roof_layer, (0, 0))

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

    snow_particles = []
    snow_spawn_timer = 0.0
    roof_alpha = 0.0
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
        outside_gap = is_outside_gap(player.x)
        if outside_gap:
            snow_spawn_timer -= dt
            while snow_spawn_timer <= 0:
                snow_spawn_timer += random.uniform(0.025, 0.075)
                gap_left = carriage_index(player.x) * CARRIAGE_PITCH + CARRIAGE_WIDTH
                gap_right = gap_left + CARRIAGE_GAP
                snow_particles.append([random.uniform(gap_left + 3, gap_right - 3),
                                       random.uniform(TRAIN_TOP - 30, TRAIN_BOTTOM + 30),
                                       random.uniform(-22, 22), random.uniform(55, 115),
                                       random.uniform(1.5, 3.2)])
            for flake in snow_particles:
                flake[0] += flake[2] * dt
                flake[1] += flake[3] * dt
            snow_particles = [p for p in snow_particles if p[1] < TRAIN_BOTTOM + 40
                              and gap_left <= p[0] <= gap_right]
        else:
            snow_spawn_timer = 0.0
            snow_particles.clear()

        roof_target = 220.0 if outside_gap else 0.0
        roof_alpha += (roof_target - roof_alpha) * min(1.0, dt * 5.5)
        if abs(roof_target - roof_alpha) < 0.5:
            roof_alpha = roof_target
        draw_train(screen, camera_x, light_level, roof_alpha)
        if outside_gap:
            for fx, fy, drift, fall, radius in snow_particles:
                sx, sy = round(fx - camera_x), round(fy)
                if -5 <= sx <= WIDTH + 5:
                    pygame.draw.circle(screen, (235, 243, 250), (sx, sy), max(1, round(radius)))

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
