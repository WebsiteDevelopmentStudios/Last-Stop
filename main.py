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
TRAIN_TOP = 220
TRAIN_BOTTOM = 420
PLAYER_MIN_Y = TRAIN_TOP + 30
PLAYER_MAX_Y = TRAIN_BOTTOM - 26
CARRIAGE_WIDTH = 420
CARRIAGE_GAP = 76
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
    sprite_dir = os.path.join("assets", "Kriko Sprite")
    for direction, frames in SPRITES.items():
        result[direction] = {
            "idle": pygame.image.load(resource_path(os.path.join(sprite_dir, frames["idle"]))).convert_alpha(),
            "walk": [pygame.image.load(resource_path(os.path.join(sprite_dir, name))).convert_alpha()
                     for name in frames["walk"]],
        }
    return result


def atlas_cells(image, columns, rows):
    cells = []
    width, height = image.get_size()
    for row in range(rows):
        for column in range(columns):
            left = round(column * width / columns)
            top = round(row * height / rows)
            right = round((column + 1) * width / columns)
            bottom = round((row + 1) * height / rows)
            cells.append(image.subsurface((left, top, right - left, bottom - top)).copy())
    return cells


def load_world_assets():
    def load_image(path):
        return pygame.image.load(resource_path(path)).convert_alpha()

    sky = pygame.image.load(resource_path(os.path.join("assets", "skybox", "sky.jpg"))).convert()
    trees_atlas = load_image(os.path.join("assets", "environment", "trees", "trees.png"))
    bushes_atlas = load_image(os.path.join("assets", "environment", "bushes", "bush.png"))
    rocks_atlas = load_image(os.path.join("assets", "environment", "rocks", "rocks.png"))
    return {
        "sky": sky,
        "trees": atlas_cells(trees_atlas, 4, 3),
        "bushes": atlas_cells(bushes_atlas, 9, 4),
        "rocks": atlas_cells(rocks_atlas, 6, 6),
        "roof": load_image(os.path.join("assets", "train", "Train+lidversion.png")),
        "train_frames": [
            load_image(os.path.join("assets", "train", "Train+tracks1.png")),
            load_image(os.path.join("assets", "train", "Train+tracks2.png")),
        ],
    }


def fit_sprite(image, max_width, max_height):
    width, height = image.get_size()
    scale = min(max_width / max(1, width), max_height / max(1, height))
    size = (max(1, round(width * scale)), max(1, round(height * scale)))
    return pygame.transform.scale(image, size)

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
        doorway_top = TRAIN_TOP + 66
        doorway_bottom = TRAIN_TOP + 134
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

def draw_forest_window(screen, rect, elapsed, world_assets):
    # The supplied sky image is the distant backdrop; the sprite atlases sit in
    # independent parallax layers and continue moving even when Kriko is idle.
    sky = pygame.transform.scale(world_assets["sky"], rect.size)
    screen.blit(sky, rect.topleft)
    old_clip = screen.get_clip()
    screen.set_clip(rect)

    far_shift = (elapsed * 13.0) % 150
    near_shift = (elapsed * 48.0) % 115
    horizon = rect.bottom - 2

    for i in range(-2, 5):
        tx = rect.left + i * 42 - far_shift
        tree = fit_sprite(world_assets["trees"][(i + 7) % len(world_assets["trees"])], 38, 48)
        screen.blit(tree, (round(tx), horizon - tree.get_height()))

    for i in range(-3, 7):
        bx = rect.left + i * 25 - near_shift
        bush = fit_sprite(world_assets["bushes"][(i + 12) % len(world_assets["bushes"])], 28, 25)
        screen.blit(bush, (round(bx), horizon - bush.get_height() + 2))

    for i in range(-2, 6):
        rx = rect.left + i * 29 - near_shift * 1.12
        rock = fit_sprite(world_assets["rocks"][(i + 12) % len(world_assets["rocks"])], 19, 13)
        screen.blit(rock, (round(rx), rect.bottom - rock.get_height()))

    screen.set_clip(old_clip)
    pygame.draw.rect(screen, (148, 177, 166), rect, 2)


