import pygame
import sys
import math
import random
import config
import options
from pong import PongGame
from stats import player_stats
from card import draw_text_with_shadow
from game import FORTIORI_THRESHOLD, FORTIORI_WORD
from asset_manager import assets
import functools
ANIMATION_SPEED_MULTIPLIER = 1.0
@functools.lru_cache(maxsize=128)

# --- Utility Functions ---
def lerp(start, end, amount):
    """Linear interpolation between two values or tuples for smooth transitions."""
    if isinstance(start, tuple) and isinstance(end, tuple):
        return tuple(s + (e - s) * amount for s, e in zip(start, end))
    return start + (end - start) * amount

def lerp_color(color1, color2, amount):
    """Linearly interpolates between two RGB colors."""
    r = int(lerp(color1[0], color2[0], amount))
    g = int(lerp(color1[1], color2[1], amount))
    b = int(lerp(color1[2], color2[2], amount))
    return (r, g, b)


def create_gradient_text_surface(font, text, color_palette, shadow_color, gradient_timer):
    """
    Renders text with the specific animated gradient effect and shadow.
    OPTIMIZED: Uses transform.scale for the gradient.
    """
    text_surf = font.render(text, True, (255, 255, 255))
    shadow_surf = font.render(text, True, shadow_color)
    text_rect = text_surf.get_rect()

    # --- Animate gradient colors (no change) ---
    color_progress = (gradient_timer * 0.002) % 1.0
    num_colors = len(color_palette)
    idx1 = int(color_progress * (num_colors - 1))
    idx2 = min(num_colors - 1, idx1 + 1)
    blend = (color_progress * (num_colors - 1)) - idx1
    c1, c2 = color_palette[idx1], color_palette[idx2]

    # --- OPTIMIZATION: Create 1px-wide gradient and scale it ---
    gradient_strip = pygame.Surface((1, text_rect.height), pygame.SRCALPHA)
    for y in range(text_rect.height):
        y_progress = y / text_rect.height
        start_color = lerp_color(c1, c2, blend)
        end_color = lerp_color(c2, color_palette[(idx2 + 1) % num_colors], blend)
        line_color = lerp_color(start_color, end_color, y_progress)
        gradient_strip.set_at((0, y), line_color)
    
    # Scale the 1px strip to the full width
    gradient_surf = pygame.transform.scale(gradient_strip, text_rect.size)
    # --- END OPTIMIZATION ---

    # Apply the gradient to the white text
    gradient_surf.blit(text_surf, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)

    # Combine shadow and final gradient text
    final_surf = pygame.Surface((text_rect.width + 3, text_rect.height + 3), pygame.SRCALPHA)
    final_surf.blit(shadow_surf, (3, 3))
    final_surf.blit(gradient_surf, (0, 0))

    return final_surf
# A specific, vibrant red for the boss's name during the intro
BOSS_NAME_RED = (220, 40, 40)

# A generic class for pixelating-in UI elements
class PixelIn:
    def __init__(self, duration_ms):
        self.duration = duration_ms / ANIMATION_SPEED_MULTIPLIER
        self.timer = 0
        self.is_active = False

    def start(self):
        self.is_active = True
        self.timer = 0
    
    def update(self, dt):
        if self.is_active:
            self.timer += dt
            if self.timer >= self.duration:
                self.is_active = False
    
    def get_progress(self):
        if not self.is_active:
            return 1.0
        if self.duration == 0:
            return 1.0
        return min(1.0, self.timer / self.duration)

class ScoreModifierAnimation:
    """A simple animation to show a score modifier (e.g., '+10%', 'x2')."""
    # MODIFIED: Signature is back to original, logic is internal.
    def __init__(self, text, start_pos, end_pos, color, font, duration=1200, delay=0):
        self.text = text
        self.start_pos = start_pos
        self.end_pos = end_pos
        self.color = color
        
        # MODIFIED: Get correct font style internally.
        font_name = 'readable' if options.game_settings.get('readability_mode', False) else 'pixel'
        font_size = font.get_height()
        self.font = assets.get_font(font_name, font_size)

        self.duration = duration / ANIMATION_SPEED_MULTIPLIER
        self.delay = delay / ANIMATION_SPEED_MULTIPLIER
        self.timer = 0
        self.is_active = True
        self.current_pos = start_pos
        self.alpha = 0
        
        if self.font:
            self.text_surf = self.font.render(self.text, True, self.color)
        else:
            # Fallback to prevent crash
            self.text_surf = pygame.Surface((1,1), pygame.SRCALPHA)
            self.is_active = False

    def update(self, dt):
        if not self.is_active:
            return

        if self.delay > 0:
            self.delay -= dt
            return

        self.timer += dt
        progress = min(1.0, self.timer / self.duration)

        ease_progress = 1 - pow(1 - progress, 3)
        self.current_pos = (
            self.start_pos[0] + (self.end_pos[0] - self.start_pos[0]) * ease_progress,
            self.start_pos[1] + (self.end_pos[1] - self.start_pos[1]) * ease_progress
        )

        if progress < 0.2:
            self.alpha = min(255, (progress / 0.2) * 255)
        elif progress > 0.8:
            self.alpha = min(255, (1 - (progress - 0.8) / 0.2) * 255)
        else:
            self.alpha = 255
        self.alpha = max(0, self.alpha)
        
        if self.timer >= self.duration:
            self.is_active = False

    def draw(self, surface):
        if not self.is_active or self.delay > 0 or not self.font:
            return
        
        self.text_surf.set_alpha(self.alpha)
        text_rect = self.text_surf.get_rect(center=self.current_pos)
        surface.blit(self.text_surf, text_rect)


class SplashText:
    """Handles the pixelating text for the splash screen."""
    # MODIFIED: Signature is back to original, logic is internal.
    def __init__(self, text_parts, font, duration_ms, anim_in_ratio=0.4, anim_out_ratio=0.4):
        # --- FIX: Get the integer size from the font object before getting the new font ---
        font_name = 'readable' if options.game_settings.get('readability_mode', False) else 'pixel'
        font_size = font.get_height()
        self.font = assets.get_font(font_name, font_size)

        if self.font is not None:
            rendered_parts = []
            total_width = 0
            max_height = 0
            for text, color in text_parts:
                part_surf = self.font.render(text, True, color)
                rendered_parts.append(part_surf)
                total_width += part_surf.get_width()
                if part_surf.get_height() > max_height:
                    max_height = part_surf.get_height()
            self.text_surf = pygame.Surface((total_width, max_height), pygame.SRCALPHA)
            current_x = 0
            for part_surf in rendered_parts:
                self.text_surf.blit(part_surf, (current_x, 0))
                current_x += part_surf.get_width()
        else:
            self.text_surf = pygame.Surface((300, 100), pygame.SRCALPHA)
            self.text_surf.fill((0, 0, 0, 0))
        self.duration = duration_ms / ANIMATION_SPEED_MULTIPLIER
        self.anim_in_time = self.duration * anim_in_ratio
        self.anim_out_time = self.duration * anim_in_ratio
        self.hold_time = self.duration - (self.anim_in_time + self.anim_out_time)
        self.timer = 0

    def update(self, dt):
        if not self.is_finished():
            self.timer += dt

    def is_finished(self):
        return self.timer >= self.duration

    def draw(self, surface):
        if self.is_finished() and self.anim_out_time > 0:
            return
        progress = 1.0
        if self.timer < self.anim_in_time:
            progress = self.timer / self.anim_in_time
        elif self.timer >= self.anim_in_time + self.hold_time:
            time_in_out_phase = self.timer - (self.anim_in_time + self.hold_time)
            progress = 1.0 - (time_in_out_phase / self.anim_out_time)
        progress = max(0.0, min(1.0, progress))
        if progress <= 0:
            return
        w, h = self.text_surf.get_size()
        pixel_w = max(1, int(w * progress))
        pixel_h = max(1, int(h * progress))
        try:
            pixelated_surf = pygame.transform.scale(self.text_surf, (pixel_w, pixel_h))
            final_surf = pygame.transform.scale(pixelated_surf, (w, h))
            surface.blit(final_surf, final_surf.get_rect(center=(config.VIRTUAL_WIDTH / 2, config.VIRTUAL_HEIGHT / 2)))
        except pygame.error:
            pass

