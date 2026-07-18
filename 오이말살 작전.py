# 오이 뽑아서 돈 모으세요
import pygame
import sys
import random
import math
import contextlib
import io

pygame.init()

# =========================
# 화면 설정
# =========================
WIDTH, HEIGHT = 1000, 800
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("오이 말살작전")
clock = pygame.time.Clock()

# =========================
# 색상
# =========================
BLACK, WHITE = (0, 0, 0), (255, 255, 255)
LIGHT_GREEN, GREEN = (150, 255, 150), (0, 200, 0)
GRAY, DARK_GRAY = (180, 180, 180), (40, 40, 40)
BLUE, YELLOW, RED = (80, 100, 255), (255, 255, 0), (255, 80, 80)
BROWN = (180, 120, 80)
TAB_ACTIVE = (60, 90, 60)
TAB_INACTIVE = (70, 70, 70)

# =========================
# 폰트
# =========================
font = pygame.font.Font("fonts.ttf", 36)
small_font = pygame.font.Font("fonts.ttf", 24)

# =========================
# 인트로 & 게임 데이터
# =========================
intro_lines = [
    "나는 오이를 정말 싫어한다.", "그날, 친구와 함께 김밥을 시켰다.",
    "나는 분명히 말했다. 오이는 빼달라고...", "하지만 김밥 속엔, 오이가 잔뜩 들어있었다.",
    "입 안에 퍼지는 그 밍밍한 식감과 비누 향기!!!", "순간, 머릿속이 하얘졌다.",
    "내가 배신을 당한건가?", "친구를 한 대 때리고 싶을 만큼 화가 났다.",
    "하지만 그 친구는 정말 착한 애였다.", "나 때문에 미안해할 얼굴이 떠올랐다.",
    "결국 아무 말도 하지 못했다.", "대신, 그 분노는 사라지지 않았다.",
    "나는 방향을 바꾸기로 했다.", "문제는 사람이 아니었다.",
    "오이였다.", "그래서 결심했다.", "세상에서, 모든 오이를 말살하기로."
]

# 오이 종류별 기준 판매가 (정찰제, 추후 삼촌 기분에 따라 변동 예정)
CUCUMBER_TYPES = {
    "조잡한 오이": 1, "평범한 오이": 5, "싱싱한 오이": 25, "소나무 오이": 100,
    "감염된 오이": 1, "변형 오이": 1000, "석탄 오이": 1500, "철 오이": 2000,
    "금 오이": 5000, "다이아몬드 오이": 10000
}
inventory = {name: 0 for name in CUCUMBER_TYPES}

# 괭이 6단계 — pity: 천장(확정), luck: 매 클릭 1/N 확률
TOOLS = [
    {"name": "나무 괭이", "price": 0, "pity": 30, "luck": 30},
    {"name": "돌 괭이", "price": 100, "pity": 25, "luck": 25},
    {"name": "철 괭이", "price": 1000, "pity": 20, "luck": 20},
    {"name": "금 괭이", "price": 10000, "pity": 15, "luck": 15},
    {"name": "다이아 괭이", "price": 100000, "pity": 10, "luck": 10},
    {"name": "네더라이트 괭이", "price": 1000000, "pity": 1, "luck": 1},
]

# 흙 5단계 — unlock_at: 총 채굴 수 달성 시 자동 해금
BLOCKS = [
    {
        "name": "집앞 흙",
        "unlock_at": 0,
        "drops": [("조잡한 오이", 90), ("평범한 오이", 10)],
    },
    {
        "name": "아파트 텃밭",
        "unlock_at": 100,
        "drops": [("평범한 오이", 90), ("싱싱한 오이", 10)],
    },
    {
        "name": "뒷산",
        "unlock_at": 1000,
        "drops": [("소나무 오이", 90), ("싱싱한 오이", 10)],
    },
    {
        "name": "옆집아저씨의 비밀 인조 흙",
        "unlock_at": 10000,
        "drops": [
            ("평범한 오이", 20), ("싱싱한 오이", 20), ("소나무 오이", 20),
            ("감염된 오이", 20), ("변형 오이", 20),
        ],
    },
    {
        "name": "심층암",
        "unlock_at": 100000,
        "drops": [
            ("석탄 오이", 50), ("철 오이", 30), ("금 오이", 15), ("다이아몬드 오이", 5),
        ],
    },
]

# 뒷골목 — 비밀 인조 흙 해금 후 감염된 오이 고가 매입
INFECTED_ALLEY_PRICE = 2000
INFECTED_NAME = "감염된 오이"

