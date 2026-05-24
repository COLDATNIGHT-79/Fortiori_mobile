import random
import time
import pygame
import math
import config
import options

# --- EVENT TYPE CONSTANTS ---
EMPTY = 'empty'
SPLIT = 'split'
BUFF = 'buff'
DEBUFF = 'debuff'
BOSS = 'boss'
STORE = 'store' 

def generate_map(length=60, config_options=None):
    """
    Generates the game map, handling standard modes and specific challenge patterns.
    """
    if config_options is None:
        config_options = {'mode': 'normal'}
    
    play_style = config_options.get('play_style', 'Royal')
    mixed_styles = config_options.get('mixed_styles', [])

    seed = config_options.get('seed', int(time.time()))
    random.seed(seed)
    
    mode = config_options.get('mode', 'normal')
    challenge_id = config_options.get('challenge_id')
    game_map = []
    
    actual_length = length + 1
    
    # --- CHALLENGE SPECIFIC GENERATION ---
    if mode == 'challenge':
        if challenge_id == 'corn_road':
            # 20 Turns, all Debuffs (plus start padding)
            actual_length = 20 + 1
            game_map = [{'type': DEBUFF} for _ in range(actual_length)]
            # Ensure start is empty so player doesn't get hit instantly on load
            if game_map: game_map[0] = {'type': EMPTY}
            return game_map
            
        elif challenge_id == 'day_stalker' or challenge_id == 'night_prowler':
            # --- CUSTOM LONG-FORM BOSS MAPS ---
            try:
                import bosses
                reg_count = len(bosses.REGULAR_BOSS_IDS)
                final_count = len(bosses.FINAL_BOSS_IDS)
            except ImportError:
                reg_count = 15
                final_count = 4

            if challenge_id == 'day_stalker':
                # All regular bosses + 1 Random Final Boss
                final_boss_number = reg_count + 1
            else: 
                # Night Prowler: Every single boss (Regular + Final)
                final_boss_number = reg_count + final_count

            # Calculate a length long enough to fit all bosses with spacing (avg 8.5 turns apart)
            # We use an upper bound of 10 to ensure the loop always finishes within the length.
            actual_length = (final_boss_number * 10) + 10 
            
            # Switch mode to 'normal' internally so it uses the pattern logic below
            # but we pass our custom final_boss_number
            mode = 'normal'
            length = actual_length
        
        # --- FIX START: Handle standard map challenges ---
        elif challenge_id in ['weed_plants', 'you_are_done']:
            # These challenges require a full, normal map structure (7 bosses).
            # We switch mode to 'normal' so it falls through to the logic below.
            mode = 'normal'
        # --- FIX END ---

    # --- STANDARD GENERATION (Normal, Bossless, Chill) ---
    if mode == 'normal':
        event_pattern_before_boss_1 = [EMPTY, BUFF, SPLIT, EMPTY, DEBUFF, BUFF, EMPTY, DEBUFF]
        event_pattern_after_boss_1 = [EMPTY, BUFF, SPLIT, STORE, DEBUFF, BUFF, EMPTY, SPLIT]

        if play_style == 'Jungle' or 'Jungle' in mixed_styles:
            event_pattern_after_boss_1 = [event for event in event_pattern_after_boss_1 if event != STORE]

        boss_turns = set()
        boss_count = 0
        final_boss_number = 7
        
        first_boss_turn = random.randint(7, 10)
        next_boss_turn = first_boss_turn
        
        while next_boss_turn <= length and boss_count < final_boss_number:
            boss_turns.add(next_boss_turn)
            boss_count += 1
            next_boss_turn += random.randint(7, 10)

        for i in range(actual_length):
            turn_number = i - 1
            
            if turn_number in boss_turns:
                game_map.append({'type': BOSS})
            else:
                event_type = event_pattern_before_boss_1[i % len(event_pattern_before_boss_1)] if turn_number < first_boss_turn else event_pattern_after_boss_1[i % len(event_pattern_after_boss_1)]
                game_map.append({'type': event_type, 'count': 1} if event_type == SPLIT else {'type': event_type})
                
    elif mode == 'bossless':
        event_pattern_before_boss_1 = [EMPTY, BUFF, SPLIT, EMPTY, DEBUFF, BUFF, EMPTY, DEBUFF]
        event_pattern_after_boss_1 = [EMPTY, BUFF, SPLIT, STORE, DEBUFF, BUFF, EMPTY, SPLIT]

        if play_style == 'Jungle' or 'Jungle' in mixed_styles:
            event_pattern_after_boss_1 = [event for event in event_pattern_after_boss_1 if event != STORE]
        
        first_boss_turn = random.randint(7, 10) 

        for i in range(actual_length):
            turn_number = i - 1
            event_type = event_pattern_before_boss_1[i % len(event_pattern_before_boss_1)] if turn_number < first_boss_turn else event_pattern_after_boss_1[i % len(event_pattern_after_boss_1)]
            game_map.append({'type': event_type, 'count': 1} if event_type == SPLIT else {'type': event_type})
            
    elif mode == 'chill':
        event_pattern = [SPLIT, EMPTY, BUFF, EMPTY, SPLIT, EMPTY, BUFF, EMPTY, SPLIT, BUFF, EMPTY]
        for i in range(actual_length):
            event_type = event_pattern[i % len(event_pattern)]
            game_map.append({'type': event_type, 'count': 1} if event_type == SPLIT else {'type': event_type})
    
    # --- POST-PROCESSING (Play Styles) ---
    if play_style == 'Synth' or 'Synth' in mixed_styles:
        for i in range(2, len(game_map)):
            is_boss_turn = 'boss_turns' in locals() and (i - 1) in locals()['boss_turns']
            # Don't overwrite Boss nodes in Synth style, especially for Boss Rushes (handled above anyway)
            if game_map[i]['type'] == EMPTY and not is_boss_turn and game_map[i]['type'] != BOSS:
                if mode == 'chill':
                    new_type = random.choice([BUFF, SPLIT])
                else:
                    possible_events = [BUFF, DEBUFF, SPLIT, STORE]
                    if play_style == 'Jungle' or 'Jungle' in mixed_styles:
                        possible_events.remove(STORE)
                    new_type = random.choice(possible_events)
                
                game_map[i] = {'type': new_type}
                if new_type == SPLIT:
                    game_map[i]['count'] = 1

    # Ensure start is clean
    if game_map:
        game_map[0] = {'type': EMPTY}
    if len(game_map) > 1 and mode != 'challenge': # Challenges might want immediate action after index 0
        game_map[1] = {'type': EMPTY}
    
    return game_map