class TitleDropAnimation:
    # MODIFIED: Signature is back to original, logic is internal.
    def __init__(self, image_surface, font=None, text="Fortiori"):
       self.image_surface = image_surface
       # MODIFIED: Get correct font style internally.
       if font:
           font_name = 'readable' if options.game_settings.get('readability_mode', False) else 'pixel'
           font_size = font.get_height()
           self.font = assets.get_font(font_name, font_size)
       else:
           self.font = None
       self.text = text
       self.reset()
    
    def handle_event(self, event, mouse_pos):
        if not self.is_active:
            return
            
        # Detect Left Click on the title's area
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(mouse_pos):
                self.trigger_tap_effect() 
                
    def reset(self):
        self.original_image = self.image_surface
        if self.original_image is None:
            print("Warning: Title image surface not provided. Falling back to font rendering.")
            if self.font:
                self.original_image = self.font.render(self.text, True, (255, 255, 255))
            else:
                self.original_image = pygame.Surface((300, 100), pygame.SRCALPHA)
                self.original_image.fill((0,0,0,0))
        
        self.state = 'NORMAL'
        self.tap_count = 0
        self.is_active = True
        self.duration = 2000 / ANIMATION_SPEED_MULTIPLIER
        self.timer = 0
        self.progress = 0
        self.rect = self.original_image.get_rect(center=(config.VIRTUAL_WIDTH / 2, 130))
        
        self.is_hovered = False
        self.glitch_intensity = 15
        self.glitch_timer = 0
        self.glitch_rate_ms = 40
        self.tap_shake = None
        self.shake_offset = (0, 0)
        
        self.shatter_particles = ParticleSystem()
        self.pixel_in_text = PixelIn(1500)
        self.text_surface = self.font.render(self.text, True, (255, 255, 255)) if self.font else None
        self.pong_game = None
        self.pong_transition_letters = []
        self.pong_transition_timer = 0
        self.pong_transition_duration = 1000

    def trigger_tap_effect(self):
        if not self.tap_shake or not self.tap_shake.is_active:
            self.tap_shake = ScreenShake(intensity=12, duration_ms=250)

        if self.state in ['SHATTERING', 'PONG_TRANSITION'] or (self.state == 'TEXT' and self.pixel_in_text.is_active):
            return

        self.tap_count += 1

        if self.state == 'NORMAL' and self.tap_count >= 10:
            self.state = 'SHATTERING'
            self.timer = 0
            self.shatter_particles.emit(self.rect.centerx, self.rect.centery, (200, 200, 255), 300, gravity=0.05)
            self.tap_count = 0
        
        elif self.state == 'TEXT' and self.tap_count >= 5:
            self.state = 'PONG_TRANSITION'
            self.pong_transition_timer = 0
            self._setup_pong_transition()
            self.tap_count = 0

    def _setup_pong_transition(self):
        self.pong_transition_letters.clear()
        word = "Fortiori"
        
        total_width = self.font.size(word)[0]
        current_x = (config.VIRTUAL_WIDTH - total_width) / 2
        start_y = self.rect.centery
        
        score_width = sum(self.font.size(part)[0] for part in ["F", "o", "rt", " ", "r"])
        score_x = (config.VIRTUAL_WIDTH - score_width) / 2
        score_y = 80

        paddle_margin = 80
        targets = ['score_f', 'score_o', 'score_rt1', 'score_rt2', 'paddle_l', 'ball', 'score_r', 'paddle_r']

        for i, char in enumerate(word):
            char_surf = self.font.render(char, True, (255, 255, 255))
            char_w, char_h = char_surf.get_size()
            start_pos = (current_x + char_w / 2, start_y)
            
            target_pos = (0,0)
            role = targets[i]
            if role == 'score_f': target_pos = (score_x + self.font.size("F")[0]/2, score_y)
            elif role == 'score_o': target_pos = (score_x + self.font.size("F ")[0] + self.font.size("o")[0]/2, score_y)
            elif role == 'score_rt1': target_pos = (score_x + self.font.size("F o ")[0] + self.font.size("r")[0]/2, score_y)
            elif role == 'score_rt2': target_pos = (score_x + self.font.size("F o r")[0] + self.font.size("t")[0]/2, score_y)
            elif role == 'score_r': target_pos = (score_x + self.font.size("F o rt  ")[0] + self.font.size("r")[0]/2, score_y)
            elif role == 'paddle_l': target_pos = (paddle_margin, config.VIRTUAL_HEIGHT / 2)
            elif role == 'paddle_r': target_pos = (config.VIRTUAL_WIDTH - paddle_margin, config.VIRTUAL_HEIGHT / 2)
            elif role == 'ball': target_pos = (config.VIRTUAL_WIDTH / 2, config.VIRTUAL_HEIGHT / 2)

            self.pong_transition_letters.append({
                'surf': char_surf, 'start_pos': start_pos, 'current_pos': start_pos,
                'target_pos': target_pos, 'role': role
            })
            current_x += char_w

    def update(self, dt, mouse_pos):
        if self.timer < self.duration and self.state == 'NORMAL':
            self.timer += dt
            ratio = min(1.0, self.timer / self.duration)
            self.progress = 1 - pow(1 - ratio, 4)
        else:
            self.progress = 1.0

        self.is_hovered = self.rect.collidepoint(mouse_pos)
        if self.is_hovered and self.state == 'NORMAL':
            self.glitch_timer += dt

        self.shake_offset = (0, 0)
        if self.tap_shake and self.tap_shake.is_active:
            self.shake_offset = self.tap_shake.update(dt)
        else:
            self.tap_shake = None

        if self.state == 'SHATTERING':
            self.timer += dt
            self.shatter_particles.update(dt)
            if self.timer > 1200:
                self.state = 'TEXT'
                self.pixel_in_text.start()
        
        elif self.state == 'TEXT':
            self.pixel_in_text.update(dt)

        elif self.state == 'PONG_TRANSITION':
            self.pong_transition_timer += dt
            progress = min(1.0, self.pong_transition_timer / self.pong_transition_duration)
            ease_progress = 1 - pow(1 - progress, 3)
            
            for letter in self.pong_transition_letters:
                letter['current_pos'] = (
                    lerp(letter['start_pos'][0], letter['target_pos'][0], ease_progress),
                    lerp(letter['start_pos'][1], letter['target_pos'][1], ease_progress)
                )

            if progress >= 1.0:
                self.state = 'PONG_ACTIVE'
                self.pong_game = PongGame(self.font, player_stats)

        elif self.state == 'PONG_ACTIVE' and self.pong_game:
            pong_result = self.pong_game.update(mouse_pos, dt)
            if pong_result:
                event_type, final_score = pong_result
                if event_type == 'GAME_OVER':
                    self.state = 'TEXT'
                    self.pixel_in_text.start()
                    self.tap_count = 0
                    self.pong_game = None

    def draw(self, surface):
        if not self.is_active: return
        draw_rect = self.rect.move(self.shake_offset)
        
        if self.state == 'NORMAL':
            if not self.original_image or self.progress <= 0: return
            image_to_draw = self.original_image
            if self.progress < 1.0:
                w, h = self.original_image.get_size()
                pixel_w = max(1, int(w * self.progress)); pixel_h = max(1, int(h * self.progress))
                try:
                    pixelated_surf = pygame.transform.scale(self.original_image, (pixel_w, pixel_h))
                    image_to_draw = pygame.transform.scale(pixelated_surf, (w, h))
                except pygame.error: pass
            surface.blit(image_to_draw, draw_rect)
            if self.is_hovered and self.progress >= 1.0 and self.glitch_timer > self.glitch_rate_ms:
                self.glitch_timer = 0
                for _ in range(random.randint(5, self.glitch_intensity)):
                    slice_h = random.randint(2, 15); slice_y = random.randint(0, self.rect.height - slice_h)
                    offset_x = random.randint(-25, 25)
                    try:
                        slice_surf = self.original_image.subsurface((0, slice_y, self.rect.width, slice_h))
                        surface.blit(slice_surf, (draw_rect.x + offset_x, draw_rect.y + slice_y))
                    except ValueError: pass

        elif self.state == 'SHATTERING':
            self.shatter_particles.draw(surface)

        elif self.state == 'TEXT':
            if not self.text_surface: return
            prog = self.pixel_in_text.get_progress()
            if prog <= 0: return
            w, h = self.text_surface.get_size()
            pixel_w = max(1, int(w * prog)); pixel_h = max(1, int(h * prog))
            try:
                pixelated = pygame.transform.scale(self.text_surface, (pixel_w, pixel_h))
                final_surf = pygame.transform.scale(pixelated, (w, h))
                surface.blit(final_surf, final_surf.get_rect(center=self.rect.center))
            except pygame.error: pass
        
        elif self.state == 'PONG_TRANSITION':
            for letter in self.pong_transition_letters:
                rect = letter['surf'].get_rect(center=letter['current_pos'])
                surface.blit(letter['surf'], rect)

        elif self.state == 'PONG_ACTIVE' and self.pong_game:
            self.pong_game.draw(surface)

            
class ScreenShake:
    def __init__(self, intensity, duration_ms):
        self.intensity = intensity
        self.duration = duration_ms / ANIMATION_SPEED_MULTIPLIER
        self.timer = 0
        self.is_active = True
        self.offset = (0, 0)

    def update(self, dt):
        if not self.is_active:
            self.offset = (0, 0)
            return self.offset
        self.timer += dt
        if self.timer >= self.duration:
            self.is_active = False
            self.offset = (0, 0)
            return self.offset

        current_intensity = self.intensity * (1 - (self.timer / self.duration))
        offset_x = random.randint(-int(current_intensity), int(current_intensity))
        offset_y = random.randint(-int(current_intensity), int(current_intensity))
        self.offset = (offset_x, offset_y)
        return self.offset

