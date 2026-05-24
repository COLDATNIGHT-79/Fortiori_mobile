import pygame
import random
import math
import importlib
import functools
from collections import deque
from options import game_settings, THEME_DATA
from asset_manager import assets

SINE_LUT = [math.sin(i * 0.0174533) for i in range(360)]

def fast_sin(deg):
    return SINE_LUT[int(deg) % 360]

@functools.lru_cache(maxsize=256)
def lerp_color_cached(c1, c2, amount_q):
    t = amount_q / 100.0
    return (int(c1[0] + (c2[0] - c1[0]) * t),
            int(c1[1] + (c2[1] - c1[1]) * t),
            int(c1[2] + (c2[2] - c1[2]) * t))

def lerp_color(c1, c2, t):
    return lerp_color_cached(c1, c2, int(max(0, min(1, t)) * 100))

def lerp(a, b, t): return a + (b - a) * t

def darken_color(color, factor):
    return (int(color[0] * factor), int(color[1] * factor), int(color[2] * factor))

@functools.lru_cache(maxsize=32)
def get_gradient_surface(width, height, top_color, bottom_color):
    h = int(height)
    if h <= 0: return pygame.Surface((width, 1))
    
    strip = pygame.Surface((1, h))
    for y in range(h):
        strip.set_at((0, y), lerp_color(top_color, bottom_color, y/h))
    
    return pygame.transform.scale(strip, (width, h))