# -----------------------------------------------------------------------------
# --- MAP DRAWING FUNCTIONS (UNCHANGED) ---
# -----------------------------------------------------------------------------

def draw_store_icon(surface, rect, color):
    """Draws a pixel art coin stack for the store."""
    ps = max(2, int(rect.width / 12)) 
    cx, cy = rect.centerx, rect.centery
    coin_color, shadow_color = (255, 215, 0), (200, 160, 0)
    pygame.draw.ellipse(surface, shadow_color, (cx - ps*3, cy + ps, ps*6, ps*3))
    pygame.draw.ellipse(surface, coin_color, (cx - ps*3, cy, ps*6, ps*3))
    pygame.draw.ellipse(surface, shadow_color, (cx - ps*3, cy - ps*1, ps*6, ps*3))
    pygame.draw.ellipse(surface, coin_color, (cx - ps*3, cy - ps*2, ps*6, ps*3))
    pygame.draw.ellipse(surface, shadow_color, (cx - ps*3, cy - ps*3, ps*6, ps*3))
    pygame.draw.ellipse(surface, coin_color, (cx - ps*3, cy - ps*4, ps*6, ps*3))

def draw_buff_icon(surface, rect, color):
    """Draws a pixel art green sword for buffs."""
    ps = max(2, int(rect.width / 12))
    cx, cy = rect.centerx, rect.centery
    blade_color, hilt_color, shine_color = (120, 210, 140), (130, 80, 50), (200, 255, 220)
    pygame.draw.rect(surface, blade_color, (cx - ps, cy - ps*4, ps*2, ps*6))
    pygame.draw.rect(surface, blade_color, (cx - ps//2, cy - ps*5, ps, ps))
    pygame.draw.rect(surface, shine_color, (cx - ps, cy - ps*3, ps, ps*3))
    pygame.draw.rect(surface, hilt_color, (cx - ps*2, cy + ps*2, ps*4, ps))
    pygame.draw.rect(surface, hilt_color, (cx - ps, cy + ps*3, ps*2, ps*2))

def draw_debuff_icon(surface, rect, color):
    """Draws a pixel art pill bottle for debuffs."""
    ps = max(2, int(rect.width / 14))
    cx, cy = rect.centerx, rect.centery
    cap_color, bottle_color, shadow_color = (200, 60, 60), (230, 230, 230), (180, 180, 180)
    pygame.draw.rect(surface, bottle_color, (cx - ps*3, cy - ps*2, ps*6, ps*6))
    pygame.draw.rect(surface, shadow_color, (cx + ps*2, cy - ps*2, ps, ps*6))
    pygame.draw.rect(surface, cap_color, (cx - ps*4, cy - ps*4, ps*8, ps*2))
    pygame.draw.rect(surface, cap_color, (cx - ps*2, cy, ps, ps*3))
    pygame.draw.rect(surface, cap_color, (cx - ps*3, cy + ps, ps*5, ps))

def draw_split_icon(surface, rect, color):
    """Draws a pixel art splitting arrow icon."""
    ps = max(2, int(rect.width / 12))
    cx, cy = rect.centery, rect.centery
    pygame.draw.rect(surface, color, (rect.left + ps*2, cy - ps//2, ps*4, ps))
    pygame.draw.rect(surface, color, (rect.left + ps*5, cy - ps*2, ps, ps*2))
    pygame.draw.rect(surface, color, (rect.left + ps*5, cy + ps, ps, ps*2))
    pygame.draw.rect(surface, color, (rect.left + ps*6, cy - ps*3, ps, ps*2))
    pygame.draw.rect(surface, color, (rect.left + ps*6, cy + ps*2, ps, ps*2))

def draw_boss_icon(surface, rect, color):
    """Draws a pixel art evil face icon for bosses."""
    ps = max(2, int(rect.width / 12))
    cx, cy = rect.centerx, rect.centery
    face_color, eye_color = color, (255, 220, 0)
    pygame.draw.rect(surface, face_color, (cx - ps*4, cy - ps*3, ps*8, ps*7))
    pygame.draw.rect(surface, face_color, (cx - ps*3, cy + ps*4, ps*6, ps))
    pygame.draw.rect(surface, face_color, (cx - ps*4, cy - ps*4, ps*2, ps))
    pygame.draw.rect(surface, face_color, (cx + ps*2, cy - ps*4, ps*2, ps))
    pygame.draw.rect(surface, face_color, (cx - ps*5, cy - ps*5, ps, ps))
    pygame.draw.rect(surface, face_color, (cx + ps*4, cy - ps*5, ps, ps))
    pygame.draw.rect(surface, eye_color, (cx - ps*3, cy - ps, ps*2, ps*2))
    pygame.draw.rect(surface, eye_color, (cx + ps, cy - ps, ps*2, ps*2))

def draw_empty_icon(surface, rect, color):
    """Draws a simple pixel square for empty events."""
    ps = max(2, int(rect.width / 12))
    pygame.draw.rect(surface, color, (rect.centerx - ps, rect.centery - ps, ps*2, ps*2))

def draw_start_icon(surface, rect, color):
    """Draws a pixel art 'play' triangle for the start event."""
    ps = max(2, int(rect.width / 12))
    cx, cy = rect.centerx, rect.centery
    pygame.draw.rect(surface, color, (cx - ps*2, cy - ps*2, ps, ps*4))
    pygame.draw.rect(surface, color, (cx - ps, cy - ps, ps, ps*2))
    pygame.draw.rect(surface, color, (cx, cy, ps, ps))

def draw_event_icon(surface, event_type, rect, color, map_timeline_anim_timer, is_current=False):
    """Dispatcher to draw the correct icon based on event type."""
    icon_funcs = {
        BUFF: draw_buff_icon, DEBUFF: draw_debuff_icon, SPLIT: draw_split_icon,
        BOSS: draw_boss_icon, EMPTY: draw_empty_icon, STORE: draw_store_icon,
    }
    draw_func = icon_funcs.get(event_type)
    if draw_func:
        if is_current:
            pulse = (math.sin(map_timeline_anim_timer * 5) + 1) / 2
            scale = 1.0 + pulse * 0.1
            anim_rect = pygame.Rect(0, 0, rect.width * scale, rect.height * scale)
            anim_rect.center = rect.center
            draw_func(surface, anim_rect, color)
        else:
            draw_func(surface, rect, color)

def draw_map_timeline(surface, alpha, dt, current_map_index, game_map, map_scroll_offset, map_timeline_anim_timer):
    """Draws the scrolling map timeline at the top of the screen."""
    theme = options.THEME_DATA[options.game_settings['active_theme']]
    ui_colors = theme['ui']
    map_icon_rects = {}

    reel_y, reel_height = 0, 44
    icon_size, icon_spacing = 40, 12
    frame_step = icon_size + icon_spacing
    marker_x = config.VIRTUAL_WIDTH / 2
    
    reel_rect = pygame.Rect(0, reel_y, config.VIRTUAL_WIDTH, reel_height)
    pygame.draw.rect(surface, (25, 20, 30, 220), reel_rect)
    pygame.draw.line(surface, (15, 10, 20), (0, reel_rect.bottom), (config.VIRTUAL_WIDTH, reel_rect.bottom), 2)

    hole_color = (15, 10, 20, 200)
    sprocket_hole_size = 12
    sprocket_hole_margin = 12
    num_holes = int(config.VIRTUAL_WIDTH / frame_step) + 2
    start_offset = (frame_step / 2) - (map_scroll_offset % frame_step)
    
    for i in range(num_holes):
        hole_x = start_offset + (i * frame_step) - frame_step
        pygame.draw.rect(surface, hole_color, (hole_x, reel_y + sprocket_hole_margin, sprocket_hole_size, sprocket_hole_size))
        pygame.draw.rect(surface, hole_color, (hole_x, reel_rect.bottom - sprocket_hole_margin - sprocket_hole_size, sprocket_hole_size, sprocket_hole_size))

    icons_to_draw_on_side = int((config.VIRTUAL_WIDTH / 2) / frame_step) + 2
    for i in range(-icons_to_draw_on_side - 1, icons_to_draw_on_side + 2):
        icon_center_x = marker_x + (i * frame_step) - map_scroll_offset
        frame_line_x = icon_center_x - frame_step / 2
        pygame.draw.line(surface, (50, 40, 60, 150), (frame_line_x, reel_y), (frame_line_x, reel_rect.bottom), 1)

        icon_rect = pygame.Rect(0, 0, icon_size, icon_size)
        icon_rect.center = (icon_center_x, reel_rect.centery)

        if current_map_index == -1 and i == 0:
            draw_start_icon(surface, icon_rect, ui_colors['text'])
            continue

        map_index = current_map_index + i
        if not (0 <= map_index < len(game_map)):
            continue

        event = game_map[map_index]
        map_icon_rects[map_index] = icon_rect.copy()

        color_map = {
            SPLIT: ui_colors.get('blue', (100, 255, 255)), BUFF: ui_colors['green'], DEBUFF: ui_colors['red'],
            BOSS: ui_colors['purple'], EMPTY: (80, 80, 90), STORE: ui_colors['gold']
        }
        color = color_map.get(event['type'], (80, 80, 90))

        draw_event_icon(surface, event['type'], icon_rect, color, map_timeline_anim_timer, is_current=(i == 0))

        if map_index < current_map_index:
            darken_surf = pygame.Surface(icon_rect.size, pygame.SRCALPHA)
            darken_surf.fill((15, 10, 20, 180))
            surface.blit(darken_surf, icon_rect.topleft)

    gate_rect = pygame.Rect(0, 0, icon_size + 6, reel_height)
    gate_rect.center = (marker_x, reel_rect.centery)
    pygame.draw.rect(surface, ui_colors['gold'], gate_rect, 2)
    
    return map_icon_rects