class HoverEffect:
    def __init__(self, speed=None, amount=None):
        self.is_active = False
        self.timer = 0
        self.y_offset = 0
        self.target_y_offset = 0
        self.current_color = config.BUTTON_HOVER_COLORS[0]
        self.speed = speed if speed is not None else config.BUTTON_FLOAT_SPEED
        self.amount = amount if amount is not None else config.BUTTON_FLOAT_AMOUNT

    def activate(self):
        if not self.is_active:
            self.is_active = True
            self.timer = 0

    def deactivate(self):
        self.is_active = False

    def update(self, dt):
        if self.is_active:
            self.timer += dt * ANIMATION_SPEED_MULTIPLIER
            self.target_y_offset = math.sin(self.timer * self.speed) * self.amount
            color_progress = (self.timer * config.BUTTON_COLOR_SHIFT_SPEED) % len(config.BUTTON_HOVER_COLORS)
            idx1 = int(color_progress)
            idx2 = (idx1 + 1) % len(config.BUTTON_HOVER_COLORS)
            blend = color_progress - idx1
            c1, c2 = config.BUTTON_HOVER_COLORS[idx1], config.BUTTON_HOVER_COLORS[idx2]
            r = lerp(c1[0], c2[0], blend)
            g = lerp(c1[1], c2[1], blend)
            b = lerp(c1[2], c2[2], blend)
            self.current_color = (r, g, b)
        else:
            self.target_y_offset = 0

        self.y_offset = lerp(self.y_offset, self.target_y_offset, 0.15)
        if abs(self.y_offset - self.target_y_offset) < 0.1:
            self.y_offset = self.target_y_offset

class Particle:
    def __init__(self, x, y, color, size, lifespan, gravity=0.1):
        self.x, self.y, self.color, self.size, self.lifespan, self.initial_lifespan = x, y, color, size, lifespan, lifespan
        angle, speed = random.uniform(0, 2 * math.pi), random.uniform(1, 4)
        self.vx, self.vy, self.gravity = math.cos(angle) * speed, math.sin(angle) * speed, gravity

    def update(self, dt):
        time_factor = (dt / 16.667) * ANIMATION_SPEED_MULTIPLIER
        self.lifespan -= time_factor
        self.vy += self.gravity * time_factor
        self.x += self.vx * time_factor
        self.y += self.vy * time_factor
        self.size = max(0, self.size - 0.1 * time_factor)

    # --- PERFORMANCE FIX: Replaced draw method ---
    def get_draw_data(self):
        """
        OPTIMIZED: Returns data for blitting and caching.
        Returns (surface_key, position_rect)
        """
        if self.lifespan <= 0 or self.size <= 1:
            return None
        
        # Quantize alpha and size for better caching
        alpha = int(max(0, 255 * (self.lifespan / self.initial_lifespan)) / 20) * 20
        int_size = int(self.size)
        
        if alpha == 0:
            return None
            
        try:
            # Create a cache key
            color_key = (self.color[0], self.color[1], self.color[2])
            key = (int_size, color_key, alpha)
            
            # Return the key and the top-left position for blitting
            pos_rect = pygame.Rect(int(self.x) - int_size, int(self.y) - int_size, int_size*2, int_size*2)
            return (key, pos_rect)
            
        except (TypeError, ValueError):
            return None

class ParticleSystem:
    def __init__(self): 
        self.particles = []
        # Persistent cache for particle sprites
        self.sprite_cache = {}

    def emit(self, x, y, color, count, gravity=0.1):
        lifespan = random.uniform(20, 40)
        for _ in range(count): 
            self.particles.append(Particle(x, y, color, random.uniform(2, 5), lifespan, gravity))

    def update(self, dt):
        i = len(self.particles) - 1
        while i >= 0:
            particle = self.particles[i]
            particle.update(dt)
            if particle.lifespan <= 0 or particle.size <= 0:
                del self.particles[i]
            i -= 1

    def draw(self, surface): 
        """
        OPTIMIZED: Draws all particles using a single 'blits' call.
        This removes the 'BLEND_RGBA_ADD' flag for performance.
        """
        blits_list = []
        
        for p in self.particles:
            draw_data = p.get_draw_data()
            if not draw_data:
                continue
                
            key, pos_rect = draw_data
            
            # Check cache for this exact particle sprite
            sprite = self.sprite_cache.get(key)
            
            if not sprite:
                # Not cached, create it
                size, color, alpha = key
                try:
                    sprite = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
                    draw_color = (*color, alpha)
                    pygame.draw.circle(sprite, draw_color, (size, size), size)
                    # Store in cache
                    self.sprite_cache[key] = sprite
                except (pygame.error, ValueError):
                    continue # Skip if size is invalid (e.g., 0)
            
            # Add the sprite and its position to the list
            blits_list.append((sprite, pos_rect))
        
        # Perform the single, batched draw call
        if blits_list:
            try:
                surface.blits(blits_list, doreturn=0)
            except pygame.error as e:
                print(f"Warning: Particle blits failed. {e}")
class CardPopInAnimation:
    def __init__(self):
        self.is_active, self.timer, self.duration = False, 0, 800 / ANIMATION_SPEED_MULTIPLIER
        self.particle_system, self.particle_color = ParticleSystem(), (220, 220, 255)
        self.scale, self.angle, self.alpha = 0.0, 0.0, 0.0
    def start(self, position):
        self.is_active, self.timer, self.scale, self.angle, self.alpha = True, 0, 0.1, -20.0, 0.0
        self.particle_system.emit(position[0], position[1], self.particle_color, 30, gravity=0)
    def update(self, dt):
        if not self.is_active: return
        self.timer += dt; self.particle_system.update(dt)
        if self.timer < self.duration:
            ratio = min(1.0, self.timer / self.duration)
            progress = 1 - pow(1 - ratio, 4)
            self.scale, self.angle, self.alpha = lerp(0.1, 1.0, progress), lerp(-20, 0, progress), lerp(0, 255, ratio)
        else:
            self.scale, self.angle, self.alpha = 1.0, 0.0, 255.0
            if not self.particle_system.particles: self.is_active = False
    
    def get_progress(self):
        if self.is_active and self.timer < self.duration:
            ratio = min(1.0, self.timer / self.duration)
            progress = 1 - pow(1 - ratio, 4)
            return progress
        return 1.0

    def draw_particles(self, surface): self.particle_system.draw(surface)

class IntroAnimation:
    def __init__(self, cards):
        self.cards = cards
        self.is_active = False
        self.timer = 0
        self.card_index = 0
        self.delay_between_cards = 200 / ANIMATION_SPEED_MULTIPLIER

    def start(self):
        self.is_active = True
        self.timer = 0
        self.card_index = 0
        for card in self.cards:
            card.alpha = 0

    def update(self, dt):
        if not self.is_active or not isinstance(dt, (int, float)):
            return
        
        self.timer += dt
        if self.card_index < len(self.cards):
            if self.timer > self.delay_between_cards:
                self.timer = 0
                card_to_animate = self.cards[self.card_index]
                card_to_animate.alpha = 255
                card_to_animate.pop_in_animation.start(card_to_animate.rect.center)
                self.card_index += 1
        else:
            if not any(c.pop_in_animation.is_active for c in self.cards):
                self.is_active = False