# =========================
# 상태 및 변수
# =========================
state = "intro"  # intro, tutorial, game, shop, alley
intro_index = 0
last_time = pygame.time.get_ticks()
delay = 2500
money = 0
total_mined = 0          # 지금까지 캔 오이 수 (판매해도 감소 안 함)
current_tool_idx = 0      # 0=나무 … 5=네더라이트 (tool1~6)
current_block_lvl = 1     # 1~5 (block1~5)
shop_tab = "sell"         # sell | buy
shop_sell_rows = []       # draw_shop_sell에서 갱신: {"name", "rect"}
shop_buy_rows = []        # draw_shop_buy에서 갱신: {"idx", "rect", "can_buy"}
shop_toast = None         # 상점 피드백 {"text", "until", "color"?}
block_unlock_toast = None # 흙 해금 알림
alley_sell_row = None     # 뒷골목 감염 오이 판매 영역
fail_stack = 0

# 애니메이션 변수
is_swinging = False
swing_start_time = 0
SWING_DURATION = 280
BASE_TOOL_ANGLE = 60      # 괭이 기본 기울기 (흔들림은 이 각도 위에 더해짐)
SWING_ANGLE_AMPLITUDE = 18
found_texts = []

# 튜토리얼
tutorial_stage = 0
tutorial_clicks = 0
tutorial_end_time = 0
yes_button = pygame.Rect(520, 700, 180, 70)
no_button = pygame.Rect(730, 700, 180, 70)
help_button = pygame.Rect(470, 700, 220, 70)
smart_button = pygame.Rect(710, 700, 250, 70)
effects = []
block_particles = []
bounce_active = False
bounce_start_time = 0
bounce_duration = 100
BLOCK_DISPLAY_SIZE = 300

# =========================
# 이미지 로드
# =========================
@contextlib.contextmanager
def _suppress_libpng_stderr():
    """PNG cHRM 메타데이터 경고(libpng warning) 출력 억제."""
    saved = sys.stderr
    sys.stderr = io.StringIO()
    try:
        yield
    finally:
        sys.stderr = saved

def load_img(path, size):
    with _suppress_libpng_stderr():
        surf = pygame.image.load(path).convert_alpha()
    return pygame.transform.scale(surf, size)

def load_bg(path, size):
    with _suppress_libpng_stderr():
        surf = pygame.image.load(path).convert()
    return pygame.transform.scale(surf, size)

cucumber_img = load_img("cucumber.png", (300, 600))
small_cucumber_img = load_img("cucumber.png", (60, 120))
uncle_img = load_img("uncle.png", (392, 636))

block_images = [load_img(f"block{i}.png", (300, 300)) for i in range(1, 6)]
tool_images = [load_img(f"tool{i}.png", (100, 100)) for i in range(1, 7)]

bgs = [load_bg(f"bg{i}.png", (1000, 500)) for i in range(1, 7)]
bg_x, bg_y = 0, HEIGHT - 500

# 버튼 및 영역
field_rect = pygame.Rect(300, 0, 700, 800)
skip_rect = pygame.Rect(WIDTH - 120, 20, 100, 40)
shop_btn_rect = pygame.Rect(30, 80, 240, 60)
shop_exit_btn = pygame.Rect(850, 20, 120, 50)
shop_tab_sell = pygame.Rect(50, 100, 180, 50)
shop_tab_buy = pygame.Rect(240, 100, 180, 50)
shop_sell_all_btn = pygame.Rect(620, 160, 330, 48)
shop_alley_btn = pygame.Rect(30, 730, 240, 50)
alley_back_btn = pygame.Rect(850, 20, 120, 50)

# =========================
# 게임 로직 함수
# =========================
def get_small_block_img():
    return pygame.transform.scale(block_images[current_block_lvl - 1], (40, 40))

def get_block_scale():
    curr = pygame.time.get_ticks()
    if bounce_active and curr - bounce_start_time < bounce_duration:
        return 1.1
    return 1.0

def get_block_rect():
    """화면에 그려지는 흙 이미지의 실제 클릭 영역."""
    scale = get_block_scale()
    size = int(BLOCK_DISPLAY_SIZE * scale)
    rect = pygame.Rect(0, 0, size, size)
    rect.center = field_rect.center
    return rect

def is_block_clicked(pos):
    return get_block_rect().collidepoint(pos)

def get_current_tool():
    return TOOLS[current_tool_idx]

def get_pity_threshold():
    return get_current_tool()["pity"]

def roll_tool_luck():
    """현재 괭이의 매 클릭 행운 판정 (1/luck 확률, luck=1이면 항상 성공)."""
    luck = get_current_tool()["luck"]
    return random.randint(1, luck) == 1

