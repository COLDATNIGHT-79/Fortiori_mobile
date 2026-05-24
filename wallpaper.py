import pygame
import json
import datetime
import math
import sys
import os
from tkinter import Tk, filedialog

# --- ADDED: PIL/Pillow for GIF support ---
try:
    from PIL import Image, ImageSequence
except ImportError:
    print("Warning: Pillow library not found. 'pip install Pillow'. Animated GIF support will be disabled.")
    Image = None
    ImageSequence = None

# --- MODIFIED: Import the central asset manager ---
from asset_manager import assets
# This now only depends on pygame, json, datetime, math, sys, os, and your MODIFIED wallground.py
from options import THEMES, game_settings, THEME_DATA
from wallground import *

def lerp_color(color1, color2, amount):
    """Linearly interpolates between two colors."""
    amount = max(0, min(1, amount))
    return tuple(int(color1[i] + (color2[i] - color1[i]) * amount) for i in range(3))
# --- REMOVED: Redundant global initializers ---

# --- CONSTANTS (MODIFIED) ---
# Map the font names used in this file to the font types in the asset manager
FONT_MAP = {
    "Pixel": "pixel",
    "Sans Serif": "readable",
    "Serif": "readable",
    "Monospace": "readable"
}
FONT_NAMES = list(FONT_MAP.keys())


# --- COLORS (REFINED "VIP" PALETTE) ---
WHITE, BLACK = (255, 255, 255), (0, 0, 0)
# Main accent colors
ACCENT_GOLD = (210, 170, 100)
ACCENT_GOLD_LITE = (230, 200, 140)
DANGER_COLOR = (200, 60, 60)
HIGHLIGHT_SUCCESS = (100, 180, 120) # A muted, classy green
SELECTION_GOLD = (220, 180, 110)

UI_COLORS = {
    # Backgrounds with deep, rich tones and transparency
    'panel_bg': (18, 20, 28, 240),
    'content_bg': (28, 30, 40, 225),

    # Button and interactive element colors
    'base': (50, 55, 70),
    'hover': (75, 80, 100),
    
    # Borders and highlights with a gold theme
    'border_outer': (15, 18, 25),
    'border_inner': (65, 70, 85),
    'border_accent': ACCENT_GOLD,
    
    # Text colors for clarity and style
    'text': (235, 235, 245),
    'text_shadow': (10, 10, 15, 200),
    
    # Specific component colors
    'accent': ACCENT_GOLD,
    'accent_lite': ACCENT_GOLD_LITE,
    'save_load_btn': ((60, 110, 160), (80, 140, 200)), # Kept original for distinction, can be changed
    'active_tab': (ACCENT_GOLD, ACCENT_GOLD_LITE),
    'inactive_tab': ((55, 60, 85), (70, 75, 100)),
    'scrollbar_bg': (25, 30, 45, 200),
    'scrollbar_thumb': (90, 95, 115, 220),
    'danger': DANGER_COLOR,
}

# --- FONT CACHE & LOADER (MODIFIED) ---
FONT_CACHE = {}
def get_font(name, size):
    """
    Gets a font of a specific size, using the central asset manager.
    Caches the result to avoid repeated lookups.
    """
    key = (name, size)
    if key not in FONT_CACHE:
        # Map the requested name to a font type the asset manager knows
        font_type = FONT_MAP.get(name, 'pixel')
        try:
            # Use the asset manager to load the font
            FONT_CACHE[key] = assets.get_font(font_type, size)
        except Exception as e:
            print(f"Wallpaper Font Error: Could not get font '{font_type}' at size {size}. Falling back. Error: {e}")
            # Fallback to a default system font if the asset manager fails
            FONT_CACHE[key] = pygame.font.Font(None, size)
    return FONT_CACHE[key]

# -----------------------------------------------------------------------------
# --- UI HELPER CLASSES (VISUALLY OVERHAULED) ---
# -----------------------------------------------------------------------------
class HoverEffect:
    def __init__(self, speed=0.1, amount=-3):
        self.is_active, self.y_offset, self.target_y_offset = False, 0, 0
        self.speed, self.amount = speed, amount
    def activate(self): self.is_active = True
    def deactivate(self): self.is_active = False
    def update(self, dt):
        self.target_y_offset = self.amount if self.is_active else 0
        # Frame-rate independent lerp
        if dt > 0:
            lerp_factor = 1.0 - (1.0 - self.speed) ** (dt / 16.667)
            self.y_offset += (self.target_y_offset - self.y_offset) * lerp_factor

class Button:
    def __init__(self, x, y, w, h, text, font=None, color_scheme=None):
        self.rect = pygame.Rect(x, y, w, h)
        self.text = text
        self.font = font or get_font("Pixel", 24)
        self.color_scheme = color_scheme or (UI_COLORS['base'], UI_COLORS['hover'])
        self.hover_intensity = 0.0  # Smooth transition variable
        self.is_hovered = False

    def draw(self, surface, dt, highlight_color=None):
        # Smoothly interpolate hover intensity
        target = 1.0 if self.is_hovered else 0.0
        self.hover_intensity += (target - self.hover_intensity) * 0.15
        
        # Calculate fluid colors
        base_color = lerp_color(self.color_scheme[0], self.color_scheme[1], self.hover_intensity)
        border_color = lerp_color(UI_COLORS['border_inner'], UI_COLORS['border_accent'], self.hover_intensity)
        text_color = lerp_color(UI_COLORS['text'], (255, 255, 255), self.hover_intensity)

        # Draw Glow Effect behind button when hovered
        if self.hover_intensity > 0.01:
            glow_rect = self.rect.inflate(int(12 * self.hover_intensity), int(12 * self.hover_intensity))
            glow_surf = pygame.Surface(glow_rect.size, pygame.SRCALPHA)
            alpha = int(50 * self.hover_intensity)
            pygame.draw.rect(glow_surf, (*UI_COLORS['border_accent'], alpha), glow_surf.get_rect(), border_radius=14)
            surface.blit(glow_surf, glow_rect.topleft)

        # Main Button Body - Liquid rounded corners
        pygame.draw.rect(surface, base_color, self.rect, border_radius=12)
        pygame.draw.rect(surface, border_color, self.rect, 2, border_radius=12)

        # Text with shadow
        img = self.font.render(self.text, True, text_color)
        text_rect = img.get_rect(center=self.rect.center)
        surface.blit(img, text_rect)

        # Golden selection highlight (for tabs/active states)
        if highlight_color:
            pygame.draw.rect(surface, highlight_color, self.rect, 2, border_radius=12)
            
    def handle_event(self, event, mouse_pos):
        self.is_hovered = self.rect.collidepoint(mouse_pos)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.is_hovered:
            return True
        return False
    
    
class Slider:
    def __init__(self, x, y, w, h, min_val, max_val, current_val, font):
        self.rect = pygame.Rect(x, y, w, h)
        self.min, self.max, self.value = min_val, max_val, current_val
        self.font, self.knob_radius, self.dragging = font, h, False # Make knob taller
    
    def draw(self, surface):
        # Background track - Liquid smooth
        pygame.draw.rect(surface, UI_COLORS['border_outer'], self.rect, border_radius=10)
        
        # Filled track with accent color
        ratio = (self.value - self.min) / (self.max - self.min) if self.max > self.min else 0
        filled_width = max(10, self.rect.width * ratio)  # Minimum width for rounded ends
        pygame.draw.rect(surface, UI_COLORS['accent'], (self.rect.x, self.rect.y, filled_width, self.rect.height), border_radius=10)
        
        # Knob design - Pill shaped
        knob_pos_x = int(self.rect.x + self.rect.width * ratio)
        knob_rect = pygame.Rect(0, 0, 14, self.rect.height + 6)
        knob_rect.center = (knob_pos_x, self.rect.centery)
        pygame.draw.rect(surface, UI_COLORS['text'], knob_rect, border_radius=7)
        pygame.draw.rect(surface, UI_COLORS['base'], knob_rect.inflate(-3, -3), border_radius=5)

    def handle_event(self, event, mouse_pos):
        # A slightly larger rect for easier grabbing of the slider
        grab_rect = self.rect.inflate(10, 10)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if grab_rect.collidepoint(mouse_pos):
                self.dragging = True
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.dragging = False
        
        if self.dragging and event.type == pygame.MOUSEMOTION:
          if not pygame.mouse.get_pressed()[0]: 
            self.dragging = False
            return None
      

          ratio = (mouse_pos[0] - self.rect.x) / self.rect.width
          self.value = self.min + ratio * (self.max - self.min)
          self.value = max(self.min, min(self.max, self.value))
          return self.value
        return None
  
