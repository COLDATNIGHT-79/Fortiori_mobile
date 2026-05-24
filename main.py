import pygame
import sys
import os

if sys.stdout is not None:
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except Exception:
        pass


if getattr(sys, 'frozen', False):
    _log_path = os.path.join(os.path.dirname(sys.executable), 'fortiori_log.txt')
    _log_file = open(_log_path, 'w', encoding='utf-8', buffering=1)
    sys.stdout = _log_file
    sys.stderr = _log_file

import config
import options
import animations
import menu
import game
import wallpaper
import dating_sim
import steam
import random
from asset_manager import assets
import traceback
import numpy
import functools
import threading
import time
import loading_screen
import wallpaper
from steam import achievement_manager
from stats import player_stats, ACH_WALLPAPER
from sound_manager import sound_manager
from background import SkyBackground
import buffs as bf
import debuff as db 
import localization

START_TIME = time.time()
VIRTUAL_LMB = False  # Global state for keyboard-simulated mouse hold

class KeyboardNavigator:
    def __init__(self):
        self.focused_index = 0

    def get_interactables(self, current_state, game_inst, menu_inst, dating_scene_inst=None):
        """Identifies all currently active and visible clickable elements."""
        buttons = []
        
        if current_state == 'playing':
            # Priority 1: High-level Modals
            if game_inst.show_debuff_popup:
                buttons = [game_inst.debuff_popup_ok_button]
            elif game_inst.show_buff_selection:
                buttons = game_inst.buff_choice_buttons
            elif game_inst.show_shop:
                buttons = list(game_inst.shop_buttons.values())
            elif game_inst.ingame_menu_open:
                buttons = list(game_inst.ingame_menu_buttons.values())
            
            # Priority 2: Secondary Screens
            elif game_inst.show_buff_inventory:
                buttons = [game_inst.buff_inventory_back_button]
                # Mock rect for the card in the center of the inventory stack
                card_rect = pygame.Rect(0, 0, 300, 420)
                card_rect.center = (config.VIRTUAL_WIDTH // 2, config.VIRTUAL_HEIGHT // 2)
                buttons.append(type('Mock', (object,), {'rect': card_rect}))
            elif game_inst.show_help_popup:
                buttons = list(game_inst.help_popup_tabs.values())
                buttons.append(game_inst.help_popup_back_button)
            
            # Priority 3: Field Gameplay
            else:
                buttons = [
                    game_inst.multiply_btn, 
                    game_inst.buffs_btn, 
                    game_inst.ingame_menu_toggle_button,
                    game_inst.effects_history_btn
                ]
                # Virtual UI regions for tooltips
                if game_inst.current_boss and game_inst.boss_name_rect:
                    buttons.append(type('Mock', (object,), {'rect': game_inst.boss_name_rect}))
                elif game_inst.score_text_rect:
                    buttons.append(type('Mock', (object,), {'rect': game_inst.score_text_rect}))
                
                buttons += game_inst.get_all_cards()

        elif current_state == 'landing':
            buttons = list(menu_inst.landing_buttons)
            if hasattr(menu_inst, 'stats_button'): buttons.append(menu_inst.stats_button)
            if hasattr(menu_inst, 'compendium_button'): buttons.append(menu_inst.compendium_button)
            if hasattr(menu_inst, 'wallpaper_button'): buttons.append(menu_inst.wallpaper_button)
            if hasattr(menu_inst, 'title_animation'): buttons.append(menu_inst.title_animation)
        elif current_state == 'mode_selection':
            # Add the mode buttons (Normal, Bossless, Chill, Back)
            buttons = list(menu_inst.mode_selection_buttons)
            
            # Add the style carousel arrows
            if hasattr(menu_inst, 'play_style_buttons'):
                buttons += list(menu_inst.play_style_buttons.values())
            
            # Add the Start Game button
            if hasattr(menu_inst, 'start_game_button'):
                buttons.append(menu_inst.start_game_button)
            
            # Add the operation buttons (Multiply, Add)
            if hasattr(menu_inst, 'operation_ui'):
                buttons += list(menu_inst.operation_ui.values())
            
            # Add the Presents Mode button
            if hasattr(menu_inst, 'presents_mode_btn'):
                buttons.append(menu_inst.presents_mode_btn)
        elif current_state == 'options':
            for attr in ['settings_ui', 'graphics_ui', 'audio_ui', 'gameplay_ui']:
                if hasattr(menu_inst, attr):
                    buttons += list(getattr(menu_inst, attr).values())

        elif current_state == 'credits':
            if hasattr(menu_inst, 'credits_back_btn'): buttons = [menu_inst.credits_back_btn]

        elif current_state == 'compendium':
            if hasattr(menu_inst, 'compendium_ui'): buttons += list(menu_inst.compendium_ui.values())
            if hasattr(menu_inst, 'compendium_cards'): buttons += menu_inst.compendium_cards
        elif current_state == 'challenges':
            if hasattr(menu_inst, 'challenges_ui'):
                # Add Back and Start buttons
                buttons += list(menu_inst.challenges_ui.values())
            if hasattr(menu_inst, 'challenge_buttons_list'):
                # Add the list of challenge selection buttons
                buttons += menu_inst.challenge_buttons_list

        elif current_state == 'dating' and dating_scene_inst:
  
            if dating_scene_inst.state == 'dialogue' and dating_scene_inst.text_complete:

               buttons = [type('Mock', (object,), {'rect': r}) for r in dating_scene_inst.choice_rects]
            
            # If there's a quit confirmation box
            if dating_scene_inst.quit_confirm:
                box_w, box_h = 400, 200
                box_rect = pygame.Rect((config.VIRTUAL_WIDTH - box_w)//2, (config.VIRTUAL_HEIGHT - box_h)//2, box_w, box_h)
                yes_rect = pygame.Rect(box_rect.x + 50, box_rect.bottom - 70, 120, 50)
                no_rect = pygame.Rect(box_rect.right - 170, box_rect.bottom - 70, 120, 50)
                buttons = [
                    type('Mock', (object,), {'rect': yes_rect}),
                    type('Mock', (object,), {'rect': no_rect})
                ]

        elif current_state == 'dating_menu' and dating_scene_inst:
            buttons = dating_scene_inst.get_menu_choices()

        # Filter only items that are visible and have valid dimensions
        interactables = [b for b in buttons if hasattr(b, 'rect') and b.rect.width > 1]
        
        if not interactables:
            self.focused_index = 0
        else:
            self.focused_index %= len(interactables)
            
        return interactables

    def navigate(self, direction, interactables):
        if not interactables: return
        
        current_center = interactables[self.focused_index].rect.center
        best_dist = float('inf')
        new_index = self.focused_index

        for i, target in enumerate(interactables):
            if i == self.focused_index: continue
            dx, dy = target.rect.centerx - current_center[0], target.rect.centery - current_center[1]
            
            if (direction == "UP" and dy >= 0) or (direction == "DOWN" and dy <= 0) or \
               (direction == "LEFT" and dx >= 0) or (direction == "RIGHT" and dx <= 0):
                continue
            
            dist = dx**2 + dy**2
            if dist < best_dist:
                best_dist, new_index = dist, i
        
        self.focused_index = new_index

def log_time(message):
    elapsed = time.time() - START_TIME
    print(f"[{elapsed:6.2f}s] {message}")

def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(os.path.dirname(__file__))
    return os.path.join(base_path, relative_path)

def set_loading_icon():
    try:
        icon_path = resource_path(os.path.join("Assets", "game.ico"))
        icon_surface = pygame.image.load(icon_path)
        pygame.display.set_icon(icon_surface)
    except Exception as e:
        print(f"⚠️ Warning: Could not set loading screen icon: {e}")

crt_lines_surface = None
gamma_surface = None

def preload_all_buff_debuff_artwork():
    BASE_SIZE = (512, 512) 
    if not assets.use_cache:
        print("⚠️ Asset cache not ready, skipping VRAM preload.")
        return

    count = 0
    if bf and hasattr(bf, 'BUFF_DATA'):
        for buff_id in bf.BUFF_DATA.keys():
            try:
                bf.get_artwork(buff_id, BASE_SIZE)
                count += 1
            except Exception as e:
                print(f"Failed to preload buff {buff_id}: {e}")

    if db and hasattr(db, 'DEBUFF_DATA'):
        for debuff_id in db.DEBUFF_DATA.keys():
            try:
                db.get_artwork(debuff_id, BASE_SIZE)
                count += 1
            except Exception as e:
                print(f"Failed to preload debuff {debuff_id}: {e}")
                
    print(f"✅ Pre-loaded {count} Buff/Debuff Artworks into VRAM.")

@functools.lru_cache(maxsize=32)
def generate_crt_lines(width, height, intensity_q):
    if intensity_q <= 0:
        return None
    surf = pygame.Surface((width, height), pygame.SRCALPHA)
    base_alpha = int(20 + (intensity_q / 12) * 180)
    line_color = (0, 0, 0)
    dark_alpha = min(255, int(base_alpha * 1.5))
    strip_dark = pygame.Surface((width, 2), pygame.SRCALPHA)
    strip_dark.fill((*line_color, dark_alpha))
    for y in range(0, height, 3):
        surf.blit(strip_dark, (0, y))
    return surf.convert_alpha() if pygame.display.get_surface() else surf

@functools.lru_cache(maxsize=32)
def generate_gamma_overlay(width, height, intensity_q):
    if intensity_q <= 0:
        return None
    alpha = int((intensity_q / 20) * 120)
    if alpha <= 0:
        return None
    overlay = pygame.Surface((width, height), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, alpha))
    return overlay.convert_alpha() if pygame.display.get_surface() else overlay

def set_game_icon():
    try:
        if assets.game_icon:
            pygame.display.set_icon(assets.game_icon)
    except Exception as e:
        print(f"Warning: Could not set window icon: {e}")

def apply_video_settings_smart(current_screen=None):
    import background 
    if current_screen:
        pygame.display.quit()
        pygame.display.init()
        
    flags = pygame.FULLSCREEN | pygame.DOUBLEBUF | pygame.HWSURFACE
    # On Android, passing (0, 0) uses native resolution
    screen = pygame.display.set_mode((0, 0), flags)
    
    # Update config dynamically to match the real screen size (just in case it changed)
    config.VIRTUAL_WIDTH = screen.get_width()
    config.VIRTUAL_HEIGHT = screen.get_height()
    
    pygame.display.set_caption("Fortiori")
    set_game_icon()
    background.lerp_color_cached.cache_clear()
    background.get_gradient_surface.cache_clear()
    return screen

def get_scaled_mouse_pos(screen_pos, screen_rect, virtual_surface_rect):
    if pygame.display.get_surface().get_flags() & pygame.SCALED:
        mx, my = screen_pos
        return (max(0, min(config.VIRTUAL_WIDTH, mx)), max(0, min(config.VIRTUAL_HEIGHT, my)))
    if virtual_surface_rect.width == 0 or virtual_surface_rect.height == 0:
        return (0, 0)
    x_ratio = (screen_pos[0] - virtual_surface_rect.left) / virtual_surface_rect.width
    y_ratio = (screen_pos[1] - virtual_surface_rect.top) / virtual_surface_rect.height
    return (
        max(0, min(config.VIRTUAL_WIDTH, int(config.VIRTUAL_WIDTH * x_ratio))),
        max(0, min(config.VIRTUAL_HEIGHT, int(config.VIRTUAL_HEIGHT * y_ratio)))
    )

def _perform_loading_tasks_sync(screen):
    loading_tasks = [
        ("Loading settings...", options.load_settings),
        ("Loading language...", lambda: localization.load_language(options.game_settings.get('language', 'en'))),
        ("Contacting Steam...", steam.initialize_steam),
        ("Loading player stats...", lambda: player_stats.grant_first_launch_achievement()),
        ("Unpacking Audio Archive...", sound_manager.init_mixer),
        ("Unpacking Assets & Buffs...", lambda: assets.initialize(options.TEXT_SCALES, options.game_settings)),
        ("Loading fonts...", lambda: assets.load_fonts(options.TEXT_SCALES, options.game_settings)),
        ("Loading tutorial icons...", assets.load_tutorial_icons),
        ("Pre-loading Artwork to VRAM...", preload_all_buff_debuff_artwork),
        ("Initializing game UI...", game.init_ui),
        ("Initializing menu UI...", menu.init_ui)
    ]
    
    font = pygame.font.Font(None, 36)
    for text, task_func in loading_tasks:
        for event in pygame.event.get():
            if event.type == pygame.QUIT: 
                pygame.quit()
                sys.exit()
                
        screen.fill((30, 30, 35))
        text_surf = font.render(text, True, (255, 255, 255))
        screen.blit(text_surf, (800//2 - text_surf.get_width()//2, 600//2))
        pygame.display.flip()
        
        task_func()
        
    start_time = pygame.time.get_ticks()
    while not steam.stats_ready:
        if pygame.time.get_ticks() - start_time > 3000: break
        pygame.time.wait(100)

def main():
    global crt_lines_surface, gamma_surface, VIRTUAL_LMB
    pygame.init()
    
    # NEW: Android Dynamic Resolution
    display_info = pygame.display.Info()
    # If on desktop it might return the desktop res, on mobile it returns the native device res.
    config.VIRTUAL_WIDTH = display_info.current_w
    config.VIRTUAL_HEIGHT = display_info.current_h
    
    # Scale max_cards to perfectly fit screen width
    import game
    game.max_cards = max(3, int(config.VIRTUAL_WIDTH / (config.CARD_WIDTH + 15))) # 15 is spacing
    
    # --- Controller Initialization ---
    pygame.joystick.init()
    joysticks = [pygame.joystick.Joystick(i) for i in range(pygame.joystick.get_count())]
    for joy in joysticks:
        joy.init()
        
    last_joy_move = 0          
    joy_cooldown = 300         
    using_controller = False   
    virtual_mouse_state = {'left_down': False, 'start_time': 0}
    navigator = KeyboardNavigator()
    # ---------------------------------
    pygame.event.set_allowed([pygame.QUIT, pygame.KEYDOWN, pygame.KEYUP, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION, pygame.VIDEORESIZE])
    _original_get_pressed = pygame.mouse.get_pressed
    def _patched_get_pressed(*args, **kwargs):
        buttons = list(_original_get_pressed(*args, **kwargs))
        if VIRTUAL_LMB:
            buttons[0] = 1  # Force LMB to appear pressed
        return tuple(buttons)
    pygame.mouse.get_pressed = _patched_get_pressed
   
    set_loading_icon()
    LOADING_SCREEN_SURFACE = pygame.display.set_mode((800, 600))
    _perform_loading_tasks_sync(LOADING_SCREEN_SURFACE)
    SCREEN = apply_video_settings_smart(LOADING_SCREEN_SURFACE)
    clock = pygame.time.Clock()
    VIRTUAL_SURFACE = pygame.Surface((config.VIRTUAL_WIDTH, config.VIRTUAL_HEIGHT))
    cached_viewport = None
    
    def recalculate_viewport(screen):
        sw, sh = screen.get_size()
        return pygame.Rect(0, 0, sw, sh), 1.0

    running, game_state = True, 'splash'
    splash_texts = [
        animations.SplashText([(localization.t('splash.from'), (255,255,255)), ("79GAMES", (222,49,99))], assets.fonts['large'], 5000, 0.2, 0.2),
        animations.SplashText([(localization.t('splash.love'), (255,255,255))], assets.fonts['font'], 4000, 0.3, 0.3)
    ]
    current_splash_index = 0
    background_loader = {'background': None, 'thread': None}
    def load_background_task(l): l['background'] = SkyBackground(config.VIRTUAL_WIDTH, config.VIRTUAL_HEIGHT)
    menu_background, active_background_for_menu, wallpaper_scene = None, None, None
    from wallpaper import WallpaperScene
    wallpaper_scene = WallpaperScene(config.VIRTUAL_WIDTH, config.VIRTUAL_HEIGHT)
    dating_scene = dating_sim.DatingScene(config.VIRTUAL_WIDTH, config.VIRTUAL_HEIGHT)
    dating_game_config = None  # Stores dating-mode game config during gameplay rounds
    title_animation = animations.TitleDropAnimation(assets.title_image, font=assets.fonts['extra_large'], text=localization.t('game.fortiori'))

    def _q(i, steps=12): return max(0, min(steps, int(round(i * steps))))
    crt_lines_surface = generate_crt_lines(config.VIRTUAL_WIDTH, config.VIRTUAL_HEIGHT, _q(options.game_settings['crt_lines_intensity']))
    gamma_surface = generate_gamma_overlay(config.VIRTUAL_WIDTH, config.VIRTUAL_HEIGHT, _q(options.game_settings['gamma'], steps=20))

    while running:
        dt = clock.tick(1000) 
        current_time = pygame.time.get_ticks()
        sound_manager.update()

        # 1. Update Viewport and Mouse Pos first
        if cached_viewport is None:
            SCREEN = pygame.display.get_surface()
            virtual_surface_rect, scale = recalculate_viewport(SCREEN)
            cached_viewport = (virtual_surface_rect, scale)
        else: 
            virtual_surface_rect, scale = cached_viewport

        scaled_mouse_pos = get_scaled_mouse_pos(pygame.mouse.get_pos(), SCREEN.get_rect(), virtual_surface_rect)

        # 2. DEFINE INTERACTABLES BEFORE CONTROLLER LOGIC
        # This prevents the UnboundLocalError
        interactables = navigator.get_interactables(game_state, game, menu, dating_scene)

        # 3. Detect physical mouse movement to disable snapping
        if any(abs(v) > 2 for v in pygame.mouse.get_rel()):
            using_controller = False

        # 4. Controller Polling
        for joy in joysticks:
            axes_x = joy.get_axis(0)
            axes_y = joy.get_axis(1)
            deadzone = 0.5
            
            if (abs(axes_x) > deadzone or abs(axes_y) > deadzone) and (current_time - last_joy_move > joy_cooldown):
                using_controller = True
                last_joy_move = current_time
                
                direction = None
                if axes_y < -deadzone: direction = "UP"
                elif axes_y > deadzone: direction = "DOWN"
                elif axes_x < -deadzone: direction = "LEFT"
                elif axes_x > deadzone: direction = "RIGHT"
                
                if direction and interactables:
                    navigator.navigate(direction, interactables)
                    target_v = interactables[navigator.focused_index].rect.center
                    target_s = (int(target_v[0] * scale + virtual_surface_rect.x), 
                                int(target_v[1] * scale + virtual_surface_rect.y))
                    pygame.mouse.set_pos(target_s)

            # Left Trigger (VIRTUAL_LMB)
            lt_value = joy.get_axis(4) 
            if lt_value > 0.5 and not VIRTUAL_LMB:
                using_controller = True
                VIRTUAL_LMB = True
                pygame.event.post(pygame.event.Event(pygame.KEYDOWN, {'key': pygame.K_SPACE}))
            elif lt_value < 0.2 and VIRTUAL_LMB:
                VIRTUAL_LMB = False
                pygame.event.post(pygame.event.Event(pygame.KEYUP, {'key': pygame.K_SPACE}))

            # Right Trigger (Enter)
            if joy.get_axis(5) > 0.5:
                using_controller = True
                pygame.event.post(pygame.event.Event(pygame.KEYDOWN, {'key': pygame.K_RETURN}))
            
            # B Button (Escape)
            if joy.get_button(1): 
                pygame.event.post(pygame.event.Event(pygame.KEYDOWN, {'key': pygame.K_ESCAPE}))

        # 5. Persistent Mouse Lock (Only if using controller)
        if VIRTUAL_LMB and interactables and using_controller:
            target_v = interactables[navigator.focused_index].rect.center
            target_s = (int(target_v[0] * scale + virtual_surface_rect.x), 
                        int(target_v[1] * scale + virtual_surface_rect.y))
            pygame.mouse.set_pos(target_s)
            
            if not virtual_mouse_state['left_down']:
                pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, 
                                 {'button': 1, 'pos': target_s}))
                virtual_mouse_state['left_down'] = True
        if cached_viewport is None:
            SCREEN = pygame.display.get_surface()
            virtual_surface_rect, scale = recalculate_viewport(SCREEN)
            cached_viewport = (virtual_surface_rect, scale)
            screen_rect = SCREEN.get_rect()
        else: virtual_surface_rect, scale = cached_viewport

        if steam.is_steam_running and steam.steam_obj:
            steam.steam_obj.run_callbacks()
            achievement_manager.process_pending_unlocks()
        
        player_stats.check_and_grant_startup_achievements()
        scaled_mouse_pos = get_scaled_mouse_pos(pygame.mouse.get_pos(), SCREEN.get_rect(), virtual_surface_rect)
        
        # Get context-aware interactables
        interactables = navigator.get_interactables(game_state, game, menu)
        
        # Persistent Mouse Lock for holding Space (Claiming buffs, splitting)
        if VIRTUAL_LMB and interactables and (using_controller or True): # Force enabled for keyboard too
            target_v = interactables[navigator.focused_index].rect.center
            target_s = (int(target_v[0] * scale + virtual_surface_rect.x), 
                        int(target_v[1] * scale + virtual_surface_rect.y))
            pygame.mouse.set_pos(target_s)
            
            if not virtual_mouse_state['left_down']:
                pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, 
                                 {'button': 1, 'pos': target_s}))
                virtual_mouse_state['left_down'] = True
                virtual_mouse_state['start_time'] = pygame.time.get_ticks()
        else:
            if virtual_mouse_state['left_down']:
               virtual_mouse_state['left_down'] = False
               
        # Native Touch Gesture Tracking
        if not hasattr(main, 'active_fingers'): main.active_fingers = {}
        
        for event in pygame.event.get():
            # Handle Android lifecycle events
            if event.type == pygame.APP_WILLENTERBACKGROUND:
                sound_manager.pause_all()
                if game_state == 'playing': game.ingame_menu_open = True
            elif event.type == pygame.APP_DIDENTERFOREGROUND:
                sound_manager.unpause_all()
                
            # Native Touch Processing
            if event.type == pygame.FINGERDOWN:
                main.active_fingers[event.finger_id] = {
                    'start_time': pygame.time.get_ticks(),
                    'start_y': event.y,
                    'last_y': event.y
                }
            elif event.type == pygame.FINGERMOTION:
                if event.finger_id in main.active_fingers:
                    finger = main.active_fingers[event.finger_id]
                    dy_norm = event.y - finger['last_y']
                    # Moved 2% of screen vertically
                    if abs(dy_norm) > 0.02:
                        pygame.event.post(pygame.event.Event(pygame.MOUSEWHEEL, {'y': -1 if dy_norm > 0 else 1, 'x': 0}))
                        finger['last_y'] = event.y
            elif event.type == pygame.FINGERUP:
                if event.finger_id in main.active_fingers:
                    finger = main.active_fingers.pop(event.finger_id)
                    duration = pygame.time.get_ticks() - finger['start_time']
                    # Long press detection: > 400ms and didn't drag much
                    if duration > 400 and abs(event.y - finger['start_y']) < 0.03:
                        x_pix, y_pix = int(event.x * config.VIRTUAL_WIDTH), int(event.y * config.VIRTUAL_HEIGHT)
                        pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, {'button': 3, 'pos': (x_pix, y_pix)}))
                        pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONUP, {'button': 3, 'pos': (x_pix, y_pix)}))

            if event.type == pygame.MOUSEMOTION:
                # Update scaled_mouse_pos immediately so UI elements react to navigator/mouse movement in the same frame
                scaled_mouse_pos = get_scaled_mouse_pos(event.pos, SCREEN.get_rect(), virtual_surface_rect)

            if event.type == pygame.QUIT: 
                if game_state == 'dating':
                    dating_scene.save_dating_state()
                running = False
            if game_state == 'wallpaper':
                # Map the virtual mouse position for the wallpaper UI
                result = wallpaper_scene.handle_events(event, scaled_mouse_pos)
                if result and result.get('action') == 'back_to_menu':
                    game_state = 'landing'
                
                continue
            if game_state == 'dating_menu':
                result = dating_scene.handle_menu_events(event, scaled_mouse_pos)
                if result:
                    if result.get('action') == 'start_dating':
                        dating_scene.delete_dating_save()
                        dating_scene.reset()
                        game_state = 'dating'
                        sound_manager.play_adaptive_music('dating')
                    elif result.get('action') == 'resume_dating':
                        # Check if there's a saved card game to resume
                        snapshot = getattr(dating_scene, '_card_game_snapshot', None)
                        if snapshot:
                            game.restore_card_game_snapshot(snapshot)
                            dating_scene._card_game_snapshot = None
                            # Re-create dating_game_config so the result handler works
                            dating_game_config = {
                                'dating_mode': True,
                                'mode': snapshot.get('play_style', 'Royal'),
                                'play_style': snapshot.get('play_style', 'Royal'),
                                'score_threshold': snapshot.get('dating_score_threshold', 0),
                            }
                            game_state = 'playing'
                        else:
                            game_state = 'dating'
                        sound_manager.play_adaptive_music('dating')
                    elif result.get('action') == 'back_to_menu':
                        game_state = 'landing'
                        sound_manager.play_adaptive_music('main_menu')
                continue
            if game_state == 'dating':
                result = dating_scene.handle_events(event, scaled_mouse_pos)
                if result:
                    if result.get('action') == 'back_to_menu':
                        dating_scene.save_dating_state() # Force save
                        dating_scene.refresh_menu_buttons() # Refresh buttons immediately
                        game_state = 'landing'
                        sound_manager.play_adaptive_music('main_menu')
                    elif result.get('action') == 'start_game':
                        dating_game_config = result['game_config']
                        gc = {
                            'mode': dating_game_config['mode'],
                            'play_style': dating_game_config['play_style'],
                            'dating_mode': dating_game_config.get('dating_mode', False),
                            'score_threshold': dating_game_config.get('score_threshold', 0),
                        }
                        title_animation.reset()
                        game.initialize_game(gc)
                        game.intro_animation.start()
                        game_state = 'title_anim'
                continue
            if event.type == pygame.KEYDOWN:

              
                if game_state == 'dating':
                    if event.key in (pygame.K_UP, pygame.K_w):
                        if dating_scene.choices and dating_scene.text_complete:
                            dating_scene.hovered_choice = (dating_scene.hovered_choice - 1) % len(dating_scene.choices)
                            sound_manager.play_sfx('ui_hover')
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        if dating_scene.choices and dating_scene.text_complete:
                            dating_scene.hovered_choice = (dating_scene.hovered_choice + 1) % len(dating_scene.choices)
                            sound_manager.play_sfx('ui_hover')
                    elif event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_z):
                        if not dating_scene.text_complete:
                            dating_scene.typewriter_text = dating_scene.full_text
                            dating_scene.typewriter_index = len(dating_scene.full_text)
                            dating_scene.text_complete = True
                        elif dating_scene.choices:
                            dating_scene.select_choice(dating_scene.hovered_choice)
                        else:
                            # Advance if no choices (Linear dialogue)
                            node = dating_sim.STORY_DATA.get(dating_scene.current_node_id)
                            if node and 'next' in node:
                                dating_scene._start_node(node['next'])

                if game_state == 'splash':
                    current_splash_index = len(splash_texts)
                    continue
                # Arrow Keys: Navigation
                if event.key in [pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT]:
                    dir_map = {pygame.K_UP: "UP", pygame.K_DOWN: "DOWN", pygame.K_LEFT: "LEFT", pygame.K_RIGHT: "RIGHT"}
                    navigator.navigate(dir_map[event.key], interactables)
                    if interactables:
                        target_v = interactables[navigator.focused_index].rect.center
                        target_s = (int(target_v[0] * scale + virtual_surface_rect.x), int(target_v[1] * scale + virtual_surface_rect.y))
                        pygame.mouse.set_pos(target_s)

                # Space: Simulated LMB (Persistent)
                if event.key == pygame.K_SPACE:
                    VIRTUAL_LMB = True
                    
                # Enter: Simulated RMB
                elif event.key == pygame.K_RETURN:
                    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, {'button': 3, 'pos': pygame.mouse.get_pos()}))
                    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONUP, {'button': 3, 'pos': pygame.mouse.get_pos()}))

                # Shifts: Mouse Wheel Scrolling
                elif event.key == pygame.K_LSHIFT:
                    pygame.event.post(pygame.event.Event(pygame.MOUSEWHEEL, {'y': 1, 'x': 0}))
                elif event.key == pygame.K_RSHIFT:
                    pygame.event.post(pygame.event.Event(pygame.MOUSEWHEEL, {'y': -1, 'x': 0}))

            if event.type == pygame.KEYUP:
                if event.key == pygame.K_SPACE:
                    VIRTUAL_LMB = False
                    # Force a cleanup - send MOUSEUP regardless of current state
                    current_pos = pygame.mouse.get_pos()
                    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONUP, 
                                                         {'button': 1, 'pos': current_pos}))
                    # Reset tracking state
                    virtual_mouse_state['left_down'] = False

            if event.type == pygame.VIDEORESIZE: cached_viewport = None

            # Standard Game/Menu logic handlers
            result = None
            if game_state in ['landing', 'options', 'credits', 'stats_page', 'mode_selection', 'compendium','challenges']:
                if game_state == 'landing':
                    title_animation.handle_event(event, scaled_mouse_pos)
                result = menu.handle_events(event, scaled_mouse_pos, game_state)
            elif game_state in ['playing', 'title_anim']:
                result = game.handle_events(event, scaled_mouse_pos)

            if result:
                if 'new_state' in result:
                    new_state = result['new_state']
                    if new_state == 'landing' and dating_game_config:
                        won = getattr(game, 'you_won', False)
                        game_score = getattr(game, 'score', 0)
                        dating_scene.report_game_result(
                            won, game_score,
                            dating_game_config.get('win_node', 'pick_second'),
                            dating_game_config.get('lose_node', 'pick_second'),
                        )
                        dating_game_config = None
                        game.SAVE_FILE = 'savegame.json'
                        game.dating_mode_active = False
                        # BUG 3 FIX: Go to 'dating' not 'landing', so the date continues
                        game_state = 'dating'
                        sound_manager.play_adaptive_music('dating')
                    else:
                        game_state = new_state
                        if game_state == 'dating_menu':
                            dating_game_config = None
                            dating_scene.refresh_menu_buttons()
                        
                        if game_state == 'landing': 
                            if dating_game_config:
                                # If we backed out of a dating game (e.g. from pause menu), go to Dating Title
                                # BUG FIX: Save progress before returning to menu!
                                snapshot = game.get_card_game_snapshot()
                                dating_scene.save_dating_state(card_game_state=snapshot)
                                dating_scene.refresh_menu_buttons()
                                
                                game_state = 'dating_menu'
                                dating_game_config = None
                                game.SAVE_FILE = 'savegame.json'
                                game.dating_mode_active = False # Ensure reset
                                sound_manager.play_adaptive_music('main_menu') 
                            else:
                                active_background_for_menu = None
                if 'game_config' in result:
                    title_animation.reset()
                    game.initialize_game(result['game_config'])
                    game.intro_animation.start()
                action = result.get('action')
                if action == 'back_to_dating_menu':
                    # Player quit the card game from pause menu — save progress, no fail
                    snapshot = game.get_card_game_snapshot()
                    dating_scene.save_dating_state(card_game_state=snapshot)
                    dating_scene.refresh_menu_buttons() # BUG FIX: Refresh buttons so 'Continue' appears!
                    dating_game_config = None
                    game.SAVE_FILE = 'savegame.json'  # Reset so main game isn't affected
                    game.dating_mode_active = False
                    game_state = 'dating_menu'
                    sound_manager.play_adaptive_music('main_menu')
                elif action == 'dating_result':
                    won = result.get('won', False)
                    game_score = getattr(game, 'score', 0)
                    if dating_game_config:
                        dating_scene.report_game_result(
                            won, game_score,
                            dating_game_config.get('win_node', 'pick_second'),
                            dating_game_config.get('lose_node', 'pick_second'),
                        )
                        dating_game_config = None
                    game.SAVE_FILE = 'savegame.json'  # Reset so main game isn't affected
                    game.dating_mode_active = False
                    game_state = 'dating'
                    sound_manager.play_adaptive_music('popup')

                elif action == 'apply_video':
                    SCREEN = apply_video_settings_smart(SCREEN)
                    cached_viewport = None
                    crt_lines_surface = generate_crt_lines(config.VIRTUAL_WIDTH, config.VIRTUAL_HEIGHT, _q(options.game_settings['crt_lines_intensity']))
                elif action == 'resize_fonts':
                    try:
                        menu.get_cached_text_surf.cache_clear()
                        menu._current_font_cache.clear()
                        menu._last_readability_mode = None
                    except Exception: pass
                    assets.load_fonts(options.TEXT_SCALES, options.game_settings)
                    menu.init_ui(); game.init_ui()
                elif action == 'change_language':
                    lang = result.get('language', 'en')
                    options.game_settings['language'] = lang
                    localization.load_language(lang)
                    try:
                        menu.get_cached_text_surf.cache_clear()
                        menu._current_font_cache.clear()
                        menu._last_readability_mode = None
                    except Exception: pass
                    assets.reload_fonts_for_language(options.TEXT_SCALES, options.game_settings)
                    menu.init_ui(); game.init_ui()
                    options.save_settings()
                    title_animation = animations.TitleDropAnimation(assets.title_image, font=assets.fonts['extra_large'], text=localization.t('game.fortiori'))
                elif action == 'open_settings':
                    game_state = 'options'
                    menu.previous_menu_state = 'playing'
                    active_background_for_menu = result.get('background')
                elif action == 'update_crt_lines':
                    crt_lines_surface = generate_crt_lines(config.VIRTUAL_WIDTH, config.VIRTUAL_HEIGHT, _q(options.game_settings['crt_lines_intensity']))
                elif action == 'update_gamma':
                    gamma_surface = generate_gamma_overlay(config.VIRTUAL_WIDTH, config.VIRTUAL_HEIGHT, _q(options.game_settings['gamma'], steps=20))
                elif action == 'exit': running = False
                elif action == 'continue_game':
                    title_animation.reset()
                    game_state = 'playing' if game.load_game() else 'mode_selection'
                elif action == 'reload_background_properties':
                    if menu_background: menu_background.reload_settings()
                    if active_background_for_menu: active_background_for_menu.reload_settings()
                    if game.sky_background: game.sky_background.reload_settings()

        # Scene Updates
        if game_state == 'splash':
            
            if background_loader['thread'] is None:
                background_loader['thread'] = threading.Thread(target=load_background_task, args=(background_loader,))
                background_loader['thread'].start()
            if current_splash_index < len(splash_texts):
                splash_texts[current_splash_index].update(dt)
                if splash_texts[current_splash_index].is_finished(): current_splash_index += 1
            else:
                if background_loader['thread'].is_alive(): background_loader['thread'].join()
                if menu_background is None: menu_background = background_loader['background']
                game_state = 'landing'; sound_manager.play_adaptive_music('main_menu')
       
        elif game_state == 'wallpaper':
            wallpaper_scene.update(dt)
        elif game_state == 'dating':
            dating_scene.update(dt)
            if dating_scene.state == 'done':
                game_state = 'dating_menu'
                sound_manager.play_adaptive_music('main_menu')
        elif game_state == 'dating_menu':
            dating_scene.update_menu(dt)
        if game_state in ['landing', 'options', 'credits', 'stats_page', 'mode_selection', 'compendium','challenges']:
            bg = active_background_for_menu or menu_background
            if bg: bg.update_for_menu(dt)
            if game_state == 'landing': title_animation.update(dt, scaled_mouse_pos)
        elif game_state in ['playing', 'title_anim']:
            game.update(dt)
        
        # Rendering
        VIRTUAL_SURFACE.fill((30, 30, 35))
        if game_state == 'splash' and current_splash_index < len(splash_texts):
            splash_texts[current_splash_index].draw(VIRTUAL_SURFACE)
        elif game_state == 'wallpaper':
            wallpaper_scene.draw(VIRTUAL_SURFACE, dt)
        elif game_state == 'dating':
            dating_scene.draw(VIRTUAL_SURFACE, dt)
        elif game_state == 'dating_menu':
            dating_scene.draw_menu(VIRTUAL_SURFACE, dt)
        elif game_state in ['landing', 'options', 'credits', 'stats_page', 'mode_selection', 'compendium','challenges']:
            menu.draw(VIRTUAL_SURFACE, dt, game_state, active_background_for_menu or menu_background, title_animation if game_state == 'landing' else None)
        elif game_state == 'title_anim':
            game.draw(VIRTUAL_SURFACE, dt, scaled_mouse_pos)
            if game.intro_animation and not game.intro_animation.is_active: game_state = 'playing'
        elif game_state == 'playing':
            game.draw(VIRTUAL_SURFACE, dt, scaled_mouse_pos)
        
        if options.game_settings['gamma'] > 0 and gamma_surface: VIRTUAL_SURFACE.blit(gamma_surface, (0, 0))
        if options.game_settings['crt_lines_intensity'] > 0 and crt_lines_surface: VIRTUAL_SURFACE.blit(crt_lines_surface, (0, 0))

        if SCREEN.get_flags() & pygame.SCALED: SCREEN.blit(VIRTUAL_SURFACE, (0,0))
        else: pygame.transform.scale(VIRTUAL_SURFACE, SCREEN.get_size(), SCREEN)
        pygame.display.flip()

    pygame.quit(); sys.exit()

if __name__ == '__main__': 
    main()