class ScoringAnimation:
    # MODIFIED: Signature is back to original, logic is internal.
    def __init__(self, cards, number_font, product_font, font_path, sound_manager, game_state, travel_end_rect, play_style, mixed_styles):
        # --- Game State & Assets ---
        self.all_cards = cards
        self.game_module = game_state['game_module']
        self.permanent_buffs = game_state.get('permanent_buffs', set())
        self.active_debuffs = game_state.get('active_debuffs', {})
        self.score_to_beat = game_state.get('score', 0)
        
        # --- MODIFICATION: Reset Fortiori for new calculation, store target separately ---
        self.target_fortiori_prefix = game_state.get('fortiori_prefix', "")
        self.fortiori_prefix = "" 
        self.fortiori_index = 0
        # --- END MODIFICATION ---
        
        # MODIFIED: Get correct font style internally. font_path is ignored but kept for compatibility.
        font_name = 'readable' if options.game_settings.get('readability_mode', False) else 'pixel'
        self.number_font = assets.get_font(font_name, number_font.get_height())
        self.product_font = assets.get_font(font_name, product_font.get_height())
        self.sound_manager = sound_manager
        
        # --- Animation State Machine ---
        self.state = 'CARD_COMBINE'
        self.is_active = True
        self.animation_timer = 0
        self.is_game_over = False

        # --- Card Combination Properties ---
        self.time_between_cards = 500 / ANIMATION_SPEED_MULTIPLIER
        self.speed_up_per_card = 25 * ANIMATION_SPEED_MULTIPLIER
        self.min_time_between_cards = 80 / ANIMATION_SPEED_MULTIPLIER
        self.current_card_index = -1
        self.last_animated_card = None
        
        # --- Text Visual Properties ---
        self.current_pos = (config.VIRTUAL_WIDTH / 2, config.VIRTUAL_HEIGHT / 2)
        self.current_scale = 1.0
        self.target_scale = 1.0
        self.shake_intensity = 0
        self.max_shake_intensity = 12
        self.particle_system = ParticleSystem() # For combine glitter
        self.gradient_timer = 0.0
        self.gradient_speed = 0.8
        self.color_palette = [(255, 255, 0), (255, 165, 0), (255, 69, 0), (255, 165, 0)]
        theme = options.THEME_DATA.get(options.game_settings.get('active_theme', 'Royal'))
        self.text_color = theme['ui']['gold']
        self.shadow_color = theme['ui']['text_shadow']
        self.particle_color = theme['ui']['gold']
        
        # --- Modifier Properties ---
        self.modifiers_to_apply = []
        self.modifier_timer = 0
        self.modifier_duration = 1200 / ANIMATION_SPEED_MULTIPLIER
        self.current_modifier = None

        # --- Travel & End State Properties ---
        self.travel_start_pos = self.current_pos
        self.target_rect = travel_end_rect
        self.target_pos = travel_end_rect.center
        self.start_dims = (0, 0)
        self.target_dims = (0, 0)
        self.current_dims = (0, 0)
        self.rejection_alpha = 255.0
        self.explosion_particles = [] # MODIFICATION: For digit explosion

        # --- Card Processing ---
        boss_info = game_state.get('current_boss')
        self.boss_id = boss_info.get('id') if boss_info else None
        if self.boss_id == 'gambler':
            self.scoring_mode = 'add'
            self.is_gambler = True
        self.boss_info = boss_info

        # Add these attributes to __init__
        self.is_gambler = False
        self.is_road_sign = False
        self.is_pulldown = False
        self.is_eruption = False

        # For road_sign, we need to track risk values separately
        self.risk_values = []

        # --- ADD THESE LINES ---
        self.play_style = play_style
        self.mixed_styles = mixed_styles
        # --- END ADDITION ---
        
        # Determine scoring mode and special mechanics
        if self.boss_id == 'gambler':
            self.scoring_mode = 'add'
            self.is_gambler = True
        elif self.boss_id == 'road_sign':
            self.scoring_mode = 'multiply'
            self.is_road_sign = True
        elif self.boss_id == 'pulldown':
            self.scoring_mode = 'multiply'
            self.is_pulldown = True
            # Only use front card of each stack
            self.cards_to_score = []
            
            # --- START FIX ---
            # We must iterate over the base card list (game.cards) from the game module,
            # not the flat 'all_cards' list we were given.
            # self.game_module.cards refers to the main list of stacks.
            for base_card in self.game_module.cards:
                # Check if the base card is alive AND has a stack (ignoring single cards)
                if base_card.alive and base_card.stacked_cards:
                    # The top card is the last one in the list
                    top_card = base_card.stacked_cards[-1]
                    
                    # Ensure the top card itself is alive and not voided
                    if top_card.alive and 'voided_turn' not in top_card.statuses and 'dud' not in top_card.statuses:
                        val = top_card.value
                        self.cards_to_score.append({'card': top_card, 'value': val, 'is_front': True})
            # --- END FIX ---
        elif self.boss_id == 'eruption':
            self.scoring_mode = 'add'
            self.is_eruption = True
        else:
            
            if options.game_settings.get('scoring_operation', 'multiply') == 'add':
                self.scoring_mode = 'add'
            else:
                self.scoring_mode = 'multiply'

        if not hasattr(self, 'cards_to_score') or not self.cards_to_score:
            self.cards_to_score = [] # Initialize if it doesn't exist from pulldown
            for c in self.all_cards:
                if c.alive and 'voided_turn' not in c.statuses and 'dud' not in c.statuses:
                    if self.is_road_sign:
                        val = c.get_risk_percentage()
                        self.risk_values.append(c.get_risk_percentage())
                    else:
                        val = c.value
                    if self.boss_id == 'chemist':
                        if c.get_risk_percentage() <= 10:
                            val = 1
                    self.cards_to_score.append({'card': c, 'value': val})
        
        is_flower_bed_active = self.play_style == 'Flower Bed' or 'Flower Bed' in self.mixed_styles
        if is_flower_bed_active:
            self.result_value = 1
        else:
            self.result_value = 0 if self.scoring_mode == 'add' else 1
        
        
        self._advance_to_next_card()

    def _change_state(self, new_state):
        self.state = new_state
        self.animation_timer = 0
        
    def _advance_to_next_card(self):
        if self.last_animated_card: self.last_animated_card['card'].target_rotation = 0
        self.last_animated_card = None
        self.animation_timer = 0
        self.current_card_index += 1

        if self.current_card_index < len(self.cards_to_score):
            self.last_animated_card = self.cards_to_score[self.current_card_index]
            card_obj = self.last_animated_card['card']
            # --- MODIFICATION: Play sound on rotation ---
            self.sound_manager.play_sfx('cardRotate')
            # --- END MODIFICATION ---
            card_obj.target_rotation = 15 * (1 if self.current_card_index % 2 == 0 else -1)
            card_obj.tap_timer = 0.15
            card_obj.particle_system.emit(card_obj.rect.centerx, card_obj.rect.centery, card_obj.particle_color, 15)
        else:
            self._prepare_modifiers()
            self._change_state('APPLYING_MODIFIERS')
            if not self.modifiers_to_apply:
                self._prepare_for_travel()

    def _prepare_modifiers(self):
        from game import format_large_number, calculate_final_score_and_animate
        
        if self.is_road_sign:
            # --- START MODIFICATION ---
            # The user wants damage to be ONLY the product of the risks, not the sum of values added on.
            self.final_product_value = self.result_value
            # --- END MODIFICATION ---
        else:
            self.final_product_value = calculate_final_score_and_animate(
                self.result_value, 
                len(self.cards_to_score), 
                animate=False
            )
        
        self.modifiers_to_apply = []
        
        if 'troll' in self.active_debuffs:
            reduction = self.result_value - int(self.result_value * (1 - 0.15 * self.active_debuffs['troll']['count']))
            self.modifiers_to_apply.append({
                'text': f"-{format_large_number(reduction)} (Troll)", 
                'color': (220, 80, 80),
                'amount': reduction
            })
        
        # Add other modifiers here as needed
        
        if self.modifiers_to_apply:
            self.current_modifier_index = 0
            self._show_next_modifier()

    def _show_next_modifier(self):
        """Display the next modifier in the queue"""
        if self.current_modifier_index < len(self.modifiers_to_apply):
            mod_data = self.modifiers_to_apply[self.current_modifier_index]
            self.current_modifier = ScoreModifierAnimation(
                text=mod_data['text'],
                start_pos=self.current_pos,
                end_pos=self.current_pos,  # Or wherever you want it to end
                color=mod_data['color'],
                font=self.product_font,
                duration=1200,
                delay=0
            )
            self.current_modifier_index += 1
        else:
            self.current_modifier = None

    def _prepare_for_travel(self):
        self._change_state('TRAVEL_TO_SCORE')
        from game import format_large_number, get_font_for_number
        
        # --- NEW: Boss-specific validation ---
        rejection_reason = None
        
        if self.is_gambler:
            from bosses import is_prime
            if not is_prime(self.final_product_value):
                rejection_reason = "Sum is not prime!"
                self.is_game_over = True
        
        if self.is_road_sign:
            # Road Sign always succeeds calculation-wise, but we check score after
            pass
        
        if self.is_pulldown and len(self.cards_to_score) == 0:
            # No cards scored (all single cards, or all in stacks but filtered)
            rejection_reason = "No stackable cards!"
            self.is_game_over = True
        
        # Store rejection reason for UI display
        self.rejection_reason = rejection_reason or "Score too low"
        # --- END NEW ---
        
        boss_info = self.game_module.current_boss
        
        if boss_info:
            pass
        else:
            if not self.is_game_over:
                score_to_beat = self.score_to_beat
                if 'diminisher_loss' in self.permanent_buffs: score_to_beat *= 2
                if 'lords_greed' in self.active_debuffs: score_to_beat = int(score_to_beat * 1.10)
                
                # --- MODIFICATION: Compare Prefixes first ---
                if len(self.fortiori_prefix) < len(self.target_fortiori_prefix):
                    self.is_game_over = True
                elif len(self.fortiori_prefix) > len(self.target_fortiori_prefix):
                    self.is_game_over = False
                else:
                    # Prefixes are equal length, compare values
                    self.is_game_over = self.final_product_value <= score_to_beat
                # --- END MODIFICATION ---

        # --- THIS IS THE FIX ---
        # Calculate start_dims using the *full text* (prefix + number)
        # to get the correct aspect ratio, preventing stretching.
        start_text = f"{self.fortiori_prefix}{format_large_number(self.result_value)}"
        prod_text_surf = self.product_font.render(start_text, True, (0,0,0))
        # --- END FIX ---
        self.start_dims = prod_text_surf.get_size()
        
        font_name = 'readable' if options.game_settings.get('readability_mode', False) else 'pixel'
        
        # --- MODIFICATION START ---
        # Check if we are in a boss fight to determine the correct target font and size.
        if boss_info:
            # Use the logic from the new boss UI to get the correct font size
            scale_name = options.game_settings.get('text_scale', 'Medium')
            # This dictionary is defined in options.py
            TEXT_SCALES = {'Small': 1.0, 'Medium': 1.25, 'Large': 1.5} 
            scale = TEXT_SCALES.get(scale_name, 1.25)
            stat_font_size = int(assets.fonts['small'].get_height() * scale * 1.2)
            target_font = assets.get_font(font_name, stat_font_size)
        else:
            # Original logic for the standard score UI
            ui_font_small = assets.get_font(font_name, self.number_font.get_height() - 3)
            # Use target prefix for display logic size calculation
            score_str_for_size = f"{self.target_fortiori_prefix}{format_large_number(self.score_to_beat)}"
            target_font = get_font_for_number(score_str_for_size, ui_font_small, self.target_rect.width - 15)
        # --- MODIFICATION END ---
        
        aspect_ratio = self.start_dims[0] / self.start_dims[1] if self.start_dims[1] > 0 else 1
        target_h = target_font.get_height()
        target_w = target_h * aspect_ratio
        self.target_dims = (target_w, target_h)
        self.current_dims = self.start_dims
    def update(self, dt):
        if not self.is_active: return

        self.animation_timer += dt
        self.gradient_timer += dt * self.gradient_speed
        self.particle_system.update(dt)
        self.current_scale = lerp(self.current_scale, self.target_scale, 0.2)
        self.target_scale = lerp(self.target_scale, 1.0, 0.2)
        
        if self.state == 'CARD_COMBINE':
            if self.animation_timer > self.time_between_cards:
                if self.last_animated_card:
                    val = self.last_animated_card['value']
                    card_obj = self.last_animated_card['card'] # Get the card object

                    # --- NEW SCORING LOGIC ---
                    # 1. Get the global default operation from settings
                    global_default_op = options.game_settings.get('scoring_operation', 'multiply')

                    # 2. Check for Flower Bed special case
                    is_flower_bed_active = self.play_style == 'Flower Bed' or 'Flower Bed' in self.mixed_styles
                    card_has_lives = card_obj.lives > 0

                    # 3. Determine the operation for THIS card
                    use_addition = False # Default to multiplication

                    if is_flower_bed_active and card_has_lives:
                        # Flower Bed w/ lives: FLIPS the global default
                        # If default is 'multiply', this adds.
                        # If default is 'add', this multiplies.
                        use_addition = (global_default_op == 'multiply') 
                    elif self.scoring_mode == 'add': 
                        # Boss override (Gambler, Eruption) OR default 'add' mode for non-flower cards
                        use_addition = True
                    else:
                        # Default 'multiply' mode for non-flower cards
                        use_addition = (global_default_op == 'add')
                    # --- END NEW SCORING LOGIC ---

                    # 4. Apply the determined operation
                    if use_addition:
                        self.result_value += val
                    else: 
                        # Use multiplication (and Fortiori logic)
                        if self.fortiori_prefix:
                            # If prefix is active, just multiply
                            self.result_value *= val
                        else:
                            # If no prefix, check for threshold cross
                            test_product = self.result_value * val
                            if test_product >= FORTIORI_THRESHOLD:
                                # Crossed! Activate prefix, set value to 1
                                self.fortiori_prefix = FORTIORI_WORD[self.fortiori_index]
                                self.fortiori_index = (self.fortiori_index + 1) % len(FORTIORI_WORD)
                                self.result_value = 1
                            else:
                                # Didn't cross, just multiply
                                self.result_value = test_product
                        
                        # Handle chain-crossing (e.g., F -> FO -> FOR)
                        while self.result_value >= FORTIORI_THRESHOLD:
                            self.result_value = 1 # Reset to 1
                            self.fortiori_prefix += FORTIORI_WORD[self.fortiori_index]
                            self.fortiori_index = (self.fortiori_index + 1) % len(FORTIORI_WORD)
                    # --- END OPERATION ---

                    self.sound_manager.play_sfx('score_combine')
                    self.particle_system.emit(self.current_pos[0], self.current_pos[1], self.particle_color, 20)
                    self.target_scale = 1.5
                    self.shake_intensity = min(self.max_shake_intensity, self.shake_intensity + 1.5)
                    self.time_between_cards = max(self.min_time_between_cards, self.time_between_cards - self.speed_up_per_card)
                
                self._advance_to_next_card()

        elif self.state == 'APPLYING_MODIFIERS':
         if self.current_modifier:
            self.current_modifier.update(dt)
            if not self.current_modifier.is_active:
                self._show_next_modifier()
        
       
         if not self.current_modifier and self.animation_timer > 200:
            self._prepare_for_travel()
            return
         
        elif self.state == 'TRAVEL_TO_SCORE':
            duration = 800.0
            progress = min(1.0, self.animation_timer / duration)
            ease_p = 1 - pow(1 - progress, 4)
            self.current_pos = lerp(self.travel_start_pos, self.target_pos, ease_p)
            self.current_dims = lerp(self.start_dims, self.target_dims, ease_p)
            if progress >= 1.0:
                if self.is_game_over:
                    self._change_state('REJECT')
                    self.sound_manager.play_sfx('error')
                    self.game_module.screen_shake = ScreenShake(intensity=15, duration_ms=800)
                    from game import format_large_number
                    rejection_text = f"{self.fortiori_prefix}{format_large_number(self.result_value)}"
                    for char in rejection_text: 
                        self.explosion_particles.append(NumberExplosionParticle(self.target_pos[0], self.target_pos[1], char, (255, 80, 80)))
                else:
                    self._change_state('IMPACT')
                    self.sound_manager.play_sfx('score_land')
                    self.game_module.screen_shake = ScreenShake(intensity=12, duration_ms=300)

        elif self.state == 'IMPACT':
            if self.animation_timer > 400:
                self.is_active = False

        elif self.state == 'REJECT':
            self.rejection_alpha = max(0, self.rejection_alpha - 255 * (dt / 500.0)) # Fade out over 500ms
            
            any_particles_alive = False
            for p in self.explosion_particles:
                p.update(dt)
                if p.lifespan > 0:
                    any_particles_alive = True
            
            if not any_particles_alive and self.animation_timer > 500: # Wait for particles to fade
                self.is_active = False

    def draw(self, surface):
        if not self.is_active: return
        from game import format_large_number
        
        # --- Prepare the single gradient text surface ---
        prod_text = f"{self.fortiori_prefix}{format_large_number(int(self.result_value))}"
        combined_surf = create_gradient_text_surface(
            self.product_font, prod_text, self.color_palette, self.shadow_color, self.gradient_timer
        )
        
        # --- Determine current dimensions ---
        if self.state in ['TRAVEL_TO_SCORE', 'IMPACT', 'REJECT']:
            scaled_w, scaled_h = int(self.current_dims[0]), int(self.current_dims[1])
        else:
            scaled_w, scaled_h = int(combined_surf.get_width() * self.current_scale), int(combined_surf.get_height() * self.current_scale)

        # --- Final Drawing Logic ---
        draw_pos = self.current_pos
        
      
        if self.state != 'IMPACT' or self.animation_timer < 400:
            if self.state == 'IMPACT' and self.boss_info:
                pass # Do not draw the number; let the dedicated boss animation handle it.
            else:
                # Apply impact "thump"
                if self.state == 'IMPACT':
                    progress = self.animation_timer / 400.0
                    thump_scale = 1.0 + math.sin(progress * math.pi) * 0.25
                    scaled_w, scaled_h = int(scaled_w * thump_scale), int(scaled_h * thump_scale)

                # Scale the final surface
                final_surf = combined_surf
                if scaled_w > 0 and scaled_h > 0:
                    try:
                        final_surf = pygame.transform.scale(combined_surf, (scaled_w, scaled_h))
                    except (ValueError, pygame.error): pass

                # Apply fade out for impact or rejection
                if self.state == 'IMPACT':
                    progress = self.animation_timer / 400.0
                    final_surf.set_alpha(max(0, 255 * (1 - progress**2))) # Fade out quickly
                elif self.state == 'REJECT':
                    final_surf.set_alpha(self.rejection_alpha)
                
                surface.blit(final_surf, final_surf.get_rect(center=draw_pos))
        if self.state == 'APPLYING_MODIFIERS' and self.current_modifier:
           self.current_modifier.draw(surface)
        # Draw impact flash
        if self.state == 'IMPACT':
            progress = min(1.0, self.animation_timer / 300.0)
            flash_alpha = (1 - progress) * 200

            flash_rect = self.target_rect.inflate(20, 20)
            flash_surf = pygame.Surface(flash_rect.size, pygame.SRCALPHA)
            flash_surf.fill((220, 220, 255, flash_alpha))
            surface.blit(flash_surf, flash_rect)

        elif self.state == 'REJECT':
            pass

        # Draw combine particles and rejection particles
        self.particle_system.draw(surface)
        if self.state == 'REJECT':
            for p in self.explosion_particles:
                p.draw(surface)

        # Draw card value text flying during combine phase
        if self.state == 'CARD_COMBINE' and self.last_animated_card:
            progress = min(1.0, self.animation_timer / self.time_between_cards)
            card_obj, val = self.last_animated_card['card'], self.last_animated_card['value']
            start_pos = card_obj.get_screen_rect().center
            x = lerp(start_pos[0], self.current_pos[0], progress)
            y = start_pos[1] + (self.current_pos[1] - start_pos[1]) * (progress**2)
            
           
            global_default_op = options.game_settings.get('scoring_operation', 'multiply')
            is_flower_bed_active = self.play_style == 'Flower Bed' or 'Flower Bed' in self.mixed_styles
            card_has_lives = card_obj.lives > 0
            
            use_addition = False # Default to multiplication

            if is_flower_bed_active and card_has_lives:
                # Flower Bed w/ lives: FLIPS the global default
                use_addition = (global_default_op == 'multiply') 
            elif self.scoring_mode == 'add': 
                # Boss override OR default 'add' mode for non-flower cards
                use_addition = True
            else:
                # Default 'multiply' mode for non-flower cards
                use_addition = (global_default_op == 'add')
            
            op_char = '+ ' if use_addition else 'x '
            # --- END OPERATOR LOGIC ---
            
            draw_text_with_shadow(surface, f"{op_char}{val}", self.number_font, self.text_color, (x,y), self.shadow_color, align="center")
            
    def calculate_special_boss_damage(self):
        """Calculate damage based on boss-specific rules."""
        if self.is_gambler:
            # Gambler: sum must be prime, or rejection
            from bosses import is_prime
            return self.result_value if is_prime(self.result_value) else None
        
        elif self.is_road_sign:
            # Road Sign: risk% multiplication + value addition
            cards_value_sum = sum(c['card'].value for c in self.cards_to_score)
            return self.result_value + cards_value_sum
        
        elif self.is_pulldown:
            # Pulldown: only front cards of stacks
            if len(self.cards_to_score) == 0:
                return None  # No front cards = rejection
            return self.result_value
        
        else:
            # Normal: apply all buffs/debuffs
            return self.final_product_value
        
