import pygame
import options
import config
import os
from stats import player_stats
import background
import math
import json
from asset_manager import assets
from sound_manager import sound_manager
import steam
import functools
import pickle
import hashlib
from pathlib import Path
from localization import t as _t, LANGUAGE_DISPLAY_NAMES, SUPPORTED_LANGUAGES
import mobile_api

challenges_ui = {}
challenge_buttons_list = []
selected_challenge_id = None
SPRING_STIFFNESS = 0.15
SPRING_DAMPING = 0.75
SHIMMER_SPEED = 0.005

@functools.lru_cache(maxsize=128)


def get_cached_text_surf(text, font, color):
    return font.render(text, True, color)
# Try importing game data modules for Compendium data
try:
    import buffs as bf
except ImportError:
    bf = None

try:
    import debuff as db
except ImportError:
    db = None

def lerp_color(color1, color2, amount):
    """Linearly interpolates between two colors."""
    r = int(color1[0] + (color2[0] - color1[0]) * amount)
    g = int(color1[1] + (color2[1] - color1[1]) * amount)
    b = int(color1[2] + (color2[2] - color2[2]) * amount)
    return (r, g, b)

def draw_challenges_page(surface, background, dt):
    theme = options.THEME_DATA.get(options.game_settings['active_theme'], options.THEME_DATA['Royal'])
    ui_colors = theme['ui']
    
    if background:
        background.draw(surface, score=0)
    else:
        surface.fill(ui_colors['dark_bg'])
        
    scale_name = options.game_settings.get('text_scale', 'Small')
    scale = options.TEXT_SCALES.get(scale_name, 1.0)
    current_font = get_current_font('font')
    
    draw_text_with_shadow(surface, "Challenges", get_current_font('large'), ui_colors['gold'], 
                          (int(50 * scale), int(50 * scale)), ui_colors['text_shadow'], align="topleft")
    
    for btn in challenge_buttons_list:
        if btn.challenge_id == selected_challenge_id:
            pygame.draw.rect(surface, ui_colors['gold'], btn.rect.inflate(6, 6), 2, border_radius=10)
        
        if btn.challenge_id in player_stats.completed_challenges:
            if not btn.text.startswith("-+-"):
                btn.set_text(f"-+- {options.CHALLENGES_DATA[btn.challenge_id]['name']}")
        
        btn.draw(surface, dt)

    panel_x = int(380 * scale)
    panel_y = int(150 * scale)
    panel_w = config.VIRTUAL_WIDTH - panel_x - int(50 * scale)
    panel_h = config.VIRTUAL_HEIGHT - panel_y - int(150 * scale) 
    
    panel_rect = pygame.Rect(panel_x, panel_y, panel_w, panel_h)
    
    if selected_challenge_id and hasattr(options, 'CHALLENGES_DATA'):
        data = options.CHALLENGES_DATA.get(selected_challenge_id)
        if data:
            draw_text_with_shadow(surface, data['name'], get_current_font('extra_large'), ui_colors['gold'],
                                  (panel_rect.centerx, panel_rect.top + 20), ui_colors['text_shadow'], align="center")
            
            is_done = selected_challenge_id in player_stats.completed_challenges
            status_text = _t('ui.status_completed') if is_done else _t('ui.status_incomplete')
            status_color = ui_colors['green'] if is_done else ui_colors['red']
            
            draw_text_with_shadow(surface, status_text, current_font, status_color,
                                  (panel_rect.centerx, panel_rect.top + 80), ui_colors['text_shadow'], align="center")

            desc_rect = pygame.Rect(panel_rect.left + 20, panel_rect.top + 140, panel_rect.width - 40, 300)
            wrapped_lines = wrap_text(data['description'], get_current_font('font'), desc_rect.width)
            
            line_height = get_current_font('font').get_height() + 10
            for i, line in enumerate(wrapped_lines):
                draw_text_with_shadow(surface, line, get_current_font('font'), ui_colors['text'],
                                      (panel_rect.centerx, desc_rect.y + i * line_height), ui_colors['text_shadow'], align="center")

            start_btn = challenges_ui['start']
            start_btn.rect.centerx = config.VIRTUAL_WIDTH // 2
            start_btn.rect.bottom = config.VIRTUAL_HEIGHT - int(30 * scale)
            
            if is_done:
                start_btn.set_text("Replay Challenge")
            else:
                start_btn.set_text("Start Challenge")
                
            start_btn.draw(surface, dt)

    challenges_ui['back'].draw(surface, dt)
_current_font_cache = {}
_last_readability_mode = None

def get_current_font(font_type='font'):
    """Returns the appropriate font based on readability mode (cached)."""
    global _current_font_cache, _last_readability_mode
    
    current_mode = options.game_settings.get('readability_mode', False)
    
    # Clear cache if mode changed
    if current_mode != _last_readability_mode:
        _current_font_cache.clear()
        _last_readability_mode = current_mode
    
    # Return cached font if available
    if font_type in _current_font_cache:
        return _current_font_cache[font_type]
    
    # Build font map and cache it
    if current_mode:
        font_map = {
            'extra_large': assets.fonts.get('readable_extra_large') or assets.get_font('readable', 72),
            'large': assets.fonts.get('readable_large') or assets.get_font('readable', 48),
            'font': assets.fonts.get('readable') or assets.get_font('readable', 32),
            'small': assets.fonts.get('readable_small') or assets.get_font('readable', 24),
            'tiny': assets.fonts.get('readable_small') or assets.get_font('readable', 18) 
        }
    else:
        font_map = {
            'extra_large': assets.fonts['extra_large'],
            'large': assets.fonts['large'],
            'font': assets.fonts['font'],
            'small': assets.fonts['small'],
            'tiny': assets.fonts['tiny']
        }
    
    # Cache all fonts
    _current_font_cache.update(font_map)
    return font_map.get(font_type, font_map['font'])

def draw_text_with_shadow(surface, text, font, color, pos, shadow_color, align="topleft", get_rect=False, alpha=255):
    """Renders text with a simple drop shadow using caching."""
    # Use cached surfaces instead of rendering fresh every frame
    text_surf_shadow = get_cached_text_surf(text, font, shadow_color)
    text_surf = get_cached_text_surf(text, font, color)

    # Handle Alpha (Cannot be cached easily if alpha changes dynamically, but fast to set)
    if alpha < 255:
        # Note: setting alpha on a cached surface affects the cache, so we must copy if alpha is dynamic
        # For simple menus, this copy is still faster than font.render()
        text_surf_shadow = text_surf_shadow.copy()
        text_surf = text_surf.copy()
        text_surf_shadow.set_alpha(alpha)
        text_surf.set_alpha(alpha)

    shadow_rect = text_surf_shadow.get_rect()
    text_rect = text_surf.get_rect()

    if align == "center":
        text_rect.center = pos
    elif align == "topright":
        text_rect.topright = pos
    else:
        text_rect.topleft = pos

    shadow_rect.topleft = (text_rect.left + 2, text_rect.top + 2)

    surface.blit(text_surf_shadow, shadow_rect)
    surface.blit(text_surf, text_rect)

    if get_rect:
        return text_rect

def draw_panel(surface, rect, title="", title_font=None, title_color=None):
    """Draws a themed panel with gradient, bevel, and optional title."""
    theme = options.THEME_DATA.get(options.game_settings['active_theme'], options.THEME_DATA['Royal'])
    ui_colors = theme['ui']

    panel_surf = pygame.Surface(rect.size, pygame.SRCALPHA)

    # --- Step 1: Draw the Base Pattern (Gradient) - OPTIMIZED ---
    top_color = ui_colors['base_top']
    bottom_color = ui_colors['base_bottom']
    
    # Use optimized gradient generator from background.py
    grad_surf = background.get_gradient_surface(rect.width, rect.height, top_color, bottom_color)
    panel_surf.blit(grad_surf, (0, 0))

    # --- Step 2: Draw the "Pixel Art" Border & Bevel ---
    r = panel_surf.get_rect()
    border_points_light = [(r.left, r.bottom-1), (r.left, r.top), (r.right-1, r.top)]
    border_points_dark = [(r.right-1, r.top+1), (r.right-1, r.bottom-1), (r.left, r.bottom-1)]

    pygame.draw.lines(panel_surf, ui_colors['border_light'], False, border_points_light, 2)
    pygame.draw.lines(panel_surf, ui_colors['border_dark'], False, border_points_dark, 2)

    surface.blit(panel_surf, rect.topleft)

    # --- Step 3: Draw Title with Drop Shadow ---
    if title and title_font:
        title_color = title_color or ui_colors['gold']
        shadow_color = ui_colors.get('text_shadow', (20, 20, 30))
        title_surf_shadow = title_font.render(title, True, shadow_color)
        shadow_rect = title_surf_shadow.get_rect(center=(rect.centerx + 2, rect.y + 40 + 2))
        surface.blit(title_surf_shadow, shadow_rect)

        title_surf = title_font.render(title, True, title_color)
        title_rect = title_surf.get_rect(center=(rect.centerx, rect.y + 40))
        surface.blit(title_surf, title_rect)
        
def draw_fancy_panel(surface, rect, theme_colors):
    """Draws an enhanced panel with glow effects and dynamic gradients (optimized)."""
    ui_colors = theme_colors['ui']
    
    # Main panel with gradient (OPTIMIZED)
    panel_surf = pygame.Surface(rect.size, pygame.SRCALPHA)
    
    # Use optimized gradient generator from background.py
    top_grad_color = ui_colors['base_top']
    bottom_grad_color = ui_colors['base_bottom']
    
    # Ensure background is imported/available. (It should be via import background)
    try:
        grad_surf = background.get_gradient_surface(rect.width, rect.height, top_grad_color, bottom_grad_color)
        panel_surf.blit(grad_surf, (0, 0))
    except AttributeError:
        # Fallback if get_gradient_surface is somehow missing
        avg_color = lerp_color(top_grad_color, bottom_grad_color, 0.5)
        panel_surf.fill(avg_color)
    
    # Outer glow (simplified)
    glow_surf = pygame.Surface((rect.width + 20, rect.height + 20), pygame.SRCALPHA)
    glow_color = (*ui_colors['gold'][:3], 30)
    pygame.draw.rect(glow_surf, glow_color, glow_surf.get_rect(), border_radius=12)
    surface.blit(glow_surf, (rect.x - 10, rect.y - 10))
    
    # Main panel
    surface.blit(panel_surf, rect.topleft)
    
    # Beveled borders
    r = rect
    border_points_light = [(r.left, r.bottom-1), (r.left, r.top), (r.right-1, r.top)]
    border_points_dark = [(r.right-1, r.top+1), (r.right-1, r.bottom-1), (r.left, r.bottom-1)]
    
    pygame.draw.lines(surface, ui_colors['border_light'], False, border_points_light, 3)
    pygame.draw.lines(surface, ui_colors['border_dark'], False, border_points_dark, 3)