def is_alley_unlocked():
    """비밀 인조 흙(4단계) 해금 시 뒷골목 개방."""
    return total_mined >= BLOCKS[3]["unlock_at"]

def update_block_level():
    """총 채굴 수에 따라 흙 단계 자동 해금."""
    global current_block_lvl, block_unlock_toast
    new_lvl = 1
    for i, block in enumerate(BLOCKS):
        unlock_at = block["unlock_at"]
        if unlock_at is None:
            break
        if total_mined >= unlock_at:
            new_lvl = i + 1
    if new_lvl > current_block_lvl:
        block_unlock_toast = {
            "text": f"흙 업그레이드! {BLOCKS[new_lvl - 1]['name']}",
            "until": pygame.time.get_ticks() + 2000,
        }
    current_block_lvl = new_lvl

def roll_block_drop():
    """현재 흙 단계의 드롭표에서 가중치 랜덤."""
    drops = BLOCKS[current_block_lvl - 1]["drops"]
    r = random.random() * 100
    cumulative = 0
    for name, pct in drops:
        cumulative += pct
        if r < cumulative:
            return name
    return drops[-1][0]

def inventory_sell_total():
    """보유 오이 전부 판매 시 받을 골드."""
    return sum(
        inventory[name] * CUCUMBER_TYPES[name]
        for name in CUCUMBER_TYPES
        if inventory[name] > 0
    )

def sell_cucumber(name, amount=None, unit_price=None):
    """오이 판매. amount=None이면 해당 종류 전량. unit_price로 특수 매입가 지정 가능."""
    global money
    count = inventory[name]
    if count <= 0:
        return 0
    actual = count if amount is None else min(amount, count)
    price = CUCUMBER_TYPES[name] if unit_price is None else unit_price
    earned = actual * price
    inventory[name] -= actual
    money += earned
    return earned

def show_shop_toast(text, color=YELLOW, duration=900):
    global shop_toast
    shop_toast = {"text": text, "until": pygame.time.get_ticks() + duration, "color": color}

def show_sell_result(before_money, label=""):
    """실제 money 변화량으로 토스트 표시 (표시 금액 불일치 방지)."""
    delta = money - before_money
    if delta > 0:
        suffix = f" ({label})" if label else ""
        show_shop_toast(f"+{delta:,} G{suffix}")

def sell_entire_inventory():
    """소지 중인 모든 오이 종류를 한 번에 판매."""
    before = money
    for name in CUCUMBER_TYPES:
        if inventory[name] > 0:
            sell_cucumber(name)
    show_sell_result(before, "전체 판매")
    return money - before

def try_shop_sell_click(pos, sell_all=False):
    for row in shop_sell_rows:
        if row["rect"].collidepoint(pos):
            before = money
            name = row["name"]
            if sell_all:
                sell_cucumber(name)
            else:
                sell_cucumber(name, 1)
            show_sell_result(before)
            return True
    return False

def buy_tool(tool_idx):
    """다음 단계 괭이만 구매 가능. 성공 시 True."""
    global money, current_tool_idx
    if tool_idx != current_tool_idx + 1:
        return False
    if tool_idx >= len(TOOLS):
        return False

    tool = TOOLS[tool_idx]
    price = tool["price"]
    if money < price:
        show_shop_toast(f"골드 부족! ({price:,}G 필요)", RED)
        return False

    money -= price
    current_tool_idx = tool_idx
    show_shop_toast(f"{tool['name']} 구매 완료!", LIGHT_GREEN)
    return True

def try_alley_sell_click(pos, sell_all=False):
    global alley_sell_row
    if not alley_sell_row or not alley_sell_row["rect"].collidepoint(pos):
        return False
    before = money
    if sell_all:
        sell_cucumber(INFECTED_NAME, unit_price=INFECTED_ALLEY_PRICE)
    else:
        sell_cucumber(INFECTED_NAME, 1, unit_price=INFECTED_ALLEY_PRICE)
    show_sell_result(before, "뒷골목")
    return True

def try_shop_buy_click(pos):
    for row in shop_buy_rows:
        if not row["rect"].collidepoint(pos):
            continue
        idx = row["idx"]
        if idx <= current_tool_idx:
            show_shop_toast("이미 보유한 도구입니다.", GRAY)
            return True
        if idx > current_tool_idx + 1:
            show_shop_toast("이전 단계 괭이를 먼저 구매하세요.", GRAY)
            return True
        buy_tool(idx)
        return True
    return False

