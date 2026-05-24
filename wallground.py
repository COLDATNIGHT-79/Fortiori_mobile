import pygame
import random
import math
import importlib
import functools
import pickle
import hashlib
import os
from pathlib import Path
from options import game_settings, THEME_DATA
from asset_manager import assets

# ============================================================================
# CACHE DIRECTORY SETUP & PICKLE UTILITIES
# ============================================================================

def get_cache_dir():
    """Get the cache directory in %APPDATA%\Fortiori\cache\wallground"""
    if os.name == 'nt':  # Windows
        appdata = os.environ.get('APPDATA', os.path.expanduser('~'))
        cache_dir = Path(appdata) / 'Fortiori' / 'cache' / 'wallground'
    else:  # Linux/Mac
        cache_dir = Path.home() / '.fortiori' / 'cache' / 'wallground'
    
    cache_dir.mkdir(parents=True, exist_ok=True)
    return cache_dir

CACHE_DIR = get_cache_dir()
CACHE_VERSION = "v1.1_wg" # Bumped version for new tint logic

def get_cache_key(*args):
    """Generate a unique hash key from arguments"""
    key_str = f"{CACHE_VERSION}:{str(args)}"
    return hashlib.md5(key_str.encode()).hexdigest()

def save_to_pickle(data, filename, subfolder="data"):
    try:
        cache_path = CACHE_DIR / subfolder
        cache_path.mkdir(parents=True, exist_ok=True)
        with open(cache_path / f"{filename}.pkl", 'wb') as f:
            pickle.dump(data, f, protocol=pickle.HIGHEST_PROTOCOL)
        return True
    except Exception as e:
        print(f"Pickle save error: {e}")
        return False

def load_from_pickle(filename, subfolder="data"):
    try:
        filepath = CACHE_DIR / subfolder / f"{filename}.pkl"
        if not filepath.exists(): return None
        with open(filepath, 'rb') as f:
            return pickle.load(f)
    except Exception as e:
        print(f"Pickle load error: {e}")
        return None

def serialize_surface(surface):
    return {
        'size': surface.get_size(),
        'flags': 'RGBA' if (surface.get_flags() & pygame.SRCALPHA) else 'RGB',
        'pixels': pygame.image.tostring(surface, 'RGBA' if (surface.get_flags() & pygame.SRCALPHA) else 'RGB')
    }

def deserialize_surface(data):
    surface = pygame.image.fromstring(data['pixels'], data['size'], data['flags'])
    return surface.convert_alpha() if data['flags'] == 'RGBA' else surface.convert()

def save_surfaces_to_cache(surfaces, cache_key):
    data = [serialize_surface(s) for s in surfaces]
    return save_to_pickle(data, cache_key, "surfaces")

def load_surfaces_from_cache(cache_key):
    data = load_from_pickle(cache_key, "surfaces")
    if data: return [deserialize_surface(d) for d in data]
    return None

# ============================================================================
# MATH & UTILS
# ============================================================================

SINE_LUT_SIZE = 360
SINE_LUT = [math.sin(math.radians(i)) for i in range(SINE_LUT_SIZE)]

def fast_sin(cycle_rads):
    index = int((cycle_rads / (2 * math.pi)) * SINE_LUT_SIZE) % SINE_LUT_SIZE
    return SINE_LUT[index]

@functools.lru_cache(maxsize=256)
def lerp_color_cached(c1, c2, amount_q):
    t = amount_q / 100.0
    return (int(c1[0] + (c2[0] - c1[0]) * t),
            int(c1[1] + (c2[1] - c1[1]) * t),
            int(c1[2] + (c2[2] - c1[2]) * t))

def lerp_color(c1, c2, t):
    return lerp_color_cached(c1, c2, int(max(0, min(1, t)) * 100))

def darken_color(color, factor):
    return tuple(max(0, int(c * factor)) for c in color[:3])

def draw_fast_gradient(surface, top_color, bottom_color):
    height = surface.get_height()
    if height <= 0: return
    gradient_strip = pygame.Surface((1, height))
    for y in range(height):
        progress = y / height
        color = lerp_color(top_color, bottom_color, progress)
        gradient_strip.set_at((0, y), color)
    pygame.transform.scale(gradient_strip, surface.get_size(), surface)