class NumberExplosionParticle:
    def __init__(self, x, y, digit, color):
        self.x = x
        self.y = y
        self.digit = digit
        self.base_color = color
        self.ember_color = (255, 120, 0)
        self.color = color
        angle = random.uniform(0, 2 * math.pi)
        speed = random.uniform(4, 9)
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed + random.uniform(1, 4)
        self.gravity = 0.22
        self.drag = 0.97
        self.size = random.uniform(1.0, 1.6)
        self.initial_size = self.size
        self.lifespan = random.uniform(1.2, 1.8)
        self.initial_lifespan = self.lifespan
        self.rotation = random.uniform(-15, 15)
        self.rotation_speed = random.uniform(-10, 10)
        self.wobble_timer = random.uniform(0, math.pi * 2)
        self.wobble_speed = random.uniform(6, 10)
        self.wobble_intensity = random.uniform(1.0, 2.5)

    def update(self, dt):
        if self.lifespan <= 0:
            return

        time_delta_seconds = dt / 1000.0
        self.lifespan -= time_delta_seconds * ANIMATION_SPEED_MULTIPLIER

        self.wobble_timer += self.wobble_speed * time_delta_seconds * ANIMATION_SPEED_MULTIPLIER
        wobble_x = math.sin(self.wobble_timer) * self.wobble_intensity
        wobble_y = math.cos(self.wobble_timer * 1.2) * self.wobble_intensity * 0.7

        time_factor = dt / 16.667

        self.vy += self.gravity * time_factor * ANIMATION_SPEED_MULTIPLIER
        drag_factor = self.drag ** (time_factor * ANIMATION_SPEED_MULTIPLIER)
        self.vx *= drag_factor
        self.vy *= drag_factor

        self.x += (self.vx + wobble_x) * time_factor * ANIMATION_SPEED_MULTIPLIER
        self.y += (self.vy + wobble_y) * time_factor * ANIMATION_SPEED_MULTIPLIER
        self.rotation += self.rotation_speed * time_factor * ANIMATION_SPEED_MULTIPLIER

        life_progress = 1.0 - max(0, self.lifespan / self.initial_lifespan)

        if life_progress > 0.3:
            ember_progress = min(1.0, (life_progress - 0.3) / 0.5)
            self.color = lerp_color(self.base_color, self.ember_color, ember_progress)

        if life_progress > 0.5:
            shrink_progress = (life_progress - 0.5) / 0.5
            self.size = self.initial_size * (1 - shrink_progress**2)

    def draw(self, surface):
        if self.lifespan <= 0 or self.size <= 0.1: return

        # MODIFIED: Get correct font style internally.
        small_font = assets.fonts.get('small')
        if small_font and options.game_settings.get('readability_mode', False):
            readable_font = assets.get_font('readable', small_font.get_height())
            if readable_font:
                small_font = readable_font

        if not small_font: return

        life_progress = 1.0 - max(0, self.lifespan / self.initial_lifespan)
        alpha = 255
        if life_progress > 0.75:
            fade_progress = (life_progress - 0.75) / 0.25
            alpha = int(255 * (1 - fade_progress))

        text_surf = small_font.render(self.digit, True, self.color)
        text_surf.set_alpha(alpha)

        w, h = text_surf.get_size()
        new_w, new_h = int(w * self.size), int(h * self.size)

        if new_w > 0 and new_h > 0:
            try: text_surf = pygame.transform.scale(text_surf, (new_w, new_h))
            except pygame.error: pass
        else:
            return

        if abs(self.rotation) > 0.1:
            try: text_surf = pygame.transform.rotate(text_surf, self.rotation)
            except pygame.error: pass

        text_rect = text_surf.get_rect(center=(int(self.x), int(self.y)))
        surface.blit(text_surf, text_rect)
                    