def spawn_found_text(name):
    found_texts.append({
        "text": name,
        "x": field_rect.centerx,
        "y": field_rect.centery - 120,
        "start": pygame.time.get_ticks(),
    })

def add_cucumber(name, count=1):
    global total_mined
    inventory[name] += count
    total_mined += count
    update_block_level()

def try_spawn():
    global fail_stack, is_swinging, swing_start_time, bounce_active, bounce_start_time
    is_swinging = True
    swing_start_time = pygame.time.get_ticks()
    bounce_active = True
    bounce_start_time = pygame.time.get_ticks()

    fail_stack += 1
    cx, cy = field_rect.centerx, field_rect.centery
    for _ in range(2):
        block_particles.append({
            "x": cx, "y": cy,
            "vx": random.uniform(-5, 5),
            "vy": random.uniform(-7, -3),
            "gravity": 0.4,
            "start": pygame.time.get_ticks(),
        })

    pity = get_pity_threshold()
    if fail_stack >= pity or roll_tool_luck():
        res = roll_block_drop()
        add_cucumber(res)
        spawn_found_text(res)
        fail_stack = 0
        effects.append({
            "x": cx, "y": cy,
            "vx": random.uniform(-3, 3),
            "vy": -8,
            "gravity": 0.35,
            "start": pygame.time.get_ticks(),
        })

# =========================
# 화면 그리기 함수
# =========================
def update_intro():
    """인트로 대사 진행. 마지막 대사 후 튜토리얼로 전환."""
    global intro_index, last_time, state
    if pygame.time.get_ticks() - last_time <= delay:
        return
    last_time = pygame.time.get_ticks()
    if intro_index < len(intro_lines) - 1:
        intro_index += 1
    else:
        state = "tutorial"

