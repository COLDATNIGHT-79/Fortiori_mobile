import pygame
import config
import re # Import the regular expression module
import options # Import options to get theme colors

# --- Import assets from game.py ---
# This is a safe way to get the icons without causing circular import errors.



# --- Tutorial Colors ---
WHITE = (255, 255, 255)
LIGHT_GRAY = (200, 200, 200)
GOLD = (255, 215, 0)

# --- NEW: Function to draw text and icons together ---

def draw_text_with_icons(surface, text, rect, font, color, shadow_color, icons_dict):
    """
    Renders text that includes image placeholders like [LMB], handling word and icon wrapping.
    'rect' defines the text box area.
    """
    x, y = rect.topleft
    max_width = rect.width
    space_width = font.size(' ')[0]
    line_height = font.get_height() + 4 # Add a little extra line spacing

    # Use regex to split the string by icon tags, but keep the tags in the list
    elements = re.split(r'(\[LMB\]|\[RMB\]|\[SCROLL\])', text)

    for text_chunk in elements:
        if not text_chunk:
            continue

        # If the chunk is a known icon tag
        if text_chunk in icons_dict:
            icon_surf = icons_dict.get(text_chunk)
            if not icon_surf: continue # Skip if icon wasn't loaded
                
            icon_width = icon_surf.get_width()
            
            # Wrap to the next line if the icon doesn't fit
            if x + icon_width > rect.left + max_width:
                x = rect.left
                y += line_height
            
            # Align icon vertically with the text line
            icon_y = y + (line_height - icon_surf.get_height()) // 2
            surface.blit(icon_surf, (x, icon_y))
            x += icon_width + space_width
        
        # Otherwise, it's a normal piece of text, process it word by word
        else:
            words = text_chunk.split(' ')
            for word in words:
                if not word:
                    continue
                
                word_width = font.size(word)[0]
                
                # Wrap to the next line if the word doesn't fit
                if x + word_width > rect.left + max_width:
                    x = rect.left
                    y += line_height
                
                # Draw shadow first
                shadow_surf = font.render(word, True, shadow_color)
                surface.blit(shadow_surf, (x + 1, y + 1))
                # Draw main text
                text_surf = font.render(word, True, color)
                surface.blit(text_surf, (x, y))
                
                x += word_width + space_width


# --- Tutorial-specific UI Components (Unchanged) ---

class BouncingArrow:
    """A simple bouncing arrow to point at UI elements for the tutorial."""
    def __init__(self, target_rect):
        self.target_rect = target_rect
        self.y_offset = 0
        self.speed = 2
        self.direction = 1

    def update(self):
        self.y_offset += self.speed * self.direction
        if abs(self.y_offset) > 15:
            self.direction *= -1

    def draw(self, surface):
        if not self.target_rect: return
        arrow_points = [
            (self.target_rect.centerx, self.target_rect.top - 30 + self.y_offset),
            (self.target_rect.centerx - 10, self.target_rect.top - 45 + self.y_offset),
            (self.target_rect.centerx + 10, self.target_rect.top - 45 + self.y_offset),
        ]
        pygame.draw.polygon(surface, WHITE, arrow_points)


def draw_highlight_rect(surface, rect):
    """Draws a glowing highlight effect around a specific rectangle."""
    highlight_rect = rect.inflate(10, 10)
    highlight_surface = pygame.Surface(highlight_rect.size, pygame.SRCALPHA)
    pygame.draw.rect(highlight_surface, (*GOLD, 80), highlight_surface.get_rect(), border_radius=12)
    surface.blit(highlight_surface, highlight_rect.topleft)


# --- MODIFIED: The main tutorial textbox drawing function ---

def draw_tutorial_textbox(surface, text, font, small_font, target_rect, icons_dict):
    """
    Draws the main tutorial text box, now using the icon-aware drawing function.
    """
    # Use a dummy rect if the target is None
    if target_rect is None:
        target_rect = pygame.Rect(config.VIRTUAL_WIDTH // 2, config.VIRTUAL_HEIGHT // 2, 0, 0)
        
    box_width = 450
    # Estimate height (this doesn't need to be perfect as the new function handles wrapping)
    estimated_lines = len(text) / 25
    box_height = 60 + estimated_lines * (small_font.get_height() + 5)
    
    # Position the box above the target element by default
    box_y = target_rect.top - box_height - 20
    # If that would put it off-screen, position it below instead
    if box_y < 10:
        box_y = target_rect.bottom + 20

    box_rect = pygame.Rect(target_rect.centerx - box_width / 2, box_y, box_width, box_height)

    # Make sure the box doesn't go off the sides of the screen
    if box_rect.left < 10: box_rect.left = 10
    if box_rect.right > config.VIRTUAL_WIDTH - 10: box_rect.right = config.VIRTUAL_WIDTH - 10

    # Draw the semi-transparent background box
    overlay = pygame.Surface(box_rect.size, pygame.SRCALPHA)
    overlay.fill((20, 20, 25, 230))
    surface.blit(overlay, box_rect.topleft)
    pygame.draw.rect(surface, LIGHT_GRAY, box_rect, 2, border_radius=10)

    # --- THIS IS THE MAJOR CHANGE ---
    # Define a padded area for the text and call the new drawing function
    text_area_rect = box_rect.inflate(-30, -30) # 15px padding on all sides
    
    theme = options.THEME_DATA[options.game_settings['active_theme']]
    ui_colors = theme['ui']

    draw_text_with_icons(
        surface, text, text_area_rect, small_font,
        ui_colors['text'], ui_colors['text_shadow'], icons_dict # This now uses the passed-in dictionary
    )