class ScoreUpdateAnimation:
    # MODIFIED: Signature is back to original, logic is internal.
    def __init__(self, start_pos, target_rect, product, old_score, font, is_game_over, target_font_height, game_module=None):
        self.start_pos = start_pos
        if isinstance(target_rect, pygame.Rect):
            self.target_rect = target_rect
        else:
            self.target_rect = pygame.Rect(0, 0, 1, 1)
            self.target_rect.center = target_rect
        self.score_pos = self.target_rect.center
        self.product = product
        
        # MODIFIED: Get correct font style internally.
        font_name = 'readable' if options.game_settings.get('readability_mode', False) else 'pixel'
        font_size = font.get_height()
        self.font = assets.get_font(font_name, font_size)

        self.is_game_over = is_game_over
        self.is_active = True
        self.timer = 0
        self.game_module = game_module
        self.state = 'PULLBACK'
        self.current_pos = self.start_pos
        self.pullback_pos = (self.start_pos[0], self.start_pos[1] + 40)
        self.particles = []

        # --- MODIFICATION: Gradient properties to match ScoringAnimation ---
        self.gradient_timer = random.random() * 1000 # Start at a random gradient spot
        self.gradient_speed = 0.8
        self.color_palette = [(255, 255, 0), (255, 165, 0), (255, 69, 0), (255, 165, 0)]
        theme = options.THEME_DATA.get(options.game_settings.get('active_theme', 'Royal'))
        self.shadow_color = theme['ui']['text_shadow']

        from game import format_large_number
        text_to_render = f"{format_large_number(self.product)}"
        # Create a dummy surface just to get dimensions
        dummy_surf = self.font.render(text_to_render, True, (0,0,0))
        start_w, start_h = dummy_surf.get_size()
        self.start_dims = (start_w, start_h)

        aspect_ratio = start_w / start_h if start_h > 0 else 1
        target_w = target_font_height * aspect_ratio
        self.target_dims = (target_w, target_font_height)

        self.pullback_dims = (self.start_dims[0] * 1.3, self.start_dims[1] * 1.3)
        self.current_dims = self.start_dims
        # --- END MODIFICATION ---

    def update(self, dt):
        if not self.is_active: return
        self.timer += dt
        self.gradient_timer += dt * self.gradient_speed # Animate the gradient

        if self.state == 'PULLBACK':
            progress = min(1.0, self.timer / 400.0)
            ease_p = 1 - pow(1 - progress, 2)
            self.current_pos = lerp(self.start_pos, self.pullback_pos, ease_p)
            self.current_dims = (
                lerp(self.start_dims[0], self.pullback_dims[0], ease_p),
                lerp(self.start_dims[1], self.pullback_dims[1], ease_p)
            )
            if progress >= 1.0:
                self.timer = 0
                self.state = 'LAUNCH'
                if self.game_module: self.game_module.sound_manager.play_sfx('swoosh')

        elif self.state == 'LAUNCH':
            duration = 500.0
            progress = min(1.0, self.timer / duration)
            ease_p = pow(progress, 3)
            self.current_pos = lerp(self.pullback_pos, self.score_pos, ease_p)
            self.current_dims = (
                lerp(self.pullback_dims[0], self.target_dims[0], ease_p),
                lerp(self.pullback_dims[1], self.target_dims[1], ease_p)
            )

            dist_sq = (self.current_pos[0] - self.score_pos[0])**2 + (self.current_pos[1] - self.score_pos[1])**2
            if dist_sq < 25**2:
                self.timer = 0
                if self.is_game_over:
                    self.state = 'REJECT'
                    if self.game_module:
                        self.game_module.sound_manager.play_sfx('error')
                        self.game_module.screen_shake = ScreenShake(intensity=15, duration_ms=500)
                    from game import format_large_number
                    rejection_text = f"{format_large_number(self.product)}"
                    for char in rejection_text: 
                        self.particles.append(NumberExplosionParticle(self.score_pos[0], self.score_pos[1], char, (255, 80, 80)))
                else:
                    self.state = 'IMPACT'
                    if self.game_module:
                        self.game_module.sound_manager.play_sfx('score_land')
                        self.game_module.screen_shake = ScreenShake(intensity=12, duration_ms=300)

        elif self.state == 'IMPACT':
            if self.timer > 300: 
                self.is_active = False

        elif self.state == 'REJECT':
            i = len(self.particles) - 1
            while i >= 0:
                p = self.particles[i]
                p.update(dt)
                if p.lifespan <= 0:
                    del self.particles[i]
                i -= 1
            if not self.particles and self.timer > 500:
                self.is_active = False

    def draw(self, surface, new_score=None):
        if not self.is_active: return

        if self.state == 'REJECT':
            for p in self.particles: 
                p.draw(surface)

        # Don't draw the main text if it's a successful impact (flash only)
        if self.state == 'IMPACT':
            if self.target_rect:
                progress = self.timer / 300.0
                flash_alpha = (1 - progress) * 180
                flash_surf = pygame.Surface(self.target_rect.size, pygame.SRCALPHA)
                flash_surf.fill((220, 220, 255, flash_alpha))
                surface.blit(flash_surf, self.target_rect.topleft)
            return

        # --- MODIFICATION: Use the unified gradient function ---
        from game import format_large_number
        text_to_render = f"{format_large_number(self.product)}"

        combined_surf = create_gradient_text_surface(
            self.font,
            text_to_render,
            self.color_palette,
            self.shadow_color,
            self.gradient_timer
        )

        scaled_w, scaled_h = int(self.current_dims[0]), int(self.current_dims[1])

        if scaled_w > 0 and scaled_h > 0:
            try:
                # --- PERFORMANCE FIX: Replaced smoothscale with scale ---
                final_surf = pygame.transform.scale(combined_surf, (scaled_w, scaled_h))
            except (ValueError, pygame.error):
                final_surf = combined_surf

            rect = final_surf.get_rect(center=self.current_pos)
            surface.blit(final_surf, rect)
        # --- END MODIFICATION ---