class TextInput:
    def __init__(self, x, y, w, h, text, font):
        self.rect, self.text, self.font = pygame.Rect(x, y, w, h), text, font
        self.active, self.cursor_visible, self.cursor_timer = False, True, 0

    def handle_event(self, event, mouse_pos):
        if event.type == pygame.MOUSEBUTTONDOWN:
            self.active = self.rect.collidepoint(mouse_pos)
        if event.type == pygame.KEYDOWN and self.active:
            if event.key == pygame.K_BACKSPACE: self.text = self.text[:-1]
            elif event.key == pygame.K_RETURN: self.active = False
            else: self.text += event.unicode
            return self.text
        return None

    def update(self, dt):
        self.cursor_timer = (self.cursor_timer + dt) % 1000
        self.cursor_visible = self.cursor_timer < 500

    def draw(self, surface):
        # Use the new color scheme - Liquid smooth
        base_color = UI_COLORS['base'] if not self.active else UI_COLORS['hover']
        border_color = UI_COLORS['border_accent'] if self.active else UI_COLORS['border_inner']
        
        pygame.draw.rect(surface, base_color, self.rect, border_radius=10)
        pygame.draw.rect(surface, border_color, self.rect, 2, border_radius=10)
        
        text_surface = self.font.render(self.text, True, UI_COLORS['text'])
        surface.blit(text_surface, (self.rect.x + 10, self.rect.y + (self.rect.h - text_surface.get_height()) // 2))
        
        if self.active and self.cursor_visible:
            cursor_x = self.rect.x + 10 + text_surface.get_width()
            pygame.draw.line(surface, UI_COLORS['accent_lite'], (cursor_x, self.rect.y + 6), (cursor_x, self.rect.y + self.rect.height - 6), 2)

class ColorPicker:
    def __init__(self, x, y, radius=100):
        self.pos = (x,y)
        self.radius = radius
        self.wheel_rect = pygame.Rect(x - radius, y - radius, radius * 2, radius * 2)
        self.val_slider_rect = pygame.Rect(x + radius + 20, y - radius, 25, radius * 2)
        self.hue, self.saturation, self.value = 0, 1.0, 1.0
        self.color = pygame.Color(255, 0, 0)
        self.wheel_surface = self._create_color_wheel()
        self.dragging_wheel, self.dragging_slider = False, False

    def _create_color_wheel(self):
        surface = pygame.Surface((self.radius * 2, self.radius * 2), pygame.SRCALPHA)
        center = self.radius
        for y in range(self.radius * 2):
            for x in range(self.radius * 2):
                dx, dy = x - center, y - center
                dist = math.sqrt(dx**2 + dy**2)
                if dist <= self.radius:
                    hue = (math.degrees(math.atan2(-dy, dx)) + 360) % 360
                    sat = dist / self.radius
                    c = pygame.Color(0,0,0); c.hsva = (hue, sat * 100, 100, 100)
                    surface.set_at((x, y), c)
        return surface

    def _update_color(self):
        c = pygame.Color(0,0,0); c.hsva = (self.hue, self.saturation * 100, self.value * 100, 100)
        self.color = c
        return self.color
    
    def set_color(self, rgb_color):
        c = pygame.Color(*rgb_color)
        h, s, v, _ = c.hsva
        self.hue = h
        self.saturation = s / 100.0
        self.value = v / 100.0
        self._update_color()

    def handle_event(self, event, mouse_pos):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.wheel_rect.collidepoint(mouse_pos): self.dragging_wheel = True
            elif self.val_slider_rect.collidepoint(mouse_pos): self.dragging_slider = True
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1: self.dragging_wheel, self.dragging_slider = False, False
        if event.type == pygame.MOUSEMOTION:
            if self.dragging_wheel:
                dx, dy = mouse_pos[0] - self.wheel_rect.centerx, mouse_pos[1] - self.wheel_rect.centery
                dist = math.sqrt(dx**2 + dy**2)
                if dist > 0:
                    self.hue = (math.atan2(-dy, dx) * 180 / math.pi) % 360
                    self.saturation = min(1.0, dist / self.radius)
                    return self._update_color()
            elif self.dragging_slider:
                self.value = 1 - ((mouse_pos[1] - self.val_slider_rect.y) / self.val_slider_rect.height)
                self.value = max(0, min(1, self.value))
                return self._update_color()
        return None
    
    def draw(self, surface):
        self.wheel_rect.center = self.pos
        self.val_slider_rect.midleft = (self.wheel_rect.right + 15, self.wheel_rect.centery)

        # Draw a frame around the color wheel
        pygame.draw.circle(surface, UI_COLORS['base'], self.pos, self.radius + 4, 0)
        surface.blit(self.wheel_surface, self.wheel_rect)
        pygame.draw.circle(surface, UI_COLORS['border_inner'], self.pos, self.radius, 2)
        
        # Value slider
        for i in range(self.val_slider_rect.height):
            c = pygame.Color(0,0,0); c.hsva = (self.hue, self.saturation*100, (1 - i / self.val_slider_rect.height)*100, 100)
            pygame.draw.line(surface, c, (self.val_slider_rect.left, self.val_slider_rect.top + i), (self.val_slider_rect.right, self.val_slider_rect.top + i))
        pygame.draw.rect(surface, UI_COLORS['border_inner'], self.val_slider_rect, 2, border_radius=4)
        
        # Indicators
        indicator_x = self.wheel_rect.centerx + self.saturation * self.radius * math.cos(math.radians(-self.hue))
        indicator_y = self.wheel_rect.centery + self.saturation * self.radius * math.sin(math.radians(-self.hue))
        pygame.draw.circle(surface, BLACK, (int(indicator_x), int(indicator_y)), 7, 0)
        pygame.draw.circle(surface, WHITE, (int(indicator_x), int(indicator_y)), 5, 2)

        slider_indicator_y = self.val_slider_rect.y + (1 - self.value) * self.val_slider_rect.height
        pygame.draw.line(surface, WHITE, (self.val_slider_rect.left - 2, slider_indicator_y), (self.val_slider_rect.right + 2, slider_indicator_y), 3)

class ScrollablePane:
    def __init__(self, viewport_rect):
        self.viewport_rect = viewport_rect
        self.canvas = None
        self.scroll_y = 0
        self.content_height = 0
        self.max_scroll = 0
        self.scrollbar_width = 15
        self.thumb_height = 0
        self.thumb_rect = pygame.Rect(0,0,0,0)
        self.scrollbar_bg_rect = pygame.Rect(0,0,0,0)
        self.is_dragging_thumb = False
        self.mouse_y_offset = 0

    def update_content_height(self, height):
        if self.content_height == height:
            return
        self.content_height = height
        self.canvas = pygame.Surface((self.viewport_rect.width, self.content_height), pygame.SRCALPHA)
        self.max_scroll = max(0, self.content_height - self.viewport_rect.height)
        self.scroll_y = min(self.scroll_y, self.max_scroll)
        
        self.scrollbar_bg_rect = pygame.Rect(
            self.viewport_rect.right - self.scrollbar_width - 2,
            self.viewport_rect.top + 2,
            self.scrollbar_width,
            self.viewport_rect.height - 4
        )
        if self.content_height > self.viewport_rect.height:
            self.thumb_height = (self.viewport_rect.height / self.content_height) * self.scrollbar_bg_rect.height
            self.thumb_height = max(20, self.thumb_height) # Minimum thumb height
        else:
            self.thumb_height = self.scrollbar_bg_rect.height

    def handle_event(self, event, mouse_pos):
        if not self.max_scroll > 0: return False

        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1 and self.thumb_rect.collidepoint(mouse_pos):
                self.is_dragging_thumb = True
                self.mouse_y_offset = mouse_pos[1] - self.thumb_rect.y
                return True
            elif event.button == 4 and self.viewport_rect.collidepoint(mouse_pos): # Scroll Up
                self.scroll_y = max(0, self.scroll_y - 30)
                return True
            elif event.button == 5 and self.viewport_rect.collidepoint(mouse_pos): # Scroll Down
                self.scroll_y = min(self.max_scroll, self.scroll_y + 30)
                return True
        elif event.type == pygame.MOUSEBUTTONUP:
            if event.button == 1:
                self.is_dragging_thumb = False
        elif event.type == pygame.MOUSEMOTION:
            if self.is_dragging_thumb:
                mouse_y_on_bar = mouse_pos[1] - self.scrollbar_bg_rect.y
                scroll_ratio = (mouse_y_on_bar - self.mouse_y_offset) / (self.scrollbar_bg_rect.height - self.thumb_height) if (self.scrollbar_bg_rect.height - self.thumb_height) > 0 else 0
                self.scroll_y = scroll_ratio * self.max_scroll
                self.scroll_y = max(0, min(self.max_scroll, self.scroll_y))
                return True
        return False
    
    def draw(self, target_surface):
        if self.canvas:
            target_surface.blit(self.canvas, self.viewport_rect.topleft, (0, self.scroll_y, *self.viewport_rect.size))

        if self.max_scroll > 0:
            pygame.draw.rect(target_surface, UI_COLORS['scrollbar_bg'], self.scrollbar_bg_rect, border_radius=8)
            
            thumb_y_ratio = self.scroll_y / self.max_scroll if self.max_scroll > 0 else 0
            thumb_y = self.scrollbar_bg_rect.y + thumb_y_ratio * (self.scrollbar_bg_rect.height - self.thumb_height)
            self.thumb_rect = pygame.Rect(self.scrollbar_bg_rect.x, thumb_y, self.scrollbar_bg_rect.width, self.thumb_height)
            pygame.draw.rect(target_surface, UI_COLORS['scrollbar_thumb'], self.thumb_rect, border_radius=8)

class DraggableElement:
    """Base class for all draggable elements on the screen."""
    screen_bounds = None  # Set by WallpaperScene
    
    def __init__(self, pos, element_type="base"):
        # Current visual state
        self.pos = list(pos)
        self.rotation = 0.0
        self.rect = pygame.Rect(self.pos, (50, 50))
        
        # --- SMOOTHING TARGETS ---
        self.target_pos = list(pos)
        self.target_rotation = 0.0
        self.target_size = list(self.rect.size)
        self.smoothing_factor = 0.25
        self.clamp_to_screen = True 

        self.element_type = element_type
        self.dragging, self.resizing, self.rotating = False, False, False
        
        # Resize variables
        self.resize_start_center = (0, 0)
        
        self.handle_size = 12
        self.surface = None
        self.id = id(self)
        self.rotation_offset_rad = 0
        self.shadow_surface = None
        self.z_layer = 0
        
        # --- OPTIMIZATION: Cache for rotated surfaces ---
        self.last_rendered_rotation = None
        self.cached_rotated_surface = None
        self.cached_rotated_rect = None
        self.last_rendered_shadow_rotation = None
        self.cached_rotated_shadow = None
        self.cached_rotated_shadow_rect = None


    @property
    def rotated_corners(self):
        center = self.rect.center
        half_w, half_h = self.rect.width / 2, self.rect.height / 2
        local_corners = [(-half_w, -half_h), (half_w, -half_h), (half_w, half_h), (-half_w, half_h)]
        rad = math.radians(self.rotation)
        cos_a, sin_a = math.cos(rad), math.sin(rad)
        rotated_points = []
        for x, y in local_corners:
            rotated_x = x * cos_a - y * sin_a
            rotated_y = x * sin_a + y * cos_a
            rotated_points.append((center[0] + rotated_x, center[1] + rotated_y))
        return rotated_points

    @property
    def rotate_handle_rect(self):
        pos = self.rotated_corners[1] 
        return pygame.Rect(pos[0] - self.handle_size // 2, pos[1] - self.handle_size // 2, self.handle_size, self.handle_size)

    @property
    def resize_handle_rect(self):
        pos = self.rotated_corners[2]
        return pygame.Rect(pos[0] - self.handle_size // 2, pos[1] - self.handle_size // 2, self.handle_size, self.handle_size)

    def _point_in_bounds(self, point):
        corners = self.rotated_corners
        px, py = point
        # A simple bounding box check is faster for non-rotated rectangles
        if self.rotation % 360 == 0:
            return self.rect.collidepoint(point)
        
        # Precise check for rotated rectangles
        signs = []
        for i in range(4):
            p1 = corners[i]
            p2 = corners[(i + 1) % 4]
            vx, vy = p2[0] - p1[0], p2[1] - p1[1]
            qx, qy = px - p1[0], py - p1[1]
            cross_z = vx * qy - vy * qx
            signs.append(cross_z >= 0)
        return all(s == signs[0] for s in signs)

    def handle_event(self, event, mouse_pos):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rotate_handle_rect.collidepoint(mouse_pos):
                self.rotating = True
                center_x, center_y = self.rect.center
                mouse_angle_rad = math.atan2(mouse_pos[1] - center_y, mouse_pos[0] - center_x)
                self.rotation_offset_rad = mouse_angle_rad - math.radians(self.rotation)
                return True
            elif self.resize_handle_rect.collidepoint(mouse_pos):
                self.resizing = True
                # Store the center at the start of the resize
                self.resize_start_center = self.rect.center
                return True
            elif self._point_in_bounds(mouse_pos):
                self.dragging = True
                self.offset_x = self.pos[0] - mouse_pos[0]
                self.offset_y = self.pos[1] - mouse_pos[1]
                return True
        
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            # --- SMOOTHING: Snap to target on release ---
            if self.resizing:
                self.rect.size = tuple(map(int, self.target_size))
                # Explicitly update pos to match the resized center
                self.pos[0] = self.target_pos[0]
                self.pos[1] = self.target_pos[1]
                self.rect.topleft = (int(self.pos[0]), int(self.pos[1]))
                self.render(new_size=self.rect.size, quality='high')
                
            if self.dragging:
                self.pos = list(self.target_pos)
                self.rect.topleft = (int(self.pos[0]), int(self.pos[1]))
            if self.rotating:
                self.rotation = self.target_rotation
            self.dragging = self.resizing = self.rotating = False
        
        elif event.type == pygame.MOUSEMOTION:
            if self.dragging:
                self.target_pos = [mouse_pos[0] + self.offset_x, mouse_pos[1] + self.offset_y]
                
            elif self.resizing:
                # --- FIXED: Scale from Center Logic ---
                # 1. Calculate the vector from the specific resize anchor (center) to mouse
                cx, cy = self.resize_start_center
                dx = mouse_pos[0] - cx
                dy = mouse_pos[1] - cy
                
                # 2. Un-rotate this vector to align with the element's local axes
                rad = math.radians(-self.rotation)
                cos_a, sin_a = math.cos(rad), math.sin(rad)
                local_dx = dx * cos_a - dy * sin_a
                local_dy = dx * sin_a + dy * cos_a
                
                # 3. New size is double the distance from center (since we drag the corner)
                # Max(30, ...) ensures we don't invert or vanish
                new_w = max(30, abs(local_dx) * 2)
                new_h = max(30, abs(local_dy) * 2)
                
                self.target_size = [new_w, new_h]
                
                # 4. CRITICAL: Update target_pos to keep the center stationary
                # If we don't do this, the top-left stays fixed and the center moves, breaking the mouse tracking
                self.target_pos[0] = cx - new_w / 2
                self.target_pos[1] = cy - new_h / 2

            elif self.rotating:
                center_x, center_y = self.rect.center
                mouse_angle_rad = math.atan2(mouse_pos[1] - center_y, mouse_pos[0] - center_x)
                self.target_rotation = math.degrees(mouse_angle_rad - self.rotation_offset_rad)
        return False

    def draw(self, surface, is_active=False):
        # Update rect center based on current pos and size for correct rendering
        self.rect.topleft = (int(self.pos[0]), int(self.pos[1]))
        
        if isinstance(self, ImageElement) and self.settings.get('shadow_enabled') and self.shadow_surface:
            if self.rotation != self.last_rendered_shadow_rotation:
                shadow_offset_x = self.settings.get('shadow_offset_x', 3)
                shadow_offset_y = self.settings.get('shadow_offset_y', 3)
                rad = math.radians(self.rotation)
                cos_a, sin_a = math.cos(rad), math.sin(rad)
                rotated_offset_x = shadow_offset_x * cos_a - shadow_offset_y * sin_a
                rotated_offset_y = shadow_offset_x * sin_a + shadow_offset_y * cos_a
                self.cached_rotated_shadow = pygame.transform.rotate(self.shadow_surface, -self.rotation)
                self.cached_rotated_shadow_rect = self.cached_rotated_shadow.get_rect(center=self.rect.center)
                self.cached_rotated_shadow_rect.x += rotated_offset_x
                self.cached_rotated_shadow_rect.y += rotated_offset_y
                self.last_rendered_shadow_rotation = self.rotation
            surface.blit(self.cached_rotated_shadow, self.cached_rotated_shadow_rect)

        if self.surface:
            if self.rotation != self.last_rendered_rotation:
                if self.rotation % 360 == 0:
                    self.cached_rotated_surface = self.surface
                else:
                    self.cached_rotated_surface = pygame.transform.rotate(self.surface, -self.rotation)
                self.cached_rotated_rect = self.cached_rotated_surface.get_rect(center=self.rect.center)
                self.last_rendered_rotation = self.rotation
            
            self.cached_rotated_rect.center = self.rect.center
            surface.blit(self.cached_rotated_surface, self.cached_rotated_rect)
        
        if is_active:
            rotated_points = self.rotated_corners
            pygame.draw.polygon(surface, SELECTION_GOLD, rotated_points, 3)
            pygame.draw.rect(surface, (80, 150, 255), self.resize_handle_rect)
            pygame.draw.rect(surface, (40, 100, 200), self.resize_handle_rect, 2)
            rot_rect = self.rotate_handle_rect
            pygame.draw.circle(surface, (255, 80, 80), rot_rect.center, self.handle_size // 2)
            pygame.draw.circle(surface, (200, 40, 40), rot_rect.center, self.handle_size // 2, 2)

    def update(self, dt):
        # Direct update - no smoothing for instant response
        
        # Position
        self.pos = list(self.target_pos)
        
        # Screen clamping (keep element somewhat on screen)
        if self.clamp_to_screen and DraggableElement.screen_bounds and not self.resizing:
            w, h = DraggableElement.screen_bounds
            margin = 50
            # Clamp current pos
            if not self.dragging:
                 self.pos[0] = max(-self.rect.width + margin, min(w - margin, self.pos[0]))
                 self.pos[1] = max(-self.rect.height + margin, min(h - margin, self.pos[1]))
            # Sync target to clamped
            self.target_pos = list(self.pos)
            
        # Sync rect position immediately to ensure size calculations below have the correct origin
        self.rect.topleft = (int(self.pos[0]), int(self.pos[1]))
        
        # Rotation
        self.rotation = self.target_rotation
        
        # Size
        current_w, current_h = self.rect.size
        # We want to use the target size directly, but keep the integer casting clean
        new_w, new_h = self.target_size
        new_size_rounded = (int(new_w), int(new_h))

        # Apply size
        if self.rect.size != new_size_rounded:
            old_center = self.rect.center
            self.rect.size = new_size_rounded
            
            # If we are just updating size (not resizing actively by mouse), keep center fixed
            if not self.resizing and not self.dragging:
                self.rect.center = old_center
                self.pos = list(self.rect.topleft)

            self.last_rendered_rotation = None # Invalidate cache
            # Always render on size change
            self.render(new_size=self.rect.size, quality='low' if self.resizing else 'high')



    def render(self, new_size=None, quality='high'): 
        self.last_rendered_rotation = None
        pass

    def to_dict(self):
        return {'element_type': self.element_type, 'pos': self.pos, 'rotation': self.rotation, 'id': self.id, 'z_layer': self.z_layer}

    def update_setting(self, key, value):
        if hasattr(self, 'settings') and self.settings.get(key) != value:
            self.settings[key] = value; self.render()
            
class DraggableText(DraggableElement):
    def __init__(self, text, pos, font_name, initial_height=50, is_editable=False, element_type="text"):
        super().__init__(pos, element_type)
        self.text = text
        self.is_editable = is_editable
        self.settings = {
            "font_name": font_name, "point_size": max(8, int(initial_height * 0.8)), 
            "color1": WHITE, "shadow_enabled": True, "shadow_color": BLACK,
            "shadow_dist_x": 2, "shadow_dist_y": 2, "border_enabled": False,
            "border_color": BLACK, "border_width": 2, "size": None 
        }
        self.render()

    def set_text(self, new_text):
        if self.text != new_text: self.text = new_text; self.render()

    def render(self, new_size=None, quality='high'):
        # --- OPTIMIZATION: Force re-cache of rotated surface ---
        super().render(new_size, quality)

        if new_size:
            self.settings['point_size'] = max(8, int(new_size[1] * 0.8))
        point_size = self.settings.get('point_size', 30)
        font = get_font(self.settings['font_name'], point_size)
        w_extra = abs(self.settings['shadow_dist_x']) + (self.settings['border_width'] * 2 if self.settings['border_enabled'] else 0)
        h_extra = abs(self.settings['shadow_dist_y']) + (self.settings['border_width'] * 2 if self.settings['border_enabled'] else 0)
        text_surf = font.render(self.text, True, self.settings['color1'])
        base_size = (text_surf.get_width() + w_extra, text_surf.get_height() + h_extra)
        base_surface = pygame.Surface(base_size, pygame.SRCALPHA)
        base_pos = (
            max(0, -self.settings['shadow_dist_x']) + (self.settings['border_width'] if self.settings['border_enabled'] else 0),
            max(0, -self.settings['shadow_dist_y']) + (self.settings['border_width'] if self.settings['border_enabled'] else 0)
        )
        if self.settings['shadow_enabled']:
            shadow_surf = font.render(self.text, True, self.settings['shadow_color'])
            base_surface.blit(
                shadow_surf,
                (base_pos[0] + self.settings['shadow_dist_x'], base_pos[1] + self.settings['shadow_dist_y'])
            )
        if self.settings['border_enabled']:
            border_surf = font.render(self.text, True, self.settings['border_color'])
            w = self.settings['border_width']
            offsets = [(-w, -w), (0, -w), (w, -w), (-w, 0), (w, 0), (-w, w), (0, w), (w, w)]
            for dx, dy in offsets:
                base_surface.blit(border_surf, (base_pos[0] + dx, base_pos[1] + dy))
        base_surface.blit(text_surf, base_pos)
        self.surface = base_surface
        
        # After rendering, update rect and target_size to match new surface
        current_center = self.rect.center
        self.rect = self.surface.get_rect(center=current_center)
        if not self.resizing:
            self.target_size = self.rect.size
            
        self.settings['size'] = list(self.rect.size)
        
    def to_dict(self):
        data = super().to_dict()
        data.update({'text': self.text, 'settings': self.settings, 'is_editable': self.is_editable, 'height': self.rect.height})
        return data

class CustomClock(DraggableElement):
    def __init__(self, pos, size=200):
        super().__init__(pos, "custom_clock")
        self.settings = {
            "size": [size, size], "show_circle": True, "circle_style": 0, "circle_color": (200, 200, 200), "circle_shadow": True,
            "show_hands": True, "hand_style": 0, "hand_color_hr": WHITE, "hand_color_min": WHITE, "hand_color_sec": DANGER_COLOR, "hand_shadow": True,
            "show_numbers": True, "number_style": "Pixel", "number_color": WHITE, "shadow_color": BLACK
        }
        self.number_styles = FONT_NAMES + ["Roman", "Dash", "Dots", "Squares", "Cardinals", "Minimal", "None"]
        self.hand_style_names = ["Classic", "Triangle", "Lollipop", "Modern", "Blocky", "Balls", "Sword", "Arrow", "Tapered", "Hollow", "Kite", "Minimal"]
        self.circle_style_names = ["Thin", "Double", "Ticks", "Dotted", "Square", "Hexagon", "Octagon", "Gear", "Sunburst", "Triple", "Dashed", "None"]
        self.rect = pygame.Rect(pos, tuple(self.settings['size']))
        self.target_size = self.rect.size
        self.face_surface = None
        # --- OPTIMIZATION: Track last render time to avoid redrawing every frame ---
        self.last_render_time = None
        self.render()

    def update(self, dt):
        # --- ADDED: Call parent update for smooth movement/scaling ---
        super().update(dt)

    def render(self, new_size=None, quality='high'):
        # --- OPTIMIZATION: Force re-cache of rotated surface ---
        super().render(new_size, quality)

        # This method renders the static clock face (circle, numbers).
        # It's called only when settings change or resizing happens.
        if new_size:
            self.settings['size'] = list(new_size)
        
        size_w, size_h = map(int, self.settings['size'])
        if size_w < 1 or size_h < 1: return

        # Main surface for final composition in draw()
        self.surface = pygame.Surface((size_w, size_h), pygame.SRCALPHA) 
        # Surface for just the static parts
        self.face_surface = pygame.Surface((size_w, size_h), pygame.SRCALPHA)
        
        current_center = self.rect.center
        self.rect = self.surface.get_rect(center=current_center)
        if not self.resizing:
            self.target_size = self.rect.size
        
        center = (size_w // 2, size_h // 2)
        radius = min(size_w, size_h) // 2 - 5

        if self.settings['show_circle']:
            self._draw_circle(self.face_surface, center, radius)
        if self.settings['show_numbers']:
            self._draw_numbers(self.face_surface, center, radius)
        
        # --- OPTIMIZATION: Force a redraw of the hands after rendering static parts ---
        self.last_render_time = None
    
    def draw(self, surface, is_active=False):
        # --- OPTIMIZATION: Only redraw the clock hands once per second ---
        now = datetime.datetime.now()
        needs_redraw = self.last_render_time is None or now.second != self.last_render_time.second
        
        if needs_redraw:
            self.last_render_time = now
            # 1. Clear the main surface
            self.surface.fill((0, 0, 0, 0))
            
            # 2. Blit the pre-rendered static face
            if self.face_surface:
                self.surface.blit(self.face_surface, (0, 0))

            # 3. Draw the dynamic hands directly onto the main surface
            if self.settings['show_hands']:
                size_w, size_h = map(int, self.settings['size'])
                center = (size_w // 2, size_h // 2)
                radius = min(size_w, size_h) // 2 - 5
                self._draw_hands(self.surface, center, radius, now)
            
            # --- OPTIMIZATION: Force re-cache of rotated surface ---
            self.last_rendered_rotation = None

        # 4. Call the parent draw method to handle rotation, selection handles, etc.
        # This now just blits the cached surface 60 times/sec, but only updates it once/sec.
        super().draw(surface, is_active)


    def _draw_circle(self, surface, center, radius):
        style, color, shadow_color, shadow_offset = self.settings['circle_style'], self.settings['circle_color'], self.settings['shadow_color'], (3, 3)
        if style == 5: return
        if self.settings['circle_shadow']: self._draw_circle_shape(surface, (center[0] + shadow_offset[0], center[1] + shadow_offset[1]), radius, style, shadow_color)
        self._draw_circle_shape(surface, center, radius, style, color)

    def _draw_circle_shape(self, surface, at_pos, radius, style, color):
        if radius < 5: return
        if style == 0: pygame.draw.circle(surface, color, at_pos, radius, 4)
        elif style == 1: pygame.draw.circle(surface, color, at_pos, radius, 1); pygame.draw.circle(surface, color, at_pos, radius-4, 3)
        elif style == 2:
            for i in range(12):
                angle = math.radians(i * 30)
                outer = (at_pos[0] + radius * math.cos(angle), at_pos[1] + radius * math.sin(angle)); inner = (at_pos[0] + (radius - 8) * math.cos(angle), at_pos[1] + (radius - 8) * math.sin(angle))
                pygame.draw.line(surface, color, inner, outer, 5)
            pygame.draw.circle(surface, color, at_pos, radius - 8, 2)
        elif style == 3:
            for i in range(36):
                if i % 3 == 0: continue
                angle_rad = math.radians(i * 10)
                start_p = (at_pos[0] + radius * math.cos(angle_rad), at_pos[1] + radius * math.sin(angle_rad)); end_p = (at_pos[0] + (radius-5) * math.cos(angle_rad), at_pos[1] + (radius-5) * math.sin(angle_rad))
                pygame.draw.line(surface, color, start_p, end_p, 2)
        elif style == 4: pygame.draw.rect(surface, color, pygame.Rect(at_pos[0] - radius, at_pos[1] - radius, radius * 2, radius * 2), 3)
        elif style == 5:
            points = [(at_pos[0] + radius * math.cos(math.radians(i * 60 - 90)), at_pos[1] + radius * math.sin(math.radians(i * 60 - 90))) for i in range(6)]
            pygame.draw.polygon(surface, color, points, 3)
        elif style == 6:
            points = [(at_pos[0] + radius * math.cos(math.radians(i * 45 - 22.5)), at_pos[1] + radius * math.sin(math.radians(i * 45 - 22.5))) for i in range(8)]
            pygame.draw.polygon(surface, color, points, 3)
        elif style == 7:
            for i in range(12):
                angle = math.radians(i * 30)
                outer_r, inner_r = (radius, radius - 15) if i % 3 == 0 else (radius - 5, radius - 10)
                p1 = (at_pos[0] + outer_r * math.cos(angle - 0.1), at_pos[1] + outer_r * math.sin(angle - 0.1))
                p2 = (at_pos[0] + outer_r * math.cos(angle + 0.1), at_pos[1] + outer_r * math.sin(angle + 0.1))
                p3 = (at_pos[0] + inner_r * math.cos(angle + 0.05), at_pos[1] + inner_r * math.sin(angle + 0.05))
                p4 = (at_pos[0] + inner_r * math.cos(angle - 0.05), at_pos[1] + inner_r * math.sin(angle - 0.05))
                pygame.draw.polygon(surface, color, [p1, p2, p3, p4])
            pygame.draw.circle(surface, color, at_pos, radius - 12, 2)
        elif style == 8:
            for i in range(12):
                angle = math.radians(i * 30)
                pygame.draw.line(surface, color, at_pos, (at_pos[0] + radius * math.cos(angle), at_pos[1] + radius * math.sin(angle)), 2)
            pygame.draw.circle(surface, color, at_pos, radius - 20, 2)
        elif style == 9:
            pygame.draw.circle(surface, color, at_pos, radius, 2)
            pygame.draw.circle(surface, color, at_pos, radius - 8, 2)
            pygame.draw.circle(surface, color, at_pos, radius - 16, 1)
        elif style == 10:
            for i in range(36):
                angle = math.radians(i * 10)
                if i % 3 != 0:
                    start_p = (at_pos[0] + radius * math.cos(angle), at_pos[1] + radius * math.sin(angle))
                    end_p = (at_pos[0] + (radius - 8) * math.cos(angle), at_pos[1] + (radius - 8) * math.sin(angle))
                    pygame.draw.line(surface, color, start_p, end_p, 2)
    
    def _draw_hands(self, surface, center, radius, now):
        sec_angle = (now.second + now.microsecond/1000000) * 6; min_angle = (now.minute + now.second/60) * 6; hour_angle = (now.hour % 12 + now.minute/60) * 30
        angles = {'sec': sec_angle, 'min': min_angle, 'hour': hour_angle}; colors = {'sec': self.settings['hand_color_sec'], 'min': self.settings['hand_color_min'], 'hour': self.settings['hand_color_hr']}; lengths = {'sec': radius * 0.9, 'min': radius * 0.8, 'hour': radius * 0.55}
        if self.settings['hand_shadow']:
            for hand in ['hour', 'min', 'sec']: self._draw_hand_shape(surface, center, angles[hand], lengths[hand], hand, self.settings['shadow_color'], (3,3))
        for hand in ['hour', 'min', 'sec']: self._draw_hand_shape(surface, center, angles[hand], lengths[hand], hand, colors[hand], (0,0))
    
    def _draw_hand_shape(self, surface, center, angle, length, hand_type, color, offset):
        style = self.settings['hand_style']; c_off = (center[0] + offset[0], center[1] + offset[1]); rad_angle = math.radians(angle - 90); end_pos = (c_off[0] + length * math.cos(rad_angle), c_off[1] + length * math.sin(rad_angle))
        if style == 0: pygame.draw.line(surface, color, c_off, end_pos, {'hour': 6, 'min': 4, 'sec': 2}[hand_type])
        elif style == 1:
            width = {'hour': 12, 'min': 8, 'sec': 4}[hand_type]; p1 = end_pos; p2 = (c_off[0] + width * math.cos(rad_angle + math.pi/2), c_off[1] + width * math.sin(rad_angle + math.pi/2)); p3 = (c_off[0] + width * math.cos(rad_angle - math.pi/2), c_off[1] + width * math.sin(rad_angle - math.pi/2))
            pygame.draw.polygon(surface, color, [p1, p2, p3])
        elif style == 2:
            width = {'hour': 5, 'min': 3, 'sec': 1}[hand_type]; pygame.draw.line(surface, color, c_off, end_pos, width); pygame.draw.circle(surface, color, (int(end_pos[0]), int(end_pos[1])), width + 2); pygame.draw.circle(surface, color, c_off, width + 4, 0)
        elif style == 3:
            width = {'hour': 6, 'min': 4, 'sec': 2}[hand_type]; back_pos = (c_off[0] + 10 * math.cos(rad_angle + math.pi), c_off[1] + 10 * math.sin(rad_angle + math.pi)); pygame.draw.line(surface, color, back_pos, end_pos, width); pygame.draw.circle(surface, color, c_off, 4)
        elif style == 4:
            width = {'hour': 8, 'min': 8, 'sec': 4}[hand_type]
            if hand_type != 'sec':
                rect = pygame.Rect(0, 0, length, width); rect.center = (c_off[0] + length/2 * math.cos(rad_angle), c_off[1] + length/2 * math.sin(rad_angle)); points = [ (rect.left, rect.top), (rect.right, rect.top), (rect.right, rect.bottom), (rect.left, rect.bottom) ]; rotated_points = []
                for x, y in points: dx, dy = x - c_off[0], y - c_off[1]; rx = dx * math.cos(rad_angle) - dy * math.sin(rad_angle); ry = dx * math.sin(rad_angle) + dy * math.cos(rad_angle); rotated_points.append((c_off[0] + rx, c_off[1] + ry))
                pygame.draw.polygon(surface, color, rotated_points)
            else: pygame.draw.line(surface, color, c_off, end_pos, 2)
            pygame.draw.circle(surface, self.settings['shadow_color'], c_off, 3)
        elif style == 5: pygame.draw.circle(surface, color, (int(end_pos[0]), int(end_pos[1])), {'hour': 8, 'min': 6, 'sec': 3}[hand_type]); pygame.draw.circle(surface, color, c_off, 2)
        elif style == 6:
            w = {'hour': 10, 'min': 7, 'sec': 3}[hand_type]
            tip = end_pos
            mid = (c_off[0] + (length * 0.7) * math.cos(rad_angle), c_off[1] + (length * 0.7) * math.sin(rad_angle))
            p_l = (mid[0] + w * math.cos(rad_angle + math.pi/2), mid[1] + w * math.sin(rad_angle + math.pi/2))
            p_r = (mid[0] + w * math.cos(rad_angle - math.pi/2), mid[1] + w * math.sin(rad_angle - math.pi/2))
            pygame.draw.polygon(surface, color, [tip, p_l, c_off, p_r])
        elif style == 7:
            w = {'hour': 8, 'min': 6, 'sec': 2}[hand_type]
            arrow_len = w * 1.5
            p_l = (end_pos[0] + arrow_len * math.cos(rad_angle + 2.5), end_pos[1] + arrow_len * math.sin(rad_angle + 2.5))
            p_r = (end_pos[0] + arrow_len * math.cos(rad_angle - 2.5), end_pos[1] + arrow_len * math.sin(rad_angle - 2.5))
            pygame.draw.line(surface, color, c_off, end_pos, w // 2)
            pygame.draw.polygon(surface, color, [end_pos, p_l, p_r])
        elif style == 8:
            base_w, tip_w = ({'hour': 8, 'min': 6, 'sec': 2}[hand_type], 1)
            p1 = (c_off[0] + base_w * math.cos(rad_angle + math.pi/2), c_off[1] + base_w * math.sin(rad_angle + math.pi/2))
            p2 = (c_off[0] + base_w * math.cos(rad_angle - math.pi/2), c_off[1] + base_w * math.sin(rad_angle - math.pi/2))
            pygame.draw.polygon(surface, color, [p1, p2, end_pos])
        elif style == 9:
            w = {'hour': 5, 'min': 4, 'sec': 2}[hand_type]
            pygame.draw.line(surface, color, c_off, end_pos, w + 2)
            pygame.draw.line(surface, self.settings['shadow_color'], (c_off[0] + 1, c_off[1] + 1), (end_pos[0] + 1, end_pos[1] + 1), max(1, w - 1))
        elif style == 10:
            w = {'hour': 10, 'min': 7, 'sec': 3}[hand_type]
            mid = (c_off[0] + (length * 0.5) * math.cos(rad_angle), c_off[1] + (length * 0.5) * math.sin(rad_angle))
            p_l = (mid[0] + w * math.cos(rad_angle + math.pi/2), mid[1] + w * math.sin(rad_angle + math.pi/2))
            p_r = (mid[0] + w * math.cos(rad_angle - math.pi/2), mid[1] + w * math.sin(rad_angle - math.pi/2))
            pygame.draw.polygon(surface, color, [c_off, p_l, end_pos, p_r])
        elif style == 11:
            w = {'hour': 3, 'min': 2, 'sec': 1}[hand_type]
            pygame.draw.line(surface, color, c_off, end_pos, w)
    
    def _draw_numbers(self, surface, center, radius):
        style, color, num_radius = self.settings['number_style'], self.settings['number_color'], radius * 0.82
        if style == "None": return
        roman = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"]
        for i in range(1, 13):
            angle_rad = math.radians(i * 30 - 90)
            pos = (center[0] + num_radius * math.cos(angle_rad), center[1] + num_radius * math.sin(angle_rad))
            if style == "Dash":
                l, w = (10, 3) if i % 3 == 0 else (5, 1)
                start_pos = (center[0] + (radius-l) * math.cos(angle_rad), center[1] + (radius-l) * math.sin(angle_rad))
                end_pos = (center[0] + radius * math.cos(angle_rad), center[1] + radius * math.sin(angle_rad))
                pygame.draw.line(surface, color, start_pos, end_pos, w)
            elif style == "Roman":
                font = get_font("Pixel", max(10, int(radius / 5)))
                text_surf = font.render(roman[i-1], True, color)
                text_rect = text_surf.get_rect(center=pos)
                surface.blit(text_surf, text_rect)
            elif style == "Dots":
                dot_size = 6 if i % 3 == 0 else 3
                pygame.draw.circle(surface, color, (int(pos[0]), int(pos[1])), dot_size)
            elif style == "Squares":
                size = 8 if i % 3 == 0 else 4
                rect = pygame.Rect(0, 0, size, size)
                rect.center = pos
                pygame.draw.rect(surface, color, rect)
            elif style == "Cardinals":
                if i in [12, 3, 6, 9]:
                    font = get_font("Pixel", max(14, int(radius / 4)))
                    text_surf = font.render(str(i), True, color)
                    text_rect = text_surf.get_rect(center=pos)
                    surface.blit(text_surf, text_rect)
                else:
                    pygame.draw.circle(surface, color, (int(pos[0]), int(pos[1])), 3)
            elif style == "Minimal":
                if i in [12, 3, 6, 9]:
                    l = 12
                    start_pos = (center[0] + (radius-l) * math.cos(angle_rad), center[1] + (radius-l) * math.sin(angle_rad))
                    end_pos = (center[0] + radius * math.cos(angle_rad), center[1] + radius * math.sin(angle_rad))
                    pygame.draw.line(surface, color, start_pos, end_pos, 3)
            elif style in FONT_NAMES:
                font = get_font(style, max(12, int(radius / 4)))
                text_surf = font.render(str(i), True, color)
                text_rect = text_surf.get_rect(center=pos)
                surface.blit(text_surf, text_rect)
    
    def to_dict(self): data = super().to_dict(); data.update({'settings': self.settings}); return data

class ImageElement(DraggableElement):
    def __init__(self, pos, size=None, image_path=None):
        super().__init__(pos, "image")
        self.settings = {"size": list(size) if size else [200, 150], "image_path": image_path, "border_color": BLACK, "border_width": 0, "original_size": None, "fit_mode": "contain", "shadow_enabled": False, "shadow_color": BLACK, "shadow_offset_x": 3, "shadow_offset_y": 3}
        self.is_animated, self.raw_frames, self.scaled_frames, self.shadow_frames, self.frame_durations, self.current_frame_index, self.animation_timer, self.image_surface = False, [], [], [], [], 0, 0.0, None
        self.load_image()

    def load_image(self):
        path = self.settings.get("image_path"); self.is_animated = False; self.raw_frames.clear(); self.frame_durations.clear()
        if path and os.path.exists(path):
            is_gif = path.lower().endswith('.gif') and Image is not None
            if is_gif:
                try:
                    pil_img = Image.open(path); self.is_animated = pil_img.is_animated; self.settings["original_size"] = list(pil_img.size)
                    for frame in ImageSequence.Iterator(pil_img):
                        self.frame_durations.append(frame.info.get('duration', 100))
                        frame_image = frame.convert('RGBA'); pygame_frame = pygame.image.fromstring(frame_image.tobytes(), frame_image.size, frame_image.mode).convert_alpha()
                        self.raw_frames.append(pygame_frame)
                    if not self.raw_frames: self.is_animated = False
                except Exception as e: print(f"Error processing GIF {path}: {e}"); self.is_animated = False
            if not self.is_animated:
                try:
                    loaded_image = pygame.image.load(path)
                    self.image_surface = loaded_image.convert_alpha() if loaded_image.get_flags() & pygame.SRCALPHA or loaded_image.get_colorkey() else loaded_image.convert()
                    self.settings["original_size"] = list(self.image_surface.get_size())
                except pygame.error as e: print(f"Error loading image {path}: {e}"); self.image_surface = None; self.settings["original_size"] = None
        else: self.image_surface = None; self.settings["original_size"] = None
        
        # If size is default, set it to image's original size
        if self.settings["original_size"] and self.settings["size"] == [200, 150]: 
            self.settings["size"] = list(self.settings["original_size"])
        
        # Update rect and target size based on settings
        self.rect.size = self.settings["size"]
        self.target_size = self.rect.size
        
        self.render()

    def update(self, dt):
        # --- ADDED: Call parent update for smooth movement/scaling ---
        super().update(dt)
        
        # Keep existing animation logic
        if not self.is_animated or not self.scaled_frames: return
        self.animation_timer += dt
        if not self.frame_durations or self.current_frame_index >= len(self.frame_durations): return
        
        current_duration_ms = self.frame_durations[self.current_frame_index]
        if self.animation_timer >= current_duration_ms:
            self.animation_timer -= current_duration_ms
            self.current_frame_index = (self.current_frame_index + 1) % len(self.scaled_frames)
            self.surface = self.scaled_frames[self.current_frame_index]
            # --- OPTIMIZATION: Force re-cache of rotated surface ---
            self.last_rendered_rotation = None
            if self.shadow_frames: 
                self.shadow_surface = self.shadow_frames[self.current_frame_index]
                self.last_rendered_shadow_rotation = None
            
    def _calculate_scaled_size_and_position(self, container_size, image_size):
        container_w, container_h = container_size; image_w, image_h = image_size
        if image_w == 0 or image_h == 0: return (0,0), (0,0)
        if self.settings["fit_mode"] == "original": scaled_w, scaled_h = image_w, image_h
        elif self.settings["fit_mode"] == "stretch": scaled_w, scaled_h = container_w, container_h
        elif self.settings["fit_mode"] == "contain": scale = min(container_w / image_w, container_h / image_h); scaled_w, scaled_h = int(image_w * scale), int(image_h * scale)
        elif self.settings["fit_mode"] == "cover": scale = max(container_w / image_w, container_h / image_h); scaled_w, scaled_h = int(image_w * scale), int(image_h * scale)
        x = (container_w - scaled_w) // 2; y = (container_h - scaled_h) // 2
        return (scaled_w, scaled_h), (x, y)

    def render(self, new_size=None, quality='high'):
        # --- OPTIMIZATION: Force re-cache of rotated surface ---
        super().render(new_size, quality)

        if new_size: self.settings['size'] = list(new_size)
        size = tuple(map(int, self.settings['size']))
        if size[0] < 1 or size[1] < 1: return # Prevent rendering to zero-size surface
        
        # Don't update self.rect here, it's handled by smoothing in update()
        
        source_images = self.raw_frames if self.is_animated else [self.image_surface]
        self.scaled_frames.clear(); self.shadow_frames.clear()
        scale_func = pygame.transform.smoothscale if quality == 'high' else pygame.transform.scale
        
        for source_img in source_images:
            container_surface = pygame.Surface(size, pygame.SRCALPHA); shadow_container_surface = None
            original_img_size = self.settings["original_size"]
            if source_img and original_img_size:
                scaled_size, position = self._calculate_scaled_size_and_position(size, original_img_size)
                if scaled_size[0] > 0 and scaled_size[1] > 0:
                    scaled_img = scale_func(source_img, scaled_size); container_surface.blit(scaled_img, position)
                    if self.settings.get('shadow_enabled'):
                        shadow_container_surface = pygame.Surface(size, pygame.SRCALPHA); shadow_mask = pygame.mask.from_surface(scaled_img)
                        shadow_img = shadow_mask.to_surface(setcolor=self.settings['shadow_color'], unsetcolor=(0,0,0,0)); shadow_img.set_colorkey((0,0,0,0))
                        shadow_container_surface.blit(shadow_img, position)
            else:
                # Enhanced placeholder for missing/invalid images
                pygame.draw.rect(container_surface, (60, 60, 70, 200), (0, 0, *size), border_radius=8)
                pygame.draw.rect(container_surface, (90, 90, 100, 255), (0, 0, *size), 2, border_radius=8)
                if min(size) > 40:
                    font = get_font("Pixel", max(12, min(size) // 6))
                    text1 = font.render("No Image", True, (180, 180, 190))
                    container_surface.blit(text1, text1.get_rect(center=(size[0]//2, size[1]//2 - 10)))
                    small_font = get_font("Pixel", max(10, min(size) // 8))
                    text2 = small_font.render("Set path in Edit", True, (120, 120, 130))
                    container_surface.blit(text2, text2.get_rect(center=(size[0]//2, size[1]//2 + 12)))
                elif min(size) > 16:
                    font = get_font("Pixel", min(size) // 3)
                    text = font.render("?", True, (150, 150, 160))
                    container_surface.blit(text, text.get_rect(center=(size[0]//2, size[1]//2)))
            if self.settings['border_width'] > 0: pygame.draw.rect(container_surface, (*self.settings['border_color'], 255), container_surface.get_rect(), self.settings['border_width'])
            self.scaled_frames.append(container_surface); self.shadow_frames.append(shadow_container_surface)
        
        if self.scaled_frames: 
            self.current_frame_index = min(self.current_frame_index, len(self.scaled_frames) - 1)
            self.animation_timer = 0
            self.surface = self.scaled_frames[self.current_frame_index]
            self.shadow_surface = self.shadow_frames[self.current_frame_index]
        else: 
            self.surface = None
            self.shadow_surface = None
            
    def to_dict(self): data = super().to_dict(); data.update({'settings': self.settings}); return data

# -----------------------------------------------------------------------------
# --- PRESET MANAGER CLASS ---
# -----------------------------------------------------------------------------
import base64
import zlib

USER_DIR = os.path.expanduser("~")
PRESETS_DIR = os.path.join(USER_DIR, "Documents", "Fortiori Wallpapers")

class PresetManager:
    def __init__(self):
        os.makedirs(PRESETS_DIR, exist_ok=True)
    
    def get_presets_dir(self):
        return PRESETS_DIR
    
    def list_presets(self):
        if not os.path.exists(PRESETS_DIR):
            return []
        files = [f for f in os.listdir(PRESETS_DIR) if f.endswith('.fw')]
        files.sort(key=lambda f: os.path.getmtime(os.path.join(PRESETS_DIR, f)), reverse=True)
        return files
    
    def save_preset(self, name, scene, thumbnail_surface=None):
        filepath = os.path.join(PRESETS_DIR, f"{name}.fw")
        
        settings = {
            'version': 1,
            'name': name,
            'elements': [elem.to_dict() for elem in scene.elements],
            'hidden_elements': [elem.to_dict() for elem in scene.hidden_elements],
            'sim_state': {
                'is_day_cycle_on': scene.sim_is_day_cycle_on,
                'sky_preset_index': scene.sim_sky_preset_index,
                'time_format_index': scene.time_format_index,
                'date_format_index': scene.date_format_index,
                'is_land_visible': scene.sim_is_land_visible,
                'is_boss_mode': scene.sim_is_boss_mode,
                'cloud_amount': scene.background.cloud_amount,
                'rain_amount': scene.background.rain_amount,
                'snow_amount': scene.background.snow_amount,
                'cloud_speed': scene.background.cloud_speed,
                'rain_speed': scene.background.rain_speed,
                'snow_speed': scene.background.snow_speed,
                'rain_color': scene.background.rain_color,
                'rain_min_width': scene.background.rain_min_width,
                'rain_max_width': scene.background.rain_max_width,
                'silhouette_theme_name': scene.silhouette_theme_name,
                'color_scheme_theme_name': scene.color_scheme_theme_name,
                'wallpaper_enable_scrolling': game_settings.get('wallpaper_enable_scrolling', True),
                'wallpaper_enable_theme_effects': game_settings.get('wallpaper_enable_theme_effects', True),
                'wallpaper_enable_birds': game_settings.get('wallpaper_enable_birds', True),
                'sync_to_system_clock': scene.sync_to_system_clock,
                'day_cycle_duration': scene.day_cycle_duration,
                'night_cycle_duration': scene.night_cycle_duration,
            },
            'background': {'landscape_layers': scene.background.landscape_layers},
            'embedded_images': {}
        }
        
        for elem_list in [settings['elements'], settings['hidden_elements']]:
            for elem in elem_list:
                if elem.get('element_type') == 'image':
                    img_path = elem.get('settings', {}).get('image_path')
                    if img_path and os.path.exists(img_path):
                        try:
                            with open(img_path, 'rb') as f:
                                img_data = f.read()
                            compressed = zlib.compress(img_data, 9)
                            encoded = base64.b64encode(compressed).decode('ascii')
                            key = os.path.basename(img_path)
                            settings['embedded_images'][key] = encoded
                            elem['settings']['embedded_image_key'] = key
                        except Exception as e:
                            print(f"Could not embed image {img_path}: {e}")
        
        try:
            with open(filepath, 'w') as f:
                json.dump(settings, f, indent=2)
            print(f"Preset saved: {filepath}")
            return True
        except Exception as e:
            print(f"Error saving preset: {e}")
            return False
    
    def load_preset(self, filepath, scene):
        try:
            with open(filepath, 'r') as f:
                settings = json.load(f)
            
            embedded = settings.get('embedded_images', {})
            temp_dir = os.path.join(PRESETS_DIR, '.temp_images')
            os.makedirs(temp_dir, exist_ok=True)
            
            for key, encoded in embedded.items():
                try:
                    compressed = base64.b64decode(encoded)
                    img_data = zlib.decompress(compressed)
                    temp_path = os.path.join(temp_dir, key)
                    with open(temp_path, 'wb') as f:
                        f.write(img_data)
                except Exception as e:
                    print(f"Could not extract embedded image {key}: {e}")
            
            for elem_list in [settings.get('elements', []), settings.get('hidden_elements', [])]:
                for elem in elem_list:
                    if elem.get('element_type') == 'image':
                        emb_key = elem.get('settings', {}).get('embedded_image_key')
                        if emb_key:
                            elem['settings']['image_path'] = os.path.join(temp_dir, emb_key)
            
            loaded_layers = settings.get('background', {}).get('landscape_layers')
            sim = settings.get('sim_state', {})
            
            scene.silhouette_theme_name = sim.get('silhouette_theme_name', THEMES[0])
            scene.color_scheme_theme_name = sim.get('color_scheme_theme_name', THEMES[0])
            game_settings['wallpaper_enable_scrolling'] = sim.get('wallpaper_enable_scrolling', True)
            game_settings['wallpaper_enable_theme_effects'] = sim.get('wallpaper_enable_theme_effects', True)
            game_settings['wallpaper_enable_birds'] = sim.get('wallpaper_enable_birds', True)
            scene.sync_to_system_clock = sim.get('sync_to_system_clock', False)
            scene.day_cycle_duration = sim.get('day_cycle_duration', 120)
            scene.night_cycle_duration = sim.get('night_cycle_duration', 120)
            
            game_settings['active_theme'] = scene.color_scheme_theme_name
            scene.background = SkyBackground(scene.width, scene.height, landscape_layers=loaded_layers)
            
            if not loaded_layers:
                scene.background.theme_name = scene.silhouette_theme_name
                scene.background.theme = THEME_DATA.get(scene.silhouette_theme_name, THEME_DATA['Royal'])
                scene.background.regenerate_landscape()
            
            scene.background.theme_name = scene.color_scheme_theme_name
            scene.background.theme = THEME_DATA.get(scene.color_scheme_theme_name, THEME_DATA['Royal'])
            
            scene.elements = [scene.create_element_from_dict(d) for d in settings.get('elements', []) if d]
            scene.hidden_elements = [scene.create_element_from_dict(d) for d in settings.get('hidden_elements', []) if d]
            
            scene.sim_is_day_cycle_on = sim.get('is_day_cycle_on', True)
            scene.sim_sky_preset_index = sim.get('sky_preset_index', 0)
            scene.time_format_index = sim.get('time_format_index', 0)
            scene.date_format_index = sim.get('date_format_index', 0)
            scene.sim_is_land_visible = sim.get('is_land_visible', True)
            scene.sim_is_boss_mode = sim.get('is_boss_mode', False)
            scene.background.cloud_amount = sim.get('cloud_amount', 100)
            scene.background.rain_amount = sim.get('rain_amount', 0)
            scene.background.snow_amount = sim.get('snow_amount', 0)
            scene.background.cloud_speed = sim.get('cloud_speed', 100)
            scene.background.rain_speed = sim.get('rain_speed', 100)
            scene.background.snow_speed = sim.get('snow_speed', 100)
            
            print(f"Preset loaded: {filepath}")
            return True
        except Exception as e:
            print(f"Error loading preset: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def delete_preset(self, name):
        filepath = os.path.join(PRESETS_DIR, f"{name}.fw")
        if os.path.exists(filepath):
            try:
                os.remove(filepath)
                print(f"Preset deleted: {name}")
                return True
            except Exception as e:
                print(f"Error deleting preset: {e}")
        return False
    
    def rename_preset(self, old_name, new_name):
        old_path = os.path.join(PRESETS_DIR, f"{old_name}.fw")
        new_path = os.path.join(PRESETS_DIR, f"{new_name}.fw")
        if os.path.exists(old_path) and not os.path.exists(new_path):
            try:
                os.rename(old_path, new_path)
                print(f"Preset renamed: {old_name} -> {new_name}")
                return True
            except Exception as e:
                print(f"Error renaming preset: {e}")
        return False

# -----------------------------------------------------------------------------
# --- MAIN WALLPAPER SCENE ---
# -----------------------------------------------------------------------------
class WallpaperScene:
    # --- MODIFIED: Constructor no longer needs font or resource path arguments ---
    def __init__(self, width, height):
        self.width, self.height = width, height
        self.background = SkyBackground(width, height)
        self.preset_manager = PresetManager()
        self.current_preset_filename = None
        DraggableElement.screen_bounds = (width, height)  # For screen clamping
        self.elements, self.hidden_elements, self.active_element = [], [], None
        self.last_click_time, self.last_clicked_element_id, self.double_click_speed = 0, None, 300
        self.ui_panel_rect, self.ui_visible, self.active_tab, self.color_target, self.color_sub_target = pygame.Rect(self.width - 440, 20, 420, self.height - 40), True, "Edit", 'element', None
        self.scroll_panes = {tab: ScrollablePane(pygame.Rect(0,0,0,0)) for tab in ["Edit", "Add", "Env", "Effects", "Hidden"]}
        self.sim_turn_count, self.sim_is_day_cycle_on = 0.0, True
        self.sim_is_boss_mode, self.sim_is_chill_mode = False, False
        self.sim_effect_intensity_score = 1000
        self.sky_presets = ['clear', 'cloudy', 'overcast', 'rainy', 'stormy', 'winter']
        self.sim_sky_preset_index = 0
        self.time_formats = ["%H:%M:%S", "%H:%M", "%I:%M:%S %p", "%I:%M %p"]
        self.time_format_index = 0
        self.date_formats = ["%A, %B %d, %Y", "%Y-%m-%d", "%m/%d/%Y", "%B %d"]
        self.date_format_index = 0
        self.sim_is_land_visible = True
        self.stored_land_layers = None
        self.sync_to_system_clock = False
        self.day_cycle_duration = 120
        self.night_cycle_duration = 120
        self.silhouette_theme_name = THEMES[0]
        self.color_scheme_theme_name = THEMES[0]
        # --- PERFORMANCE: Dirty flags to reduce redundant draws ---
        self._ui_dirty = True
        self._elements_dirty = True
        self._last_active_tab = None
        self._last_element_count = 0
        self._init_ui_elements()
        self.load_settings()

    def _init_ui_elements(self):
        font, small_font = get_font("Pixel", 24), get_font("Pixel", 18)
        self.ui_elements = {
            'save_btn': Button(0,0,100,45,"Save",font), 'load_btn': Button(0,0,100,45,"Load",font),
            'back_to_menu_btn': Button(0,0,100,45,"Back",font), 'hide_ui_btn': Button(0,0,45,45,"X",font),
            'tab_edit': Button(0,0,70,45,"Edit",small_font), 'tab_add': Button(0,0,70,45,"Add",small_font), 'tab_env': Button(0,0,70,45,"Env",small_font),
            'tab_effects': Button(0,0,78,45,"Effect",small_font), 'tab_hidden': Button(0,0,78,45,"Hidden",small_font),
            'color_picker': ColorPicker(0,0,radius=80), 
            'hide_element_btn': Button(0,0,170,40,"Hide Element",font),
            'delete_element_btn': Button(0,0,170,40,"Delete Element",font), 
            'layer_front_btn': Button(0,0,170,40,"To Front",font), 
            'layer_back_btn': Button(0,0,170,40,"To Back",font),
            'font_style_btn': Button(0,0,300,40,"Font Style",font), 
            'time_format_btn': Button(0,0,300,40,"Time Format",font),
            'date_format_btn': Button(0,0,300,40,"Date Format",font), 
            'toggle_border_btn': Button(0,0,170,40,"Toggle Border",font),
            'toggle_shadow_btn': Button(0,0,170,40,"Toggle Shadow",font), 
            'set_text_color_btn': Button(0,0,120,40,"Text",font),
            'set_border_color_btn': Button(0,0,120,40,"Border",font), 
            'set_shadow_color_btn': Button(0,0,120,40,"Shadow",font),
            'shadow_x_slider': Slider(0,0,150,10,-10,10,2,small_font), 'shadow_y_slider': Slider(0,0,150,10,-10,10,2,small_font),
            'border_w_slider': Slider(0,0,150,10,0,10,0,small_font), 'text_input': TextInput(0,0,360,40,"",small_font),
            'set_img_btn': Button(0,0,300,40,"Set Image",font), 
            'cycle_fit_mode_btn': Button(0,0,300,40,"Fit Mode",font),
            'reset_to_original_btn': Button(0,0,300,40,"Reset to Original Size",font), 
            'toggle_img_shadow_btn': Button(0,0,170,40,"Toggle Shadow",font),
            'set_img_shadow_color_btn': Button(0,0,120,40,"Shadow",font), 
            'img_shadow_x_slider': Slider(0,0,150,10,-10,10,3,small_font),
            'img_shadow_y_slider': Slider(0,0,150,10,-10,10,3,small_font), 
            'toggle_clock_circle_btn': Button(0,0,115,40,"Frame",font),
            'toggle_clock_hands_btn': Button(0,0,115,40,"Hands",font), 
            'toggle_clock_numbers_btn': Button(0,0,115,40,"Numbers",font),
            'cycle_circle_style_btn': Button(0,0,170,40,"Frame Style",font), 
            'cycle_hand_style_btn': Button(0,0,170,40,"Hand Style",font),
            'cycle_number_style_btn': Button(0,0,180,40,"Number Style",font), 
            'toggle_circle_shadow_btn': Button(0,0,170,40,"Frame Shadow",font),
            'toggle_hand_shadow_btn': Button(0,0,170,40,"Hand Shadow",font), 
            'set_circle_color_btn': Button(0,0,80,35,"Frame",small_font),
            'set_hand_hr_color_btn': Button(0,0,80,35,"Hour",small_font), 
            'set_hand_min_color_btn': Button(0,0,80,35,"Min",small_font),
            'set_hand_sec_color_btn': Button(0,0,80,35,"Sec",small_font), 
            'set_num_color_btn': Button(0,0,80,35,"Nums",small_font),
            'add_digital_time_btn': Button(0,0,300,45,"Add Digital Time",font), 
            'add_date_btn': Button(0,0,300,45,"Add Date",font),
            'add_analog_clock_btn': Button(0,0,300,45,"Add Analog Clock",font), 
            'add_image_btn': Button(0,0,300,45,"Add Image Box",font),
            'add_text_btn': Button(0,0,300,45,"Add Custom Text",font), 
            'toggle_day_cycle_btn': Button(0,0,300,40,"Toggle Day/Night Cycle",small_font),
            'toggle_boss_mode_btn': Button(0,0,300,40,"Toggle Boss Mode",small_font),
            'cycle_sky_btn': Button(0,0,300,40,"Cycle Sky",small_font),
            'gen_land_btn': Button(0,0,300,40,"Generate New Land",small_font), 
            'toggle_land_btn': Button(0,0,300,40,"Toggle Land",small_font),
            'cycle_silhouette_btn': Button(0,0,300,40,"Silhouette Theme",small_font),
            'cycle_color_scheme_btn': Button(0,0,300,40,"Color Scheme",small_font),
            'set_dawn_btn': Button(0,0,170,40,"Dawn",font), 
            'set_day_btn': Button(0,0,170,40,"Day",font),
            'set_dusk_btn': Button(0,0,170,40,"Dusk",font), 
            'set_night_btn': Button(0,0,170,40,"Night",font),
            'cloud_slider': Slider(0,0,250,15,0,100,100,small_font), 'rain_slider': Slider(0,0,250,15,0,100,0,small_font),
            'snow_slider': Slider(0,0,250,15,0,100,0,small_font), 'cloud_speed_slider': Slider(0,0,250,15,0,300,100,small_font),
            'rain_speed_slider': Slider(0,0,250,15,0,300,100,small_font), 'snow_speed_slider': Slider(0,0,250,15,0,300,100,small_font),
            'rain_color_picker': ColorPicker(0, 0, radius=60),
            'set_rain_color_btn': Button(0,0,140,40,"Rain Color",font),
            'rain_min_width_slider': Slider(0,0,150,10,1,10,1,small_font),
            'rain_max_width_slider': Slider(0,0,150,10,1,10,2,small_font),
            
            'toggle_scrolling_btn': Button(0,0,300,40,"Toggle Scrolling",small_font),
            'toggle_theme_effects_btn': Button(0,0,300,40,"Toggle Theme Effects",small_font),
            
            'toggle_birds_btn': Button(0,0,300,40,"Toggle Birds",small_font),
            
            'toggle_sync_clock_btn': Button(0,0,300,40,"Sync to System Clock",small_font),
            'day_cycle_duration_slider': Slider(0,0,200,12,10,600,120,small_font),
            'night_cycle_duration_slider': Slider(0,0,200,12,10,600,120,small_font),
        }

    def save_settings(self):
        settings = {
            'elements': [elem.to_dict() for elem in self.elements],
            'hidden_elements': [elem.to_dict() for elem in self.hidden_elements],
            'sim_state': {
                'is_day_cycle_on': self.sim_is_day_cycle_on, 'sky_preset_index': self.sim_sky_preset_index,
                'time_format_index': self.time_format_index, 'date_format_index': self.date_format_index,
                'is_land_visible': self.sim_is_land_visible,
                'is_boss_mode': self.sim_is_boss_mode,
                'cloud_amount': self.background.cloud_amount, 'rain_amount': self.background.rain_amount, 
                'snow_amount': self.background.snow_amount, 'cloud_speed': self.background.cloud_speed, 
                'rain_speed': self.background.rain_speed, 'snow_speed': self.background.snow_speed,
                'rain_color': self.background.rain_color,
                'rain_min_width': self.background.rain_min_width,
                'rain_max_width': self.background.rain_max_width,
                'silhouette_theme_name': self.silhouette_theme_name,
                'color_scheme_theme_name': self.color_scheme_theme_name,
                # --- ADDED NEW SETTINGS ---
                'wallpaper_enable_scrolling': game_settings.get('wallpaper_enable_scrolling', True),
                'wallpaper_enable_theme_effects': game_settings.get('wallpaper_enable_theme_effects', True),
                'wallpaper_enable_birds': game_settings.get('wallpaper_enable_birds', True),
                'sync_to_system_clock': self.sync_to_system_clock,
                'day_cycle_duration': self.day_cycle_duration,
                'night_cycle_duration': self.night_cycle_duration,
            },
            'background': {'landscape_layers': self.background.landscape_layers}
        }
        try:
            with open('wallpaper_settings.json', 'w') as f: json.dump(settings, f, indent=4)
            print("Settings saved.")
        except IOError as e: print(f"Error saving settings: {e}")

    def load_settings(self):
        try:
            with open('wallpaper_settings.json', 'r') as f: settings = json.load(f)
            
            loaded_layers = settings.get('background', {}).get('landscape_layers')
            
            sim = settings.get('sim_state', {})
            self.silhouette_theme_name = sim.get('silhouette_theme_name', THEMES[0])
            self.color_scheme_theme_name = sim.get('color_scheme_theme_name', THEMES[0])

            # --- ADDED: Load toggles into global game_settings BEFORE creating background ---
            game_settings['wallpaper_enable_scrolling'] = sim.get('wallpaper_enable_scrolling', True)
            game_settings['wallpaper_enable_theme_effects'] = sim.get('wallpaper_enable_theme_effects', True)
       
            game_settings['wallpaper_enable_birds'] = sim.get('wallpaper_enable_birds', True)
            self.sync_to_system_clock = sim.get('sync_to_system_clock', False)
            self.day_cycle_duration = sim.get('day_cycle_duration', 120)
            self.night_cycle_duration = sim.get('night_cycle_duration', 120)

            # Apply themes before creating SkyBackground
            game_settings['active_theme'] = self.color_scheme_theme_name
            self.background = SkyBackground(self.width, self.height, landscape_layers=loaded_layers)
            
            if not loaded_layers:
                self.background.theme_name = self.silhouette_theme_name
                self.background.theme = THEME_DATA.get(self.silhouette_theme_name, THEME_DATA['Royal'])
                self.background.regenerate_landscape()

            self.background.theme_name = self.color_scheme_theme_name
            self.background.theme = THEME_DATA.get(self.color_scheme_theme_name, THEME_DATA['Royal'])
            
            self.elements = [self.create_element_from_dict(d) for d in settings.get('elements', []) if d is not None]
            self.hidden_elements = [self.create_element_from_dict(d) for d in settings.get('hidden_elements', []) if d is not None]

            if not self.elements and not self.hidden_elements: self.add_default_elements()

            self.sim_is_day_cycle_on = sim.get('is_day_cycle_on', True)
            self.sim_sky_preset_index = sim.get('sky_preset_index', 0)
            self.time_format_index = sim.get('time_format_index', 0)
            self.date_format_index = sim.get('date_format_index', 0)
            self.sim_is_land_visible = sim.get('is_land_visible', True)
            self.sim_is_boss_mode = sim.get('is_boss_mode', False)
            
            self.background.cloud_amount = sim.get('cloud_amount', 1.0)
            self.background.rain_amount = sim.get('rain_amount', 0.0)
            self.background.snow_amount = sim.get('snow_amount', 0.0)
            self.background.cloud_speed = sim.get('cloud_speed', 1.0)
            self.background.rain_speed = sim.get('rain_speed', 1.0)
            self.background.snow_speed = sim.get('snow_speed', 1.0)
            
            self.background.rain_color = tuple(sim.get('rain_color', (100, 150, 255)))
            self.background.rain_min_width = sim.get('rain_min_width', 1)
            self.background.rain_max_width = sim.get('rain_max_width', 2)
            self.background.recreate_raindrops()

            self.ui_elements['cloud_slider'].value = self.background.cloud_amount * 100
            self.ui_elements['rain_slider'].value = self.background.rain_amount * 100
            self.ui_elements['snow_slider'].value = self.background.snow_amount * 100
            self.ui_elements['cloud_speed_slider'].value = self.background.cloud_speed * 100
            self.ui_elements['rain_speed_slider'].value = self.background.rain_speed * 100
            self.ui_elements['snow_speed_slider'].value = self.background.snow_speed * 100
            self.ui_elements['rain_min_width_slider'].value = self.background.rain_min_width
            self.ui_elements['rain_max_width_slider'].value = self.background.rain_max_width

        except (IOError, json.JSONDecodeError) as e:
            print(f"Could not load settings: {e}. Loading defaults.")
            self.background = SkyBackground(self.width, self.height)
            self.add_default_elements()
    
    def create_element_from_dict(self, data):
        elem_type, pos = data.get('element_type'), data.get('pos', [100, 100])
        elem = None
        if elem_type == 'digital_clock': elem = DraggableText("", pos, "Pixel", initial_height=data.get('height', 72), element_type='digital_clock')
        elif elem_type == 'date': elem = DraggableText("", pos, "Pixel", initial_height=data.get('height', 48), element_type='date')
        elif elem_type == 'text': elem = DraggableText(data.get('text', '...'), pos, "Pixel", initial_height=data.get('height', 48), is_editable=data.get('is_editable', True))
        elif elem_type == 'custom_clock' or elem_type == 'analog_clock': elem = CustomClock(pos)
        elif elem_type == 'image': elem = ImageElement(pos)
        
        if elem:
            if 'settings' in data and data['settings'] is not None:
                if 'size' in data['settings'] and data['settings']['size']: data['settings']['size'] = list(data['settings']['size'])
                if 'point_size' not in data['settings'] and 'height' in data: data['settings']['point_size'] = max(8, int(data['height'] * 0.8))
                elem.settings.update(data['settings'])
            if 'rotation' in data: elem.rotation = data['rotation']
            if 'id' in data: elem.id = data['id']
            if 'z_layer' in data: elem.z_layer = data['z_layer']
            if hasattr(elem, 'load_image'): elem.load_image()
            else: elem.render()
            
            # Restore smoothed properties
            elem.target_pos = list(elem.pos)
            elem.target_rotation = elem.rotation
            elem.target_size = elem.rect.size
            return elem
        return None

    def add_default_elements(self):
        self.elements.clear()
        clock = DraggableText("00:00:00", (50, 50), "Pixel", 72, element_type='digital_clock'); clock.settings.update({"shadow_color": (35,40,60), "shadow_dist_x": 3, "shadow_dist_y": 3}); clock.render()
        date = DraggableText("Monday, Jan 01", (50, 140), "Pixel", 48, element_type='date'); date.settings.update({"color1": (220,220,230), "shadow_color": (35,40,60)}); date.render()
        editable = DraggableText("Press Tab to hide UI", (self.width // 2 - 200, self.height - 120), "Pixel", 48, True); editable.render()
        self.elements.extend([clock, date, editable])

    def handle_events(self, event, mouse_pos):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_TAB: self.ui_visible = not self.ui_visible
            if event.key == pygame.K_ESCAPE:
                # Smart escape: deselect element → hide UI → exit
                if self.active_element:
                    self.active_element = None
                    return
                if self.ui_visible:
                    self.ui_visible = False
                    return
                return {'action': 'back_to_menu'}

        is_a_slider_dragging = False
        if event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONUP):
            for ui_elem in self.ui_elements.values():
                if isinstance(ui_elem, Slider) and ui_elem.dragging:
                    is_a_slider_dragging = True
                    break
        
        if self.ui_visible and (self.ui_panel_rect.collidepoint(mouse_pos) or is_a_slider_dragging):
            if (ui_action := self.handle_ui_events(event, mouse_pos)): 
                return ui_action
            if self.ui_panel_rect.collidepoint(mouse_pos) or is_a_slider_dragging:
                return

        if self.active_element and self.active_element.handle_event(event, mouse_pos): return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            # --- INTERACTION FIX: Simplified selection logic ---
            # Find the top-most element under the cursor
            elements_under_cursor = [elem for elem in reversed(self.elements) if elem._point_in_bounds(mouse_pos)]
            
            if elements_under_cursor:
                newly_selected = elements_under_cursor[0]
                if self.active_element != newly_selected:
                    self.active_element = newly_selected
                    # Bring to top of its layer for selection priority
                    self.elements.remove(newly_selected)
                    self.elements.append(newly_selected)
                
                self.active_tab = "Edit"
                if isinstance(self.active_element, DraggableText) and self.active_element.is_editable:
                    self.ui_elements['text_input'].text = self.active_element.text
                
                # Allow the element to process the event (e.g., to start dragging)
                self.active_element.handle_event(event, mouse_pos)
            else:
                self.active_element = None
        return None

    def handle_ui_events(self, event, mouse_pos):
        for key, btn in self.ui_elements.items():
            if isinstance(btn, Button):
                btn.handle_event(event, mouse_pos)

        rel_pos = (mouse_pos[0] - self.ui_panel_rect.x, mouse_pos[1] - self.ui_panel_rect.y)
        
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for tab in ["edit", "add", "env", "effects", "hidden"]:
                if self.ui_elements[f'tab_{tab}'].rect.collidepoint(rel_pos):
                    self.active_tab = tab.capitalize()
                    if self.active_tab == "Effects":
                        self.ui_elements['rain_color_picker'].set_color(self.background.rain_color)
                    return
            if self.ui_elements['hide_ui_btn'].rect.collidepoint(rel_pos): self.ui_visible = False; return
            if self.ui_elements['save_btn'].rect.collidepoint(rel_pos): self.save_settings(); return
            if self.ui_elements['load_btn'].rect.collidepoint(rel_pos): self.load_settings(); return
            if self.ui_elements['back_to_menu_btn'].rect.collidepoint(rel_pos): return {'action': 'back_to_menu'}

        if (pane := self.scroll_panes.get(self.active_tab)):
            if pane.handle_event(event, rel_pos): return
            if pane.viewport_rect.collidepoint(rel_pos):
                adj_mouse_pos = (rel_pos[0] - pane.viewport_rect.x, rel_pos[1] - pane.viewport_rect.y + pane.scroll_y)
                if self.active_tab == "Edit": self._handle_ui_edit_events(event, adj_mouse_pos)
                if self.active_tab == "Add": self._handle_ui_add_events(event, adj_mouse_pos)
                if self.active_tab == "Env": self._handle_ui_env_events(event, adj_mouse_pos)
                if self.active_tab == "Effects": self._handle_ui_effects_events(event, adj_mouse_pos)
                if self.active_tab == "Hidden": self._handle_ui_hidden_events(event, adj_mouse_pos)

    def _handle_ui_edit_events(self, event, mouse_pos):
        if not self.active_element: return
        elem = self.active_element
        
        def handle(key):
            return self.ui_elements[key].handle_event(event, mouse_pos)

        num_layers = len(self.background.landscape_layers) if self.background.landscape_layers else 0
        if handle('layer_front_btn'): elem.z_layer = min(0, elem.z_layer + 1)
        if handle('layer_back_btn'): elem.z_layer = max(-num_layers, elem.z_layer - 1)
        if handle('hide_element_btn'):
           if elem in self.elements:
             self.hidden_elements.append(elem)
             self.elements.remove(elem)
           self.active_element = None
           return
        if handle('delete_element_btn'):
            if elem in self.elements:
             self.elements.remove(elem)
            self.active_element = None
            return

        if isinstance(elem, DraggableText):
            if elem.is_editable and self.ui_elements['text_input'].handle_event(event, mouse_pos) is not None: elem.set_text(self.ui_elements['text_input'].text)
            if handle('font_style_btn'): elem.update_setting('font_name', FONT_NAMES[(FONT_NAMES.index(elem.settings['font_name'])+1)%len(FONT_NAMES)])
            if elem.element_type == 'digital_clock' and handle('time_format_btn'): self.time_format_index = (self.time_format_index + 1) % len(self.time_formats)
            if elem.element_type == 'date' and handle('date_format_btn'): self.date_format_index = (self.date_format_index + 1) % len(self.date_formats)
            if handle('toggle_border_btn'): elem.update_setting('border_enabled', not elem.settings['border_enabled'])
            if handle('toggle_shadow_btn'): elem.update_setting('shadow_enabled', not elem.settings['shadow_enabled'])
            for key, target in [('set_text_color_btn','color1'), ('set_border_color_btn','border_color'), ('set_shadow_color_btn','shadow_color')]:
                if handle(key): self.color_target, self.color_sub_target = 'element', target; self.ui_elements['color_picker'].set_color(elem.settings[target])
            if self.color_target == 'element':
                if (color := self.ui_elements['color_picker'].handle_event(event, mouse_pos)): elem.update_setting(self.color_sub_target, color[:3])
            for slider, key in [('shadow_x','shadow_dist_x'), ('shadow_y','shadow_dist_y'), ('border_w','border_width')]:
                if (val := self.ui_elements[f'{slider}_slider'].handle_event(event, mouse_pos)) is not None: elem.update_setting(key, int(val))
        elif isinstance(elem, ImageElement):
            if handle('set_img_btn'):
                root = Tk(); root.withdraw(); root.attributes("-topmost", True); initial_dir = os.getcwd()
                filepath = filedialog.askopenfilename(initialdir=initial_dir, title="Select Image", filetypes=[("Image Files", "*.png *.jpg *.jpeg *.bmp *.gif")])
                if filepath: elem.settings['image_path'] = filepath; elem.load_image()
            if handle('cycle_fit_mode_btn'):
                modes = ["contain", "cover", "stretch", "original"]; current = modes.index(elem.settings.get('fit_mode', 'contain'))
                elem.settings['fit_mode'] = modes[(current + 1) % len(modes)]; elem.render()
            if handle('reset_to_original_btn') and elem.settings.get('original_size'): elem.render(new_size=elem.settings['original_size'])
            if (val := self.ui_elements['border_w_slider'].handle_event(event, mouse_pos)) is not None: elem.update_setting('border_width', int(val))
            if handle('toggle_img_shadow_btn'): elem.update_setting('shadow_enabled', not elem.settings.get('shadow_enabled'))
            if (val := self.ui_elements['img_shadow_x_slider'].handle_event(event, mouse_pos)) is not None: elem.update_setting('shadow_offset_x', int(val))
            if (val := self.ui_elements['img_shadow_y_slider'].handle_event(event, mouse_pos)) is not None: elem.update_setting('shadow_offset_y', int(val))
            if handle('set_border_color_btn'): self.color_target, self.color_sub_target = 'element', 'border_color'; self.ui_elements['color_picker'].set_color(elem.settings['border_color'])
            if handle('set_img_shadow_color_btn'): self.color_target, self.color_sub_target = 'element', 'shadow_color'; self.ui_elements['color_picker'].set_color(elem.settings['shadow_color'])
            if self.color_target == 'element':
                if (color := self.ui_elements['color_picker'].handle_event(event, mouse_pos)): elem.update_setting(self.color_sub_target, color[:3])
        elif isinstance(elem, CustomClock):
            if handle('toggle_clock_circle_btn'): elem.update_setting('show_circle', not elem.settings['show_circle'])
            if handle('toggle_clock_hands_btn'): elem.update_setting('show_hands', not elem.settings['show_hands'])
            if handle('toggle_clock_numbers_btn'): elem.update_setting('show_numbers', not elem.settings['show_numbers'])
            if handle('toggle_circle_shadow_btn'): elem.update_setting('circle_shadow', not elem.settings['circle_shadow'])
            if handle('toggle_hand_shadow_btn'): elem.update_setting('hand_shadow', not elem.settings['hand_shadow'])
            if handle('cycle_circle_style_btn'): elem.update_setting('circle_style', (elem.settings['circle_style'] + 1) % len(elem.circle_style_names))
            if handle('cycle_hand_style_btn'): elem.update_setting('hand_style', (elem.settings['hand_style'] + 1) % len(elem.hand_style_names))
            if handle('cycle_number_style_btn'): elem.update_setting('number_style', elem.number_styles[(elem.number_styles.index(elem.settings['number_style']) + 1) % len(elem.number_styles)])
            for key, target in [('set_circle_color_btn','circle_color'), ('set_num_color_btn','number_color'), ('set_hand_hr_color_btn','hand_color_hr'), ('set_hand_min_color_btn','hand_color_min'), ('set_hand_sec_color_btn','hand_color_sec')]:
                if handle(key): self.color_target, self.color_sub_target = 'element', target; self.ui_elements['color_picker'].set_color(elem.settings[target])
            if self.color_target == 'element':
                if (color := self.ui_elements['color_picker'].handle_event(event, mouse_pos)): elem.update_setting(self.color_sub_target, color[:3])

    def _handle_ui_add_events(self, event, mouse_pos):
        center_pos = (self.width // 4, self.height // 4)
        if self.ui_elements['add_digital_time_btn'].handle_event(event, mouse_pos): self.elements.append(DraggableText("00:00:00", center_pos, "Pixel", 72, element_type='digital_clock'))
        if self.ui_elements['add_date_btn'].handle_event(event, mouse_pos): self.elements.append(DraggableText("Monday, Jan 01", center_pos, "Pixel", 48, element_type='date'))
        if self.ui_elements['add_analog_clock_btn'].handle_event(event, mouse_pos): self.elements.append(CustomClock(center_pos))
        if self.ui_elements['add_image_btn'].handle_event(event, mouse_pos): self.elements.append(ImageElement(center_pos))
        if self.ui_elements['add_text_btn'].handle_event(event, mouse_pos): self.elements.append(DraggableText("New Text", center_pos, "Pixel", 48, True))

    def _handle_ui_hidden_events(self, event, mouse_pos):
        p_x, y_pos, y_step = 25, 10, 45
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if not (pane_canvas := self.scroll_panes['Hidden'].canvas): return
            pane_width = pane_canvas.get_width()
            for i, elem in enumerate(list(self.hidden_elements)):
                if pygame.Rect(pane_width - p_x - 90, y_pos + i * y_step, 90, 35).collidepoint(mouse_pos):
                    self.elements.append(elem); self.hidden_elements.remove(elem); return

    def _handle_ui_env_events(self, event, mouse_pos):
        def handle(key): return self.ui_elements[key].handle_event(event, mouse_pos)
        
        should_rerender_all = False
        if handle('toggle_day_cycle_btn'): self.sim_is_day_cycle_on = not self.sim_is_day_cycle_on
        if handle('toggle_boss_mode_btn'): self.sim_is_boss_mode = not self.sim_is_boss_mode
        if handle('cycle_sky_btn'): self.sim_sky_preset_index = (self.sim_sky_preset_index + 1) % len(self.sky_presets)
        if handle('gen_land_btn'):
            self.background.theme_name = self.silhouette_theme_name
            self.background.theme = THEME_DATA.get(self.silhouette_theme_name, THEME_DATA['Royal'])
            self.background.regenerate_landscape()
            self.background.theme_name = self.color_scheme_theme_name
            self.background.theme = THEME_DATA.get(self.color_scheme_theme_name, THEME_DATA['Royal'])
            for elem in self.elements: elem.z_layer = 0
        if handle('toggle_land_btn'): self.sim_is_land_visible = not self.sim_is_land_visible
        
        if handle('cycle_silhouette_btn'):
            current_index = THEMES.index(self.silhouette_theme_name)
            self.silhouette_theme_name = THEMES[(current_index + 1) % len(THEMES)]
            self.background.theme_name = self.silhouette_theme_name
            self.background.theme = THEME_DATA.get(self.silhouette_theme_name, THEME_DATA['Royal'])
            self.background.regenerate_landscape()
            self.background.theme_name = self.color_scheme_theme_name
            self.background.theme = THEME_DATA.get(self.color_scheme_theme_name, THEME_DATA['Royal'])
            should_rerender_all = True

        if handle('cycle_color_scheme_btn'):
            current_index = THEMES.index(self.color_scheme_theme_name)
            self.color_scheme_theme_name = THEMES[(current_index + 1) % len(THEMES)]
            self.background.theme_name = self.color_scheme_theme_name
            self.background.theme = THEME_DATA.get(self.color_scheme_theme_name, THEME_DATA['Royal'])
            game_settings['active_theme'] = self.color_scheme_theme_name
            should_rerender_all = True
            
        # --- ADDED: Handle new toggles ---
        if handle('toggle_scrolling_btn'):
            game_settings['wallpaper_enable_scrolling'] = not game_settings.get('wallpaper_enable_scrolling', True)
            # Just update background scroll width, don't reload entire scene
            if game_settings.get('wallpaper_enable_scrolling', True):
                self.background.scrollable_width = int(self.width * 1.5)
            else:
                self.background.scrollable_width = self.width
            return

        if handle('toggle_theme_effects_btn'):
            game_settings['wallpaper_enable_theme_effects'] = not game_settings.get('wallpaper_enable_theme_effects', True)
            # Re-init effects
            self.background._init_theme_effects()
            return
            
     
        if handle('toggle_birds_btn'):
            game_settings['wallpaper_enable_birds'] = not game_settings.get('wallpaper_enable_birds', True)
            self.background._init_theme_effects()
            return
        
        if handle('toggle_sync_clock_btn'):
            self.sync_to_system_clock = not self.sync_to_system_clock
            return
        
        day_val = self.ui_elements['day_cycle_duration_slider'].handle_event(event, mouse_pos)
        if day_val is not None:
            self.day_cycle_duration = int(day_val)
        
        night_val = self.ui_elements['night_cycle_duration_slider'].handle_event(event, mouse_pos)
        if night_val is not None:
            self.night_cycle_duration = int(night_val)

        if should_rerender_all:
            # --- VISUAL FIX: Re-render all elements when theme changes ---
            for elem in self.elements + self.hidden_elements:
                elem.render()

        for btn, val in [('set_dawn_btn', 225), ('set_day_btn', 40), ('set_dusk_btn', 100), ('set_night_btn', 150)]:
            if handle(btn): self.sim_turn_count, self.sim_is_day_cycle_on = val, False

    def _handle_ui_effects_events(self, event, mouse_pos):
        slider_map = {'cloud_slider':('cloud_amount',100.0),'rain_slider':('rain_amount',100.0),'snow_slider':('snow_amount',100.0), 'cloud_speed_slider':('cloud_speed',100.0),'rain_speed_slider':('rain_speed',100.0),'snow_speed_slider':('snow_speed',100.0)}
        for key, (attr, div) in slider_map.items():
            if (val := self.ui_elements[key].handle_event(event, mouse_pos)) is not None: setattr(self.background, attr, val / div)

        if self.ui_elements['set_rain_color_btn'].handle_event(event, mouse_pos):
            self.color_target = 'rain'
            self.ui_elements['rain_color_picker'].set_color(self.background.rain_color)

        if self.color_target == 'rain':
            if (color := self.ui_elements['rain_color_picker'].handle_event(event, mouse_pos)):
                self.background.rain_color = color[:3]
                self.background.recreate_raindrops()

        min_width_changed, max_width_changed = False, False
        if (val := self.ui_elements['rain_min_width_slider'].handle_event(event, mouse_pos)) is not None:
            self.background.rain_min_width = int(val)
            if self.background.rain_min_width > self.background.rain_max_width:
                self.background.rain_max_width = self.background.rain_min_width
                self.ui_elements['rain_max_width_slider'].value = self.background.rain_max_width
            min_width_changed = True

        if (val := self.ui_elements['rain_max_width_slider'].handle_event(event, mouse_pos)) is not None:
            self.background.rain_max_width = int(val)
            if self.background.rain_max_width < self.background.rain_min_width:
                self.background.rain_min_width = self.background.rain_max_width
                self.ui_elements['rain_min_width_slider'].value = self.background.rain_min_width
            max_width_changed = True

        if min_width_changed or max_width_changed:
            self.background.recreate_raindrops()

    def update(self, dt):
        now = datetime.datetime.now()
        time_str = now.strftime(self.time_formats[self.time_format_index])
        date_str = now.strftime(self.date_formats[self.date_format_index])

        for elem in self.elements:
            if elem.element_type == 'digital_clock':
                if elem.text != time_str:
                    elem.set_text(time_str)
            elif elem.element_type == 'date':
                if elem.text != date_str:
                    elem.set_text(date_str)
            elem.update(dt)

        if self.ui_visible: 
            self.ui_elements['text_input'].update(dt)
        
        if self.sync_to_system_clock:
            hour = now.hour + now.minute / 60.0
            if 6 <= hour < 10:
                self.sim_turn_count = 225 + ((hour - 6) / 4) * 75
            elif 10 <= hour < 18:
                self.sim_turn_count = 40 + ((hour - 10) / 8) * 60
            elif 18 <= hour < 22:
                self.sim_turn_count = 100 + ((hour - 18) / 4) * 50
            else:
                if hour >= 22:
                    self.sim_turn_count = 150 + ((hour - 22) / 8) * 75
                else:
                    self.sim_turn_count = 150 + ((hour + 2) / 8) * 75
        elif self.sim_is_day_cycle_on:
            total_cycle = self.day_cycle_duration + self.night_cycle_duration
            speed = 300 / max(1, total_cycle)
            self.sim_turn_count += dt * 0.05 * speed
        sky_preset = self.sky_presets[self.sim_sky_preset_index]
        if self.background.weather_manager.target_weather != sky_preset: self.background.weather_manager.target_weather = sky_preset; self.background.weather_manager.transition_progress = 0.0
        self.background.update(dt, self.sim_turn_count, self.sim_is_boss_mode, self.sim_is_chill_mode, self.sim_effect_intensity_score, 0, 0, True)

    def draw(self, surface, dt):
        # --- Z-LAYER FIX: New drawing logic ---
        self.background.draw_sky_and_elements(surface, self.sim_effect_intensity_score)

        element_groups = {}
        for elem in self.elements:
            element_groups.setdefault(elem.z_layer, []).append(elem)

        # Sort elements within each z-layer to ensure the active element is drawn on top
        if self.active_element:
            for z, group in element_groups.items():
                if self.active_element in group:
                    group.remove(self.active_element)
                    group.append(self.active_element)

        if self.sim_is_land_visible and self.background.landscape_layers:
            num_layers = len(self.background.landscape_layers)
            
            # Draw elements behind all layers
            if -num_layers in element_groups:
                for elem in element_groups[-num_layers]:
                    elem.draw(surface, elem == self.active_element)

            # Interleave landscape layers and elements
            for i in range(num_layers):
                self.background.draw_landscape_layer(surface, i)
                z_for_elements_in_front_of_this_layer = -num_layers + 1 + i
                if z_for_elements_in_front_of_this_layer in element_groups:
                    for elem in element_groups[z_for_elements_in_front_of_this_layer]:
                        elem.draw(surface, elem == self.active_element)
        else:  # If no land is visible, just draw all elements sorted by Z
            for z in sorted(element_groups.keys()):
                for elem in element_groups[z]:
                    elem.draw(surface, elem == self.active_element)
        
        if self.ui_visible:
            self.draw_ui(surface, dt)

    def draw_ui(self, surface, dt):
        panel = pygame.Surface(self.ui_panel_rect.size, pygame.SRCALPHA)
        panel.fill(UI_COLORS['panel_bg'])
        
        p_x, p_y = 15, 15
        
        self.ui_elements['hide_ui_btn'].rect.topright = (self.ui_panel_rect.width - p_x, p_y)
        save_x = self.ui_elements['hide_ui_btn'].rect.left - 15
        self.ui_elements['load_btn'].rect.topright = (save_x, p_y)
        save_x = self.ui_elements['load_btn'].rect.left - 10
        self.ui_elements['save_btn'].rect.topright = (save_x, p_y)
        self.ui_elements['back_to_menu_btn'].rect.topleft = (p_x, p_y)
        y_pos = p_y + self.ui_elements['back_to_menu_btn'].rect.height + 15
        
        self.ui_elements['hide_ui_btn'].draw(panel,dt)
        self.ui_elements['back_to_menu_btn'].draw(panel,dt)
        self.ui_elements['save_btn'].draw(panel,dt)
        self.ui_elements['load_btn'].draw(panel,dt)
        
        tab_x = p_x
        tabs = ["Edit", "Add", "Env", "Effects", "Hidden"]
        for tab_name in tabs:
            btn = self.ui_elements[f'tab_{tab_name.lower()}']
            is_active = self.active_tab == tab_name
            btn.color_scheme = UI_COLORS['active_tab'] if is_active else UI_COLORS['inactive_tab']
            btn.rect.topleft = (tab_x, y_pos)
            btn.draw(panel, dt)
            tab_x += btn.rect.width + 6
        
        content_y_start = y_pos + 45
        content_rect = pygame.Rect(p_x - 5, content_y_start - 5, self.ui_panel_rect.width - (p_x - 5) * 2, self.ui_panel_rect.height - content_y_start - p_y)
        pygame.draw.rect(panel, UI_COLORS['content_bg'], content_rect, border_radius=5)
        
        if (pane := self.scroll_panes.get(self.active_tab)):
            content_height = self._get_content_height(self.active_tab)
            pane.viewport_rect = content_rect.copy()
            pane.viewport_rect.x += 5; pane.viewport_rect.y += 5
            pane.viewport_rect.width -= 10; pane.viewport_rect.height -= 10
            pane.update_content_height(content_height)
            if pane.canvas:
                pane.canvas.fill((0,0,0,0))
                self._draw_tab_content(pane.canvas, dt)
                pane.draw(panel)
        
        pygame.draw.rect(panel, UI_COLORS['border_inner'], (0, 0, *self.ui_panel_rect.size), 2, 5)
        pygame.draw.rect(panel, UI_COLORS['border_outer'], (0, 0, *self.ui_panel_rect.size), 4, 5)

        surface.blit(panel, self.ui_panel_rect.topleft)

    def _draw_tab_content(self, surface, dt):
        adj_mouse_pos = None
        mouse_pos = pygame.mouse.get_pos()
        # This needs the actual screen position, not the virtual one from main.py
        # Assuming this draw call happens on the virtual surface, we need to adjust
        # For now, let's assume mouse_pos is correct relative to the panel's parent surface
        rel_pos = (mouse_pos[0] - self.ui_panel_rect.x, mouse_pos[1] - self.ui_panel_rect.y)
        if (pane := self.scroll_panes.get(self.active_tab)):
            if pane.viewport_rect.collidepoint(rel_pos):
                adj_mouse_pos = (rel_pos[0] - pane.viewport_rect.x, rel_pos[1] - pane.viewport_rect.y + pane.scroll_y)
                for key, btn in self.ui_elements.items():
                    if isinstance(btn, Button):
                        btn.is_hovered = btn.rect.collidepoint(adj_mouse_pos)

        if self.active_tab == "Edit": self.draw_ui_edit(surface, dt)
        elif self.active_tab == "Add": self.draw_ui_add(surface, dt)
        elif self.active_tab == "Hidden": self.draw_ui_hidden(surface, dt, adj_mouse_pos)
        elif self.active_tab == "Env": self.draw_ui_env(surface, dt)
        elif self.active_tab == "Effects": self.draw_ui_effects(surface, dt)

    def _get_content_height(self, tab_name):
        y_pos, y_step, y_step_small = 10, 55, 38
        if tab_name == "Edit":
            if not self.active_element: return 50
            elem = self.active_element
            y_pos += y_step
            if isinstance(elem, DraggableText):
                if elem.is_editable: y_pos += y_step
                y_pos += y_step
                if elem.element_type == 'digital_clock': y_pos += y_step
                if elem.element_type == 'date': y_pos += y_step
                y_pos += y_step
                if elem.settings['border_enabled']: y_pos += y_step_small + y_step
                if elem.settings['shadow_enabled']: y_pos += (y_step_small + y_step) * 2
                y_pos += 180 + 55
            elif isinstance(elem, ImageElement):
                y_pos += y_step * 2
                if elem.settings.get('original_size'): y_pos += y_step
                y_pos += y_step_small + y_step
                y_pos += y_step
                if elem.settings.get('shadow_enabled'): y_pos += (y_step_small + y_step) * 2
                y_pos += 180 + 55
            elif isinstance(elem, CustomClock): 
                y_pos += y_step * 5 + 10 + 180 + 55 * 2
            y_pos += y_step
            return y_pos
        elif tab_name == "Effects":
            return 20 + 40 + 4 * (40 + 60) + 40 + 2 * (40 + 60) + 40 + 20 + 120 + 40 + 2 * (40 + 60) + 20
        elif tab_name == "Env": 
            # Height for: toggle buttons (5), themes (2), time override (3), day/night timing (4)
            return y_step * 16 + y_step_small * 3 + 40
        elif tab_name == "Add": return 5 * 55 + 20
        elif tab_name == "Hidden": return len(self.hidden_elements) * 45 + 20
        return 300
    
    def _draw_two_buttons_side_by_side(self, canvas, dt, btn1_key, btn2_key, p_x, y_pos, width, highlight1=None, highlight2=None, gap=10):
        btn1 = self.ui_elements[btn1_key]
        btn2 = self.ui_elements[btn2_key]
        btn_width = (width - gap) // 2
        btn1.rect.topleft = (p_x, y_pos); btn1.rect.width = btn_width
        btn2.rect.topleft = (p_x + btn_width + gap, y_pos); btn2.rect.width = btn_width
        btn1.draw(canvas, dt, highlight1)
        btn2.draw(canvas, dt, highlight2)
        return y_pos + btn1.rect.height + 15

    def draw_ui_edit(self, canvas, dt):
        p_x, y_pos, y_step = 10, 10, 55
        if not self.active_element:
            canvas.blit(get_font("Pixel", 24).render("Select an element to edit", 1, UI_COLORS['text']), (p_x, y_pos))
            return
        elem, width = self.active_element, canvas.get_width() - p_x * 2
        
        num_layers = len(self.background.landscape_layers) if self.background.landscape_layers else 0
        can_go_back = elem.z_layer > -num_layers
        can_go_front = elem.z_layer < 0
        
        y_pos = self._draw_two_buttons_side_by_side(canvas, dt, 'layer_back_btn', 'layer_front_btn', p_x, y_pos, width, UI_COLORS['accent'] if can_go_back else None, UI_COLORS['accent'] if can_go_front else None)

        if isinstance(elem, DraggableText): y_pos = self._draw_ui_edit_text(canvas, p_x, y_pos, dt, elem)
        elif isinstance(elem, ImageElement): y_pos = self._draw_ui_edit_image(canvas, p_x, y_pos, dt, elem)
        elif isinstance(elem, CustomClock): y_pos = self._draw_ui_edit_clock(canvas, p_x, y_pos, dt, elem)
        
        self._draw_two_buttons_side_by_side(canvas, dt, 'hide_element_btn', 'delete_element_btn', p_x, y_pos, width, None, UI_COLORS['danger'])

    def _draw_ui_edit_text(self, canvas, p_x, y_pos, dt, elem):
        y_s, y_ss = 55, 38; width = canvas.get_width() - p_x * 2
        if elem.is_editable: self.ui_elements['text_input'].rect.topleft=(p_x, y_pos); self.ui_elements['text_input'].draw(canvas); y_pos += y_s
        self.ui_elements['font_style_btn'].text = f"Style: {elem.settings['font_name']}"; self.ui_elements['font_style_btn'].rect.topleft=(p_x,y_pos); self.ui_elements['font_style_btn'].draw(canvas,dt); y_pos += y_s
        if elem.element_type == 'digital_clock': self.ui_elements['time_format_btn'].text = f"Time: {self.time_formats[self.time_format_index]}"; self.ui_elements['time_format_btn'].rect.topleft=(p_x,y_pos); self.ui_elements['time_format_btn'].draw(canvas,dt); y_pos += y_s
        if elem.element_type == 'date': self.ui_elements['date_format_btn'].text = f"Date: {self.date_formats[self.date_format_index]}"; self.ui_elements['date_format_btn'].rect.topleft=(p_x,y_pos); self.ui_elements['date_format_btn'].draw(canvas,dt); y_pos += y_s
        
        y_pos = self._draw_two_buttons_side_by_side(canvas, dt, 'toggle_border_btn', 'toggle_shadow_btn', p_x, y_pos, width, UI_COLORS['accent'] if elem.settings['border_enabled'] else None, UI_COLORS['accent'] if elem.settings['shadow_enabled'] else None)
        
        small_font = get_font("Pixel", 18)
        if elem.settings['border_enabled']: canvas.blit(small_font.render("Border Thickness",1,UI_COLORS['text']),(p_x,y_pos)); y_pos+=y_ss; self.ui_elements['border_w_slider'].rect.topleft=(p_x,y_pos); self.ui_elements['border_w_slider'].draw(canvas); y_pos+=y_s
        if elem.settings['shadow_enabled']:
            canvas.blit(small_font.render("Shadow X Offset",1,UI_COLORS['text']),(p_x,y_pos)); y_pos+=y_ss; self.ui_elements['shadow_x_slider'].rect.topleft=(p_x,y_pos); self.ui_elements['shadow_x_slider'].draw(canvas); y_pos+=y_s
            canvas.blit(small_font.render("Shadow Y Offset",1,UI_COLORS['text']),(p_x,y_pos)); y_pos+=y_ss; self.ui_elements['shadow_y_slider'].rect.topleft=(p_x,y_pos); self.ui_elements['shadow_y_slider'].draw(canvas); y_pos+=y_s
        
        cp = self.ui_elements['color_picker']; cp.pos = (p_x + cp.radius, y_pos + cp.radius); cp.draw(canvas)
        cby, cbx = y_pos + cp.radius * 2 + 15, p_x
        for key, target in [('set_text_color_btn','color1'), ('set_border_color_btn','border_color'), ('set_shadow_color_btn','shadow_color')]:
            btn = self.ui_elements[key]; btn.rect.topleft = (cbx, cby); btn.draw(canvas, dt, UI_COLORS['accent'] if self.color_target == 'element' and self.color_sub_target == target else None); cbx += btn.rect.width + 10
        return cby + y_s

    def _draw_ui_edit_image(self, canvas, p_x, y_pos, dt, elem):
        y_s, y_ss = 55, 38; small_font = get_font("Pixel", 18)
        self.ui_elements['set_img_btn'].rect.topleft=(p_x, y_pos); self.ui_elements['set_img_btn'].draw(canvas, dt); y_pos += y_s
        self.ui_elements['cycle_fit_mode_btn'].text = f"Fit: {elem.settings.get('fit_mode', 'contain').title()}"; self.ui_elements['cycle_fit_mode_btn'].rect.topleft=(p_x, y_pos); self.ui_elements['cycle_fit_mode_btn'].draw(canvas, dt); y_pos += y_s
        if elem.settings.get('original_size') is not None:
            w, h = elem.settings['original_size']; self.ui_elements['reset_to_original_btn'].text = f"Reset to {w}x{h}"; self.ui_elements['reset_to_original_btn'].rect.topleft=(p_x, y_pos); self.ui_elements['reset_to_original_btn'].draw(canvas, dt); y_pos += y_s
        
        canvas.blit(small_font.render("Border Thickness",1,UI_COLORS['text']),(p_x,y_pos)); y_pos+=y_ss; self.ui_elements['border_w_slider'].rect.topleft=(p_x, y_pos); self.ui_elements['border_w_slider'].draw(canvas); y_pos+=y_s
        self.ui_elements['toggle_img_shadow_btn'].rect.topleft = (p_x, y_pos); self.ui_elements['toggle_img_shadow_btn'].draw(canvas, dt, UI_COLORS['accent'] if elem.settings.get('shadow_enabled') else None); y_pos += y_s
        
        if elem.settings.get('shadow_enabled'):
            canvas.blit(small_font.render("Shadow X Offset",1,UI_COLORS['text']),(p_x,y_pos)); y_pos+=y_ss; self.ui_elements['img_shadow_x_slider'].rect.topleft=(p_x, y_pos); self.ui_elements['img_shadow_x_slider'].draw(canvas); y_pos+=y_s
            canvas.blit(small_font.render("Shadow Y Offset",1,UI_COLORS['text']),(p_x,y_pos)); y_pos+=y_ss; self.ui_elements['img_shadow_y_slider'].rect.topleft=(p_x, y_pos); self.ui_elements['img_shadow_y_slider'].draw(canvas); y_pos+=y_s
        
        cp = self.ui_elements['color_picker']; cp.pos = (p_x + cp.radius, y_pos + cp.radius); cp.draw(canvas)
        cby, cbx = y_pos + cp.radius * 2 + 15, p_x
        self.ui_elements['set_border_color_btn'].rect.topleft=(cbx, cby); self.ui_elements['set_border_color_btn'].draw(canvas, dt, UI_COLORS['accent'] if self.color_target == 'element' and self.color_sub_target == 'border_color' else None); cbx += self.ui_elements['set_border_color_btn'].rect.width + 10
        self.ui_elements['set_img_shadow_color_btn'].rect.topleft=(cbx, cby); self.ui_elements['set_img_shadow_color_btn'].draw(canvas, dt, UI_COLORS['accent'] if self.color_target == 'element' and self.color_sub_target == 'shadow_color' else None)
        return cby + y_s

    def _draw_ui_edit_clock(self, canvas, p_x, y_pos, dt, elem):
        y_s, width = 55, canvas.get_width() - p_x*2; cbx = p_x
        
        for key, state in [('toggle_clock_circle_btn','show_circle'), ('toggle_clock_hands_btn','show_hands'), ('toggle_clock_numbers_btn','show_numbers')]:
            btn=self.ui_elements[key]; btn.rect.topleft=(cbx,y_pos); btn.draw(canvas,dt,UI_COLORS['accent'] if elem.settings[state] else None); cbx+=btn.rect.width+10
        y_pos += y_s

        self.ui_elements['cycle_circle_style_btn'].text=f"Frame: {elem.circle_style_names[elem.settings['circle_style']]}"
        self.ui_elements['cycle_hand_style_btn'].text=f"Hand: {elem.hand_style_names[elem.settings['hand_style']]}"
        y_pos = self._draw_two_buttons_side_by_side(canvas, dt, 'cycle_circle_style_btn', 'cycle_hand_style_btn', p_x, y_pos, width)

        self.ui_elements['cycle_number_style_btn'].text=f"Nums: {elem.settings['number_style']}"; self.ui_elements['cycle_number_style_btn'].rect.topleft=(p_x,y_pos); self.ui_elements['cycle_number_style_btn'].draw(canvas,dt); y_pos+=y_s
        
        y_pos = self._draw_two_buttons_side_by_side(canvas, dt, 'toggle_circle_shadow_btn', 'toggle_hand_shadow_btn', p_x, y_pos, width, UI_COLORS['accent'] if elem.settings['circle_shadow'] else None, UI_COLORS['accent'] if elem.settings['hand_shadow'] else None)

        y_pos += 10; cp = self.ui_elements['color_picker']; cp.pos = (p_x + cp.radius, y_pos + cp.radius); cp.draw(canvas); cby = y_pos + cp.radius*2+15; btn_keys=['set_circle_color_btn','set_num_color_btn','set_hand_hr_color_btn','set_hand_min_color_btn','set_hand_sec_color_btn']; targets=['circle_color','number_color','hand_color_hr','hand_color_min','hand_color_sec']; cbx=p_x
        
        for i, key in enumerate(btn_keys):
            btn = self.ui_elements[key]
            if cbx + btn.rect.width > width: cbx, cby = p_x, cby + btn.rect.height+10
            btn.rect.topleft=(cbx, cby); btn.draw(canvas,dt,UI_COLORS['accent'] if self.color_target=='element' and self.color_sub_target==targets[i] else None); cbx+=btn.rect.width+10
        return cby + y_s

    def draw_ui_add(self, canvas, dt):
        p_x, y_pos, y_s = 10, 10, 55
        for key in ['add_digital_time_btn', 'add_date_btn', 'add_analog_clock_btn', 'add_image_btn', 'add_text_btn']:
            btn = self.ui_elements[key]; btn.rect.centerx = canvas.get_width() / 2; btn.rect.top = y_pos; btn.draw(canvas, dt); y_pos += y_s

    def draw_ui_hidden(self, canvas, dt, mouse_pos):
        p_x, y_pos, y_s = 25, 10, 45
        if not self.hidden_elements: canvas.blit(get_font("Pixel", 24).render("No hidden elements", 1, UI_COLORS['text']), (p_x, y_pos)); return
        width, btn_w = canvas.get_width(), 90; text_w = width - p_x*2 - btn_w - 10
        for i, elem in enumerate(self.hidden_elements):
            name = elem.element_type.replace("_", " ").title()
            if isinstance(elem, DraggableText) and elem.text: name = f"{name}: '{elem.text[:25] + '...' if len(elem.text)>25 else elem.text}'"
            text_surf = get_font("Pixel",18).render(name,1,UI_COLORS['text'])
            if text_surf.get_width() > text_w:
                while text_surf.get_width() > text_w and len(name) > 5: name = name[:-4] + '...'; text_surf = get_font("Pixel",18).render(name,1,UI_COLORS['text'])
            canvas.blit(text_surf, (p_x, y_pos + i * y_s + 10))
            
            unhide_btn = Button(width - p_x - 90, y_pos + i * y_s, 90, 35, "Unhide", get_font("Pixel",18))
            if mouse_pos: unhide_btn.is_hovered = unhide_btn.rect.collidepoint(mouse_pos)
            else: unhide_btn.is_hovered = False
            unhide_btn.draw(canvas, dt)
            
    def draw_ui_env(self, canvas, dt):
        p_x, y_pos, y_s, y_ss = 10, 10, 55, 35; width = canvas.get_width() - p_x*2
        self.ui_elements['cycle_sky_btn'].text = f"Sky: {self.sky_presets[self.sim_sky_preset_index].title()}"
        
        btn_keys = [
            ('toggle_day_cycle_btn', self.sim_is_day_cycle_on), 
            ('toggle_boss_mode_btn', self.sim_is_boss_mode),
            ('cycle_sky_btn', None), 
            ('toggle_land_btn', self.sim_is_land_visible), 
            ('gen_land_btn', None)
        ]
        
        # --- ADDED: New Toggles ---
        btn_keys.extend([
            ('toggle_scrolling_btn', game_settings.get('wallpaper_enable_scrolling', True)),
            ('toggle_theme_effects_btn', game_settings.get('wallpaper_enable_theme_effects', True)),
           
            ('toggle_birds_btn', game_settings.get('wallpaper_enable_birds', True)),
        ])
        # --- END ADD ---

        for key, state in btn_keys:
            w=self.ui_elements[key]; w.rect.topleft=(p_x,y_pos)
            highlight = UI_COLORS['accent'] if state is True else (UI_COLORS['danger'] if state is False else None)
            
            # --- ADDED: Set text for new toggles ---
            if key == 'toggle_scrolling_btn': w.text = f"Scrolling: {'On' if state else 'Off'}"
            if key == 'toggle_theme_effects_btn': w.text = f"Theme Effects: {'On' if state else 'Off'}"
          
            if key == 'toggle_birds_btn': w.text = f"Birds: {'On' if state else 'Off'}"
            # --- END ADD ---

            w.draw(canvas, dt, highlight)
            y_pos += y_s

        self.ui_elements['cycle_silhouette_btn'].text = f"Silhouette: {self.silhouette_theme_name}"
        self.ui_elements['cycle_silhouette_btn'].rect.topleft = (p_x, y_pos)
        self.ui_elements['cycle_silhouette_btn'].draw(canvas, dt)
        y_pos += y_s

        self.ui_elements['cycle_color_scheme_btn'].text = f"Colors: {self.color_scheme_theme_name}"
        self.ui_elements['cycle_color_scheme_btn'].rect.topleft = (p_x, y_pos)
        self.ui_elements['cycle_color_scheme_btn'].draw(canvas, dt)
        y_pos += y_s

        y_pos += 10; canvas.blit(get_font("Pixel",18).render("Manual Time Override:",1,UI_COLORS['text']),(p_x,y_pos)); y_pos+=y_ss
        
        y_pos = self._draw_two_buttons_side_by_side(canvas, dt, 'set_dawn_btn', 'set_day_btn', p_x, y_pos, width)
        y_pos = self._draw_two_buttons_side_by_side(canvas, dt, 'set_dusk_btn', 'set_night_btn', p_x, y_pos, width)
        
        y_pos += 15
        canvas.blit(get_font("Pixel",18).render("Day/Night Timing:",1,UI_COLORS['text']),(p_x,y_pos)); y_pos+=y_ss
        
        sync_btn = self.ui_elements['toggle_sync_clock_btn']
        sync_btn.text = f"Sync to System: {'On' if self.sync_to_system_clock else 'Off'}"
        sync_btn.rect.topleft = (p_x, y_pos)
        sync_btn.draw(canvas, dt, UI_COLORS['accent'] if self.sync_to_system_clock else UI_COLORS['danger'])
        y_pos += y_s
        
        if not self.sync_to_system_clock:
            # Day cycle duration slider with value display
            label_font = get_font("Pixel", 16)
            canvas.blit(label_font.render(f"Day Duration:", 1, UI_COLORS['text']), (p_x, y_pos + 2))
            day_slider = self.ui_elements['day_cycle_duration_slider']
            day_slider.rect.topleft = (p_x + 110, y_pos)
            day_slider.rect.width = width - 160
            day_slider.value = self.day_cycle_duration
            day_slider.draw(canvas)
            val_text = label_font.render(f"{int(self.day_cycle_duration)}s", 1, UI_COLORS['accent_lite'])
            canvas.blit(val_text, (width - 30, y_pos + 2))
            y_pos += y_ss + 5
            
            # Night cycle duration slider with value display
            canvas.blit(label_font.render(f"Night Duration:", 1, UI_COLORS['text']), (p_x, y_pos + 2))
            night_slider = self.ui_elements['night_cycle_duration_slider']
            night_slider.rect.topleft = (p_x + 110, y_pos)
            night_slider.rect.width = width - 160
            night_slider.value = self.night_cycle_duration
            night_slider.draw(canvas)
            val_text = label_font.render(f"{int(self.night_cycle_duration)}s", 1, UI_COLORS['accent_lite'])
            canvas.blit(val_text, (width - 30, y_pos + 2))


    def draw_ui_effects(self, canvas, dt):
        p_x, y_pos, y_s, y_ss = 20, 20, 60, 40
        width = canvas.get_width()
        small_font = get_font("Pixel", 18)

        def draw_section_header(label, y):
            text_surf = get_font("Pixel", 22).render(label, 1, UI_COLORS['accent_lite'])
            canvas.blit(text_surf, (p_x, y))
            line_y = y + text_surf.get_height() // 2
            pygame.draw.line(canvas, UI_COLORS['border_inner'], (p_x + text_surf.get_width() + 10, line_y), (width - p_x, line_y), 1)
            return y + 40

        y_pos = draw_section_header("Clouds & Snow", y_pos)

        for label, key in [("Cloud Amount", "cloud_slider"), ("Cloud Speed", "cloud_speed_slider"), ("Snow Amount", "snow_slider"), ("Snow Speed", "snow_speed_slider")]:
            canvas.blit(small_font.render(label, 1, UI_COLORS['text']), (p_x, y_pos))
            y_pos += y_ss
            self.ui_elements[key].rect.topleft = (p_x, y_pos)
            self.ui_elements[key].draw(canvas)
            y_pos += y_s

        y_pos = draw_section_header("Rain", y_pos)

        for label, key in [("Rain Amount", "rain_slider"), ("Rain Speed", "rain_speed_slider")]:
            canvas.blit(small_font.render(label, 1, UI_COLORS['text']), (p_x, y_pos))
            y_pos += y_ss
            self.ui_elements[key].rect.topleft = (p_x, y_pos)
            self.ui_elements[key].draw(canvas)
            y_pos += y_s

        btn = self.ui_elements['set_rain_color_btn']
        btn.rect.centerx = width / 2
        btn.rect.top = y_pos
        btn.draw(canvas, dt, UI_COLORS['accent'] if self.color_target == 'rain' else None)
        y_pos += btn.rect.height + 20

        cp = self.ui_elements['rain_color_picker']
        cp.pos = (width / 2, y_pos + cp.radius)
        cp.draw(canvas)
        y_pos += (cp.radius * 2) + 40

        for label, key in [("Rain Min Thickness", "rain_min_width_slider"), ("Rain Max Thickness", "rain_max_width_slider")]:
            canvas.blit(small_font.render(label, 1, UI_COLORS['text']), (p_x, y_pos))
            y_pos += y_ss
            self.ui_elements[key].rect.topleft = (p_x, y_pos)
            self.ui_elements[key].draw(canvas)
            y_pos += y_s