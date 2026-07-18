import pygame
import random
import math

# 1. 기본 설정
pygame.init()
WIDTH, HEIGHT = 1000, 800
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Survivor Game - Fixed Spawning & Strict Bounds")
clock = pygame.time.Clock()
font = pygame.font.SysFont("arial", 20)
large_font = pygame.font.SysFont("arial", 72)
button_font = pygame.font.SysFont("arial", 40)

# 색상 정의
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (255, 0, 0)
GRAY = (50, 50, 50)
YELLOW = (255, 255, 0)
DARK_YELLOW = (220, 150, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)
SKYBLUE = (135, 206, 235)

# 게임 상수
MAP_LIMIT = 3000
MAP_SIZE = MAP_LIMIT * 2
GRID_SIZE = 100
PLAYER_MAX_HP = 100
INVINCIBLE_DURATION = 700
DASH_DURATION = 200

# 젠 간격 (ms)
SPAWN_INTERVAL_NORMAL = 1200
SPAWN_INTERVAL_ELITE = 10000
SPAWN_INTERVAL_ITEM = 10000 # 아이템 10초 고정

# 미니맵 설정
MINIMAP_SIZE = 150
MINIMAP_MARGIN = 20

def reset_game():
    global player_pos, player_hp, game_start_time, is_dashing, last_shot_time
    global last_hit_time, last_dash_time, enemies, projectiles, items, game_over
    global ATTACK_POWER, ATTACK_SPEED, MOVE_SPEED, dash_cooldown_ms, final_survival_time
    global enemy_timer, elite_timer, item_timer

    player_pos = pygame.Vector2(0, 0)
    player_hp = PLAYER_MAX_HP
    game_start_time = pygame.time.get_ticks()
    is_dashing = False
    last_shot_time = 0
    last_hit_time = -1000
    last_dash_time = -4000

    enemies = []
    projectiles = []
    items = []

    ATTACK_POWER = 10
    ATTACK_SPEED = 1500
    MOVE_SPEED = 5
    dash_cooldown_ms = 4000

    enemy_timer = 0
    elite_timer = 0
    item_timer = 0 # 아이템 타이머 초기화
    game_over = False
    final_survival_time = 0

class Enemy:
    def __init__(self, pos, is_elite=False):
        self.pos = pygame.Vector2(pos)
        self.is_elite = is_elite
        if is_elite:
            self.hp = 50
            self.speed = random.uniform(1.2, 1.8)
            self.radius = 30
            self.color = DARK_YELLOW
        else:
            self.hp = 10
            self.speed = random.uniform(3.0, 4.0)
            self.radius = 15
            self.color = YELLOW

    def move(self, target_pos):
        direction = (target_pos - self.pos)
        if direction.length() > 0:
            self.pos += direction.normalize() * self.speed

    def draw(self, surface, offset):
        r = self.radius
        p1 = self.pos + offset + pygame.Vector2(0, -r)
        p2 = self.pos + offset + pygame.Vector2(-r * 0.86, r * 0.6)
        p3 = self.pos + offset + pygame.Vector2(r * 0.86, r * 0.6)
        pygame.draw.polygon(surface, self.color, [p1, p2, p3])

class Projectile:
    def __init__(self, pos, target_pos):
        self.pos = pygame.Vector2(pos)
        self.speed = 10
        direction = (target_pos - self.pos)
        self.dir = direction.normalize() if direction.length() > 0 else pygame.Vector2(1, 0)

    def update(self):
        self.pos += self.dir * self.speed

    def draw(self, surface, offset):
        pygame.draw.circle(surface, WHITE, (int(self.pos.x + offset.x), int(self.pos.y + offset.y)), 4)

class Item:
    def __init__(self, pos, item_type):
        self.pos = pygame.Vector2(pos)
        self.type = item_type
        self.size = 18

    def get_color(self):
        colors = {'HP': GREEN, 'ATK': RED, 'ASPD': YELLOW, 'SPD': BLUE, 'DASH': SKYBLUE}
        return colors.get(self.type, WHITE)

    def draw(self, surface, offset):
        rect = (self.pos.x + offset.x - 9, self.pos.y + offset.y - 9, self.size, self.size)
        pygame.draw.rect(surface, self.get_color(), rect)

# --- 맵 밖 스폰 방지 함수 ---
def clamp_to_map(pos):
    margin = 30 # 테두리에 너무 딱 붙지 않게 여유값
    x = max(-MAP_LIMIT + margin, min(MAP_LIMIT - margin, pos[0]))
    y = max(-MAP_LIMIT + margin, min(MAP_LIMIT - margin, pos[1]))
    return pygame.Vector2(x, y)