class PixelNumberUpdate:
    
    def __init__(self, label, start_val, end_val, font, center_pos, color, shadow_color, duration_ms=800, prefix="", old_prefix=""):
        from game import format_large_number
        self.label = label
        
        # MODIFIED: Get correct font style internally.
        font_name = 'readable' if options.game_settings.get('readability_mode', False) else 'pixel'
        font_size = font.get_height()
        self.font = assets.get_font(font_name, font_size)
        
        self.position = center_pos
        self.color = color
        self.duration = duration_ms / ANIMATION_SPEED_MULTIPLIER
        self.half_duration = self.duration / 2
        self.timer = 0
        self.is_active = True
        
        # --- THIS IS THE FIX ---
        self.new_prefix = prefix
        self.old_prefix = old_prefix
        
        # Use the correct prefix for each value string
        start_val_str = f"{self.old_prefix}{format_large_number(start_val)}"
        end_val_str = f"{self.new_prefix}{format_large_number(end_val)}"
        # --- END FIX ---
        
        shadow_offset = 2
        def create_shadowed_surface(text, font, color, shadow_color):
            text_shadow_surf = font.render(text, True, shadow_color)
            text_surf = font.render(text, True, color)
            w, h = text_surf.get_size()
            new_surf = pygame.Surface((w + shadow_offset, h + shadow_offset), pygame.SRCALPHA)
            new_surf.blit(text_shadow_surf, (shadow_offset, shadow_offset))
            new_surf.blit(text_surf, (0, 0))
            return new_surf

        self.label_surf = None
        if self.label:
            self.label_surf = create_shadowed_surface(self.label, self.font, self.color, shadow_color)

        self.start_val_surf = create_shadowed_surface(start_val_str, self.font, self.color, shadow_color)
        self.end_val_surf = create_shadowed_surface(end_val_str, self.font, self.color, shadow_color)
    def update(self, dt):
        if not self.is_active:
            return
        self.timer += dt
        if self.timer >= self.duration:
            self.is_active = False

    def draw(self, surface):
      if not self.is_active:
        return

      if self.half_duration == 0:
          progress = 1.0 # Instantly complete if duration is zero
      elif self.timer < self.half_duration:
        progress = 1.0 - (self.timer / self.half_duration)
        val_surf = self.start_val_surf
      else:
        progress = (self.timer - self.half_duration) / self.half_duration
        val_surf = self.end_val_surf

      progress = max(0.0, min(1.0, progress))
      if progress <= 0:
        return

      w, h = val_surf.get_size()
      pixel_w = max(1, int(w * progress))
      pixel_h = max(1, int(h * progress))
      try:
        pixelated_val_surf = pygame.transform.scale(val_surf, (pixel_w, pixel_h))
        final_val_surf = pygame.transform.scale(pixelated_val_surf, (w, h))
      except pygame.error:
        final_val_surf = val_surf

    # ONLY draw the number value, not the label
      val_rect = final_val_surf.get_rect(center=self.position)
      surface.blit(final_val_surf, val_rect)

class MapIconPixelate:
    def __init__(self, duration_ms=600):
        self.duration = duration_ms / ANIMATION_SPEED_MULTIPLIER
        self.half_duration = self.duration / 2
        self.timer = 0
        self.is_active = True

    def update(self, dt):
        if self.is_active:
            self.timer += dt
            if self.timer >= self.duration:
                self.is_active = False

    def is_pixelating_out(self):
        return self.timer < self.half_duration
    
    def get_progress(self):
        if self.half_duration == 0:
            return 1.0 # Instantly complete if duration is zero
            
        if self.timer < self.half_duration:
            return 1.0 - (self.timer / self.half_duration)
        else:
            return (self.timer - self.half_duration) / self.half_duration

class FireParticle:
    def __init__(self, x, y, intensity):
        self.x = x + random.uniform(-25, 25)
        self.y = y
        self.base_vx = random.uniform(-0.5, 0.5)
        self.vy = -random.uniform(1.0, 2.5) * (1 + intensity / 5)
        self.lifespan = random.uniform(40, 80)
        self.initial_lifespan = self.lifespan
        self.size = random.uniform(3, 8)
        self.color_choice = random.choice([(255, 100, 0), (255, 165, 0), (255, 69, 0), (255, 215, 0)])
        self.vx_cycle = random.uniform(0, 2 * math.pi)
        self.vx_cycle_speed = random.uniform(0.1, 0.3)

    def update(self, dt):
        time_factor = (dt / 16.667) * ANIMATION_SPEED_MULTIPLIER
        self.lifespan -= time_factor
        self.vx_cycle += self.vx_cycle_speed * time_factor
        self.x += (self.base_vx + math.sin(self.vx_cycle) * 0.5) * time_factor
        self.y += self.vy * time_factor
        self.size = max(0, self.size - 0.1 * time_factor)

    def draw(self, surface):
        if self.lifespan > 0 and self.size > 0:
            alpha = max(0, int(255 * (self.lifespan / self.initial_lifespan)))
            particle_surf = pygame.Surface((self.size * 2, self.size * 2), pygame.SRCALPHA)
            color_with_alpha = (*self.color_choice, alpha)
            pygame.draw.circle(particle_surf, color_with_alpha, (self.size, self.size), self.size)
            surface.blit(particle_surf, (self.x - self.size, self.y - self.size), special_flags=pygame.BLEND_RGBA_ADD)

class FireSystem:
    def __init__(self):
        self.particles = []

    def emit(self, x, y, count, intensity):
        for _ in range(count):
            self.particles.append(FireParticle(x, y, count, intensity))

    def update(self, dt):
        i = len(self.particles) - 1
        while i >= 0:
            particle = self.particles[i]
            particle.update(dt)
            if particle.lifespan <= 0 or particle.size <= 0:
                del self.particles[i]
            i -= 1

    def draw(self, surface):
        # This system is not batched as it's less critical (fire isn't common)
        # and already uses additive blending on pre-drawn surfaces.
        for p in self.particles:
            p.draw(surface)

