import pygame
import random
import sys
import math

pygame.init()


TEXT_CONFIG = {
    # Main title
    'game_title': "CardGame",
    'game_subtitle': "Multiply Cards • Take Risks • Score High",
    
    # Menu buttons
    'menu_play': "Play",
    'menu_options': "Options",
    'menu_exit': "Exit",
    'menu_back': "Back",
    
    # Game UI
    'score_label': "Score: ",
    'last_product_label': "Last: ",
    'difficulty_label': "Difficulty: ",
    'multiply_button': "Multiply",
    'menu_button': "Menu",
    
    # Game messages
    'game_over': "Game Over!",
    'you_win': "You Win!",
    'click_restart': "Click to Restart",
    'continue_or_restart': "Click to Restart or Press C to Continue",
    
    # Options menu
    'options_title': "Options",
    'sound_label': "Sound: ",
    'difficulty_setting': "Difficulty: ",
    'difficulty_normal': "Normal",
    'difficulty_hard': "Hard",
    'sound_on': "ON",
    'sound_off': "OFF",
    
    # Instructions
    'instruction_1': "Click cards to increase their value",
    'instruction_2': "Risk: +{risk}% per click (max 50%)",
    'instruction_3': "Multiply when ready!",
    
    # Options instructions
    'opt_instruction_1': "Click Sound to toggle audio",
    'opt_instruction_2': "Click Difficulty to change challenge level",
    'opt_instruction_3': "Hard mode: +50% risk per click"
}
# =============================================================================

# Screen setup
WIDTH, HEIGHT = 800, 600
SCREEN = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("CardGame")

# Fonts and colors - Dark theme
FONT = pygame.font.SysFont("consolas", 36)
SMALL_FONT = pygame.font.SysFont("consolas", 24)
TITLE_FONT = pygame.font.SysFont("consolas", 64)
DARK_BG = (30, 30, 35)
WHITE = (255, 255, 255)
LIGHT_GRAY = (200, 200, 200)
GRAY = (100, 100, 100)
DARK_GRAY = (60, 60, 65)
RED = (255, 100, 100)
GREEN = (100, 255, 100)
BLUE = (100, 150, 255)
ACCENT = (150, 100, 255)

# Game states
MENU = 0
PLAYING = 1
OPTIONS = 2
TRANSITIONING = 3

# Global variables
current_state = MENU
score = 0
last_product = 0
cards = []
game_over = False
you_won = False
endless_mode = False

# Animation variables
transition_progress = 0
transition_direction = 1  # 1 for fade in, -1 for fade out
transition_speed = 4  # Slower for smoother fade
target_state = MENU
fade_surface = None

# Options
sound_enabled = True
difficulty = 1  # 1 = Normal, 2 = Hard

class Card:
    def __init__(self, x, y):
        self.value = 0
        self.base = random.randint(1, 3)
        self.clicks = 0
        self.rect = pygame.Rect(x, y, 100, 150)
        self.alive = True

    def tap(self):
        if self.alive:
            self.value += 1
            self.clicks += 1
            
            # Risk increases by 2% each click, capped at 50%
            # Difficulty multiplier affects risk
            risk_multiplier = 1 if difficulty == 1 else 1.5
            risk_chance = min(50, self.clicks * 2 * risk_multiplier)
            if random.randint(1, 100) <= risk_chance:
                self.alive = False

    def get_risk_percentage(self):
        risk_multiplier = 1 if difficulty == 1 else 1.5
        return min(50, self.clicks * 2 * risk_multiplier)

    def draw(self, surface):
        # Card background
        color = DARK_GRAY if self.alive else (80, 40, 40)
        pygame.draw.rect(surface, color, self.rect)
        pygame.draw.rect(surface, LIGHT_GRAY if self.alive else RED, self.rect, 2)
        
        # Card value
        txt_color = WHITE if self.alive else RED
        txt = FONT.render(str(self.value if self.alive else "X"), True, txt_color)
        surface.blit(txt, (self.rect.x + 35, self.rect.y + 60))
        
        # Risk indicator
        if self.alive and self.clicks > 0:
            risk_pct = self.get_risk_percentage()
            risk_text = SMALL_FONT.render(f"{risk_pct}%", True, LIGHT_GRAY)
            surface.blit(risk_text, (self.rect.x + 5, self.rect.y + 5))