def spawn_enemy(is_elite=False):
    angle = random.uniform(0, 2 * math.pi)
    dist = random.randint(600, 800)
    raw_pos = (player_pos.x + math.cos(angle) * dist, player_pos.y + math.sin(angle) * dist)
    return Enemy(clamp_to_map(raw_pos), is_elite)

def spawn_item():
    angle = random.uniform(0, 2 * math.pi)
    dist = random.randint(200, 600)
    itype = random.choice(['HP', 'ATK', 'ASPD', 'SPD', 'DASH'])
    raw_pos = (player_pos.x + math.cos(angle) * dist, player_pos.y + math.sin(angle) * dist)
    return Item(clamp_to_map(raw_pos), itype)

# 실행 및 루프
reset_game()
running = True
retry_button_rect = pygame.Rect(WIDTH // 2 - 100, HEIGHT // 2 + 100, 200, 60)

while running:
    dt = clock.tick(60)
    current_time = pygame.time.get_ticks()

    if not game_over:
        elapsed_sec = (current_time - game_start_time) // 1000

    for event in pygame.event.get():
        if event.type == pygame.QUIT: running = False
        if game_over and event.type == pygame.MOUSEBUTTONDOWN:
            if retry_button_rect.collidepoint(event.pos): reset_game()

        if not game_over and event.type == pygame.KEYDOWN:
            # 대시
            if event.key == pygame.K_SPACE and current_time - last_dash_time > dash_cooldown_ms:
                is_dashing = True
                last_dash_time = current_time
                keys = pygame.key.get_pressed()
                d_dir = pygame.Vector2(0, 0)
                if keys[pygame.K_w]: d_dir.y -= 1
                if keys[pygame.K_s]: d_dir.y += 1
                if keys[pygame.K_a]: d_dir.x -= 1
                if keys[pygame.K_d]: d_dir.x += 1
                dash_dir = d_dir.normalize() if d_dir.length() > 0 else pygame.Vector2(1,0)

            # 자의적 종료 단축키 R
            if event.key == pygame.K_r:
                game_over = True
                final_survival_time = elapsed_sec

    if not game_over:
        # 이동
        if is_dashing:
            if current_time - last_dash_time < DASH_DURATION:
                player_pos += dash_dir * (MOVE_SPEED * 3)
            else: is_dashing = False
        else:
            keys = pygame.key.get_pressed()
            move_dir = pygame.Vector2(0, 0)
            if keys[pygame.K_w]: move_dir.y -= 1
            if keys[pygame.K_s]: move_dir.y += 1
            if keys[pygame.K_a]: move_dir.x -= 1
            if keys[pygame.K_d]: move_dir.x += 1
            if move_dir.length() > 0: player_pos += move_dir.normalize() * MOVE_SPEED

        player_pos.x = max(-MAP_LIMIT, min(MAP_LIMIT, player_pos.x))
        player_pos.y = max(-MAP_LIMIT, min(MAP_LIMIT, player_pos.y))

        # --- 모든 스폰 타이머 업데이트 ---
        enemy_timer += dt
        if enemy_timer >= SPAWN_INTERVAL_NORMAL:
            enemies.append(spawn_enemy(False)); enemy_timer = 0

        if elapsed_sec >= 100:
            elite_timer += dt
            if elite_timer >= SPAWN_INTERVAL_ELITE:
                enemies.append(spawn_enemy(True)); elite_timer = 0

        # 아이템 타이머 (정확히 10초마다 젠)
        item_timer += dt
        if item_timer >= SPAWN_INTERVAL_ITEM:
            items.append(spawn_item())
            item_timer = 0

        # 전투 로직
        if current_time - last_shot_time > ATTACK_SPEED and enemies:
            closest = min(enemies, key=lambda e: player_pos.distance_to(e.pos))
            projectiles.append(Projectile(player_pos, closest.pos))
            last_shot_time = current_time

        is_hit_invincible = (current_time - last_hit_time < INVINCIBLE_DURATION)
        is_total_invincible = is_hit_invincible or is_dashing

        for p in projectiles[:]:
            p.update()
            if p.pos.distance_to(player_pos) > 1000: projectiles.remove(p); continue
            for e in enemies[:]:
                if p.pos.distance_to(e.pos) < e.radius + 5:
                    e.hp -= ATTACK_POWER
                    if p in projectiles: projectiles.remove(p)
                    if e.hp <= 0: enemies.remove(e)
                    break

        for e in enemies:
            e.move(player_pos)
            if not is_total_invincible and e.pos.distance_to(player_pos) < e.radius + 10:
                player_hp -= 10
                last_hit_time = current_time
                if player_hp <= 0:
                    game_over = True
                    final_survival_time = elapsed_sec

        for item in items[:]:
            if player_pos.distance_to(item.pos) < 25:
                if item.type == 'HP': player_hp = min(PLAYER_MAX_HP, player_hp + 10)
                elif item.type == 'ATK': ATTACK_POWER += 1
                elif item.type == 'ASPD': ATTACK_SPEED = max(200, ATTACK_SPEED - 100)
                elif item.type == 'SPD': MOVE_SPEED += 0.5
                elif item.type == 'DASH': dash_cooldown_ms = max(500, dash_cooldown_ms - 250)
                items.remove(item)

    # 6. 그리기
    offset = pygame.Vector2(WIDTH // 2 - player_pos.x, HEIGHT // 2 - player_pos.y)
    screen.fill(BLACK)

    # 배경 격자
    for x in range(-MAP_LIMIT, MAP_LIMIT + 1, GRID_SIZE):
        pygame.draw.line(screen, GRAY, (x + offset.x, -MAP_LIMIT + offset.y), (x + offset.x, MAP_LIMIT + offset.y))
    for y in range(-MAP_LIMIT, MAP_LIMIT + 1, GRID_SIZE):
        pygame.draw.line(screen, GRAY, (-MAP_LIMIT + offset.x, y + offset.y), (MAP_LIMIT + offset.x, y + offset.y))
    pygame.draw.rect(screen, RED, (-MAP_LIMIT + offset.x, -MAP_LIMIT + offset.y, MAP_SIZE, MAP_SIZE), 5)

    for i in items: i.draw(screen, offset)
    for e in enemies: e.draw(screen, offset)
    for p in projectiles: p.draw(screen, offset)

    # 주인공 효과
    if not game_over:
        if not (is_hit_invincible and (current_time // 50) % 2 == 0):
            pygame.draw.circle(screen, RED, (WIDTH // 2, HEIGHT // 2), 15)
        if is_hit_invincible:
            pygame.draw.circle(screen, WHITE, (WIDTH // 2, HEIGHT // 2), 18, 3)
        if is_dashing:
            pygame.draw.circle(screen, SKYBLUE, (WIDTH // 2, HEIGHT // 2), 22, 2)

    # UI 표시 (요청 양식 준수)
    if not game_over:
        dash_remain = max(0, (dash_cooldown_ms - (current_time - last_dash_time)) / 1000)
        ui_info = [
            f"Time: {elapsed_sec}s",
            f"Pos: ({int(player_pos.x)}, {int(player_pos.y)})",
            f"HP: {player_hp}/{PLAYER_MAX_HP}",
            f"ATK: {ATTACK_POWER} | ASPD: {ATTACK_SPEED/1000:.1f}s",
            f"Move Spd: {MOVE_SPEED:.1f}",
            f"Dash CD: {dash_remain:.1f}s / {dash_cooldown_ms/1000:.1f}s",
            f"Enemies: {len(enemies)}"
        ]
        for i, text in enumerate(ui_info):
            screen.blit(font.render(text, True, WHITE), (20, 20 + i * 25))

    # 미니맵
    m_x, m_y = WIDTH - MINIMAP_SIZE - MINIMAP_MARGIN, MINIMAP_MARGIN
    pygame.draw.rect(screen, (30, 30, 30), (m_x, m_y, MINIMAP_SIZE, MINIMAP_SIZE))
    pygame.draw.rect(screen, WHITE, (m_x, m_y, MINIMAP_SIZE, MINIMAP_SIZE), 1)
    def w2m(pos):
        return (int(m_x + (pos.x + MAP_LIMIT)/MAP_SIZE*MINIMAP_SIZE), int(m_y + (pos.y + MAP_LIMIT)/MAP_SIZE*MINIMAP_SIZE))
    for it in items: pygame.draw.rect(screen, it.get_color(), (*w2m(it.pos), 3, 3))
    for e in enemies:
        e_color = DARK_YELLOW if e.is_elite else YELLOW
        pygame.draw.circle(screen, e_color, w2m(e.pos), 2)
    pygame.draw.circle(screen, RED, w2m(player_pos), 3)

    # 게임 오버
    if game_over:
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA); overlay.fill((0, 0, 0, 220))
        screen.blit(overlay, (0, 0))
        msg = large_font.render("GAME OVER", True, RED)
        time_msg = font.render(f"Final Survival Time: {final_survival_time} seconds", True, WHITE)
        screen.blit(msg, msg.get_rect(center=(WIDTH//2, HEIGHT//2 - 50)))
        screen.blit(time_msg, time_msg.get_rect(center=(WIDTH//2, HEIGHT//2 + 10)))

        btn_color = SKYBLUE if retry_button_rect.collidepoint(pygame.mouse.get_pos()) else WHITE
        pygame.draw.rect(screen, btn_color, retry_button_rect, 2, border_radius=10)
        btn_text = button_font.render("RETRY", True, btn_color)
        screen.blit(btn_text, btn_text.get_rect(center=retry_button_rect.center))

    pygame.display.flip()

pygame.quit()