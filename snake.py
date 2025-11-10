"""
Snake Mania - Basic Edition

How it works: run `python snake.py`.
If images or sounds are missing the game will still run using shapes and simple sounds.

To create a Windows .exe (one-file) using PyInstaller:
  pip install pyinstaller
  pyinstaller --onefile --windowed advanced_snake_game.py

Notes about mobile/touch: Pygame's mobile support varies; this implements on-screen buttons and treats mouse events as touch taps. For real touch platforms (e.g., Android via pygame subset for Android or pygame_sdl2), small tweaks may be necessary.

"""

import pygame
import random
import sys
import os
import math

# -------------------- Configuration --------------------
WIDTH, HEIGHT = 720, 480
CELL_SIZE = 16
FPS = 15
ASSETS_DIR = os.path.join(os.path.dirname(__file__), "assets")
HIGHSCORE_FILE = "highscore.txt"

# Controls
# Player 1 uses arrow keys; Player 2 uses WASD
P2_KEYS = {
    'UP': pygame.K_w,
    'DOWN': pygame.K_s,
    'LEFT': pygame.K_a,
    'RIGHT': pygame.K_d,
}

# Colors
WHITE = (255,255,255)
BLACK = (0,0,0)
RED = (220,20,60)
GREEN = (0,200,0)
BLUE = (30,144,255)
GRAY = (40,40,40)
DARK = (10,10,10)

# -------------------- Initialization Of Window --------------------
pygame.init()
pygame.mixer.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Snake Mania - Basic Edition")
clock = pygame.time.Clock()

# Fonts
TITLE_FONT = pygame.font.SysFont("Segoe UI", 48, bold=True)
MENU_FONT = pygame.font.SysFont("Segoe UI", 22)
SMALL_FONT = pygame.font.SysFont("Segoe UI", 16)

# Load media (images & sounds) with fallbacks
def load_image(name, colorkey=None):
    path = os.path.join(ASSETS_DIR, name)
    try:
        img = pygame.image.load(path).convert_alpha()
        return img
    except Exception:
        return None

snake1_head_img = load_image("snake1_head.png")
snake1_body_img = load_image("snake1_body.png")
snake2_head_img = load_image("snake2_head.png")
snake2_body_img = load_image("snake2_body.png")
food_img = load_image("food.png")

# Sounds
try:
    eat_sound = pygame.mixer.Sound(os.path.join(ASSETS_DIR, "eat.wav"))
except Exception:
    eat_sound = None
try:
    gameover_sound = pygame.mixer.Sound(os.path.join(ASSETS_DIR, "gameover.wav"))
except Exception:
    gameover_sound = None

bg_music_path = os.path.join(ASSETS_DIR, "background.mp3")
if os.path.exists(bg_music_path):
    try:
        pygame.mixer.music.load(bg_music_path)
    except Exception:
        pass

# -------------------- Utilities --------------------

def load_highscore():
    if not os.path.exists(HIGHSCORE_FILE):
        with open(HIGHSCORE_FILE, 'w') as f:
            f.write('0')
    try:
        with open(HIGHSCORE_FILE, 'r') as f:
            return int(f.read().strip() or 0)
    except Exception:
        return 0


def save_highscore(score):
    try:
        high = load_highscore()
        if score > high:
            with open(HIGHSCORE_FILE, 'w') as f:
                f.write(str(score))
    except Exception:
        pass


def draw_text(surf, text, font, color, x, y, center=False):
    r = font.render(text, True, color)
    if center:
        rect = r.get_rect(center=(x,y))
        surf.blit(r, rect)
    else:
        surf.blit(r, (x,y))

# -------------------- Game Objects --------------------

