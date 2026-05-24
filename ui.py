import pygame
import random
import math
import animations
import config
# from game import wrap_text  # Moved to avoid circular import

# --- UI Colors ---
DARK_BG = (30, 30, 35)
WHITE = (255, 255, 255)
LIGHT_GRAY = (200, 200, 200)
GRAY = (100, 100, 100)
PURPLE = (138, 43, 226)
SLIDER_HANDLE_COLOR = (230, 230, 230)
GOLD = (255, 215, 0) # For buff cards

# --- Buff Card Class ---
class BuffCard:
    def __init__(self, x, y, w, h, buff, title_font, desc_font):
        self.rect = pygame.Rect(x, y, w, h)
        self.buff = buff
        self.title_font = title_font
        self.desc_font = desc_font
        self.hover_effect = animations.HoverEffect()
        # ADD: Particle system for extra visual flair
        self.particle_system = animations.ParticleSystem()
        self.particle_color = (255, 223, 100) # Gold-ish particles

    def update(self, dt, intensity=1.0):
        self.hover_effect.update(dt)
        self.particle_system.update(dt)
        
        # Emit particles when hovered, with intensity affecting emission
        if self.hover_effect.is_active and random.random() < 0.2 * intensity:
             self.particle_system.emit(
                self.rect.centerx + random.uniform(-self.rect.width/3, self.rect.width/3),
                self.rect.top + self.hover_effect.y_offset,
                self.particle_color,
                count=1,
                gravity=-0.05 # Particles float upwards
            )


    def draw(self, surface):
        y_offset = self.hover_effect.y_offset
        draw_rect = self.rect.move(0, y_offset)
        
        # Draw shadow
        if y_offset != 0:
            shadow_rect = self.rect.copy()
            shadow_rect.y += (5 - y_offset)
            shadow_surface = pygame.Surface(shadow_rect.size, pygame.SRCALPHA)
            shadow_alpha = 90 * (abs(y_offset) / abs(config.CARD_SELECT_LIFT))
            pygame.draw.rect(shadow_surface, (*config.SHADOW_COLOR[:3], shadow_alpha), shadow_surface.get_rect(), border_radius=12)
            surface.blit(shadow_surface, shadow_rect.topleft)

        # Draw card body
        pygame.draw.rect(surface, PURPLE, draw_rect, border_radius=10)
        pygame.draw.rect(surface, LIGHT_GRAY, draw_rect, 2, border_radius=10)
        
        # Draw particles underneath the text
        self.particle_system.draw(surface)
        
        # --- TEXT DRAWING (WITH DYNAMIC TITLE WRAPPING) ---
        
        # Wrap and draw title lines
        from game import wrap_text  # Local import to avoid circular import
        title_lines = wrap_text(self.buff.name, self.title_font, self.rect.width - 30)
        current_y = draw_rect.top + 20
        for line in title_lines:
            title_surf = self.title_font.render(line, True, GOLD)
            surface.blit(title_surf, title_surf.get_rect(centerx=draw_rect.centerx, top=current_y))
            current_y += self.title_font.get_height()

        # Add padding between title and description
        current_y += 15

        # Wrap and draw description lines
        desc_lines = wrap_text(self.buff.description, self.desc_font, self.rect.width - 40)
        for line in desc_lines:
            line_surf = self.desc_font.render(line, True, WHITE)
            surface.blit(line_surf, line_surf.get_rect(centerx=draw_rect.centerx, top=current_y))
            current_y += self.desc_font.get_height() + 5


    def handle_event(self, event, mouse_pos):
        is_hovered = self.rect.collidepoint(mouse_pos)
        if event.type == pygame.MOUSEMOTION:
            if is_hovered and not self.hover_effect.is_active:
                self.hover_effect.activate()
            elif not is_hovered and self.hover_effect.is_active:
                self.hover_effect.deactivate()
        
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and is_hovered:
            return True
        return False

class MysticPopBackground:
    def __init__(self, width, height, num_particles=50):
        self.width, self.height = width, height
        self.num_particles = num_particles
        self.particles = [self.create_particle() for _ in range(self.num_particles)]

    def create_particle(self, intensity_factor=1.0):
        x, y = random.randint(0, self.width), random.randint(0, self.height)
        radius = random.randint(1, 4)
        # MOD: Velocity is affected by intensity
        velocity = (random.uniform(-0.4, 0.4) * intensity_factor, random.uniform(-0.4, 0.4) * intensity_factor)
        alpha = random.randint(50, 150)
        # MOD: Alpha change speed is affected by intensity
        alpha_change = random.uniform(0.7, 1.8) * intensity_factor
        return {'pos': [x, y], 'radius': radius, 'vel': velocity, 'alpha': alpha, 'alpha_change': alpha_change}

    def update(self, intensity_factor=1.0):
        for i, p in enumerate(self.particles):
            p['pos'][0] += p['vel'][0]
            p['pos'][1] += p['vel'][1]
            p['alpha'] += p['alpha_change']
            
            if p['alpha'] <= 0 or p['alpha'] >= 200:
                p['alpha_change'] *= -1
                p['alpha'] = max(0, min(200, p['alpha']))
            
            # Reset particle if it goes off-screen
            if not (-p['radius'] < p['pos'][0] < self.width + p['radius'] and -p['radius'] < p['pos'][1] < self.height + p['radius']):
                self.particles[i] = self.create_particle(intensity_factor)

    def draw(self, surface):
        for p in self.particles:
            # Use a temporary surface for each particle to handle alpha correctly
            particle_surface = pygame.Surface((p['radius']*2, p['radius']*2), pygame.SRCALPHA)
            pygame.draw.circle(particle_surface, (*PURPLE, int(p['alpha'])), (p['radius'], p['radius']), p['radius'])
            # MOD: Use additive blending for a more "mystic" glow
            surface.blit(particle_surface, (p['pos'][0] - p['radius'], p['pos'][1] - p['radius']), special_flags=pygame.BLEND_RGBA_ADD)

