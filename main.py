import os
import sys
import pygame

WIDTH, HEIGHT = 960, 640
FPS = 60
MOVE_SPEED = 190
SCALE = 4
FRAME_INTERVAL = 0.13

def resource_path(relative):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, relative)

SPRITES = {
    "down":  {"idle": "Kriko_Idle.png",       "walk": ["Kriko_Walk_1.png", "Kriko_Walk_2.png"]},
    "up":    {"idle": "Kriko_idle_back.png",  "walk": ["Kriko_walk_1_back.png", "Kriko_walk_2_back.png"]},
    "left":  {"idle": "Kriko_Idle_left.png",  "walk": ["Kriko_Walk_1_left.png", "Kriko_Walk_2_left.png"]},
    "right": {"idle": "Kriko_idle_right.png", "walk": ["Kriko_Walk_1_right.png", "Kriko_Walk_2_right.png"]},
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
    moving = False
    anim_time = 0.0
    anim_frame = 0
    running = True

    while running:
        dt = min(clock.tick(FPS) / 1000.0, 0.05)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False

        keys = pygame.key.get_pressed()
        direction = pygame.Vector2(
            int(keys[pygame.K_d] or keys[pygame.K_RIGHT]) - int(keys[pygame.K_a] or keys[pygame.K_LEFT]),
            int(keys[pygame.K_s] or keys[pygame.K_DOWN]) - int(keys[pygame.K_w] or keys[pygame.K_UP])
        )
        moving = direction.length_squared() > 0
        if moving:
            direction = direction.normalize()
            player += direction * MOVE_SPEED * dt
            if abs(direction.x) > abs(direction.y):
                facing = "right" if direction.x > 0 else "left"
            else:
                facing = "down" if direction.y > 0 else "up"
            anim_time += dt
            if anim_time >= FRAME_INTERVAL:
                anim_time %= FRAME_INTERVAL
                anim_frame = 1 - anim_frame
        else:
            anim_time = 0.0
            anim_frame = 0

        player.x = max(32, min(WIDTH - 32, player.x))
        player.y = max(32, min(HEIGHT - 32, player.y))

        screen.fill((25, 29, 39))
        tile = 48
        for y in range(0, HEIGHT, tile):
            for x in range(0, WIDTH, tile):
                if (x // tile + y // tile) % 2 == 0:
                    pygame.draw.rect(screen, (31, 36, 47), (x, y, tile, tile))

        frame = sprites[facing]["walk"][anim_frame] if moving else sprites[facing]["idle"]
        rendered = pygame.transform.scale(frame, (64 * SCALE, 64 * SCALE))
        rect = rendered.get_rect(midbottom=(round(player.x), round(player.y + 18)))
        screen.blit(rendered, rect)

        screen.blit(font.render("KR I K O  |  MOVEMENT TEST", True, (224, 224, 235)), (22, 18))
        screen.blit(small.render("WASD / Arrow keys: move     ESC: quit", True, (165, 174, 192)), (22, 47))
        state = f"Facing: {facing.upper()}   Animation: {'WALK' if moving else 'IDLE'}"
        screen.blit(small.render(state, True, (165, 174, 192)), (22, HEIGHT - 30))
        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()