class Snake:
    def __init__(self, color, start_pos, head_img=None, body_img=None):
        self.color = color
        self.head_img = head_img
        self.body_img = body_img
        self.direction = 'RIGHT'  # UP, DOWN, LEFT, RIGHT
        self.body = [list(start_pos), [start_pos[0]-CELL_SIZE, start_pos[1]], [start_pos[0]-CELL_SIZE*2, start_pos[1]]]
        self.grow = 0

    def set_direction(self, d):
        # prevent 180-degree turns
        opposite = {'UP':'DOWN', 'DOWN':'UP', 'LEFT':'RIGHT', 'RIGHT':'LEFT'}
        if d != opposite.get(self.direction):
            self.direction = d

    def update(self):
        head = self.body[0][:]
        if self.direction == 'UP':
            head[1] -= CELL_SIZE
        elif self.direction == 'DOWN':
            head[1] += CELL_SIZE
        elif self.direction == 'LEFT':
            head[0] -= CELL_SIZE
        elif self.direction == 'RIGHT':
            head[0] += CELL_SIZE

        self.body.insert(0, head)
        if self.grow > 0:
            self.grow -= 1
        else:
            self.body.pop()

    def draw(self, surf):
        # draw head
        head = self.body[0]
        if self.head_img:
            img = pygame.transform.scale(self.head_img, (CELL_SIZE, CELL_SIZE))
            angle = {'UP':0, 'RIGHT':-90, 'LEFT':90, 'DOWN':180}[self.direction]
            surf.blit(pygame.transform.rotate(img, angle), (head[0], head[1]))
        else:
            pygame.draw.rect(surf, self.color, (head[0], head[1], CELL_SIZE, CELL_SIZE))

        # draw body
        for seg in self.body[1:]:
            if self.body_img:
                img = pygame.transform.scale(self.body_img, (CELL_SIZE, CELL_SIZE))
                surf.blit(img, (seg[0], seg[1]))
            else:
                pygame.draw.rect(surf, self.color, (seg[0], seg[1], CELL_SIZE, CELL_SIZE))

    def collides_with_self(self):
        return self.body[0] in self.body[1:]

    def collides_with(self, pos):
        return pos in self.body

# -------------------- Touch / On-screen controls --------------------

# We'll draw four translucent buttons for simple touch control (left side for P1, right side for P2)
BUTTON_ALPHA = 120