# --- Helper for pretty card drawing (Compatible with game.py style) ---
def draw_pretty_style_card(surface, rect, title, description, artwork, theme_colors, fonts, show_description=True):
    """
    Renders a visually appealing card with a structured layout.
    Auto-scales title text and preserves artwork aspect ratio.
    """
    card_surface = pygame.Surface(rect.size, pygame.SRCALPHA)
    card_rect = card_surface.get_rect()

    # 1. Card Background
    grad_surf = pygame.Surface(rect.size, pygame.SRCALPHA)
    top_color = theme_colors.get('base_top', (50, 45, 70))
    bottom_color = theme_colors.get('base_bottom', (30, 25, 45))

    for y in range(rect.height):
        progress = y / rect.height
        color = lerp_color(top_color, bottom_color, progress)
        pygame.draw.line(grad_surf, color, (0, y), (rect.width, y))

    mask_surf = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(mask_surf, (255, 255, 255, 255), mask_surf.get_rect(), border_radius=12)
    grad_surf.blit(mask_surf, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    card_surface.blit(grad_surf, (0, 0))

    # 2. Title Area
    header_height = rect.height * 0.15
    header_rect = pygame.Rect(0, 0, rect.width, header_height)
    title_font = fonts['title']
    
    # --- UPDATED TITLE SCALING LOGIC ---
    title_padding = 10
    max_title_width = rect.width - (title_padding * 2)
    
    # Render full size first
    title_surf = title_font.render(title, True, theme_colors['gold'])
    shadow_surf = title_font.render(title, True, theme_colors['text_shadow'])
    
    # Scale down if too wide
    if title_surf.get_width() > max_title_width:
        scale_factor = max_title_width / title_surf.get_width()
        new_size = (int(title_surf.get_width() * scale_factor), int(title_surf.get_height() * scale_factor))
        title_surf = pygame.transform.smoothscale(title_surf, new_size)
        shadow_surf = pygame.transform.smoothscale(shadow_surf, new_size)
        
    # Center the title
    title_dest_rect = title_surf.get_rect(center=header_rect.center)
    shadow_dest_rect = shadow_surf.get_rect(center=(header_rect.centerx + 2, header_rect.centery + 2))
    
    card_surface.blit(shadow_surf, shadow_dest_rect)
    card_surface.blit(title_surf, title_dest_rect)
    
    divider_y = header_rect.bottom
    divider_padding = 10
    pygame.draw.rect(card_surface, theme_colors.get('border_dark'), (divider_padding, divider_y - 1, rect.width - divider_padding * 2, 3))
    pygame.draw.rect(card_surface, theme_colors.get('gold'), (divider_padding + 1, divider_y, rect.width - (divider_padding + 1) * 2, 1))

    # 3. Artwork Area
    art_area_padding = 15
    art_area_top = divider_y + 10
    
    if show_description:
        art_area_bottom = rect.height * 0.60
    else:
        art_area_bottom = rect.height - 20 

    art_frame_rect = pygame.Rect(
        art_area_padding, 
        art_area_top, 
        rect.width - art_area_padding * 2,
        art_area_bottom - art_area_top
    )
    
    pygame.draw.rect(card_surface, theme_colors.get('border_dark'), art_frame_rect, 2, border_radius=6)
    pygame.draw.rect(card_surface, theme_colors.get('base_bottom'), art_frame_rect.inflate(-2,-2), 0, border_radius=6)
    
    # --- UPDATED IMAGE RATIO LOGIC ---
    if artwork:
        src_w, src_h = artwork.get_size()
        avail_w = art_frame_rect.width - 6
        avail_h = art_frame_rect.height - 6
        
        # Calculate scale to fit while preserving aspect ratio
        scale = min(avail_w / src_w, avail_h / src_h)
        new_size = (int(src_w * scale), int(src_h * scale))
        
        scaled_art = pygame.transform.smoothscale(artwork, new_size)
        art_rect = scaled_art.get_rect(center=art_frame_rect.center)
        card_surface.blit(scaled_art, art_rect)

    # 4. Description Area (Only if enabled)
    if show_description:
        desc_area_top = art_area_bottom + 10
        desc_rect = pygame.Rect(
            art_area_padding,
            desc_area_top,
            rect.width - art_area_padding * 2,
            rect.height - desc_area_top - 10
        )
        
        desc_font = fonts['desc']
        wrapped_lines = wrap_text(description, desc_font, desc_rect.width)
        
        line_height = desc_font.get_height() + 2
        total_text_height = len(wrapped_lines) * line_height
        
        # Center vertically in desc area
        start_y = desc_rect.centery - total_text_height / 2
        
        for i, line in enumerate(wrapped_lines):
            line_pos = (desc_rect.centerx, start_y + i * line_height)
            draw_text_with_shadow(
                card_surface, line, desc_font, theme_colors['text'], 
                line_pos, theme_colors['text_shadow'], align="center"
            )
        
    # 5. Final Border
    pygame.draw.rect(card_surface, theme_colors.get('border_dark', (10, 8, 15)), card_rect, 3, border_radius=12)
    surface.blit(card_surface, rect.topleft)

def ease_out_bounce(t):
    """Bounce easing function for animations."""
    if t < 1/2.75:
        return 7.5625 * t * t
    elif t < 2/2.75:
        t -= 1.5/2.75
        return 7.5625 * t * t + 0.75
    elif t < 2.5/2.75:
        t -= 2.25/2.75
        return 7.5625 * t * t + 0.9375
    else:
        t -= 2.625/2.75
        return 7.5625 * t * t + 0.984375

def get_button_cache_dir():
    """Get the cache directory"""
    if os.name == 'nt':
        appdata = os.environ.get('APPDATA', os.path.expanduser('~'))
        cache_dir = Path(appdata) / 'Fortiori' / 'cache' / 'buttons'
    else:
        cache_dir = Path.home() / '.fortiori' / 'cache' / 'buttons'
    cache_dir.mkdir(parents=True, exist_ok=True)
    return cache_dir

BUTTON_CACHE_DIR = get_button_cache_dir()

def get_button_cache_key(width, height, theme_name, state_color_key):
    """Generate a unique hash for a button style"""
    key_str = f"{width}x{height}_{theme_name}_{state_color_key}"
    return hashlib.md5(key_str.encode()).hexdigest()

def load_button_surface_from_disk(cache_key):
    """Try to load a button surface from pickle"""
    try:
        filepath = BUTTON_CACHE_DIR / f"{cache_key}.pkl"
        if not filepath.exists():
            return None
        with open(filepath, 'rb') as f:
            data = pickle.load(f)
            # Reconstruct surface from raw data
            surf = pygame.image.fromstring(data['pixels'], data['size'], data['format'])
            return surf.convert_alpha()
    except Exception:
        return None

def save_button_surface_to_disk(surface, cache_key):
    """Save a button surface to pickle"""
    try:
        filepath = BUTTON_CACHE_DIR / f"{cache_key}.pkl"
        data = {
            'size': surface.get_size(),
            'format': 'RGBA',
            'pixels': pygame.image.tostring(surface, 'RGBA')
        }
        with open(filepath, 'wb') as f:
            pickle.dump(data, f, protocol=pickle.HIGHEST_PROTOCOL)
    except Exception as e:
        print(f"Button cache save error: {e}")

class Button:
    def __init__(self, x, y, w, h, text, font=None, style='royal', auto_size=True):
        self.rect = pygame.Rect(x, y, w, h)
        # Store original center for magnetic/fluid movement
        self.base_center = pygame.Vector2(self.rect.center)
        self.font = font or get_current_font('font')
        
        # --- Fluidity & Spring Physics ---
        self.scale = 1.0
        self.target_scale = 1.0
        self.velocity = 0.0
        self.spring_constant = 0.15  # Stiffness of the "pop"
        self.damping = 0.75         # Friction to settle the animation
        self.magnetic_offset = pygame.Vector2(0, 0)
        
        self.is_hovered = False
        self.base_padding = (40, 20)
        self.hover_intensity = 0.0
        
        # Memory Cache
        self._cached_text_surface = None
        self._cached_shadow_surface = None
        self._cached_bg_surface = None
        self._last_draw_params = None  
        self._last_text = None
        self._last_text_color = None

        if auto_size:
            self.set_text(text)
        else:
            self.text = text

    def set_text(self, text):
        """Standardizes text setting for both parent and child classes."""
        self.text = text
        self.font = get_current_font('font')
        self._cached_text_surface = None
        self._cached_shadow_surface = None
        
        if self.font and self.text:
            scale_name = options.game_settings.get('text_scale', 'Small')
            scale = options.TEXT_SCALES.get(scale_name, 1.0)
            padding = (int(self.base_padding[0] * scale), int(self.base_padding[1] * scale))
            text_w, text_h = self.font.size(self.text)
            
            self.rect.width = text_w + padding[0]
            self.rect.height = text_h + padding[1]
            # Keep the button centered on its original anchor
            self.rect.center = self.base_center
            self._cached_bg_surface = None 

    def _get_bg_surface(self, width, height, base_color, border_color, theme_top_color):
        """Handles internal surface caching."""
        theme_name = options.game_settings.get('active_theme', 'Royal')
        color_key = f"{base_color}_{border_color}_{theme_top_color}"
        cache_key = get_button_cache_key(width, height, theme_name, color_key)
        
        if self._cached_bg_surface and self._last_draw_params == cache_key:
            return self._cached_bg_surface

        surf = pygame.Surface((width, height), pygame.SRCALPHA)
        
        try:
            grad_surf = background.get_gradient_surface(width, height, base_color, lerp_color(base_color, theme_top_color, 0.3))
            # Draw rounded rect shape as alpha mask first
            shape_surf = pygame.Surface((width, height), pygame.SRCALPHA)
            pygame.draw.rect(shape_surf, (255, 255, 255, 255), (0, 0, width, height), border_radius=8)
            # Blit gradient onto shape using MULT so gradient colors show but alpha from shape is kept
            shape_surf.blit(grad_surf, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
            surf.blit(shape_surf, (0, 0))
        except:
            pygame.draw.rect(surf, base_color, (0, 0, width, height), border_radius=8)
        
        pygame.draw.rect(surf, border_color, (0, 0, width, height), 2, border_radius=8)
        
        self._cached_bg_surface = surf
        self._last_draw_params = cache_key
        return surf

    def draw(self, surface, dt, disabled=False, active_tab=False):
        theme = options.THEME_DATA.get(options.game_settings['active_theme'], options.THEME_DATA['Royal'])
        ui_colors = theme['ui']

        # 1. Physics: Spring scaling
        force = (self.target_scale - self.scale) * self.spring_constant
        self.velocity += force
        self.velocity *= self.damping
        self.scale += self.velocity

        # 2. Physics: Magnetic attraction to mouse
        if self.is_hovered and not disabled:
            mouse_pos = pygame.Vector2(pygame.mouse.get_pos())
            # Subtly pull toward the cursor (0.1 strength)
            target_mag = (mouse_pos - self.base_center) * 0.1
            self.magnetic_offset += (target_mag - self.magnetic_offset) * 0.2
            self.target_scale = 1.12
        else:
            self.magnetic_offset *= 0.8 # Return to center
            self.target_scale = 1.0

        # 3. Dynamic visual updates
        draw_rect = pygame.Rect(0, 0, int(self.rect.width * self.scale), int(self.rect.height * self.scale))
        draw_rect.center = self.base_center + self.magnetic_offset
        
        # Subtle floating Y-wave
        draw_rect.y += int(math.sin(pygame.time.get_ticks() * 0.005) * 3)

        # Draw to screen
        base_color = ui_colors['base_bottom'] if not active_tab else ui_colors['purple']
        bg_surf = self._get_bg_surface(self.rect.width, self.rect.height, base_color, ui_colors['border_light'], ui_colors['base_top'])
        
        # Scaled blit
        scaled_bg = pygame.transform.smoothscale(bg_surf, draw_rect.size)
        surface.blit(scaled_bg, draw_rect.topleft)

        if self.text:
            if not self._cached_text_surface:
                self._cached_text_surface = self.font.render(self.text, True, ui_colors['text'])
            
            txt_surf = self._cached_text_surface
            if self.scale != 1.0:
                txt_surf = pygame.transform.smoothscale(txt_surf, (int(txt_surf.get_width() * self.scale), int(txt_surf.get_height() * self.scale)))
            
            t_rect = txt_surf.get_rect(center=draw_rect.center)
            surface.blit(txt_surf, t_rect)

    def handle_event(self, event, mouse_pos):
        self.is_hovered = self.rect.collidepoint(mouse_pos)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.is_hovered:
            sound_manager.play_sfx('ui_click')
            # Click "impact" - shrink slightly
            self.scale = 0.8 
            return True
        return False

      
class AnimatedButton(Button):
    def __init__(self, x, y, w, h, text, font=None, size_scale=1.0, auto_size=True):
        super().__init__(x, y, w, h, text, font, auto_size=auto_size)
        self.size_scale = size_scale
        self.scale_factor = 1.0
        self.target_scale = 1.0
        self.spawn_time = pygame.time.get_ticks()
        self.spawn_animation_duration = 500
        self._unscaled_base_surf = None
        self._last_base_params = None

    def draw(self, surface, dt, disabled=False, active_tab=False):
        theme = options.THEME_DATA.get(options.game_settings['active_theme'], options.THEME_DATA['Royal'])
        ui_colors = theme['ui']

        time_since_spawn = pygame.time.get_ticks() - self.spawn_time
        spawn_progress = min(1.0, time_since_spawn / self.spawn_animation_duration)
        spawn_scale = ease_out_bounce(spawn_progress)

        target_hover = 1.0 if (self.is_hovered and not disabled) else 0.0
        hover_speed = 0.15
        self.hover_intensity += (target_hover - self.hover_intensity) * hover_speed

        self.target_scale = 1.05 if self.is_hovered and not disabled else 1.0
        self.scale_factor += (self.target_scale - self.scale_factor) * 0.15

        final_scale = spawn_scale * self.scale_factor * self.size_scale
        
        base_color = ui_colors['base_bottom']
        border_color = ui_colors['border_light']
        text_color = ui_colors['text']

        if active_tab:
            base_color = ui_colors['purple']
        elif self.is_hovered and not disabled:
            base_color = lerp_color(ui_colors['base_bottom'], ui_colors['purple'], 0.3)
            border_color = ui_colors['gold']

        current_base_params = f"{base_color}_{border_color}_{self.rect.width}_{self.rect.height}"
        
        if self._unscaled_base_surf is None or self._last_base_params != current_base_params:
            self._unscaled_base_surf = self._get_bg_surface(
                self.rect.width, 
                self.rect.height, 
                base_color, 
                border_color, 
                ui_colors['base_top']
            )
            self._last_base_params = current_base_params

        scaled_w = int(self.rect.width * final_scale)
        scaled_h = int(self.rect.height * final_scale)
        
        if scaled_w > 0 and scaled_h > 0:
            try:
                scaled_surf = pygame.transform.smoothscale(self._unscaled_base_surf, (scaled_w, scaled_h))
            except ValueError:
                scaled_surf = self._unscaled_base_surf
        else:
            return 

        draw_rect = scaled_surf.get_rect(center=self.rect.center)
        y_offset = math.sin(pygame.time.get_ticks() * 0.003) * 3 * self.hover_intensity
        draw_rect.y += int(y_offset)

        shadow_offset = int(4 * final_scale)
        shadow_rect = draw_rect.copy()
        shadow_rect.y += shadow_offset
        shadow_color = (*ui_colors.get('text_shadow', (0,0,0))[:3], int(100 * spawn_progress))
        s = pygame.Surface((shadow_rect.width, shadow_rect.height), pygame.SRCALPHA)
        pygame.draw.rect(s, shadow_color, s.get_rect(), border_radius=8)
        surface.blit(s, shadow_rect)

        if self.hover_intensity > 0.01:
            glow_surface = pygame.Surface((draw_rect.width + 20, draw_rect.height + 20), pygame.SRCALPHA)
            glow_color = (*ui_colors['gold'][:3], int(30 * self.hover_intensity))
            pygame.draw.rect(glow_surface, glow_color, glow_surface.get_rect(), border_radius=12)
            surface.blit(glow_surface, (draw_rect.x - 10, draw_rect.y - 10))

        surface.blit(scaled_surf, draw_rect.topleft)

        if self.text:
            text_alpha = int(255 * spawn_progress)
            # FIX: Check if text_color has changed here too
            if (self._cached_text_surface is None or 
                self._last_text != self.text or 
                self._last_text_color != text_color):
                
                current_font = get_current_font('font')
                self._cached_text_surface = current_font.render(self.text, True, text_color)
                self._cached_shadow_surface = current_font.render(self.text, True, ui_colors['text_shadow'])
                self._last_text = self.text
                self._last_text_color = text_color

            txt_surf = self._cached_text_surface.copy()
            shd_surf = self._cached_shadow_surface.copy()
            txt_surf.set_alpha(text_alpha)
            shd_surf.set_alpha(text_alpha)

            text_rect = txt_surf.get_rect(center=draw_rect.center)
            shadow_rect = text_rect.copy()
            shadow_rect.topleft = (text_rect.left + 2, text_rect.top + 2)

            surface.blit(shd_surf, shadow_rect)
            surface.blit(txt_surf, text_rect)
            
class Slider:
    def __init__(self, x, y, w, h, min_val, max_val, current_val, font, label_override=None, is_int=False):
        self.rect = pygame.Rect(x, y, w, h)
        self.min_val, self.max_val, self.current_val = min_val, max_val, current_val
        self.visual_val = current_val # Used for smooth smoothing
        self.font = font
        self.knob_radius = 10 # Sleeker, smaller knob
        self.is_dragging = False
        self.is_hovered = False
        self.label_override = label_override 
        self.is_int = is_int
        self.pulse_time = 0

    def draw(self, surface):
        mouse_pos = pygame.mouse.get_pos()
        # Handle scaling if using virtual resolution
        # scaled_mouse = (mouse_pos[0] * (config.VIRTUAL_WIDTH / surface.get_width()), ...)
        self.is_hovered = self.rect.inflate(0, 20).collidepoint(mouse_pos)

        # Smoothly move visual value toward actual value
        self.visual_val += (self.current_val - self.visual_val) * 0.2
        
        val_range = self.max_val - self.min_val
        ratio = (self.visual_val - self.min_val) / val_range if val_range != 0 else 0
        knob_x = self.rect.x + ratio * self.rect.width

        theme = options.THEME_DATA.get(options.game_settings['active_theme'], options.THEME_DATA['Royal'])
        ui_colors = theme['ui']
        accent_color = ui_colors.get('gold', (255, 215, 0))

        # 1. Draw Track (Background)
        track_rect = pygame.Rect(self.rect.x, self.rect.centery - 2, self.rect.width, 4)
        pygame.draw.rect(surface, ui_colors['border_dark'], track_rect, border_radius=2)

        # 2. Draw Filled Part (Progress)
        fill_rect = pygame.Rect(self.rect.x, self.rect.centery - 2, knob_x - self.rect.x, 4)
        pygame.draw.rect(surface, accent_color, fill_rect, border_radius=2)

        # 3. Draw Knob with Glow
        knob_pos = (int(knob_x), self.rect.centery)
        
        # Knob Pulse/Hover Effect
        if self.is_dragging or self.is_hovered:
            glow_radius = self.knob_radius + 6 + math.sin(pygame.time.get_ticks() * 0.01) * 2
            glow_surf = pygame.Surface((glow_radius*2, glow_radius*2), pygame.SRCALPHA)
            pygame.draw.circle(glow_surf, (*accent_color, 60), (glow_radius, glow_radius), glow_radius)
            surface.blit(glow_surf, (knob_pos[0] - glow_radius, knob_pos[1] - glow_radius))

        # Core Knob
        pygame.draw.circle(surface, ui_colors['text'], knob_pos, self.knob_radius)
        pygame.draw.circle(surface, ui_colors['border_light'], knob_pos, self.knob_radius, 2)

        # 4. Value Box (Sleeker Floating Label)
        if self.label_override == 'scroll_speed':
            value_text = f"{self.current_val:.2f}x"
        else:
            value_text = str(int(round(self.current_val)))

        current_font = get_current_font('tiny')
        text_surf = current_font.render(value_text, True, ui_colors['text'])
        text_rect = text_surf.get_rect(center=(self.rect.right + 40, self.rect.centery))
        surface.blit(text_surf, text_rect)

    def handle_event(self, event, mouse_pos):

        if event.type == pygame.MOUSEWHEEL:
            if self.rect.inflate(20, 20).collidepoint(mouse_pos):
             step = (self.max_val - self.min_val) * 0.05
             self.current_val = max(self.min_val, min(self.max_val, self.current_val + event.y * step))
             if self.is_int:
                self.current_val = round(self.current_val)
             return (self.current_val, True)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.inflate(20, 20).collidepoint(mouse_pos):
                self.is_dragging = True
                sound_manager.play_sfx('ui_click')
                
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self.is_dragging:
                self.is_dragging = False
                return (self.current_val, True)
            self.is_dragging = False
            
        if self.is_dragging:
            # Direct value update
            relative_x = max(0, min(mouse_pos[0] - self.rect.x, self.rect.width))
            ratio = relative_x / self.rect.width
            self.current_val = self.min_val + ratio * (self.max_val - self.min_val)
            if self.is_int:
                self.current_val = round(self.current_val)
            return (self.current_val, False)
            
        return None
    
def format_large_number(num):
    if abs(num) < 1_000_000_000:
        return f"{num:,}"
    else:
        return f"{num:.2e}"

# Global variables
wallpaper_dlc_owned = False
dlc_check_has_been_performed = False 
settings_active_tab = 'video'
temp_video_settings = {'resolution_index': 0, 'fullscreen': False} 
previous_menu_state = 'landing'
save_exists = False
landing_buttons, mode_selection_buttons, settings_ui = [], [], {}
stats_button, wallpaper_button, credits_back_btn, stats_back_btn, compendium_button = None, None, None, None, None
date_button = None
play_style_buttons = {}
selected_play_style_index = 0
play_style_previews = {}
selected_game_mode = 'normal'
start_game_button = None
mini_background_cache = {}
CACHE_PREVIEW_SIZE = (480, 270)
lock_message_info = {'text': '', 'timer': 0}
newly_unlocked_themes_cache = []
theme_popup_ui = {}
theme_popup_active = False

# Compendium State
compendium_ui = {}
compendium_page = 0
compendium_mode = 'buffs' # or 'debuffs'
compendium_popup_item = None # Holds the data of the clicked card for the expanded view

konami_code = [pygame.K_UP, pygame.K_UP, pygame.K_DOWN, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT, pygame.K_LEFT, pygame.K_RIGHT, pygame.K_b, pygame.K_a]
key_sequence = []
konami_code_activated = False
unlock_themes_button = None
stats_page_message_info = {'text': '', 'timer': 0}

UNLOCK_HINTS = {
    'Royal': "Unlocked by default.",
    'Ancient': "Unlock by keeping playing the game.",
    'Jungle': "Unlock by defeating 2 different bosses.",
    'Frosty Heights': "Unlock by reaching a high score of 8,848.",
    'Synth': "Unlock by reaching a high score of 384,400.",
    'The Matrix': "Unlock by keeping playing the game.",
    'The Stage': "Unlock with 2 boss defeats & 11 buffs used.",
    'Flower Bed': "Unlock by keeping playing the game.",
    'Mix': "Unlock by winning your first game."
}

operation_ui = {}

def init_ui():
    global landing_buttons, mode_selection_buttons, save_exists, credits_back_btn, stats_back_btn
    global stats_button, wallpaper_button, settings_ui, temp_video_settings, start_game_button
    global selected_game_mode, play_style_buttons, theme_popup_ui, unlock_themes_button
    global operation_ui, compendium_button, compendium_ui, compendium_popup_item
    global challenges_ui, challenge_buttons_list, selected_challenge_id
    global date_button, buy_premium_button
    scale_name = options.game_settings.get('text_scale', 'Small')
    scale = options.TEXT_SCALES.get(scale_name, 1.0)
    
    challenge_buttons_list = []
    start_y = int(150 * scale)
    btn_height = int(50 * scale)
    btn_width = int(280 * scale)
    
    # CHANGE: Increased spacing from 15 to 30 for better separation
    spacing = int(30 * scale)
    
    # Generate a button for each challenge defined in options.py
    # We use a try/except block in case options.CHALLENGES_DATA isn't fully loaded yet
    try:
        if hasattr(options, 'CHALLENGES_DATA'):
            for index, (c_id, data) in enumerate(options.CHALLENGES_DATA.items()):
                btn = AnimatedButton(
                    int(50 * scale), 
                    start_y + index * (btn_height + spacing), 
                    btn_width, 
                    btn_height, 
                    data['name'], 
                    get_current_font('font')
                )
                btn.challenge_id = c_id  # Attach ID to the button object
                challenge_buttons_list.append(btn)
    except Exception as e:
        print(f"Error loading challenge buttons: {e}")

    # Select the first one by default
    if not selected_challenge_id and challenge_buttons_list:
        selected_challenge_id = challenge_buttons_list[0].challenge_id

    challenges_ui = {
        'back': AnimatedButton(int(50 * scale), config.VIRTUAL_HEIGHT - int(100 * scale), int(200 * scale), int(50 * scale), "Back", get_current_font('font')),
        'start': AnimatedButton(config.VIRTUAL_WIDTH // 2 - int(125 * scale), config.VIRTUAL_HEIGHT - int(90 * scale), int(250 * scale), int(60 * scale), _t('ui.start_challenge'), get_current_font('large'), size_scale=1.1)
    }
    # Ensure settings_ui is a dict and always contains 'controller_tab'
    if not isinstance(settings_ui, dict):
        settings_ui = {}
    settings_ui['controller_tab'] = AnimatedButton(0, 0, 150, 50, "Controller", font=get_current_font('small'), size_scale=0.9)

    compendium_popup_item = None

    save_exists = os.path.exists('savegame.json')
    if save_exists:
        try:
            with open('savegame.json', 'r') as f:
                saved_data = json.load(f)
                saved_style = saved_data.get('play_style', 'Royal')
                style_theme = options.PLAY_STYLE_DATA.get(saved_style, {}).get('theme', 'Royal')
                options.game_settings['active_theme'] = style_theme
                selected_game_mode = saved_data.get('mode', 'normal')
        except (json.JSONDecodeError, IOError):
            pass
    
    scale_name = options.game_settings.get('text_scale', 'Small')
    scale = options.TEXT_SCALES.get(scale_name, 1.0)
    center_x = config.VIRTUAL_WIDTH / 2
    spacing = int(20 * scale)

    # --- UPDATED BUTTON LOGIC STARTS HERE ---
    
    # Common Buttons
    challenges_button = AnimatedButton(0, 0, 0, 0, _t('ui.challenges'), get_current_font('font'))
    options_button = AnimatedButton(0, 0, 0, 0, _t('ui.options'), get_current_font('font'))
    credits_button = AnimatedButton(0, 0, 0, 0, _t('ui.credits'), get_current_font('font'))
    exit_button = AnimatedButton(0, 0, 0, 0, _t('ui.exit'), get_current_font('font'))
    
    # Buy Premium Button
    buy_premium_button = AnimatedButton(
        config.VIRTUAL_WIDTH / 2 - int(250 * scale), 
        config.VIRTUAL_HEIGHT - int(140 * scale), 
        int(500 * scale), 
        int(60 * scale), 
        "Buy Fortiori Premium - $5.99" if not mobile_api.mobile_billing.is_premium else "✓ Premium Active", 
        get_current_font('font')
    )
    buy_premium_button.rect.centerx = config.VIRTUAL_WIDTH / 2

    if not save_exists:
        # Scenario A: No Save (Play | Challenges)
        play_button = AnimatedButton(0, 0, 0, 0, _t('ui.play'), get_current_font('large'), size_scale=1.2)
        
        # Group top buttons to center them
        top_buttons = [play_button, challenges_button]
        total_top_w = sum(b.rect.width for b in top_buttons) + (len(top_buttons) - 1) * spacing
        start_top_x = center_x - total_top_w / 2
        
        y_pos_top = config.VIRTUAL_HEIGHT / 2 - int(50 * scale)
        current_x = start_top_x
        
        # Position Top Row
        for btn in top_buttons:
            btn.rect.topleft = (current_x, y_pos_top)
            # Center vertically relative to the largest button (Play)
            btn.rect.centery = play_button.rect.centery 
            current_x += btn.rect.width + spacing

        # Position Bottom Row
        bottom_buttons = [options_button, credits_button, exit_button]
        total_bottom_w = sum(b.rect.width for b in bottom_buttons) + (len(bottom_buttons) - 1) * spacing
        start_bottom_x = center_x - total_bottom_w / 2
        
        button_y = play_button.rect.bottom + int(40 * scale)
        current_x = start_bottom_x
        for btn in bottom_buttons:
            btn.rect.topleft = (current_x, button_y)
            current_x += btn.rect.width + spacing

        landing_buttons = [play_button, challenges_button, options_button, credits_button, exit_button]

    else:
        # Scenario B: Save Exists (Continue | New Game | Challenges)
        continue_button = AnimatedButton(0, 0, 0, 0, _t('ui.continue'), get_current_font('large'), size_scale=1.1)
        new_game_button = AnimatedButton(0, 0, 0, 0, _t('ui.new_game'), get_current_font('font'))

        # Group top buttons
        top_buttons = [continue_button, new_game_button, challenges_button]
        total_top_w = sum(b.rect.width for b in top_buttons) + (len(top_buttons) - 1) * spacing
        start_top_x = center_x - total_top_w / 2
        y_pos_top = config.VIRTUAL_HEIGHT / 2 - int(70 * scale)
        
        current_x = start_top_x
        for btn in top_buttons:
            btn.rect.topleft = (current_x, y_pos_top)
            btn.rect.centery = continue_button.rect.centery
            current_x += btn.rect.width + spacing

        # Position Bottom Row
        bottom_buttons = [options_button, credits_button, exit_button]
        total_bottom_w = sum(b.rect.width for b in bottom_buttons) + (len(bottom_buttons) - 1) * spacing
        start_bottom_x = center_x - total_bottom_w / 2
        
        y_pos_bottom = continue_button.rect.bottom + int(30 * scale)
        current_x = start_bottom_x
        for btn in bottom_buttons:
            btn.rect.topleft = (current_x, y_pos_bottom)
            current_x += btn.rect.width + spacing

        landing_buttons = [continue_button, new_game_button, challenges_button, options_button, credits_button, exit_button]

    stats_button = AnimatedButton(20, config.VIRTUAL_HEIGHT - 80, 150, 60, _t('ui.stats'), get_current_font('font'), size_scale=0.9)
    compendium_button = AnimatedButton(config.VIRTUAL_WIDTH - 220, config.VIRTUAL_HEIGHT - 80, 200, 60, _t('ui.index'), get_current_font('font'), size_scale=0.9)
    
    wallpaper_button = AnimatedButton(config.VIRTUAL_WIDTH - 220, 20, 200, 60, _t('ui.wallpaper'), get_current_font('font'), size_scale=0.9)
    date_button = AnimatedButton(20, 20, 150, 60, _t('ui.date'), get_current_font('font'), size_scale=0.9)
    if not save_exists:
        landing_buttons.insert(1, date_button) # Insert after Play
    else:
        landing_buttons.insert(2, date_button) # Insert after New Game
    
    credits_back_btn = AnimatedButton(config.VIRTUAL_WIDTH/2 - 150, config.VIRTUAL_HEIGHT - 120, 300, 60, _t('ui.back'), get_current_font('font'))
    stats_back_btn = AnimatedButton(config.VIRTUAL_WIDTH/2 - 150, config.VIRTUAL_HEIGHT - 120, 300, 60, _t('ui.back'), get_current_font('font'))
    
    unlock_themes_button = AnimatedButton(config.VIRTUAL_WIDTH / 2, config.VIRTUAL_HEIGHT - 200, 400, 60, _t('ui.unlock_all_themes'), get_current_font('font'))
    unlock_themes_button.rect.centerx = config.VIRTUAL_WIDTH / 2

    # Compendium UI
    compendium_ui = {
        'back_btn': AnimatedButton(config.VIRTUAL_WIDTH/2 - 150, config.VIRTUAL_HEIGHT - 90, 300, 60, _t('ui.back'), get_current_font('font')),
        'next_btn': AnimatedButton(config.VIRTUAL_WIDTH - 150, config.VIRTUAL_HEIGHT / 2, 100, 60, ">", get_current_font('large')),
        'prev_btn': AnimatedButton(50, config.VIRTUAL_HEIGHT / 2, 100, 60, "<", get_current_font('large')),

        'toggle_btn': AnimatedButton(config.VIRTUAL_WIDTH/2 - 125, config.VIRTUAL_HEIGHT - 160, 250, 50, _t('ui.show_buffs'), get_current_font('small'))
    }
    compendium_ui['toggle_btn'].rect.centerx = config.VIRTUAL_WIDTH / 2

    button_width = int(220 * scale)
    button_height = int(50 * scale)
    left_x = int(220 * scale)
    mode_start_y = int(200 * scale)
    mode_spacing = int(70 * scale)
    
    normal_mode_btn = AnimatedButton(left_x, mode_start_y, button_width, button_height, _t('ui.normal'), get_current_font('font'))
    bossless_mode_btn = AnimatedButton(left_x, mode_start_y + mode_spacing, button_width, button_height, _t('ui.bossless_run'), get_current_font('font'))
    chill_mode_btn = AnimatedButton(left_x, mode_start_y + mode_spacing * 2, button_width, button_height, _t('ui.chill_mode'), get_current_font('font'))
    
    start_game_button = AnimatedButton(config.VIRTUAL_WIDTH/2 - int(175 * scale), 
                                       config.VIRTUAL_HEIGHT - int(200 * scale), 
                                       int(350 * scale), int(70 * scale), 
                                       _t('ui.start_new_game'), get_current_font('large'), size_scale=1.15)
    
    mode_back_btn = AnimatedButton(config.VIRTUAL_WIDTH/2 - int(100 * scale), 
                                    config.VIRTUAL_HEIGHT - int(80 * scale), 
                                    int(200 * scale), int(40 * scale), 
                                    _t('ui.back'), get_current_font('small'), size_scale=0.85)
    
    mode_selection_buttons = [normal_mode_btn, bossless_mode_btn, chill_mode_btn, mode_back_btn]

    arrow_size = int(40 * scale)
    prev_style_btn = AnimatedButton(0, 0, arrow_size, arrow_size, "<", get_current_font('font'), size_scale=1.1, auto_size=False)
    next_style_btn = AnimatedButton(0, 0, arrow_size, arrow_size, ">", get_current_font('font'), size_scale=1.1, auto_size=False)
    play_style_buttons = {'prev': prev_style_btn, 'next': next_style_btn}

    theme_popup_ui = {
        'ok_button': AnimatedButton(
            config.VIRTUAL_WIDTH / 2 - 125,
            config.VIRTUAL_HEIGHT - 150,
            250, 60, "Awesome!", get_current_font('font')
        )
    }
    
    op_btn_size = int(70 * scale)
    large_font_obj = get_current_font('large')
    large_font_size = large_font_obj.get_height()
    
    font_name = 'readable' if options.game_settings.get('readability_mode', False) else 'pixel'
    
    font_size_x = large_font_size - 5
    op_btn_font_x = assets.get_font(font_name, font_size_x)
    op_btn_font_add = assets.get_font(font_name, large_font_size)

    op_btn_x = AnimatedButton(0, 0, op_btn_size, op_btn_size, "X", op_btn_font_x, auto_size=False)
    op_btn_add = AnimatedButton(0, 0, op_btn_size, op_btn_size, "+", op_btn_font_add, auto_size=False)
    
    operation_ui = {'multiply': op_btn_x, 'add': op_btn_add}
    presents_mode_btn = None
    
    temp_video_settings = {'resolution_index': 0, 'fullscreen': options.game_settings['fullscreen']}
    
    
    settings_ui = {
        'audio_tab': AnimatedButton(0, 0, 150, 50, _t('ui.audio'), font=get_current_font('small'), size_scale=0.9),
        'graphics_tab': AnimatedButton(0, 0, 150, 50, _t('ui.graphics'), font=get_current_font('small'), size_scale=0.9),
        'interface_tab': AnimatedButton(0, 0, 150, 50, _t('ui.interface'), font=get_current_font('small'), size_scale=0.9),
        'controller_tab': AnimatedButton(0, 0, 150, 50, _t('ui.controller'), font=get_current_font('small'), size_scale=0.9),
        'menu_music_slider': Slider(0, 0, 250, 20, 0, 100, options.game_settings.get('music_volume', 1.0) * 100, get_current_font('small'), is_int=True),
        'sfx_slider': Slider(0, 0, 250, 20, 0, 100, options.game_settings['sfx_volume'] * 100, get_current_font('small'), is_int=True),
        'music_toggle': AnimatedButton(0, 0, 300, 50, "", get_current_font('font')),
        'gamma_slider': Slider(0, 0, 300, 20, 0, 100, options.game_settings['gamma'] * 100, get_current_font('small'), is_int=True),
        'crt_slider': Slider(0, 0, 300, 20, 0, 100, options.game_settings['crt_lines_intensity'] * 100, get_current_font('small'), is_int=True),
        'scroll_speed_slider': Slider(0, 0, 300, 20, 0.25, 1.50, options.game_settings['background_scroll_speed'], get_current_font('small'), label_override='scroll_speed'),
        'background_toggle': AnimatedButton(0, 0, 300, 50, "", get_current_font('font')),
        'silhouette_toggle': AnimatedButton(0, 0, 300, 50, "", get_current_font('font')),
        'silhouette_mode_toggle': AnimatedButton(0, 0, 300, 50, "", get_current_font('font')),
        'text_scale_toggle': AnimatedButton(0, 0, 300, 50, "", get_current_font('font')),
        'readability_toggle': AnimatedButton(0, 0, 300, 50, "", get_current_font('font')),
        'language_toggle': AnimatedButton(0, 0, 350, 50, "", get_current_font('font')),
        'back': AnimatedButton(0, 0, 300, 60, _t('ui.back'), get_current_font('font')),
    }
    
    try:
        res_index = options.RESOLUTIONS.index(options.game_settings['resolution'])
    except ValueError:
        res_index = 0
    temp_video_settings['resolution_index'] = res_index


def create_mini_background_preview(style_name):
    """Creates a mini preview at a STANDARD CACHE SIZE."""
    if style_name in mini_background_cache:
        return mini_background_cache[style_name]

    INTERNAL_RENDER_SIZE = CACHE_PREVIEW_SIZE

    corrected_style_name = 'Frosty Heights' if style_name == 'Frosty' else style_name
    
    style_theme_name = None
    if style_name != 'Mix':
        for key, data in options.PLAY_STYLE_DATA.items():
            if key == style_name:
                style_theme_name = data.get('theme', key)
                break
    
    if style_theme_name is None:
        style_theme_name = 'Royal'

    mini_bg = background.SkyBackground(INTERNAL_RENDER_SIZE[0], INTERNAL_RENDER_SIZE[1], is_chill_mode=(style_name == 'chill'))

    original_theme = options.game_settings.get('active_theme', 'Royal')
    
    options.game_settings['active_theme'] = style_theme_name
    mini_bg.change_theme()

    if style_name == 'Chill':
        mini_bg.set_state({
            'current_weather': 'clear', 'target_weather': 'clear',
            'transition_progress': 1.0, 'night_intensity': 1.0,
            'boss_transition_progress': 0.0
        })
    else:
        mini_bg.set_state({
            'current_weather': 'rainy', 'target_weather': 'rainy',
            'transition_progress': 1.0, 'night_intensity': 0.2,
            'boss_transition_progress': 0.0
        })

    render_surface = pygame.Surface(INTERNAL_RENDER_SIZE)
    mini_bg.draw(render_surface, score=50000)

    final_cache_surface = render_surface

    options.game_settings['active_theme'] = original_theme

    mini_background_cache[style_name] = final_cache_surface.convert()
    return final_cache_surface


def draw_landing_page(surface, background, title_anim, dt):
    global wallpaper_dlc_owned, dlc_check_has_been_performed

    if not dlc_check_has_been_performed:
        if player_stats.has_wallpaper_dlc_unlocked:
            print("🧩 Wallpaper DLC is permanently unlocked (from stats file).")
            wallpaper_dlc_owned = True
        elif steam.is_steam_running and steam.stats_ready:
            print("Checking Steam for Wallpaper DLC ownership...")
            is_owned_on_steam = steam.is_dlc_installed(steam.WALLPAPER_DLC_APP_ID)
            print(f"🧩 Steam check result. Owned: {is_owned_on_steam}")
            if is_owned_on_steam:
                wallpaper_dlc_owned = True
                player_stats.set_wallpaper_dlc_unlocked()
            else:
                wallpaper_dlc_owned = False
        else:
            print("🧩 Wallpaper DLC not in stats, and Steam is not available.")
            wallpaper_dlc_owned = False
        
        dlc_check_has_been_performed = True

    theme = options.THEME_DATA.get(options.game_settings['active_theme'], options.THEME_DATA['Royal'])
    ui_colors = theme['ui']
    if background:
        background.draw(surface, score=0)
    if title_anim and title_anim.is_active:
        title_anim.draw(surface)
    else:
        current_font = get_current_font('extra_large')
        draw_text_with_shadow(surface, _t('game.fortiori'), current_font, ui_colors['text'], (config.VIRTUAL_WIDTH / 2, 130), ui_colors['text_shadow'], align="center")
    for btn in landing_buttons:
        btn.draw(surface, dt)
    stats_button.draw(surface, dt)
    compendium_button.draw(surface, dt) # Draw compendium button
    date_button.draw(surface, dt)
    
    if not mobile_api.mobile_billing.is_premium:
        buy_premium_button.set_text("Buy Fortiori Premium - $5.99")
        buy_premium_button.draw(surface, dt)
    
    if wallpaper_dlc_owned:
        wallpaper_button.draw(surface, dt)
        
def draw_stats_page(surface, background, dt):
    theme = options.THEME_DATA.get(options.game_settings['active_theme'], options.THEME_DATA['Royal'])
    ui_colors = theme['ui']
    if background: background.draw(surface, score=0)
    
    current_font_large = get_current_font('large')
    current_font = get_current_font('font')
    
    draw_text_with_shadow(surface, _t('stats.title'), current_font_large, ui_colors['text'], (config.VIRTUAL_WIDTH / 2, 120), ui_colors['text_shadow'], align="center")
    y_offset, line_spacing = 220, 60
    player_stats.load_stats()
    draw_text_with_shadow(surface, f"Highest Score: {player_stats.high_score_prefix}{format_large_number(player_stats.high_score)}", current_font, ui_colors['gold'], (config.VIRTUAL_WIDTH / 2, y_offset), ui_colors['text_shadow'], align="center")
    draw_text_with_shadow(surface, _t('ui.total_games_played', count=player_stats.games_played), current_font, ui_colors['text'], (config.VIRTUAL_WIDTH / 2, y_offset + line_spacing), ui_colors['text_shadow'], align="center")
    draw_text_with_shadow(surface, _t('ui.total_games_won', count=player_stats.games_won), current_font, ui_colors['text'], (config.VIRTUAL_WIDTH / 2, y_offset + (line_spacing * 2)), ui_colors['text_shadow'], align="center")
    draw_text_with_shadow(surface, f"Bosses Defeated: {player_stats.get_bosses_defeated_once_display()}", current_font, ui_colors['text'], (config.VIRTUAL_WIDTH / 2, y_offset + (line_spacing * 3)), ui_colors['text_shadow'], align="center")
    draw_text_with_shadow(surface, _t("ui.buffs_unlocked", default=f"Buffs Unlocked: {player_stats.get_buffs_used_display()}", count=player_stats.get_buffs_used_display()), current_font, ui_colors['text'], (config.VIRTUAL_WIDTH / 2, y_offset + (line_spacing * 4)), ui_colors['text_shadow'], align="center")
    completed_count = len(player_stats.completed_challenges)
    total_challenges = 5 # Or len(options.CHALLENGES_DATA) if imported
    draw_text_with_shadow(surface, f"Challenges Completed: {completed_count}/{total_challenges}", current_font, ui_colors['text'], (config.VIRTUAL_WIDTH / 2, y_offset + (line_spacing * 5)), ui_colors['text_shadow'], align="center")
    if konami_code_activated:
        unlock_themes_button.draw(surface, dt)

    if stats_page_message_info['timer'] > 0:
        stats_page_message_info['timer'] -= dt * 1000
        alpha = min(255, int(stats_page_message_info['timer'] / 3000 * 255 * 2))
        if alpha > 0:
            color = (100, 255, 100) if "unlocked" in stats_page_message_info['text'] else (255, 100, 100)
            draw_text_with_shadow(surface, stats_page_message_info['text'], current_font, color,
                (config.VIRTUAL_WIDTH / 2, unlock_themes_button.rect.top - 40),
                (0, 0, 0), align="center", alpha=alpha)

    stats_back_btn.draw(surface, dt)

def draw_credits_page(surface, background, dt):
    theme = options.THEME_DATA.get(options.game_settings['active_theme'], options.THEME_DATA['Royal'])
    ui_colors = theme['ui']
    if background: background.draw(surface, score=0)
    
    current_font_large = get_current_font('large')
    current_font = get_current_font('font')
    
    draw_text_with_shadow(surface, _t('credits.title'), current_font_large, ui_colors['text'], (config.VIRTUAL_WIDTH / 2, 120), ui_colors['text_shadow'], align="center")
    y_offset, line_height, section_spacing = 220, 40, 30
    credit_lines = [
        ("Game Designer and stuff:", ui_colors['text']), ("@cold_substantial", ui_colors['gold']),
        ("Game Tester:", ui_colors['text']), ("@baibhav_sahoo_ and Venkyy", ui_colors['gold']),
        ("Font Used:", ui_colors['text']), ("Alagard by Hewett Tsoi", ui_colors['gold']),
        ("Assets used in 3D cover:", ui_colors['text']), ("Pi", ui_colors['gold']),
        ("Soundtrack by:", ui_colors['text']), ("Venkyy", ui_colors['gold']),
    ]
    for i, (text, color) in enumerate(credit_lines):
        y_pos = y_offset + (i * line_height) + (i // 2 * section_spacing)
        draw_text_with_shadow(surface, text, current_font, color, (config.VIRTUAL_WIDTH / 2, y_pos), ui_colors['text_shadow'], align="center")
    credits_back_btn.draw(surface, dt)

def get_compendium_items(mode):
    """Returns a list of (id, data) tuples for the current mode, filtering out boss effects."""
    items = []
    
    if mode == 'buffs' and bf:
        source = bf.BUFF_DATA
    elif mode == 'debuffs' and db:
        source = db.DEBUFF_DATA
    else:
        return []

    for item_id, data in source.items():
        # Filter out boss rewards/penalties/win/loss effects
        if item_id.endswith(('_win', '_loss', '_penalty', '_reward')):
            continue
        items.append((item_id, data))
    
    # Sort alphabetically by ID (or name if preferred)
    items.sort(key=lambda x: x[0])
    return items

def draw_compendium_page(surface, background, dt):
    global compendium_page, compendium_mode, compendium_popup_item
    
    theme = options.THEME_DATA.get(options.game_settings['active_theme'], options.THEME_DATA['Royal'])
    ui_colors = theme['ui']
    if background: background.draw(surface, score=0)
    
    overlay = pygame.Surface((config.VIRTUAL_WIDTH, config.VIRTUAL_HEIGHT), pygame.SRCALPHA)
    overlay.fill(ui_colors.get('dark_bg', (20, 22, 30, 220)))
    surface.blit(overlay, (0, 0))

    items = get_compendium_items(compendium_mode)
    items_per_page = 10 # 5x2 grid
    total_pages = (len(items) + items_per_page - 1) // items_per_page
    
    # Ensure page is valid
    if compendium_page >= total_pages: compendium_page = max(0, total_pages - 1)
    
    start_index = compendium_page * items_per_page
    end_index = min(start_index + items_per_page, len(items))
    current_items = items[start_index:end_index]

    # Draw Header
    title = _t("ui.compendium_buffs", default="Compendium: Buffs") if compendium_mode == 'buffs' else _t("ui.compendium_debuffs", default="Compendium: Debuffs")
    draw_text_with_shadow(surface, title, get_current_font('large'), ui_colors['gold'], 
                          (config.VIRTUAL_WIDTH / 2, 60), ui_colors['text_shadow'], align="center")
    
    draw_text_with_shadow(surface, f"Page {compendium_page + 1}/{max(1, total_pages)}", get_current_font('small'), 
                          ui_colors['text'], (config.VIRTUAL_WIDTH / 2, 110), ui_colors['text_shadow'], align="center")

    # Draw Grid
    scale_name = options.game_settings.get('text_scale', 'Small')
    scale = options.TEXT_SCALES.get(scale_name, 1.0)
    
    card_width = int(220 * scale)
    card_height = int(300 * scale)
    gap_x = int(20 * scale)
    gap_y = int(30 * scale)
    
    # Calculate starting X to center the 5 columns
    grid_width = (5 * card_width) + (4 * gap_x)
    start_x = (config.VIRTUAL_WIDTH - grid_width) / 2
    start_y = 150
    
    card_fonts = {'title': get_current_font('small'), 'desc': get_current_font('tiny')}

    for i, (item_id, item_data) in enumerate(current_items):
        row = i // 5
        col = i % 5
        
        x = start_x + col * (card_width + gap_x)
        y = start_y + row * (card_height + gap_y)
        rect = pygame.Rect(x, y, card_width, card_height)
        
        # Determine unlocked status
        is_unlocked = True
        if compendium_mode == 'buffs':
            is_unlocked = item_id in player_stats.buffs_used
        
        art_size = (int(card_width * 0.6), int(card_width * 0.6))
        
        if is_unlocked:
            name = item_data.get('name', 'Unknown')
            if compendium_mode == 'buffs' and bf:
                artwork = bf.get_artwork(item_id, art_size)
            elif compendium_mode == 'debuffs' and db:
                artwork = db.get_artwork(item_id, art_size)
            else:
                artwork = None
        else:
            name = "Locked"
            # Create a placeholder question mark artwork
            artwork = pygame.Surface(art_size, pygame.SRCALPHA)
            # Draw a question mark on it
            q_font = get_current_font('large')
            q_text = q_font.render("?", True, (200, 200, 200))
            q_rect = q_text.get_rect(center=(art_size[0]//2, art_size[1]//2))
            artwork.blit(q_text, q_rect)
            pygame.draw.rect(artwork, (100, 100, 100), artwork.get_rect(), 2)

        # Draw card without description in the grid
        draw_pretty_style_card(surface, rect, name, "", artwork, ui_colors, card_fonts, show_description=False)

    # Draw Buttons
    compendium_ui['toggle_btn'].set_text(_t("ui.show_debuffs_toggle", default="Show: Debuffs") if compendium_mode == 'buffs' else _t("ui.show_buffs_toggle", default="Show: Buffs"))
    compendium_ui['toggle_btn'].draw(surface, dt)
    
    compendium_ui['back_btn'].draw(surface, dt)
    
    if compendium_page > 0:
        compendium_ui['prev_btn'].draw(surface, dt)
    
    if compendium_page < total_pages - 1:
        compendium_ui['next_btn'].draw(surface, dt)

    # Draw Popup Overlay if active
    if compendium_popup_item:
        # Darker overlay for focus
        popup_overlay = pygame.Surface((config.VIRTUAL_WIDTH, config.VIRTUAL_HEIGHT), pygame.SRCALPHA)
        popup_overlay.fill((0, 0, 0, 200))
        surface.blit(popup_overlay, (0, 0))

        item_id, item_data, is_unlocked = compendium_popup_item
        
        # Large card size
        popup_w = int(400 * scale)
        popup_h = int(550 * scale)
        popup_rect = pygame.Rect((config.VIRTUAL_WIDTH - popup_w) / 2, 
                                 (config.VIRTUAL_HEIGHT - popup_h) / 2, 
                                 popup_w, popup_h)
        
        art_size_popup = (int(popup_w * 0.7), int(popup_w * 0.7))
        
        if is_unlocked:
            name = item_data.get('name', 'Unknown')
            desc = item_data.get('description', '')
            if compendium_mode == 'buffs' and bf:
                artwork = bf.get_artwork(item_id, art_size_popup)
            elif compendium_mode == 'debuffs' and db:
                artwork = db.get_artwork(item_id, art_size_popup)
            else:
                artwork = None
        else:
            name = "Locked"
            desc = "Find this in a run to unlock its details."
            artwork = pygame.Surface(art_size_popup, pygame.SRCALPHA)
            q_font = get_current_font('extra_large')
            q_text = q_font.render("?", True, (200, 200, 200))
            q_rect = q_text.get_rect(center=(art_size_popup[0]//2, art_size_popup[1]//2))
            artwork.blit(q_text, q_rect)
            pygame.draw.rect(artwork, (100, 100, 100), artwork.get_rect(), 2)

        popup_fonts = {'title': get_current_font('font'), 'desc': get_current_font('small')}
        draw_pretty_style_card(surface, popup_rect, name, desc, artwork, ui_colors, popup_fonts, show_description=True)

        # Draw instructions to close
        draw_text_with_shadow(surface, "Click anywhere to close", get_current_font('small'), 
                              (200, 200, 200), (config.VIRTUAL_WIDTH / 2, popup_rect.bottom + 20), 
                              (0,0,0), align="center")

def draw_theme_unlocked_popup(surface, dt):
    """Draws a popup for newly unlocked themes."""
    theme = options.THEME_DATA.get(options.game_settings['active_theme'], options.THEME_DATA['Royal'])
    ui_colors = theme['ui']

    overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    overlay.fill((20, 20, 30, 200))
    surface.blit(overlay, (0, 0))

    scale_name = options.game_settings.get('text_scale', 'Small')
    scale = options.TEXT_SCALES.get(scale_name, 1.0)

    current_font = get_current_font('font')
    draw_text_small = get_current_font('small')

    num_unlocked = len(newly_unlocked_themes_cache)
    item_height = int(140 * scale)
    panel_height = int(120 * scale) + (num_unlocked * item_height)
    panel_width = int(500 * scale)
    total_height = panel_height + int(100 * scale)

    box_rect = pygame.Rect(0, 0, panel_width, total_height)
    box_rect.center = (config.VIRTUAL_WIDTH / 2, config.VIRTUAL_HEIGHT / 2)

    draw_fancy_panel(surface, box_rect, theme) 
    draw_text_with_shadow(surface, "Theme Unlocked!", current_font, ui_colors['gold'], (box_rect.centerx, box_rect.y + int(40 * scale)), ui_colors['text_shadow'], align="center")

    start_y = box_rect.top + int(120 * scale)

    for i, theme_name in enumerate(newly_unlocked_themes_cache):
        y_pos = start_y + i * item_height

        preview_size = (int(160 * scale), int(90 * scale))
        cached_preview_img = create_mini_background_preview(theme_name)

        try:
            preview_img = pygame.transform.smoothscale(cached_preview_img, preview_size)
        except (ValueError, pygame.error):
            preview_img = cached_preview_img

        preview_rect = preview_img.get_rect(centerx=box_rect.centerx, y=y_pos)

        surface.blit(preview_img, preview_rect)
        pygame.draw.rect(surface, ui_colors['gold'], preview_rect, 2)

        
        style_data = options.PLAY_STYLE_DATA.get(theme_name, {})
        display_name = theme_name 
        if theme_name == 'The Matrix' or theme_name == 'Flower Bed':
             display_name = style_data.get('theme', theme_name)
        
        draw_text_with_shadow(surface, display_name, current_font, ui_colors['text'],
                              (box_rect.centerx, preview_rect.bottom + int(20 * scale)),
                              ui_colors['text_shadow'], align="center")

    ok_btn = theme_popup_ui['ok_button']
    ok_btn.rect.centerx = box_rect.centerx
    ok_btn.rect.bottom = box_rect.bottom - int(30 * scale)
    ok_btn.draw(surface, dt)

def draw_mode_selection_page(surface, background, dt):
    global selected_play_style_index, selected_game_mode, lock_message_info, operation_ui

    theme = options.THEME_DATA.get(options.game_settings['active_theme'], options.THEME_DATA['Royal'])
    ui_colors = theme['ui']

    if background:
        background.draw(surface, score=0)

    scale_name = options.game_settings.get('text_scale', 'Small')
    scale = options.TEXT_SCALES.get(scale_name, 1.0)

    current_font_large = get_current_font('large')
    current_font = get_current_font('font')
    current_font_small = get_current_font('small')

    draw_text_with_shadow(surface, _t("ui.setup_new_game"), current_font_large, ui_colors['text'],
                          (config.VIRTUAL_WIDTH / 2, int(80 * scale)), ui_colors['text_shadow'], align="center")

    center_x = config.VIRTUAL_WIDTH / 2
    column_offset = int(300 * scale)
    left_column_x = center_x - column_offset

    mode_title_y = int(140 * scale)
    draw_text_with_shadow(surface, _t("ui.select_game_mode"), current_font, ui_colors['gold'],
                          (left_column_x, mode_title_y), ui_colors['text_shadow'], align="center")

    mode_names = ['normal', 'bossless', 'chill']
    for i, btn in enumerate(mode_selection_buttons[:3]):
        btn.rect.centerx = left_column_x
        is_selected = (mode_names[i] == selected_game_mode)
        if is_selected:
            pulse = math.sin(pygame.time.get_ticks() * 0.005) * 0.15 + 0.85
            highlight_rect = btn.rect.copy()
            highlight_rect.inflate_ip(int(8 * pulse), int(8 * pulse))
            glow_color = (*ui_colors['gold'][:3], int(120 * pulse))
            s = pygame.Surface((highlight_rect.width, highlight_rect.height), pygame.SRCALPHA)
            pygame.draw.rect(s, glow_color, s.get_rect(), 4, border_radius=10)
            surface.blit(s, highlight_rect.topleft)
        btn.draw(surface, dt)
    


    # --- ADDED: Handle Input for Toggle ---
    # (Ideally this goes in a separate handle_input function, but if your menu logic is mixed, put it here)
    mouse_pos = pygame.mouse.get_pos()
    scale_x = config.VIRTUAL_WIDTH / surface.get_width()
    scale_y = config.VIRTUAL_HEIGHT / surface.get_height()
    scaled_mouse = (mouse_pos[0] * scale_x, mouse_pos[1] * scale_y)

    # Play Style Carousel
    right_x = center_x + column_offset
    draw_text_with_shadow(surface, _t('ui.select_play_style'), current_font, ui_colors['gold'],
                          (right_x, mode_title_y), ui_colors['text_shadow'], align="center")

    display_preview_size = (int(240 * scale), int(135 * scale))
    carousel_center_y = mode_title_y + int(150 * scale)

    curr_style = options.PLAY_STYLES[selected_play_style_index]
    is_premium_locked = (curr_style in ['Mix', 'Flower Bed', 'Jungle']) and not mobile_api.mobile_billing.is_premium
    is_locked = (curr_style not in player_stats.unlocked_themes) or is_premium_locked
    if mobile_api.mobile_billing.is_premium:
        is_locked = False
    main_rect = pygame.Rect(right_x - display_preview_size[0]//2, carousel_center_y - display_preview_size[1]//2,
                            display_preview_size[0], display_preview_size[1])

    style_data = options.PLAY_STYLE_DATA.get(curr_style, {})

    if curr_style == 'Mix':
        placeholder_surface = pygame.Surface(display_preview_size, pygame.SRCALPHA)
        placeholder_surface.fill((80, 80, 90, 200))
        pygame.draw.rect(placeholder_surface, (120, 120, 130), placeholder_surface.get_rect(), 2, border_radius=5)
        q_mark_font_size = int(display_preview_size[1] * 0.7)
        q_mark_font = assets.get_font('pixel', q_mark_font_size)
        draw_text_with_shadow(placeholder_surface, "?", q_mark_font, (50, 50, 60),
                              placeholder_surface.get_rect().center, (20, 20, 25), align="center")
        display_surface = placeholder_surface
        surface.blit(display_surface, main_rect.topleft)
    else:
        cached_preview_surface = create_mini_background_preview(curr_style)
        try:
            display_surface = pygame.transform.smoothscale(cached_preview_surface, display_preview_size)
        except (ValueError, pygame.error):
            display_surface = cached_preview_surface
        surface.blit(display_surface, main_rect.topleft)

    display_name = _t('ui.locked') if is_locked else _t(f"play_styles.{curr_style.replace(' ', '_').lower()}", default=curr_style)

    if is_locked:
        grey_overlay = pygame.Surface(display_preview_size, pygame.SRCALPHA)
        grey_overlay.fill((20, 20, 30, 180))
        surface.blit(grey_overlay, main_rect.topleft)
        draw_text_with_shadow(surface, ">:D", current_font, (200, 50, 50),
                                  main_rect.center, (0,0,0), align="center")

    pygame.draw.rect(surface, ui_colors['gold'], main_rect, 3, border_radius=6)

    name_y = main_rect.bottom + int(20 * scale)
    draw_text_with_shadow(surface, display_name, current_font, ui_colors['text'],
                          (right_x, name_y), ui_colors['text_shadow'], align="center")

    arrow_y = carousel_center_y
    prev_btn, next_btn = play_style_buttons['prev'], play_style_buttons['next']
    prev_btn.rect.center = (main_rect.left - int(40 * scale), arrow_y)
    next_btn.rect.center = (main_rect.right + int(40 * scale), arrow_y)
    prev_btn.draw(surface, dt)
    next_btn.draw(surface, dt)

    desc_panel_width = int(320 * scale)
    desc_panel_y_start = name_y + int(40 * scale)

    desc_font = get_current_font('small')
    
    if is_locked:
        style_key_for_hint = curr_style
        if style_key_for_hint == 'The Matrix':
            style_key_for_hint = 'The Matrix'
        if style_key_for_hint == 'Flower Bed':
            style_key_for_hint = 'Flower Bed'

        if is_premium_locked:
            description_text = "This theme is a Fortiori Premium exclusive feature."
        else:
            description_text = UNLOCK_HINTS.get(style_key_for_hint, "This style is locked. Hint is unavailable.")
    else:
        description_text = style_data.get('description', '') 
        if curr_style == 'Flower Bed':
            current_op = options.game_settings.get('scoring_operation', 'multiply')
            if current_op == 'add':
                description_text = "Cards with lives multiply their value." 
            else:
                description_text = style_data.get('description', '') 


    wrapped_desc = wrap_text(description_text, desc_font, desc_panel_width - int(30 * scale))

    line_height = desc_font.get_height() + int(6 * scale)
    vertical_padding = int(25 * scale)
    desc_panel_height = (len(wrapped_desc) * line_height) + vertical_padding

    desc_rect = pygame.Rect(0, 0, desc_panel_width, desc_panel_height)
    desc_rect.centerx = right_x
    desc_rect.top = desc_panel_y_start

    draw_fancy_panel(surface, desc_rect, theme)

    total_text_height = len(wrapped_desc) * line_height
    text_start_y = desc_rect.y + (desc_rect.height - total_text_height) / 2

    for i, line in enumerate(wrapped_desc):
        line_y_pos = text_start_y + (i * line_height) + (line_height / 2)
        draw_text_with_shadow(surface, line, desc_font, ui_colors['text'],
                              (desc_rect.centerx, line_y_pos),
                              ui_colors['text_shadow'], align="center")

    if lock_message_info['timer'] > 0:
        lock_message_info['timer'] -= dt * 1000
        alpha = min(255, int(lock_message_info['timer'] / 3000 * 255 * 2))
        if alpha > 0:
            draw_text_with_shadow(surface, lock_message_info['text'], current_font, (255, 100, 100),
                (start_game_button.rect.centerx, start_game_button.rect.top - 40),
                (0, 0, 0), align="center", alpha=alpha)

    if len(mode_selection_buttons) > 2:
        chill_mode_btn = mode_selection_buttons[2]
    else:
        chill_mode_btn = mode_selection_buttons[0] if mode_selection_buttons else None

    if chill_mode_btn:
        base_y_offset = chill_mode_btn.rect.bottom + int(100 * scale)
    else:
        base_y_offset = int(200 * scale)

    title_y_offset = int(30 * scale)
    button_y_offset = title_y_offset + int(20 * scale)

    op_ui_y = base_y_offset + button_y_offset
    op_title_y = base_y_offset + title_y_offset - int(10 * scale)
    
    op_title_x = left_column_x
    draw_text_with_shadow(surface, "Select Operation", current_font, ui_colors['gold'],
                          (op_title_x, op_title_y), ui_colors['text_shadow'], align="center")
    
    op_btn_multiply = operation_ui['multiply']
    op_btn_add = operation_ui['add']
    
    btn_spacing = int(20 * scale)
    op_btn_multiply.rect.center = (op_title_x - op_btn_multiply.rect.width/2 - btn_spacing/2, op_ui_y + op_btn_multiply.rect.height/2)
    op_btn_add.rect.center = (op_title_x + op_btn_add.rect.width/2 + btn_spacing/2, op_ui_y + op_btn_add.rect.height/2)
    
    current_op = options.game_settings.get('scoring_operation', 'multiply')
    
    op_btn_multiply.draw(surface, dt, active_tab=(current_op == 'multiply'))
    op_btn_add.draw(surface, dt, active_tab=(current_op == 'add'))

    start_game_button.draw(surface, dt)
    mode_selection_buttons[-1].draw(surface, dt)

def draw_settings_page(surface, dt, background):
    global temp_video_settings

    if background:
     background.draw(surface, score=0)
    else:
     theme = options.THEME_DATA.get(options.game_settings['active_theme'], options.THEME_DATA['Royal'])
     ui_colors = theme['ui']
     overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
     overlay.fill(ui_colors.get('dark_bg', (20, 22, 30, 220)))
     surface.blit(overlay, (0, 0))

    theme = options.THEME_DATA.get(options.game_settings['active_theme'], options.THEME_DATA['Royal'])
    ui_colors = theme['ui']

    scale_name = options.game_settings.get('text_scale', 'Small')
    scale = options.TEXT_SCALES.get(scale_name, 1.0)

    current_font_large = get_current_font('large')
    current_font = get_current_font('font')
    current_font_small = get_current_font('small')

    box_w, box_h = int(950 * scale), int(780 * scale)
    box_rect = pygame.Rect((config.VIRTUAL_WIDTH - box_w) / 2, (config.VIRTUAL_HEIGHT - box_h) / 2, box_w, box_h)
    
    
    draw_text_with_shadow(surface, _t('settings_labels.title'), current_font_large, ui_colors['gold'], 
                         (box_rect.centerx, box_rect.y + int(45 * scale)), 
                         ui_colors['text_shadow'], align="center")

    tab_y = box_rect.top + int(110 * scale)
    tabs = ['video_tab', 'audio_tab', 'graphics_tab', 'interface_tab', 'controller_tab']

    for tab_key in tabs:
        btn = settings_ui[tab_key]
        text = btn.text
        font = get_current_font('small')
        current_scale = options.TEXT_SCALES.get(scale_name, 1.0)
        padding_w = int(62.5 * current_scale) 
        text_w = font.size(text)[0]
        btn.rect.width = int((text_w + padding_w) * 1.25)

    tab_spacing = int(10 * scale)
    total_tab_width = sum(settings_ui[t].rect.width for t in tabs) + (len(tabs) - 1) * tab_spacing
    
    current_x = box_rect.centerx - total_tab_width / 2
    for tab_key in tabs:
        btn = settings_ui[tab_key]
        btn.rect.topleft = (current_x, tab_y)
        btn.draw(surface, dt, active_tab=(settings_active_tab == tab_key.replace('_tab','')))
        current_x += btn.rect.width + tab_spacing

    content_start_y = tab_y + settings_ui['video_tab'].rect.height + int(25 * scale)
    content_area_height = box_rect.bottom - content_start_y - int(110 * scale)
    content_rect = pygame.Rect(box_rect.left + int(25 * scale), content_start_y, 
                                box_rect.width - int(50 * scale), content_area_height)
    
    center_x = box_rect.centerx
    content_top = content_rect.top + int(35 * scale)
    
    left_col_x = box_rect.centerx - int(260 * scale)
    right_col_x = box_rect.centerx + int(260 * scale)
    slider_width = int(300 * scale)
    slider_label_offset = 40

    # ===== VIDEO TAB =====
    if settings_active_tab == 'video':
        y_pos = content_top
        item_spacing = int(80 * scale)

        # Resolution Toggle
        res_btn = settings_ui['resolution_toggle']
        res_w, res_h = options.RESOLUTIONS[temp_video_settings['resolution_index']]
        res_btn.set_text(_t('settings_labels.resolution', res=f"{res_w}x{res_h}"))
        res_btn.rect.center = (center_x, y_pos)
        res_btn.draw(surface, dt)
        y_pos += item_spacing

        # Mode Toggle
        mode_btn = settings_ui['mode_toggle']
        if temp_video_settings['fullscreen']:
            mode_btn.set_text(_t('settings_labels.mode_fullscreen'))
        else:
            mode_btn.set_text(_t('settings_labels.mode_windowed'))
        mode_btn.rect.center = (center_x, y_pos)
        mode_btn.draw(surface, dt)
        y_pos += item_spacing # Removed filter toggle here

        # Apply Button
        apply_btn = settings_ui['apply_video']
        apply_btn.rect.center = (center_x, y_pos)
        apply_btn.draw(surface, dt)

    # ===== AUDIO TAB =====
    elif settings_active_tab == 'controller':
      y_pos = content_top
      draw_text_with_shadow(surface, _t('settings_labels.controller_mapping'), current_font, ui_colors['gold'], (center_x, y_pos), ui_colors['text_shadow'], align="center")
    
      y_pos += 60
      mapping_text = [
        _t('settings_labels.ctrl_joystick'),
        _t('settings_labels.ctrl_lt'),
        _t('settings_labels.ctrl_rt'),
        _t('settings_labels.ctrl_shoulder'),
        _t('settings_labels.ctrl_b'),
    ]
      for line in mapping_text:
        draw_text_with_shadow(surface, line, current_font_small, ui_colors['text'], (center_x, y_pos), ui_colors['text_shadow'], align="center")
        y_pos += 40
    
      y_pos += 40
      
    elif settings_active_tab == 'audio':
        y_pos = content_top
        item_spacing = int(100 * scale)
        
        draw_text_with_shadow(surface, _t('settings_labels.music_volume'), current_font, ui_colors['gold'], 
                            (center_x, y_pos), ui_colors['text_shadow'], align="center")
        music_slider = settings_ui['menu_music_slider']
        music_slider.rect.center = (center_x - slider_label_offset, y_pos + int(40 * scale))
        music_slider.draw(surface)
        y_pos += item_spacing
        
        draw_text_with_shadow(surface, _t('settings_labels.sfx_volume'), current_font, ui_colors['gold'], 
                            (center_x, y_pos), ui_colors['text_shadow'], align="center")
        sfx_slider = settings_ui['sfx_slider']
        sfx_slider.rect.center = (center_x - slider_label_offset, y_pos + int(40 * scale))
        sfx_slider.draw(surface)
        y_pos += item_spacing + int(15 * scale)

        music_toggle_btn = settings_ui['music_toggle']
        track_key = 'settings_labels.menu_music_1' if options.game_settings.get('main_menu_track', 'default') == 'default' else 'settings_labels.menu_music_2'
        music_toggle_btn.set_text(_t('settings_labels.menu_music', track=_t(track_key)))
        music_toggle_btn.rect.center = (center_x, y_pos)
        music_toggle_btn.draw(surface, dt)

    # ===== GRAPHICS TAB =====
    elif settings_active_tab == 'graphics':
        y_start = content_top
        y_spacing = int(95 * scale)

        # LEFT COLUMN - Sliders with section headers
        left_y = y_start
        
        draw_text_with_shadow(surface, _t('settings_labels.darkness'), current_font_small, ui_colors['gold'], 
                            (left_col_x, left_y), ui_colors['text_shadow'], align="center")
        gamma_slider = settings_ui['gamma_slider']
        gamma_slider.rect.width = slider_width
        gamma_slider.rect.center = (left_col_x - slider_label_offset, left_y + int(35 * scale))
        gamma_slider.draw(surface)
        left_y += y_spacing
        
        draw_text_with_shadow(surface, _t('settings_labels.crt_lines'), current_font_small, ui_colors['gold'], 
                            (left_col_x, left_y), ui_colors['text_shadow'], align="center")
        crt_slider = settings_ui['crt_slider']
        crt_slider.rect.width = slider_width
        crt_slider.rect.center = (left_col_x - slider_label_offset, left_y + int(35 * scale))
        crt_slider.draw(surface)
        left_y += y_spacing
        
        draw_text_with_shadow(surface, _t('settings_labels.scroll_speed'), current_font_small, ui_colors['gold'], 
                            (left_col_x, left_y), ui_colors['text_shadow'], align="center")
        scroll_slider = settings_ui['scroll_speed_slider']
        scroll_slider.rect.width = slider_width
        scroll_slider.rect.center = (left_col_x - slider_label_offset, left_y + int(35 * scale))
        scroll_slider.draw(surface)
        
        # RIGHT COLUMN - Toggle buttons
        right_y = y_start
        
        bg_btn = settings_ui['background_toggle']
        if not options.game_settings.get('use_black_background', False):
            bg_btn.set_text(_t('settings_labels.background_color'))
        else:
            bg_btn.set_text(_t('settings_labels.background_black'))
        bg_btn.rect.center = (right_col_x, right_y + int(20 * scale))
        bg_btn.draw(surface, dt)
        right_y += y_spacing
        
        sil_btn = settings_ui['silhouette_toggle']
        if options.game_settings.get('show_silhouette', True):
            sil_btn.set_text(_t('settings_labels.silhouette_on'))
        else:
            sil_btn.set_text(_t('settings_labels.silhouette_off'))
        sil_btn.rect.center = (right_col_x, right_y + int(20 * scale))
        sil_btn.draw(surface, dt)
        right_y += y_spacing
        
        sil_mode_btn = settings_ui['silhouette_mode_toggle']
        sil_mode_status = options.game_settings.get('silhouette_mode', 'Scrolling')
        sil_mode_btn.set_text(_t('settings_labels.motion', mode=sil_mode_status))
        sil_mode_btn.rect.center = (right_col_x, right_y + int(20 * scale))
        sil_mode_btn.draw(surface, dt)

    # ===== INTERFACE TAB =====
    elif settings_active_tab == 'interface':
        y_pos = content_top
        item_spacing = int(80 * scale)
        
        scale_btn = settings_ui['text_scale_toggle']
        scale_btn.set_text(_t('settings_labels.text_size', size=options.game_settings.get('text_scale', 'Small')))
        scale_btn.rect.center = (center_x, y_pos)
        scale_btn.draw(surface, dt)
        y_pos += item_spacing

        read_btn = settings_ui['readability_toggle']
        if options.game_settings.get('readability_mode'):
            read_btn.set_text(_t('settings_labels.readability_on'))
        else:
            read_btn.set_text(_t('settings_labels.readability_off'))
        read_btn.rect.center = (center_x, y_pos)
        read_btn.draw(surface, dt)
        y_pos += item_spacing

        
        lang_btn = settings_ui['language_toggle']
        current_lang = options.game_settings.get('language', 'en')
        lang_display = LANGUAGE_DISPLAY_NAMES.get(current_lang, current_lang)
        lang_btn.set_text(_t('settings_labels.language', lang=lang_display))
        lang_btn.rect.center = (center_x, y_pos)
        lang_btn.draw(surface, dt)

    settings_ui['back'].rect.centerx = center_x
    settings_ui['back'].rect.bottom = box_rect.bottom - int(25 * scale)
    settings_ui['back'].draw(surface, dt)
        
def handle_events(event, mouse_pos, state):
    global temp_video_settings, previous_menu_state, settings_active_tab, selected_play_style_index, selected_game_mode, theme_popup_active, lock_message_info
    global key_sequence, konami_code_activated, operation_ui
    global compendium_page, compendium_mode, compendium_popup_item 
    global selected_challenge_id

    if state == 'landing' and theme_popup_active:
        state = 'theme_unlocked_popup'

    if state == 'theme_unlocked_popup':
        if theme_popup_ui['ok_button'].handle_event(event, mouse_pos):
            player_stats.mark_themes_as_seen(newly_unlocked_themes_cache)
            newly_unlocked_themes_cache.clear()
            theme_popup_active = False
            return {'new_state': 'landing'}
        return None

    if state == 'landing':
        for button in landing_buttons:
            if button.handle_event(event, mouse_pos):
                text = button.text
                if text == _t('ui.continue'):
                    return {'action': 'continue_game'}
                elif text == _t('ui.play') or text == _t('ui.new_game'):
                    return {'new_state': 'mode_selection'}
                elif text == _t('ui.options'):
                    previous_menu_state = 'landing'
                    return {'new_state': 'options'}
                elif text == _t('ui.challenges'):
                    if mobile_api.mobile_billing.is_premium:
                        previous_menu_state = 'landing'
                        return {'new_state': 'challenges'}
                    else:
                        sound_manager.play_sfx('error') # Premium required
                        mobile_api.mobile_billing.purchase_premium()
                        return None
                elif text == _t('ui.credits'):
                    previous_menu_state = 'landing'
                    return {'new_state': 'credits'}
                elif text == _t('ui.exit'):
                    return {'action': 'exit'}
        
        if stats_button.handle_event(event, mouse_pos):
            previous_menu_state = 'landing'
            return {'new_state': 'stats_page'}
        
        # Compendium Button Handling
        if compendium_button.handle_event(event, mouse_pos):
            previous_menu_state = 'landing'
            compendium_page = 0
            compendium_mode = 'buffs'
            compendium_popup_item = None
            return {'new_state': 'compendium'}

        if not mobile_api.mobile_billing.is_premium and buy_premium_button.handle_event(event, mouse_pos):
            def on_success():
                print("Premium Purchased!")
            mobile_api.mobile_billing.purchase_premium(on_success, lambda: print("Cancelled"))
            return None

        if wallpaper_dlc_owned and wallpaper_button and wallpaper_button.handle_event(event, mouse_pos):
            return {'new_state': 'wallpaper'}
        if date_button and date_button.handle_event(event, mouse_pos):
            sound_manager.play_adaptive_music('dating')
            return {'new_state': 'dating_menu'}
        return None
    elif state == 'challenges':
        # 1. Handle List Selection
        for btn in challenge_buttons_list:
            if btn.handle_event(event, mouse_pos):
                selected_challenge_id = btn.challenge_id
                sound_manager.play_sfx('ui_click')
                return None
        
        # 2. Handle Start Button
        if selected_challenge_id:
            if challenges_ui['start'].handle_event(event, mouse_pos):
                # Return configuration to launch the game
                return {
                    'new_state': 'title_anim', 
                    'game_config': {
                        'mode': 'challenge', 
                        'challenge_id': selected_challenge_id,
                        'play_style': 'Royal' # Default style for challenges
                    }
                }
        
        # 3. Handle Back Button
        if challenges_ui['back'].handle_event(event, mouse_pos) or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
            return {'new_state': 'landing'}
    elif state == 'compendium':
        # If popup is active, only allow closing it
        if compendium_popup_item:
            if event.type == pygame.MOUSEBUTTONDOWN:
                compendium_popup_item = None
                return None # Consume input
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                compendium_popup_item = None
                return None
            return None # Block other interactions

        # Navigation
        if compendium_ui['back_btn'].handle_event(event, mouse_pos) or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
            return {'new_state': previous_menu_state}
        
        items = get_compendium_items(compendium_mode)
        items_per_page = 10
        total_pages = (len(items) + items_per_page - 1) // items_per_page
        
        start_index = compendium_page * items_per_page
        end_index = min(start_index + items_per_page, len(items))
        current_items = items[start_index:end_index]

        # Grid Interaction
        scale_name = options.game_settings.get('text_scale', 'Small')
        scale = options.TEXT_SCALES.get(scale_name, 1.0)
        card_width = int(220 * scale)
        card_height = int(300 * scale)
        gap_x = int(20 * scale)
        gap_y = int(30 * scale)
        grid_width = (5 * card_width) + (4 * gap_x)
        start_x = (config.VIRTUAL_WIDTH - grid_width) / 2
        start_y = 150

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, (item_id, item_data) in enumerate(current_items):
                row = i // 5
                col = i % 5
                x = start_x + col * (card_width + gap_x)
                y = start_y + row * (card_height + gap_y)
                rect = pygame.Rect(x, y, card_width, card_height)
                
                if rect.collidepoint(mouse_pos):
                    is_unlocked = True
                    if compendium_mode == 'buffs':
                        is_unlocked = item_id in player_stats.buffs_used
                    compendium_popup_item = (item_id, item_data, is_unlocked)
                    sound_manager.play_sfx('ui_click')
                    return None

        if compendium_page > 0:
            if compendium_ui['prev_btn'].handle_event(event, mouse_pos):
                compendium_page -= 1
                return None
        
        if compendium_page < total_pages - 1:
            if compendium_ui['next_btn'].handle_event(event, mouse_pos):
                compendium_page += 1
                return None
        
        if compendium_ui['toggle_btn'].handle_event(event, mouse_pos):
            compendium_mode = 'debuffs' if compendium_mode == 'buffs' else 'buffs'
            compendium_page = 0 # Reset to first page
            return None
        
        return None

    elif state == 'options':
        if settings_ui['video_tab'].handle_event(event, mouse_pos): settings_active_tab = 'video'
        if settings_ui['audio_tab'].handle_event(event, mouse_pos): settings_active_tab = 'audio'
        if settings_ui['graphics_tab'].handle_event(event, mouse_pos): settings_active_tab = 'graphics'
        if settings_ui['interface_tab'].handle_event(event, mouse_pos): settings_active_tab = 'interface'
        if settings_ui['controller_tab'].handle_event(event, mouse_pos): settings_active_tab = 'controller'
        
        
        if settings_active_tab == 'video':
            if settings_ui['resolution_toggle'].handle_event(event, mouse_pos):
                temp_video_settings['resolution_index'] = (temp_video_settings['resolution_index'] + 1) % len(options.RESOLUTIONS)
            if settings_ui['mode_toggle'].handle_event(event, mouse_pos):
                temp_video_settings['fullscreen'] = not temp_video_settings['fullscreen']
            
            # Removed filter toggle logic

            if settings_ui['apply_video'].handle_event(event, mouse_pos):
                options.game_settings['resolution'] = options.RESOLUTIONS[temp_video_settings['resolution_index']]
                options.game_settings['fullscreen'] = temp_video_settings['fullscreen']
                options.save_settings()
                return {'action': 'apply_video'}

        
        elif settings_active_tab == 'audio':
            # Handle Music Slider
            result = settings_ui['menu_music_slider'].handle_event(event, mouse_pos)
            if result:
                new_vol, is_released = result
                options.game_settings['music_volume'] = new_vol / 100.0
                sound_manager.update_music_volume() # Live update for feedback
                if is_released:
                    options.save_settings() # Only save when let go

            # Handle SFX Slider
            result = settings_ui['sfx_slider'].handle_event(event, mouse_pos)
            if result:
                new_vol, is_released = result
                options.game_settings['sfx_volume'] = new_vol / 100.0
                if is_released:
                    options.save_settings()

            if settings_ui['music_toggle'].handle_event(event, mouse_pos):
                # ... existing toggle code ...
                current_track = options.game_settings.get('main_menu_track', 'default')
                if current_track == 'default':
                    options.game_settings['main_menu_track'] = 'alternate'
                else:
                    options.game_settings['main_menu_track'] = 'default'
                options.save_settings()
                sound_manager.play_adaptive_music('main_menu')

        elif settings_active_tab == 'graphics':
            # Handle Gamma Slider
            result = settings_ui['gamma_slider'].handle_event(event, mouse_pos)
            if result:
                val, is_released = result
                options.game_settings['gamma'] = val / 100.0
                if is_released:
                    options.save_settings()
                return {'action': 'update_gamma'} # Keep returning this for live preview

            # Handle CRT Slider
            result = settings_ui['crt_slider'].handle_event(event, mouse_pos)
            if result:
                val, is_released = result
                options.game_settings['crt_lines_intensity'] = val / 100.0
                if is_released:
                    options.save_settings()
                return {'action': 'update_crt_lines'}
            
            # Handle Scroll Speed Slider
            result = settings_ui['scroll_speed_slider'].handle_event(event, mouse_pos)
            if result:
                val, is_released = result
                options.game_settings['background_scroll_speed'] = val
                if is_released:
                    options.save_settings()
                return {'action': 'reload_background_properties'}

            if settings_ui['background_toggle'].handle_event(event, mouse_pos):
                options.game_settings['use_black_background'] = not options.game_settings.get('use_black_background', False)
                options.save_settings()
            if settings_ui['silhouette_toggle'].handle_event(event, mouse_pos):
                options.game_settings['show_silhouette'] = not options.game_settings.get('show_silhouette', True)
                options.save_settings()
            if settings_ui['silhouette_mode_toggle'].handle_event(event, mouse_pos):
                current_mode = options.game_settings.get('silhouette_mode', 'Scrolling')
                if current_mode == 'Scrolling':
                    options.game_settings['silhouette_mode'] = 'Static'
                else:
                    options.game_settings['silhouette_mode'] = 'Scrolling'
                options.save_settings()
                return {'action': 'reload_background_properties'}
          
        elif settings_active_tab == 'interface':
             if settings_ui['text_scale_toggle'].handle_event(event, mouse_pos):
                scale_names = list(options.TEXT_SCALES.keys())
                current_scale = options.game_settings.get('text_scale', 'Small')
                current_index = scale_names.index(current_scale)
                next_index = (current_index + 1) % len(scale_names)
                options.game_settings['text_scale'] = scale_names[next_index]
                options.save_settings()
                return {'action': 'resize_fonts'}
             if settings_ui['readability_toggle'].handle_event(event, mouse_pos):
              options.game_settings['readability_mode'] = not options.game_settings.get('readability_mode', False)
              options.save_settings()
              return {'action': 'resize_fonts'}
             if settings_ui['language_toggle'].handle_event(event, mouse_pos):
              
              current_lang = options.game_settings.get('language', 'en')
              current_idx = SUPPORTED_LANGUAGES.index(current_lang) if current_lang in SUPPORTED_LANGUAGES else 0
              next_idx = (current_idx + 1) % len(SUPPORTED_LANGUAGES)
              next_lang = SUPPORTED_LANGUAGES[next_idx]
              return {'action': 'change_language', 'language': next_lang}
        
        if settings_ui['back'].handle_event(event, mouse_pos):
            options.save_settings()
            return {'new_state': previous_menu_state}
    elif state == 'credits':
        if credits_back_btn.handle_event(event, mouse_pos):
            return {'new_state': previous_menu_state}
    elif state == 'stats_page':
        if event.type == pygame.KEYDOWN:
            key_sequence.append(event.key)
            if len(key_sequence) > len(konami_code):
                key_sequence.pop(0)
            
            if key_sequence == konami_code:
                print("式 Konami Code Activated on Stats Page!")
                konami_code_activated = True
                sound_manager.play_sfx('powerup')

        if konami_code_activated and unlock_themes_button.handle_event(event, mouse_pos):
            buff_tutorial_steps = {'use_buff', 'buff_gained'}
            if any(step in player_stats.tutorial_completed_steps for step in buff_tutorial_steps):
                player_stats.unlock_all_themes()
                stats_page_message_info['text'] = "All themes have been unlocked!"
                stats_page_message_info['timer'] = 3000
                konami_code_activated = False 
            else:
                stats_page_message_info['text'] = "Play the game more lil bro"
                stats_page_message_info['timer'] = 3000
            return None

        if stats_back_btn.handle_event(event, mouse_pos):
            konami_code_activated = False
            key_sequence.clear()
            return {'new_state': 'landing'}

    elif state == 'mode_selection':

        if play_style_buttons.get('prev') and play_style_buttons['prev'].handle_event(event, mouse_pos):
            selected_play_style_index = (selected_play_style_index - 1) % len(options.PLAY_STYLES)
            return None
        
        if play_style_buttons.get('next') and play_style_buttons['next'].handle_event(event, mouse_pos):
            selected_play_style_index = (selected_play_style_index + 1) % len(options.PLAY_STYLES)
            return None
        
        if mode_selection_buttons[0].handle_event(event, mouse_pos): selected_game_mode = 'normal'
        if mode_selection_buttons[1].handle_event(event, mouse_pos): selected_game_mode = 'bossless'
        if mode_selection_buttons[2].handle_event(event, mouse_pos): selected_game_mode = 'chill'
        
        if operation_ui['multiply'].handle_event(event, mouse_pos):
            if options.game_settings.get('scoring_operation') != 'multiply':
                options.game_settings['scoring_operation'] = 'multiply'
                options.save_settings()
            return None
        
        if operation_ui['add'].handle_event(event, mouse_pos):
            if options.game_settings.get('scoring_operation') != 'add':
                options.game_settings['scoring_operation'] = 'add'
                options.save_settings()
            return None
        
        if start_game_button.handle_event(event, mouse_pos):
            selected_style = options.PLAY_STYLES[selected_play_style_index]
            is_premium_locked = (selected_style in ['Mix', 'Flower Bed', 'Jungle']) and not mobile_api.mobile_billing.is_premium
            is_locked = (selected_style not in player_stats.unlocked_themes) or is_premium_locked
            if mobile_api.mobile_billing.is_premium:
                is_locked = False
                
            if is_locked:
                if is_premium_locked:
                    lock_message_info['text'] = "Buy Premium to unlock this!"
                    mobile_api.mobile_billing.purchase_premium()
                else:
                    lock_message_info['text'] = UNLOCK_HINTS.get(selected_style, "This style is locked. Hint is unavailable.")
                lock_message_info['timer'] = 3000
                return None
            else:
                return {'new_state': 'title_anim', 'game_config': {'mode': selected_game_mode, 'play_style': selected_style}}
        
        if mode_selection_buttons[-1].handle_event(event, mouse_pos):
            return {'new_state': 'landing'}

    return None

def draw(surface, dt, state, background, title_anim=None):
    """Calls the appropriate drawing function based on the menu state."""
    global landing_buttons, save_exists, theme_popup_active

    if state == 'landing' and not theme_popup_active:
        unseen = player_stats.get_newly_unlocked_themes()
        if unseen:
            newly_unlocked_themes_cache[:] = unseen
            theme_popup_active = True
            theme_popup_ui['ok_button'] = AnimatedButton(config.VIRTUAL_WIDTH/2 - 125, config.VIRTUAL_HEIGHT - 150, 250, 60, "Awesome!", get_current_font('font'))
    
    if theme_popup_active:
        draw_theme_unlocked_popup(surface, dt)
        return

    if background and background.theme_name != options.game_settings.get('active_theme', 'Royal'):
        background.change_theme()

    if background and hasattr(background, 'update_for_menu'):
        background.update_for_menu(dt)
        
    if state == 'landing':
        current_save_exists = os.path.exists('savegame.json')
        if current_save_exists != save_exists:
            init_ui()
        draw_landing_page(surface, background, title_anim, dt)
    elif state == 'options':
        draw_settings_page(surface, dt, background)
    elif state == 'credits':
        draw_credits_page(surface, background, dt)
    elif state == 'stats_page':
        draw_stats_page(surface, background, dt)
    elif state == 'mode_selection':
        draw_mode_selection_page(surface, background, dt)
    elif state == 'compendium':
        draw_compendium_page(surface, background, dt)
    elif state == 'challenges': 
        draw_challenges_page(surface, background, dt)

def wrap_text(text, font, max_width):
    final_lines = []
    for paragraph in text.split('\n'):
        words = paragraph.split(' ')
        current_line = ""
        for word in words:
            test_line = current_line + word + " "
            if font.size(test_line)[0] < max_width:
                current_line = test_line
            else:
                final_lines.append(current_line.strip())
                current_line = word + " "
        final_lines.append(current_line.strip())
    return final_lines