class MenuButton:
    def __init__(self, x, y, w, h, text, font, color=GRAY, text_color=WHITE):
        self.rect, self.text, self.font = pygame.Rect(x, y, w, h), text, font
        self.base_color, self.text_color = color, text_color
        self.hover_effect = animations.HoverEffect()
    def draw(self, surface, dt):
        self.hover_effect.update(dt)
        draw_color = self.hover_effect.current_color if self.hover_effect.is_active else self.base_color
        draw_rect = self.rect.copy()
        y_offset = getattr(self.hover_effect, 'y_offset', 0)
        try:
            new_y = int(draw_rect.y + y_offset)
            if -2147483648 <= new_y <= 2147483647: draw_rect.y = new_y
        except (TypeError, ValueError): pass
        pygame.draw.rect(surface, draw_color, draw_rect, border_radius=8)
        pygame.draw.rect(surface, LIGHT_GRAY, draw_rect, 2, border_radius=8)
        if self.font:
            txt_surf = self.font.render(self.text, True, self.text_color)
            surface.blit(txt_surf, txt_surf.get_rect(center=draw_rect.center))
    def handle_event(self, event, mouse_pos):
        is_currently_hovered = self.rect.collidepoint(mouse_pos)
        if event.type == pygame.MOUSEMOTION:
            if is_currently_hovered and not self.hover_effect.is_active: self.hover_effect.activate()
            elif not is_currently_hovered and self.hover_effect.is_active: self.hover_effect.deactivate()
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.rect.collidepoint(mouse_pos): return True
        return False
    

class Slider:
    def __init__(self, x, y, w, h, min_val, max_val, current_val, font):
        self.rect, self.min_val, self.max_val, self.current_val, self.font = pygame.Rect(x, y, w, h), min_val, max_val, current_val, font
        self.knob_radius, self.is_dragging = h // 2 + 4, False
        val_range = self.max_val - self.min_val
        self.knob_x = self.rect.x + ((self.current_val - self.min_val) / val_range if val_range != 0 else 0) * self.rect.width
    def draw(self, surface):
        pygame.draw.rect(surface, (40, 40, 45), self.rect, border_radius=5)
        filled_width = self.knob_x - self.rect.x
        if filled_width > 0: pygame.draw.rect(surface, PURPLE, pygame.Rect(self.rect.x, self.rect.y, filled_width, self.rect.height), border_radius=5)
        pygame.draw.rect(surface, LIGHT_GRAY, self.rect, 2, border_radius=5)
        knob_pos = (int(self.knob_x), self.rect.centery)
        pygame.draw.circle(surface, SLIDER_HANDLE_COLOR, knob_pos, self.knob_radius)
        pygame.draw.circle(surface, GRAY, knob_pos, self.knob_radius, 2)
        value_surf = self.font.render(str(int(self.current_val)), True, WHITE)
        value_box_rect = pygame.Rect(self.rect.right + 15, self.rect.centery - 18, 60, 36)
        pygame.draw.rect(surface, (40, 40, 45), value_box_rect, border_radius=5)
        pygame.draw.rect(surface, LIGHT_GRAY, value_box_rect, 2, border_radius=5)
        surface.blit(value_surf, value_surf.get_rect(center=value_box_rect.center))
    def handle_event(self, event, mouse_pos):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            knob_clickable_rect = pygame.Rect(self.knob_x - self.knob_radius, self.rect.y, self.knob_radius * 2, self.rect.height)
            if knob_clickable_rect.collidepoint(mouse_pos) or self.rect.collidepoint(mouse_pos): self.is_dragging = True
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1: self.is_dragging = False
        if self.is_dragging and event.type == pygame.MOUSEMOTION:
            self.knob_x = max(self.rect.x, min(mouse_pos[0], self.rect.right))
            self.current_val = self.min_val + ((self.knob_x - self.rect.x) / self.rect.width) * (self.max_val - self.min_val)
            return self.current_val
        return None

def draw_landing_page(surface, background, title_anim, buttons, dt):
    """Draws the main landing page."""
    surface.fill(DARK_BG)
    if background:
        # MOD: Pass score (or a default value for menu) to background draw
        background.draw(surface, score=0)
    
    # Draw the animated title
    if title_anim:
        title_anim.draw(surface)
    
    if buttons:
        for button in buttons:
            button.draw(surface, dt)

def draw_options_page(surface, background, font, buttons, settings, dt):
    surface.fill(DARK_BG)
    if background:
        # MOD: Pass score (or a default value for menu) to background draw
        background.draw(surface, score=0)
    if buttons:
        for button in buttons.values():
            button.draw(surface, dt)