class BossIntroAnimation:
    # MODIFIED: Signature is back to original, logic is internal.
    def __init__(self, boss_info, large_font, small_font, background_system):
        from game import format_large_number 
        self.boss_info = boss_info
        
        # MODIFIED: Get correct font style internally.
        font_name = 'readable' if options.game_settings.get('readability_mode', False) else 'pixel'
        self.large_font = assets.get_font(font_name, large_font.get_height())
        self.small_font = assets.get_font(font_name, small_font.get_height())
        
        self.bg_system = background_system
        
        self.is_active = False
        self.timer = 0
        self.state = 'IDLE'

        self.durations = {
            'NAME_IN': 1200 / ANIMATION_SPEED_MULTIPLIER,
            'NAME_MOVE': 800 / ANIMATION_SPEED_MULTIPLIER,
            'UI_APPEAR': 500 / ANIMATION_SPEED_MULTIPLIER,
        }
        
        self.boss_name_surf = self.large_font.render(self.boss_info['name'], True, BOSS_NAME_RED)
        self.hp_text_surf = self.small_font.render(f"HP: {format_large_number(self.boss_info['hp'])}", True, (255, 80, 80))
        self.turns_text_surf = self.small_font.render(f"Turns: {self.boss_info['turns_left']}", True, config.WHITE)
        
        # This is the starting position for the animation (center of the screen)
        self.name_start_pos = (config.VIRTUAL_WIDTH / 2, config.VIRTUAL_HEIGHT / 2)
        
        # --- MODIFICATION START ---
        # This layout logic is now copied directly from game.py's draw_boss_score_ui
        # to ensure the animation's end points match the final UI positions perfectly.

        # 1. SCALING
        scale_name = options.game_settings.get('text_scale', 'Medium')
        # This dictionary is defined in options.py
        TEXT_SCALES = {'Small': 1.0, 'Medium': 1.25, 'Large': 1.5} 
        scale = TEXT_SCALES.get(scale_name, 1.25)

        container_w = int(config.VIRTUAL_WIDTH * 0.65 * scale)
        container_h = int(150 * scale)
        container_rect = pygame.Rect(0, 45, container_w, container_h)
        container_rect.centerx = config.VIRTUAL_WIDTH / 2
        
        padding = int(15 * scale)
        stat_box_w, stat_box_h = int(220 * scale), int(50 * scale)

        # 2. CALCULATE FINAL POSITIONS
        # Boss Name final position
        name_y = padding * 1.8
        self.name_end_pos = (container_rect.centerx, container_rect.y + name_y)

        # HP and Turns final positions
        stats_y = container_rect.y + container_h - stat_box_h - padding
        total_stats_w = stat_box_w * 2 + padding
        stats_start_x = container_rect.x + (container_w - total_stats_w) / 2
        
        hp_box_rect = pygame.Rect(stats_start_x, stats_y, stat_box_w, stat_box_h)
        turns_box_rect = pygame.Rect(hp_box_rect.right + padding, stats_y, stat_box_w, stat_box_h)
        
        self.hp_pos = hp_box_rect.center
        self.turns_pos = turns_box_rect.center
        # --- MODIFICATION END ---

    def start(self):
        self.is_active = True
        self.timer = 0
        self.state = 'NAME_IN'
        self.bg_system.trigger_boss_transition(True)

    def _pixelate_surface(self, original_surf, progress):
        if progress <= 0: return None
        progress = max(0.0, min(1.0, progress))
        w, h = original_surf.get_size()
        pixel_w = max(1, int(w * progress))
        pixel_h = max(1, int(h * progress))
        try:
            pixelated = pygame.transform.scale(original_surf, (pixel_w, pixel_h))
            final_surf = pygame.transform.scale(pixelated, (w, h))
            return final_surf
        except pygame.error:
            return original_surf

    def update(self, dt):
        if not self.is_active:
            return
        
        self.timer += dt
        
        if self.state == 'NAME_IN' and self.timer >= self.durations['NAME_IN']:
            self.state, self.timer = 'NAME_MOVE', 0
        elif self.state == 'NAME_MOVE' and self.timer >= self.durations['NAME_MOVE']:
            self.state, self.timer = 'UI_APPEAR', 0
        elif self.state == 'UI_APPEAR' and self.timer >= self.durations['UI_APPEAR']:
            self.state, self.timer = 'FINISHED', 0
            self.is_active = False

    def draw(self, surface):
        if not self.is_active or self.state == 'IDLE':
            return
            
        self.bg_system.draw(surface, 0)

        if self.state == 'NAME_IN':
            progress = min(1.0, self.timer / self.durations['NAME_IN'])
            name_surf = self._pixelate_surface(self.boss_name_surf, progress)
            if name_surf:
                surface.blit(name_surf, name_surf.get_rect(center=self.name_start_pos))

        elif self.state in ['NAME_MOVE', 'UI_APPEAR', 'FINISHED']:
            move_progress = 1.0 if self.state != 'NAME_MOVE' else min(1.0, self.timer / self.durations['NAME_MOVE'])
            eased_progress = 1 - pow(1 - move_progress, 3)

            current_pos = (
                lerp(self.name_start_pos[0], self.name_end_pos[0], eased_progress),
                lerp(self.name_start_pos[1], self.name_end_pos[1], eased_progress)
            )
            
            final_scale_ratio = self.small_font.get_height() / self.large_font.get_height()
            current_scale = lerp(1.0, final_scale_ratio, eased_progress)
            
            w, h = self.boss_name_surf.get_size()
            scaled_w, scaled_h = int(w * current_scale), int(h * current_scale)
            
            if scaled_w > 0 and scaled_h > 0:
                try:
                    # --- PERFORMANCE FIX: Replaced smoothscale with scale ---
                    scaled_surf = pygame.transform.scale(self.boss_name_surf, (scaled_w, scaled_h))
                    surface.blit(scaled_surf, scaled_surf.get_rect(center=current_pos))
                except (ValueError, pygame.error):
                    surface.blit(self.boss_name_surf, self.boss_name_surf.get_rect(center=current_pos))

            if self.state in ['UI_APPEAR', 'FINISHED']:
                ui_progress = 1.0 if self.state == 'FINISHED' else min(1.0, self.timer / self.durations['UI_APPEAR'])
                
                hp_surf = self._pixelate_surface(self.hp_text_surf, ui_progress)
                if hp_surf:
                    surface.blit(hp_surf, hp_surf.get_rect(center=self.hp_pos))
                
                turns_surf = self._pixelate_surface(self.turns_text_surf, ui_progress)
                if turns_surf:
                    surface.blit(turns_surf, turns_surf.get_rect(center=self.turns_pos))

class CardFlipAnimation:
    def __init__(self, duration_ms=400):
        self.duration = duration_ms / ANIMATION_SPEED_MULTIPLIER
        self.timer = 0
        self.is_active = False
        self.is_showing_back = False

    def flip(self):
        if not self.is_active:
            self.is_active = True
            self.timer = 0
            self.is_showing_back = not self.is_showing_back

    def update(self, dt):
        if self.is_active:
            self.timer += dt
            if self.timer >= self.duration:
                self.is_active = False
                self.timer = 0

    def get_render_state(self):
        if not self.is_active:
            return 1.0, self.is_showing_back

        half_duration = self.duration / 2.0

        if self.timer < half_duration:
            scale_x = 1.0 - (self.timer / half_duration)
            should_draw_back_face = not self.is_showing_back
        else:
            scale_x = (self.timer - half_duration) / half_duration
            should_draw_back_face = self.is_showing_back

        return scale_x, should_draw_back_face
    
    
class PixelateAnimation:
    """A reversible animation for pixelating a surface in or out."""
    def __init__(self, duration_ms=500):
        self.duration = duration_ms / ANIMATION_SPEED_MULTIPLIER
        self.timer = 0
        self.is_active = False
        self.direction = 1  # 1 for 'in' (0 -> 1), -1 for 'out' (1 -> 0)

    def start_in(self):
        """Starts the pixelate-in animation."""
        self.is_active = True
        self.timer = 0
        self.direction = 1

    def start_out(self):
        """Starts the pixelate-out animation."""
        self.is_active = True
        self.timer = 0
        self.direction = -1

    def update(self, dt):
        """Updates the animation timer."""
        if self.is_active:
            self.timer += dt
            if self.timer >= self.duration:
                self.is_active = False
                self.timer = self.duration
    
    def get_progress(self):
        """Returns the current progress from 0.0 to 1.0."""
        if not self.is_active:
            # Return final state based on direction
            return 1.0 if self.direction == 1 else 0.0
        
        progress = self.timer / self.duration
        if self.direction == -1:
            progress = 1.0 - progress
        
        return max(0.0, min(1.0, progress))
    
class DissolvePixelationAnimation:
    """Simple fade dissolve animation for UI overlays"""
    
    def __init__(self, duration=400):
        self.duration = duration
        self.timer = 0
        self.is_active = False
        self.direction = 1  # 1 for in (fade in), -1 for out (fade out)
        
    def start(self):
        """Start the animation"""
        self.is_active = True
        self.timer = self.duration
        
    def update(self, dt):
        """Update animation timer"""
        if not self.is_active:
            return
            
        self.timer -= dt
        if self.timer <= 0:
            self.timer = 0
            self.is_active = False
    
    def get_progress(self):
        """Get animation progress (0.0 to 1.0)"""
        if self.duration == 0:
            return 1.0
        progress = 1.0 - (self.timer / self.duration)
        
        # If direction is -1 (out), reverse the progress
        if self.direction == -1:
            progress = 1.0 - progress
            
        return progress
    
    def get_alpha(self):
        """Get current alpha value for fading"""
        progress = self.get_progress()
        return int(255 * progress)