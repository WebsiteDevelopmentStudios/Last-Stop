import os
import sys
import math
import pygame

WIDTH, HEIGHT = 960, 640
FPS = 60
WALK_SPEED = 110
SPRINT_SPEED = 190
ANIMATION_STEP = 0.25
SPRINT_ANIMATION_STEP = 0.20
PLAYER_SIZE = 64

# The train is an endless sequence of carriages along the X axis.
TRAIN_TOP = 112
TRAIN_BOTTOM = 528
PLAYER_MIN_Y = TRAIN_TOP + 64
PLAYER_MAX_Y = TRAIN_BOTTOM - 38
CARRIAGE_WIDTH = 480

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

def draw_train(screen, camera_x):
    screen.fill((23, 27, 35))
    # Carriage floor.
    pygame.draw.rect(screen, (83, 77, 69), (0, TRAIN_TOP, WIDTH, TRAIN_BOTTOM - TRAIN_TOP))
    pygame.draw.rect(screen, (105, 97, 85), (0, TRAIN_TOP + 8, WIDTH, TRAIN_BOTTOM - TRAIN_TOP - 16))
    for y in range(TRAIN_TOP + 20, TRAIN_BOTTOM - 12, 48):
        pygame.draw.line(screen, (92, 85, 76), (0, y), (WIDTH, y), 1)

    first_carriage = math.floor(camera_x / CARRIAGE_WIDTH) - 1
    last_carriage = math.floor((camera_x + WIDTH) / CARRIAGE_WIDTH) + 1
    for index in range(first_carriage, last_carriage + 1):
        world_left = index * CARRIAGE_WIDTH
        x = round(world_left - camera_x)

        # Upper and lower train walls.
        pygame.draw.rect(screen, (48, 56, 68), (x, 0, CARRIAGE_WIDTH, TRAIN_TOP))
        pygame.draw.rect(screen, (48, 56, 68), (x, TRAIN_BOTTOM, CARRIAGE_WIDTH, HEIGHT - TRAIN_BOTTOM))
        pygame.draw.rect(screen, (112, 124, 137), (x, TRAIN_TOP - 9, CARRIAGE_WIDTH, 12))
        pygame.draw.rect(screen, (112, 124, 137), (x, TRAIN_BOTTOM - 3, CARRIAGE_WIDTH, 12))

        # Windows along both sides of the carriage.
        for wx in (x + 34, x + 174, x + 314):
            pygame.draw.rect(screen, (24, 37, 51), (wx, 22, 104, 66), border_radius=5)
            pygame.draw.rect(screen, (86, 139, 166), (wx + 5, 27, 94, 56), border_radius=3)
            pygame.draw.line(screen, (158, 190, 202), (wx + 52, 29), (wx + 52, 81), 2)
            pygame.draw.rect(screen, (24, 37, 51), (wx, 552, 104, 66), border_radius=5)
            pygame.draw.rect(screen, (86, 139, 166), (wx + 5, 557, 94, 56), border_radius=3)
            pygame.draw.line(screen, (158, 190, 202), (wx + 52, 559), (wx + 52, 611), 2)

        # Seats and carriage divider.
        for sx in (x + 76, x + 276):
            pygame.draw.rect(screen, (77, 42, 48), (sx, TRAIN_TOP + 22, 86, 42), border_radius=8)
            pygame.draw.rect(screen, (112, 60, 63), (sx + 5, TRAIN_TOP + 27, 76, 30), border_radius=6)
            pygame.draw.rect(screen, (77, 42, 48), (sx, TRAIN_BOTTOM - 64, 86, 42), border_radius=8)
            pygame.draw.rect(screen, (112, 60, 63), (sx + 5, TRAIN_BOTTOM - 59, 76, 30), border_radius=6)
        pygame.draw.rect(screen, (31, 37, 46), (x + CARRIAGE_WIDTH - 10, TRAIN_TOP, 20, TRAIN_BOTTOM - TRAIN_TOP))
        pygame.draw.rect(screen, (128, 137, 146), (x + CARRIAGE_WIDTH - 8, TRAIN_TOP, 5, TRAIN_BOTTOM - TRAIN_TOP))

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
    moving = False
    running = True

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

        direction_name = KEY_DIRECTIONS[held_directions[-1]] if held_directions else None
        moving = direction_name is not None
        keys = pygame.key.get_pressed()
        sprinting = keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]
        move_speed = SPRINT_SPEED if sprinting else WALK_SPEED
        animation_step = SPRINT_ANIMATION_STEP if sprinting else ANIMATION_STEP

        if moving:
            facing = direction_name
            if facing == "left":
                player.x -= move_speed * dt
            elif facing == "right":
                player.x += move_speed * dt
            elif facing == "up":
                player.y -= move_speed * dt
            elif facing == "down":
                player.y += move_speed * dt

            anim_time += dt
            while anim_time >= animation_step:
                anim_time -= animation_step
                anim_step = (anim_step + 1) % 4
        else:
            anim_time = 0.0
            anim_step = 0

        # Solid train walls: Kriko stays inside the carriage.
        player.y = max(PLAYER_MIN_Y, min(PLAYER_MAX_Y, player.y))
        camera_x = player.x - WIDTH / 2
        draw_train(screen, camera_x)

        if moving and anim_step in (0, 2):
            frame = sprites[facing]["walk"][0 if anim_step == 0 else 1]
        else:
            frame = sprites[facing]["idle"]

        rendered = pygame.transform.scale(frame, (PLAYER_SIZE, PLAYER_SIZE))
        rect = rendered.get_rect(midbottom=(WIDTH // 2, round(player.y + 18)))
        screen.blit(rendered, rect)

        screen.blit(font.render("LAST STOP  |  TRAIN TEST", True, (238, 238, 244)), (22, 18))
        screen.blit(small.render("WASD / Arrows: move   SHIFT: sprint   ESC: quit", True, (220, 225, 232)), (22, 47))
        state = f"Facing: {facing.upper()}   {'SPRINT' if moving and sprinting else ('WALK' if moving else 'IDLE')}"
        screen.blit(small.render(state, True, (220, 225, 232)), (22, HEIGHT - 28))
        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()