def create_pixelated_gradient_surface(points, width, height, pixel_size=3):
    temp_surface = pygame.Surface((width, height), pygame.SRCALPHA)
    mask_poly = pygame.Surface((width, height), pygame.SRCALPHA)
    pygame.draw.polygon(mask_poly, (255, 255, 255, 255), points)
    
    gradient_surface = pygame.Surface((width, height))
    draw_fast_gradient(gradient_surface, (255, 255, 255), (0, 0, 0))

    temp_surface.blit(gradient_surface, (0, 0))
    temp_surface.blit(mask_poly, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)

    small_w = max(1, width // pixel_size)
    small_h = max(1, height // pixel_size)
    try:
        small_surface = pygame.transform.scale(temp_surface, (small_w, small_h))
        pixelated_surface = pygame.transform.scale(small_surface, (width, height))
        return pixelated_surface
    except pygame.error:
        return temp_surface

def lerp(a, b, t):
    return a + (b - a) * t

# ============================================================================
# DYNAMIC ELEMENTS
# ============================================================================

class Bird:
    __slots__ = ('x', 'y', 'speed_x', 'speed_y', 'screen_width', 'screen_height', 
                 'image1', 'image2', 'current_image', 'rect', 'wing_flap_timer', 'wing_frame')

    def __init__(self, screen_width, screen_height, bird_images):
        self.screen_width, self.screen_height = screen_width, screen_height
        self.image1, self.image2 = bird_images
        self.current_image = self.image1
        self.reset()
        self.x = random.randint(0, self.screen_width)
        self.y = random.randint(int(self.screen_height * 0.1), int(self.screen_height * 0.5))
        
    def reset(self):
        self.speed_x = random.uniform(2.5, 4.5)
        self.speed_y = random.uniform(-0.5, 0.5)
        self.y = random.randint(int(self.screen_height * 0.1), int(self.screen_height * 0.5))
        self.x = -self.current_image.get_width() - random.randint(20, 3000)
        self.rect = self.current_image.get_rect(topleft=(self.x, self.y))
        self.wing_flap_timer = 0
        self.wing_frame = 0

    def update(self, dt, is_daytime):
        if not is_daytime:
            self.x = -self.current_image.get_width() - 10
            return
        dt_factor = dt / 16.6 
        self.x += self.speed_x * dt_factor
        self.y += self.speed_y * dt_factor
        self.wing_flap_timer += dt
        if self.wing_flap_timer > 150:
            self.wing_flap_timer = 0
            self.wing_frame = 1 - self.wing_frame
            self.current_image = self.image1 if self.wing_frame == 0 else self.image2
        if self.x > self.screen_width: self.reset()
        self.rect.topleft = (int(self.x), int(self.y))

    def get_blit(self, is_daytime):
        if not is_daytime or self.x < -self.current_image.get_width(): return None
        return (self.current_image, self.rect)

class ShowLight:
    __slots__ = ('width', 'height', 'x', 'angle', 'target_angle', 'speed', 'color', 'intensity', 'target_intensity')
    def __init__(self, screen_width, screen_height):
        self.width, self.height = screen_width, screen_height
        self.reset()
    def reset(self):
        self.x = random.randint(0, self.width)
        self.angle = random.uniform(-0.6, 0.6)
        self.target_angle = self.angle
        self.speed = random.uniform(0.005, 0.01)
        self.color = random.choice([(255, 100, 100), (100, 100, 255), (255, 255, 100), (100, 255, 100)])
        self.intensity = 0.0
        self.target_intensity = random.uniform(0.2, 0.6)
    def trigger(self):
        self.target_intensity = random.uniform(0.8, 1.2)
        self.target_angle = random.uniform(-0.8, 0.8)
    def update(self, dt, is_scoring=False):
        self.angle += (self.target_angle - self.angle) * 0.05 * (dt / 16.6)
        self.intensity += (self.target_intensity - self.intensity) * 0.02 * (dt / 16.6)
        if is_scoring: self.target_intensity = lerp(self.target_intensity, 1.5, 0.1)
        elif self.intensity > 0.7: self.target_intensity = random.uniform(0.2, 0.6)
        if abs(self.target_angle - self.angle) < 0.01: self.target_angle = random.uniform(-0.6, 0.6)
    def draw(self, surface):
        if self.intensity < 0.05: return
        end_y = self.height
        end_x = self.x + math.tan(self.angle) * end_y
        alpha = int(90 * self.intensity)
        if alpha <= 0: return
        points = [(self.x - 20, 0), (self.x + 20, 0), (end_x + 80, end_y), (end_x - 80, end_y)]
        pygame.draw.polygon(surface, (*self.color, alpha), points, 0)

class CrowdParticle:
    __slots__ = ('x', 'y', 'base_y', 'max_y', 'screen_width', 'cycle', 'speed', 'jump_height', 'color', 'size')
    def __init__(self, x, y, max_y, width):
        self.x, self.y = x, y
        self.base_y = y
        self.max_y = max_y
        self.screen_width = width
        self.cycle = random.uniform(0, math.pi * 2)
        self.speed = random.uniform(0.01, 0.03)
        self.jump_height = random.uniform(2, 8)
        self.color = darken_color((200, 200, 220), random.uniform(0.1, 0.4))
        self.size = random.randint(3, 6)
    def update(self, dt, is_scoring=False):
        self.cycle += self.speed * (dt / 16.6)
        jump_mod = 4.0 if is_scoring and random.random() < 0.1 else 1.0
        self.y = self.base_y - abs(fast_sin(self.cycle)) * self.jump_height * jump_mod
    def draw(self, surface):
        if self.y < self.max_y: pygame.draw.rect(surface, self.color, (self.x, self.y, self.size, self.size))

class MatrixRain:
    __slots__ = ('width', 'height', 'font_size', 'font', 'bright_green', 'dark_green', 
                 'background_color', 'chars_bright', 'chars_dark', 'columns', 'streams')
    def __init__(self, width, height):
        self.width, self.height = width, height
        self.font_size = 18
        self.font = assets.get_font('readable', self.font_size)
        self.bright_green, self.dark_green = (120, 255, 140), (0, 140, 40)
        self.background_color = (0, 0, 0, 240)
        self.chars_bright = {c: self.font.render(c, True, self.bright_green) for c in ['0', '1']}
        self.chars_dark = {c: self.font.render(c, True, self.dark_green) for c in ['0', '1']}
        self.columns = self.width // self.font_size
        self.streams = [self._create_stream(i) for i in range(self.columns)]
    def _create_stream(self, column_index):
        stream_length = random.randint(8, 25)
        return {
            'x': column_index * self.font_size,
            'y': random.randint(-400, -50),
            'speed': random.uniform(3, 7),
            'length': stream_length,
            'chars': [random.choice(['0', '1']) for _ in range(stream_length)]
        }
    def update(self, dt, *args):
        dt_factor = dt / 16.6
        for stream in self.streams:
            stream['y'] += stream['speed'] * dt_factor
            if (stream['y'] - stream['length'] * self.font_size) > self.height:
                stream.update(self._create_stream(int(stream['x'] / self.font_size)))
            if random.random() < 0.03:
                idx = random.randint(0, stream['length'] - 1)
                stream['chars'][idx] = '0' if stream['chars'][idx] == '1' else '1'
    def draw(self, surface):
        surface.fill(self.background_color)
        blits = []
        for stream in self.streams:
            for i, char_value in enumerate(stream['chars']):
                pos_y = stream['y'] - (i * self.font_size)
                if 0 <= pos_y < self.height:
                    char_surface = self.chars_bright[char_value] if i == 0 else self.chars_dark[char_value]
                    blits.append((char_surface, (stream['x'], pos_y)))
        if blits: surface.blits(blits, doreturn=0)

class StageScreen:
    __slots__ = ('screen_rect', 'width', 'height', 'current_pattern', 'target_pattern', 
                 'transition_progress', 'transition_speed', 'time', 'neon_pink', 'neon_blue', 
                 'neon_green', 'neon_yellow', 'cubes')
    def __init__(self, screen_rect, width, height):
        self.screen_rect = screen_rect
        self.width = width
        self.height = height
        self.current_pattern = 'day'
        self.target_pattern = 'day'
        self.transition_progress = 1.0
        self.transition_speed = 0.02
        self.time = 0.0
        self.neon_pink, self.neon_blue = (255, 20, 147), (0, 191, 255)
        self.neon_green, self.neon_yellow = (57, 255, 20), (255, 255, 0)
        self.cubes = []
        self._init_cubes()
    def _init_cubes(self):
        verts = [(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]
        edges = [(0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4), (0, 4), (1, 5), (2, 6), (3, 7)]
        for i in range(15):
            self.cubes.append({
                'verts': verts, 'edges': edges,
                'angles': [random.uniform(0, math.pi*2) for _ in range(3)],
                'speed': [random.uniform(0.4, 0.8) for _ in range(3)],
                'size': random.randint(20, 50),
                'center_offset': (random.randint(-self.screen_rect.width//2, self.screen_rect.width//2),
                                  random.randint(-self.screen_rect.height//2, self.screen_rect.height//2))
            })
    def _draw_geom_1(self, surf, center, size, color, thickness):
        half_h = size * 0.5; points = [(center[0] - size * 0.1, center[1] - half_h * 0.3), (center[0], center[1] - half_h), (center[0], center[1] + half_h)]; pygame.draw.lines(surf, color, False, points, thickness)
    def _draw_geom_2(self, surf, center, size, color, thickness):
        half_h = size * 0.5; half_w = size * 0.3; points = [(center[0] - half_w, center[1] - half_h * 0.5), (center[0] + half_w, center[1] - half_h), (center[0] + half_w, center[1]), (center[0] - half_w, center[1] + half_h), (center[0] + half_w, center[1] + half_h)]; pygame.draw.lines(surf, color, False, points, thickness)
    def _draw_geom_3(self, surf, center, size, color, thickness):
        half_h = size * 0.5; half_w = size * 0.3; points = [(center[0] - half_w, center[1] - half_h), (center[0] + half_w, center[1] - half_h), (center[0], center[1]), (center[0] + half_w, center[1] + half_h), (center[0] - half_w, center[1] + half_h)]; pygame.draw.lines(surf, color, False, points, thickness)
    def _draw_geom_go(self, surf, center, size, color, thickness):
        g_h = size * 0.8; g_w = size * 0.4; g_center = (center[0] - g_w * 1.1, center[1]); g_points = [(g_center[0] + g_w/2, g_center[1] - g_h/2), (g_center[0] - g_w/2, g_center[1] - g_h/2), (g_center[0] - g_w/2, g_center[1] + g_h/2), (g_center[0] + g_w/2, g_center[1] + g_h/2), (g_center[0] + g_w/2, g_center[1]), (g_center[0], g_center[1])]; pygame.draw.lines(surf, color, False, g_points, thickness); o_center = (center[0] + g_w * 0.9, center[1]); pygame.draw.circle(surf, color, o_center, int(g_h/2), thickness)
    def _draw_intro_graphic(self, surf, text, color, shadow_color, scale=1.0, alpha=255):
        if alpha <= 0: return
        size = 120 * scale; thickness = int(max(2, 12 * scale)); center = (self.screen_rect.width / 2, self.screen_rect.height / 2); shadow_offset = int(6 * scale); final_color = (*color, alpha); final_shadow_color = (*shadow_color, alpha); shadow_center = (center[0] - shadow_offset, center[1] + shadow_offset)
        if text == "3": self._draw_geom_3(surf, shadow_center, size, final_shadow_color, thickness)
        elif text == "2": self._draw_geom_2(surf, shadow_center, size, final_shadow_color, thickness)
        elif text == "1": self._draw_geom_1(surf, shadow_center, size, final_shadow_color, thickness)
        elif text == "GO!": self._draw_geom_go(surf, shadow_center, size, final_shadow_color, thickness)
        if text == "3": self._draw_geom_3(surf, center, size, final_color, thickness)
        elif text == "2": self._draw_geom_2(surf, center, size, final_color, thickness)
        elif text == "1": self._draw_geom_1(surf, center, size, final_color, thickness)
        elif text == "GO!": self._draw_geom_go(surf, center, size, final_color, thickness)
    def update(self, dt, in_boss_fight, is_stormy, night_intensity, is_scoring):
        dt_sec = dt / 1000.0
        self.time += dt_sec
        for cube in self.cubes:
            for i in range(3): cube['angles'][i] += cube['speed'][i] * dt_sec
        new_target = 'day'
        if in_boss_fight: new_target = 'boss'
        elif is_stormy: new_target = 'storm'
        elif night_intensity > 0.7: new_target = 'night'
        if new_target != self.target_pattern:
            self.target_pattern = new_target
            self.transition_progress = 0.0
        if self.transition_progress < 1.0:
            self.transition_progress = min(1.0, self.transition_progress + self.transition_speed)
            if self.transition_progress >= 1.0: self.current_pattern = self.target_pattern
    def draw(self, surface, intro_progress=None):
        bg_color = (15, 15, 20)
        screen_surface = pygame.Surface((self.screen_rect.width, self.screen_rect.height), pygame.SRCALPHA)
        screen_surface.fill(bg_color)
        if intro_progress is not None and intro_progress < 1.0:
            text_to_draw = ""; sub_progress = 0.0
            if 0 <= intro_progress < 0.25: text_to_draw = "3"; sub_progress = intro_progress / 0.25
            elif 0.25 <= intro_progress < 0.5: text_to_draw = "2"; sub_progress = (intro_progress - 0.25) / 0.25
            elif 0.5 <= intro_progress < 0.75: text_to_draw = "1"; sub_progress = (intro_progress - 0.5) / 0.25
            elif 0.75 <= intro_progress < 1.0: text_to_draw = "GO!"; sub_progress = (intro_progress - 0.75) / 0.25
            if text_to_draw:
                pulse = math.sin(sub_progress * math.pi); scale = 0.8 + pulse * 0.5; alpha = int(pulse * 255)
                self._draw_intro_graphic(screen_surface, text_to_draw, self.neon_yellow, (139, 117, 0), scale, alpha)
        else: self._draw_rotating_cubes(screen_surface)
        self._add_screen_glow(screen_surface)
        surface.blit(screen_surface, self.screen_rect.topleft)
    def _draw_rotating_cubes(self, surf):
        center_x, center_y = self.screen_rect.width / 2, self.screen_rect.height / 2
        color = self.neon_yellow
        if self.current_pattern == 'night': color = self.neon_blue
        elif self.current_pattern == 'storm': color = self.neon_yellow
        elif self.current_pattern == 'boss': color = self.neon_pink
        glow_color = (*color[:3], 40)
        for cube in self.cubes:
            ax, ay, az = cube['angles']; sx, cx = math.sin(ax), math.cos(ax); sy, cy = math.sin(ay), math.cos(ay); sz, cz = math.sin(az), math.cos(az); projected_points = []
            for x, y, z in cube['verts']:
                x, z = x * cy + z * sy, z * cy - x * sy; y, z = y * cx - z * sx, z * cx + y * sx; x, y = x * cz - y * sz, y * cz + x * sz
                perspective = 250 / (250 - z * cube['size']); px = x * cube['size'] * perspective + center_x + cube['center_offset'][0]; py = y * cube['size'] * perspective + center_y + cube['center_offset'][1]; projected_points.append((px, py))
            for i1, i2 in cube['edges']:
                pygame.draw.line(surf, glow_color, projected_points[i1], projected_points[i2], 4); pygame.draw.line(surf, color, projected_points[i1], projected_points[i2], 1)
    def _add_screen_glow(self, surf):
        glow_surf = pygame.Surface((self.screen_rect.width, self.screen_rect.height), pygame.SRCALPHA); glow_color = self.neon_green
        if self.current_pattern == 'boss': glow_color = self.neon_pink
        elif self.current_pattern == 'storm': glow_color = self.neon_blue
        for i in range(5):
            alpha = 40 - i * 8; rect = pygame.Rect(i, i, self.screen_rect.width - i*2, self.screen_rect.height - i*2); pygame.draw.rect(glow_surf, (*glow_color[:3], alpha), rect, 2)
        surf.blit(glow_surf, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)

class SilhouetteGenerationAnimation:
    def __init__(self, landscape_layers, width, height):
        self.landscape_layers = landscape_layers
        self.width, self.height = width, height
        self.is_active = True
        self.state = 'charging'
        self.progress = 0.0
        self.phase_start_time = pygame.time.get_ticks()
        self.charge_duration = 1000
        self.trace_duration = 3000
        self.sweep_duration = 1200
        self.combined_path = []
        for layer in sorted(self.landscape_layers, key=lambda l: l['depth']):
            outline_points = [p for p in layer['points'] if p[1] < height]
            self.combined_path.extend(outline_points)
        self.total_path_length = len(self.combined_path)
        self.traced_path_surface = pygame.Surface((width, height), pygame.SRCALPHA)
        self.glow_surface = pygame.Surface((60, 60), pygame.SRCALPHA)
        pygame.draw.circle(self.glow_surface, (200, 200, 255, 120), (30, 30), 30)
        pygame.draw.circle(self.glow_surface, (230, 230, 255, 150), (30, 30), 15)
        self.trace_color = (220, 220, 255)
        self.sweep_line_color = (255, 255, 255)

    def update(self, dt):
        if not self.is_active: return
        current_time = pygame.time.get_ticks()
        elapsed = current_time - self.phase_start_time
        if self.state == 'charging':
            self.progress = min(1.0, elapsed / self.charge_duration)
            if self.progress >= 1.0:
                self.state = 'tracing'; self.phase_start_time = current_time; self.progress = 0.0
        elif self.state == 'tracing':
            self.progress = min(1.0, elapsed / self.trace_duration)
            if self.progress >= 1.0:
                self.state = 'sweeping'; self.phase_start_time = current_time; self.progress = 0.0
        elif self.state == 'sweeping':
            self.progress = min(1.0, elapsed / self.sweep_duration)
            if self.progress >= 1.0: self.is_active = False

    def draw(self, surface, sky_background_instance):
        if not self.is_active: return
        if self.state == 'charging':
            if self.total_path_length > 0:
                start_pos = self.combined_path[0]
                pulse = (math.sin(self.progress * math.pi * 4) + 1) / 2
                charge_size = lerp(5, 15, self.progress) * lerp(0.8, 1.2, pulse)
                charge_alpha = lerp(50, 255, self.progress)
                pygame.draw.circle(surface, (*self.trace_color, charge_alpha), start_pos, int(charge_size), 2)
                pygame.draw.circle(surface, (*self.trace_color, charge_alpha/2), start_pos, int(charge_size * 1.5))
        elif self.state == 'tracing':
            num_points_to_draw = int(self.total_path_length * self.progress)
            if num_points_to_draw > 1:
                start_index = int(self.total_path_length * max(0, self.progress - 0.01))
                points_segment = self.combined_path[start_index:num_points_to_draw]
                if len(points_segment) >= 2: pygame.draw.lines(self.traced_path_surface, self.trace_color, False, points_segment, 2)
            surface.blit(self.traced_path_surface, (0, 0))
            if num_points_to_draw < self.total_path_length and num_points_to_draw > 0:
                head_pos = self.combined_path[num_points_to_draw - 1]
                glow_rect = self.glow_surface.get_rect(center=head_pos)
                surface.blit(self.glow_surface, glow_rect, special_flags=pygame.BLEND_RGBA_ADD)
        elif self.state == 'sweeping':
            surface.blit(self.traced_path_surface, (0, 0))
            sweep_y = int(self.height * self.progress)
            clip_rect = pygame.Rect(0, 0, self.width, sweep_y)
            original_clip = surface.get_clip()
            surface.set_clip(clip_rect)
            sky_background_instance.draw_all_landscape_layers(surface)
            surface.set_clip(original_clip)
            line_rect = pygame.Rect(0, sweep_y - 2, self.width, 4)
            line_glow_rect = pygame.Rect(0, sweep_y - 8, self.width, 16)
            glow_surf = pygame.Surface(line_glow_rect.size, pygame.SRCALPHA)
            glow_color = (*self.sweep_line_color, 70)
            pygame.draw.rect(glow_surf, glow_color, glow_surf.get_rect(), border_radius=4)
            surface.blit(glow_surf, line_glow_rect.topleft, special_flags=pygame.BLEND_RGBA_ADD)
            pygame.draw.rect(surface, self.sweep_line_color, line_rect, border_radius=2)

class IceParticle:
    def __init__(self, screen_width, screen_height):
        self.screen_width, self.screen_height = screen_width, screen_height
        self.x, self.y = random.randint(0, screen_width), random.randint(-20, -5)
        self.speed, self.size = random.uniform(0.5, 1.5), random.randint(2, 4)
        self.cycle, self.sway_amount, self.sway_speed = random.uniform(0, math.pi * 2), random.uniform(0.5, 1.5), random.uniform(0.01, 0.03)
    def update(self, time_factor, speed_multiplier=1.0):
        self.cycle += self.sway_speed
        self.x += math.sin(self.cycle) * self.sway_amount
        self.y += self.speed * speed_multiplier * time_factor
        if self.y > self.screen_height + 20: self.y = random.randint(-20, -5); self.x = random.randint(0, self.screen_width)
    def draw(self, surface):
        pygame.draw.circle(surface, (200, 220, 255, 180), (int(self.x), int(self.y)), self.size)

class WeatherManager:
    def __init__(self):
        self.weather_states = ['clear', 'cloudy', 'overcast', 'rainy', 'stormy']
        self.current_weather, self.target_weather = 'clear', 'clear'
        self.transition_progress, self.transition_speed = 1.0, 0.01
        self.weather_timer, self.weather_duration = 0, 300
    def update(self, dt):
        self.weather_timer += 1
        if self.weather_timer > self.weather_duration: self.weather_timer = 0
        if self.transition_progress < 1.0:
            self.transition_progress += self.transition_speed
            if self.transition_progress >= 1.0:
                self.current_weather = self.target_weather; self.transition_progress = 1.0

class Raindrop:
    def __init__(self, screen_width, screen_height, color, min_width, max_width):
        self.screen_width, self.screen_height = screen_width, screen_height
        self.x, self.y = random.randint(-50, screen_width + 50), random.randint(-screen_height, -5)
        self.speed, self.length, self.width = random.uniform(4, 10), random.randint(10, 18), random.randint(min_width, max_width)
        r, g, b = color
        self.color = (max(0, min(255, r + random.randint(-15, 15))), max(0, min(255, g + random.randint(-15, 15))), max(0, min(255, b + random.randint(-15, 15))), random.randint(150, 180))
    def update(self, time_factor, wind_strength=0, speed_multiplier=1.0):
        self.x += wind_strength * time_factor
        self.y += self.speed * speed_multiplier * time_factor
        if self.y > self.screen_height + 20:
            self.y = random.randint(-200, -50); self.x = random.randint(-50, self.screen_width + 50); self.speed = random.uniform(4, 10)
    def draw(self, surface):
        end_pos_y = self.y + self.length
        pygame.draw.line(surface, self.color, (self.x, self.y), (self.x, end_pos_y), self.width)

class Lightning:
    def __init__(self, screen_width, screen_height):
        self.screen_width, self.screen_height = screen_width, screen_height
        self.active, self.duration, self.max_duration, self.points, self.cooldown = False, 0, 4, [], 0
    def trigger(self):
        if not self.active and self.cooldown <= 0:
            self.active = True; self.duration = self.max_duration; self._generate_bolt(); self.cooldown = random.randint(80, 160)
    def _generate_bolt(self):
        self.points = []
        start_x, start_y = random.randint(int(self.screen_width * 0.2), int(self.screen_width * 0.8)), random.randint(0, int(self.screen_height * 0.3))
        cx, cy = start_x, start_y
        while cy < self.screen_height * 0.8:
            nx, ny = cx + random.randint(-30, 30), cy + random.randint(20, 60)
            self.points.append(((cx, cy), (nx, ny))); cx, cy = nx, ny
    def update(self, dt):
        if self.active:
            self.duration -= 1
            if self.duration <= 0: self.active = False
        if self.cooldown > 0: self.cooldown -= 1
    def draw(self, surface):
        if self.active:
            flash_alpha = 40 * (self.duration / self.max_duration)
            flash_surf = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
            flash_surf.fill((200, 200, 220, int(flash_alpha)))
            surface.blit(flash_surf, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)
            for start, end in self.points:
                pygame.draw.line(surface, (220, 220, 255), start, end, 2); pygame.draw.line(surface, (180, 200, 255), start, end, 1)

class Cloud:
    def __init__(self, screen_width, screen_height, is_chill_mode=False):
        self.screen_width, self.screen_height, self.is_chill_mode = screen_width, screen_height, is_chill_mode
        self.x, self.y = random.randint(-200, screen_width + 200), random.randint(50, int(screen_height * 0.4))
        self.speed = random.uniform(0.1, 0.35); self.base_speed = self.speed; self.image = None
    @staticmethod
    def _create_pixelated_image(width, height, pixel_size, darkness):
        final_surface = pygame.Surface((width, height), pygame.SRCALPHA)
        pxs, pys = width // pixel_size, height // pixel_size
        for py in range(pys):
            for px in range(pxs):
                if random.random() > 0.5:
                    c = max(150, min(255, int(240 * (1 - darkness)) - random.randint(0, 25)))
                    pygame.draw.rect(final_surface, (c, c, c, random.randint(40, 90)), (px * pixel_size, py * pixel_size, pixel_size, pixel_size))
        return final_surface
    def reset(self, sky_background):
        self.x = self.screen_width + random.randint(50, 200); self.y = random.randint(50, int(self.screen_height * 0.4))
        wk = 'day' if self.is_chill_mode else ('night' if sky_background.night_intensity > 0.5 else ('storm' if sky_background.weather_manager.target_weather in ['overcast', 'rainy', 'stormy'] else 'day'))
        if sky_background.pre_rendered_clouds[wk]: self.image = random.choice(sky_background.pre_rendered_clouds[wk])
    def update(self, time_factor, sky_background, intensity_factor=1.0, speed_multiplier=1.0):
        sm = 1.0; tw = sky_background.weather_manager.target_weather
        if not self.is_chill_mode:
            if tw == 'stormy': sm = 2.5
            elif tw == 'rainy': sm = 1.8
            elif tw == 'overcast': sm = 0.5
        self.speed = self.base_speed * sm * intensity_factor * speed_multiplier
        self.x -= self.speed * time_factor
        if self.image and self.x + self.image.get_width() < 0: self.reset(sky_background)
    def draw(self, surface):
        if self.image: surface.blit(self.image, (int(self.x), int(self.y)))

class Star:
    def __init__(self, x, y, screen_height):
        self.x, self.y, self.max_y = x, y, screen_height
        self.radius, self.base_alpha = random.randint(1, 2), random.uniform(50, 200)
        self.current_alpha, self.twinkle_speed, self.cycle, self.color = self.base_alpha, random.uniform(0.02, 0.07), random.uniform(0, math.pi * 2), (240, 240, 255)
    def update(self, time_factor): self.cycle += self.twinkle_speed * time_factor
    def draw(self, surface, weather_manager=None):
        if self.y < self.max_y:
            alpha = self.current_alpha
            if weather_manager and weather_manager.target_weather in ['overcast', 'rainy', 'stormy']: alpha *= (1.0 - weather_manager.transition_progress)
            if alpha > 0: pygame.draw.circle(surface, (*self.color, int(max(0, min(255, alpha)))), (self.x, self.y), self.radius)

# ============================================================================
# SKY BACKGROUND
# ============================================================================

class SkyBackground:
    def __init__(self, width, height, is_chill_mode=False, landscape_layers=None):
        self.width, self.height = width, height
        self.is_chill_mode = is_chill_mode
        self.theme_name = game_settings.get('active_theme', 'Royal')
        self.theme = THEME_DATA.get(self.theme_name, THEME_DATA['Royal'])
        self.CHILL_SKY_TOP, self.CHILL_SKY_BOTTOM = (45, 40, 80), (80, 70, 120)

        self.world_width_multiplier = 4
        if self.theme_name == 'The Stage' or not game_settings.get('wallpaper_enable_scrolling', True):
            self.world_width_multiplier = 1
        
        self.scrollable_width = self.width * self.world_width_multiplier
        self.scroll_offsets = []
        self.scroll_speeds = []
        self.base_scroll_speed = 90.0 * game_settings.get('background_scroll_speed', 0.75)
        self.active_theme_module = None
        self.layer_height_maps = []

        self.stars, self.stars_generated = [], False
        self.current_sky_top, self.current_sky_bottom = self.theme['sky']['day_top'], self.theme['sky']['day_bottom']
        
        self.landscape_layers = landscape_layers
        if not self.landscape_layers:
            self.landscape_layers = self._load_or_create_landscape_data()

        self.layer_height_maps = self._load_or_build_height_maps()
        self.landscape_surfaces = self._load_or_render_landscape_surfaces()
        
        self.reusable_tint_surface = pygame.Surface((self.scrollable_width, self.height), pygame.SRCALPHA)
        self.cached_landscape_layers = {}
        self.last_tint_color = {}
        self.scroll_offsets = [0.0] * len(self.landscape_layers)
        self.update_scroll_speed()
        
        self.background_surface = pygame.Surface((self.width, self.height))
        self.night_intensity = 0.0
        self.boss_transition_progress = 0.0
        self.dynamic_elements_surface = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        self.last_known_score = 0
        self.last_rendered_top = None
        self.last_rendered_bottom = None
        
        self.weather_manager = WeatherManager()
        self.pre_rendered_clouds = {'day': [], 'night': [], 'storm': []}
        self._pre_render_clouds()
        self.clouds = [Cloud(width, height, self.is_chill_mode) for _ in range(15)]
        for cloud in self.clouds: cloud.reset(self)

        self.rain_color = (100, 150, 255)
        self.rain_min_width, self.rain_max_width = 1, 2
        self.raindrops = [Raindrop(width, height, self.rain_color, self.rain_min_width, self.rain_max_width) for _ in range(400)] 
        self.lightning = Lightning(width, height)
        self.lightning_score_threshold = 100_000
        self.ice_particles = [IceParticle(width, height) for _ in range(150)]
        self.rain_amount, self.cloud_amount, self.snow_amount = 0.0, 1.0, 0.0
        self.rain_speed, self.cloud_speed, self.snow_speed = 1.0, 1.0, 1.0
        self.frame_count = 0
        
        self.bird_images = self._pre_render_bird_images()
        self.birds = []
        self.theme_specific_effects = []
        self.stage_screen = None
        self._init_theme_effects()

    def _get_theme_id(self):
        """Unique ID for current theme settings to key the cache."""
        return get_cache_key(self.theme_name, self.scrollable_width, self.height)

    def _load_or_create_landscape_data(self):
        cache_key = self._get_theme_id()
        data = load_from_pickle(f"landscape_data_{cache_key}")
        if data: return data
        layers = self._create_layered_landscape()
        save_to_pickle(layers, f"landscape_data_{cache_key}")
        return layers

    def _load_or_build_height_maps(self):
        cache_key = self._get_theme_id()
        maps = load_from_pickle(f"height_maps_{cache_key}")
        if maps: return maps
        maps = self._build_layer_height_maps()
        save_to_pickle(maps, f"height_maps_{cache_key}")
        return maps

    def _load_or_render_landscape_surfaces(self):
        cache_key = self._get_theme_id()
        surfaces = load_surfaces_from_cache(f"landscape_surfs_{cache_key}")
        if surfaces: return surfaces
        surfaces = self._pre_render_landscape_layers()
        save_surfaces_to_cache(surfaces, f"landscape_surfs_{cache_key}")
        return surfaces

    def update_scroll_speed(self):
        multiplier = game_settings.get('background_scroll_speed', 0.75)
        self.base_scroll_speed = 90.0 * multiplier
        self.scroll_speeds = []
        for layer in self.landscape_layers:
            depth = layer.get('depth', 1.0)
            self.scroll_speeds.append(self.base_scroll_speed * lerp(0.2, 1.0, depth))

    def recreate_raindrops(self):
        self.raindrops = [Raindrop(self.width, self.height, self.rain_color, self.rain_min_width, self.rain_max_width) for _ in range(400)]

    def _pre_render_bird_images(self):
        surf1 = pygame.Surface((12, 8), pygame.SRCALPHA)
        pygame.draw.line(surf1, (20, 20, 20), (0, 4), (6, 1), 2)
        pygame.draw.line(surf1, (20, 20, 20), (6, 1), (12, 4), 2)
        surf2 = pygame.Surface((12, 8), pygame.SRCALPHA)
        pygame.draw.line(surf2, (20, 20, 20), (0, 2), (12, 2), 2)
        return (surf1.convert_alpha(), surf2.convert_alpha())

    def _pre_render_clouds(self):
        cloud_configs = {'day': {'darkness': (0.0, 0.1), 'count': 10}, 'night': {'darkness': (0.5, 0.7), 'count': 10}, 'storm': {'darkness': (0.6, 0.8), 'count': 10}}
        for key, config in cloud_configs.items():
            for _ in range(config['count']):
                width, height, pixel_size = random.randint(250, 400), random.randint(4, 12), random.randint(2, 4)
                darkness = random.uniform(config['darkness'][0], config['darkness'][1])
                self.pre_rendered_clouds[key].append(Cloud._create_pixelated_image(width, height, pixel_size, darkness))

    def _create_layered_landscape(self):
        theme_module_name = self.theme_name.lower().replace(" ", "_").replace("the_", "")
        try:
            self.active_theme_module = importlib.import_module(f"themes.{theme_module_name}")
            return self.active_theme_module.create_silhouette(self.scrollable_width, self.height)
        except (ImportError, AttributeError, ModuleNotFoundError):
            import themes.royal
            self.active_theme_module = themes.royal
            return themes.royal.create_silhouette(self.scrollable_width, self.height)
            
    def _build_layer_height_maps(self):
        if not self.landscape_layers: return []
        all_maps = []
        for layer in self.landscape_layers:
            height_map = [self.height] * self.scrollable_width
            points = layer['points']
            if not points: all_maps.append(height_map); continue
            for i in range(len(points) - 1):
                p1, p2 = points[i], points[i+1]; x1, y1 = p1; x2, y2 = p2
                if x1 > x2: x1, x2 = x2, x1; y1, y2 = y2, y1
                start_x = max(0, int(x1)); end_x = min(self.scrollable_width, int(x2) + 1); dx = x2 - x1
                for x in range(start_x, end_x):
                    interpolated_y = y1 + ((x - x1) / dx) * (y2 - y1) if dx > 0 else y1
                    if interpolated_y < height_map[x]: height_map[x] = int(interpolated_y)
            all_maps.append(height_map)
        return all_maps

    def _init_theme_effects(self):
        self.theme_specific_effects.clear()
        self.birds.clear()
        self.stage_screen = None
        self.cached_landscape_layers.clear()
        if not game_settings.get('wallpaper_enable_theme_effects', True): return

        if self.theme_name == 'The Stage':
            for _ in range(5): self.theme_specific_effects.append(ShowLight(self.width, self.height))
            crowd_y_base = self.height * 0.88
            for _ in range(200): self.theme_specific_effects.append(CrowdParticle(random.randint(0,self.width), crowd_y_base+random.uniform(0,40), crowd_y_base, self.width))
            stage_height = int(self.height * 0.12)
            screen_width = int(self.width * 0.30); screen_height = int(self.height * 0.22)
            screen_x = (self.width - screen_width) // 2
            screen_bottom = self.height - stage_height - int(self.height * 0.02)
            screen_rect = pygame.Rect(screen_x, screen_bottom - screen_height, screen_width, screen_height)
            self.stage_screen = StageScreen(screen_rect, self.width, self.height)
        elif self.theme_name == 'The Matrix':
            self.theme_specific_effects.append(MatrixRain(self.width, self.height))
        if self.theme_name in ['Royal', 'Ancient', 'Jungle', 'Flower Bed'] and game_settings.get('wallpaper_enable_birds', True):
            for _ in range(random.randint(3, 7)): self.birds.append(Bird(self.width, self.height, self.bird_images))

    def _pre_render_landscape_layers(self):
        layers = []
        for layer in self.landscape_layers:
            points, depth = layer['points'], layer['depth']
            pixel_size = max(2, 5 - int(depth * 3))
            layer_surface = create_pixelated_gradient_surface(points, self.scrollable_width, self.height, pixel_size)
            layers.append(layer_surface.convert_alpha())
        return layers

    def regenerate_landscape(self):
        self.landscape_layers = self._create_layered_landscape()
        self.layer_height_maps = self._build_layer_height_maps()
        self.landscape_surfaces = self._pre_render_landscape_layers()
        
        cache_key = self._get_theme_id()
        save_to_pickle(self.landscape_layers, f"landscape_data_{cache_key}")
        save_to_pickle(self.layer_height_maps, f"height_maps_{cache_key}")
        save_surfaces_to_cache(self.landscape_surfaces, f"landscape_surfs_{cache_key}")

        self.cached_landscape_layers.clear()
        self.last_tint_color.clear()
        self.scroll_offsets = [0.0] * len(self.landscape_layers)
        self.update_scroll_speed()
        self._init_theme_effects()
        return self.landscape_layers
    
    def _create_stars(self, count): self.stars.clear(); [self.stars.append(Star(random.randint(0, self.width), random.randint(0, self.height), self.height)) for _ in range(count)]

    def _get_weather_sky_colors(self, weather):
        sky_colors = self.theme['sky']
        if weather == 'clear': return sky_colors.get('day_top', (0,0,0)), sky_colors.get('day_bottom', (0,0,0))
        top_key = f"{weather}_top"; bottom_key = f"{weather}_bottom"
        return sky_colors.get(top_key, sky_colors['day_top']), sky_colors.get(bottom_key, sky_colors['day_bottom'])
    
    def update_for_menu(self, dt):
        self.update(dt, 0, False, False, 0, 99, 99, False)

    def update(self, dt, turn_count, in_boss_fight, is_chill_mode, score, turns_until_boss, turns_since_last_boss, is_scoring):
        time_factor = dt / 16.667 if dt > 0 else 0
        self.frame_count = (self.frame_count + 1) % 2
        particle_time_factor = time_factor * 2.0
        
        if game_settings.get('wallpaper_enable_scrolling', True) and self.theme_name != 'The Stage':
            dt_sec = dt / 1000.0
            for i in range(len(self.scroll_offsets)):
                self.scroll_offsets[i] = (self.scroll_offsets[i] + self.scroll_speeds[i] * dt_sec) % self.scrollable_width

        self.last_known_score = score
        self.is_chill_mode = is_chill_mode 
        self.boss_transition_progress = min(1.0, self.boss_transition_progress + 0.02) if in_boss_fight else max(0.0, self.boss_transition_progress - 0.02)

        self.weather_manager.update(dt) 

        # Map the 0-300 wallpaper turn_count cycle to color gradients exactly like background.py
        cycle_length = 300
        turn_in_cycle = turn_count % cycle_length
        if turn_in_cycle <= 100: target_intensity = 0.0
        elif turn_in_cycle <= 150: target_intensity = (turn_in_cycle - 100) / 50.0
        elif turn_in_cycle <= 225: target_intensity = 1.0
        else: target_intensity = 1.0 - ((turn_in_cycle - 225) / 75.0)

        self.night_intensity = lerp(self.night_intensity, target_intensity, 0.05)

        sky = self.theme['sky']
        from_top, from_bottom = self._get_weather_sky_colors(self.weather_manager.current_weather)
        to_top, to_bottom = self._get_weather_sky_colors(self.weather_manager.target_weather)
        weather_top = lerp_color(from_top, to_top, self.weather_manager.transition_progress)
        weather_bottom = lerp_color(from_bottom, to_bottom, self.weather_manager.transition_progress)

        if self.is_chill_mode:
            b_t = self.CHILL_SKY_TOP
            b_b = self.CHILL_SKY_BOTTOM
        else:
            b_t = lerp_color(weather_top, sky.get('night_top', sky['day_top']), self.night_intensity)
            b_b = lerp_color(weather_bottom, sky.get('night_bottom', sky['day_bottom']), self.night_intensity)

        final_target_top = lerp_color(b_t, sky.get('boss_top', sky['day_top']), self.boss_transition_progress)
        final_target_bottom = lerp_color(b_b, sky.get('boss_bottom', sky['day_bottom']), self.boss_transition_progress)

        self.current_sky_top = lerp_color(self.current_sky_top, final_target_top, 0.1)
        self.current_sky_bottom = lerp_color(self.current_sky_bottom, final_target_bottom, 0.1)
        
        if self.night_intensity > 0.6 and not self.stars_generated: self._create_stars(150); self.stars_generated = True
        elif self.night_intensity < 0.4 and self.stars_generated: self.stars_generated = False; self.stars.clear()

        is_daytime = self.night_intensity < 0.5
        for bird in self.birds: bird.update(dt, is_daytime)

        if game_settings.get('wallpaper_enable_theme_effects', True):
            for i, effect in enumerate(self.theme_specific_effects):
                if isinstance(effect, CrowdParticle):
                    if i % 2 == self.frame_count: effect.update(particle_time_factor, is_scoring)
                else: effect.update(dt, is_scoring)
            if self.stage_screen:
                self.stage_screen.update(dt, in_boss_fight, self.weather_manager.target_weather in ['rainy', 'stormy'], self.night_intensity, is_scoring)

        intensity_factor = 1.0
        if self.frame_count == 0:
          for star in self.stars: star.update(particle_time_factor)
          if self.snow_amount > 0:
            for particle in self.ice_particles: particle.update(particle_time_factor, speed_multiplier=self.snow_speed)
   
        if self.rain_amount > 0:
         rain_speed_final = self.rain_speed * intensity_factor
         for raindrop in self.raindrops: raindrop.update(time_factor, 0, rain_speed_final)

        if self.frame_count == 0:
            for i in range(0, len(self.clouds), 2): self.clouds[i].update(particle_time_factor, self, intensity_factor, speed_multiplier=self.cloud_speed)
        else:
            for i in range(1, len(self.clouds), 2): self.clouds[i].update(particle_time_factor, self, intensity_factor, speed_multiplier=self.cloud_speed)

        if self.weather_manager.target_weather == 'stormy' and score >= self.lightning_score_threshold:
            if random.random() < (0.015 * intensity_factor * self.weather_manager.transition_progress): self.lightning.trigger()
            if score > self.lightning_score_threshold: self.lightning_score_threshold *= 4
        self.lightning.update(dt)

    def draw_sky_and_elements(self, surface, score):
        self.last_known_score = score
        if self.current_sky_top != self.last_rendered_top or self.current_sky_bottom != self.last_rendered_bottom:
            draw_fast_gradient(self.background_surface, self.current_sky_top, self.current_sky_bottom)
            self.last_rendered_top = self.current_sky_top; self.last_rendered_bottom = self.current_sky_bottom; self.last_tint_color.clear()
        surface.blit(self.background_surface, (0, 0))
        self.dynamic_elements_surface.fill((0, 0, 0, 0))
        for star in self.stars: star.draw(self.dynamic_elements_surface, self.weather_manager)

        is_daytime = self.night_intensity < 0.5
        bird_blits = [b.get_blit(is_daytime) for b in self.birds if b.get_blit(is_daytime)]
        if bird_blits: self.dynamic_elements_surface.blits(bird_blits, doreturn=0)

        cloud_count = int(len(self.clouds) * self.cloud_amount)
        for i in range(cloud_count): self.clouds[i].draw(self.dynamic_elements_surface)

        if self.snow_amount > 0:
            snow_count = int(len(self.ice_particles) * self.snow_amount)
            for i in range(snow_count): self.ice_particles[i].draw(self.dynamic_elements_surface)

        if not self.is_chill_mode and self.rain_amount > 0:
            rain_count = int(len(self.raindrops) * self.rain_amount)
            for i in range(min(len(self.raindrops), rain_count)): self.raindrops[i].draw(self.dynamic_elements_surface)

        if self.weather_manager.target_weather == 'stormy' or (self.weather_manager.current_weather == 'stormy'):
            self.lightning.draw(self.dynamic_elements_surface)
        
        if game_settings.get('wallpaper_enable_theme_effects', True):
            for effect in self.theme_specific_effects: effect.draw(self.dynamic_elements_surface)
        surface.blit(self.dynamic_elements_surface, (0,0))

    def draw_landscape_layer(self, surface, layer_index):
        if not (0 <= layer_index < len(self.landscape_surfaces)): return
        
        weather = self.weather_manager.target_weather
        state_key = f"{self.theme_name}_{weather}_{layer_index}_{int(self.night_intensity*5)}_{int(self.boss_transition_progress*5)}"
        
        if state_key not in self.cached_landscape_layers:
            if len(self.cached_landscape_layers) > 20: self.cached_landscape_layers.clear()
            
            sky = self.theme['sky']
            top_key = f"{weather}_top" if weather != 'clear' else 'day_top'
            bottom_key = f"{weather}_bottom" if weather != 'clear' else 'day_bottom'
            w_bottom = sky.get(bottom_key, sky['day_bottom'])
            n_bottom = lerp_color(w_bottom, sky.get('night_bottom', sky['day_bottom']), 1.0 if self.night_intensity > 0.5 else 0.0)
            final_bottom = lerp_color(n_bottom, sky.get('boss_bottom', sky['day_bottom']), 1.0 if self.boss_transition_progress > 0.5 else 0.0)
            
            self.reusable_tint_surface.fill(lerp_color(darken_color(final_bottom, 0.5), (20, 10, 10), 1.0 if self.boss_transition_progress > 0.5 else 0.0))
            
            layer_surface = self.landscape_surfaces[layer_index]
            depth = self.landscape_layers[layer_index].get('depth', 1.0)
            alpha = int(255 * (0.4 + depth * 0.6))
            
            tinted = layer_surface.copy()
            tinted.blit(self.reusable_tint_surface, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
            tinted.set_alpha(alpha)
            
            self.cached_landscape_layers[state_key] = tinted.convert_alpha()
        
        cached_surface = self.cached_landscape_layers[state_key]
        
        if game_settings.get('wallpaper_enable_scrolling', True) and self.theme_name != 'The Stage':
            scroll_x = int(self.scroll_offsets[layer_index]) % self.scrollable_width
            visible_width_1 = min(self.width, self.scrollable_width - scroll_x)
            if visible_width_1 > 0: surface.blit(cached_surface, (0, 0), area=(scroll_x, 0, visible_width_1, self.height))
            remaining_width = self.width - visible_width_1
            if remaining_width > 0: surface.blit(cached_surface, (visible_width_1, 0), area=(0, 0, remaining_width, self.height))
        else: 
            surface.blit(cached_surface, (0, 0), area=(0, 0, self.width, self.height))

    def draw_all_landscape_layers(self, surface):
        for i in range(len(self.landscape_surfaces)): self.draw_landscape_layer(surface, i)

    def draw(self, surface, score, alpha_override=255, pixelate_progress=None):
        self.draw_sky_and_elements(surface, score)
        self.draw_all_landscape_layers(surface)
        if self.stage_screen and game_settings.get('wallpaper_enable_theme_effects', True): self.stage_screen.draw(surface)
        if alpha_override < 255:
            overlay = surface.copy(); overlay.set_alpha(max(0, min(255, alpha_override))); surface.blit(overlay, (0,0))
        if pixelate_progress is not None and pixelate_progress < 1.0:
            progress = max(0.01, pixelate_progress); w, h = surface.get_size()
            try:
                surface.blit(pygame.transform.scale(pygame.transform.scale(surface.copy(), (max(1, int(w * progress)), max(1, int(h * progress)))), (w, h)), (0, 0))
            except pygame.error: pass