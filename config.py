import pygame

# --- Screen & Display Configuration ---
# We've increased the virtual resolution to 1920x1080. This is a common
# Full HD resolution and will serve as a high-quality source for scaling,
# preventing blurriness on most modern displays.
VIRTUAL_WIDTH = 1920
VIRTUAL_HEIGHT = 1080
ASPECT_RATIO = VIRTUAL_WIDTH / VIRTUAL_HEIGHT

# --- Card Configuration ---
# Increased for mobile touch targets
CARD_WIDTH = 180
CARD_HEIGHT = 240

# --- Font & Color Configuration ---
# A vibrant palette for the button hover color-shifting effect
BUTTON_HOVER_COLORS = [
    (50, 100, 255),  # Start Blue
    (70, 150, 255),  # Mid Blue
    (90, 200, 255),  # Light Blue
    (70, 150, 255),  # Mid Blue
]
SHADOW_COLOR = (0, 0, 0, 70) # Semi-transparent black for shadows

# --- Animation Timings & Parameters (in milliseconds) ---

# Button Hover Animation
BUTTON_FLOAT_SPEED = 0.0025     # Slightly faster bob for a more responsive feel
BUTTON_FLOAT_AMOUNT = -4        # How many pixels the button moves vertically
BUTTON_COLOR_SHIFT_SPEED = 0.0015 # Faster color cycling for a more dynamic effect

# Card Hover Animation
CARD_FLOAT_SPEED = 0.003
CARD_FLOAT_AMOUNT = -5
CARD_SELECT_LIFT = -8

# Game Intro Animation
INTRO_HOLD_DURATION = 700
INTRO_MORPH_DURATION = 1200
INTRO_MOVE_DURATION = 800
INTRO_ELEMENT_FADE_IN_DURATION = 500

DARK_BG = (30, 30, 35); WHITE = (255, 255, 255); LIGHT_GRAY = (200, 200, 200); GRAY = (100, 100, 100)
DARK_GRAY = (60, 60, 65); RED = (255, 100, 100); GREEN = (100, 150, 100); BLUE = (100, 150, 255)
GOLD = (255, 215, 0); PURPLE = (138, 43, 226); BLOCKED_COLOR = (20, 20, 20)
MAP_EMPTY_COLOR = (80, 80, 80); MAP_SPLIT_COLOR = (100, 255, 255); MAP_BUFF_COLOR = (255, 215, 0)
MAP_COMPLETED_COLOR = (40, 40, 45)
MAP_DEBUFF_COLOR = (255, 80, 80); MAP_BOSS_COLOR = (200, 50, 220)