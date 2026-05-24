import pygame
import random
import math
import sys

# Project-specific imports required by the Card class
import animations
import config

import options
import buffs as bf
# MODIFIED: Added import for the central assets manager
from asset_manager import assets

# --- MODIFIED: Replaced single constant with dynamic calculation ---
BASE_CARD_STACK_OFFSET = -40  # The starting offset for a stack of 2
MIN_CARD_STACK_OFFSET = -0.01 # The minimum offset it will compress to (as requested)
MAX_COMPRESSION_CARDS = 25    # The number of cards in a stack to reach minimum offset
# --- END MODIFICATION ---
CARD_SELECT_LIFT = -20

# --- ADDED: New function to calculate the dynamic offset ---
def get_dynamic_stack_offset(num_cards_in_stack):
    """
    Calculates a compressed stack offset based on the number of cards.
    Linearly compresses from BASE_CARD_STACK_OFFSET (at 2 cards)
    to MIN_CARD_STACK_OFFSET (at MAX_COMPRESSION_CARDS cards).
    """
    if num_cards_in_stack <= 2:
        return BASE_CARD_STACK_OFFSET
    
    # Calculate interpolation factor 't' (from 0.0 to 1.0)
    # (25 - 2) = 23. This is the range of cards for compression.
    compression_range = float(MAX_COMPRESSION_CARDS - 2)
    # (num_cards - 2) is how far into that range we are.
    t = (num_cards_in_stack - 2) / compression_range
    # Clamp t to [0.0, 1.0]
    t = max(0.0, min(1.0, t))
    
    # Linear interpolation: base + (min - base) * t
    # e.g., -40 + (-0.01 - (-40)) * t  =>  -40 + (39.99) * t
    dynamic_offset = BASE_CARD_STACK_OFFSET + (MIN_CARD_STACK_OFFSET - BASE_CARD_STACK_OFFSET) * t
    
    return dynamic_offset
# --- END ADDITION ---
def draw_text_outlined(surface, text, font, color, outline_color, pos, center=False):
    """Renders text with a simple 1px outline."""
    text_surf = font.render(text, True, color)
    outline_surf = font.render(text, True, outline_color)

    text_rect = text_surf.get_rect()
    if center:
        text_rect.center = pos
    else:
        text_rect.topleft = pos

    # Draw outline by blitting offset surfaces
    surface.blit(outline_surf, (text_rect.x - 1, text_rect.y))
    surface.blit(outline_surf, (text_rect.x + 1, text_rect.y))
    surface.blit(outline_surf, (text_rect.x, text_rect.y - 1))
    surface.blit(outline_surf, (text_rect.x, text_rect.y + 1))
    
    # Draw the main text on top
    surface.blit(text_surf, text_rect)
# Helper functions moved from game.py that are used by the Card class or other functions here
def lerp_color(color1, color2, amount):
    """Linearly interpolates between two colors."""
    r = int(color1[0] + (color2[0] - color1[0]) * amount)
    g = int(color1[1] + (color2[1] - color1[1]) * amount)
    b = int(color1[2] + (color2[2] - color1[2]) * amount)
    return (r, g, b)

_text_render_cache = {}

def draw_text_with_shadow(surface, text, font, color, pos, shadow_color, align="topleft", get_rect=False, alpha=255):
    """
    Optimized text renderer. Caches the rendered surfaces so we don't 
    re-calculate the font geometry every single frame.
    """
    # 1. Create a unique key for this specific text state
    # id(font) ensures we distinguish between different font sizes/objects
    key = (text, id(font), color, shadow_color, alpha)

    if key in _text_render_cache:
        text_surf_shadow, text_surf = _text_render_cache[key]
    else:
        # Render Shadow
        text_surf_shadow = font.render(text, True, shadow_color)
        text_surf_shadow.set_alpha(alpha)
        
        # Render Main Text
        text_surf = font.render(text, True, color)
        text_surf.set_alpha(alpha)
        
        # Cache it. Simple garbage collection to prevent memory bloat.
        if len(_text_render_cache) > 1000:
            _text_render_cache.clear()
        _text_render_cache[key] = (text_surf_shadow, text_surf)

    # 2. Calculate Positioning (Geometry is cheap, Rendering is expensive)
    text_rect = text_surf.get_rect()
    
    # Set text position based on alignment
    if align == "center":
        text_rect.center = pos
    elif align == "topright":
        text_rect.topright = pos
    else: # Default to "topleft"
        text_rect.topleft = pos

    # Position shadow relative to the text
    shadow_rect = text_surf_shadow.get_rect()
    shadow_rect.topleft = (text_rect.left + 2, text_rect.top + 2)

    # 3. Blit Shadow then Text
    surface.blit(text_surf_shadow, shadow_rect)
    surface.blit(text_surf, text_rect)

    if get_rect:
        return text_rect


def find_top_level_parent(card_to_find):
    """Finds the base card in a stack from any card within it."""
    # Access the main game module to get the global 'cards' list
    game = sys.modules['game']
    if card_to_find in game.cards: return card_to_find
    current = card_to_find
    # Traverse up the parent chain
    while current.parent_card:
        current = current.parent_card
    return current if current in game.cards else None

