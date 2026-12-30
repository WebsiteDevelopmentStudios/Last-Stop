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
PLAYER_SIZE = 74
TRAIN_TOP = 220
TRAIN_BOTTOM = 420
PLAYER_MIN_Y = 70
PLAYER_MAX_Y = HEIGHT - 70
CARRIAGE_WIDTH = 1000
CARRIAGE_GAP = 0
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

    def load_image_folder(folder):
        folder_path = resource_path(os.path.join("assets", "environment", folder))
        filenames = [
            name for name in os.listdir(folder_path)
            if name.lower().endswith((".png", ".jpg", ".jpeg"))
        ]
        # Assets are named "Tree (1).jpg", "Bush (2).jpg", etc.
        # Sort by their embedded number so every image is loaded once,
        # in a stable sequence, without slicing or cropping it into atlas cells.
        filenames.sort(key=lambda name: int("".join(
            character for character in name if character.isdigit()
        ) or 0))
        return [
            pygame.image.load(os.path.join(folder_path, name)).convert_alpha()
            for name in filenames
        ]

    sky = pygame.image.load(resource_path(os.path.join("assets", "skybox", "sky.jpg"))).convert()
    grass = pygame.image.load(resource_path(os.path.join("assets", "environment", "grass", "grass.jpg"))).convert()
    return {
        "sky": sky,
        "grass": grass,
        "trees": load_image_folder("trees"),
        "bushes": load_image_folder("bushes"),
        "rocks": load_image_folder("rocks"),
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

def is_coupler_zone(world_x):
    # The coupler is the narrow black end section in the user's train artwork.
    local_x = world_x - carriage_index(world_x) * CARRIAGE_PITCH
    coupler_zone = 72
    return local_x < coupler_zone or local_x >= CARRIAGE_WIDTH - coupler_zone


def is_outside_gap(world_x):
    # Roof transition is limited to the actual outermost coupler edge.
    local_x = world_x - carriage_index(world_x) * CARRIAGE_PITCH
    return local_x < 8 or local_x >= CARRIAGE_WIDTH - 8

def obstacles_near(x):
    obstacles = []
    first = max(0, math.floor((x - WIDTH) / CARRIAGE_PITCH) - 1)
    last = math.floor((x + WIDTH) / CARRIAGE_PITCH) + 1
    for index in range(first, last + 1):
        left = index * CARRIAGE_PITCH
        # Upper seat row is solid; the lower aisle remains walkable.
        obstacles.append(pygame.Rect(left + 55, TRAIN_TOP + 8, CARRIAGE_WIDTH - 110, 68))
    return obstacles

def move_player(player, dx, dy):
    # Normal carriage floor bounds.
    min_y = TRAIN_TOP + PLAYER_HIT_H / 2 + 2
    max_y = TRAIN_BOTTOM - PLAYER_HIT_H / 2 - 2

    old_x = player.x
    candidate_x = max(0.0, player.x + dx)  # Rear coupler is the hard end of the train.
    # Do not snap the player vertically when stepping onto a narrow coupler.
    # If their current lane would put the hitbox off the coupler deck, reject
    # the sideways step and let them move into the safe lane first.
    if is_coupler_zone(candidate_x):
        coupler_min = TRAIN_TOP + 42 + PLAYER_HIT_H / 2
        coupler_max = TRAIN_BOTTOM - 42 - PLAYER_HIT_H / 2
        if player.y < coupler_min or player.y > coupler_max:
            candidate_x = old_x
    player.x = candidate_x
    if any(player_hitbox(player).colliderect(obstacle)
           for obstacle in obstacles_near(player.x)):
        player.x = old_x

    old_y = player.y
    player.y = max(min_y, min(max_y, player.y + dy))
    if any(player_hitbox(player).colliderect(obstacle)
           for obstacle in obstacles_near(player.x)):
        player.y = old_y
    # Coupler edges are solid: clamp movement there without teleporting.
    if is_coupler_zone(player.x):
        coupler_min = TRAIN_TOP + 42 + PLAYER_HIT_H / 2
        coupler_max = TRAIN_BOTTOM - 42 - PLAYER_HIT_H / 2
        player.y = max(coupler_min, min(coupler_max, player.y))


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

    # Grass is the ground plane beneath the train, not a full-screen overlay.
    ground_top = TRAIN_TOP + 90
    grass_tile = pygame.transform.scale(world_assets["grass"], (256, 256))
    grass_shift = (elapsed * 22.0) % 256.0
    for row_y in range(ground_top, HEIGHT, 256):
        for col_x in range(-256, WIDTH + 256, 256):
            screen.blit(grass_tile, (round(col_x - grass_shift), row_y))

    # Continuous tree parallax: use a fixed repeating spacing and draw every
    # tree whose bounds intersect the screen. This avoids wrap gaps/jumps.
    tree_spacing = 280
    tree_shift = (elapsed * 13.0) % tree_spacing
    tree_height_limit = max(80, ground_top - 18)
    tree_sources = world_assets["trees"]
    first_tree = math.floor((tree_shift - tree_spacing) / tree_spacing)
    last_tree = math.ceil((WIDTH + tree_spacing) / tree_spacing)
    for slot in range(first_tree, last_tree + 1):
        world_slot = slot + math.floor(elapsed * 13.0 / tree_spacing)
        x = round(slot * tree_spacing - tree_shift)
        source = tree_sources[(world_slot + 24) % len(tree_sources)]
        # Remove transparent atlas padding before scaling so the visible tree
        # fills its allotted height instead of appearing tiny or cut off.
        bounds = source.get_bounding_rect()
        visible_tree = source.subsurface(bounds).copy() if bounds.width and bounds.height else source
        tree = fit_sprite(visible_tree, 270, min(360, tree_height_limit + 70))
        # Anchor the trimmed sprite by its visible base; keep the full canopy on-screen.
        screen.blit(tree, (x, ground_top - tree.get_height()))

    # Bushes form a low, sparse line near the grass edge.
    bush_shift = (elapsed * 28.0) % 230.0
    bush_layout = [(35,0.85),(190,1.0),(365,0.78),(545,1.05),(735,0.88),(915,1.0),(1090,0.82)]
    for i, (base_x, scale) in enumerate(bush_layout):
        x = (base_x - bush_shift) % (WIDTH + 300) - 150
        bush = world_assets["bushes"][(i * 3 + 5) % len(world_assets["bushes"])]
        bw, bh = bush.get_size()
        target_w = max(1, round(min(110, bw) * 1.6 * scale))
        target_h = max(1, round(min(75, bh) * 1.6 * scale))
        bush = fit_sprite(bush, target_w, target_h)
        screen.blit(bush, (round(x), ground_top + 105 - bush.get_height()))

    # A small number of rocks are scattered over the ground at varied heights.
    rock_shift = (elapsed * 17.0) % 310.0
    rock_layout = [(55,520,0.9),(155,590,1.1),(285,545,0.8),(405,615,1.0),
                   (555,555,1.15),(675,600,0.85),(805,535,1.0),(930,590,0.9),
                   (1060,555,1.1),(1190,615,0.85)]
    for i, (base_x, base_y, scale) in enumerate(rock_layout):
        x = (base_x - rock_shift) % (WIDTH + 300) - 150
        rock = world_assets["rocks"][(i * 5 + 7) % len(world_assets["rocks"])]
        rw, rh = rock.get_size()
        target_w = max(1, round(min(52, rw) * 1.45 * scale))
        target_h = max(1, round(min(40, rh) * 1.45 * scale))
        rock = fit_sprite(rock, target_w, target_h)
        y = min(HEIGHT - rock.get_height(), base_y)
        screen.blit(rock, (round(x), round(y - rock.get_height())))

def draw_train(screen, camera_x, light_level, elapsed, world_assets):
    # The two 100x100 files are animation frames of ONE complete carriage.
    # Alternate them at 4 FPS; do not place both side-by-side.
    frame = world_assets["train_frames"][int(elapsed * 12.0) % 2]
    carriage = pygame.transform.scale(frame, (CARRIAGE_WIDTH, CARRIAGE_WIDTH))
    first = max(0, math.floor(camera_x / CARRIAGE_PITCH) - 1)
    last = math.floor((camera_x + WIDTH) / CARRIAGE_PITCH) + 1

    # The artwork's transparent 100x100 canvas centers the train vertically.
    # This offset enlarges the visible body to fill the carriage interior.
    sprite_y = TRAIN_TOP - round(CARRIAGE_WIDTH * 0.30)
    # Draw the supplied artwork unchanged. Its own black end pieces are
    # the couplers; do not key out black pixels or paint replacement bars.
    for index in range(first, last + 1):
        x = round(index * CARRIAGE_PITCH - camera_x)
        # The supplied train frame contains its own track artwork at the
        # bottom edge. Pull that strip out and place it beneath the rear car,
        # so the caboose never appears to float at the end of the consist.
        if index == 0:
            track_source = frame.subsurface((0, round(frame.get_height() * 0.82),
                                             frame.get_width(), frame.get_height() - round(frame.get_height() * 0.82)))
            track_strip = pygame.transform.scale(track_source, (CARRIAGE_WIDTH, 150))
            screen.blit(track_strip, (x, TRAIN_BOTTOM - 8))
        screen.blit(carriage, (x, sprite_y))

    shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    shade.fill((5, 8, 14, int(30 + (1.0 - light_level) * 105)))
    screen.blit(shade, (0, 0))

def draw_train_roof(screen, camera_x, roof_alpha, world_assets):
    if roof_alpha <= 0:
        return
    first = max(0, math.floor(camera_x / CARRIAGE_PITCH) - 1)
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
    player = pygame.Vector2(CARRIAGE_WIDTH / 2, (TRAIN_TOP + TRAIN_BOTTOM) / 2)
    facing = "down"
    held_directions = []
    anim_time = 0.0
    anim_step = 0
    running = True

    snow_particles = []
    snow_spawn_timer = 0.0
    roof_alpha = 0.0
    elapsed = 0.0
    tunnel_timer = random.uniform(12.0, 22.0)
    tunnel_left = 0.0
    tunnel_duration = 0.0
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

        flicker_timer -= dt
        if flicker_timer <= 0:
            flicker_duration = random.uniform(0.18, 0.55)
            flicker_left = flicker_duration
            flicker_timer = random.uniform(5.0, 13.0)
        flicker_left = max(0.0, flicker_left - dt)
        light_level = random.uniform(0.48, 0.72) if flicker_left > 0 else 1.0

        # Occasional tunnel passages darken the exterior world only.
        tunnel_timer -= dt
        if tunnel_timer <= 0 and tunnel_left <= 0:
            tunnel_duration = random.uniform(3.0, 6.5)
            tunnel_left = tunnel_duration
            tunnel_timer = random.uniform(18.0, 32.0)
        tunnel_left = max(0.0, tunnel_left - dt)
        # Fade the outside world completely to black during the middle of a tunnel.
        # The train and Kriko are drawn afterward, so the carriage interior stays visible.
        tunnel_elapsed = tunnel_duration - tunnel_left if tunnel_left > 0 else 0.0
        tunnel_strength = min(1.0, max(0.0, tunnel_elapsed), max(0.0, tunnel_left)) if tunnel_left > 0 else 0.0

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
        # Exterior snowfall is continuous. It is drawn behind the train below,
        # so flakes appear through windows but never over the seats/floor.
        snow_spawn_timer -= dt
        while snow_spawn_timer <= 0:
            snow_spawn_timer += random.uniform(0.0025, 0.006)
            snow_particles.append([
                random.uniform(-20, WIDTH + 35),
                random.uniform(-35, HEIGHT - 80),
                random.uniform(-340, -230),
                random.uniform(210, 370),
                random.uniform(2.8, 5.6)
            ])
        if len(snow_particles) > 1800:
            del snow_particles[:len(snow_particles) - 1800]
        for flake in snow_particles:
            flake[0] += flake[2] * dt
            flake[1] += flake[3] * dt
        snow_particles = [p for p in snow_particles if p[0] > -20 and p[1] < HEIGHT + 20]
        roof_target = 220.0 if outside_gap else 0.0
        roof_alpha += (roof_target - roof_alpha) * min(1.0, dt * 5.5)
        if abs(roof_target - roof_alpha) < 0.5:
            roof_alpha = roof_target
        draw_world_background(screen, camera_x, elapsed, world_assets)
        # Snow gusts are fast and dense, drifting down-left with the train's motion.
        for fx, fy, drift, fall, radius in snow_particles:
            if -5 <= fx <= WIDTH + 5 and (fy < TRAIN_TOP - 8 or fy > TRAIN_BOTTOM + 8):
                pygame.draw.line(screen, (235, 243, 250),
                                 (round(fx), round(fy)),
                                 (round(fx - radius * 2.8), round(fy + radius * 1.8)),
                                 max(1, round(radius * 0.7)))

        # Tunnel darkness is applied to the exterior before the train is drawn,
        # keeping the passenger carriage interior unaffected.
        if tunnel_strength > 0:
            tunnel_overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            tunnel_overlay.fill((0, 0, 0, round(255 * tunnel_strength)))
            screen.blit(tunnel_overlay, (0, 0))

        # Barely perceptible carriage vibration, with a stronger constant rattle
        # for Kriko while outside on the coupler/roof.
        train_shake_x = math.sin(elapsed * 17.0) * 0.65
        train_shake_y = math.sin(elapsed * 13.0) * 0.55
        outside_gap = is_outside_gap(player.x)
        draw_train(screen, camera_x + train_shake_x, light_level, elapsed, world_assets)

        if moving and anim_step in (0, 2):
            frame = sprites[facing]["walk"][0 if anim_step == 0 else 1]
        else:
            frame = sprites[facing]["idle"]
        rendered = pygame.transform.scale(frame, (PLAYER_SIZE, PLAYER_SIZE))
        if outside_gap:
            player_shake_x = math.sin(elapsed * 31.0) * 3.2
            player_shake_y = math.sin(elapsed * 27.0 + 0.8) * 2.8
        else:
            player_shake_x = math.sin(elapsed * 8.0) * 0.7
            player_shake_y = math.sin(elapsed * 6.5 + 0.8) * 0.55
        rect = rendered.get_rect(midbottom=(
            round(WIDTH // 2 + player_shake_x),
            round(player.y + 18 + player_shake_y + train_shake_y)
        ))
        screen.blit(rendered, rect)
        # The roof is deliberately drawn after Kriko, covering him when he is
        # outside on top of a carriage. Its alpha eases during entry/exit.
        if roof_alpha > 0:
            draw_train_roof(screen, camera_x + train_shake_x, roof_alpha, world_assets)

        screen.blit(font.render("LAST STOP  |  TRAIN TEST", True, (238, 238, 244)), (22, 18))
        screen.blit(small.render("WASD / Arrows: move   SHIFT: sprint   ESC: quit", True, (220, 225, 232)), (22, 47))
        state = f"Facing: {facing.upper()}   {'SPRINT' if moving and sprinting else ('WALK' if moving else 'IDLE')}"
        screen.blit(small.render(state, True, (220, 225, 232)), (22, HEIGHT - 28))
        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()