class MenuButton:
    def __init__(self, x, y, w, h, text, action=None):
        self.rect = pygame.Rect(x, y, w, h)
        self.text = text
        self.action = action
        self.hovered = False
        self.hover_offset = 0
        self.target_offset = 0

    def update(self, mouse_pos):
        # Smooth hover animation
        self.hovered = self.rect.collidepoint(mouse_pos)
        self.target_offset = 5 if self.hovered else 0
        self.hover_offset += (self.target_offset - self.hover_offset) * 0.2

    def draw(self, surface):
        # Draw button with hover effect
        button_rect = pygame.Rect(
            self.rect.x - self.hover_offset,
            self.rect.y - self.hover_offset,
            self.rect.width + self.hover_offset * 2,
            self.rect.height + self.hover_offset * 2
        )
        
        # Button background with gradient effect
        color = ACCENT if self.hovered else GRAY
        pygame.draw.rect(surface, color, button_rect, border_radius=10)
        pygame.draw.rect(surface, LIGHT_GRAY, button_rect, 3, border_radius=10)
        
        # Button text
        txt_color = WHITE if self.hovered else LIGHT_GRAY
        txt = FONT.render(self.text, True, txt_color)
        text_rect = txt.get_rect(center=button_rect.center)
        surface.blit(txt, text_rect)

    def is_clicked(self, pos):
        return self.rect.collidepoint(pos)

class Button:
    def __init__(self, x, y, w, h, text):
        self.rect = pygame.Rect(x, y, w, h)
        self.text = text

    def draw(self, surface):
        pygame.draw.rect(surface, GRAY, self.rect)
        pygame.draw.rect(surface, LIGHT_GRAY, self.rect, 2)
        txt = SMALL_FONT.render(self.text, True, WHITE)
        text_rect = txt.get_rect(center=self.rect.center)
        surface.blit(txt, text_rect)

    def is_clicked(self, pos):
        return self.rect.collidepoint(pos)

def start_transition_to(new_state):
    global current_state, target_state, transition_progress, transition_direction, fade_surface
    if current_state != TRANSITIONING:
        # Capture current screen for fade out
        fade_surface = SCREEN.copy()
        current_state = TRANSITIONING
        target_state = new_state
        transition_progress = 0
        transition_direction = 1

def update_transition():
    global current_state, transition_progress, transition_direction
    
    if current_state == TRANSITIONING:
        transition_progress += transition_speed
        if transition_progress >= 100:
            current_state = target_state
            transition_progress = 0
            fade_surface = None

def ease_in_out(t):
    """Smooth easing function for better animation feel"""
    return t * t * (3.0 - 2.0 * t)