@functools.lru_cache(maxsize=64)
def create_pixelated_gradient_surface(points_tuple, width, height, pixel_size=3):
    points = list(points_tuple)
    surf = pygame.Surface((width, height), pygame.SRCALPHA)
    pygame.draw.polygon(surf, (255, 255, 255), points)
    grad = get_gradient_surface(width, height, (255, 255, 255), (0, 0, 0))
    surf.blit(grad, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    small = pygame.transform.scale(surf, (max(1, width // pixel_size), max(1, height // pixel_size)))
    return pygame.transform.scale(small, (width, height))

class SnowRenderer:
    __slots__ = ('width', 'height', 'particles', 'max_particles', 'images', 
                 'image_cache', 'cache_levels', 'drift_lut')
    
    def __init__(self, width, height, max_particles, images):
        self.width, self.height = width, height
        self.max_particles = max_particles
        self.images = images
        self.cache_levels = 8
        self.image_cache = {}
        self._build_image_cache()
        self.drift_lut = [math.sin(i * 0.1) for i in range(1000)]
        self.particles = [
            [float(random.randint(0, width)), float(random.randint(-height, -5)),
             random.randrange(len(images)), random.uniform(0, math.pi * 2),
             random.uniform(0.5, 1.5), random.uniform(0.01, 0.03),
             random.uniform(0.5, 1.5), random.randint(0, 999)]
            for _ in range(max_particles)
        ]

    def _build_image_cache(self):
        for idx, img in enumerate(self.images):
            self.image_cache[idx] = {}
            for level in range(self.cache_levels + 1):
                alpha = int(255 * (level / self.cache_levels))
                cached_img = img.copy()
                cached_img.set_alpha(alpha)
                self.image_cache[idx][level] = cached_img.convert_alpha()

    def _get_cached_image(self, idx, intensity):
        level = int(intensity * self.cache_levels)
        return self.image_cache[idx].get(level, self.images[idx])

    def update(self, dt, intensity, snow_speed, score_speed_mult):
        if intensity < 0.001: return
        num_active = int(self.max_particles * intensity)
        dt_f = dt / 16.6
        h_limit = self.height + 20
        
        for i in range(num_active):
            p = self.particles[i]
            p[7] = (p[7] + 1) % 1000
            p[0] += self.drift_lut[p[7]] * p[4]
            p[1] += p[6] * snow_speed * score_speed_mult * dt_f
            if p[1] > h_limit:
                p[0], p[1] = float(random.randint(0, self.width)), float(random.randint(-20, -5))

    def render(self, target_surface, intensity, snow_amount):
        if intensity < 0.001: return
        num_to_draw = int(self.max_particles * intensity * snow_amount)
        if num_to_draw <= 0: return
        
        blits = []
        for p in self.particles[:num_to_draw]:
            img = self._get_cached_image(p[2], intensity)
            blits.append((img, (int(p[0]), int(p[1]))))
        
        if blits: 
            target_surface.blits(blits, doreturn=0)

class OptimizedRainRenderer:
    __slots__ = ('width', 'height', 'max_particles', 'particles', 'images', 
                 'image_cache', 'cache_levels')
                 
    def __init__(self, width, height, max_particles, images):
        self.width, self.height = width, height
        self.max_particles = max_particles
        self.images = images
        self.cache_levels = 10
        self.image_cache = {}
        self._build_image_cache()
        self.particles = []
        for _ in range(max_particles):
            img_idx = random.randrange(len(self.images))
            attrs = self.images[img_idx]
            self.particles.append([
                random.randint(-50, self.width + 50),
                random.randint(-50, self.height + 50),
                attrs.get('speed', 6.0), attrs.get('depth', 1.0),
                img_idx
            ])

    def _build_image_cache(self):
        for idx, img_data in enumerate(self.images):
            base_img = img_data['image']
            self.image_cache[idx] = []
            for level in range(self.cache_levels + 1):
                alpha = int(255 * (level / self.cache_levels))
                cached_img = base_img.copy()
                cached_img.set_alpha(alpha)
                self.image_cache[idx].append(cached_img)

    def _get_cached_image(self, idx, intensity):
        level = int(intensity * self.cache_levels)
        return self.image_cache[idx][level]

    def update(self, dt, current_intensity, wind, speed_mult, now_ms=0):
        if current_intensity <= 0.01: return
        dt_factor = dt / 16.6
        wind_shift = wind * 1.5 * dt_factor
        num_active = int(self.max_particles * current_intensity)
        h_limit = self.height + 20
        w_limit = self.width + 50
        
        for i in range(num_active):
            p = self.particles[i]
            p[0] += wind_shift * p[3]
            p[1] += p[2] * speed_mult * dt_factor
            if p[1] > h_limit:
                p[1] = -20
                p[0] = random.randint(-50, w_limit)
            elif p[0] > w_limit: p[0] = -50
            elif p[0] < -50: p[0] = w_limit

    def render(self, target_surface, intensity):
        if intensity <= 0.01: return
        num_to_draw = int(self.max_particles * intensity)
        blits = []
        
        for i in range(num_to_draw):
            p = self.particles[i]
            if -20 < p[1] < self.height + 20:
                img = self._get_cached_image(p[4], intensity)
                blits.append((img, (int(p[0]), int(p[1]))))
                
        if blits:
            target_surface.blits(blits, doreturn=0)
    
    def cleanup(self): pass

class SkyBackground:
    def __init__(self, width, height, is_chill_mode=False, landscape_layers=None, silhouette_override=None, theme_name=None):
        self.width, self.height, self.is_chill_mode = width, height, is_chill_mode
        self.theme_name = theme_name if theme_name else game_settings.get('active_theme', 'Royal')
        self.theme = THEME_DATA.get(self.theme_name, THEME_DATA['Royal'])
        self.silhouette_override = silhouette_override
        
        self.throttle_factor = 1
        self.frame_counter = 0

        self.world_width_multiplier = 4
        if self.theme_name == 'The Stage' or game_settings.get('silhouette_mode', 'Scrolling') == 'Static':
            self.world_width_multiplier = 1
        
        self.scrollable_width = self.width * self.world_width_multiplier
        self.base_scroll_speed = 90.0 * game_settings.get('background_scroll_speed', 0.75) 
        
        self.stars, self.stars_generated = [], False
        self.current_sky_top, self.current_sky_bottom = self.theme['sky']['day_top'], self.theme['sky']['day_bottom']
        
        self.dynamic_elements_surface = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        
        self.night_intensity = 0.0
        self.boss_transition_progress = 0.0
        self.is_in_boss_transition = False

        self.landscape_layers = landscape_layers if landscape_layers else self._load_or_create_landscape_data()
        self.layer_height_maps = self._load_or_build_height_maps()
        self.landscape_surfaces = self._load_or_render_landscape_surfaces()
        
        self._state_tinted_layers = {} 
        self.reusable_tint_surface = pygame.Surface((self.scrollable_width, self.height), pygame.SRCALPHA)
        self.scroll_offsets = [0.0] * len(self.landscape_layers)
        self.update_scroll_speed() 

        self.particle_images = self._pre_render_particles()
        self.bird_images = self._pre_render_bird_images()
        
        self.weather_manager = WeatherManager()
        self.pre_rendered_clouds = {'day': [], 'night': [], 'storm': []}
        self._pre_render_clouds()
        
        self.theme_specific_effects = []
        self.stage_screen = None
        self.birds = []
        
        self._init_theme_effects()

        area_scale = (self.width * self.height) / (1920.0 * 1080.0)
        base_cloud_count = min(max(6, int(15 * area_scale)), 30)
        self.clouds = [Cloud(width, height, self.is_chill_mode) for _ in range(base_cloud_count)]
        for cloud in self.clouds:
            if self.pre_rendered_clouds['day']:
                cloud.image = random.choice(self.pre_rendered_clouds['day'])
                if cloud.image: cloud.rect = cloud.image.get_rect()

        self.MAX_RAINDROPS = min(max(150, int(400 * area_scale)), 800)
        self.MAX_ICE_PARTICLES = min(max(60, int(150 * area_scale)), 400)
        
        self.rain_renderer = OptimizedRainRenderer(self.width, self.height, self.MAX_RAINDROPS, self.particle_images['rain_pool'])
        self.snow_renderer = SnowRenderer(self.width, self.height, self.MAX_ICE_PARTICLES, self.particle_images['snow'])
        
        self.target_rain_intensity = 0.0
        self.current_rain_intensity = 0.0
        self.target_snow_intensity = 0.0
        self.current_snow_intensity = 0.0
        self.lightning = Lightning(width, height)
        self.silhouette_generation_animation = None
        
        self.cloud_amount = 1.0
        self.snow_amount = 1.0
        self.rain_speed = 1.0
        self.cloud_speed = 1.0
        self.snow_speed = 1.0
        self.weather_cloud_multiplier = 1.0
        self.score_speed_multiplier = 1.0
        self.score_speed_target = 1.0
        self.score_speed_lerp_rate = 0.05
        self._cloud_multiplier_cache = {'stormy': 1.6, 'rainy': 1.4, 'overcast': 1.2}
        self._acc_time_ms = 0.0

    def _load_or_create_landscape_data(self):
        theme_to_use = self.silhouette_override if self.silhouette_override else self.theme_name
        try:
            mod_name = f"themes.{theme_to_use.lower().replace(' ', '_').replace('the_', '')}"
            mod = importlib.import_module(mod_name)
            data = mod.create_silhouette(self.scrollable_width, self.height)
        except:
            import themes.royal
            data = themes.royal.create_silhouette(self.scrollable_width, self.height)
        return data

    def _load_or_build_height_maps(self):
        maps = []
        for layer in self.landscape_layers:
            h_map = [self.height] * self.scrollable_width
            pts = layer['points']
            if not pts:
                maps.append(h_map)
                continue
            for i in range(len(pts)-1):
                x1, y1 = pts[i]
                x2, y2 = pts[i+1]
                if x1 > x2: x1, x2, y1, y2 = x2, x1, y2, y1
                sx, ex = int(x1), int(x2)
                if ex > sx:
                    m = (y2 - y1) / (ex - sx)
                    for x in range(max(0, sx), min(self.scrollable_width, ex+1)):
                        y = y1 + m * (x - sx)
                        if y < h_map[x]: h_map[x] = int(y)
            maps.append(h_map)
        return maps

    def _load_or_render_landscape_surfaces(self):
        surfs = []
        for layer in self.landscape_layers:
            ps = max(2, 5 - int(layer['depth'] * 3))
            s = create_pixelated_gradient_surface(tuple(map(tuple, layer['points'])), 
                                                self.scrollable_width, self.height, ps)
            surfs.append(s.convert_alpha())
        return surfs

    def change_theme(self, target_theme=None):
        new_theme = target_theme if target_theme else game_settings.get('active_theme', 'Royal')
        if new_theme == self.theme_name: return
        self.theme_name = new_theme
        self.theme = THEME_DATA.get(self.theme_name, THEME_DATA['Royal'])
        
        self.world_width_multiplier = 4
        if self.theme_name == 'The Stage' or game_settings.get('silhouette_mode', 'Scrolling') == 'Static':
            self.world_width_multiplier = 1
        self.scrollable_width = self.width * self.world_width_multiplier
        
        self.landscape_layers = self._load_or_create_landscape_data()
        self.layer_height_maps = self._load_or_build_height_maps()
        self.landscape_surfaces = self._load_or_render_landscape_surfaces()
        
        self._state_tinted_layers = {}
        self.scroll_offsets = [0.0] * len(self.landscape_layers)
        self.update_scroll_speed()
        self._init_theme_effects()

    def update_scroll_speed(self):
        mult = game_settings.get('background_scroll_speed', 0.75)
        self.base_scroll_speed = 90.0 * mult
        self.scroll_speeds = [self.base_scroll_speed * lerp(0.2, 1.0, l.get('depth', 1.0)) 
                              for l in self.landscape_layers]

    def reload_settings(self):
        self.update_scroll_speed()

        current_mode_is_static = (self.world_width_multiplier == 1)
        settings_mode_is_static = (game_settings.get('silhouette_mode', 'Scrolling') == 'Static')

        if current_mode_is_static != settings_mode_is_static:
            self.change_theme(self.theme_name)

    def set_state(self, state):
        self.weather_manager.current_weather = state.get('current_weather', 'clear')
        self.weather_manager.target_weather = state.get('target_weather', 'clear')
        self.weather_manager.transition_progress = state.get('transition_progress', 1.0)
        self.night_intensity = state.get('night_intensity', 0.0)
        self.boss_transition_progress = state.get('boss_transition_progress', 0.0)
        
        sky = self.theme['sky']
        def get_c(s): return (sky.get(f"{s}_top",sky['day_top']), sky.get(f"{s}_bottom",sky['day_bottom']))
        f_t,f_b = get_c(self.weather_manager.current_weather)
        t_t,t_b = get_c(self.weather_manager.target_weather)
        w_t = lerp_color(f_t, t_t, self.weather_manager.transition_progress)
        w_b = lerp_color(f_b, t_b, self.weather_manager.transition_progress)
        b_t = lerp_color(w_t, sky.get('night_top', sky['day_top']), self.night_intensity)
        b_b = lerp_color(w_b, sky.get('night_bottom', sky['day_bottom']), self.night_intensity)
        self.current_sky_top = lerp_color(b_t, sky.get('boss_top', sky['day_top']), self.boss_transition_progress)
        self.current_sky_bottom = lerp_color(b_b, sky.get('boss_bottom', sky['day_bottom']), self.boss_transition_progress)

    def _init_theme_effects(self):
        self.theme_specific_effects = []
        self.birds = []
        self.stars = []
        self.stars_generated = False
        self.stage_screen = None
        self._state_tinted_layers = {}
        
        if self.theme_name == 'The Stage':
            self._create_stars(250)
            self.stars_generated = True
            for _ in range(4): self.theme_specific_effects.append(ShowLight(self.width, self.height))
            stage_h = int(self.height * 0.12)
            sc_w = int(self.width * 0.30)
            sc_h = int(self.height * 0.22)
            sc_rect = pygame.Rect((self.width - sc_w)//2, self.height - stage_h - int(self.height*0.02) - sc_h, sc_w, sc_h)
            self.stage_screen = StageScreen(sc_rect, self.width, self.height)
            self.theme_specific_effects.append(self.stage_screen)
        elif self.theme_name == 'Synthwave':
            self.theme_specific_effects.append(NeonGrid(self.width, self.height))
        elif self.theme_name == 'The Matrix':
            self.theme_specific_effects.append(MatrixRain(self.width, self.height))
            
        if self.theme_name in ['Royal', 'Ancient', 'Jungle', 'Flower Bed']:
            for _ in range(random.randint(3, 7)):
                self.birds.append(Bird(self.width, self.height, self.bird_images))

    def _pre_render_bird_images(self):
        s1 = pygame.Surface((12, 8), pygame.SRCALPHA)
        pygame.draw.line(s1, (20, 20, 20), (0, 4), (6, 1), 2)
        pygame.draw.line(s1, (20, 20, 20), (6, 1), (12, 4), 2)
        s2 = pygame.Surface((12, 8), pygame.SRCALPHA)
        pygame.draw.line(s2, (20, 20, 20), (0, 2), (12, 2), 2)
        return (s1.convert_alpha(), s2.convert_alpha())

    def _pre_render_particles(self):
        images = {'snow': [], 'rain_pool': [], 'star': []}
        rain_surf = pygame.Surface((3, 18), pygame.SRCALPHA)
        pygame.draw.line(rain_surf, (140, 160, 210, 180), (1, 0), (1, 18), 3)
        for _ in range(100):
            depth = random.uniform(0.3, 1.0)
            try:
                scale_factor = lerp(0.6, 1.2, depth)
                img = pygame.transform.scale(rain_surf, (max(1,int(3*scale_factor)), max(1,int(18*scale_factor))))
                img.set_alpha(int(lerp(120, 220, depth)))
                images['rain_pool'].append({'image': img.convert_alpha(), 'depth': depth, 'speed': lerp(2, 6, depth)})
            except: continue
        for _ in range(5):
            s = random.randint(2, 4)
            surf = pygame.Surface((s, s), pygame.SRCALPHA)
            pygame.draw.circle(surf, (200, 220, 255, 180), (s//2, s//2), s//2)
            images['snow'].append(surf.convert_alpha())
        for _ in range(5):
            r = random.randint(1, 2)
            surf = pygame.Surface((r*2, r*2), pygame.SRCALPHA)
            pygame.draw.circle(surf, (240, 240, 255), (r, r), r)
            images['star'].append(surf.convert_alpha())
        return images

    def _pre_render_clouds(self):
        configs = {'day':((0.0,0.1),10), 'night':((0.5,0.7),10), 'storm':((0.6,0.8),10)}
        for key, (dark_range, count) in configs.items():
            for _ in range(count):
                w,h = random.randint(250,400),random.randint(4,12)
                cloud_surf = Cloud._create_pixelated_image(w,h,3,random.uniform(*dark_range))
                self.pre_rendered_clouds[key].append(cloud_surf.convert_alpha())

    def _create_stars(self, count):
        self.stars = [Star(random.randint(0,self.width),random.randint(0,self.height),self.height,random.choice(self.particle_images['star'])) for _ in range(count)]

    def get_cloud_multiplier(self, weather): 
        return self._cloud_multiplier_cache.get(weather, 1.0)
    
    def trigger_boss_transition(self, is_entering): 
        self.is_in_boss_transition = is_entering

    def start_silhouette_animation(self):
        if self.silhouette_generation_animation is None:
            self.silhouette_generation_animation = SilhouetteGenerationAnimation(
                self.landscape_layers, 
                self.width, 
                self.height,
                cached_height_maps=self.layer_height_maps
            )

    def set_instant_menu_state(self):
        self.target_rain_intensity = 1.0 if game_settings.get('show_rain', True) else 0.0
        self.current_rain_intensity = self.target_rain_intensity
        self.target_snow_intensity = 0.0
        self.weather_manager.current_weather = 'stormy'
        self.weather_manager.target_weather = 'stormy'
        self.weather_manager.transition_progress, self.night_intensity = 1.0, 1.0
        self.current_sky_top = self.theme['sky']['night_top']
        self.current_sky_bottom = self.theme['sky']['night_bottom']
        if not self.stars_generated: 
            self._create_stars(150)
            self.stars_generated = True

    def update_for_menu(self, dt):
        self._acc_time_ms += dt
        
        self.weather_manager.update(dt) 

        if self.night_intensity > 0.6 and not self.stars_generated: 
            self._create_stars(150)
            self.stars_generated = True
        elif self.night_intensity < 0.4 and self.stars_generated and self.theme_name != 'The Stage': 
            self.stars_generated = False
            self.stars.clear()

        for s in self.stars: s.update(dt, self.weather_manager)

        from_mult = self.get_cloud_multiplier(self.weather_manager.current_weather)
        to_mult = self.get_cloud_multiplier(self.weather_manager.target_weather)
        self.weather_cloud_multiplier = lerp(from_mult, to_mult, self.weather_manager.transition_progress)
        
        if self.theme_name not in ['Synthwave', 'The Matrix', 'The Stage']:
            for c in self.clouds: c.update(dt, self, self.cloud_speed * 1.0) 

        for b in self.birds: b.update(dt, True) 

        self.current_rain_intensity = lerp(self.current_rain_intensity, self.target_rain_intensity, 0.05)
        self.current_snow_intensity = lerp(self.current_snow_intensity, self.target_snow_intensity, 0.05)
        
        wind = 1.0 
        self.rain_renderer.update(dt, self.current_rain_intensity, wind, self.rain_speed, int(self._acc_time_ms))
        self.snow_renderer.update(dt, self.current_snow_intensity, self.snow_speed, 1.0)

        self._update_theme_effects(dt, 50000, False) 

        self.lightning.update(dt)

        dt_sec = dt / 1000.0
        if self.theme_name != 'The Stage' and game_settings.get('silhouette_mode', 'Scrolling') == 'Scrolling':
            for i in range(len(self.scroll_offsets)):
                self.scroll_offsets[i] = (self.scroll_offsets[i] + self.scroll_speeds[i] * 0.5 * dt_sec) % self.scrollable_width

    def update(self, dt, turn_count, in_boss_fight, is_chill_mode, score, turns_until_boss, turns_since_last_boss, is_scoring):
        self.is_chill_mode = is_chill_mode
        self.score_speed_target = min(3.0, 1.0 + math.log10(max(1, score)) / 5.0) if is_scoring else 1.0
        self.score_speed_multiplier = lerp(self.score_speed_multiplier, self.score_speed_target, self.score_speed_lerp_rate)
        
        if not (self.silhouette_generation_animation and self.silhouette_generation_animation.is_active):
            if self.theme_name != 'The Stage' and game_settings.get('silhouette_mode', 'Scrolling') == 'Scrolling':
                dt_sec = dt / 1000.0
                for i in range(len(self.scroll_offsets)):
                    self.scroll_offsets[i] = (self.scroll_offsets[i] + self.scroll_speeds[i] * self.score_speed_multiplier * dt_sec) % self.scrollable_width

        is_raining = not self.is_chill_mode and self.weather_manager.target_weather in ['rainy', 'stormy']
        self.target_rain_intensity = 1.0 if is_raining and game_settings.get('show_rain', True) else 0.0
        if self.theme_name == "Frosty Heights": self.target_rain_intensity = 0.0
        self.current_rain_intensity = lerp(self.current_rain_intensity, self.target_rain_intensity, 0.02)
        
        is_snowing = self.theme_name == "Frosty Heights" and self.weather_manager.target_weather in ['rainy', 'stormy']
        if self.is_chill_mode:
            self.night_intensity = 1.0
            self.weather_manager.target_weather = 'clear'
            self.target_snow_intensity = 1.0 if game_settings.get('show_snow', True) else 0.0
        else:
            turn_in_cycle = turn_count % 20
            target_intensity = 0.0 if turn_in_cycle <= 8 else ((turn_in_cycle-8)/2 if turn_in_cycle <= 10 else (1.0 if turn_in_cycle <= 18 else 1.0 - ((turn_in_cycle-18)/2)))
            self.night_intensity = lerp(self.night_intensity, target_intensity, 0.05)
            self.target_snow_intensity = 1.0 if is_snowing and game_settings.get('show_snow', True) else 0.0
            if in_boss_fight: self.weather_manager.target_weather = 'stormy'
            elif 0 <= turns_until_boss <= 3: self.weather_manager.target_weather = 'rainy'
            else: self.weather_manager.target_weather = 'clear'
        
        self.current_snow_intensity = lerp(self.current_snow_intensity, self.target_snow_intensity, 0.02)
        self.weather_manager.update(dt)
        self.boss_transition_progress = min(1.0,self.boss_transition_progress+0.02) if self.is_in_boss_transition else max(0.0,self.boss_transition_progress-0.02)

        sky = self.theme['sky']
        def get_c(s): return (sky.get(f"{s}_top",sky['day_top']), sky.get(f"{s}_bottom",sky['day_bottom']))
        f_t,f_b=get_c(self.weather_manager.current_weather)
        t_t,t_b=get_c(self.weather_manager.target_weather)
        w_t=lerp_color(f_t,t_t,self.weather_manager.transition_progress)
        w_b=lerp_color(f_b,t_b,self.weather_manager.transition_progress)
        b_t=lerp_color(w_t,sky.get('night_top',sky['day_top']),self.night_intensity)
        b_b=lerp_color(w_b,sky.get('night_bottom',sky['day_bottom']),self.night_intensity)
        fin_t=lerp_color(b_t,sky.get('boss_top',sky['day_top']),self.boss_transition_progress)
        fin_b=lerp_color(b_b,sky.get('boss_bottom',sky['day_bottom']),self.boss_transition_progress)
        self.current_sky_top=lerp_color(self.current_sky_top,fin_t,0.1)
        self.current_sky_bottom=lerp_color(self.current_sky_bottom,fin_b,0.1)

        if self.night_intensity > 0.6 and not self.stars_generated: 
            self._create_stars(150)
            self.stars_generated = True
        elif self.night_intensity < 0.4 and self.stars_generated and self.theme_name != 'The Stage': 
            self.stars_generated = False
            self.stars.clear()

        for s in self.stars: s.update(dt, self.weather_manager)

        from_mult, to_mult = self.get_cloud_multiplier(self.weather_manager.current_weather), self.get_cloud_multiplier(self.weather_manager.target_weather)
        self.weather_cloud_multiplier = lerp(from_mult, to_mult, self.weather_manager.transition_progress)
        
        if self.theme_name not in ['Synthwave', 'The Matrix', 'The Stage']:
            for c in self.clouds: c.update(dt, self, self.cloud_speed * self.score_speed_multiplier)

        for b in self.birds: b.update(dt, self.night_intensity < 0.5)

        self._acc_time_ms += dt
        wind = 1.0 if self.weather_manager.target_weather in ['rainy', 'stormy'] else 0.0
        self.rain_renderer.update(dt, self.current_rain_intensity, wind, self.rain_speed * self.score_speed_multiplier, int(self._acc_time_ms))
        self.snow_renderer.update(dt, self.current_snow_intensity, self.snow_speed, self.score_speed_multiplier)
        self._update_theme_effects(dt, score, is_scoring)

        if not self.is_chill_mode and self.weather_manager.target_weather == 'stormy':
            intensity = 1.0 + min(math.log10(max(1, score)) / 5.0, 3.0)
            if random.random() < (0.02 * intensity * self.weather_manager.transition_progress): 
                self.lightning.trigger()
        self.lightning.update(dt)

        if self.silhouette_generation_animation and self.silhouette_generation_animation.is_active: 
            self.silhouette_generation_animation.update(dt)

    def _update_theme_effects(self, dt, score, is_scoring):
        for effect in self.theme_specific_effects:
            if isinstance(effect, StageScreen):
                effect.update(dt, self.weather_manager.target_weather == 'stormy', self.weather_manager.target_weather in ['rainy', 'stormy'], self.night_intensity, is_scoring)
            elif isinstance(effect, NeonGrid): effect.update(dt, score)
            elif isinstance(effect, MatrixRain): effect.update(dt)
            elif isinstance(effect, ShowLight): effect.update(dt, is_scoring)

    def draw_just_landscape(self, surface):
        if not game_settings.get('show_silhouette', True) or not self.landscape_surfaces: return
        weather = self.weather_manager.target_weather
        state_key = f"{self.theme_name}_{weather}_{int(self.night_intensity*5)}_{int(self.boss_transition_progress*5)}"
        
        if state_key not in self._state_tinted_layers:
            if len(self._state_tinted_layers) > 10: self._state_tinted_layers.clear()
            
            sky = self.theme['sky']
            top_key = f"{weather}_top" if weather != 'clear' else 'day_top'
            bottom_key = f"{weather}_bottom" if weather != 'clear' else 'day_bottom'
            w_bottom = sky.get(bottom_key, sky['day_bottom'])
            n_bottom = lerp_color(w_bottom, sky.get('night_bottom', sky['day_bottom']), 1.0 if self.night_intensity > 0.5 else 0.0)
            final_bottom = lerp_color(n_bottom, sky.get('boss_bottom', sky['day_bottom']), 1.0 if self.boss_transition_progress > 0.5 else 0.0)
            
            self.reusable_tint_surface.fill(lerp_color(darken_color(final_bottom, 0.5), (20, 10, 10), 1.0 if self.boss_transition_progress > 0.5 else 0.0))
            
            tinted_list = []
            for i, layer_surface in enumerate(self.landscape_surfaces):
                alpha = int(255 * (0.4 + self.landscape_layers[i].get('depth', 1.0) * 0.6))
                tinted_layer = layer_surface.copy()
                tinted_layer.blit(self.reusable_tint_surface, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
                tinted_layer.set_alpha(alpha)
                tinted_list.append(tinted_layer.convert_alpha())
            self._state_tinted_layers[state_key] = tinted_list
            
        tinted_layers = self._state_tinted_layers[state_key]
        is_scrolling = game_settings.get('silhouette_mode', 'Scrolling') == 'Scrolling' and self.theme_name != 'The Stage'
        
        if not tinted_layers: return

        for i, tinted_layer in enumerate(tinted_layers):
            if i >= len(self.scroll_offsets): break
            if is_scrolling:
                scroll_x = int(self.scroll_offsets[i]) % self.scrollable_width
                part1_width = min(self.width, self.scrollable_width - scroll_x)
                if part1_width > 0:
                    surface.blit(tinted_layer, (0, 0), area=(scroll_x, 0, part1_width, self.height))
                part2_width = self.width - part1_width
                if part2_width > 0:
                    surface.blit(tinted_layer, (part1_width, 0), area=(0, 0, part2_width, self.height))
            else:
                surface.blit(tinted_layer, (0, 0), area=(0, 0, self.width, self.height))
    
    def draw(self, surface, score, alpha_override=255, pixelate_progress=None):
        target_surf = surface if alpha_override == 255 else self.dynamic_elements_surface
        
        if alpha_override != 255:
            self.dynamic_elements_surface.fill((0,0,0,0))

        if game_settings.get('use_black_background', False): target_surf.fill((0,0,0))
        else: target_surf.blit(get_gradient_surface(self.width, self.height, self.current_sky_top, self.current_sky_bottom), (0,0))
        
        is_daytime = self.night_intensity < 0.5
        star_blits = [s.get_blit() for s in self.stars if s.get_blit()]
        if self.theme_name not in ['Synthwave', 'The Matrix', 'The Stage']:
            cloud_count = int(len(self.clouds)*self.cloud_amount*self.weather_cloud_multiplier)
            cloud_blits = [c.get_blit() for c in self.clouds[:cloud_count] if c.get_blit()]
            if cloud_blits: target_surf.blits(cloud_blits, doreturn=0)
        
        if star_blits: target_surf.blits(star_blits, doreturn=0)
        bird_blits = [b.get_blit(is_daytime) for b in self.birds if b.get_blit(is_daytime)]
        if bird_blits: target_surf.blits(bird_blits, doreturn=0)
        
        self.snow_renderer.render(target_surf, self.current_snow_intensity, self.snow_amount)
        self.rain_renderer.render(target_surf, self.current_rain_intensity)
        
        if self.weather_manager.target_weather == 'stormy': self.lightning.draw(target_surf)
        for effect in self.theme_specific_effects:
            if not isinstance(effect, StageScreen): effect.draw(target_surf)
            
        intro_active = self.silhouette_generation_animation and self.silhouette_generation_animation.is_active
        if intro_active: self.silhouette_generation_animation.draw(target_surf, self)
        else: self.draw_just_landscape(target_surf)
        
        if self.stage_screen: self.stage_screen.draw(target_surf, intro_progress=self.silhouette_generation_animation.progress if intro_active else None)
        
        if alpha_override < 255: 
            self.dynamic_elements_surface.set_alpha(max(0, min(255, alpha_override)))
            surface.blit(self.dynamic_elements_surface, (0,0))
            
        if pixelate_progress is not None and pixelate_progress < 1.0:
            prog = max(0.01, pixelate_progress)
            w, h = surface.get_size()
            try:
                pix_surf = pygame.transform.scale(surface, (max(1,int(w*prog)), max(1,int(h*prog))))
                surface.blit(pygame.transform.scale(pix_surf, (w,h)), (0,0))
            except: pass


class Bird:
    __slots__ = ('x', 'y', 'speed_x', 'speed_y', 'w', 'h', 'img1', 'img2', 'curr', 'rect', 'timer', 'frame')
    def __init__(self, w, h, imgs):
        self.w, self.h = w, h
        self.img1, self.img2 = imgs
        self.curr = self.img1
        self.reset()
        self.x = random.randint(0, w)
    def reset(self):
        self.speed_x, self.speed_y = random.uniform(2.5, 4.5), random.uniform(-0.5, 0.5)
        self.y = random.randint(int(self.h * 0.1), int(self.h * 0.5))
        self.x = -20 - random.randint(20, 3000)
        self.timer, self.frame = 0, 0
    def update(self, dt, is_day):
        if not is_day: return
        self.x += self.speed_x * (dt/16.6); self.y += self.speed_y * (dt/16.6)
        self.timer += dt
        if self.timer > 150:
            self.timer, self.frame = 0, 1 - self.frame
            self.curr = self.img1 if self.frame == 0 else self.img2
        if self.x > self.w: self.reset()
    def get_blit(self, is_day): return (self.curr, (int(self.x), int(self.y))) if is_day else None

class Cloud:
    __slots__ = ('w', 'h', 'x', 'y', 'speed', 'base_speed', 'image', 'rect')
    def __init__(self, w, h, is_chill):
        self.w, self.h = w, h
        self.x, self.y = random.randint(-200, w), random.randint(50, int(h * 0.4))
        self.base_speed = random.uniform(0.1, 0.35)
        self.speed, self.image, self.rect = self.base_speed, None, None
    @staticmethod
    def _create_pixelated_image(w, h, p, d):
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        for py in range(h // p):
            for px in range(w // p):
                if random.random() > 0.5:
                    v = max(150, min(255, int(240 * (1-d)) - random.randint(0,25)))
                    pygame.draw.rect(surf, (v,v,v,random.randint(40,90)), (px*p, py*p, p, p))
        return surf
    def update(self, dt, bg, speed_multiplier):
        self.x -= self.base_speed * speed_multiplier * (dt / 16.6)
        if self.image and self.x + self.image.get_width() < 0:
            self.x, self.y = self.w + random.randint(50, 200), random.randint(50, int(self.h * 0.4))
    def get_blit(self): return (self.image, (int(self.x), int(self.y))) if self.image else None

class Star:
    __slots__ = ('x', 'y', 'max_y', 'img', 'base_alpha', 'twinkle_speed', 'cycle', 'current_alpha')
    def __init__(self, x, y, h, img):
        self.x, self.y, self.max_y, self.img = x, y, h * 0.85, img.copy()
        self.base_alpha, self.twinkle_speed, self.cycle = random.uniform(0.3, 1.0), random.uniform(0.02, 0.07), random.uniform(0, 6.28)
        self.current_alpha = 0
    def update(self, dt, wm=None):
        self.cycle += self.twinkle_speed * (dt/16.6)
        self.current_alpha = self.base_alpha * (0.5 * fast_sin(math.degrees(self.cycle)) + 0.5)
        if wm and wm.target_weather in ['overcast', 'rainy', 'stormy']: self.current_alpha *= (1.0 - wm.transition_progress)
    def get_blit(self):
        if self.y < self.max_y and self.current_alpha > 0.01:
            self.img.set_alpha(int(self.current_alpha * 255))
            return (self.img, (self.x, self.y))
        return None


class ShowLight:
    __slots__ = ('width', 'height', 'x', 'angle', 'target_angle', 'speed', 'color', 'intensity', 'target_intensity')
    def __init__(self, width, height):
        self.width, self.height = width, height
        self.reset()
    def reset(self):
        self.x, self.angle = random.randint(0, self.width), random.uniform(-0.6, 0.6)
        self.target_angle, self.speed = self.angle, random.uniform(0.005, 0.01)
        self.color = random.choice([(255, 100, 100), (100, 100, 255), (255, 255, 100), (100, 255, 100)])
        self.intensity, self.target_intensity = 0.0, random.uniform(0.2, 0.6)
    def trigger(self): self.target_intensity, self.target_angle = random.uniform(0.8, 1.2), random.uniform(-0.8, 0.8)
    def update(self, dt, is_scoring):
        self.angle += (self.target_angle - self.angle) * 0.05
        self.intensity += (self.target_intensity - self.intensity) * 0.02
        if is_scoring: self.target_intensity = lerp(self.target_intensity, 1.5, 0.1)
        elif self.intensity > 0.7: self.target_intensity = random.uniform(0.2, 0.6)
        if abs(self.target_angle - self.angle) < 0.01: self.target_angle = random.uniform(-0.6, 0.6)
    def draw(self, surface):
        if self.intensity < 0.05: return
        end_x = self.x + math.tan(self.angle) * self.height
        pygame.draw.polygon(surface, (*self.color, int(90 * self.intensity)), [(self.x - 20, 0), (self.x + 20, 0), (end_x + 80, self.height), (end_x - 80, self.height)], 0)

class StageScreen:
    __slots__ = ('screen_rect', 'width', 'height', 'current_pattern', 'target_pattern', 'transition_progress', 'time', 'neon_pink', 'neon_blue', 'neon_green', 'neon_yellow', 'cube_surface')
    def __init__(self, screen_rect, width, height):
        self.screen_rect, self.width, self.height = screen_rect, width, height
        self.current_pattern, self.target_pattern, self.transition_progress = 'day', 'day', 1.0
        self.time, self.cube_surface = 0.0, pygame.Surface((screen_rect.width, screen_rect.height), pygame.SRCALPHA)
        self.neon_pink, self.neon_blue, self.neon_green, self.neon_yellow = (255, 20, 147), (0, 191, 255), (57, 255, 20), (255, 255, 0)
    def update(self, dt, in_boss_fight, is_stormy, night_intensity, is_scoring):
        self.time += dt / 1000.0
        nt = 'boss' if in_boss_fight else ('storm' if is_stormy else ('night' if night_intensity > 0.7 else 'day'))
        if nt != self.target_pattern: self.target_pattern, self.transition_progress = nt, 0.0
        if self.transition_progress < 1.0:
            self.transition_progress = min(1.0, self.transition_progress + 0.06)
            if self.transition_progress >= 1.0: self.current_pattern = self.target_pattern
    def _render_cubes(self):
        self.cube_surface.fill((0, 0, 0, 0))
        cx, cy = self.screen_rect.width // 2, self.screen_rect.height // 2
        col = self.neon_pink if self.current_pattern == 'boss' else (self.neon_blue if self.current_pattern == 'night' else (self.neon_yellow if self.current_pattern == 'storm' else self.neon_yellow))
        glow = (*col[:3], 50)
        cubes = [(35, -100, -60, 0.6, 0.4, 0.8), (45, 120, -40, 0.5, 0.7, 0.3), (30, 0, 80, 0.8, 0.5, 0.6), (40, -80, 50, 0.4, 0.9, 0.5), (38, 90, -80, 0.7, 0.3, 0.9)] * 3
        for i in range(15):
            size, ox, oy, sx, sy, sz = cubes[i]
            ax, ay, az = self.time * sx, self.time * sy, self.time * sz
            sax, cax, say, cay, saz, caz = math.sin(ax), math.cos(ax), math.sin(ay), math.cos(ay), math.sin(az), math.cos(az)
            proj = []
            for x, y, z in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]:
                x, z = x * cay + z * say, z * cay - x * say
                y, z = y * cax - z * sax, z * cax + y * sax
                x, y = x * caz - y * saz, y * caz + x * saz
                depth = 250 / (250 + z * size)
                proj.append((int(cx + x * size * depth + ox), int(cy + y * size * depth + oy)))
            for a, b in [(0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),(0,4),(1,5),(2,6),(3,7)]:
                pygame.draw.line(self.cube_surface, glow, proj[a], proj[b], 5)
                pygame.draw.line(self.cube_surface, col, proj[a], proj[b], 2)
    def draw(self, surface, intro_progress=None):
        screen_surf = pygame.Surface((self.screen_rect.width, self.screen_rect.height), pygame.SRCALPHA)
        screen_surf.fill((10, 10, 18))
        if intro_progress is not None and intro_progress < 1.0:
            idx = min(3, int(intro_progress * 4))
            text = ["3", "2", "1", "GO!"][idx]
            prog = (intro_progress * 4) - idx
            scale = 0.8 + math.sin(prog * math.pi) * 0.6
            size, thick, cx, cy = int(140 * scale), max(10, int(18 * scale)), self.screen_rect.width // 2, self.screen_rect.height // 2
            col, sh_col = (*self.neon_yellow, int(255 * math.sin(prog * math.pi))), (120, 90, 0, int(255 * math.sin(prog * math.pi)))
            if text == "1":
                pygame.draw.line(screen_surf, sh_col, (cx+10, cy-size//2+10), (cx+10, cy+size//2+10), thick)
                pygame.draw.line(screen_surf, col, (cx, cy-size//2), (cx, cy+size//2), thick)
            elif text == "GO!":
                 for dx in [-size//2, size//2]: pygame.draw.circle(screen_surf, sh_col, (cx+dx+10, cy+10), size//3+4, thick); pygame.draw.circle(screen_surf, col, (cx+dx, cy), size//3, thick)
            else:
                 pts = [(cx-size//3, cy-size//2), (cx+size//3, cy-size//2), (cx+size//3, cy), (cx-size//3, cy), (cx-size//3, cy+size//2), (cx+size//3, cy+size//2)] if text == "3" else [(cx-size//3, cy-size//2), (cx+size//3, cy-size//2), (cx+size//3, cy), (cx-size//3, cy+size//2), (cx+size//3, cy+size//2)]
                 pygame.draw.lines(screen_surf, sh_col, False, [(x+10,y+10) for x,y in pts], thick)
                 pygame.draw.lines(screen_surf, col, False, pts, thick)
        else:
            self._render_cubes()
            screen_surf.blit(self.cube_surface, (0, 0))
        glow_col = (self.neon_pink if self.current_pattern == 'boss' else self.neon_blue if self.current_pattern in ('storm', 'night') else self.neon_green)
        for i in range(6): pygame.draw.rect(screen_surf, (*glow_col[:3], max(0, 50 - i * 9)), self.screen_rect.inflate(-i*10, -i*10), 3)
        surface.blit(screen_surf, self.screen_rect.topleft)

class NeonGrid:
    __slots__ = ('width', 'height', 'horizon_y', 'vanishing_point', 'line_color', 'glow_color', 'scroll_speed', 'scroll_z')
    def __init__(self, width, height):
        self.width, self.height = width, height
        self.horizon_y = height * 0.55
        self.vanishing_point = (width / 2, self.horizon_y)
        self.line_color, self.glow_color = (255, 0, 255, 100), (255, 0, 255, 40)
        self.scroll_speed, self.scroll_z = 25.0, 0.0
    def update(self, dt, score):
        speed_multiplier = 1.0 + math.log10(max(1, score)) / 4.0
        self.scroll_z = (self.scroll_z + self.scroll_speed * speed_multiplier * (dt / 1000.0)) % 50.0
    def draw(self, surface):
        for i in range(15):
            z = i * 50 + self.scroll_z
            perspective_factor = 1.0 / max(0.1, z / 100.0)
            y = self.horizon_y - (self.horizon_y) * (1 - perspective_factor)
            if y > self.horizon_y: continue
            alpha = int(150 * (y / self.horizon_y))
            pygame.draw.line(surface, (*self.glow_color[:3], int(alpha*0.5)), (0, y), (self.width, y), 3)
            pygame.draw.line(surface, (*self.line_color[:3], alpha), (0, y), (self.width, y), 1)
        for i in range(21):
            progress = i / 20
            screen_x = lerp(-self.width * 1.5, self.width * 2.5, progress)
            dx, dy = self.vanishing_point[0] - screen_x, self.vanishing_point[1]
            dist = math.sqrt(dx*dx + dy*dy)
            final_x = screen_x + (dx / dist) * (dist * 0.45)
            final_y = (dy / dist) * (dist * 0.45)
            pygame.draw.line(surface, self.glow_color, (screen_x, 0), (final_x, final_y), 3)
            pygame.draw.line(surface, self.line_color, (screen_x, 0), (final_x, final_y), 1)

class MatrixRain:
    __slots__ = ('width', 'height', 'font_size', 'font', 'bright_green', 'dark_green', 'background_color', 'chars_bright', 'chars_dark', 'columns', 'streams')
    def __init__(self, width, height):
        self.width, self.height = width, height
        self.font_size = 18
        self.font = assets.get_font('readable', self.font_size)
        self.bright_green, self.dark_green, self.background_color = (120, 255, 140), (0, 140, 40), (0, 0, 0, 240)
        self.chars_bright = {c: self.font.render(c, True, self.bright_green) for c in ['0', '1']}
        self.chars_dark = {c: self.font.render(c, True, self.dark_green) for c in ['0', '1']}
        self.columns = self.width // self.font_size
        self.streams = [self._create_stream(i) for i in range(self.columns)]
    def _create_stream(self, col):
        sl = random.randint(8, 25)
        return {'x': col * self.font_size, 'y': random.randint(-400, -50), 'speed': random.uniform(3, 7), 'length': sl, 'chars': [random.choice(['0', '1']) for _ in range(sl)]}
    def update(self, dt):
        dt_f = dt / 16.6
        for s in self.streams:
            s['y'] += s['speed'] * dt_f
            if (s['y'] - s['length'] * self.font_size) > self.height: s.update(self._create_stream(int(s['x'] / self.font_size)))
            if random.random() < 0.03: s['chars'][random.randint(0, s['length'] - 1)] = '0' if s['chars'][random.randint(0, s['length'] - 1)] == '1' else '1'
    def draw(self, surface):
        surface.fill(self.background_color)
        blits = []
        for s in self.streams:
            for i, c in enumerate(s['chars']):
                py = s['y'] - (i * self.font_size)
                if 0 <= py < self.height: blits.append((self.chars_bright[c] if i == 0 else self.chars_dark[c], (s['x'], py)))
        if blits: surface.blits(blits, doreturn=0)

class SilhouetteGenerationAnimation:
    __slots__ = ('width', 'height', 'is_active', 'progress', 'duration', 'start_time', 'beam_color', 'beam_width', 'glow_width', 'glow_surface', 'landscape_layers', 'height_map')
    
    def __init__(self, landscape_layers, width, height, cached_height_maps=None):
        self.width, self.height, self.is_active = width, height, True
        self.progress, self.duration = 0.0, 4000 if game_settings.get('show_silhouette', True) else 200
        self.start_time, self.beam_color, self.beam_width = pygame.time.get_ticks(), (220, 220, 255), 5
        self.glow_width = 80
        self.glow_surface = pygame.Surface((self.glow_width, self.height), pygame.SRCALPHA)
        
        for x in range(self.glow_width):
            alpha = int(70 * (1 - (abs(self.glow_width / 2 - x) / (self.glow_width / 2))**2))
            pygame.draw.line(self.glow_surface, (*self.beam_color, alpha), (x, 0), (x, self.height))
            
        self.landscape_layers = landscape_layers
        self.height_map = [self.height] * self.width
        
        if cached_height_maps and len(cached_height_maps) == len(self.landscape_layers):
            for x in range(self.width):
                min_y = self.height
                for h_map in cached_height_maps:
                    if x < len(h_map):
                        val = h_map[x]
                        if val < min_y: min_y = val
                self.height_map[x] = min_y
                
        elif self.landscape_layers:
            for x in range(self.width):
                min_y = float('inf')
                for layer in self.landscape_layers:
                    pts = layer['points']
                    if not pts: continue
                    for i in range(len(pts) - 1):
                        p1, p2 = pts[i], pts[i+1]
                        if p1[0] <= x <= p2[0] and p2[0] > p1[0]:
                            y = p1[1] + (x - p1[0]) / (p2[0] - p1[0]) * (p2[1] - p1[1])
                            if y < min_y: min_y = y
                            break 
                if min_y != float('inf'): self.height_map[x] = int(min_y)

    def update(self, dt):
        if not self.is_active: return
        elapsed = pygame.time.get_ticks() - self.start_time
        t = min(1.0, elapsed / self.duration)
        self.progress = t * t * (3 - 2 * t)
        if elapsed >= self.duration: self.is_active = False

    def draw(self, surface, sky_bg):
        if not self.is_active and self.progress < 1: return
        reveal_x = int((self.width + self.glow_width) * self.progress)
        
        if reveal_x > 0:
            original_clip = surface.get_clip()
            surface.set_clip(pygame.Rect(0, 0, min(reveal_x, self.width), self.height))
            sky_bg.draw_just_landscape(surface)
            surface.set_clip(original_clip)
            
        glow_x = reveal_x - self.glow_width // 2
        if glow_x < self.width and game_settings.get('show_silhouette', True):
            map_idx = min(reveal_x, self.width - 1)
            if map_idx < len(self.height_map):
                top_y = self.height_map[map_idx]
                original_clip = surface.get_clip()
                surface.set_clip(pygame.Rect(0, top_y, self.width, self.height))
                surface.blit(self.glow_surface, (glow_x, 0), special_flags=pygame.BLEND_RGBA_ADD)
                pygame.draw.line(surface, self.beam_color, (reveal_x, top_y), (reveal_x, self.height), self.beam_width)
                surface.set_clip(original_clip)

class WeatherManager:
    __slots__ = ('weather_states', 'current_weather', 'target_weather', 'transition_progress', 'transition_speed', 'weather_timer', 'weather_duration')
    def __init__(self):
        self.weather_states = ['clear', 'cloudy', 'overcast', 'rainy', 'stormy']
        self.current_weather, self.target_weather = 'clear', 'clear'
        self.transition_progress, self.transition_speed = 1.0, 0.01
        self.weather_timer, self.weather_duration = 0, 300
    def update(self, dt):
        self.weather_timer += 1
        if self.weather_timer > self.weather_duration: self.weather_timer = 0
        if self.transition_progress < 1.0:
            self.transition_progress = min(1.0, self.transition_progress + self.transition_speed)
            if self.transition_progress >= 1.0: self.current_weather = self.target_weather
        elif self.current_weather != self.target_weather: self.transition_progress = 0.0

class Lightning:
    __slots__ = ('screen_width', 'screen_height', 'active', 'duration', 'max_duration', 'points', 'cooldown')
    def __init__(self, screen_width, screen_height):
        self.screen_width, self.screen_height = screen_width, screen_height
        self.active, self.duration, self.max_duration, self.points, self.cooldown = False, 0, 4, [], 0
    def trigger(self):
        if self.active or self.cooldown > 0: return
        self.active, self.duration, self.cooldown = True, self.max_duration, random.randint(80, 160)
        self.points = []
        cx, cy = random.randint(int(self.screen_width*0.2), int(self.screen_width*0.8)), random.randint(0, int(self.screen_height*0.3))
        while cy < self.screen_height * 0.8:
            nx, ny = cx + random.randint(-30, 30), cy + random.randint(20, 60)
            self.points.append(((cx, cy), (nx, ny)))
            cx, cy = nx, ny
    def update(self, dt):
        if self.active: self.duration -= 1; self.active = self.duration > 0
        if self.cooldown > 0: self.cooldown -= 1
    def draw(self, surface):
        if not self.active: return
       
        for start, end in self.points:
            pygame.draw.line(surface, (220, 220, 255), start, end, 2)
            pygame.draw.line(surface, (180, 200, 255), start, end, 1)