class TouchPad:
    def __init__(self, x, y, size, for_player=1):
        self.rects = {}
        s = size
        cx, cy = x, y
        # positions: up, down, left, right
        self.rects['UP'] = pygame.Rect(cx - s//2, cy - s - 4, s, s)
        self.rects['DOWN'] = pygame.Rect(cx - s//2, cy + 4, s, s)
        self.rects['LEFT'] = pygame.Rect(cx - s - 4, cy - s//2, s, s)
        self.rects['RIGHT'] = pygame.Rect(cx + 4, cy - s//2, s, s)
        self.surface = pygame.Surface((s*3, s*3), pygame.SRCALPHA)
        self.for_player = for_player

    def draw(self, surf):
        for k, r in self.rects.items():
            s = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
            s.fill((200,200,200,BUTTON_ALPHA))
            # arrow symbol
            pygame.draw.rect(s, (0,0,0,0), (0,0,r.w,r.h))
            surf.blit(s, (r.x, r.y))
            draw_text(surf, k[0], SMALL_FONT, BLACK, r.centerx, r.centery, center=True)

    def handle_touch(self, pos):
        for k,r in self.rects.items():
            if r.collidepoint(pos):
                return k
        return None

# -------------------- Game Flow (Menu, Age input, etc.) --------------------

def animated_main_menu():
    t = 0
    title_y = -100
    wave_offset = 0
    while True:
        screen.fill(DARK)
        t += 1
        title_y = int(HEIGHT//5 + math.sin(t*0.03)*8)
        wave_offset = math.sin(t*0.05)

        # animated title
        draw_text(screen, "Snake Mania", TITLE_FONT, GREEN, WIDTH//2, title_y, center=True)

        # floating food animation left
        fx = 80 + int(math.sin(t*0.06)*30)
        fy = HEIGHT//2 + int(math.cos(t*0.04)*20)
        if food_img:
            img = pygame.transform.scale(food_img, (32,32))
            screen.blit(img, (fx, fy))
        else:
            pygame.draw.circle(screen, RED, (fx, fy), 12)

        # menu options
        draw_text(screen, "Press ENTER to Play (Single) | SHIFT+ENTER for Two-Player", MENU_FONT, WHITE, WIDTH//2, HEIGHT//2 + 40, center=True)
        draw_text(screen, "Press M to Toggle Music | Q to Quit", SMALL_FONT, GRAY, WIDTH//2, HEIGHT - 40, center=True)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN:
                    return 1  # single
                if event.key == pygame.K_q:
                    pygame.quit(); sys.exit()
                if event.key == pygame.K_m:
                    if pygame.mixer.music.get_busy():
                        pygame.mixer.music.stop()
                    else:
                        try:
                            pygame.mixer.music.play(-1)
                        except Exception:
                            pass
                if event.key == pygame.K_RSHIFT or event.key == pygame.K_LSHIFT:
                    # wait for enter together - simple approach: if shift held, treat next enter as two-player
                    pressed = pygame.key.get_pressed()
                    # user can press SHIFT+ENTER simultaneously; but simpler: SHIFT then ENTER within menu
                    pass
            if event.type == pygame.KEYUP:
                # detect SHIFT+ENTER pattern: if shift released then enter quickly? We'll allow SHIFT+ENTER using key modifiers
                mods = pygame.key.get_mods()
                if event.key == pygame.K_RETURN and (mods & pygame.KMOD_SHIFT):
                    return 2

        pygame.display.update()
        clock.tick(30)


def age_input_on_screen():
    age_str = ""
    while True:
        screen.fill(BLACK)
        draw_text(screen, "Enter your age (press Enter to confirm):", MENU_FONT, WHITE, WIDTH//2, HEIGHT//3, center=True)
        draw_text(screen, age_str or "0", TITLE_FONT, GREEN, WIDTH//2, HEIGHT//2, center=True)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN:
                    if age_str.isdigit() and age_str != "":
                        return int(age_str)
                elif event.key == pygame.K_BACKSPACE:
                    age_str = age_str[:-1]
                else:
                    ch = event.unicode
                    if ch.isdigit():
                        age_str += ch
        pygame.display.update()
        clock.tick(30)

# -------------------- Core Game --------------------

def run_round(two_player=False, age=18):
    # speed mapping from age (lower age => easier/slower)
    if age < 10:
        speed = 3
    elif age < 18:
        speed = 5
    elif age < 30:
        speed = 7
    elif age < 50:
        speed = 8
    else:
        speed = 15

    # adjust FPS multiplier
    fps = speed

    # initialize snakes
    s1 = Snake(GREEN, (CELL_SIZE*6, CELL_SIZE*6), head_img=snake1_head_img, body_img=snake1_body_img)
    if two_player:
        s2 = Snake(BLUE, (WIDTH - CELL_SIZE*8, HEIGHT - CELL_SIZE*8), head_img=snake2_head_img, body_img=snake2_body_img)
    else:
        s2 = None

    # spawn food
    def spawn_food():
        while True:
            x = random.randrange(1, (WIDTH//CELL_SIZE)-1) * CELL_SIZE
            y = random.randrange(1, (HEIGHT//CELL_SIZE)-1) * CELL_SIZE
            # avoid spawning on snakes
            if x == s1.body[0][0] and y == s1.body[0][1]:
                continue
            conflict = False
            if s2:
                for b in s2.body:
                    if b[0] == x and b[1] == y:
                        conflict = True; break
            if not conflict:
                return [x,y]

    food = spawn_food()
    score1 = 0
    score2 = 0

    # touchpads
    left_pad = TouchPad(80, HEIGHT - 120, 40, for_player=1)
    right_pad = TouchPad(WIDTH - 80, HEIGHT - 120, 40, for_player=2)

    paused = False

    # play music if available
    try:
        if not pygame.mixer.music.get_busy():
            pygame.mixer.music.play(-1)
    except Exception:
        pass

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_p:
                    paused = not paused
                # Player 1 arrow keys
                if event.key == pygame.K_UP:
                    s1.set_direction('UP')
                if event.key == pygame.K_DOWN:
                    s1.set_direction('DOWN')
                if event.key == pygame.K_LEFT:
                    s1.set_direction('LEFT')
                if event.key == pygame.K_RIGHT:
                    s1.set_direction('RIGHT')
                # Player 2 WASD
                if two_player:
                    if event.key == P2_KEYS['UP']:
                        s2.set_direction('UP')
                    if event.key == P2_KEYS['DOWN']:
                        s2.set_direction('DOWN')
                    if event.key == P2_KEYS['LEFT']:
                        s2.set_direction('LEFT')
                    if event.key == P2_KEYS['RIGHT']:
                        s2.set_direction('RIGHT')

            if event.type == pygame.MOUSEBUTTONDOWN:
                pos = event.pos
                # check on-screen controls
                k = left_pad.handle_touch(pos)
                if k:
                    s1.set_direction(k)
                k2 = right_pad.handle_touch(pos)
                if two_player and k2:
                    s2.set_direction(k2)
                # also allow tapping food (debug) or menu touches

        if paused:
            draw_text(screen, "PAUSED - Press P to Resume", TITLE_FONT, WHITE, WIDTH//2, HEIGHT//2, center=True)
            pygame.display.update()
            clock.tick(10)
            continue

        # update snakes
        s1.update()
        if two_player:
            s2.update()

        # handle eating
        if s1.body[0][0] == food[0] and s1.body[0][1] == food[1]:
            s1.grow += 2
            score1 += 1
            if eat_sound: eat_sound.play()
            food = spawn_food()

        if two_player and s2.body[0][0] == food[0] and s2.body[0][1] == food[1]:
            s2.grow += 2
            score2 += 1
            if eat_sound: eat_sound.play()
            food = spawn_food()

        # wall collision
        def out_of_bounds(pos):
            x,y = pos
            return x < 0 or x >= WIDTH or y < 0 or y >= HEIGHT

        # check game over conditions per snake
        s1_dead = out_of_bounds(s1.body[0]) or s1.collides_with_self() or (two_player and s2.collides_with(s1.body[0]))
        s2_dead = False
        if two_player:
            s2_dead = out_of_bounds(s2.body[0]) or s2.collides_with_self() or s1.collides_with(s2.body[0])

        # draw
        screen.fill(BLACK)

        # food
        if food_img:
            screen.blit(pygame.transform.scale(food_img, (CELL_SIZE, CELL_SIZE)), (food[0], food[1]))
        else:
            pygame.draw.rect(screen, RED, (food[0], food[1], CELL_SIZE, CELL_SIZE))

        # snakes
        s1.draw(screen)
        if two_player:
            s2.draw(screen)

        # HUD
        draw_text(screen, f"P1: {score1}", SMALL_FONT, WHITE, 10, 6)
        if two_player:
            draw_text(screen, f"P2: {score2}", SMALL_FONT, WHITE, WIDTH-80, 6)

        # on-screen pads
        left_pad.draw(screen)
        if two_player:
            right_pad.draw(screen)

        pygame.display.update()

        # handle death
        if s1_dead or s2_dead:
            pygame.mixer.music.stop()
            try:
                if gameover_sound: gameover_sound.play()
            except Exception:
                pass
            # compute winner
            if two_player:
                if s1_dead and not s2_dead:
                    winner = 'Player 2'
                elif s2_dead and not s1_dead:
                    winner = 'Player 1'
                else:
                    winner = 'Draw'
            else:
                winner = None

            # update highscores (we'll only save single-player score1 as highscore)
            if not two_player:
                save_highscore(score1)
            else:
                # save the max of both to highscores
                save_highscore(max(score1, score2))

            # show game over screen
            game_over_screen(score1, score2, two_player, winner)
            return

        clock.tick(fps)

# -------------------- End Screens --------------------

def game_over_screen(score1, score2, two_player, winner=None):
    high = load_highscore()
    t = 0
    while True:
        screen.fill(DARK)
        draw_text(screen, "GAME OVER", TITLE_FONT, RED, WIDTH//2, HEIGHT//4, center=True)
        if two_player:
            draw_text(screen, f"P1: {score1}  P2: {score2}", MENU_FONT, WHITE, WIDTH//2, HEIGHT//2, center=True)
            draw_text(screen, f"Winner: {winner}", MENU_FONT, GREEN, WIDTH//2, HEIGHT//2 + 40, center=True)
        else:
            draw_text(screen, f"Score: {score1}", MENU_FONT, WHITE, WIDTH//2, HEIGHT//2, center=True)
            draw_text(screen, f"High Score: {high}", SMALL_FONT, GREEN, WIDTH//2, HEIGHT//2 + 36, center=True)

        draw_text(screen, "Press ENTER to return to Menu or Q to Quit", SMALL_FONT, GRAY, WIDTH//2, HEIGHT - 60, center=True)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN:
                    return
                if event.key == pygame.K_q:
                    pygame.quit(); sys.exit()
        pygame.display.update()
        clock.tick(20)

# -------------------- Main --------------------

def main():
    while True:
        mode = animated_main_menu()  # 1 or 2
        # age input
        age = age_input_on_screen()
        two_player = (mode == 2)
        run_round(two_player=two_player, age=age)

if __name__ == '__main__':
    main()

# Starting implementation of enhancements...
