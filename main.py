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
CARRIAGE_WIDTH = 1000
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
    grass = pygame.image.load(resource_path(os.path.join("assets", "environment", "grass", "grass.jpg"))).convert()
    trees_atlas = load_image(os.path.join("assets", "environment", "trees", "trees.png"))
    bushes_atlas = load_image(os.path.join("assets", "environment", "bushes", "bush.png"))
    rocks_atlas = load_image(os.path.join("assets", "environment", "rocks", "rocks.png"))
    return {
        "sky": sky,
        "grass": grass,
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
        # Keep a clear center aisle so Kriko can pass through the carriage doors.
        # Seat collision zones stop above and below this doorway corridor.
        aisle_top = TRAIN_TOP + 74
        aisle_bottom = TRAIN_TOP + 140
        obstacles.append(pygame.Rect(left + 18, TRAIN_TOP + 12, CARRIAGE_WIDTH - 36, 62))
        obstacles.append(pygame.Rect(left + 18, aisle_bottom, CARRIAGE_WIDTH - 36, TRAIN_BOTTOM - aisle_bottom))
        doorway_top = aisle_top
        doorway_bottom = aisle_bottom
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


def draw_world_background(screen, camera_x, elapsed, world_assets):
    sky = pygame.transform.scale(world_assets["sky"], (WIDTH, HEIGHT))
    screen.blit(sky, (0, 0))

    # Fill the bottom of the scene with a continuous grass landscape.
    ground_top = TRAIN_TOP + 90
    grass_tile = pygame.transform.scale(world_assets["grass"], (256, 256))
    for row_y in range(ground_top, HEIGHT, 256):
        for col_x in range(-256, WIDTH + 256, 256):
            screen.blit(grass_tile, (col_x, row_y))

    # Trees are ten times the previous on-screen render bounds.
    tree_shift = (elapsed * 13.0) % 460.0
    for i in range(-2, 6):
        x = i * 460 - tree_shift
        tree = fit_sprite(world_assets["trees"][(i + 24) % len(world_assets["trees"])], 920, 1080)
        screen.blit(tree, (round(x), ground_top - tree.get_height()))

    # Large bushes sit along the grass edge with varied spacing and scale.
    bush_shift = (elapsed * 34.0) % 330.0
    bush_layout = [(0,0.92),(115,1.18),(260,0.78),(390,1.10),(555,0.88),(700,1.22),(865,0.84),(1010,1.08),(1160,0.96),(1325,1.16)]
    for i, (base_x, scale) in enumerate(bush_layout):
        x = (base_x - bush_shift) % (WIDTH + 420) - 210
        bush = world_assets["bushes"][(i * 3 + 5) % len(world_assets["bushes"])]
        bw, bh = bush.get_size()
        bush = pygame.transform.scale(bush, (max(1, round(bw * 2.8 * scale)), max(1, round(bh * 2.8 * scale))))
        screen.blit(bush, (round(x), ground_top + 115 - bush.get_height()))

    # Scatter rocks across the grass with varied sizes and heights.
    rock_shift = (elapsed * 52.0) % 260.0
    rng = random.Random(8421)
    for i in range(32):
        base_x = rng.randint(0, WIDTH + 520)
        base_y = rng.randint(ground_top + 70, HEIGHT - 12)
        scale = rng.uniform(0.75, 1.65)
        x = (base_x - rock_shift) % (WIDTH + 520) - 80
        rock = world_assets["rocks"][rng.randrange(len(world_assets["rocks"]))]
        rw, rh = rock.get_size()
        rock = pygame.transform.scale(rock, (max(1, round(rw * 1.9 * scale)), max(1, round(rh * 1.9 * scale))))
        screen.blit(rock, (round(x), round(base_y - rock.get_height())))


def draw_train(screen, camera_x, light_level, elapsed, world_assets):
    # The two 100x100 files are animation frames of ONE complete carriage.
    # Alternate them at 4 FPS; do not place both side-by-side.
    frame = world_assets["train_frames"][int(elapsed * 4.0) % 2]
    carriage = pygame.transform.scale(frame, (CARRIAGE_WIDTH, CARRIAGE_WIDTH))
    first = math.floor(camera_x / CARRIAGE_PITCH) - 1
    last = math.floor((camera_x + WIDTH) / CARRIAGE_PITCH) + 1

    # The artwork's transparent 100x100 canvas centers the train vertically.
    # This offset enlarges the visible body to fill the carriage interior.
    sprite_y = TRAIN_TOP - round(CARRIAGE_WIDTH * 0.30)
    for index in range(first, last + 1):
        x = round(index * CARRIAGE_PITCH - camera_x)
        screen.blit(carriage, (x, sprite_y))

    # Draw a visible metal knuckle coupler between adjacent carriages.
    # No black placeholder rectangles: the connector is built from steel
    # plates, a central drawbar, and rounded knuckle shapes.
    for index in range(first, last + 1):
        gap_x = round(index * CARRIAGE_PITCH + CARRIAGE_WIDTH - camera_x)
        cy = TRAIN_TOP + (TRAIN_BOTTOM - TRAIN_TOP) // 2
        steel = (105, 111, 116)
        steel_light = (174, 180, 184)
        steel_dark = (48, 54, 59)
        pygame.draw.rect(screen, steel_dark, (gap_x - 3, cy - 20, CARRIAGE_GAP + 6, 40), border_radius=7)
        pygame.draw.rect(screen, steel, (gap_x + 4, cy - 13, CARRIAGE_GAP - 8, 26), border_radius=8)
        pygame.draw.rect(screen, steel_light, (gap_x + 10, cy - 8, CARRIAGE_GAP - 20, 8), border_radius=4)
        pygame.draw.circle(screen, steel_dark, (gap_x + 13, cy), 17)
        pygame.draw.circle(screen, steel, (gap_x + 13, cy), 11)
        pygame.draw.circle(screen, steel_dark, (gap_x + CARRIAGE_GAP - 13, cy), 17)
        pygame.draw.circle(screen, steel, (gap_x + CARRIAGE_GAP - 13, cy), 11)
        pygame.draw.circle(screen, steel_light, (gap_x + CARRIAGE_GAP // 2, cy), 8)

    # Snow remains visible only in the exposed gap between carriages.
    if is_outside_gap(camera_x + WIDTH / 2):
        snow_layer = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for index in range(first, last + 1):
            gap_x = round(index * CARRIAGE_PITCH + CARRIAGE_WIDTH - camera_x)
            for flake in range(10):
                fx = gap_x + 8 + ((flake * 13 + int(elapsed * (20 + flake))) % max(1, CARRIAGE_GAP - 16))
                fy = TRAIN_TOP + ((flake * 29 + int(elapsed * (28 + flake * 2))) % (TRAIN_BOTTOM - TRAIN_TOP))
                pygame.draw.circle(snow_layer, (232, 241, 249, 220), (fx, fy), 1 + flake % 2)
        screen.blit(snow_layer, (0, 0))

    shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    shade.fill((5, 8, 14, int(30 + (1.0 - light_level) * 105)))
    screen.blit(shade, (0, 0))

def draw_train_roof(screen, camera_x, roof_alpha, world_assets):
    if roof_alpha <= 0:
        return
    first = math.floor(camera_x / CARRIAGE_PITCH) - 1
    last = math.floor((camera_x + WIDTH) / CARRIAGE_PITCH) + 1

    # Roof artwork uses the exact same 100x100 canvas, scale, and placement
    # as the carriage frame. This puts it directly over the seats and floor,
    # while leaving anything outside the carriage (including the tracks) clear.
    roof_sprite = pygame.transform.scale(
        world_assets["roof"], (CARRIAGE_WIDTH, CARRIAGE_WIDTH)
    )
    roof_sprite.set_alpha(int(roof_alpha))
    sprite_y = TRAIN_TOP - round(CARRIAGE_WIDTH * 0.30)
    roof_layer = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    for index in range(first, last + 1):
        x = round(index * CARRIAGE_PITCH - camera_x)
        roof_layer.blit(roof_sprite, (x, sprite_y))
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
        draw_world_background(screen, camera_x, elapsed, world_assets)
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