def draw_train(screen, camera_x, light_level, elapsed, world_assets):
    screen.fill((22, 28, 37))
    first = math.floor(camera_x / CARRIAGE_PITCH) - 1
    last = math.floor((camera_x + WIDTH) / CARRIAGE_PITCH) + 1

    for index in range(first, last + 1):
        world_left = index * CARRIAGE_PITCH
        x = round(world_left - camera_x)
        gap_x = x + CARRIAGE_WIDTH

        # Dark open gap between separate cars, with a real gangway bridge.
        pygame.draw.rect(screen, (10, 17, 25), (gap_x, 0, CARRIAGE_GAP, HEIGHT))
        pygame.draw.rect(screen, (61, 67, 72), (gap_x + 7, TRAIN_TOP + 62, CARRIAGE_GAP - 14, TRAIN_BOTTOM - TRAIN_TOP - 124))
        pygame.draw.rect(screen, (123, 103, 82), (gap_x + 10, TRAIN_TOP + 65, CARRIAGE_GAP - 20, TRAIN_BOTTOM - TRAIN_TOP - 130))
        # Accordion connector sides and metal handrails.
        for fold_x in range(gap_x + 8, gap_x + CARRIAGE_GAP - 5, 8):
            pygame.draw.line(screen, (75, 87, 98), (fold_x, TRAIN_TOP + 5), (fold_x, TRAIN_BOTTOM - 5), 2)
        pygame.draw.line(screen, (160, 169, 174), (gap_x + 7, TRAIN_TOP + 63), (gap_x + 7, TRAIN_BOTTOM - 63), 3)
        pygame.draw.line(screen, (160, 169, 174), (gap_x + CARRIAGE_GAP - 7, TRAIN_TOP + 63), (gap_x + CARRIAGE_GAP - 7, TRAIN_BOTTOM - 63), 3)
        pygame.draw.rect(screen, (31, 38, 46), (gap_x + 12, TRAIN_BOTTOM - 62, CARRIAGE_GAP - 24, 9))
        pygame.draw.rect(screen, (115, 125, 132), (gap_x + 16, TRAIN_BOTTOM - 53, CARRIAGE_GAP - 32, 4))

        # Shorter carriage body.
        pygame.draw.rect(screen, (44, 49, 59), (x, 0, CARRIAGE_WIDTH, HEIGHT))
        pygame.draw.rect(screen, (122, 91, 69), (x + 6, TRAIN_TOP, CARRIAGE_WIDTH - 12, TRAIN_BOTTOM - TRAIN_TOP))
        pygame.draw.rect(screen, (166, 119, 83), (x + 11, TRAIN_TOP + 7, CARRIAGE_WIDTH - 22, TRAIN_BOTTOM - TRAIN_TOP - 14))
        for py in range(TRAIN_TOP + 14, TRAIN_BOTTOM - 8, 12):
            pygame.draw.line(screen, (151, 105, 75), (x + 12, py), (x + CARRIAGE_WIDTH - 12, py), 1)
        for px in range(x + 16, x + CARRIAGE_WIDTH - 12, 18):
            pygame.draw.line(screen, (158, 111, 79), (px, TRAIN_TOP + 9), (px, TRAIN_BOTTOM - 9), 1)

        # Compact roof and undercarriage.
        pygame.draw.rect(screen, (58, 66, 77), (x, 0, CARRIAGE_WIDTH, TRAIN_TOP))
        pygame.draw.rect(screen, (58, 66, 77), (x, TRAIN_BOTTOM, CARRIAGE_WIDTH, HEIGHT - TRAIN_BOTTOM))
        pygame.draw.rect(screen, (117, 125, 132), (x, TRAIN_TOP - 7, CARRIAGE_WIDTH, 10))
        pygame.draw.rect(screen, (117, 125, 132), (x, TRAIN_BOTTOM - 3, CARRIAGE_WIDTH, 10))

        # Snowy forest visible through windows even while Kriko is inside.
        window_rects = []
        for wx in (x + 18, x + 150, x + 282):
            for wy in (91, 489):
                outer = pygame.Rect(wx, wy, 112, 52)
                inner = outer.inflate(-10, -8)
                pygame.draw.rect(screen, (27, 34, 44), outer, border_radius=5)
                draw_forest_window(screen, inner, elapsed, world_assets)
                window_rects.append(inner)
                pygame.draw.rect(screen, (37, 49, 57), outer, 4, border_radius=5)
                pygame.draw.line(screen, (151, 177, 185), (wx + 56, wy + 5), (wx + 56, wy + 47), 2)

        # Smaller seats tucked against the walls, leaving a wide central aisle.
        for sy in (TRAIN_TOP + 15, TRAIN_BOTTOM - 43):
            for sx in (x + 30, x + 240):
                pygame.draw.rect(screen, (54, 34, 39), (sx - 3, sy - 3, 112, 35), border_radius=6)
                pygame.draw.rect(screen, (36, 91, 91), (sx, sy, 106, 29), border_radius=4)
                pygame.draw.rect(screen, (54, 132, 124), (sx + 4, sy + 4, 98, 20), border_radius=3)
                pygame.draw.line(screen, (111, 173, 157), (sx + 10, sy + 6), (sx + 96, sy + 6), 2)

        lamp = (255, int(205 * light_level), int(145 * light_level))
        for lx in (x + 88, x + 298):
            pygame.draw.rect(screen, (63, 48, 39), (lx - 3, TRAIN_TOP - 16, 56, 12), border_radius=5)
            pygame.draw.rect(screen, lamp, (lx, TRAIN_TOP - 14, 50, 7), border_radius=4)

        # End frames leave a central passage into the gangway.
        door_top, door_bottom = TRAIN_TOP + 66, TRAIN_TOP + 134
        for edge_x in (x, x + CARRIAGE_WIDTH - 8):
            pygame.draw.rect(screen, (34, 40, 49), (edge_x, TRAIN_TOP, 16, TRAIN_BOTTOM - TRAIN_TOP))
            pygame.draw.rect(screen, (136, 125, 112), (edge_x + 4, TRAIN_TOP, 4, TRAIN_BOTTOM - TRAIN_TOP))
            pygame.draw.rect(screen, (10, 17, 25), (edge_x - 1, door_top, 18, door_bottom - door_top))

    # The two supplied 100x100 frames are the animated TRAIN exterior,
    # not railway track tiles. Repeat them edge-to-edge at a consistent
    # 100px footprint so the carriage artwork and couplers stay aligned.
    train_frame = world_assets["train_frames"][int(elapsed * 4.0) % 2]
    train_tile = pygame.transform.scale(train_frame, (100, 100))
    train_y = 520
    train_shift = (elapsed * 150.0) % 100.0
    pygame.draw.rect(screen, (25, 30, 38), (0, train_y, WIDTH, 120))
    for tile_index in range(-1, WIDTH // 100 + 2):
        tile_x = round(tile_index * 100 - train_shift)
        screen.blit(train_tile, (tile_x, train_y))

    # Actual railway stays separate underneath the train artwork.
    rail_y = 622
    pygame.draw.rect(screen, (34, 38, 44), (0, rail_y - 8, WIDTH, HEIGHT - rail_y + 8))
    sleeper_shift = (elapsed * 150.0) % 58.0
    for sleeper_index in range(-1, WIDTH // 58 + 2):
        sx = round(sleeper_index * 58 - sleeper_shift)
        pygame.draw.rect(screen, (91, 66, 48), (sx, rail_y - 4, 30, 14), border_radius=2)
    pygame.draw.line(screen, (157, 166, 173), (0, rail_y), (WIDTH, rail_y), 3)
    pygame.draw.line(screen, (157, 166, 173), (0, rail_y + 9), (WIDTH, rail_y + 9), 3)

    # Snow outside the train remains visible through every window.
    snow_layer = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    for index in range(first, last + 1):
        x = round(index * CARRIAGE_PITCH - camera_x)
        for wx in (x + 18, x + 150, x + 282):
            for wy in (91, 489):
                clip = pygame.Rect(wx + 5, wy + 4, 102, 44)
                snow_layer.set_clip(clip)
                for flake in range(9):
                    seed = index * 101 + wx * 3 + wy * 7 + flake * 29
                    fx = int(wx + 8 + ((seed * 17 + elapsed * (24 + flake)) % 96))
                    fy = int(wy + 5 + ((seed * 11 + elapsed * (32 + flake * 2)) % 40))
                    pygame.draw.circle(snow_layer, (232, 241, 249, 220), (fx, fy), 1 + (flake % 2))
                snow_layer.set_clip(None)
    screen.blit(snow_layer, (0, 0))

    shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    shade.fill((5, 8, 14, int(30 + (1.0 - light_level) * 105)))
    screen.blit(shade, (0, 0))

def draw_train_roof(screen, camera_x, roof_alpha, world_assets):
    if roof_alpha <= 0:
        return
    first = math.floor(camera_x / CARRIAGE_PITCH) - 1
    last = math.floor((camera_x + WIDTH) / CARRIAGE_PITCH) + 1
    roof_layer = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    roof_sprite = pygame.transform.scale(world_assets["roof"], (CARRIAGE_WIDTH, TRAIN_TOP))
    roof_sprite.set_alpha(int(roof_alpha))
    for index in range(first, last + 1):
        x = round(index * CARRIAGE_PITCH - camera_x)
        roof_layer.blit(roof_sprite, (x, 0))
        gx = x + CARRIAGE_WIDTH
        pygame.draw.rect(roof_layer, (43, 53, 65, int(roof_alpha)),
                         (gx, TRAIN_TOP - 42, CARRIAGE_GAP, 50))
        pygame.draw.rect(roof_layer, (132, 143, 151, int(roof_alpha)),
                         (gx, TRAIN_TOP - 42, CARRIAGE_GAP, 7))
    screen.blit(roof_layer, (0, 0))


def main():
    pygame.init()
    pygame.display.set_caption("Last Stop | Kriko Movement Test")
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 25)
    small = pygame.font.Font(None, 19)
    sprites = load_sprites()
    world_assets = load_world_assets()
    player = pygame.Vector2(0, (TRAIN_TOP + TRAIN_BOTTOM) / 2)
    facing = "down"
    held_directions = []
    anim_time = 0.0
    anim_step = 0
    running = True

    snow_particles = []
    snow_spawn_timer = 0.0
    roof_alpha = 0.0
    elapsed = 0.0
    bump_timer = random.uniform(7.0, 14.0)
    bump_left = 0.0
    bump_duration = 0.0
    flicker_timer = random.uniform(4.0, 10.0)
    flicker_left = 0.0
    flicker_duration = 0.0
    light_level = 1.0

    while running:
        dt = min(clock.tick(FPS) / 1000.0, 0.05)
        elapsed += dt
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
            if snow_spawn_timer <= 0:
                snow_spawn_timer = random.uniform(0.025, 0.075)
                gap_left = carriage_index(player.x) * CARRIAGE_PITCH + CARRIAGE_WIDTH
                gap_right = gap_left + CARRIAGE_GAP
                snow_particles.append([random.uniform(gap_left + 4, gap_right - 4),
                                       random.uniform(TRAIN_TOP - 15, TRAIN_BOTTOM + 15),
                                       random.uniform(-12, 12), random.uniform(45, 95),
                                       random.uniform(1.0, 2.2)])
            for flake in snow_particles:
                flake[1] += flake[3] * dt
                flake[0] += flake[2] * dt
            gap_left = carriage_index(player.x) * CARRIAGE_PITCH + CARRIAGE_WIDTH
            gap_right = gap_left + CARRIAGE_GAP
            snow_particles = [p for p in snow_particles if p[1] < TRAIN_BOTTOM + 20 and gap_left <= p[0] <= gap_right]
        else:
            snow_spawn_timer = 0.0
            snow_particles.clear()

        roof_target = 220.0 if outside_gap else 0.0
        roof_alpha += (roof_target - roof_alpha) * min(1.0, dt * 5.5)
        if abs(roof_target - roof_alpha) < 0.5:
            roof_alpha = roof_target
        draw_train(screen, camera_x, light_level, elapsed, world_assets)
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
        # The roof is deliberately drawn after Kriko, covering him when he is
        # outside on top of a carriage. Its alpha eases during entry/exit.
        if roof_alpha > 0:
            draw_train_roof(screen, camera_x, roof_alpha, world_assets)

        screen.blit(font.render("LAST STOP  |  TRAIN TEST", True, (238, 238, 244)), (22, 18))
        screen.blit(small.render("WASD / Arrows: move   SHIFT: sprint   ESC: quit", True, (220, 225, 232)), (22, 47))
        state = f"Facing: {facing.upper()}   {'SPRINT' if moving and sprinting else ('WALK' if moving else 'IDLE')}"
        screen.blit(small.render(state, True, (220, 225, 232)), (22, HEIGHT - 28))
        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()
