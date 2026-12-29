import os
import sys
import pygame

WIDTH, HEIGHT = 960, 640
FPS = 60
WALK_SPEED = 110
SPRINT_SPEED = 190
SCALE = 1  # Native 64x64 sprite size.
# Normal walk cycle is 4 FPS; sprint adds 1 FPS.
ANIMATION_STEP = 0.25
SPRINT_ANIMATION_STEP = 0.20

def resource_path(relative):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, relative)

SPRITES = {
    "down":  {"idle": "Kriko_Idle.png",       "walk": ["Kriko_Walk_1.png", "Kriko_Walk_2.png"]},
    "up":    {"idle": "Kriko_idle_back.png",  "walk": ["Kriko_walk_1_back.png", "Kriko_walk_2_back.png"]},
    "left":  {"idle": "Kriko_Idle_left.png",  "walk": ["Kriko_Walk_1_left.png", "Kriko_Walk_2_left.png"]},
    "right": {"idle": "Kriko_idle_right.png", "walk": ["Kriko_Walk_1_right.png", "Kriko_Walk_2_right.png"]},
}

# A newly pressed direction takes priority over any direction already held.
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

def main():
    pygame.init()
    pygame.display.set_caption("Last Stop | Kriko Movement Test")
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 25)
    small = pygame.font.Font(None, 19)
    sprites = load_sprites()
    player = pygame.Vector2(WIDTH / 2, HEIGHT / 2)
    facing = "down"

    # Ordered list of currently held direction keys. The last one pressed wins.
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
                player.x += MOVE_SPEED * dt
            elif facing == "up":
                player.y -= MOVE_SPEED * dt
            elif facing == "down":
                player.y += MOVE_SPEED * dt

            anim_time += dt
            while anim_time >= animation_step:
                anim_time -= animation_step
                anim_step = (anim_step + 1) % 4
        else:
            # Stop on the directional idle sprite and restart the walk cycle cleanly.
            anim_time = 0.0
            anim_step = 0

        player.x = max(32, min(WIDTH - 32, player.x))
        player.y = max(32, min(HEIGHT - 32, player.y))

        screen.fill((25, 29, 39))
        tile = 48
        for y in range(0, HEIGHT, tile):
            for x in range(0, WIDTH, tile):
                if (x // tile + y // tile) % 2 == 0:
                    pygame.draw.rect(screen, (31, 36, 47), (x, y, tile, tile))

        # Four-step cycle: walk frame 1, idle, walk frame 2, idle.
        if moving and anim_step in (0, 2):
            frame = sprites[facing]["walk"][0 if anim_step == 0 else 1]
        else:
            frame = sprites[facing]["idle"]

        rendered = pygame.transform.scale(frame, (64, 64))
        rect = rendered.get_rect(midbottom=(round(player.x), round(player.y + 18)))
        screen.blit(rendered, rect)

        screen.blit(font.render("KR I K O  |  MOVEMENT TEST", True, (224, 224, 235)), (22, 18))
        screen.blit(small.render("WASD / Arrows: move   SHIFT: sprint   ESC: quit", True, (165, 174, 192)), (22, 47))
        state = f"Facing: {facing.upper()}   Animation: {'SPRINT' if moving and sprinting else ('WALK' if moving else 'IDLE')}"
        screen.blit(small.render(state, True, (165, 174, 192)), (22, HEIGHT - 30))
        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()