def draw_menu():
    SCREEN.fill(DARK_BG)
    
    # Animated title with glow effect
    title_text = TITLE_FONT.render(TEXT_CONFIG['game_title'], True, WHITE)
    title_rect = title_text.get_rect(center=(WIDTH // 2, 150))
    
    # Simple glow effect
    glow_surf = TITLE_FONT.render(TEXT_CONFIG['game_title'], True, ACCENT)
    for offset in [(2, 2), (-2, -2), (2, -2), (-2, 2)]:
        glow_rect = glow_surf.get_rect(center=(WIDTH // 2 + offset[0], 150 + offset[1]))
        SCREEN.blit(glow_surf, glow_rect)
    
    SCREEN.blit(title_text, title_rect)
    
    # Subtitle
    subtitle = SMALL_FONT.render(TEXT_CONFIG['game_subtitle'], True, LIGHT_GRAY)
    subtitle_rect = subtitle.get_rect(center=(WIDTH // 2, 200))
    SCREEN.blit(subtitle, subtitle_rect)
    
    # Update and draw buttons
    mouse_pos = pygame.mouse.get_pos()
    for button in menu_buttons:
        button.update(mouse_pos)
        button.draw(SCREEN)

def draw_options():
    SCREEN.fill(DARK_BG)
    
    # Options title
    title_text = FONT.render(TEXT_CONFIG['options_title'], True, WHITE)
    title_rect = title_text.get_rect(center=(WIDTH // 2, 100))
    SCREEN.blit(title_text, title_rect)
    
    # Sound toggle
    sound_status = TEXT_CONFIG['sound_on'] if sound_enabled else TEXT_CONFIG['sound_off']
    sound_text = SMALL_FONT.render(f"{TEXT_CONFIG['sound_label']}{sound_status}", True, WHITE)
    SCREEN.blit(sound_text, (WIDTH // 2 - 50, 200))
    
    # Difficulty setting
    diff_text = TEXT_CONFIG['difficulty_normal'] if difficulty == 1 else TEXT_CONFIG['difficulty_hard']
    difficulty_text = SMALL_FONT.render(f"{TEXT_CONFIG['difficulty_setting']}{diff_text}", True, WHITE)
    SCREEN.blit(difficulty_text, (WIDTH // 2 - 70, 250))
    
    # Instructions
    instructions = [
        TEXT_CONFIG['opt_instruction_1'],
        TEXT_CONFIG['opt_instruction_2'],
        TEXT_CONFIG['opt_instruction_3']
    ]
    for i, instruction in enumerate(instructions):
        inst_text = SMALL_FONT.render(instruction, True, LIGHT_GRAY)
        SCREEN.blit(inst_text, (50, 350 + i * 30))
    
    # Update and draw back button
    mouse_pos = pygame.mouse.get_pos()
    back_button.update(mouse_pos)
    back_button.draw(SCREEN)
    
    # Draw clickable option areas
    sound_rect = pygame.Rect(WIDTH // 2 - 50, 200, 100, 30)
    diff_rect = pygame.Rect(WIDTH // 2 - 70, 250, 140, 30)
    pygame.draw.rect(SCREEN, DARK_GRAY, sound_rect, 2)
    pygame.draw.rect(SCREEN, DARK_GRAY, diff_rect, 2)

def draw_game():
    SCREEN.fill(DARK_BG)
    
    # Back to menu button
    back_to_menu_btn.draw(SCREEN)
    
    # Score with better formatting
    score_text = FONT.render(f"{TEXT_CONFIG['score_label']}{score:,}", True, WHITE)
    SCREEN.blit(score_text, (WIDTH // 2 - 100, 20))
    
    # Last product info
    if last_product > 0:
        product_text = SMALL_FONT.render(f"{TEXT_CONFIG['last_product_label']}{last_product:,}", True, LIGHT_GRAY)
        SCREEN.blit(product_text, (WIDTH // 2 - 60, 60))

    # Difficulty indicator
    diff_text = TEXT_CONFIG['difficulty_normal'] if difficulty == 1 else TEXT_CONFIG['difficulty_hard']
    diff_color = WHITE if difficulty == 1 else RED
    difficulty_display = SMALL_FONT.render(f"{TEXT_CONFIG['difficulty_label']}{diff_text}", True, diff_color)
    SCREEN.blit(difficulty_display, (10, 20))

    # Cards
    for card in cards:
        card.draw(SCREEN)

    # Multiply button
    multiply_btn.draw(SCREEN)

    # Game Over
    if game_over:
        msg = FONT.render(TEXT_CONFIG['game_over'], True, RED)
        SCREEN.blit(msg, (WIDTH // 2 - 100, HEIGHT // 2 - 50))
        restart_msg = SMALL_FONT.render(TEXT_CONFIG['click_restart'], True, LIGHT_GRAY)
        SCREEN.blit(restart_msg, (WIDTH // 2 - 80, HEIGHT // 2))

    if you_won:
        msg = FONT.render(TEXT_CONFIG['you_win'], True, GREEN)
        SCREEN.blit(msg, (WIDTH // 2 - 100, HEIGHT // 2 - 50))
        continue_msg = SMALL_FONT.render(TEXT_CONFIG['continue_or_restart'], True, LIGHT_GRAY)
        SCREEN.blit(continue_msg, (WIDTH // 2 - 160, HEIGHT // 2))

    # Instructions
    risk_percent = 2 if difficulty == 1 else 3
    instructions = [
        TEXT_CONFIG['instruction_1'],
        TEXT_CONFIG['instruction_2'].format(risk=risk_percent),
        TEXT_CONFIG['instruction_3']
    ]
    for i, instruction in enumerate(instructions):
        inst_text = SMALL_FONT.render(instruction, True, LIGHT_GRAY)
        SCREEN.blit(inst_text, (10, HEIGHT - 80 + i * 25))

def draw_transition():
    """Smooth fade transition between screens"""
    # Calculate smooth alpha values
    progress = ease_in_out(transition_progress / 100.0)
    
    # Draw the target state (what we're transitioning to)
    if target_state == PLAYING:
        draw_game()
    elif target_state == OPTIONS:
        draw_options()
    elif target_state == MENU:
        draw_menu()
    
    # Create fade overlay from previous screen
    if fade_surface and transition_progress < 100:
        fade_alpha = int(255 * (1.0 - progress))
        fade_surface.set_alpha(fade_alpha)
        SCREEN.blit(fade_surface, (0, 0))

def reset_game():
    global score, last_product, cards, game_over, you_won
    score = 0
    last_product = 0
    game_over = False
    you_won = False
    create_cards()

def create_cards():
    global cards
    cards = []
    for i in range(5):
        cards.append(Card(60 + i * 140, HEIGHT - 200))

def handle_options_click(pos):
    global sound_enabled, difficulty
    
    # Sound toggle area
    sound_rect = pygame.Rect(WIDTH // 2 - 50, 200, 100, 30)
    if sound_rect.collidepoint(pos):
        sound_enabled = not sound_enabled
    
    # Difficulty toggle area
    diff_rect = pygame.Rect(WIDTH // 2 - 70, 250, 140, 30)
    if diff_rect.collidepoint(pos):
        difficulty = 2 if difficulty == 1 else 1

# Create menu buttons
menu_buttons = [
    MenuButton(WIDTH // 2 - 100, 280, 200, 60, TEXT_CONFIG['menu_play']),
    MenuButton(WIDTH // 2 - 100, 360, 200, 60, TEXT_CONFIG['menu_options']),
    MenuButton(WIDTH // 2 - 100, 440, 200, 60, TEXT_CONFIG['menu_exit'])
]

# Create other buttons
back_button = MenuButton(WIDTH // 2 - 60, 500, 120, 50, TEXT_CONFIG['menu_back'])
multiply_btn = Button(WIDTH // 2 - 60, HEIGHT - 270, 120, 40, TEXT_CONFIG['multiply_button'])
back_to_menu_btn = Button(20, HEIGHT - 50, 100, 30, TEXT_CONFIG['menu_button'])

# Initialize game
create_cards()

# Game loop
clock = pygame.time.Clock()
running = True

while running:
    clock.tick(60)
    
    # Update transitions
    update_transition()
    
    # Handle events
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        
        elif event.type == pygame.MOUSEBUTTONDOWN:
            pos = event.pos
            
            if current_state == MENU:
                for i, button in enumerate(menu_buttons):
                    if button.is_clicked(pos):
                        if i == 0:  # Play
                            reset_game()
                            start_transition_to(PLAYING)
                        elif i == 1:  # Options
                            start_transition_to(OPTIONS)
                        elif i == 2:  # Exit
                            running = False
            
            elif current_state == OPTIONS:
                if back_button.is_clicked(pos):
                    start_transition_to(MENU)
                else:
                    handle_options_click(pos)
            
            elif current_state == PLAYING:
                if back_to_menu_btn.is_clicked(pos):
                    start_transition_to(MENU)
                elif game_over or you_won:
                    reset_game()
                else:
                    # Handle card clicks
                    for card in cards:
                        if card.rect.collidepoint(pos):
                            card.tap()
                    
                    # Handle multiply button
                    if multiply_btn.is_clicked(pos):
                        product = 1
                        alive_cards = [card for card in cards if card.alive]
                        if not alive_cards:
                            game_over = True
                            continue

                        for card in alive_cards:
                            product *= max(1, card.value)

                        if product > last_product:
                            last_product = product
                            score += product
                            if score >= 1000000 and not endless_mode:
                                you_won = True
                        else:
                            game_over = True
        
        elif event.type == pygame.KEYDOWN:
            if current_state == PLAYING and you_won and event.key == pygame.K_c:
                you_won = False
                endless_mode = True
    
    # Draw current state
    if current_state == MENU:
        draw_menu()
    elif current_state == OPTIONS:
        draw_options()
    elif current_state == PLAYING:
        draw_game()
    elif current_state == TRANSITIONING:
        draw_transition()
    
    pygame.display.flip()

pygame.quit()
sys.exit()