def draw_gift_bow(surface, rect):
    """Draws a high-quality realistic ribbon and bow on the card."""
    scale = 1.0
    
    # Ribbon colors with more depth
    ribbon_color = (200, 30, 30)      # Deep Red
    ribbon_dark = (140, 20, 20)       # Shadow
    ribbon_bright = (255, 100, 100)   # Highlight
    ribbon_shine = (255, 180, 180)    # Bright shine
    
    # 1. Vertical Ribbon with 3D effect
    ribbon_width = int(18 * scale)
    v_rect = pygame.Rect(rect.centerx - ribbon_width//2, 0, ribbon_width, rect.height)
    
    # Main ribbon
    pygame.draw.rect(surface, ribbon_color, v_rect)
    # Left shadow
    pygame.draw.rect(surface, ribbon_dark, (v_rect.left, v_rect.top, 3, v_rect.height))
    # Right highlight
    pygame.draw.rect(surface, ribbon_bright, (v_rect.right - 3, v_rect.top, 3, v_rect.height))
    # Center shine
    pygame.draw.rect(surface, ribbon_shine, (v_rect.centerx - 1, v_rect.top, 2, v_rect.height))
    
    # 2. Horizontal Ribbon with 3D effect
    h_rect = pygame.Rect(0, rect.centery - ribbon_width//2, rect.width, ribbon_width)
    
    # Main ribbon
    pygame.draw.rect(surface, ribbon_color, h_rect)
    # Top shadow
    pygame.draw.rect(surface, ribbon_dark, (h_rect.left, h_rect.top, h_rect.width, 3))
    # Bottom highlight
    pygame.draw.rect(surface, ribbon_bright, (h_rect.left, h_rect.bottom - 3, h_rect.width, 3))
    # Center shine
    pygame.draw.rect(surface, ribbon_shine, (h_rect.left, h_rect.centery - 1, h_rect.width, 2))
    
    # 3. Realistic Bow (Top Center)
    bow_y = int(25 * scale)
    
    # Ribbon tails hanging down
    tail_width = int(12 * scale)
    tail_height = int(35 * scale)
    
    # Left tail
    left_tail_points = [
        (rect.centerx - 15 * scale, bow_y + 5),
        (rect.centerx - 10 * scale, bow_y + 5),
        (rect.centerx - 8 * scale, bow_y + tail_height),
        (rect.centerx - 18 * scale, bow_y + tail_height)
    ]
    pygame.draw.polygon(surface, ribbon_color, left_tail_points)
    pygame.draw.polygon(surface, ribbon_dark, left_tail_points, 1)
    # Tail notch (V-cut)
    pygame.draw.line(surface, ribbon_dark, 
                     (rect.centerx - 13 * scale, bow_y + tail_height),
                     (rect.centerx - 13 * scale, bow_y + tail_height - 8), 2)
    
    # Right tail
    right_tail_points = [
        (rect.centerx + 10 * scale, bow_y + 5),
        (rect.centerx + 15 * scale, bow_y + 5),
        (rect.centerx + 18 * scale, bow_y + tail_height),
        (rect.centerx + 8 * scale, bow_y + tail_height)
    ]
    pygame.draw.polygon(surface, ribbon_color, right_tail_points)
    pygame.draw.polygon(surface, ribbon_dark, right_tail_points, 1)
    # Tail notch (V-cut)
    pygame.draw.line(surface, ribbon_dark,
                     (rect.centerx + 13 * scale, bow_y + tail_height),
                     (rect.centerx + 13 * scale, bow_y + tail_height - 8), 2)
    
    # Bow loops with better shading
    loop_w, loop_h = int(28 * scale), int(20 * scale)
    
    # Left Loop
    l_loop = pygame.Rect(rect.centerx - loop_w - 2, bow_y - loop_h//2, loop_w, loop_h)
    pygame.draw.ellipse(surface, ribbon_color, l_loop)
    # Inner shadow
    pygame.draw.ellipse(surface, ribbon_dark, l_loop.inflate(-6*scale, -6*scale))
    # Outer highlight
    pygame.draw.arc(surface, ribbon_bright, l_loop, 0.5, 2.5, 2)
    # Shine spot
    shine_rect = pygame.Rect(l_loop.left + 5, l_loop.top + 3, 8, 5)
    pygame.draw.ellipse(surface, ribbon_shine, shine_rect)
    
    # Right Loop
    r_loop = pygame.Rect(rect.centerx + 2, bow_y - loop_h//2, loop_w, loop_h)
    pygame.draw.ellipse(surface, ribbon_color, r_loop)
    # Inner shadow
    pygame.draw.ellipse(surface, ribbon_dark, r_loop.inflate(-6*scale, -6*scale))
    # Outer highlight
    pygame.draw.arc(surface, ribbon_bright, r_loop, 0.5, 2.5, 2)
    # Shine spot
    shine_rect = pygame.Rect(r_loop.right - 13, r_loop.top + 3, 8, 5)
    pygame.draw.ellipse(surface, ribbon_shine, shine_rect)
    
    # Center Knot (covers the middle)
    knot_radius = int(8 * scale)
    knot_center = (rect.centerx, bow_y)
    
    # Main knot
    pygame.draw.circle(surface, ribbon_color, knot_center, knot_radius)

    pygame.draw.arc(surface, ribbon_dark, 
                    (knot_center[0] - knot_radius, knot_center[1] - knot_radius,
                     knot_radius * 2, knot_radius * 2),
                    1.5, 3.5, 2)
    pygame.draw.arc(surface, ribbon_bright,
                    (knot_center[0] - knot_radius, knot_center[1] - knot_radius,
                     knot_radius * 2, knot_radius * 2),
                    -0.5, 1.5, 2)
    pygame.draw.circle(surface, ribbon_shine, 
                      (knot_center[0] + 2, knot_center[1] - 2), 2)



class StatusSet(set):
    """A custom set that triggers Boss effects when items are added."""
    def __init__(self, owner_card, iterable=None):
        super().__init__(iterable if iterable else [])
        self.owner_card = owner_card

    def add(self, status):
        # 1. Standard behavior: Add to the set
        if status in self: return
        super().add(status)
        self.owner_card._mark_dirty()

        # 2. Intercept for 'The Pulldown' Boss Logic
        import sys
        game = sys.modules.get('game')
        # Only proceed if game is active and Pulldown buffs/debuffs exist
        if not game or (not 'pulldown_win' in game.permanent_buffs and not 'pulldown_loss' in game.permanent_debuffs):
            return

        should_propagate = False
        # Check if it's a positive buff (Reward) or negative debuff (Penalty)
        is_positive = (status in bf.POSITIVE_STATUSES or status == 'golden')
        
        if is_positive and 'pulldown_win' in game.permanent_buffs:
            should_propagate = True
        elif not is_positive and 'pulldown_loss' in game.permanent_debuffs:
            should_propagate = True

        if should_propagate:
            # Find the stack and apply to everyone
            # Use the existing helper in card.py
            top = find_top_level_parent(self.owner_card)
            if top:
                stack = [top] + top.stacked_cards
                for c in stack:
                    # 'c.statuses.add' calls this method again recursively.
                    # The 'if status in self' check at the top stops infinite loops.
                    c.statuses.add(status)


class Card:
    def __init__(self, x, y, initial_value):
        # Core Game Logic Attributes
        self._value = initial_value
        self._clicks = 0
        self.rect = pygame.Rect(x, y, config.CARD_WIDTH, config.CARD_HEIGHT)
        self.alive = True
        self.target_x, self.target_y = x, y
        self.is_moving, self.is_falling = False, False
        self.move_speed, self.fall_speed = 15, 8
        self.alpha = 255
        self.removed_after_fall = False
        self.flash_timer = 0
        self._lives = 1  # The actual data storage for lives
        self._statuses = StatusSet(self)
        self.debuff_timers = {}
        self.parent_card = None
        self.stacked_cards = []

        # --- SUBTLE BALATRO-STYLE ANIMATION ATTRIBUTES ---
        self.is_hovered_by_mouse = False
        self.hover_intensity = 0.0
        self.card_id = (x // 50) + (y // 50) * 100
        self.idle_timer = self.card_id * 0.2  # Small variation in starting points

        # --- SUBTLE PER-CARD VARIATION (Balatro-style) ---
        self.idle_sway_speed = random.uniform(0.3, 0.5)
        self.idle_bob_speed = random.uniform(0.4, 0.6)
        self.idle_sway_amount = random.uniform(0.8, 1.5)
        self.idle_bob_amount = random.uniform(0.5, 1.0)
        self.idle_rot_amount = random.uniform(0.5, 1.2)

        self.sway_direction_bias = random.uniform(-0.3, 0.3)
        self.bob_phase_offset = random.uniform(0, 2 * math.pi)
        self.rotation_personality = random.choice([-1, 1])

        self.spring_tension = random.uniform(0.12, 0.18)
        self.damping = random.uniform(0.88, 0.94)

        # Other Animation & Interaction Attributes
        self.particle_system = animations.ParticleSystem()
        self.pop_in_animation = animations.CardPopInAnimation()
        self.rotation = 0
        self.target_rotation = 0
        self.tap_scale = 1.0
        self.tap_timer = 0
        self.rotation_return_timer = 0
        self.scroll_z_offset = 0.0
        self.scroll_scale = 1.0
        self.scroll_anim_timer = 0.0

        # Card-Specific Aesthetic Properties
        self.particle_color = (random.randint(200, 255), random.randint(150, 255), random.randint(100, 255))

        # Enhanced Wobble & Liquid Attributes
        self.wobble_intensity = 0.0
        self.wobble_decay_rate = 0.95
        self.wobble_timer = 0.0
        self.wobble_frequency = 8.0
        self.liquid_agitation = 0.0
        self.liquid_agitation_decay = 0.96

        # Shatter attributes
        self.is_shattering = False
        self.shatter_pieces = []
        self.liquid_splash_particles = []
        self.liquid_wave_timer = random.uniform(0, 2 * math.pi)

        # Caching Attributes
        self.is_dirty = True
        self.cached_surface = None
        self._rotation_cache = {} 
        self.is_stacked_cache = None # <-- ADD THIS LINE

        # Wave noise for realistic liquid
        self._wave_noise = []

        # --- ADDED: Attributes for Frosty Heights mechanic ---
        self.freeze_timer = 10  # <-- MODIFIED: Changed from 11 to 10
        self.shatter_timer = -1 # -1 means not yet shattering
        self._is_frozen = False
        self.is_gift = False

        # --- ADDED: Attributes for The Stage mechanic ---
        self.music_block_timer = random.uniform(0, 2 * math.pi)

        # --- MODIFIED: Attributes for a more random-behaving music visualizer ---
        self.music_bar_params = []
        num_total_bars = 9
        for _ in range(num_total_bars):
            self.music_bar_params.append({
                'primary_freq': random.uniform(0.008, 0.018),
                'secondary_freq': random.uniform(0.02, 0.04),
                'phase_offset': random.uniform(0, 2 * math.pi),
                'amplitude_modifier': random.uniform(0.6, 1.2)
            })

        # --- PERFORMANCE FIX: Attribute to hold the pre-rendered gradient for music bars ---
        self._music_bar_gradient_surface = None
        self._white_pixel_surface = pygame.Surface((1, 1))
        self._white_pixel_surface.fill((255, 255, 255))
        
        # --- ADDED: Attribute for crack generation ---
        self._crack_lines = None
    
    @staticmethod
    def is_prime(n):
        """Checks if a number is prime (for Gambler's Lock)."""
        if n <= 1: return False
        if n <= 3: return True
        if n % 2 == 0 or n % 3 == 0: return False
        i = 5
        while i * i <= n:
            if n % i == 0 or n % (i + 2) == 0:
                return False
            i += 6
        return True
    @property
    def lives(self):
        """Public getter for the card's lives."""
        return self._lives

    @lives.setter
    def lives(self, new_value):
        """
        Public setter for lives.
        If the value changes, it automatically triggers a flash.
        """
        if hasattr(self, '_lives') and self._lives != new_value:
            if new_value < self._lives and self.is_gift:
                self.is_gift = False
            self.flash_timer = 30  # Set the flash timer for 30 frames (0.5s)
            self._mark_dirty()     # Mark for redraw to update the life icon

        self._lives = new_value

    @property
    def value(self):
        return self._value

    @value.setter
    def value(self, new_value):
        if hasattr(self, '_value') and self._value != new_value:
            self._mark_dirty()
        self._value = new_value

    @property
    def clicks(self):
        return self._clicks

    @clicks.setter
    def clicks(self, new_value):
        if hasattr(self, '_clicks') and self._clicks != new_value:
            self._mark_dirty()
        self._clicks = new_value

    @property
    def statuses(self):
        return self._statuses

    @statuses.setter
    def statuses(self, new_set):
        if not isinstance(new_set, StatusSet):
            s = StatusSet(self, new_set)
            new_set = s

        if hasattr(self, '_statuses') and self._statuses != new_set:
            self._mark_dirty()
        self._statuses = new_set

    @property
    def is_frozen(self):
        return self._is_frozen

    @is_frozen.setter
    def is_frozen(self, new_value):
        if hasattr(self, '_is_frozen') and self._is_frozen != new_value:
            self._mark_dirty()
            # --- ADDED: Generate cracks when the card freezes ---
            if new_value:
                self._generate_crack_lines()
        # This line ensures the new value is actually stored
        self._is_frozen = new_value

    def _generate_crack_lines(self):
        """Generates a consistent set of crack lines for the card."""
        if self._crack_lines is not None: return
        self._crack_lines = []
        # Use a seeded RNG for consistent crack patterns per card
        rng = random.Random(self.card_id) 
        
        # Start cracks from the center
        points = [(rng.uniform(0.3, 0.7) * self.rect.width, rng.uniform(0.3, 0.7) * self.rect.height)]
        
        for _ in range(rng.randint(8, 12)): # Create 8 to 12 crack segments
            start_point = rng.choice(points)
            angle = rng.uniform(0, 2 * math.pi)
            length = rng.uniform(self.rect.width * 0.1, self.rect.width * 0.3)
            end_point = (start_point[0] + math.cos(angle) * length, start_point[1] + math.sin(angle) * length)
            
            # Prevent cracks from going too far off the card
            end_point = (
                max(0, min(self.rect.width, end_point[0])),
                max(0, min(self.rect.height, end_point[1]))
            )

            self._crack_lines.append((start_point, end_point))
            points.append(end_point)

    def get_card_colors(self, sky_background=None):
        
        game = sys.modules['game'] # Access main game module for globals
        theme_card_colors = options.THEME_DATA.get(options.game_settings['active_theme'], {}).get('card', {})

        # Base colors based on card status
        if 'golden' in self.statuses:
            # --- FIX: Use .get() for all color lookups with safe defaults ---
            top_color, bottom_color = list(theme_card_colors.get('golden_top', (255, 215, 0))), list(theme_card_colors.get('golden_bottom', (200, 160, 0)))
        elif 'dud' in self.statuses or 'specter' in self.statuses or 'blackout' in self.statuses:
            top_color, bottom_color = [25, 25, 25], [15, 15, 15]
        else:
            # --- FIX: Use .get() for all color lookups with safe defaults ---
            top_color, bottom_color = list(theme_card_colors.get('base_top', (80, 70, 100))), list(theme_card_colors.get('base_bottom', (50, 40, 70)))

        if game.current_play_style == 'Frosty Heights':
            if self.is_frozen:
                top_color = lerp_color(tuple(top_color), (220, 240, 255), 0.8)
            
                bottom_color = lerp_color(tuple(bottom_color), (180, 220, 255), 0.8)
        
           
        # Apply dynamic ambient lighting if sky_background is available
        if sky_background:
            ambient_influence = 0.25
            ambient_light_color = sky_background.current_sky_bottom
            top_color = lerp_color(tuple(top_color), ambient_light_color, ambient_influence)
            bottom_color = lerp_color(tuple(bottom_color), ambient_light_color, ambient_influence)

        return tuple(top_color), tuple(bottom_color)

    def get_border_colors(self):
        theme_card_colors = options.THEME_DATA.get(options.game_settings['active_theme'], {}).get('card', {})
        default_border = theme_card_colors.get('border_main', (240, 215, 135))
        default_shadow = theme_card_colors.get('border_shadow', (20, 15, 30))

        if 'golden' in self.statuses: 
            return theme_card_colors.get('golden_border', default_border), default_shadow
        if not self.alive or self.is_falling: 
            return theme_card_colors.get('danger_border', (200, 100, 100)), default_shadow
        if any(status in self.statuses for status in ['knighted', 'shielded', 'veteran']): 
            return theme_card_colors.get('magic_border', (180, 150, 200)), default_shadow
        return default_border, default_shadow

    def draw_pixelated_gradient(self, surface, rect, top_color, bottom_color, render_scale=1):
        gradient_surf = pygame.Surface(rect.size, pygame.SRCALPHA)
        gradient_steps = rect.height

        for i in range(gradient_steps):
            y = i
            t = i / (gradient_steps - 1) if gradient_steps > 1 else 0
            color = lerp_color(top_color, bottom_color, t)
            pygame.draw.line(gradient_surf, color, (0, y), (rect.width, y))

        mask = pygame.Surface(rect.size, pygame.SRCALPHA)
        pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=int(20 * render_scale))

        gradient_surf.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        surface.blit(gradient_surf, (0, 0))

    def draw_royal_card_border(self, surface, rect, main_color, shadow_color, is_top_card=False, render_scale=1):
        theme_card_colors = options.THEME_DATA.get(options.game_settings['active_theme'], {}).get('card', {})
        s = render_scale
        border_radius = int(20 * s)

        aura_color = tuple(min(255, c + 40) for c in main_color)
        aura_rect = rect.inflate(int(4 * s), int(4 * s))
        pygame.draw.rect(surface, (*aura_color, 80), aura_rect, width=int(6 * s), border_radius=border_radius + int(2 * s))

        pygame.draw.rect(surface, main_color, rect, width=int(5 * s), border_radius=border_radius)

        inner_rect = rect.inflate(int(-6 * s), int(-6 * s))
        inner_color = tuple(max(0, c - 30) for c in main_color)
        pygame.draw.rect(surface, inner_color, inner_rect, width=int(2 * s), border_radius=border_radius - int(3 * s))

        highlight_rect = rect.inflate(int(-2 * s), int(-2 * s))
        highlight_color = tuple(min(255, c + 60) for c in main_color)
        pygame.draw.rect(surface, highlight_color, highlight_rect, width=int(1 * s), border_radius=border_radius - int(1 * s))

        if is_top_card and self.alive:
            corner_color = theme_card_colors.get('corner_accent', (180, 150, 200))
            gem_size = int(6 * s)

            corners = [
                (rect.left + int(12 * s), rect.top + int(12 * s)),
                (rect.right - int(12 * s), rect.top + int(12 * s)),
                (rect.left + int(12 * s), rect.bottom - int(12 * s)),
                (rect.right - int(12 * s), rect.bottom - int(12 * s))
            ]

            for cx, cy in corners:
                hex_points = []
                for angle in range(0, 360, 60):
                    rad = math.radians(angle)
                    px = cx + math.cos(rad) * gem_size
                    py = cy + math.sin(rad) * gem_size
                    hex_points.append((px, py))
                pygame.draw.polygon(surface, corner_color, hex_points)

                inner_hex_points = []
                for angle in range(0, 360, 60):
                    rad = math.radians(angle)
                    px = cx + math.cos(rad) * (gem_size - 2)
                    py = cy + math.sin(rad) * (gem_size - 2)
                    inner_hex_points.append((px, py))

                highlight_gem_color = tuple(min(255, c + 80) for c in corner_color)
                pygame.draw.polygon(surface, highlight_gem_color, inner_hex_points)

    def _mark_dirty(self):
        top_level_parent = find_top_level_parent(self)
        if top_level_parent:
            top_level_parent.is_dirty = True
            for stacked_card in top_level_parent.stacked_cards:
                stacked_card.is_dirty = True

    def trigger_tap_animation(self):
        self.target_rotation = random.choice([-8, 8]) * self.rotation_personality
        self.tap_timer = 0.2
        self.rotation_return_timer = 0.4
        self.wobble_intensity = min(20.0, self.wobble_intensity + 8.0)
        self.liquid_agitation = min(20.0, self.liquid_agitation + 12.0)

    def trigger_scroll_animation(self, intensity, direction):
        self.scroll_anim_timer = 0.5
        self.scroll_z_offset = -20 * intensity * direction
        self.scroll_scale = 1.0 + (0.15 * intensity * direction)
        self.wobble_intensity = min(20.0, self.wobble_intensity + 7.0 * intensity)
        self.target_rotation = random.uniform(-12, 12) * intensity * self.rotation_personality
        self.rotation_return_timer = 0.5

    def trigger_liquid_splash(self):
        game = sys.modules['game']
        if game.current_play_style == 'The Stage': return
        risk_percent = self.get_risk_percentage()
        if risk_percent <= 0: return
        fill_ratio = risk_percent / 50.0
        fill_height = self.rect.height * fill_ratio
        surface_y = self.rect.height - fill_height
        _, base_color = self.get_card_colors(game.sky_background)
        liquid_color = lerp_color(base_color, (220, 50, 50), 0.7)
        for _ in range(random.randint(5, 8)):
            particle = {'pos': [random.uniform(self.rect.width * 0.2, self.rect.width * 0.8), surface_y], 'vel': [random.uniform(-30, 30), random.uniform(-80, -40)], 'lifespan': random.uniform(0.4, 0.8), 'initial_lifespan': 0.8, 'size': random.uniform(2, 5), 'color': liquid_color, 'gravity': 250.0}
            self.liquid_splash_particles.append(particle)

    def _get_render_for_shatter(self, sky_background):
        is_top_card = not self.parent_card
        self._render_surface(sky_background, is_top_card, bool(self.parent_card))
        composite_surf = self.cached_surface.copy()

        game = sys.modules['game']
        if game.current_play_style != 'The Stage':
            self.draw_risk_liquid(composite_surf, composite_surf.get_rect(), sky_background=sky_background)
        border_main, border_shadow = self.get_border_colors()
        self.draw_royal_card_border(composite_surf, composite_surf.get_rect(), border_main, border_shadow, is_top_card)

        return composite_surf

    def trigger_shatter_effect(self, sky_background):
        if self.is_shattering: return
        game = sys.modules['game']
        self.is_shattering = self.is_falling = True
        self.alive = False
        self.alpha = 0
        game.sound_manager.play_sfx('cardShatter') 
        card_surf = self._get_render_for_shatter(sky_background)
        
        # --- FIX: Get the card's true on-screen position ---
        screen_rect = self.get_screen_rect()
        
        pw, ph = 10, 10
        for y in range(0, card_surf.get_height(), ph):
            for x in range(0, card_surf.get_width(), pw):
                piece_surf = card_surf.subsurface(pygame.Rect(x, y, pw, ph))
                dx = (x + pw/2) - self.rect.width / 2
                dy = (y + ph/2) - self.rect.height / 2
                dist = math.hypot(dx, dy)
                vel_x = (dx / dist if dist != 0 else 0) * random.uniform(50, 100)
                vel_y = (dy / dist if dist != 0 else 0) * random.uniform(50, 100) - 100
                # --- MODIFIED: Use screen_rect for particle position ---
                piece = {'surf': piece_surf, 'pos': [screen_rect.x + x, screen_rect.y + y], 'vel': [vel_x, vel_y], 'rot': 0, 'rot_speed': random.uniform(-180, 180), 'lifespan': random.uniform(1.0, 2.0)}
                self.shatter_pieces.append(piece)

        if game.current_play_style != 'The Stage':
            risk_percent = self.get_risk_percentage()
            fill_ratio = risk_percent / 50.0
            if fill_ratio > 0:
                _, base_color = self.get_card_colors(sky_background)
                liquid_color = lerp_color(base_color, (220, 50, 50), 0.7)
                if self.lives == 1: liquid_color = lerp_color(liquid_color, (255, 255, 255), 0.4)
                num_juice_particles = int(80 * fill_ratio)
                for _ in range(num_juice_particles):
                    # --- MODIFIED: Use screen_rect for liquid splash position ---
                    start_y = screen_rect.y + self.rect.height * (1 - random.uniform(0, fill_ratio))
                    particle = {'pos': [screen_rect.centerx + random.uniform(-20, 20), start_y], 'vel': [random.uniform(-50, 50), random.uniform(-100, 20)], 'lifespan': random.uniform(0.8, 1.5), 'initial_lifespan': 1.5, 'size': random.uniform(3, 6), 'color': liquid_color, 'gravity': 400.0}
                    self.liquid_splash_particles.append(particle)

    def _get_base_rect(self, num_cards_in_stack, _depth=0):
        if _depth > 30:
            print("Error: Max recursion depth in _get_base_rect. Check for circular card parentage.")
            return self.rect.copy()
        if self.parent_card:
            # --- MODIFIED: Pass stack count up the chain ---
            parent_base_rect = self.parent_card._get_base_rect(num_cards_in_stack, _depth + 1)
            # --- END MODIFICATION ---
            try:
                idx = self.parent_card.stacked_cards.index(self)

                # --- MODIFIED: Get dynamic offset ---
                dynamic_offset = get_dynamic_stack_offset(num_cards_in_stack)
                return parent_base_rect.move(0, (idx + 1) * dynamic_offset)
                # --- END MODIFICATION ---

            except ValueError:
                return parent_base_rect
        else:
            return self.rect.copy()

    def get_screen_rect(self):
        game = sys.modules['game']
        top_level_card = self
        while top_level_card.parent_card:
            top_level_card = top_level_card.parent_card

        # --- ADDED: Get total stack count ---
        num_cards = len([top_level_card] + top_level_card.stacked_cards)
        # --- END ADDITION ---

        hover_y_offset = -config.CARD_FLOAT_AMOUNT * top_level_card.hover_intensity
        y_offset = CARD_SELECT_LIFT if top_level_card is game.holding_card else hover_y_offset

        # --- MODIFIED: Pass stack count to _get_base_rect ---
        base_rect = self._get_base_rect(num_cards)
        # --- END MODIFICATION ---

        return base_rect.move(0, y_offset)

    def to_dict(self):
        return {
            'value': self.value, 'clicks': self.clicks, 'lives': self.lives,
            'statuses': list(self.statuses), 'stacked_cards': [c.to_dict() for c in self.stacked_cards],
            'freeze_timer': self.freeze_timer,
            'shatter_timer': self.shatter_timer,
            'is_frozen': self.is_frozen,
            'alive': self.alive,                 # <-- ADD THIS
            'is_falling': self.is_falling,       # <-- ADD THIS
            'removed_after_fall': self.removed_after_fall,
            'is_gift': self.is_gift
        }

    @classmethod
    def from_dict(cls, data):
        card = cls(0, 0, data['value'])
        card.clicks = data.get('clicks', 0)
        card.lives = data.get('lives', 1)
        card.statuses = set(data.get('statuses', []))
        card.is_gift = data.get('is_gift', False)

        card.freeze_timer = data.get('freeze_timer', 11)
        card.shatter_timer = data.get('shatter_timer', -1)
        card.is_frozen = data.get('is_frozen', False)

        card.alive = data.get('alive', True)
        card.is_falling = data.get('is_falling', False)
        card.removed_after_fall = data.get('removed_after_fall', False)

        card.stacked_cards = [cls.from_dict(c_data) for c_data in data.get('stacked_cards', [])]
        for c in card.stacked_cards: c.parent_card = card
        return card


    def tap(self):
        from game import sky_background, cards_lost, active_buffs, active_debuffs, permanent_debuffs, permanent_buffs, tutorial_manager, sys, bf, current_play_style, mixed_styles, sound_manager, get_all_cards, current_boss

        # --- PERFORMANCE FIX: "The Stage" playstyle now triggers effects only for the primary card ---
        is_primary_tap_in_stage = (current_play_style == 'The Stage' or 'The Stage' in mixed_styles) and not hasattr(self, '_is_chain_tap')

        if is_primary_tap_in_stage:
            all_living_cards = [c for c in get_all_cards() if c.alive]
            sound_manager.play_card_tap(0) # Play sound ONCE for the group action.

            for card in all_living_cards:
                card._is_chain_tap = True
                card.tap()
                delattr(card, '_is_chain_tap')
            return # Stop execution for the original card, as it was handled in the loop.

        if self.is_frozen:
            return
        if 'gambler_loss' in permanent_debuffs and self.is_prime(self.value):
             return
        

        if 'witchs_curse' in active_buffs:
            self.value = 1
            self.flash_timer = 60
            self._mark_dirty()
            del active_buffs['witchs_curse']
            bf.show_modifier_animation(sys.modules['game'], "Cursed!", self, color=(200, 100, 255))
            sound_manager.play_sfx('error')
            return

        tapper_nerf_active = 'tapper_penalty' in permanent_debuffs and random.random() < 0.5
        can_increase_value = not (current_boss and current_boss['id'] == 'the_tapper') and not tapper_nerf_active

        if tutorial_manager and tutorial_manager.is_active and tutorial_manager.steps[tutorial_manager.current_step_index]['id'] == 'tap_card': tutorial_manager.advance_step()
        max_val = 999 if 'eclipse_win' in permanent_buffs else 99
        if 'castle_upkeep' in active_debuffs: max_val = 11
        if self.tap_timer > 0 or (self.value >= max_val and can_increase_value) or 'locked' in self.statuses or 'dud' in self.statuses: return
        if not self.alive or self.is_falling or self.is_moving: return
        

        def handle_card_break():
            if 'rout' in active_debuffs or 'rout' in permanent_debuffs:
                all_other_cards = [c for c in get_all_cards() if c.alive and c is not self]
                for other_card in all_other_cards:
                    other_card.clicks += 1
                    other_card.flash_timer = 30
                    other_card._mark_dirty()
                if all_other_cards:
                    bf.show_modifier_animation(sys.modules['game'], "Rout!", color=(255, 100, 100))
            self.trigger_shatter_effect(sky_background)
            self._mark_dirty()

        # --- PERFORMANCE FIX: Only trigger expensive visual effects if this is NOT a chained tap ---
        is_chained_tap = hasattr(self, '_is_chain_tap')
        if not is_chained_tap:
            self.trigger_tap_animation()
            sound_manager.play_card_tap(self.clicks)
            self.particle_system.emit(self.rect.centerx, self.rect.centery, self.particle_color, min(5, 1 + self.clicks // 2))

        
        if can_increase_value:
            value_to_add = 1

            if 'cookie_clicker' in active_buffs:
                bonus = active_buffs['cookie_clicker'].get('count', 1)
                value_to_add = bonus
                bf.show_modifier_animation(sys.modules['game'], f"+{bonus}!", self)
                active_buffs['cookie_clicker']['count'] -= 1
                if active_buffs['cookie_clicker']['count'] < 1:
                    del active_buffs['cookie_clicker']

            elif 'master_blacksmith' in active_buffs:
                value_to_add = 3

            if 'jester_win' in permanent_buffs and random.random() < 0.15:
                value_to_add *= 5
                bf.show_modifier_animation(sys.modules['game'], "x5 Cackle!", self, color=(255, 100, 255))
            if 'knighted' in self.statuses:
                self.value = self.value ** 2
                self.value = min(self.value, max_val)
                bf.show_modifier_animation(sys.modules['game'], "Squared!", self, color=(255, 215, 0))
           
            if current_boss and current_boss['id'] == 'jester':
                if random.random() < 0.5:
                    self.value += value_to_add
                else:
                    self.value = max(1, self.value - value_to_add)
                self.value = min(self.value, max_val)
            else:
                self.value += value_to_add
                self.value = min(self.value, max_val)
          
        increase_risk = True

        if 'vaccine' in active_buffs:
            increase_risk = False
            active_buffs['vaccine']['count'] -= 1
            if active_buffs['vaccine'].get('count', 0) <= 0:
                del active_buffs['vaccine']

        if 'shielded' in self.statuses:
            increase_risk = False
            if hasattr(self, 'status_shielded_count'):
                self.status_shielded_count -= 1
                if self.status_shielded_count <= 0:
                    self.statuses.remove('shielded')
            else:
                self.statuses.remove('shielded')
        # --- ADDED: For Chemist Reward ---
        if 'chemist_win' in permanent_buffs and self.get_risk_percentage() > 16 and random.random() < 0.50:
            increase_risk = False
            bf.show_modifier_animation(sys.modules['game'], "Risk-Free!", self, color=(100, 255, 100))
        # --- END MODIFICATION ---
        if increase_risk:
            self.clicks += 1
            # --- PERFORMANCE FIX: Only trigger liquid splash for the primary tap ---
            if not is_chained_tap:
                self.trigger_liquid_splash()

        if increase_risk and random.randint(1, 100) <= self.get_risk_percentage():
            if 'guardian_angel' in active_buffs:
                self.clicks = 0; self.flash_timer = 60; del active_buffs['guardian_angel']; bf.show_modifier_animation(sys.modules['game'], "Saved!", self)
            elif self.lives > 0:
                self.lives -= 1
                self.clicks = 0
                if current_play_style == 'Frosty Heights' or 'Frosty Heights' in mixed_styles:
                    self.freeze_timer = 11
                    self.flash_timer = 20
                    for _ in range(10):
                        thaw_color = (255, 200, 150)
                        self.particle_system.emit(
                            self.rect.centerx + random.randint(-30, 30),
                            self.rect.centery + random.randint(-30, 30),
                            thaw_color,
                            count=1
                        )
            else:
                self.lives = 0
                handle_card_break()
        self._mark_dirty()

        
    def get_risk_percentage(self):
        game = sys.modules['game']
        if 'golden' in self.statuses: return 0
        if game.current_play_style == 'Ancient' or 'Ancient' in game.mixed_styles:
            risk_rate = 1
        else:
            risk_rate = 2
        if 'dreaded' in game.active_debuffs or 'road_sign_loss' in game.permanent_debuffs: risk_rate = 4
        return min(50, self.clicks * risk_rate)

    def update(self, dt):
        game = sys.modules['game']
        dt_sec = dt / 1000.0

        if self.flash_timer > 0:
            self.flash_timer -= 1

        if self.is_frozen:
            self.wobble_intensity = 0.5 + math.sin(pygame.time.get_ticks() * 0.02) * 0.5

        if self.is_shattering:
            for piece in self.shatter_pieces[:]:
                piece['vel'][1] += 450 * dt_sec
                piece['pos'][0] += piece['vel'][0] * dt_sec; piece['pos'][1] += piece['vel'][1] * dt_sec
                piece['rot'] += piece['rot_speed'] * dt_sec; piece['lifespan'] -= dt_sec
                if piece['lifespan'] <= 0: self.shatter_pieces.remove(piece)
            if not self.shatter_pieces and not self.liquid_splash_particles: self.removed_after_fall = True
            for p in self.liquid_splash_particles[:]:
                p['vel'][1] += p['gravity'] * dt_sec; p['pos'][0] += p['vel'][0] * dt_sec; p['pos'][1] += p['vel'][1] * dt_sec
                p['lifespan'] -= dt_sec
                if p['lifespan'] <= 0: self.liquid_splash_particles.remove(p)
            return

        hover_in_speed = 0.3
        hover_out_speed = 0.2
        target_hover = 1.0 if self.is_hovered_by_mouse else 0.0
        speed = hover_in_speed if target_hover > self.hover_intensity else hover_out_speed
        self.hover_intensity += (target_hover - self.hover_intensity) * speed
        if abs(target_hover - self.hover_intensity) < 0.01: self.hover_intensity = target_hover

        self.idle_timer += dt_sec

        # --- MODIFICATION: Removed Frosty Heights particle effect ---
        # (Removed particle emit logic that was here)
        # --- END MODIFICATION ---

        if self.liquid_agitation > 0.1: self.liquid_agitation *= self.liquid_agitation_decay
        else: self.liquid_agitation = 0.0
        if self.wobble_intensity > 0.1: self.wobble_intensity *= self.wobble_decay_rate
        else: self.wobble_intensity = 0.0; self.wobble_timer = 0.0
        if self.wobble_intensity > 0.1: self.wobble_timer += dt_sec * self.wobble_frequency
        if self.scroll_anim_timer > 0:
            self.scroll_anim_timer -= dt_sec
            self.scroll_z_offset += (0.0 - self.scroll_z_offset) * self.spring_tension
            self.scroll_scale += (1.0 - self.scroll_scale) * self.spring_tension
            if self.scroll_anim_timer <= 0: self.scroll_z_offset = 0.0; self.scroll_scale = 1.0
        self.particle_system.update(dt)
        if self.tap_timer > 0: self.tap_timer -= dt_sec; self.tap_scale = 1.0 + 0.08 * math.sin(self.tap_timer * (math.pi / 0.2))
        else: self.tap_scale = 1.0

        if self.rotation_return_timer > 0:
            self.rotation_return_timer -= dt_sec
        if self.rotation_return_timer <= 0 and abs(self.target_rotation) < 10:
            self.target_rotation = 0

        if abs(self.target_rotation - self.rotation) > 0.1:
            self.rotation += (self.target_rotation - self.rotation) * self.spring_tension
        else:
            self.rotation = self.target_rotation

        if self.is_moving:
            dx, dy = self.target_x - self.rect.x, self.target_y - self.rect.y; dist = math.hypot(dx, dy)
            if dist < self.move_speed: self.rect.topleft = (self.target_x, self.target_y); self.is_moving = False
            else: self.rect.x += (dx / dist) * self.move_speed; self.rect.y += (dy / dist) * self.move_speed
        self.liquid_wave_timer += dt_sec * 4.0
        for p in self.liquid_splash_particles[:]:
            p['vel'][1] += p['gravity'] * dt_sec; p['pos'][0] += p['vel'][0] * dt_sec; p['pos'][1] += p['vel'][1] * dt_sec
            p['lifespan'] -= dt_sec
            if p['lifespan'] <= 0: self.liquid_splash_particles.remove(p)
        for stacked_card in self.stacked_cards: stacked_card.update(dt)

    def _render_surface(self, sky_background, is_top_card_in_stack, is_stacked_card):
        game = sys.modules['game']
        self.cached_surface = pygame.Surface(self.rect.size, pygame.SRCALPHA)
        top_color, bottom_color = self.get_card_colors(sky_background)
        if is_stacked_card:
            top_color = tuple(int(c * 0.8) for c in top_color)
            bottom_color = tuple(int(c * 0.8) for c in bottom_color)

        self.draw_pixelated_gradient(self.cached_surface, self.cached_surface.get_rect(), top_color, bottom_color)

        if is_top_card_in_stack:
            if self.lives > 0:
                max_icons_to_draw = 4
                num_lives_to_draw = min(self.lives, max_icons_to_draw)

                for i in range(num_lives_to_draw):
                    icon_center_x = self.rect.width - 22 - (i * 22)
                    icon_center_y = 22

                    petal_color, petal_radius, petal_dist = (240, 240, 255), 5, 6
                    for p in range(5):
                        angle = (p / 5) * 2 * math.pi
                        px = icon_center_x + math.cos(angle) * petal_dist
                        py = icon_center_y + math.sin(angle) * petal_dist
                        pygame.draw.circle(self.cached_surface, petal_color, (px, py), petal_radius)
                    pygame.draw.circle(self.cached_surface, (255, 220, 80), (icon_center_x, icon_center_y), 4)

                if self.lives > max_icons_to_draw:
                    extra_lives_text = f"+{self.lives - max_icons_to_draw}"
                    text_pos_x = self.rect.width - 20 - (num_lives_to_draw * 18)
                    # MODIFIED: Use assets manager for font
                    draw_text_with_shadow(self.cached_surface, extra_lives_text, assets.fonts['tiny'], (255, 255, 255), (text_pos_x, 22), (20,20,30), align="center")

            # Buff circles are now drawn in _draw_as_stack after the liquid layer

        self.is_dirty = False

    def draw_music_blocks(self, surface, rect, render_scale=1, sky_background=None):
        """
        --- PERFORMANCE OPTIMIZED ---
        Draws pixelated, independently moving blocks using a pre-rendered gradient
        surface to avoid thousands of individual draw calls.
        """
        risk_percent = self.get_risk_percentage()
        if risk_percent <= 0: return

        # Create the gradient surface once and cache it
        if self._music_bar_gradient_surface is None:
            color_bottom = (20, 10, 40)
            color_mid = (100, 50, 220)
            color_top = (200, 180, 255)

            grad_h = int(rect.height)
            self._music_bar_gradient_surface = pygame.Surface((1, grad_h))
            for y in range(grad_h):
                t = y / (grad_h - 1) if grad_h > 1 else 0
                # Invert t because blitting from top, but colors are from bottom
                t = 1.0 - t
                if t < 0.5:
                    pixel_color = lerp_color(color_bottom, color_mid, t * 2)
                else:
                    pixel_color = lerp_color(color_mid, color_top, (t - 0.5) * 2)
                self._music_bar_gradient_surface.set_at((0, y), pixel_color)

        num_main_blocks = 5
        num_total_bars = num_main_blocks * 2 - 1
        total_padding = 4 * render_scale

        bar_width = (rect.width - total_padding * (num_total_bars + 1)) / num_total_bars
        max_fill_height = rect.height * (risk_percent / 50.0)
        current_time = pygame.time.get_ticks()

        for i in range(num_total_bars):
            if i >= len(self.music_bar_params): continue

            params = self.music_bar_params[i]
            is_main_bar = (i % 2 == 0)

            primary_beat = (math.sin(current_time * params['primary_freq'] + params['phase_offset']) + 1) / 2.0
            primary_beat = primary_beat ** 3.0
            secondary_beat = (math.sin(current_time * params['secondary_freq'] + params['phase_offset']) + 1) / 2.0

            if is_main_bar:
                rhythm = (primary_beat * 0.7 + secondary_beat * 0.3) * params['amplitude_modifier']
                block_height = max(1, max_fill_height * rhythm)
            else:
                rhythm = (secondary_beat * 0.6 + primary_beat * 0.1) * params['amplitude_modifier']
                block_height = max(1, max_fill_height * rhythm * 0.5)

            if block_height < 1: continue

            bar_x = total_padding + i * (bar_width + total_padding)
            bar_y = rect.height - block_height

            # --- THE OPTIMIZATION ---
            # Instead of looping and drawing pixels, we scale a single gradient strip.
            # This is dramatically faster.
            scaled_gradient = pygame.transform.scale(self._music_bar_gradient_surface, (int(bar_width), int(rect.height)))

            # Blit only the visible part of the gradient for this bar
            surface.blit(scaled_gradient, (bar_x, bar_y), area=pygame.Rect(0, bar_y, bar_width, block_height))

            # Add peak flash effect
            if is_main_bar and rhythm > 0.75:
                flash_amount = min(1.0, (rhythm - 0.75) / 0.25)
                flash_alpha = int(255 * flash_amount * 0.8)
                if flash_alpha > 0:
                    flash_color = (255, 255, 255, flash_alpha)
                    # --- THE FIX ---
                    # Create a temporary surface for the flash, fill it, and blit it with the ADD flag.
                    if bar_width >= 1 and block_height >= 1:
                        self._white_pixel_surface.set_alpha(flash_alpha)
                        scaled_flash = pygame.transform.scale(self._white_pixel_surface, (int(bar_width), int(block_height)))
                        surface.blit(scaled_flash, (bar_x, bar_y), special_flags=pygame.BLEND_RGBA_ADD)

    def draw_risk_liquid(self, surface, rect, render_scale=1, sky_background=None):
        if 'ignorant' in self.statuses:
            return
        
        risk_percent = self.get_risk_percentage()
        if risk_percent <= 0: return

        fill_ratio = risk_percent / 50.0
        fill_height = rect.height * fill_ratio

        _, base_color = self.get_card_colors(sky_background=sky_background)

        if self.is_frozen:
            liquid_color = lerp_color(base_color, (200, 220, 255), 0.9)
        else:
            liquid_color = lerp_color(base_color, (220, 60, 60), 0.7)
            if self.lives == 1:
                liquid_color = lerp_color(liquid_color, (255, 255, 255), 0.3)

        liquid_surface = pygame.Surface(rect.size, pygame.SRCALPHA)

        if self.is_frozen:
             wave_surface_y = rect.height - fill_height
             wave_points = [(0, wave_surface_y), (rect.width, wave_surface_y), (rect.width, rect.height), (0, rect.height)]
        else:
            wave_amplitude_base = (3.0 * render_scale) + self.liquid_agitation * 0.3 + self.wobble_intensity * 0.15
            wave_surface_y = rect.height - fill_height
            num_points = max(40, rect.width // 3)
            wave_points = []
            for i in range(num_points + 1):
                x = rect.width * (i / num_points)
                p_wave = math.sin(self.liquid_wave_timer * 1.8 + x * 0.05) * wave_amplitude_base
                s_wave = math.sin(self.liquid_wave_timer * 3.1 + x * 0.09) * (wave_amplitude_base * 0.4)
                wave_y = wave_surface_y + p_wave + s_wave
                wave_points.append((x, wave_y))
            wave_points.extend([(rect.width, rect.height), (0, rect.height)])

        if len(wave_points) > 2:
            dark_liquid = tuple(max(0, c - 40) for c in liquid_color)
            steps = 4

            for i in range(steps):
                t = i / (steps -1)
                color = lerp_color(dark_liquid, liquid_color, t)
                h = math.ceil(fill_height / steps)
                y = rect.height - ((i + 1) * h)
                pygame.draw.rect(liquid_surface, color, (0, y, rect.width, h))

            if self.is_frozen:
                for _ in range(15):
                    start_x = random.uniform(0, rect.width)
                    start_y = random.uniform(wave_surface_y, rect.height)
                    if start_y > wave_surface_y:
                        length = random.uniform(3, 8)
                        angle = random.choice([0, 45, 90, 135, 180, 225, 270, 315])
                        rad = math.radians(angle)
                        end_x = start_x + math.cos(rad) * length
                        end_y = start_y + math.sin(rad) * length
                        pygame.draw.line(liquid_surface, (255, 255, 255, 70), (start_x, start_y), (end_x, end_y), 1)

            mask_surf = pygame.Surface(rect.size, pygame.SRCALPHA)
            pygame.draw.polygon(mask_surf, (255, 255, 255, 255), wave_points)
            liquid_surface.blit(mask_surf, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)

        liquid_mask = pygame.Surface(rect.size, pygame.SRCALPHA)
        pygame.draw.rect(liquid_mask, (255, 255, 255, 255), liquid_mask.get_rect(), border_radius=int(20 * render_scale))
        liquid_surface.blit(liquid_mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        surface.blit(liquid_surface, (0, 0))

    def draw(self, surface, sky_background, alpha_override=255):
        if self.parent_card: return
        self._draw_as_stack(surface, sky_background, alpha_override)




    def _draw_as_stack(self, surface, sky_background, alpha_override):
        game = sys.modules['game']
        if self.removed_after_fall: return

        top_level_card = self

        if game.current_play_style == 'The Stage':
            idle_x_offset, idle_y_offset, idle_rotation = 0, 0, 0
        else:
            x_progress = top_level_card.idle_timer * top_level_card.idle_sway_speed + top_level_card.bob_phase_offset
            y_progress = top_level_card.idle_timer * top_level_card.idle_bob_speed + top_level_card.bob_phase_offset
            base_sway = math.sin(x_progress) * top_level_card.idle_sway_amount
            idle_x_offset = base_sway + (top_level_card.sway_direction_bias * 0.5)
            base_bob = math.cos(y_progress) * top_level_card.idle_bob_amount
            idle_y_offset = base_bob
            idle_rotation = math.cos(x_progress) * top_level_card.idle_rot_amount * top_level_card.rotation_personality

        hover_scale = 1.0 + (0.05 * top_level_card.hover_intensity)
        hover_rotation = -3.0 * top_level_card.hover_intensity * top_level_card.rotation_personality
        hover_y_lift = -(config.CARD_FLOAT_AMOUNT + 2) * top_level_card.hover_intensity

        lerp_factor = 1.0 - top_level_card.hover_intensity
        final_x_offset = idle_x_offset * lerp_factor
        final_y_offset_base = (idle_y_offset * lerp_factor) + hover_y_lift
        final_rotation_base = idle_rotation * lerp_factor + hover_rotation

        y_offset = CARD_SELECT_LIFT if top_level_card is game.holding_card else final_y_offset_base
        x_offset = 0 if top_level_card is game.holding_card else final_x_offset

        if y_offset != 0 or x_offset != 0:
            shadow_rect = top_level_card.rect.copy()
            shadow_rect.x += int(x_offset * 0.2)
            shadow_rect.y += max(6, int(8 - y_offset * 0.6))
            
            # --- MODIFIED: Calculate dynamic offset for shadow height ---
            all_cards_in_stack_for_shadow = [top_level_card] + top_level_card.stacked_cards
            num_cards_for_shadow = len(all_cards_in_stack_for_shadow)
            dynamic_offset_for_shadow = get_dynamic_stack_offset(num_cards_for_shadow)
            shadow_rect.height += (num_cards_for_shadow - 1) * abs(dynamic_offset_for_shadow)
            # --- END MODIFICATION ---
            
            shadow_surf = pygame.Surface(shadow_rect.size, pygame.SRCALPHA)
            shadow_intensity = min(1.0, (abs(y_offset) + abs(x_offset) * 0.3) / (abs(CARD_SELECT_LIFT if game.holding_card else config.CARD_FLOAT_AMOUNT) + 3))
            shadow_alpha = int(60 * shadow_intensity)
            pygame.draw.rect(shadow_surf, (20, 15, 30, shadow_alpha), shadow_surf.get_rect(), border_radius=12)
            surface.blit(shadow_surf, shadow_rect.topleft)

        all_cards_in_stack = [top_level_card] + top_level_card.stacked_cards
        # --- ADDED: Calculate the dynamic offset based on stack size ---
        num_cards = len(all_cards_in_stack)
        dynamic_offset = get_dynamic_stack_offset(num_cards)
        # --- END ADDITION ---
        for i, card_to_draw in enumerate(all_cards_in_stack):
            # --- FIX: Check each individual card for shattering or removal ---
            if card_to_draw.is_shattering:
                for piece in card_to_draw.shatter_pieces:
                    alpha = max(0, min(255, int(255 * (piece['lifespan'] / 1.5))))
                    if alpha > 0:
                        rotated_surf = pygame.transform.rotate(piece['surf'], piece['rot'])
                        rotated_surf.set_alpha(alpha)
                        surface.blit(rotated_surf, rotated_surf.get_rect(center=piece['pos']))
                for p in card_to_draw.liquid_splash_particles:
                    alpha = max(0, int(255 * (p['lifespan'] / p['initial_lifespan'])))
                    color = (*p['color'], alpha)
                    if alpha > 0: pygame.draw.circle(surface, color, p['pos'], p['size'])
                continue # Skip to the next card in the stack
            
            if card_to_draw.removed_after_fall:
                continue
            # --- END FIX ---
            
            is_top_card, is_stacked = (i == len(all_cards_in_stack) - 1), i > 0

            pop_anim = card_to_draw.pop_in_animation

            # --- START MODIFICATION: Fix for stacked card visuals ---
            # This ensures cards that get promoted from a stack are re-rendered
            needs_rerender = False
            if card_to_draw.is_stacked_cache is None or card_to_draw.is_stacked_cache != is_stacked:
                needs_rerender = True
                card_to_draw.is_stacked_cache = is_stacked
            
            if card_to_draw.is_dirty or not card_to_draw.cached_surface or needs_rerender:
                card_to_draw._render_surface(sky_background, is_top_card, is_stacked)
            # --- END MODIFICATION ---

            if not card_to_draw.cached_surface: continue

            final_surf = card_to_draw.cached_surface.copy()

            if card_to_draw.is_frozen:
                frost_surface = pygame.Surface(final_surf.get_size(), pygame.SRCALPHA)
                frost_color = (230, 245, 255, 90)
                pygame.draw.rect(frost_surface, frost_color, final_surf.get_rect(), border_radius=12)
                for _ in range(8):
                    cx,cy = random.randint(10, final_surf.get_width() - 10), random.randint(10, final_surf.get_height() - 10)
                    for angle in range(0, 360, 60):
                        rad = math.radians(angle)
                        ex = cx + math.cos(rad) * 8; ey = cy + math.sin(rad) * 8
                        pygame.draw.line(frost_surface, (255, 255, 255, 120), (cx, cy), (ex, ey), 1)
                final_surf.blit(frost_surface, (0, 0))

                # --- START MODIFICATION: Draw generated crack lines ---
                if card_to_draw._crack_lines:
                    for start_pos, end_pos in card_to_draw._crack_lines:
                        # Draw a semi-transparent white line
                        pygame.draw.line(final_surf, (255, 255, 255, 100), start_pos, end_pos, 2)
                        # Draw a slightly darker, thinner line for depth
                        pygame.draw.line(final_surf, (200, 220, 255, 80), (start_pos[0]+1, start_pos[1]+1), (end_pos[0]+1, end_pos[1]+1), 1)
                # --- END MODIFICATION ---


            if card_to_draw.alive and not card_to_draw.is_falling and not pop_anim.is_active:
                if game.current_play_style == 'The Stage':
                    
                    if is_top_card:
                        card_to_draw.draw_music_blocks(final_surf, final_surf.get_rect(), sky_background=sky_background)
                else:
                    
                    card_to_draw.draw_risk_liquid(final_surf, final_surf.get_rect(), sky_background=sky_background)

            # --- START MODIFICATION: Frosty Heights Pre-Freeze Vignette ---
            if (game.current_play_style == 'Frosty Heights' or 'Frosty Heights' in game.mixed_styles) and \
               not card_to_draw.is_frozen and card_to_draw.freeze_timer <= 10:
                
                # Calculate fade intensity (0.0 at timer=10, 1.0 at timer=0)
                t = 1.0 - (max(0, card_to_draw.freeze_timer) / 10.0)
                vignette_alpha = int(220 * t) # Max alpha of 220
                
                if vignette_alpha > 5:
                    # Create a surface for the white fade
                    fade_surf = pygame.Surface(final_surf.get_size(), pygame.SRCALPHA)
                    fade_color = (255, 255, 255, vignette_alpha)
                    
                    # Draw a filled rect for the fade
                    pygame.draw.rect(fade_surf, fade_color, final_surf.get_rect())

                    # Create a mask to respect the rounded corners (12 is the radius)
                    mask = pygame.Surface(final_surf.get_size(), pygame.SRCALPHA)
                    pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=12) 

                    # Apply the mask to the fade surface
                    fade_surf.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
                    
                    # Blit the masked fade onto the main card surface
                    final_surf.blit(fade_surf, (0, 0))
            # --- END MODIFICATION ---
            
            # --- MODIFICATION: Draw buff circles ABOVE the liquid layer ---
            if is_top_card:
                pos_statuses = [s for s in card_to_draw.statuses if s in bf.POSITIVE_STATUSES or s == 'golden']
                neg_statuses = [s for s in card_to_draw.statuses if s not in bf.POSITIVE_STATUSES and s != 'golden']
                dot_y = final_surf.get_height() - 20
                if pos_statuses and neg_statuses: 
                    dot_y = final_surf.get_height() - 28
                
                if pos_statuses:
                    start_x = (final_surf.get_width() - (len(pos_statuses) * 10 - 2)) / 2
                    for j, _ in enumerate(pos_statuses):
                        pygame.draw.circle(final_surf, (120, 150, 255), (start_x + j * 10, dot_y), 4)
                
                if neg_statuses:
                    dot_y = final_surf.get_height() - 10 if pos_statuses else final_surf.get_height() - 20
                    start_x = (final_surf.get_width() - (len(neg_statuses) * 10 - 2)) / 2
                    for j, _ in enumerate(neg_statuses):
                        pygame.draw.circle(final_surf, (255, 120, 120), (start_x + j * 10, dot_y), 4)
            # --- END MODIFICATION ---

            # --- START MODIFICATION (Text Outline) ---
            #
            # This logic replaces the original draw_text_with_shadow call for the card value.
            #
            is_jester_challenge = (game.current_boss and game.current_boss['id'] == 'jester')
            is_fools_folly_debuff = ('fools_folly' in game.permanent_debuffs)

            if not card_to_draw.alive:
                val_text = "X"
            elif 'dud' in card_to_draw.statuses:
                val_text = "DUD"
            elif is_jester_challenge or is_fools_folly_debuff:
                val_text = "?"
            else:
                val_text = str(card_to_draw.value)

            txt_font = assets.fonts['small'] if len(val_text) > 4 else assets.fonts['font']
            text_color = (240, 220, 200) if card_to_draw.alive else (220, 120, 120)
            text_pos = (card_to_draw.rect.width / 2, card_to_draw.rect.height / 2 - 10)

            # Check if the vignette is active
            should_outline = (game.current_play_style == 'Frosty Heights' or 'Frosty Heights' in game.mixed_styles) and \
                             not card_to_draw.is_frozen and card_to_draw.freeze_timer <= 10 and \
                             (1.0 - (max(0, card_to_draw.freeze_timer) / 10.0)) > 0.1 # Only outline if fade is visible
            
            if should_outline:
                # Draw with a black outline if the white vignette is showing
                draw_text_outlined(final_surf, val_text, txt_font, text_color, (0, 0, 0), text_pos, center=True)
            else:
                # Draw normally with a shadow
                draw_text_with_shadow(final_surf, val_text, txt_font, text_color, text_pos, (25, 20, 35), align="center")
            #
            # --- END MODIFICATION ---

            border_main, border_shadow = card_to_draw.get_border_colors()
            card_to_draw.draw_royal_card_border(final_surf, final_surf.get_rect(), border_main, border_shadow, is_top_card)
            if self.is_gift:
               draw_gift_bow(self.cached_surface, self.cached_surface.get_rect())

            if is_top_card and top_level_card is game.holding_card and game.split >= 1:
                elapsed_time = pygame.time.get_ticks() - game.hold_start_time
                SPLIT_VISUAL_DELAY = 200.0
                if elapsed_time > SPLIT_VISUAL_DELAY:
                    total_split_duration, time_into_split = 1500.0, elapsed_time - SPLIT_VISUAL_DELAY
                    actual_split_timer_duration = total_split_duration - SPLIT_VISUAL_DELAY
                    progress = min(1.0, time_into_split / actual_split_timer_duration)
                    bar_height, bar_y = 8, final_surf.get_height() - 8 - 5
                    bar_width = (final_surf.get_width() - 10) * progress
                    bar_fill_rect = pygame.Rect(5, bar_y, bar_width, bar_height)
                    pygame.draw.rect(final_surf, (240, 240, 255), bar_fill_rect, border_radius=3)
            
            # --- START MODIFICATION ---
            # Removed all Frosty Heights visual effects (vignette and cracks)
            # --- This comment is now outdated, as the logic has been re-implemented above ---
            # --- END MODIFICATION ---

            if pop_anim.is_active:
                progress = pop_anim.get_progress(); w, h = final_surf.get_size()
                if progress > 0:
                    pixel_w, pixel_h = max(1, int(w * progress)), max(1, int(h * progress))
                    try:
                        pixelated = pygame.transform.scale(final_surf, (pixel_w, pixel_h))
                        final_surf = pygame.transform.scale(pixelated, (w, h))
                    except pygame.error: pass
                final_scale, final_rotation, current_alpha = pop_anim.scale, pop_anim.angle, pop_anim.alpha
            else:
                current_hover_scale = 1.0 if top_level_card is game.holding_card else hover_scale
                final_scale = card_to_draw.tap_scale * card_to_draw.scroll_scale * current_hover_scale
                final_rotation = card_to_draw.rotation if abs(card_to_draw.rotation) > 0.5 else (0 if top_level_card is game.holding_card else final_rotation_base)
                current_alpha = card_to_draw.alpha

            wobble_x = math.sin(top_level_card.wobble_timer) * top_level_card.wobble_intensity * 0.3
            wobble_y = math.cos(top_level_card.wobble_timer * 1.3) * top_level_card.wobble_intensity * 0.2

            # --- START: Corrected Transform Logic ---
            
            rotated_surf = pygame.transform.rotate(final_surf, final_rotation)
            transformed_surf = rotated_surf

            if abs(final_scale - 1.0) > 0.01:
                new_size = (int(rotated_surf.get_width() * final_scale), 
                            int(rotated_surf.get_height() * final_scale))
                
                if new_size[0] > 0 and new_size[1] > 0:
                    try:
                        transformed_surf = pygame.transform.smoothscale(rotated_surf, new_size)
                    except (ValueError, pygame.error):
                        transformed_surf = rotated_surf
            
            # --- END: Corrected Transform Logic ---

            if card_to_draw.flash_timer > 0:
                FADE_IN_FRAMES, FADE_OUT_FRAMES, TOTAL_FRAMES = 12.0, 18.0, 30.0
                t = card_to_draw.flash_timer; norm = 1.0 - (t / TOTAL_FRAMES)
                if norm < (FADE_IN_FRAMES / TOTAL_FRAMES): progress = norm / (FADE_IN_FRAMES / TOTAL_FRAMES)
                else: fade_out_progress = (norm - (FADE_IN_FRAMES / TOTAL_FRAMES)) / (FADE_OUT_FRAMES / TOTAL_FRAMES); progress = 1.0 - fade_out_progress
                progress = max(0.0, min(1.0, progress))
                bar_height = max(8, int(transformed_surf.get_height() * 0.18)); bar_y = int(progress * transformed_surf.get_height()) - bar_height // 2
                bar_alpha = int(180 * progress) if norm < (FADE_IN_FRAMES / TOTAL_FRAMES) else int(180 * (1.0 - (1.0 - progress)))
                bar_alpha = max(0, min(180, bar_alpha))
                if bar_alpha > 0:
                    bar_surf = pygame.Surface(transformed_surf.get_size(), pygame.SRCALPHA)
                    pygame.draw.rect(bar_surf, (255, 255, 255, bar_alpha), pygame.Rect(0, bar_y, transformed_surf.get_width(), bar_height), border_radius=int(8 * final_scale))
                    mask = pygame.Surface(transformed_surf.get_size(), pygame.SRCALPHA); pygame.draw.rect(mask, (255,255,255,255), mask.get_rect(), border_radius=int(12 * final_scale))
                    bar_surf.blit(mask, (0,0), special_flags=pygame.BLEND_RGBA_MULT)
                    transformed_surf.blit(bar_surf, (0,0), special_flags=pygame.BLEND_RGBA_ADD)

            draw_rect_base = top_level_card.rect.copy()
            # --- MODIFIED: Use the calculated dynamic offset ---
            draw_rect_base.y += (i * dynamic_offset)
            # --- END MODIFICATION ---
            current_y_offset = y_offset + card_to_draw.scroll_z_offset

            draw_rect = transformed_surf.get_rect(center=draw_rect_base.center)
            draw_rect.x += int(x_offset + wobble_x)
            draw_rect.y += int(current_y_offset + wobble_y)

            transformed_surf.set_alpha(max(0, min(255, current_alpha, alpha_override)))
            surface.blit(transformed_surf, draw_rect)

            card_to_draw.particle_system.draw(surface)