def draw_intro():
    idx = min(intro_index, len(intro_lines) - 1)
    screen.fill(BLACK)
    bg_idx = 0
    if idx in [1, 2]:
        bg_idx = 1
    elif idx in [3, 4]:
        bg_idx = 2
    elif idx in [5, 6, 7]:
        bg_idx = 3
    elif idx in [8, 9, 10]:
        bg_idx = 4
    elif idx >= 11:
        bg_idx = 5
    screen.blit(bgs[bg_idx], (bg_x, bg_y))

    txt = font.render(intro_lines[idx], True, LIGHT_GREEN)
    screen.blit(txt, (WIDTH // 2 - txt.get_width() // 2, (bg_y // 2) - txt.get_height() // 2))
    pygame.draw.rect(screen, GRAY, skip_rect)
    screen.blit(small_font.render("SKIP", True, BLACK), (skip_rect.x + 25, skip_rect.y + 10))

def draw_found_texts(curr):
    for ft in found_texts[:]:
        ft["y"] -= 1.2
        elapsed = curr - ft["start"]
        alpha = max(0, 255 - elapsed // 3)
        title = small_font.render(ft["text"], True, LIGHT_GREEN)
        sub = small_font.render("발견!", True, YELLOW)
        title.set_alpha(alpha)
        sub.set_alpha(alpha)
        cx = ft["x"]
        screen.blit(title, (cx - title.get_width() // 2, ft["y"]))
        screen.blit(sub, (cx - sub.get_width() // 2, ft["y"] + 28))
        if elapsed > 1200:
            found_texts.remove(ft)

def draw_owned_inventory_list(start_y):
    """보유 오이를 종류별 개수로 표시."""
    screen.blit(small_font.render("보유 오이", True, GREEN), (30, start_y))
    y = start_y + 28
    for name in CUCUMBER_TYPES:
        count = inventory[name]
        if count > 0:
            line = small_font.render(f"  {name}  ×{count}", True, LIGHT_GREEN)
            screen.blit(line, (30, y))
            y += 24
    return y

def draw_mouse_counter(pos):
    """클릭 누적 카운터 (3번 코드와 동일)."""
    text = small_font.render(str(fail_stack), True, WHITE)
    screen.blit(text, (pos[0] + 10, pos[1] + 10))

def draw_game_ui():
    screen.fill(BLACK)

    pygame.draw.rect(screen, BLUE, shop_btn_rect, 3)
    screen.blit(small_font.render("옆집 방문하기", True, BLUE), (50, 100))

    # 노란 박스: 목표 진행 (지금까지 캔 오이 — 판매해도 유지)
    pygame.draw.rect(screen, YELLOW, (30, 155, 240, 55), 3)
    mined_txt = small_font.render(f"{total_mined:,} / 1M", True, YELLOW)
    screen.blit(mined_txt, (40, 172))

    # 초록 박스: 보유 골드
    pygame.draw.rect(screen, GREEN, (30, 220, 240, 55), 3)
    screen.blit(small_font.render(f"{money:,} G", True, GREEN), (90, 237))

    list_end_y = draw_owned_inventory_list(290)

    tool_y = max(list_end_y + 12, 480)
    screen.blit(
        small_font.render(f"괭이: {TOOLS[current_tool_idx]['name']}", True, GRAY),
        (30, tool_y),
    )
    block = BLOCKS[current_block_lvl - 1]
    screen.blit(small_font.render(f"흙: {block['name']}", True, GRAY), (30, tool_y + 28))
    next_block = next(
        (b for b in BLOCKS if b["unlock_at"] is not None and total_mined < b["unlock_at"]),
        None,
    )
    if next_block:
        need = next_block["unlock_at"] - total_mined
        screen.blit(
            small_font.render(f"다음 흙까지 {need:,}개", True, GRAY),
            (30, tool_y + 52),
        )

    pygame.draw.rect(screen, BROWN, field_rect)

    scale = get_block_scale()
    block_surf = block_images[current_block_lvl - 1]
    scaled_block = pygame.transform.scale(
        block_surf, (int(BLOCK_DISPLAY_SIZE * scale), int(BLOCK_DISPLAY_SIZE * scale))
    )
    screen.blit(scaled_block, scaled_block.get_rect(center=field_rect.center))

    curr = pygame.time.get_ticks()
    small_block = get_small_block_img()
    for e in effects[:]:
        e["vy"] += e["gravity"]
        e["x"] += e["vx"]
        e["y"] += e["vy"]
        screen.blit(small_cucumber_img, (e["x"], e["y"]))
        if curr - e["start"] > 1000:
            effects.remove(e)

    for p in block_particles[:]:
        p["vy"] += p["gravity"]
        p["x"] += p["vx"]
        p["y"] += p["vy"]
        screen.blit(small_block, (p["x"], p["y"]))
        if curr - p["start"] > 700:
            block_particles.remove(p)

    draw_found_texts(curr)

    if block_unlock_toast and curr < block_unlock_toast["until"]:
        msg = small_font.render(block_unlock_toast["text"], True, LIGHT_GREEN)
        screen.blit(msg, (field_rect.centerx - msg.get_width() // 2, 40))

def draw_tool_follower():
    """마우스를 따라다니는 괭이 — 기본 -30°, 클릭 시 까딱 흔들림."""
    global is_swinging
    m_pos = pygame.mouse.get_pos()
    angle = BASE_TOOL_ANGLE

    if is_swinging:
        elapsed = pygame.time.get_ticks() - swing_start_time
        if elapsed < SWING_DURATION:
            angle = BASE_TOOL_ANGLE + SWING_ANGLE_AMPLITUDE * math.sin(elapsed * 0.035)
        else:
            is_swinging = False

    tool_surf = tool_images[current_tool_idx]
    rotated = pygame.transform.rotate(tool_surf, angle)
    rect = rotated.get_rect(center=(m_pos[0], m_pos[1] + 10))
    screen.blit(rotated, rect)

def draw_tutorial():
    draw_game_ui()

    if tutorial_stage in (0, 2):
        overlay = pygame.Surface((WIDTH, HEIGHT))
        overlay.set_alpha(150)
        overlay.fill((80, 80, 80))
        screen.blit(overlay, (0, 0))

    screen.blit(uncle_img, (-60, HEIGHT - 500))

    if tutorial_stage == 0:
        lines = [
            "이 동네에 처음 이사온 모양이군.",
            "내가 오이를 파는 방법을 알려주겠네!",
            "어떤가? 배워보겠나?",
        ]
        for i, line in enumerate(lines):
            screen.blit(small_font.render(line, True, YELLOW), (430, 550 + i * 45))
        pygame.draw.rect(screen, GREEN, yes_button)
        pygame.draw.rect(screen, RED, no_button)
        screen.blit(small_font.render("예", True, BLACK), (yes_button.x + 70, yes_button.y + 20))
        screen.blit(small_font.render("아뇨", True, BLACK), (no_button.x + 50, no_button.y + 20))

    elif tutorial_stage == 1:
        lines = [
            "밝은 청년이군.",
            "그래, 저 흙 보이지?",
            "저걸 마우스로 누르면 땅을 팔 수 있네.",
            "운이 좋으면 오이를 발견할 수도 있지.",
            "한번 해보시게나!",
        ]
        for i, line in enumerate(lines):
            screen.blit(small_font.render(line, True, YELLOW), (430, 570 + i * 40))
        count_text = font.render(f"{tutorial_clicks} / 30", True, WHITE)
        screen.blit(count_text, (620, 450))

    elif tutorial_stage == 2:
        lines = [
            "오이를 싫어하는 기가 바로 느껴지는군…",
            "나의 도움 없이 할 수 있겠나?",
        ]
        for i, line in enumerate(lines):
            screen.blit(small_font.render(line, True, YELLOW), (430, 570 + i * 40))
        pygame.draw.rect(screen, GREEN, help_button)
        pygame.draw.rect(screen, BLUE, smart_button)
        screen.blit(
            small_font.render("잘못 말한거에요 도와주세요", True, BLACK),
            (help_button.x + 10, help_button.y + 20),
        )
        screen.blit(
            small_font.render("나는 아주 똑1똑하다", True, WHITE),
            (smart_button.x + 20, smart_button.y + 20),
        )

    elif tutorial_stage == 3:
        lines = [
            "좋군! 힘이 세구먼.",
            "오이를 찾으면 골드로 바꿔주겠네.",
            "필요하면 언제든 찾아오게나!",
        ]
        for i, line in enumerate(lines):
            screen.blit(small_font.render(line, True, YELLOW), (440, 650 + i * 45))

    elif tutorial_stage == 4:
        lines = [
            "세상을 독학으로 공부할 셈인가....",
            "아주 이상한 청년일세…",
            "아무튼 찾아오면 도와주겠네.",
        ]
        for i, line in enumerate(lines):
            screen.blit(small_font.render(line, True, YELLOW), (430, 650 + i * 45))

def draw_shop_tabs():
    sell_color = TAB_ACTIVE if shop_tab == "sell" else TAB_INACTIVE
    buy_color = TAB_ACTIVE if shop_tab == "buy" else TAB_INACTIVE
    pygame.draw.rect(screen, sell_color, shop_tab_sell)
    pygame.draw.rect(screen, buy_color, shop_tab_buy)
    pygame.draw.rect(screen, WHITE, shop_tab_sell, 2)
    pygame.draw.rect(screen, WHITE, shop_tab_buy, 2)
    screen.blit(
        small_font.render("오이 팔기", True, WHITE),
        (shop_tab_sell.x + 35, shop_tab_sell.y + 12),
    )
    screen.blit(
        small_font.render("물건 사기", True, WHITE),
        (shop_tab_buy.x + 25, shop_tab_buy.y + 12),
    )

def draw_shop_sell():
    global shop_sell_rows
    shop_sell_rows = []
    mouse = pygame.mouse.get_pos()
    total_value = inventory_sell_total()

    screen.blit(
        small_font.render("클릭: 1개  |  우클릭: 해당 종류 전량  |  Shift+우클릭: 전체 판매", True, LIGHT_GREEN),
        (50, 170),
    )

    btn_hover = shop_sell_all_btn.collidepoint(mouse)
    btn_color = GREEN if total_value > 0 else GRAY
    if btn_hover and total_value > 0:
        pygame.draw.rect(screen, (55, 90, 55), shop_sell_all_btn)
    pygame.draw.rect(screen, btn_color, shop_sell_all_btn, 2)
    btn_label = f"전체 판매 ({total_value:,} G)" if total_value > 0 else "전체 판매 (없음)"
    screen.blit(
        small_font.render(btn_label, True, WHITE if total_value > 0 else GRAY),
        (shop_sell_all_btn.x + 18, shop_sell_all_btn.y + 12),
    )

    y_off = 220
    row_h = 36
    has_any = False
    for name in CUCUMBER_TYPES:
        count = inventory[name]
        if count <= 0:
            continue
        has_any = True
        price = CUCUMBER_TYPES[name]
        row_rect = pygame.Rect(50, y_off, WIDTH - 100, row_h)
        shop_sell_rows.append({"name": name, "rect": row_rect})

        hover = row_rect.collidepoint(mouse)
        if hover:
            pygame.draw.rect(screen, (55, 75, 55), row_rect)
        pygame.draw.rect(screen, GREEN if hover else GRAY, row_rect, 1)

        line = f"  · {name}  ×{count}개   (개당 {price}G  →  전량 {count * price:,}G)"
        screen.blit(small_font.render(line, True, WHITE if hover else LIGHT_GREEN), (60, y_off + 6))
        y_off += row_h + 4

    if not has_any:
        screen.blit(
            small_font.render("아직 팔 오이가 없습니다. 밭을 파 보세요!", True, GRAY),
            (60, y_off),
        )

def draw_shop_buy():
    global shop_buy_rows
    shop_buy_rows = []
    mouse = pygame.mouse.get_pos()

    screen.blit(
        small_font.render("도구 상점 — 클릭하여 구매 (다음 단계만 구매 가능)", True, YELLOW),
        (50, 170),
    )
    row_h = 88
    for i, tool in enumerate(TOOLS):
        y = 200 + i * 95
        row_rect = pygame.Rect(50, y, WIDTH - 100, row_h)
        can_buy = i == current_tool_idx + 1
        shop_buy_rows.append({"idx": i, "rect": row_rect, "can_buy": can_buy})

        hover = row_rect.collidepoint(mouse)
        price = tool["price"]
        affordable = money >= price

        if i <= current_tool_idx:
            name_color, status = GRAY, "보유 중"
            border_color = GRAY
        elif can_buy:
            if affordable:
                name_color, status = WHITE, "클릭하여 구매"
                border_color = GREEN
            else:
                name_color, status = RED, f"골드 부족 ({price - money:,}G 더 필요)"
                border_color = RED
        else:
            name_color, status = GRAY, "잠김 (이전 단계 필요)"
            border_color = GRAY

        if hover and (can_buy or i <= current_tool_idx or i > current_tool_idx + 1):
            pygame.draw.rect(screen, (50, 50, 70) if can_buy else (45, 45, 45), row_rect)
        pygame.draw.rect(screen, border_color if (hover and can_buy) else GRAY, row_rect, 2)

        screen.blit(tool_images[i], (60, y + 4))
        price_txt = "시작 지급" if price == 0 else f"{price:,} G"
        screen.blit(small_font.render(tool["name"], True, name_color), (180, y + 8))
        screen.blit(small_font.render(price_txt, True, YELLOW), (180, y + 34))
        screen.blit(
            small_font.render(status, True, LIGHT_GREEN if can_buy and affordable else name_color),
            (180, y + 58),
        )

def draw_shop():
    global shop_toast
    screen.fill(DARK_GRAY)
    title = font.render("삼촌네 오이 거래소", True, WHITE)
    screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 25))
    screen.blit(small_font.render(f"보유 금액: {money:,} G", True, YELLOW), (50, 70))

    draw_shop_tabs()
    if shop_tab == "sell":
        draw_shop_sell()
    else:
        draw_shop_buy()

    if is_alley_unlocked():
        mouse = pygame.mouse.get_pos()
        hover = shop_alley_btn.collidepoint(mouse)
        if hover:
            pygame.draw.rect(screen, (70, 40, 90), shop_alley_btn)
        pygame.draw.rect(screen, (120, 60, 160), shop_alley_btn, 2)
        screen.blit(
            small_font.render("뒷골목 가기 →", True, LIGHT_GREEN),
            (shop_alley_btn.x + 28, shop_alley_btn.y + 12),
        )

    if shop_toast and pygame.time.get_ticks() < shop_toast["until"]:
        toast_color = shop_toast.get("color", YELLOW)
        toast = font.render(shop_toast["text"], True, toast_color)
        screen.blit(toast, (WIDTH // 2 - toast.get_width() // 2, 130))
    elif shop_toast is not None:
        shop_toast = None

    pygame.draw.rect(screen, RED, shop_exit_btn)
    screen.blit(
        small_font.render("나가기", True, WHITE),
        (shop_exit_btn.x + 25, shop_exit_btn.y + 10),
    )

def draw_alley():
    global shop_toast, alley_sell_row
    screen.fill((25, 20, 35))
    title = font.render("뒷골목 — 수상한 상인", True, (200, 120, 255))
    screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 25))
    screen.blit(small_font.render(f"보유 금액: {money:,} G", True, YELLOW), (50, 70))

    lines = [
        "쉿… 들키면 안 돼.",
        f"감염된 오이만 {INFECTED_ALLEY_PRICE:,}G에 사 줄게.",
        "(삼촌 상점에서는 1G밖에 안 받아…)",
    ]
    for i, line in enumerate(lines):
        screen.blit(small_font.render(line, True, GRAY), (50, 120 + i * 30))

    mouse = pygame.mouse.get_pos()
    count = inventory[INFECTED_NAME]
    alley_sell_row = None
    y = 230

    if count > 0:
        row_rect = pygame.Rect(50, y, WIDTH - 100, 44)
        alley_sell_row = {"rect": row_rect}
        hover = row_rect.collidepoint(mouse)
        if hover:
            pygame.draw.rect(screen, (60, 35, 80), row_rect)
        pygame.draw.rect(screen, (150, 80, 200) if hover else GRAY, row_rect, 2)
        line = (
            f"  · {INFECTED_NAME}  ×{count}개"
            f"   (개당 {INFECTED_ALLEY_PRICE:,}G  →  전량 {count * INFECTED_ALLEY_PRICE:,}G)"
        )
        screen.blit(small_font.render(line, True, LIGHT_GREEN if hover else WHITE), (60, y + 10))
        screen.blit(
            small_font.render("클릭: 1개  |  우클릭: 전량", True, GRAY),
            (50, y + 52),
        )
    else:
        screen.blit(
            small_font.render("감염된 오이가 없습니다. 비밀 인조 흙에서 캐 보세요.", True, GRAY),
            (50, y),
        )

    if shop_toast and pygame.time.get_ticks() < shop_toast["until"]:
        toast_color = shop_toast.get("color", YELLOW)
        toast = font.render(shop_toast["text"], True, toast_color)
        screen.blit(toast, (WIDTH // 2 - toast.get_width() // 2, 130))
    elif shop_toast is not None:
        shop_toast = None

    pygame.draw.rect(screen, BLUE, alley_back_btn)
    screen.blit(
        small_font.render("← 상점", True, WHITE),
        (alley_back_btn.x + 18, alley_back_btn.y + 10),
    )

# =========================
# 메인 루프
# =========================
while True:
    mouse_pos = pygame.mouse.get_pos()

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

        if event.type == pygame.MOUSEBUTTONDOWN:
            if state == "intro":
                if skip_rect.collidepoint(event.pos):
                    state = "tutorial"
            elif state == "tutorial":
                if tutorial_stage == 0:
                    if yes_button.collidepoint(event.pos):
                        tutorial_stage = 1
                    elif no_button.collidepoint(event.pos):
                        tutorial_stage = 2
                elif tutorial_stage == 2:
                    if help_button.collidepoint(event.pos):
                        tutorial_stage = 1
                    elif smart_button.collidepoint(event.pos):
                        tutorial_stage = 4
                        tutorial_end_time = pygame.time.get_ticks()
                elif tutorial_stage == 1 and is_block_clicked(event.pos):
                    tutorial_clicks += 1
                    try_spawn()
                    if tutorial_clicks >= 30:
                        add_cucumber("조잡한 오이", 5)
                        tutorial_stage = 3
                        tutorial_end_time = pygame.time.get_ticks()
            elif state == "game":
                if shop_btn_rect.collidepoint(event.pos):
                    state = "shop"
                    shop_tab = "sell"
                elif is_block_clicked(event.pos):
                    try_spawn()
            elif state == "shop":
                if shop_exit_btn.collidepoint(event.pos):
                    state = "game"
                elif is_alley_unlocked() and shop_alley_btn.collidepoint(event.pos):
                    state = "alley"
                elif shop_tab_sell.collidepoint(event.pos):
                    shop_tab = "sell"
                elif shop_tab_buy.collidepoint(event.pos):
                    shop_tab = "buy"
                elif shop_tab == "sell" and event.button == 1:
                    if shop_sell_all_btn.collidepoint(event.pos):
                        sell_entire_inventory()
                    else:
                        try_shop_sell_click(event.pos, sell_all=False)
                elif shop_tab == "sell" and event.button == 3:
                    shift_held = pygame.key.get_mods() & pygame.KMOD_SHIFT
                    if shift_held or shop_sell_all_btn.collidepoint(event.pos):
                        sell_entire_inventory()
                    else:
                        try_shop_sell_click(event.pos, sell_all=True)
                elif shop_tab == "buy" and event.button == 1:
                    try_shop_buy_click(event.pos)
            elif state == "alley":
                if alley_back_btn.collidepoint(event.pos):
                    state = "shop"
                elif event.button == 1:
                    try_alley_sell_click(event.pos, sell_all=False)
                elif event.button == 3:
                    try_alley_sell_click(event.pos, sell_all=True)

    if state == "intro":
        update_intro()
        if state == "intro":
            draw_intro()
    elif state == "tutorial":
        draw_tutorial()
        draw_tool_follower()
        if tutorial_stage == 1:
            draw_mouse_counter(mouse_pos)
        if tutorial_stage == 3:
            if pygame.time.get_ticks() - tutorial_end_time > 3000:
                state = "game"
        elif tutorial_stage == 4:
            if pygame.time.get_ticks() - tutorial_end_time > 3000:
                state = "game"
    elif state == "game":
        draw_game_ui()
        draw_tool_follower()
        draw_mouse_counter(mouse_pos)
    elif state == "shop":
        draw_shop()
    elif state == "alley":
        draw_alley()

    pygame.display.update()
    clock.tick(60)
