import pygame
import random
import map_generator as mg
import ui
import animations
import config
import options
import json
import background
import math
import os
import functools
import sys
from localization import t as _t
from sound_manager import sound_manager
import buffs as bf
import debuff as db 
import bosses as boss_manager 
import tutorial
from stats import player_stats 
from card import Card, find_top_level_parent, lerp_color, draw_text_with_shadow
from asset_manager import assets
import mobile_api
current_play_style = 'Royal'


screenshot_mode_active = False
SAVE_FILE = 'savegame.json'
SILHOUETTE_FILE = 'silhouette.json'

_render_buffer = None



def format_large_number(num):
    """Formats a number, using scientific notation if it's very large."""

    if abs(num) < 10_000_000_000_000: return f"{num:,}"
    else: return f"{num:.2e}"
def save_main_menu_silhouette(points):
    """Saves the castle silhouette for the main menu."""
    try:
        with open(SILHOUETTE_FILE, 'w') as f:
            json.dump(points, f)
    except IOError:
        print("Error: Could not save main menu silhouette.")

def load_main_menu_silhouette():
    """Loads the castle silhouette for the main menu."""
    if not os.path.exists(SILHOUETTE_FILE):
        return None
    try:
        with open(SILHOUETTE_FILE, 'r') as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return None


held_buff_choice_info = {'id': None, 'start_time': 0, 'button_index': None}
buff_choice_shatter_particles = []
pygame.mixer.pre_init(44100, -16, 2, 1024)
CARD_SPACING = 20
CARD_STACK_OFFSET = 4
CARD_SELECT_LIFT = -20
FORTIORI_THRESHOLD = 10**120
FORTIORI_WORD = "FORTIORI"
fortiori_prefix = ""
fortiori_index = 0
scroll_chain_count = 0
last_scroll_time = 0

win_music_triggered = False 

def is_prime(n):
    """Check if a number is prime."""
    if n < 2: return False
    if n == 2: return True
    if n % 2 == 0: return False
    for i in range(3, int(n**0.5) + 1, 2):
        if n % i == 0:
            return False
    return True


def draw_panel(surface, rect, title="", title_font=None, title_color=None):

    theme = options.THEME_DATA[options.game_settings['active_theme']]
    ui_colors = theme['ui']

    panel_surf = pygame.Surface(rect.size, pygame.SRCALPHA)


    top_color = ui_colors['base_top']       # USE THEME COLOR
    bottom_color = ui_colors['base_bottom'] # USE THEME COLOR
    for y in range(rect.height):
        progress = y / rect.height
        color = lerp_color(top_color, bottom_color, progress)
        pygame.draw.line(panel_surf, color, (0, y), (rect.width, y))

    r = panel_surf.get_rect()
    border_points_light = [(r.left, r.bottom-1), (r.left, r.top), (r.right-1, r.top)]
    border_points_dark = [(r.right-1, r.top+1), (r.right-1, r.bottom-1), (r.left, r.bottom-1)]

    pygame.draw.lines(panel_surf, ui_colors['border_light'], False, border_points_light, 2) # USE THEME COLOR
    pygame.draw.lines(panel_surf, ui_colors['border_dark'], False, border_points_dark, 2)   # USE THEME COLOR

    surface.blit(panel_surf, rect.topleft)

    # --- Step 3: Draw Title with Drop Shadow ---
    if title and title_font:
        title_color = title_color or ui_colors['gold'] # USE THEME COLOR
        # Draw shadow first
        title_surf_shadow = title_font.render(title, True, ui_colors['text_shadow']) # USE THEME COLOR
        shadow_rect = title_surf_shadow.get_rect(center=(rect.centerx + 2, rect.y + 40 + 2))
        surface.blit(title_surf_shadow, shadow_rect)
        # Draw main text
        title_surf = title_font.render(title, True, title_color)
        title_rect = title_surf.get_rect(center=(rect.centerx, rect.y + 40))
        surface.blit(title_surf, title_rect)


DARK_BG = (30, 30, 35); WHITE = (255, 255, 255); LIGHT_GRAY = (200, 200, 200); GRAY = (100, 100, 100)
DARK_GRAY = (60, 60, 65); RED = (255, 100, 100); GREEN = (100, 150, 100); BLUE = (100, 150, 255)
GOLD = (255, 215, 0); PURPLE = (138, 43, 226); BLOCKED_COLOR = (20, 20, 20)
MAP_EMPTY_COLOR = (80, 80, 80); MAP_SPLIT_COLOR = (100, 255, 255); MAP_BUFF_COLOR = (255, 215, 0)
MAP_COMPLETED_COLOR = (40, 40, 45)
MAP_DEBUFF_COLOR = (255, 80, 80); MAP_BOSS_COLOR = (200, 50, 220)

map_scroll_offset = 0.0
target_map_scroll_offset = 0.0
map_timeline_anim_timer = 0.0

# --- Gameplay State ---
score = 0; last_product = 0; cards = []; game_over = False; you_won = False

coins = 0
boss_skip_token = 0 # <-- ADD THIS
waiting_for_life_target = False 
endless_mode = False; turn_count = 0; animation_active = False; achieved_milestones = []
active_challenge_id = None  # Track the current challenge being played
dating_mode_active = False; dating_score_threshold = 0
split = 0; holding_card = None; hovered_card = None; hold_start_time = 0; game_map = []
current_map_index = -1; max_cards = 5
active_buffs = {}; buff_inventory = []
show_buff_selection = False; buff_choices = []; buff_choice_buttons = []
show_buff_inventory = False
held_buff_info = {'id': None, 'start_time': 0, 'button_rect': None} # MODIFIED: For buff hold-to-use
active_debuffs = {} 
# --- ADD THESE ---
buff_inventory_top_card_index = 0
buff_inventory_scroll_anim = {'timer': 0.0, 'direction': 0, 'duration': 0.25}
show_debuff_popup = False; current_debuff_info = None
is_inspect_mode = False
current_boss = None; defeated_bosses = []; permanent_buffs = set(); permanent_debuffs = set()
boss_name_rect = None; hovered_boss_name = False
score_before_boss = 0
# --- MODIFIED: New states for boss fights ---
score_before_boss = 0
last_product_before_boss = 0
show_boss_outcome_popup = False
boss_outcome_info = {}
# --- Run Statistics ---
cards_gained = 0; cards_lost = 0
buffs_used_this_run = set()
max_cards_this_run = 0
# --- Screen Shake & Vignette ---
screen_shake = None; is_chill_mode = False
game_speed_multiplier = 1.0 
# --- Tooltip State ---
split_text_rect = None; hovered_split_text = False; card_hover_start_time = 0; show_card_tooltip = False
score_text_rect = None; last_product_text_rect = None; hovered_score_text = False; hovered_last_product_text = False
hovered_info_panel_text = None
# --- UI & Animation State ---
show_shop = False; shop_buttons = {}; shop_buff_choice = None
shop_buff_sold = False
shop_flash_effect = {'key': None, 'timer': 0, 'color': (255, 255, 255)}
ingame_menu_open = False; show_help_popup = False; temp_video_settings = {};  help_active_tab = 'basic' # MODIFIED: Combined settings and help state
scoring_animation = None; score_update_animation = None; score_pixel_anim = None
last_prod_pixel_anim = None; score_travel_animation = None; score_blink_timer = 0
score_transition_animation = None 
pending_product = 0; pending_score = 0; scoring_phase_state = 'idle'
intro_animation = None; boss_intro_animation = None; silhouette_generation_animation = None # ADDED: Silhouette animation state
buff_selection_anim = None
debuff_popup_anim = None
shop_anim = None
buff_choice_surfaces = []
card_info_popup = None; card_info_scroll_offset = 0; sky_background = None; fire_system = None; game_over_sound_triggered = False
card_info_scrollbar_dragging = False 
card_info_scrollbar_track_rect = None
card_info_scrollbar_handle_rect = None
map_icon_rects = {}; hovered_map_event_info = None; map_completion_anims = {}
mungo_bg_image = None; modifier_animations = [];pending_scored_card_count = 0;modifier_animations = []; hide_map_ui = False
# MODIFIED: New state variables for UI changes
show_effects_history = False; effects_history_scroll_offset = 0
show_modifier_list = False; modifier_list_scroll_offset = 0 # <-- ADD THIS LINE
effects_history = [] # MODIFIED: This will now store the history for the current run.

boss_hp_pixel_anim = None; pending_boss_hp = 0; outcome_popup_anim = None
# --- TUTORIAL STATE ---
tutorial_manager = None
is_turn_processing = False
# --- UI Elements ---
multiply_btn = None; ok_button = None; buffs_btn = None; ingame_menu_toggle_button = None
ingame_menu_buttons = {}; ingame_settings_ui_elements = {}; help_popup_tabs = {} # MODIFIED: Combined settings & help UI
win_screen_buttons = {}; buff_inventory_back_button = None; debuff_popup_ok_button = None
# MODIFIED: New UI element variables
effects_history_btn = None; effects_history_back_button = None
modifier_list_btn = None; modifier_list_back_button = None # <-- ADD THIS LINE
boss_outcome_ok_button = None
game_over_menu_button = None
watch_ad_button = None
inspect_button = None
help_popup_back_button = None

# --- ADDED: For video mode switching ---
request_video_mode_change = None # Stores a dictionary like {'resolution': (w, h), 'fullscreen': False}
video_settings_before_boss = None # Used by DLSS boss to revert settings
# --- END ADDITION ---

game_over_message = None # For DLSS
dlss_mode = False # For DLSS
show_jumper_debuff_choice = False # For Jumper
jumper_debuff_choices = [] # For Jumper
jumper_choice_buttons = [] # For Jumper
temporary_boss_debuffs = [] # For Jumper
is_zoomed = False # For Jumper
zoom_target = (0, 0) # For Jumper
timekeeper_timer = 0 # For Timekeeper
touch_start_y = None # For Swipe detection

class TutorialManager:
    """Manages the state and drawing of the interactive tutorial."""
    def __init__(self, completed_steps=None):
        if completed_steps is None:
            completed_steps = set()
        
     
        self.steps = [
            {'id': 'welcome', 'text': _t("tutorial.welcome", default="Welcome to Fortiori :D Tap to continue."), 'target': None, 'trigger': 'click'},
            {'id': 'multiply', 'text': _t("tutorial.multiply", default="Tap on Multiply and see what happens ,':)"), 'target': 'multiply_button', 'trigger': 'action'},
            {'id': 'waiting_for_score', 'text': _t("tutorial.waiting_for_score", default='tch tch tch :o'), 'target': None, 'trigger': 'click'}, 
            {'id': 'score', 'text': _t("tutorial.score", default="The result becomes your new Score! Your next product must be GREATER than this to continue :O"), 'target': 'score_ui', 'trigger': 'click'},
            {'id': 'tap_card', 'text': _t("tutorial.tap_card", default="Now, tap a card to increase its value :) or tap and hold to learn something about it."), 'target': 'card', 'trigger': 'action'},
            {'id': 'waiting_for_event', 'text': '', 'target': None, 'trigger': None},  
            {'id': 'split_gained', 'text': _t("tutorial.split_gained", default="You've gained a 'Split'! Tap Inspect (?) and tap a card to split it. (Or whatever works!)"), 'target': 'card', 'trigger': 'action'},
            {'id': 'stack_created', 'text': _t("tutorial.stack_created", default="Cards can stack! Swipe up or down over a stack to cycle through them."), 'target': 'card_stack', 'trigger': 'action'},
            {'id': 'buff_gained', 'text': _t("tutorial.buff_gained", default="You've stored a buff! Tap the button to open your inventory."), 'target': 'buffs_button', 'trigger': 'action'},
            {'id': 'use_buff', 'text': _t("tutorial.use_buff", default="This is your buff inventory. To use a buff, tap and hold on it :)"), 'target': 'first_buff_in_inventory', 'trigger': 'click'},
            {'id': 'pre_boss_warning', 'text': _t("tutorial.pre_boss_warning", default="heads up! next turn is a boss >:D"), 'target': None, 'trigger': 'click'},
            {'id': 'boss_hover_tip', 'text': _t("tutorial.boss_hover_tip", default="Tap the Inspect (?) button then tap the boss's name to learn their gimmick. Reduce their HP to zero!"), 'target': None, 'trigger': 'click'},
            {'id': 'post_boss_info', 'text': _t("tutorial.post_boss_info", default="now you have learned all the basics of fortiori! defeat the 5th boss to enter endless mode :D"), 'target': None, 'trigger': 'click'},
            {'id': 'finished', 'text': _t("tutorial.finished", default='this is fortori! I dont have any deep lore shit to say, just have fun and lmk if you need anything more added into it :)'), 'target': None, 'trigger': 'click'}
        ]
        
        self.current_step_index = 0
        self.is_active = False
        self.arrow = None
        self.completed_triggers = set(completed_steps)
        self.fade_alpha = 0
        self.fade_duration = 1000
        self.fade_timer = 0
        self.start_delay = 500
        self.start_time = 0

    def start(self):
      
        if self.is_active: return

        first_uncompleted_index = -1
        for i, step in enumerate(self.steps):
            if step['id'] not in self.completed_triggers:
                first_uncompleted_index = i
                break
        

        if first_uncompleted_index == -1:
            return

        self.current_step_index = first_uncompleted_index
        
        self.is_active = True
        self.start_time = pygame.time.get_ticks()
        self._update_target()

    def _set_step(self, step_id):
        for i, step in enumerate(self.steps):
            if step['id'] == step_id:
                self.current_step_index = i
                self._update_target()
                return

    def _update_target(self):
        if not self.is_active: return
        step = self.steps[self.current_step_index]
        target_id = step.get('target')
        target_rect = None

        if target_id == 'card' and cards: target_rect = cards[0].get_screen_rect()
        elif target_id == 'multiply_button' and multiply_btn: target_rect = multiply_btn.rect
        elif target_id == 'score_ui' and score_text_rect: target_rect = score_text_rect
        elif target_id == 'card_stack' and any(c.stacked_cards for c in cards):
            for card in cards:
                if card.stacked_cards:
                    # --- FIX: Calculate rect for the whole stack ---
                    base_rect = card.get_screen_rect()
                    stack_height = len(card.stacked_cards) * CARD_STACK_OFFSET
                    full_stack_rect = base_rect.copy()
                    full_stack_rect.height += stack_height
                    target_rect = full_stack_rect
                    # --- END FIX ---
                    break
        elif target_id == 'buffs_button' and buffs_btn: target_rect = buffs_btn.rect
        elif target_id == 'first_buff_in_inventory' and show_buff_inventory and buff_inventory:

            card_w, card_h = 300, 420 
            target_rect = pygame.Rect(0, 0, card_w, card_h)
            target_rect.center = (config.VIRTUAL_WIDTH / 2, config.VIRTUAL_HEIGHT / 2)
        elif target_id == 'map_timeline' and not hide_map_ui:
            target_rect = pygame.Rect(0, 20, config.VIRTUAL_WIDTH, 40)
        elif target_id == 'boss_name' and boss_name_rect:
            target_rect = boss_name_rect

        self.arrow = tutorial.BouncingArrow(target_rect) if target_rect else None

    # --- METHOD MODIFIED ---
    def advance_step(self):
        """Saves progress for the current step, checks if 'finished' should be next,
           or otherwise proceeds to waiting/trigger check."""
        if not self.is_active:
            return

        step_id = self.steps[self.current_step_index]['id']

        if step_id not in self.completed_triggers:
            self.completed_triggers.add(step_id)
            player_stats.add_completed_tutorial_step(step_id)

        all_steps_except_last = {s['id'] for s in self.steps[:-1]}

        
        if all_steps_except_last.issubset(self.completed_triggers) and \
           'finished' not in self.completed_triggers:
           
            self._set_step('finished')
            print("Tutorial: All prerequisites met, transitioning to 'finished' step.") # Optional debug print
            return 
        if step_id == 'multiply':
            self._set_step('waiting_for_score')
            return

        self._set_step('waiting_for_event')
        self.check_triggers()
    
    def check_triggers(self):
        """Checks for the highest-priority tutorial to display based on the game state."""
        if not self.is_active or 'finished' in self.completed_triggers:
            return

       
        if 'use_buff' not in self.completed_triggers and 'buff_gained' in self.completed_triggers and show_buff_inventory:
            self._set_step('use_buff')
            return

        # 2. Check if the player has defeated a boss and the outcome screen is gone.
        if ('post_boss_info' not in self.completed_triggers and 
            defeated_bosses and not show_boss_outcome_popup and 
            'boss_hover_tip' in self.completed_triggers):
            self._set_step('post_boss_info')
            return

        # 3. Existing priority checks for pre-boss and boss hover warnings.
        turns_until_boss = get_turns_until_next_boss()
        if 'pre_boss_warning' not in self.completed_triggers and turns_until_boss == 0:
            self._set_step('pre_boss_warning')
            return

        if 'boss_hover_tip' not in self.completed_triggers and current_boss and not (boss_intro_animation and boss_intro_animation.is_active):
            self._set_step('boss_hover_tip')
            return
        
        # 4. Existing checks for other gameplay mechanics.
        if 'split_gained' not in self.completed_triggers and split > 0:
            self._set_step('split_gained')
            return 
    
        if ('stack_created' not in self.completed_triggers and 
            any(c.stacked_cards for c in cards) and 
            current_map_index > -1 and game_map[current_map_index].get('type') == mg.EMPTY):
            self._set_step('stack_created')
            return
        
        if 'buff_gained' not in self.completed_triggers and len(buff_inventory) > 0:
            self._set_step('buff_gained')
            return

   
        for step in self.steps:
            if step['id'] not in self.completed_triggers:
                if step['trigger'] is not None:
                    self._set_step(step['id'])
                return
   
    def update(self, dt):
        if not self.is_active: return
        if pygame.time.get_ticks() - self.start_time < self.start_delay: return
        if self.fade_alpha < 255:
            self.fade_timer += dt
            self.fade_alpha = min(255, int(255 * (self.fade_timer / self.fade_duration)))
        self._update_target()
        if self.arrow: self.arrow.update()

    def draw(self, surface):
        current_step_id = self.steps[self.current_step_index]['id']
        
        is_any_menu_open = (
            show_buff_selection or show_buff_inventory or show_debuff_popup or
            ingame_menu_open or show_help_popup or
            show_effects_history or show_boss_outcome_popup or card_info_popup
        )
        
        if is_any_menu_open and not (show_buff_inventory and current_step_id == 'use_buff'):
            return

        if not self.is_active or self.fade_alpha == 0 or current_step_id in ['waiting_for_event']:
            return

        overlay_surface = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        step = self.steps[self.current_step_index]

        target_rect = None
        target_id = step.get('target')
        if target_id == 'card' and cards: target_rect = cards[0].get_screen_rect()
        elif target_id == 'multiply_button' and multiply_btn: target_rect = multiply_btn.rect
        elif target_id == 'score_ui' and score_text_rect: target_rect = score_text_rect
        elif target_id == 'buffs_button' and buffs_btn: target_rect = buffs_btn.rect
        # ADDED: This is a new target for the 'use_buff' step
        elif target_id == 'first_buff_in_inventory' and show_buff_inventory and buff_inventory:
          target_rect = pygame.Rect(0, 0, 300, 420) # Card dimensions from the new inventory
          target_rect.center = (config.VIRTUAL_WIDTH / 2, config.VIRTUAL_HEIGHT / 2)
        elif target_id == 'card_stack' and any(c.stacked_cards for c in cards):
            for card in cards:
                if card.stacked_cards:
                    base_rect = card.get_screen_rect()
                    stack_height = len(card.stacked_cards) * CARD_STACK_OFFSET
                    full_stack_rect = base_rect.copy()
                    full_stack_rect.height += stack_height
                    target_rect = full_stack_rect
                    break
        elif target_id == 'boss_name' and boss_name_rect:
            target_rect = boss_name_rect

        if target_rect:
            tutorial.draw_highlight_rect(overlay_surface, target_rect)
            if self.arrow: self.arrow.draw(overlay_surface)

        fallback_rect = surface.get_rect()
        fallback_rect.centery = config.VIRTUAL_HEIGHT // 3
        tutorial.draw_tutorial_textbox(overlay_surface, step['text'], assets.fonts['font'], assets.fonts['small'], target_rect or fallback_rect, assets.tutorial_icons)
        overlay_surface.set_alpha(self.fade_alpha)
        surface.blit(overlay_surface, (0, 0))

    def handle_event(self, event, mouse_pos):
        if not self.is_active or self.fade_alpha < 255: return False
        
        current_step = self.steps[self.current_step_index]
        trigger_type = current_step['trigger']

        if trigger_type == 'click' and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.advance_step()
            return True

        if event.type == pygame.MOUSEWHEEL and current_step['id'] == 'stack_created':
            if hovered_card and find_top_level_parent(hovered_card) and find_top_level_parent(hovered_card).stacked_cards:
                self.advance_step()
                return True

        if current_step['id'] == 'buff_gained' and event.type == pygame.KEYDOWN and event.key == pygame.K_TAB:
            self.advance_step()
            
        return False

class Slider:
    def __init__(self, x, y, w, h, min_val, max_val, current_val, font):
        self.rect = pygame.Rect(x, y, w, h)
        self.min_val, self.max_val, self.current_val = min_val, max_val, current_val
        self.font = font
        self.knob_radius = h // 2 + 4
        self.is_dragging = False
        # Knob's absolute X position is now calculated in the draw method
        self.knob_x = self.rect.x 

    def draw(self, surface):
        # --- FIX: Recalculate knob position every frame before drawing ---
        val_range = self.max_val - self.min_val
        ratio = (self.current_val - self.min_val) / val_range if val_range != 0 else 0
        self.knob_x = self.rect.x + ratio * self.rect.width
        
        theme = options.THEME_DATA.get(options.game_settings['active_theme'], options.THEME_DATA['Royal'])
        ui_colors = theme['ui']
        
        pygame.draw.rect(surface, ui_colors['base_bottom'], self.rect, border_radius=5)
        
        filled_width = self.knob_x - self.rect.x
        if filled_width > 0:
            pygame.draw.rect(surface, ui_colors['purple'], (self.rect.x, self.rect.y, filled_width, self.rect.height), border_radius=5)
        
        pygame.draw.rect(surface, ui_colors['border_dark'], self.rect, 2, border_radius=5)

        knob_pos = (int(self.knob_x), self.rect.centery)
        pygame.draw.circle(surface, ui_colors['text'], knob_pos, self.knob_radius)
        pygame.draw.circle(surface, ui_colors['border_dark'], knob_pos, self.knob_radius, 2)
        
        value_text = str(int(self.current_val))
        text_w, text_h = self.font.size(value_text)
        box_w = max(50, text_w + 20); box_h = text_h + 15
        value_box_rect = pygame.Rect(self.rect.right + 15, self.rect.centery - box_h / 2, box_w, box_h)
        
        draw_panel(surface, value_box_rect)
        # --- FIXED ---
        draw_text_with_shadow(surface, value_text, self.font, ui_colors['text'], value_box_rect.center, ui_colors['text_shadow'], align="center")

    def handle_event(self, event, mouse_pos):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            # Widen the click area for the knob for easier grabbing
            knob_click_rect = pygame.Rect(self.knob_x - self.knob_radius, self.rect.y, self.knob_radius * 2, self.rect.height)
            if knob_click_rect.collidepoint(mouse_pos) or self.rect.collidepoint(mouse_pos):
                self.is_dragging = True
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.is_dragging = False
        if self.is_dragging and event.type == pygame.MOUSEMOTION:
            self.knob_x = max(self.rect.x, min(mouse_pos[0], self.rect.right))
            ratio = (self.knob_x - self.rect.x) / self.rect.width
            self.current_val = self.min_val + ratio * (self.max_val - self.min_val)
            return self.current_val
        return None

def init_ui():
    # MODIFIED: Updated global statement for new UI elements
    global multiply_btn, buffs_btn, ok_button, ingame_menu_toggle_button, ingame_menu_buttons, help_popup_tabs, win_screen_buttons, buff_inventory_back_button, debuff_popup_ok_button, effects_history_btn, effects_history_back_button, boss_outcome_ok_button, game_over_menu_button, help_popup_back_button, coins_panel, splits_panel, turn_panel
    global copy_stats_btn, screenshot_mode_btn, dating_continue_btn, watch_ad_button, inspect_button
    dating_continue_btn = Button(0, 0, 200, 60, _t('ui.continue'), font=assets.fonts['font'])
    screenshot_mode_btn = Button(0, 0, 180, 50, _t('ui.hide_ui'), font=assets.fonts['small'])
    watch_ad_button = Button(config.VIRTUAL_WIDTH / 2 - 150, config.VIRTUAL_HEIGHT / 2 + 100, 300, 60, "Watch Ad to Continue", font=assets.fonts['font'])
    inspect_button = Button(config.VIRTUAL_WIDTH - 80, config.VIRTUAL_HEIGHT - 80, 60, 60, "?", font=assets.fonts['font'])
    # --- Create all buttons with placeholder positions ---
    ingame_menu_toggle_button = Button(0, config.VIRTUAL_HEIGHT - 50, 120, 50, _t('ui.menu'), font=assets.fonts['small'])
    buffs_btn = Button(0, config.VIRTUAL_HEIGHT - 50, 120, 50, _t('ui.buffs_label', count=0), font=assets.fonts['small'])
    effects_history_btn = Button(0, config.VIRTUAL_HEIGHT - 50, 180, 50, _t('ui.run_history'), font=assets.fonts['small'])
    
    # --- Reworked button positioning ---
    spacing = 0 # Kept from previous change
    
    # Position the chain of buttons at the bottom-left
    ingame_menu_toggle_button.rect.left = 0 # <-- MODIFIED: Changed 20 to 0
    buffs_btn.rect.left = ingame_menu_toggle_button.rect.right + spacing
    effects_history_btn.rect.left = buffs_btn.rect.right + spacing

    # Other buttons (unchanged)
    multiply_btn = Button(config.VIRTUAL_WIDTH // 2 - 75, config.VIRTUAL_HEIGHT - 80, 150, 50, _t('ui.multiply'))
    ok_button = Button(config.VIRTUAL_WIDTH // 2 - 50, config.VIRTUAL_HEIGHT // 2 + 40, 100, 50, _t('ui.ok'))
    
    # In-game menu buttons
    ingame_menu_buttons = {
        'settings': Button(0, 0, 220, 50, _t('ui.settings'), assets.fonts['small']),
        'help': Button(0, 0, 220, 50, _t('ui.help'), assets.fonts['small']),
        'main_menu': Button(0, 0, 220, 50, _t('ui.main_menu'), assets.fonts['small']),
        'resume': Button(0, 0, 220, 50, _t('ui.resume'), assets.fonts['small'])
    }

    max_btn_width = 0
    for btn in ingame_menu_buttons.values():
        if btn.rect.width > max_btn_width:
            max_btn_width = btn.rect.width
    
    for btn in ingame_menu_buttons.values():
        center = btn.rect.center
        btn.rect.width = max_btn_width
        btn.rect.center = center

    help_popup_tabs = {
        'basic': Button(0, 0, 200, 50, _t('ui.basic_controls'), font=assets.fonts['small']),
        'advanced': Button(0, 0, 200, 50, _t('ui.advanced'), font=assets.fonts['small']),
        'win': Button(0, 0, 200, 50, _t('ui.how_to_win'), font=assets.fonts['small'])
    }

    # Screen-specific buttons
    win_screen_buttons = { 'main_menu': Button(config.VIRTUAL_WIDTH / 2 - 220, config.VIRTUAL_HEIGHT / 2 + 180, 200, 60, _t('ui.main_menu')), 'endless': Button(config.VIRTUAL_WIDTH / 2 + 20, config.VIRTUAL_HEIGHT / 2 + 180, 200, 60, _t('ui.endless_mode')) }
    buff_inventory_back_button = Button(config.VIRTUAL_WIDTH / 2 - 100, config.VIRTUAL_HEIGHT - 70, 200, 50, _t("ui.back", default="Back"), font=assets.fonts['font'])
    debuff_popup_ok_button = Button(config.VIRTUAL_WIDTH / 2 - 100, config.VIRTUAL_HEIGHT / 2 + 100, 200, 50, _t("ui.ok", default="OK"), font=assets.fonts['font'])
    effects_history_back_button = Button(config.VIRTUAL_WIDTH / 2 - 100, config.VIRTUAL_HEIGHT - 70, 200, 50, _t("ui.back", default="Back"), font=assets.fonts['font'])
    boss_outcome_ok_button = Button(config.VIRTUAL_WIDTH / 2 - 100, config.VIRTUAL_HEIGHT / 2 + 100, 200, 50, _t("ui.ok", default="OK"), font=assets.fonts['font'])
    game_over_menu_button = Button(config.VIRTUAL_WIDTH / 2 - 150, config.VIRTUAL_HEIGHT / 2 + 200, 300, 60, ":(", font=assets.fonts['font'])
    help_popup_back_button = Button(config.VIRTUAL_WIDTH / 2 - 100, config.VIRTUAL_HEIGHT - 120, 200, 50, _t("ui.back", default="Back"), font=assets.fonts['font'])
    
    icon_size = (40, 40)
    coins_panel = InfoPanel(0, 0, 180, 50, generate_coins_icon(icon_size), _t("ui.coins_tooltip", default="Your current amount of Coins."))
    splits_panel = InfoPanel(0, 0, 180, 50, generate_splits_icon(icon_size), _t("ui.splits_tooltip", default="Splits let you duplicate a card by holding it."))
    turn_panel = InfoPanel(0, 0, 180, 50, generate_turn_icon(icon_size), _t("ui.turn_tooltip", default="The current turn number."))

    
def _handle_buy_buff(buff_index):
    """Adds the selected buff to the player's inventory."""
    global coins, buff_inventory, shop_buff_choices, shop_buttons
    
    item_cost = 5
    if coins >= item_cost:
        coins -= item_cost
        chosen_buff_id = shop_buff_choices[buff_index]
        buff_inventory.append(chosen_buff_id)
        sound_manager.play_sfx('buff_select')
        
        # Disable the button for the purchased buff
        button_key = f'buy_buff_{buff_index + 1}'
        shop_buttons[button_key].set_text(_t('ui.sold'))
        # In a real implementation, you'd also disable it in handle_events
    else:
        sound_manager.play_sfx('error')

def _handle_reroll_buffs():
    """Rerolls the available buffs in the shop for a small fee."""
    global coins, shop_buff_choices, shop_buttons
    
    item_cost = 1
    if coins >= item_cost:
        coins -= item_cost
        shop_buff_choices = random.sample(list(bf.BUFF_DATA.keys()), 3)
        # Update the text on the buff buttons to reflect the new choices
        shop_buttons['buy_buff_1'].set_text(f"{bf.BUFF_DATA[shop_buff_choices[0]]['name']} (5c)")
        shop_buttons['buy_buff_2'].set_text(f"{bf.BUFF_DATA[shop_buff_choices[1]]['name']} (5c)")
        shop_buttons['buy_buff_3'].set_text(f"{bf.BUFF_DATA[shop_buff_choices[2]]['name']} (5c)")
        sound_manager.play_sfx('ui_click')
    else:
        sound_manager.play_sfx('error')

def _handle_buy_one_life():
    """Gives one life to a random living card and keeps the shop open."""
    global coins
    
    item_cost = 3
    if coins >= item_cost:
        coins -= item_cost
        living_cards = [c for c in get_all_cards() if c.alive]
        if not living_cards:
            bf.show_modifier_animation(sys.modules[__name__], "No cards to give a life to!")
            coins += item_cost # Give the coins back if there's no target
            sound_manager.play_sfx('error')
            return

        target_card = random.choice(living_cards)
        target_card.lives += 1
        target_card._mark_dirty() # This forces the flower icon to update immediately
        bf.show_modifier_animation(sys.modules[__name__], "+1 Life!", target_card)
        sound_manager.play_sfx('ui_click')
    else:
        sound_manager.play_sfx('error')

def _handle_buy_ten_lives():
    """Distributes 10 lives randomly and ensures cards update visually in real-time."""
    global coins
    
    item_cost = 25
    if coins >= item_cost:
        coins -= item_cost
        living_cards = [c for c in get_all_cards() if c.alive]
        if not living_cards:
            bf.show_modifier_animation(sys.modules[__name__], "No cards to give lives to!")
            return

        for _ in range(10):
            target_card = random.choice(living_cards)
            target_card.lives += 1
            # Marking the card as 'dirty' forces a redraw, which shows the new life icon.
            target_card._mark_dirty() 
        bf.show_modifier_animation(sys.modules[__name__], "+10 Lives Distributed!")
        sound_manager.play_sfx('ui_click')
    else:
        sound_manager.play_sfx('error')

def _handle_buy_split():
    """Adds one split to the player's total."""
    global coins, split
    
    item_cost = 8
    if coins >= item_cost:
        coins -= item_cost
        split += 1
        sound_manager.play_sfx('ui_click')
    else:
        sound_manager.play_sfx('error')

def _handle_buy_card():
    """Adds a new random card to the player's hand."""
    global coins
    
    item_cost = 12
    if coins >= item_cost:
        coins -= item_cost
        new_card = add_new_card()
        reposition_cards()
        # Trigger pop-in animation for the new card
        if new_card.parent_card:
            start_pos = new_card.parent_card.get_screen_rect().center
        else:
            new_card.rect.topleft = (new_card.target_x, new_card.target_y)
            new_card.is_moving = False
            start_pos = new_card.rect.center
        new_card.pop_in_animation.start(start_pos)
    else:
        sound_manager.play_sfx('error')

def _handle_skip_boss():
    """Gives the player a token to automatically skip the next boss fight."""
    global coins, boss_skip_token
    
    item_cost = 50
    if coins >= item_cost:
        coins -= item_cost
        boss_skip_token += 1
        bf.show_modifier_animation(sys.modules[__name__], "Boss Skip Token Acquired!")
        sound_manager.play_sfx('ui_click')
    else:
        sound_manager.play_sfx('error')

          
def handle_card_scroll_animation(stack, intensity, scroll_direction):
    
    for i, card in enumerate(stack):
        is_top_card = (i == len(stack) - 1)
        anim_intensity = intensity if is_top_card else intensity * 0.5
        
        direction = 1 if scroll_direction > 0 else -1
        current_direction = direction if is_top_card else -direction
        card.trigger_scroll_animation(anim_intensity, current_direction)


def calculate_final_score_and_animate(product, scored_card_count, animate=True):
    game_module = sys.modules[__name__]
    is_the_diminisher_active_challenge = game_module.current_boss and game_module.current_boss['id'] == 'the_diminisher'
    is_the_white_active = game_module.current_boss and game_module.current_boss['id'] == 'the_white'
    if 'road_sign_win' in game_module.permanent_buffs:
      
        actual_product = 1
        cards_to_score = [c for c in get_all_cards() if c.alive and 'blackout' not in c.statuses and 'voided_turn' not in c.statuses]
        
        for c in cards_to_score:
            actual_product *= (c.value + c.get_risk_percentage())
        
        # Override the product passed from the animation
        product = actual_product
        
        if animate:
            bf.show_modifier_animation(game_module, "Pathfinder's Insight Applied!", color=options.THEME_DATA[options.game_settings['active_theme']]['ui']['gold'])
    score_to_add = product
    if is_the_diminisher_active_challenge:
        original_damage = score_to_add
        halved_damage = original_damage // 2
        if animate: 
            bf.show_modifier_animation(game_module, f"Damage: {format_large_number(original_damage)}", color=options.THEME_DATA[options.game_settings['active_theme']]['ui']['red'])
            bf.show_modifier_animation(game_module, f"Halved! -{format_large_number(original_damage - halved_damage)}", color=options.THEME_DATA[options.game_settings['active_theme']]['ui']['red'], delay=500) 
        score_to_add = halved_damage
    if 'diminisher_win' in game_module.permanent_buffs and product > 1:
        if animate:
            bf.show_modifier_animation(game_module, f"x{format_large_number(product)} (Diminisher's Boon)", color=options.THEME_DATA[options.game_settings['active_theme']]['ui']['green'])
        score_to_add *= 2

    # --- FIX: TROLL DEBUFF NOW STACKS CORRECTLY ---
    if 'troll' in game_module.active_debuffs:
        # Use the 'count' to apply the debuff multiple times if stacked
        reduction_percent = 0.15 * game_module.active_debuffs['troll']['count']
        reduction_amount = int(score_to_add * reduction_percent)
        if reduction_amount > 0 and animate:
            bf.show_modifier_animation(game_module, f"-{format_large_number(reduction_amount)} (Troll)", color=options.THEME_DATA[options.game_settings['active_theme']]['ui']['red'])
        score_to_add -= reduction_amount
    # --- END FIX ---

    if not is_the_white_active:
        # --- FIX: REMOVED INCORRECT WAR BONDS LOGIC ---
        # The 'the_six_win' permanent buff logic remains correct.
        if 'the_six_win' in game_module.permanent_buffs:
            bonus = int(game_module.score * 0.10)
            if bonus > 0 and animate:
                bf.show_modifier_animation(game_module, f"+{format_large_number(bonus)} (The Six's Tithe)", color=options.THEME_DATA[options.game_settings['active_theme']]['ui']['green'])
            score_to_add += bonus
            
    return int(score_to_add)

class Button:
    def __init__(self, x, y, w, h, text, font=None, style='royal'):
        self.rect = pygame.Rect(x, y, w, h)
        self.text = text
        self.font = font or assets.fonts['font']
        self.is_hovered = False
        self.base_padding = (40, 20)
        self.style = style
        
        # Smooth animation properties - improved speeds
        self.hover_intensity = 0.0
        self.press_intensity = 0.0
        self.is_pressed = False
        
        # Pixel art animation properties
        self.pixel_shimmer_frame = 0
        self.ornament_glow = 0
        self.time_accumulator = 0
        
        # Royal pixel art color palette (from your older version)
        self.colors = {
            # Base royal colors
            'royal_purple': (45, 35, 65),
            'royal_purple_light': (65, 55, 85),
            'royal_blue': (35, 45, 75),
            'royal_blue_light': (55, 65, 95),
            'gold': (200, 165, 85),
            'gold_bright': (240, 200, 110),
            'gold_dark': (160, 130, 65),
            
            # Border colors for pixel art depth
            'border_highlight': (220, 220, 240),
            'border_shadow': (15, 15, 25),
            'border_mid': (80, 80, 100),
            
            # Text colors
            'text_gold': (240, 215, 135),
            'text_shadow': (20, 15, 30),
            'disabled_text': (100, 90, 110),
            
            # Special effects
            'magic_sparkle': (255, 255, 200),
            'royal_glow': (120, 100, 160),
        }
        
        self.set_text(text)

    def set_text(self, new_text):
        """Updates the button's text and resizes its rect to fit, using scaled padding."""
        self.text = new_text
        if self.font and self.text:
            scale_name = options.game_settings.get('text_scale', 'Small')
            scale = options.TEXT_SCALES.get(scale_name, 1.0)
            padding = (int(self.base_padding[0] * scale), int(self.base_padding[1] * scale))
            text_w, text_h = self.font.size(self.text)
            center = self.rect.center
            self.rect.width = text_w + padding[0]
            self.rect.height = text_h + padding[1]
            self.rect.center = center

    def draw_pixel_ornaments(self, surface, rect, glow_intensity=0):
        """Draw pixel art ornamental corners"""
        ornament_color = self.colors['gold_bright'] if glow_intensity > 0.5 else self.colors['gold']
        
        # Corner ornament pattern (simplified pixel crown/jewel motifs)
        corner_size = 6
        
        # Top-left ornament
        ornament_points = [
            (rect.left + 2, rect.top + 2),
            (rect.left + 4, rect.top + 1),
            (rect.left + 6, rect.top + 2),
            (rect.left + 4, rect.top + 4),
        ]
        for point in ornament_points:
            pygame.draw.rect(surface, ornament_color, (*point, 2, 2))
        
        # Top-right ornament (mirrored)
        ornament_points = [
            (rect.right - 4, rect.top + 2),
            (rect.right - 6, rect.top + 1),
            (rect.right - 8, rect.top + 2),
            (rect.right - 6, rect.top + 4),
        ]
        for point in ornament_points:
            pygame.draw.rect(surface, ornament_color, (*point, 2, 2))

    def draw_pixel_gradient(self, surface, rect, top_color, bottom_color):
        """Draw a pixelated gradient effect"""
        # Create stepped gradient for pixel art look
        steps = rect.height // 4  # Chunky gradient steps
        
        for i in range(steps):
            y_start = rect.top + (i * rect.height) // steps
            y_end = rect.top + ((i + 1) * rect.height) // steps
            progress = i / (steps - 1) if steps > 1 else 0
            color = lerp_color(top_color, bottom_color, progress)
            
            gradient_rect = pygame.Rect(rect.left, y_start, rect.width, y_end - y_start)
            pygame.draw.rect(surface, color, gradient_rect)

    def draw_pixel_border(self, surface, rect, is_hovered=False, disabled=False):
        """Draw chunky pixel art style border"""
        if disabled:
            outer_color = self.colors['border_mid']
            inner_color = self.colors['border_shadow']
        else:
            outer_color = self.colors['border_highlight'] if is_hovered else self.colors['border_mid']
            inner_color = self.colors['border_shadow']
        
        # Outer border (chunky pixel style)
        border_width = 2
        
        # Draw chunky outer border
        pygame.draw.rect(surface, outer_color, rect, border_width)
        
        # Inner shadow border
        inner_rect = pygame.Rect(rect.left + border_width, rect.top + border_width,
                                rect.width - border_width * 2, rect.height - border_width * 2)
        pygame.draw.rect(surface, inner_color, inner_rect, 1)
        
        # Corner highlights for 3D effect
        if not disabled:
            highlight_color = self.colors['gold'] if is_hovered else self.colors['border_highlight']
            # Top edge highlight
            pygame.draw.line(surface, highlight_color,
                           (rect.left + 2, rect.top + 2), (rect.right - 3, rect.top + 2), 1)
            # Left edge highlight
            pygame.draw.line(surface, highlight_color,
                           (rect.left + 2, rect.top + 2), (rect.left + 2, rect.bottom - 3), 1)

    def draw_magic_sparkles(self, surface, rect, frame):
        """Draw animated pixel sparkles for royal magic effect"""
        sparkle_positions = [
            (rect.left + 8, rect.top + 6),
            (rect.right - 12, rect.top + 8),
            (rect.left + 6, rect.bottom - 10),
            (rect.right - 8, rect.bottom - 6),
        ]
        
        for i, pos in enumerate(sparkle_positions):
            # Animate sparkles with different phases
            phase = (frame + i * 20) % 60
            if phase < 15:  # Sparkle appears
                size = min(phase // 3, 2)
                sparkle_color = self.colors['magic_sparkle']
                pygame.draw.rect(surface, sparkle_color, (*pos, size * 2, size * 2))

    def draw(self, surface, dt, alpha_override=255, disabled=False, active_tab=False):
        # --- Smooth Animation Updates (MUCH faster speeds for responsiveness) ---
        target_hover = 1.0 if (self.is_hovered and not disabled) else 0.0
        
        # Faster hover animation - much more responsive
        hover_speed = 0.25 if target_hover > self.hover_intensity else 0.20  # Faster on hover in, slightly slower on hover out
        self.hover_intensity += (target_hover - self.hover_intensity) * hover_speed
        
        # Clamp to prevent overshooting
        self.hover_intensity = max(0.0, min(1.0, self.hover_intensity))
        
        # Press animation - keep this fast
        target_press = 1.0 if self.is_pressed else 0.0
        self.press_intensity += (target_press - self.press_intensity) * 0.3
        self.press_intensity = max(0.0, min(1.0, self.press_intensity))
        
        # Update pixel art animations
        self.time_accumulator += dt
        self.pixel_shimmer_frame = int(self.time_accumulator * 30) % 60  # 30 FPS animation
        
        # Update ornament glow - faster response
        if self.hover_intensity > 0:
            self.ornament_glow = min(1.0, self.ornament_glow + dt * 8)  # Faster glow in
        else:
            self.ornament_glow = max(0.0, self.ornament_glow - dt * 6)  # Slightly slower glow out
        
        # --- Royal Positioning Effects ---
        # Gentle float when hovered + press effect
        float_offset = math.sin(pygame.time.get_ticks() * 0.004) * 1.2 * self.hover_intensity
        press_offset = self.press_intensity * 2
        y_offset = int(float_offset + press_offset)  # Pixel-perfect positioning
        
        draw_rect = pygame.Rect(self.rect.x, self.rect.y + y_offset, self.rect.width, self.rect.height)
        
        # --- Get theme colors but prefer royal palette for royal theme ---
        theme = options.THEME_DATA.get(options.game_settings['active_theme'], options.THEME_DATA['Royal'])
        ui_colors = theme['ui']
        
        # Use royal pixel art colors for Royal theme, theme colors for others
        use_royal_colors = options.game_settings['active_theme'] == 'Royal'
        
        # --- Choose colors based on state ---
        if disabled:
            if use_royal_colors:
                top_color = self.colors['border_mid']
                bottom_color = self.colors['border_shadow']
            else:
                top_color = tuple(c // 2 for c in ui_colors['base_bottom'])
                bottom_color = tuple(c // 3 for c in ui_colors['base_bottom'])
        elif active_tab:
            if use_royal_colors:
                top_color = self.colors['royal_blue_light']
                bottom_color = self.colors['royal_blue']
            else:
                top_color = ui_colors['purple']
                bottom_color = lerp_color(ui_colors['purple'], ui_colors['base_bottom'], 0.3)
        else:
            if use_royal_colors:
                if self.hover_intensity > 0:
                    base_top = self.colors['royal_purple_light']
                    base_bottom = self.colors['royal_purple']
                    hover_top = lerp_color(base_top, self.colors['royal_blue_light'], 0.3)
                    hover_bottom = lerp_color(base_bottom, self.colors['royal_blue'], 0.3)
                    top_color = lerp_color(base_top, hover_top, self.hover_intensity)
                    bottom_color = lerp_color(base_bottom, hover_bottom, self.hover_intensity)
                else:
                    top_color = self.colors['royal_purple']
                    bottom_color = self.colors['royal_blue']
            else:
                base_color = ui_colors['base_bottom']
                if self.hover_intensity > 0:
                    hover_color = lerp_color(ui_colors['base_bottom'], ui_colors['base_top'], 0.7)
                    top_color = lerp_color(base_color, hover_color, self.hover_intensity)
                    bottom_color = lerp_color(base_color, ui_colors['base_top'], self.hover_intensity * 0.5)
                else:
                    top_color = base_color
                    bottom_color = lerp_color(base_color, ui_colors['base_top'], 0.2)
        
    
        if self.hover_intensity > 0 and not disabled:
            glow_intensity = int(50 * self.hover_intensity)
            glow_rect = draw_rect.inflate(6, 6)
            glow_surf = pygame.Surface(glow_rect.size, pygame.SRCALPHA)
            if use_royal_colors:
                glow_color = (*self.colors['royal_glow'], glow_intensity)
            else:
                glow_color = (*ui_colors.get('gold', (255, 215, 0)), glow_intensity)
            pygame.draw.rect(glow_surf, glow_color, glow_surf.get_rect(), 3)
            surface.blit(glow_surf, glow_rect.topleft)
        
        # --- Draw main button background with pixel gradient ---
        self.draw_pixel_gradient(surface, draw_rect, top_color, bottom_color)
        
        # --- Draw pixel art border ---
        is_visually_hovered = self.hover_intensity > 0.3
        self.draw_pixel_border(surface, draw_rect, is_visually_hovered, disabled)
        
        # --- Draw royal ornaments ---
        if not disabled and use_royal_colors:
            self.draw_pixel_ornaments(surface, draw_rect, self.ornament_glow)
        
        # --- Draw magic sparkles when hovered ---
        if self.hover_intensity > 0.5 and not disabled and use_royal_colors:
            self.draw_magic_sparkles(surface, draw_rect, self.pixel_shimmer_frame)
        
        # --- Draw text with pixel-perfect positioning ---
        if self.font and self.text:
            if use_royal_colors:
                text_color = self.colors['disabled_text'] if disabled else self.colors['text_gold']
                shadow_color = self.colors['text_shadow']
            else:
                text_color = tuple(c // 2 for c in ui_colors['text']) if disabled else ui_colors['text']
                shadow_color = ui_colors['text_shadow']
            
            # Text positioning with press effect
            text_y_offset = int(self.press_intensity * 1)
            text_center_x = draw_rect.centerx
            text_center_y = draw_rect.centery + text_y_offset
            
            # Hover text lift (pixel-perfect)
            if self.hover_intensity > 0.3:
                text_center_y -= 1
            
            # Text shadow (offset by whole pixels)
            if self.font:
                text_surf_shadow = self.font.render(self.text, False, shadow_color)
                shadow_rect = text_surf_shadow.get_rect(center=(text_center_x + 2, text_center_y + 2))
                surface.blit(text_surf_shadow, shadow_rect)
                
                # Main text
                text_surf = self.font.render(self.text, False, text_color)
                text_rect = text_surf.get_rect(center=(text_center_x, text_center_y))
                surface.blit(text_surf, text_rect)
        
        # Apply alpha if needed
        if alpha_override < 255:
            alpha_surf = pygame.Surface(draw_rect.size, pygame.SRCALPHA)
            alpha_surf.set_alpha(255 - alpha_override)
            alpha_surf.fill((0, 0, 0))
            surface.blit(alpha_surf, draw_rect.topleft)

    def handle_event(self, event, mouse_pos, disabled=False):
        was_hovered = self.is_hovered
        self.is_hovered = self.rect.collidepoint(mouse_pos) and not disabled

        if not disabled and self.is_hovered and not was_hovered:
            sound_manager.play_sfx('hover')
        
        if disabled:
            self.is_pressed = False
            return False
        
        # Handle press states for visual feedback
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.is_hovered:
            self.is_pressed = True
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            was_pressed = self.is_pressed
            self.is_pressed = False
            # Only trigger click if we were pressed and mouse is still over button
            if was_pressed and self.is_hovered:
                sound_manager.play_sfx('ui_click')
                return True
        
        return False
    
    def start_cooldown(self):
        self.is_on_cooldown = True
        self.cooldown_start_time = pygame.time.get_ticks()
        self.ornament_glow = 0

class ScoreTransitionAnimation:
    """Animates a number changing from a start value to an end value at a fixed position."""
    def __init__(self, start_val, end_val, position, font, duration_ms=1500):
        self.start_val = start_val
        self.end_val = end_val
        self.position = position
        self.font = assets.fonts['font']
        self.duration = duration_ms
        self.timer = 0
        self.is_active = True
        self.current_val = start_val
        self.color = (255, 100, 100) if end_val < start_val else (100, 255, 100)
        self.shadow_color = (20, 20, 30)

    def update(self, dt):
        if not self.is_active:
            return
        self.timer += dt * 1000
        if self.timer >= self.duration:
            self.timer = self.duration
            self.is_active = False
        
        progress = self.timer / self.duration
        # Use an ease-out curve for a smoother effect
        progress = 1 - (1 - progress)**3
        
        self.current_val = self.start_val + (self.end_val - self.start_val) * progress

    def draw(self, surface):
        if not self.is_active:
            return
        
        display_text = format_large_number(int(self.current_val))
        draw_text_with_shadow(
            surface, 
            display_text, 
            self.font, 
            self.color, 
            self.position, 
            self.shadow_color, 
            align="center"
        )

def get_all_cards():
    all_cards_list = []; [all_cards_list.extend([c] + c.stacked_cards) for c in cards]
    return all_cards_list



def delete_save_file():
    """Deletes the save game file if it exists."""
    # BUG FIX: Allow deletion but ensure it targets the correct file based on mode
    # dating_mode_active is global, so SAVE_FILE should already be set correctly in initialize_game
    
    if os.path.exists(SAVE_FILE):
        try:
            os.remove(SAVE_FILE)
            print(f"Save file {SAVE_FILE} deleted.")
        except OSError as e:
            print(f"Error deleting save file: {e}")

def save_game():
    # BUG FIX: Allow saving in dating mode (to dating_run.json)
    
    if game_over or you_won:
        delete_save_file()
        return
    
    if current_boss:
        
        return

    # Added: Capture the background's state for saving.
    background_state = None
    if sky_background:
        background_state = {
            'current_weather': sky_background.weather_manager.current_weather,
            'target_weather': sky_background.weather_manager.target_weather,
            'transition_progress': sky_background.weather_manager.transition_progress,
            'night_intensity': sky_background.night_intensity,
            'boss_transition_progress': sky_background.boss_transition_progress
        }

    game_state = {
        'score': score, 'coins': coins, 'last_product': last_product, 'cards': [c.to_dict() for c in cards],
        'turn_count': turn_count, 'split': split, 'game_map': game_map, 'current_map_index': current_map_index,
        'endless_mode': endless_mode, 'achieved_milestones': achieved_milestones,
        'cards_gained': cards_gained, 'cards_lost': cards_lost,
        'active_buffs': active_buffs,
        'buff_inventory': buff_inventory,
        'active_debuffs': active_debuffs, 'hide_map_ui': hide_map_ui,
        'current_boss': current_boss, 'defeated_bosses': defeated_bosses,
        'permanent_buffs': list(permanent_buffs), 'permanent_debuffs': list(permanent_debuffs),
        'effects_history': effects_history,
        'score_before_boss': score_before_boss,
        'last_product_before_boss': last_product_before_boss,
        'background_state': background_state,
        'play_style': current_play_style,
        'mixed_styles': mixed_styles,
        'active_theme_on_save': options.game_settings['active_theme'], # <-- ADD THIS LINE
        'fortiori_prefix': fortiori_prefix,
        'fortiori_index': fortiori_index,
        'scoring_operation': options.game_settings.get('scoring_operation', 'multiply')
    }
    try:
        with open(SAVE_FILE, 'w') as f:
            json.dump(game_state, f, indent=4)
            print("Game state saved.")
    except (IOError, TypeError) as e:
        print(f"Error saving game state: {e}")


def get_card_game_snapshot():
    """Returns the current card game state as a dict, for embedding in dating_save.json.
    Returns None if we're mid-boss (same rule as save_game)."""
    if current_boss:
        return None
    if game_over or you_won:
        return None

    background_state = None
    if sky_background:
        background_state = {
            'current_weather': sky_background.weather_manager.current_weather,
            'target_weather': sky_background.weather_manager.target_weather,
            'transition_progress': sky_background.weather_manager.transition_progress,
            'night_intensity': sky_background.night_intensity,
            'boss_transition_progress': sky_background.boss_transition_progress
        }

    return {
        'score': score, 'coins': coins, 'last_product': last_product,
        'cards': [c.to_dict() for c in cards],
        'turn_count': turn_count, 'split': split,
        'game_map': game_map, 'current_map_index': current_map_index,
        'endless_mode': endless_mode, 'achieved_milestones': achieved_milestones,
        'cards_gained': cards_gained, 'cards_lost': cards_lost,
        'active_buffs': active_buffs, 'buff_inventory': buff_inventory,
        'active_debuffs': active_debuffs, 'hide_map_ui': hide_map_ui,
        'current_boss': current_boss, 'defeated_bosses': defeated_bosses,
        'permanent_buffs': list(permanent_buffs),
        'permanent_debuffs': list(permanent_debuffs),
        'effects_history': effects_history,
        'score_before_boss': score_before_boss,
        'last_product_before_boss': last_product_before_boss,
        'background_state': background_state,
        'play_style': current_play_style,
        'mixed_styles': mixed_styles,
        'active_theme_on_save': options.game_settings['active_theme'],
        'fortiori_prefix': fortiori_prefix,
        'fortiori_index': fortiori_index,
        'scoring_operation': options.game_settings.get('scoring_operation', 'multiply'),
        'dating_mode_active': dating_mode_active,
        'dating_score_threshold': dating_score_threshold,
    }


def restore_card_game_snapshot(data):
    """Restores card game state from a snapshot dict (from dating_save.json).
    Returns True on success, False otherwise."""
    global current_play_style, fortiori_prefix, fortiori_index, score, last_product
    global cards, turn_count, split, game_map, current_map_index, endless_mode
    global achieved_milestones, sky_background, cards_gained, cards_lost
    global active_buffs, buff_inventory, active_debuffs, hide_map_ui
    global current_boss, defeated_bosses, permanent_buffs, permanent_debuffs
    global effects_history, score_before_boss, last_product_before_boss
    global mixed_styles, coins, dating_mode_active, dating_score_threshold, SAVE_FILE
    global intro_animation, max_cards, fire_system, silhouette_generation_animation, tutorial_manager

    if not data:
        return False
    try:
        score = data.get('score', 0)
        coins = data.get('coins', 0)
        last_product = data.get('last_product', 0)
        cards = [Card.from_dict(c_data) for c_data in data.get('cards', [])]
        turn_count = data.get('turn_count', 0)
        split = data.get('split', 0)
        game_map = data.get('game_map', [])
        current_map_index = data.get('current_map_index', -1)
        endless_mode = data.get('endless_mode', False)
        achieved_milestones = data.get('achieved_milestones', [])
        cards_gained = data.get('cards_gained', 0)
        cards_lost = data.get('cards_lost', 0)
        fortiori_prefix = data.get('fortiori_prefix', "")
        fortiori_index = data.get('fortiori_index', 0)
        active_buffs = data.get('active_buffs', {})
        buff_inventory = data.get('buff_inventory', [])
        active_debuffs = data.get('active_debuffs', {})
        hide_map_ui = data.get('hide_map_ui', False)
        current_boss = data.get('current_boss', None)
        defeated_bosses = data.get('defeated_bosses', [])
        permanent_buffs = set(data.get('permanent_buffs', []))
        permanent_debuffs = set(data.get('permanent_debuffs', []))
        effects_history = data.get('effects_history', [])
        score_before_boss = data.get('score_before_boss', 0)
        last_product_before_boss = data.get('last_product_before_boss', 0)
        mixed_styles = data.get('mixed_styles', [])

        # Initialize systems if they don't exist (e.g. fresh launch)
        if not fire_system:
            fire_system = animations.FireSystem()
        if not tutorial_manager:
            tutorial_manager = TutorialManager(player_stats.tutorial_completed_steps)
        _init_ui_animations()

        current_play_style = data.get('play_style', 'Royal')
        if 'active_theme_on_save' in data:
            options.game_settings['active_theme'] = data['active_theme_on_save']
        else:
            style_theme = options.PLAY_STYLE_DATA.get(current_play_style, {}).get('theme', 'Royal')
            options.game_settings['active_theme'] = style_theme
        
        sound_manager.set_theme(options.game_settings['active_theme'])

        if not sky_background:
            # Re-init background system
            # is_chill_mode is global, if it was False at start it stays False, 
            # but dating mode doesn't strictly need it to be True.
            sky_background = background.SkyBackground(config.VIRTUAL_WIDTH, config.VIRTUAL_HEIGHT, is_chill_mode)
            
            # Re-init silhouette animation
            silhouette_generation_animation = background.SilhouetteGenerationAnimation(sky_background.landscape_layers, config.VIRTUAL_WIDTH, config.VIRTUAL_HEIGHT)
            sky_background.silhouette_generation_animation = silhouette_generation_animation
        
        sky_background.change_theme()

        # Restore specific background state if available
        bg_state = data.get('background_state')
        if bg_state and sky_background:
            sky_background.weather_manager.current_weather = bg_state.get('current_weather', 'clear')
            sky_background.weather_manager.target_weather = bg_state.get('target_weather', 'clear')
            sky_background.weather_manager.transition_progress = bg_state.get('transition_progress', 1.0)
            sky_background.night_intensity = bg_state.get('night_intensity', 0.0)
            sky_background.boss_transition_progress = bg_state.get('boss_transition_progress', 0.0)

        options.game_settings['scoring_operation'] = data.get('scoring_operation', 'multiply')

        dating_mode_active = data.get('dating_mode_active', False)
        dating_score_threshold = data.get('dating_score_threshold', 0)
        if dating_mode_active:
            SAVE_FILE = 'dating_run.json'

        reposition_cards()
        for card in cards:
            card.rect.topleft = (card.target_x, card.target_y)
            card.is_moving = False

        return True
    except Exception as e:
        print(f"Error restoring card game snapshot: {e}")
        return False

def load_game():
    global current_play_style, fortiori_prefix, fortiori_index , score, last_product, cards, turn_count, split, game_map, current_map_index, endless_mode, achieved_milestones, sky_background, is_chill_mode, cards_gained, cards_lost, intro_animation, max_cards, active_buffs, buff_inventory, active_debuffs, hide_map_ui, current_boss, defeated_bosses, permanent_buffs, permanent_debuffs, effects_history, score_before_boss, last_product_before_boss, mixed_styles, coins
    if not os.path.exists(SAVE_FILE):
        return False
    try:
        with open(SAVE_FILE, 'r') as f:
            game_state = json.load(f)
            score = game_state.get('score', 0)
            coins = game_state.get('coins', 0)
            last_product = game_state.get('last_product', 0)
            cards = [Card.from_dict(c_data) for c_data in game_state.get('cards', [])]
            turn_count = game_state.get('turn_count', 0)
            split = game_state.get('split', 0)
            game_map = game_state.get('game_map', [])
            current_map_index = game_state.get('current_map_index', -1)
            endless_mode = game_state.get('endless_mode', False)
            achieved_milestones = game_state.get('achieved_milestones', [])
            cards_gained = game_state.get('cards_gained', 0)
            cards_lost = game_state.get('cards_lost', 0)
            fortiori_prefix = game_state.get('fortiori_prefix', "")
            fortiori_index = game_state.get('fortiori_index', 0)
            active_buffs = game_state.get('active_buffs', {})
            buff_inventory = game_state.get('buff_inventory', [])
            active_debuffs = game_state.get('active_debuffs', {})
            hide_map_ui = game_state.get('hide_map_ui', False)
            current_boss = game_state.get('current_boss', None)
            defeated_bosses = game_state.get('defeated_bosses', [])
            permanent_buffs = set(game_state.get('permanent_buffs', []))
            permanent_debuffs = set(game_state.get('permanent_debuffs', []))
            effects_history = game_state.get('effects_history', [])
            
            # --- FIX: Correctly load play style and the associated theme ---
            current_play_style = game_state.get('play_style', 'Royal')
            mixed_styles = game_state.get('mixed_styles', [])

            # If an explicit theme was saved (crucial for 'Mix' mode), use it.
            if 'active_theme_on_save' in game_state:
                options.game_settings['active_theme'] = game_state['active_theme_on_save']
            else:
                # Fallback for older save files that didn't store the theme.
                style_theme = options.PLAY_STYLE_DATA.get(current_play_style, {}).get('theme', 'Royal')
                options.game_settings['active_theme'] = style_theme
            sound_manager.set_theme(options.game_settings['active_theme'])
            if sky_background:
                sky_background.change_theme()
            # --- END FIX ---

            score_before_boss = game_state.get('score_before_boss', 0)
            last_product_before_boss = game_state.get('last_product_before_boss', 0)
            options.game_settings['scoring_operation'] = game_state.get('scoring_operation', 'multiply')
            reposition_cards()
            for card in cards:
                card.rect.topleft = (card.target_x, card.target_y)
                card.is_moving = False
            
            # --- ADDED: Logic to correctly restore Mix mode visuals ---
            silhouette_override = None
            if current_play_style == 'Mix' and len(mixed_styles) == 2:
                saved_theme = game_state.get('active_theme_on_save')
                if saved_theme:
                    # Find which of the mixed styles corresponds to the saved theme to deduce the other style for the silhouette.
                    style1, style2 = mixed_styles[0], mixed_styles[1]
                    style1_theme = options.PLAY_STYLE_DATA.get(style1, {}).get('theme')
                    style2_theme = options.PLAY_STYLE_DATA.get(style2, {}).get('theme')

                    silhouette_style_name = None
                    if style1_theme == saved_theme:
                        silhouette_style_name = style2
                    elif style2_theme == saved_theme:
                        silhouette_style_name = style1
                    
                    if silhouette_style_name:
                        silhouette_override = options.PLAY_STYLE_DATA.get(silhouette_style_name, {}).get('theme')

            sky_background = background.SkyBackground(config.VIRTUAL_WIDTH, config.VIRTUAL_HEIGHT, is_chill_mode, silhouette_override=silhouette_override)
            # --- END OF ADDED LOGIC ---
            
            background_state = game_state.get('background_state')
            if background_state and sky_background:
              sky_background.set_state(background_state)
            intro_animation = None
            _init_ui_animations()
            return True
    except (json.JSONDecodeError, KeyError) as e:
        print(f"Error loading save file: {e}. Deleting corrupted save.")
        delete_save_file()
        return False 
    
def initialize_game(game_config=None):
    global current_play_style, dating_mode_active, dating_score_threshold, SAVE_FILE
    coins = 0
    # BUG 4 FIX: Determine if this is a dating-mode run BEFORE deleting any save file.
    # This ensures we use 'dating_run.json' for dating games and never wipe 'savegame.json'.
    dating_mode_active = (game_config or {}).get('dating_mode', False)
    if dating_mode_active:
        SAVE_FILE = 'dating_run.json' # Separate file for the date
        dating_score_threshold = game_config.get('score_threshold', 0)
    else:
        SAVE_FILE = 'savegame.json'
        dating_score_threshold = 0
    delete_save_file()

    global last_product_str, fortiori_prefix, fortiori_index, score, last_product, game_over, you_won, turn_count, split, holding_card, endless_mode, achieved_milestones, hovered_card, game_map, current_map_index, cards, ingame_menu_open, show_settings_popup, show_help_popup, scoring_animation, score_update_animation, card_info_popup, sky_background, intro_animation, boss_intro_animation, is_chill_mode, cards_gained, cards_lost, card_hover_start_time, show_card_tooltip, hovered_split_text, mungo_bg_image, game_over_sound_triggered, score_pixel_anim, last_prod_pixel_anim, score_travel_animation, score_blink_timer, pending_product, pending_score, scoring_phase_state, map_completion_anims, max_cards, modifier_animations, fire_system, active_buffs, buff_inventory, show_buff_selection, show_buff_inventory, active_debuffs, show_debuff_popup, current_debuff_info, hide_map_ui, game_speed_multiplier, current_boss, defeated_bosses, permanent_buffs, permanent_debuffs, boss_name_rect, hovered_boss_name, effects_history, score_before_boss, last_product_before_boss, show_boss_outcome_popup, boss_outcome_info, silhouette_generation_animation, boss_hp_pixel_anim, pending_boss_hp, help_active_tab, tutorial_manager, buffs_used_this_run, max_cards_this_run,win_music_triggered, mixed_styles,buff_selection_anim, debuff_popup_anim, shop_anim, is_turn_processing, game_over_message, dlss_mode, show_jumper_debuff_choice, jumper_debuff_choices, jumper_choice_buttons, temporary_boss_debuffs, is_zoomed, zoom_target, timekeeper_timer, active_challenge_id
    
    # Initialize mixed_styles
    mixed_styles = []
   
    win_music_triggered = False
    score = 0; last_product = 0; turn_count = 0; split = 0
    game_over = False; you_won = False; endless_mode = False; ingame_menu_open = False
    is_turn_processing = False # <-- FIX IS HERE
    show_settings_popup = False; show_help_popup = False; help_active_tab = 'basic'
    holding_card = None; hovered_card = None; scoring_animation = None; score_update_animation = None
    card_info_popup = None; intro_animation = None; boss_intro_animation = None; achieved_milestones = []
    silhouette_generation_animation = None
    score_pixel_anim = None; last_prod_pixel_anim = None; score_travel_animation = None
    score_blink_timer = 0; pending_product = 0; pending_score = 0; scoring_phase_state = 'idle'
    game_over_sound_triggered = False; cards_gained = 0; cards_lost = 0
    buffs_used_this_run = set(); max_cards_this_run = 0
    card_hover_start_time = 0; show_card_tooltip = False; hovered_split_text = False
    map_completion_anims = {}; modifier_animations = []; max_cards = 7
    active_buffs = {}; buff_inventory = []; show_buff_selection = False; show_buff_inventory = False
    fire_system = animations.FireSystem(); active_debuffs = {}; show_debuff_popup = False; current_debuff_info = None
    hide_map_ui = False; game_speed_multiplier = 1.0; current_boss = None; defeated_bosses = []
    permanent_buffs = set(); permanent_debuffs = set(); boss_name_rect = None; hovered_boss_name = False
    effects_history = [] 
    score_before_boss = 0; last_product_before_boss = 0
    show_boss_outcome_popup = False; boss_outcome_info = {}
    boss_hp_pixel_anim = None; pending_boss_hp = 0; outcome_popup_anim = None
    fortiori_prefix = ""
    fortiori_index = 0
  
    request_video_mode_change = None
    video_settings_before_boss = None
    # --- END ADDITION ---

    game_over_message = None
    dlss_mode = False
    show_jumper_debuff_choice = False
    jumper_debuff_choices = []
    jumper_choice_buttons = []
    temporary_boss_debuffs = []
    is_zoomed = False
    zoom_target = (0, 0)
    timekeeper_timer = 0

    play_style = game_config.get('play_style', 'Royal')
    active_challenge_id = game_config.get('challenge_id', None)  # Get the challenge ID from config
    dating_score_threshold = game_config.get('score_threshold', 0)
    current_play_style = play_style
    if play_style == 'Mix':
        eligible_styles = ['Ancient', 'Synth', 'The Matrix', 'Frosty Heights', 'The Stage', 'Jungle']
        mixed_styles = random.sample(eligible_styles, 2)
        print(f"MIX MODE: Gameplay is a mix of {mixed_styles[0]} and {mixed_styles[1]}")
        
        theme_style, silhouette_style = random.sample(mixed_styles, 2)
        style_theme = options.PLAY_STYLE_DATA[theme_style]['theme']
        
        silhouette_override = options.PLAY_STYLE_DATA[silhouette_style]['theme']

    else:
        mixed_styles = []
        style_theme = options.PLAY_STYLE_DATA.get(play_style, {}).get('theme', 'Royal')
        silhouette_override = None

    options.game_settings['active_theme'] = style_theme
    sound_manager.set_theme(style_theme)
    
    if game_config is None: 
        game_config = {'mode': 'normal'}
    
    is_chill_mode = game_config.get('mode') == 'chill'
    if play_style == 'Jungle' or 'Jungle' in mixed_styles:
        game_config['no_shops'] = True
    if play_style == 'Synth' or 'Synth' in mixed_styles:
        game_config['no_empty'] = True
    game_config['mixed_styles'] = mixed_styles
    game_map, current_map_index = mg.generate_map(config_options=game_config), -1
    global cards
    cards.clear()
    
    num_start_cards = 2

    # --- MODIFICATION: Corrected 'Matrix' to 'The Matrix' ---
    if play_style == 'The Matrix' or 'The Matrix' in mixed_styles:
        num_start_cards = 10
    elif play_style == 'Ancient' or 'Ancient' in mixed_styles:
        num_start_cards = 3
    
    for _ in range(num_start_cards):
        new_card = add_new_card()
        # --- MODIFICATION: Corrected 'Matrix' to 'The Matrix' ---
        if play_style == 'The Matrix' or 'The Matrix' in mixed_styles:
            new_card.value = 1
            new_card.lives = 1

    if play_style == 'Ancient' or 'Ancient' in mixed_styles:
        if bf.BUFF_LIST:
           for _ in range(1): 
            random_buff = random.choice(bf.BUFF_LIST)
            buff_inventory.append(random_buff)
    
    reposition_cards() 

    for card in cards:
        card.rect.topleft = (card.target_x, card.target_y)
        card.is_moving = False
    
    intro_animation = animations.IntroAnimation(cards)
    sound_manager.play_sfx('card_pop')
    
    sky_background = background.SkyBackground(config.VIRTUAL_WIDTH, config.VIRTUAL_HEIGHT, is_chill_mode, silhouette_override=silhouette_override)
    
    silhouette_generation_animation = background.SilhouetteGenerationAnimation(sky_background.landscape_layers, config.VIRTUAL_WIDTH, config.VIRTUAL_HEIGHT)
    sky_background.silhouette_generation_animation = silhouette_generation_animation
    
   
    _init_ui_animations()
    tutorial_manager = TutorialManager(player_stats.tutorial_completed_steps)

    
def _init_ui_animations():
    """Initializes all the UI slide-in animation objects."""
    global buff_selection_anim, debuff_popup_anim, shop_anim
    
    # --- THIS IS THE FIX: Using PixelIn as a placeholder ---
    anim_duration = 400  # in milliseconds
    
    buff_selection_anim = animations.DissolvePixelationAnimation(duration=anim_duration)
    debuff_popup_anim = animations.DissolvePixelationAnimation(duration=anim_duration)
    shop_anim = animations.DissolvePixelationAnimation(duration=anim_duration)

def generate_coins_icon(size):
    """Generates a pixel art icon of stacked coins."""
    surface = pygame.Surface(size, pygame.SRCALPHA)
    coin_color = (255, 215, 0)
    shadow_color = (200, 160, 0)
    w, h = size
    ps = max(2, int(w / 8)) # Pixel size
    cx, cy = w // 2, h // 2
    
    # Draw three stacked coins
    pygame.draw.ellipse(surface, shadow_color, (cx - ps * 3, cy + ps, ps * 6, ps * 3))
    pygame.draw.ellipse(surface, coin_color, (cx - ps * 3, cy, ps * 6, ps * 3))
    pygame.draw.ellipse(surface, shadow_color, (cx - ps * 3, cy - ps, ps * 6, ps * 3))
    pygame.draw.ellipse(surface, coin_color, (cx - ps * 3, cy - ps * 2, ps * 6, ps * 3))
    return surface

def generate_splits_icon(size):
    """Generates a pixel art icon of a splitting arrow."""
    surface = pygame.Surface(size, pygame.SRCALPHA)
    color = (100, 255, 255)
    w, h = size
    ps = max(2, int(w / 10)) # Pixel size
    cx, cy = w // 2, h // 2
    
    # Main arrow shaft and branching paths
    pygame.draw.rect(surface, color, (cx - ps * 3, cy - ps // 2, ps * 4, ps))
    pygame.draw.polygon(surface, color, [(cx + ps, cy - ps * 2), (cx + ps, cy + ps * 2), (cx + ps * 3, cy)])
    return surface

def generate_turn_icon(size):
    """Generates a pixel art icon of an hourglass."""
    surface = pygame.Surface(size, pygame.SRCALPHA)
    glass_color = (200, 200, 220)
    sand_color = (230, 200, 140)
    w, h = size
    
    # Hourglass frame
    points = [(w * 0.2, h * 0.1), (w * 0.8, h * 0.1), (w * 0.2, h * 0.9), (w * 0.8, h * 0.9)]
    pygame.draw.line(surface, glass_color, points[0], points[1], 3)
    pygame.draw.line(surface, glass_color, points[2], points[3], 3)
    pygame.draw.line(surface, glass_color, points[0], points[2], 3)
    pygame.draw.line(surface, glass_color, points[1], points[3], 3)
    
    # Sand
    pygame.draw.polygon(surface, sand_color, [(w * 0.3, h * 0.2), (w * 0.7, h * 0.2), (w * 0.5, h * 0.45)])
    pygame.draw.polygon(surface, sand_color, [(w * 0.3, h * 0.8), (w * 0.7, h * 0.8), (w * 0.5, h * 0.55)])
    return surface

class InfoPanel:
    def __init__(self, x, y, w, h, icon_surface, tooltip_text):
        self.rect = pygame.Rect(x, y, w, h)
        self.icon = icon_surface
        self.value = 0
        self.tooltip_text = tooltip_text
        self.font = assets.fonts['font']
        
        # Animation properties
        self.hover_intensity = 0.0
        self.is_hovered = False
        self.ornament_glow = 0
        self.time_accumulator = 0
        self.pixel_shimmer_frame = 0
        
        # Royal pixel art color palette - kept for the specific 'Royal' style
        self.colors = {
            'royal_purple': (45, 35, 65), 'royal_purple_light': (65, 55, 85),
            'royal_blue': (35, 45, 75), 'royal_blue_light': (55, 65, 95),
            'gold': (200, 165, 85), 'gold_bright': (240, 200, 110),
            'border_highlight': (220, 220, 240), 'border_shadow': (15, 15, 25),
            'border_mid': (80, 80, 100), 'text_gold': (240, 215, 135),
            'text_shadow': (20, 15, 30), 'magic_sparkle': (255, 255, 200),
            'royal_glow': (120, 100, 160),
        }
        
        self.number_rect = None

    def draw_pixel_gradient(self, surface, rect, top_color, bottom_color):
        steps = rect.height // 4
        for i in range(steps):
            y_start = rect.top + (i * rect.height) // steps
            y_end = rect.top + ((i + 1) * rect.height) // steps
            progress = i / (steps - 1) if steps > 1 else 0
            color = lerp_color(top_color, bottom_color, progress)
            pygame.draw.rect(surface, color, (rect.left, y_start, rect.width, y_end - y_start))

    def draw_pixel_border(self, surface, rect, ui_colors, use_royal_colors, is_hovered=False):
        if use_royal_colors:
            outer_color = self.colors['border_highlight'] if is_hovered else self.colors['border_mid']
            inner_color = self.colors['border_shadow']
            highlight_color = self.colors['gold'] if is_hovered else self.colors['border_highlight']
        else:
            outer_color = ui_colors['border_light']
            inner_color = ui_colors['border_dark']
            highlight_color = ui_colors.get('gold', (255, 215, 0))

        border_width = 2
        pygame.draw.rect(surface, outer_color, rect, border_width)
        inner_rect = rect.inflate(-border_width*2, -border_width*2)
        pygame.draw.rect(surface, inner_color, inner_rect, 1)
        
        pygame.draw.line(surface, highlight_color, (rect.left + 2, rect.top + 2), (rect.right - 3, rect.top + 2), 1)
        pygame.draw.line(surface, highlight_color, (rect.left + 2, rect.top + 2), (rect.left + 2, rect.bottom - 3), 1)
        
    def draw_pixel_ornaments(self, surface, rect, glow_intensity=0):
        ornament_color = self.colors['gold_bright'] if glow_intensity > 0.5 else self.colors['gold']
        points = [
            (rect.left + 2, rect.top + 2), (rect.left + 4, rect.top + 1), (rect.left + 6, rect.top + 2), (rect.left + 4, rect.top + 4),
            (rect.right - 4, rect.top + 2), (rect.right - 6, rect.top + 1), (rect.right - 8, rect.top + 2), (rect.right - 6, rect.top + 4)
        ]
        for point in points: 
            pygame.draw.rect(surface, ornament_color, (*point, 2, 2))
    
    def draw_magic_sparkles(self, surface, rect, frame):
        sparkle_positions = [(rect.left + 8, rect.centery - 2), (rect.right - 12, rect.centery - 2)]
        for i, pos in enumerate(sparkle_positions):
            phase = (frame + i * 20) % 60
            if phase < 15:
                size = min(phase // 3, 2)
                pygame.draw.rect(surface, self.colors['magic_sparkle'], (*pos, size * 2, size * 2))

    def set_value(self, new_value):
        self.value = new_value

    def handle_event(self, event, mouse_pos):
        if self.number_rect:
            self.is_hovered = self.number_rect.collidepoint(mouse_pos)
        return False

    def draw(self, surface, dt=0):
        theme = options.THEME_DATA.get(options.game_settings['active_theme'], options.THEME_DATA['Royal'])
        ui_colors = theme['ui']
        use_royal_colors = options.game_settings['active_theme'] == 'Royal'

        target_hover = 1.0 if self.is_hovered else 0.0
        hover_speed = 0.25 if target_hover > self.hover_intensity else 0.20
        self.hover_intensity += (target_hover - self.hover_intensity) * hover_speed
        self.hover_intensity = max(0.0, min(1.0, self.hover_intensity))
        
        self.time_accumulator += dt
        self.pixel_shimmer_frame = int(self.time_accumulator * 30) % 60
        
        if self.hover_intensity > 0: self.ornament_glow = min(1.0, self.ornament_glow + dt * 8)
        else: self.ornament_glow = max(0.0, self.ornament_glow - dt * 6)
        
        # Main outer frame
        top_color = self.colors['royal_purple'] if use_royal_colors else ui_colors['base_top']
        bottom_color = self.colors['royal_blue'] if use_royal_colors else ui_colors['base_bottom']
        self.draw_pixel_gradient(surface, self.rect, top_color, bottom_color)
        self.draw_pixel_border(surface, self.rect, ui_colors, use_royal_colors)

        padding = 5
        icon_w = self.rect.height - (padding * 2)
        
        # Icon frame
        icon_rect = pygame.Rect(self.rect.x + padding, self.rect.y + padding, icon_w, icon_w)
        self.draw_pixel_gradient(surface, icon_rect, top_color, bottom_color)
        self.draw_pixel_border(surface, icon_rect, ui_colors, use_royal_colors)
        surface.blit(pygame.transform.smoothscale(self.icon, (icon_rect.width-8, icon_rect.height-8)), icon_rect.move(4, 4))

        # Number frame with hover animation
        number_rect = pygame.Rect(icon_rect.right + padding, self.rect.y + padding, self.rect.width - icon_w - (padding*3), icon_w)
        self.number_rect = number_rect
        
        if use_royal_colors:
            if self.hover_intensity > 0:
                base_top, base_bottom = self.colors['royal_purple_light'], self.colors['royal_purple']
                hover_top = lerp_color(base_top, self.colors['royal_blue_light'], 0.3)
                hover_bottom = lerp_color(base_bottom, self.colors['royal_blue'], 0.3)
                num_bg_top = lerp_color(base_top, hover_top, self.hover_intensity)
                num_bg_bottom = lerp_color(base_bottom, hover_bottom, self.hover_intensity)
            else:
                num_bg_top, num_bg_bottom = self.colors['royal_purple'], self.colors['royal_blue']
        else:
            base_color = ui_colors['base_bottom']
            if self.hover_intensity > 0:
                hover_color = lerp_color(ui_colors['base_bottom'], ui_colors['base_top'], 0.7)
                num_bg_top = lerp_color(base_color, hover_color, self.hover_intensity)
                num_bg_bottom = lerp_color(base_color, ui_colors['base_top'], self.hover_intensity * 0.5)
            else:
                num_bg_top = base_color
                num_bg_bottom = lerp_color(base_color, ui_colors['base_top'], 0.2)
        
        if self.hover_intensity > 0:
            glow_intensity = int(50 * self.hover_intensity)
            glow_rect = number_rect.inflate(6, 6)
            glow_surf = pygame.Surface(glow_rect.size, pygame.SRCALPHA)
            glow_color_rgb = self.colors['royal_glow'] if use_royal_colors else ui_colors.get('gold', (255,215,0))
            pygame.draw.rect(glow_surf, (*glow_color_rgb, glow_intensity), glow_surf.get_rect(), 3)
            surface.blit(glow_surf, glow_rect.topleft)
        
        self.draw_pixel_gradient(surface, number_rect, num_bg_top, num_bg_bottom)
        self.draw_pixel_border(surface, number_rect, ui_colors, use_royal_colors, self.hover_intensity > 0.3)
        
        # Draw ornaments and sparkles for Royal theme only
        if use_royal_colors:
            self.draw_pixel_ornaments(surface, number_rect, self.ornament_glow)
            if self.hover_intensity > 0.5:
                self.draw_magic_sparkles(surface, number_rect, self.pixel_shimmer_frame)
            self.draw_pixel_ornaments(surface, self.rect) # Outer frame ornaments

        # Draw the number text
        text_color = self.colors['text_gold'] if use_royal_colors else ui_colors['text']
        shadow_color = self.colors['text_shadow'] if use_royal_colors else ui_colors['text_shadow']
        text_y_offset = -1 if self.hover_intensity > 0.3 else 0
        
        # --- MODIFICATION: Adjusted Y-position to prevent clipping ---
        # Subtracting 1 from the Y-coordinate lifts the text slightly.
        text_center = (number_rect.centerx, number_rect.centery + text_y_offset - 1)
        
        val_text = format_large_number(self.value)
        text_surf_shadow = self.font.render(val_text, True, shadow_color)
        surface.blit(text_surf_shadow, text_surf_shadow.get_rect(center=(text_center[0] + 2, text_center[1] + 2)))
        text_surf = self.font.render(val_text, True, text_color)
        surface.blit(text_surf, text_surf.get_rect(center=text_center))

wrap_text_cache = {}
def wrap_text(text, font, max_width):
    """Wraps text to fit within a specified width, preserving words and handling newlines."""
    cache_key = (text, font.get_height(), max_width)
    if cache_key in wrap_text_cache:
        return wrap_text_cache[cache_key]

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
    
    wrap_text_cache[cache_key] = final_lines
    return final_lines


def draw_text(text, font, color, surface, x, y, center=False, alpha=255, get_rect=False):
    textobj = font.render(text, 1, color); textobj.set_alpha(max(0, min(255, alpha)))
    textrect = textobj.get_rect()
    if center: textrect.center = (x, y)
    else: textrect.topleft = (x,y)
    surface.blit(textobj, textrect)
    if get_rect: return textrect

def get_turns_until_next_boss():
    for i in range(current_map_index + 1, len(game_map)):
        if game_map[i].get('type') == mg.BOSS: return i - (current_map_index + 1)
    return -1 # No upcoming boss

def draw_pretty_style_card(surface, rect, title, description, artwork, theme_colors, fonts):
    """
    Renders a visually appealing card with optimized rendering for high speeds.
    """
    # --- BULLETPROOF TEXT SANITIZER ---
    if title is None or str(title).strip() == "":
        title = "Unknown"
    else:
        title = str(title).replace('\x00', '')
        
    if description is None:
        description = ""
    else:
        description = str(description).replace('\x00', '')

    card_surface = pygame.Surface(rect.size, pygame.SRCALPHA)
    card_rect = card_surface.get_rect()

    # --- Determine which font family to use based on game settings ---
    font_name = 'readable' if options.game_settings.get('readability_mode', False) else 'pixel'

    # 1. --- Card Background (OPTIMIZED) ---
    top_color = theme_colors.get('base_top', (50, 45, 70))
    bottom_color = theme_colors.get('base_bottom', (30, 25, 45))
    
    grad_surf = background.get_gradient_surface(rect.width, rect.height, top_color, bottom_color)

    mask_surf = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(mask_surf, (255, 255, 255, 255), mask_surf.get_rect(), border_radius=12)

    grad_surf.blit(mask_surf, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    card_surface.blit(grad_surf, (0, 0))

    # 2. --- Title Area ---
    header_height = rect.height * 0.20
    header_rect = pygame.Rect(0, 0, rect.width, header_height)

    title_font = fonts['title']
    
    # --- FIX 1: Set correct font family before the size-check loop ---
    if font_name == 'readable':
        title_font = assets.get_font(font_name, title_font.get_height())
        
    title_padding = 40
    max_title_width = rect.width - title_padding
    
    title_text_width = title_font.size(title)[0]
    current_title_size = title_font.get_height()
    
    # Track current_title_size explicitly so we never get stuck
    while title_text_width > max_title_width and current_title_size > 15:
        current_title_size = int(current_title_size * 0.95)
        title_font = assets.get_font(font_name, current_title_size)
        title_text_width = title_font.size(title)[0]
    
    draw_text_with_shadow(
        card_surface, title, title_font, theme_colors['gold'], 
        header_rect.center, theme_colors['text_shadow'], align="center"
    )
    
    divider_y = header_rect.bottom
    divider_padding = 20
    pygame.draw.rect(card_surface, theme_colors.get('border_dark'), (divider_padding, divider_y - 1, rect.width - divider_padding * 2, 3))
    pygame.draw.rect(card_surface, theme_colors.get('gold'), (divider_padding + 1, divider_y, rect.width - (divider_padding + 1) * 2, 1))

    # 3. --- Artwork Area (OPTIMIZED) ---
    art_area_padding = 20
    art_area_top = divider_y + 10
    art_area_bottom = rect.height * 0.65
    
    art_frame_rect = pygame.Rect(
        art_area_padding, 
        art_area_top, 
        rect.width - art_area_padding * 2,
        art_area_bottom - art_area_top
    )
    
    pygame.draw.rect(card_surface, theme_colors.get('border_dark'), art_frame_rect, 2, border_radius=6)
    pygame.draw.rect(card_surface, theme_colors.get('base_bottom'), art_frame_rect.inflate(-2,-2), 0, border_radius=6)
    
    scaled_art = pygame.transform.scale(artwork, (art_frame_rect.width - 10, art_frame_rect.height - 10))
    art_rect = scaled_art.get_rect(center=art_frame_rect.center)
    card_surface.blit(scaled_art, art_rect)

    # 4. --- Description Area ---
    desc_area_top = art_area_bottom + 10
    
    desc_rect = pygame.Rect(
        art_area_padding,
        desc_area_top + 5,
        rect.width - art_area_padding * 2,
        rect.height - desc_area_top - 15
    )
    
    desc_font = fonts['desc']
    
    # --- FIX 2: Set correct font family before the size-check loop ---
    if font_name == 'readable':
        desc_font = assets.get_font(font_name, desc_font.get_height())
        
    min_font_size = 12
    current_desc_size = desc_font.get_height()

    while True:
        line_height = desc_font.get_height() + 4
        wrapped_lines = wrap_text(description, desc_font, desc_rect.width)
        total_text_height = len(wrapped_lines) * line_height

        # Track current_desc_size explicitly to prevent infinite loops
        if total_text_height > desc_rect.height and current_desc_size > min_font_size:
            current_desc_size = max(min_font_size, current_desc_size - 1)
            desc_font = assets.get_font(font_name, current_desc_size)
        else:
            break
            
    if total_text_height > desc_rect.height:
        num_visible_lines = max(0, int(desc_rect.height / line_height))
        if num_visible_lines > 0:
            wrapped_lines = wrapped_lines[:num_visible_lines]
            last_line = wrapped_lines[-1]
            if len(last_line) > 3:
                wrapped_lines[-1] = last_line[:-3] + "..."
            else:
                wrapped_lines[-1] = "..."
        else:
             wrapped_lines = []

    total_text_height = len(wrapped_lines) * line_height
    start_y = desc_rect.centery - total_text_height / 2
    
    for i, line in enumerate(wrapped_lines):
        line_pos = (desc_rect.centerx, start_y + i * line_height)
        draw_text_with_shadow(
            card_surface, line, desc_font, theme_colors['text'], 
            line_pos, theme_colors['text_shadow'], align="center"
        )
        
    # 5. --- Final Border and Blit ---
    pygame.draw.rect(card_surface, theme_colors.get('border_dark', (10, 8, 15)), card_rect, 5, border_radius=12)
    pygame.draw.rect(card_surface, theme_colors.get('border_light', (180, 180, 200)), card_rect, 2, border_radius=12)
    surface.blit(card_surface, rect.topleft)
    
def get_turns_since_last_boss():
    if not any(e.get('type') == mg.BOSS for e in game_map[:current_map_index]): return -1
    for i in range(current_map_index -1, -1, -1):
        if game_map[i].get('type') == mg.BOSS: return (current_map_index -1) - i
    return -1

def get_font_for_number(number_str, default_font, max_width, min_size=12):
    """
    Dynamically gets a smaller font if the number string is too wide for its container.
    """
    text_width, _ = default_font.size(number_str)
    
    if text_width <= max_width:
        return default_font

    try:
        ratio = max_width / text_width
        new_size = max(min_size, int(default_font.get_height() * ratio))
       
        # --- THIS IS THE FIX ---
        # Instead of loading from a file, get the font from the asset manager
        return assets.get_font('pixel', new_size)
        # --- END FIX ---
    except (pygame.error, TypeError):
        return default_font
    
class _HazeParticle:
    """A swirling particle for the boss UI's haze effect."""
    def __init__(self, rect, scale):
        self.rect = rect
        self.x = random.uniform(rect.left + 10 * scale, rect.right - 10 * scale)
        self.y = random.uniform(rect.top + 10 * scale, rect.bottom - 10 * scale)
        self.angle = random.uniform(0, 2 * math.pi)
        self.speed = random.uniform(8 * scale, 15 * scale)
        self.turn_speed = random.uniform(0.5, 1.5)
        self.alpha = 0
        self.max_alpha = random.uniform(40, 90)
        self.size = random.uniform(3 * scale, 6 * scale)
        self.lifecycle = 0 # 0 = fading in, 1 = fading out
        self.color = random.choice([(90, 120, 220), (100, 180, 255), (80, 100, 200)])
        
    def update(self, dt):
        # Swirling, organic movement
        self.angle += self.turn_speed * dt
        self.x += math.cos(self.angle) * self.speed * dt
        self.y += math.sin(self.angle) * self.speed * dt

        if self.lifecycle == 0: # Fading in
            self.alpha = min(self.max_alpha, self.alpha + 40 * dt)
            if self.alpha >= self.max_alpha:
                self.lifecycle = 1
        else: # Fading out
            self.alpha = max(0, self.alpha - 15 * dt)

        # Keep particles within bounds
        self.x = max(self.rect.left, min(self.x, self.rect.right))
        self.y = max(self.rect.top, min(self.y, self.rect.bottom))

    def draw(self, surface):
        if self.alpha > 0:
            temp_surf = pygame.Surface((self.size * 2, self.size * 2), pygame.SRCALPHA)
            pygame.draw.circle(temp_surf, (*self.color, int(self.alpha)), (self.size, self.size), self.size)
            surface.blit(temp_surf, (self.x - self.size, self.y - self.size), special_flags=pygame.BLEND_RGBA_ADD)

class _ElectricArc:
    """A flash of lightning in the boss UI."""
    def __init__(self, rect, scale):
        self.rect = rect
        self.scale = scale
        self.lifetime = random.uniform(0.1, 0.25)
        self.points = self._generate_points()
        self.alpha = 255
        self.color = (180, 220, 255)

    def _generate_points(self):
        points = []
        start_y = random.uniform(self.rect.top, self.rect.bottom)
        end_y = random.uniform(self.rect.top, self.rect.bottom)
        start_pt = pygame.Vector2(self.rect.left, start_y)
        end_pt = pygame.Vector2(self.rect.right, end_y)
        points.append(start_pt)

        num_segments = random.randint(3, 5)
        for i in range(1, num_segments):
            progress = i / num_segments
            base_point = start_pt.lerp(end_pt, progress)
            offset = random.uniform(-15 * self.scale, 15 * self.scale)
            points.append(pygame.Vector2(base_point.x, base_point.y + offset))
        
        points.append(end_pt)
        return points

    def update(self, dt):
        self.lifetime -= dt
        self.alpha = max(0, 255 * (self.lifetime / 0.25))

    def draw(self, surface):
        if self.lifetime > 0:
            pygame.draw.lines(surface, (*self.color, self.alpha), False, self.points, int(2 * self.scale))

def draw_boss_score_ui(surface, ui_colors, alpha):
    """Draws a dedicated, majestic UI for boss battles with ornate details and particle effects."""
    global boss_name_rect, boss_hp_text_rect

    # Initialize particles/arcs if they don't exist
    if not hasattr(draw_boss_score_ui, 'particles'):
        draw_boss_score_ui.particles = []
        draw_boss_score_ui.arcs = []
        draw_boss_score_ui.arc_timer = 0

    # --- 1. SCALING ---
    scale_name = options.game_settings.get('text_scale', 'Medium')
    scale = options.TEXT_SCALES.get(scale_name, 1.25)
    container_w = int(config.VIRTUAL_WIDTH * 0.65 * scale)
    container_h = int(150 * scale)
    container_rect = pygame.Rect(0, 45, container_w, container_h)
    container_rect.centerx = config.VIRTUAL_WIDTH / 2

    padding = int(15 * scale)
    border_thickness = int(5 * scale)
    stat_box_w, stat_box_h = int(220 * scale), int(50 * scale)
    stat_box_radius = int(14 * scale)

    # --- 2. EFFECTS MANAGEMENT (Haze & Arcs) ---
    dt = 1 / 60.0  # Assume 60fps

    # Haze Particles
    if len(draw_boss_score_ui.particles) < int(50 * scale):
        draw_boss_score_ui.particles.append(_HazeParticle(container_rect, scale))
    for p in draw_boss_score_ui.particles[:]:
        p.update(dt)
        if p.alpha <= 0 and p.lifecycle == 1:
            draw_boss_score_ui.particles.remove(p)

    # Electric Arcs
    draw_boss_score_ui.arc_timer -= dt
    if draw_boss_score_ui.arc_timer <= 0:
        draw_boss_score_ui.arcs.append(_ElectricArc(container_rect, scale))
        draw_boss_score_ui.arc_timer = random.uniform(0.5, 2.0)  # New arc every 0.5–2 sec
    for arc in draw_boss_score_ui.arcs[:]:
        arc.update(dt)
        if arc.lifetime <= 0:
            draw_boss_score_ui.arcs.remove(arc)

    # --- 3. DRAWING ---
    ui_surface = pygame.Surface(container_rect.size, pygame.SRCALPHA)

    # Gradient background
    top_color = (45, 35, 75, 240)
    bottom_color = (25, 20, 40, 240)
    for y in range(container_h):
        progress = y / container_h
        color = lerp_color(top_color, bottom_color, progress)
        pygame.draw.line(ui_surface, color, (0, y), (container_w, y))

    # Draw effects
    for p in draw_boss_score_ui.particles:
        p.draw(ui_surface)
    for arc in draw_boss_score_ui.arcs:
        arc_points = [(pt.x - container_rect.x, pt.y - container_rect.y) for pt in arc.points]
        pygame.draw.lines(ui_surface, (*arc.color, arc.alpha), False, arc_points, int(2 * scale))

    # --- 3D Beveled Border ---
    rect = ui_surface.get_rect()
    highlight = (255, 235, 180)
    shadow = (90, 70, 30)
    pygame.draw.rect(ui_surface, shadow, rect.move(border_thickness, border_thickness),
                     border_thickness, border_radius=int(8 * scale))
    pygame.draw.rect(ui_surface, highlight, rect.move(-border_thickness, -border_thickness),
                     border_thickness, border_radius=int(8 * scale))
    pygame.draw.rect(ui_surface, ui_colors['gold'], rect, border_thickness, border_radius=int(8 * scale))

    # --- Stat Boxes ---
    stats_y = container_h - stat_box_h - padding
    total_stats_w = stat_box_w * 2 + padding
    stats_start_x = (container_w - total_stats_w) / 2

    hp_box_rect = pygame.Rect(stats_start_x, stats_y, stat_box_w, stat_box_h)
    turns_box_rect = pygame.Rect(hp_box_rect.right + padding, stats_y, stat_box_w, stat_box_h)
    for r, color in [(hp_box_rect, (100, 150, 255)), (turns_box_rect, (100, 255, 100))]:
        pygame.draw.rect(ui_surface, (10, 5, 15, 180), r, 0, border_radius=stat_box_radius)
        pygame.draw.rect(ui_surface, (0, 0, 0, 100), r, int(2 * scale), border_radius=stat_box_radius)
        pygame.draw.rect(ui_surface, color, r, int(3 * scale), border_radius=stat_box_radius)

    # --- Boss Name ---
    name_y = padding * 1.8
    name_font_size = int(assets.fonts['font'].get_height() * scale)
    name_font = assets.get_font('pixel', name_font_size)
    draw_text_with_shadow(ui_surface, current_boss['name'], name_font, ui_colors['red'],
                          (container_w / 2, name_y), ui_colors['text_shadow'], align="center")

    boss_name_rect = pygame.Rect(container_rect.left, container_rect.top, container_w, container_h / 2)

    # --- Stat Text ---
    stat_font_size = int(assets.fonts['small'].get_height() * scale * 1.2)
    stat_font = assets.get_font('pixel', stat_font_size)
    shadow_color = ui_colors['text_shadow']

    if current_boss['id'] == 'jester':
            hp_label_str, hp_val_str = _t("ui.hp_label", default="HP:"), "???"
    else:
            hp_label_str, hp_val_str = _t("ui.hp_label", default="HP:"), format_large_number(current_boss['hp'])
    label_w, _ = stat_font.size(hp_label_str)
    max_value_width = stat_box_w - label_w - (padding * 2) 
    hp_value_font = get_font_for_number(hp_val_str, stat_font, max_value_width, min_size=12)
    val_w, _ = hp_value_font.size(hp_val_str)
    hp_text_start_x = hp_box_rect.centerx - (label_w + val_w + (padding / 2)) / 2
    draw_text_with_shadow(ui_surface, hp_label_str, stat_font, (180, 220, 255), (hp_text_start_x + label_w/2, hp_box_rect.centery), shadow_color, align="center")
      
    if boss_hp_pixel_anim and boss_hp_pixel_anim.is_active:
         
            relative_center = (hp_text_start_x + label_w + padding/2 + val_w/2, hp_box_rect.centery)
            boss_hp_pixel_anim.position = relative_center
            boss_hp_pixel_anim.draw(ui_surface)
    else:
            
            draw_text_with_shadow(ui_surface, hp_val_str, hp_value_font, ui_colors['red'], (hp_text_start_x + label_w + padding/2 + val_w/2, hp_box_rect.centery), shadow_color, align="center")
        
    turns_label_str, turns_val_str = _t("ui.turns_label", default="Turns:"), str(current_boss['turns_left'])
    label_w, _ = stat_font.size(turns_label_str)
    val_w, _ = stat_font.size(turns_val_str)
    turns_text_start_x = turns_box_rect.centerx - (label_w + val_w + padding / 2) / 2

    draw_text_with_shadow(ui_surface, turns_label_str, stat_font, (180, 255, 180),
                          (turns_text_start_x + label_w / 2, turns_box_rect.centery),
                          shadow_color, align="center")
    draw_text_with_shadow(ui_surface, turns_val_str, stat_font, ui_colors['red'],
                          (turns_text_start_x + label_w + padding / 2 + val_w / 2, turns_box_rect.centery),
                          shadow_color, align="center")

    boss_hp_text_rect = hp_box_rect.move(container_rect.topleft)

    # --- Final Blit ---
    surface.blit(ui_surface, container_rect.topleft)

def draw_standard_score_ui(surface, ui_colors, alpha):
    """Draws the normal score and last product UI when not in a boss fight."""
    global score_text_rect, last_product_text_rect, boss_name_rect, boss_hp_text_rect

    reel_height = 44
    display_height = 90
    # --- MODIFIED: Dynamic width based on screen size ---
    # Scales to 40% of the virtual width, with a minimum of 450px.
    display_width = max(450, int(config.VIRTUAL_WIDTH * 0.40))
    
    container_rect = pygame.Rect(0, reel_height + 2, display_width, display_height)
    container_rect.centerx = config.VIRTUAL_WIDTH / 2
    
    bg_color = (25, 20, 30, 220)
    border_color = (15, 10, 20)
    frame_color = ui_colors['gold']
    label_color = ui_colors['text']
    shadow_color = ui_colors['text_shadow']

    pygame.draw.rect(surface, bg_color, container_rect)
    pygame.draw.line(surface, frame_color, container_rect.bottomleft, container_rect.bottomright, 2)
    pygame.draw.line(surface, frame_color, container_rect.topleft, container_rect.bottomleft, 2)
    pygame.draw.line(surface, frame_color, container_rect.topright, container_rect.bottomright, 2)

    padding = 8
    font_name = 'readable' if options.game_settings.get('readability_mode', False) else 'pixel'
    FONT_SMALL = assets.get_font(font_name, assets.fonts['font'].get_height() - 3)
    SMALL_FONT_SMALLER = assets.get_font(font_name, assets.fonts['small'].get_height() - 3)
    
    boss_name_rect, boss_hp_text_rect = None, None # Not in a boss fight

    if options.game_settings.get('scoring_operation', 'multiply') == 'add':
        # --- ADDITION MODE: Only draw one centered row for Score ---
        row_height = (container_rect.height - padding * 2)
        label_width = int(display_width * 0.35)
        value_width = container_rect.width - label_width - (padding * 3)

        row1_rect = pygame.Rect(container_rect.x + padding, container_rect.y + padding, container_rect.width - padding*2, row_height)
        
        score_label_rect = pygame.Rect(row1_rect.x, row1_rect.y, label_width, row1_rect.height)
        score_value_rect = pygame.Rect(score_label_rect.right + padding, row1_rect.y, value_width, row1_rect.height)
        
        score_text_rect = score_value_rect
        last_product_text_rect = None # No last product rect

        pygame.draw.rect(surface, border_color, score_value_rect)
        pygame.draw.rect(surface, frame_color, score_value_rect, 1)

        draw_text_with_shadow(surface, _t('ui.score_text'), FONT_SMALL, label_color, score_label_rect.center, shadow_color, align="center", alpha=alpha)
        # (Do not draw Last Product label)

    else:
        # --- MULTIPLICATION MODE: Draw both rows as normal ---
        row_height = (container_rect.height - padding * 3) // 2
        label_width = int(display_width * 0.35)
        value_width = container_rect.width - label_width - (padding * 3)

        row1_rect = pygame.Rect(container_rect.x + padding, container_rect.y + padding, container_rect.width - padding*2, row_height)
        row2_rect = pygame.Rect(container_rect.x + padding, row1_rect.bottom + padding, container_rect.width - padding*2, row_height)
        
        score_label_rect = pygame.Rect(row1_rect.x, row1_rect.y, label_width, row1_rect.height)
        score_value_rect = pygame.Rect(score_label_rect.right + padding, row1_rect.y, value_width, row1_rect.height)
        last_prod_label_rect = pygame.Rect(row2_rect.x, row2_rect.y, label_width, row2_rect.height)
        last_prod_value_rect = pygame.Rect(last_prod_label_rect.right + padding, row2_rect.y, value_width, row2_rect.height)
        
        score_text_rect = score_value_rect
        last_product_text_rect = last_prod_value_rect

        pygame.draw.rect(surface, border_color, score_value_rect)
        pygame.draw.rect(surface, frame_color, score_value_rect, 1)
        pygame.draw.rect(surface, border_color, last_prod_value_rect)
        pygame.draw.rect(surface, frame_color, last_prod_value_rect, 1)

        draw_text_with_shadow(surface, _t('ui.score_text'), FONT_SMALL, label_color, score_label_rect.center, shadow_color, align="center", alpha=alpha)
        draw_text_with_shadow(surface, _t('ui.last_product'), SMALL_FONT_SMALLER, label_color, last_prod_label_rect.center, shadow_color, align="center", alpha=alpha)

    # --- This drawing logic below works for both modes ---

    if not (score_pixel_anim and score_pixel_anim.is_active):
        score_to_display = score
        if 'lords_greed' in active_debuffs: score_to_display = int(score * 1.10)
        score_color = ui_colors['purple'] if 'lords_greed' in active_debuffs else (ui_colors['green'] if scoring_phase_state == 'blinking' else label_color)
        score_str = f"{fortiori_prefix}{format_large_number(score_to_display)}"
        
        score_font = get_font_for_number(score_str, FONT_SMALL, score_value_rect.width - 15)
        draw_text_with_shadow(surface, score_str, score_font, score_color, score_value_rect.center, shadow_color, align="center", alpha=alpha)

    # Conditionally draw last_product value
    if options.game_settings.get('scoring_operation', 'multiply') == 'multiply':
        if last_product > 0 and not (last_prod_pixel_anim and last_prod_pixel_anim.is_active):
            last_prod_str = format_large_number(last_product)
            # Need to make sure last_prod_value_rect exists
            if last_prod_value_rect:
                last_prod_font = get_font_for_number(last_prod_str, SMALL_FONT_SMALLER, last_prod_value_rect.width - 15)
                draw_text_with_shadow(surface, last_prod_str, last_prod_font, label_color, last_prod_value_rect.center, shadow_color, align="center", alpha=alpha)

def draw_info_display(surface, ui_colors, alpha):
    """
    Draws the main gameplay information display, switching between boss and standard UI.
    """
    
    if current_boss and not (boss_intro_animation and boss_intro_animation.is_active):
        draw_boss_score_ui(surface, ui_colors, alpha)
    else:
        draw_standard_score_ui(surface, ui_colors, alpha)

# In game.py

def draw(surface, dt, scaled_mouse_pos):
    global game_over, you_won, split_text_rect, score_text_rect, last_product_text_rect, boss_name_rect, boss_hp_text_rect, scoring_phase_state, modifier_animations, score_transition_animation, mixed_styles, screenshot_mode_active, copy_stats_btn, screenshot_mode_btn, _render_buffer
    
    draw_target_surface = surface
    theme = options.THEME_DATA.get(options.game_settings['active_theme'], options.THEME_DATA['Royal'])
    ui_colors = theme['ui']

    # --- HELPER: DETERMINE GAME CONTEXT STRINGS ---
    if active_challenge_id and hasattr(options, 'CHALLENGES_DATA'):
        mode_name = _t('ui.challenge', name=options.CHALLENGES_DATA[active_challenge_id]['name'])
    elif endless_mode:
        mode_name = _t('ui.endless_mode', default="Endless Mode")
    elif is_chill_mode:
        mode_name = _t('ui.chill_mode', default="Chill Mode")
    elif game_map and not any(e.get('type') == mg.BOSS for e in game_map):
        mode_name = _t('ui.bossless_run', default="Boss-less Run")
    else:
        mode_name = _t('ui.normal_run', default="Normal Run")

    current_theme_name = _t(f"play_styles.{options.game_settings.get('active_theme', 'Royal').replace(' ', '_').lower()}", default=options.game_settings.get('active_theme', 'Royal'))
    theme_display = _t('ui.theme_label', theme=current_theme_name)

    op_setting = options.game_settings.get('scoring_operation', 'multiply')
    op_display = _t('ui.operation_label', op=op_setting.capitalize())

    meta_info_str = f"{mode_name}  |  {theme_display}  |  {op_display}"

    # --- 1. POST CARD / HIDE UI MODE (SCREENSHOT) ---
    if screenshot_mode_active:
        if sky_background: sky_background.draw(surface, score)
        
        # Header - Large Title
        draw_text_with_shadow(surface, _t("ui.fortiori_title", default="FORTIORI"), assets.fonts['extra_large'], ui_colors['gold'], 
                              (config.VIRTUAL_WIDTH / 2, 80), ui_colors['text_shadow'], align="center")
        
        # Sub-Header
        draw_text_with_shadow(surface, meta_info_str, assets.fonts['small'], ui_colors['text'], 
                              (config.VIRTUAL_WIDTH / 2, 160), ui_colors['text_shadow'], align="center")

        # Stats "Post Card" Body
        body_y = 300 
        line_height = 55
        
        # Large Final Score
        score_str = f"Final Score: {fortiori_prefix}{format_large_number(score)}"
        draw_text_with_shadow(surface, score_str, assets.fonts['large'], ui_colors['text'], 
                              (config.VIRTUAL_WIDTH / 2, body_y), ui_colors['text_shadow'], align="center")
        
        # Basic Stats Row
        body_y += line_height + 10
        stats_row = f"Turns Survived: {turn_count}  |  Cards Gained: {cards_gained}"
        draw_text_with_shadow(surface, stats_row, assets.fonts['font'], ui_colors['text'], 
                              (config.VIRTUAL_WIDTH / 2, body_y), ui_colors['text_shadow'], align="center")

        # Run History Section
        body_y += line_height + 40
        history_font = assets.fonts['small']
        
        # --- CHANGED: Use Counts Only ---
        boss_count = len(defeated_bosses)
        buff_count = len(buffs_used_this_run)
        debuff_count = len([e for e in effects_history if e['type'] == 'debuff'])

        history_items = [
            (f"Bosses Slain: {boss_count}", ui_colors['purple']),
            (f"Buffs Utilized: {buff_count}", ui_colors['green']),
            (f"Debuffs Endured: {debuff_count}", ui_colors['red'])
        ]

        for text, color in history_items:
            draw_text_with_shadow(surface, text, history_font, color, 
                                  (config.VIRTUAL_WIDTH / 2, body_y), ui_colors['text_shadow'], align="center")
            body_y += 35 
        return

    # --- MAIN GAME LOOP DRAWING ---
    screen_offset = screen_shake.update(dt) if screen_shake and screen_shake.is_active else (0, 0)
    
    # --- OPTIMIZED: Reuse _render_buffer ---
    target_size = surface.get_size()
    if _render_buffer is None or _render_buffer.get_size() != target_size:
        _render_buffer = pygame.Surface(target_size, pygame.SRCALPHA)
    else:
        _render_buffer.fill((0, 0, 0, 0))
        
    temp_surface = _render_buffer
    
    if show_buff_inventory:
        mouse_pressed = pygame.mouse.get_pressed()
        update_buff_inventory_hold_state(scaled_mouse_pos, mouse_pressed)

    if is_chill_mode and turn_count == 45 and assets.mungo_bg: temp_surface.blit(assets.mungo_bg, (0, 0))
    elif sky_background and not (boss_intro_animation and boss_intro_animation.is_active): 
        sky_background.draw(temp_surface, score)

    ui_alpha = 255; cards_alpha = 255
    is_overlay_active = show_buff_selection or show_buff_inventory or ingame_menu_open or show_debuff_popup or show_effects_history or show_boss_outcome_popup or show_help_popup or show_modifier_list
    if is_overlay_active: ui_alpha, cards_alpha = 50, 50

    for card in get_all_cards():
        if card.pop_in_animation.is_active: card.pop_in_animation.draw_particles(temp_surface)
    
    if not (silhouette_generation_animation and silhouette_generation_animation.is_active):
        for card in cards:
            card.draw(temp_surface, sky_background, alpha_override=cards_alpha)
        
        splits_panel.set_value(split)
        turn_panel.set_value(turn_count)
        turn_panel.rect.bottomright = (config.VIRTUAL_WIDTH, config.VIRTUAL_HEIGHT)
        splits_panel.rect.bottomright = (turn_panel.rect.left, config.VIRTUAL_HEIGHT)
    
        if not (current_play_style == 'Jungle' or 'Jungle' in mixed_styles):
            coins_panel.set_value(coins)
            coins_panel.rect.bottomright = (splits_panel.rect.left, config.VIRTUAL_HEIGHT)
            coins_panel.draw(temp_surface, dt)

        splits_panel.draw(temp_surface, dt)
        turn_panel.draw(temp_surface, dt)

    if not hide_map_ui:
        map_icon_rects = mg.draw_map_timeline(temp_surface, ui_alpha, dt, current_map_index, game_map, map_scroll_offset, map_timeline_anim_timer)
    
    draw_info_display(temp_surface, ui_colors, ui_alpha)

    if dating_mode_active and dating_score_threshold > 0:
        target_font = assets.fonts.get('small', pygame.font.SysFont('Arial', 18))
        
        # Calculate how close the player is
        progress = min(1.0, score / dating_score_threshold)
        color = (255, 215, 0) if progress >= 1.0 else (200, 200, 200)
        
        target_str = f"Target: {format_large_number(dating_score_threshold)}"
        status_str = "GOAL REACHED!" if progress >= 1.0 else "To Impress Iori..."
        
        # Render with shadow, positioned lower to avoid map obstruction
        draw_text_with_shadow(temp_surface, target_str, target_font, color, 
                             (config.VIRTUAL_WIDTH - 20, 120), (0,0,0), align="topright")
        draw_text_with_shadow(temp_surface, status_str, assets.fonts['tiny'], (255, 255, 255), 
                             (config.VIRTUAL_WIDTH - 20, 150), (0,0,0), align="topright")

        # INSTANT WIN CHECK FOR DATING MODE
        if score >= dating_score_threshold and not you_won:
             # Trigger instant win
             you_won = True
             game_over = True
             
             # Delete save to free memory/prevent resume cheating
             try:
                 if os.path.exists('dating_run.json'):
                     os.remove('dating_run.json')
                     print("Dating run save deleted (Instant Win).")
             except:
                 pass
             
             # Force fade out for smooth transition back to visual novel
             # We can reuse an existing fade animation or just let main.py handle the game_over state
             # For now, setting game_over=True will trigger the exit in main.py loop eventually
             # but we want it 'instant'.
             # main.py checks 'if game.game_over: return result'
             pass
    
    if score_pixel_anim and score_pixel_anim.is_active and score_text_rect:
        score_pixel_anim.position = score_text_rect.center
        score_pixel_anim.draw(temp_surface)
    if options.game_settings.get('scoring_operation', 'multiply') == 'multiply':
        if last_prod_pixel_anim and last_prod_pixel_anim.is_active and last_product_text_rect:
            last_prod_pixel_anim.position = last_product_text_rect.center
            last_prod_pixel_anim.draw(temp_surface)
        
    is_paused = animation_active or ingame_menu_open or scoring_phase_state != 'idle' or (scoring_animation and scoring_animation.is_active) or (score_update_animation and score_update_animation.is_active) or card_info_popup or (intro_animation and intro_animation.is_active) or show_buff_selection or show_buff_inventory or show_debuff_popup or show_effects_history or show_boss_outcome_popup or (boss_intro_animation and boss_intro_animation.is_active) or (silhouette_generation_animation and silhouette_generation_animation.is_active) or (tutorial_manager and tutorial_manager.is_active and tutorial_manager.steps[tutorial_manager.current_step_index]['id'] != 'waiting_for_event') or (score_transition_animation and score_transition_animation.is_active) or show_modifier_list

    if not (intro_animation and intro_animation.is_active) and not (silhouette_generation_animation and silhouette_generation_animation.is_active):
        if options.game_settings.get('scoring_operation', 'multiply') == 'add':
            multiply_btn.set_text(_t('ui.add'))
        else:
            multiply_btn.set_text(_t('ui.multiply'))
        multiply_btn.draw(temp_surface, dt, alpha_override=ui_alpha, disabled=is_paused)
        buffs_btn.text = f"Buffs ({len(buff_inventory)})"
        buffs_btn.draw(temp_surface, dt, alpha_override=ui_alpha, disabled=is_paused or not buff_inventory)
        ingame_menu_toggle_button.draw(temp_surface, dt, alpha_override=ui_alpha, disabled=is_paused)
        effects_history_btn.draw(temp_surface, dt, alpha_override=ui_alpha, disabled=is_paused)

    surface.blit(temp_surface, screen_offset)
    
    if score_transition_animation and score_transition_animation.is_active: score_transition_animation.draw(surface)
    if scoring_animation and scoring_animation.is_active: scoring_animation.draw(surface)
    if score_update_animation and score_update_animation.is_active: score_update_animation.draw(surface, new_score=score)
    if score_travel_animation and score_travel_animation.is_active: score_travel_animation.draw(surface)
    if boss_intro_animation and boss_intro_animation.is_active: boss_intro_animation.draw(surface)
    if show_jumper_debuff_choice: draw_jumper_debuff_choice(surface, dt)
    if fire_system: fire_system.draw(surface)
    for anim in modifier_animations: anim.draw(surface)
    if show_modifier_list: draw_modifier_list(surface, dt)
    if show_shop: draw_shop(surface, dt)
    if show_buff_selection: draw_buff_selection(surface, dt)
    if show_buff_inventory: draw_buff_inventory(surface, dt, scaled_mouse_pos)
    if show_debuff_popup: draw_debuff_popup(surface, dt)
    if show_effects_history: draw_effects_history(surface, dt)
    if show_boss_outcome_popup: draw_boss_outcome_popup(surface, dt)

    # --- 2. GAME OVER / WIN SCREEN ---
    if game_over or you_won:
        overlay = pygame.Surface((config.VIRTUAL_WIDTH, config.VIRTUAL_HEIGHT), pygame.SRCALPHA)
        overlay.fill(ui_colors.get('dark_bg', (20,22,30,220)))
        surface.blit(overlay, (0, 0))
        
        if dating_mode_active:
            # --- DATING MODE SPECIFIC UI ---
            msg = "Success!" if you_won else "Date Lost..."
            color = ui_colors['green'] if you_won else ui_colors['red']
            
            title_y = 140
            draw_text_with_shadow(surface, msg, assets.fonts['large'], color, 
                                  (config.VIRTUAL_WIDTH / 2, title_y), ui_colors['text_shadow'], align="center")
            
            stats_y = 260
            draw_text_with_shadow(surface, f"Score: {fortiori_prefix}{format_large_number(score)}", 
                                  assets.fonts['font'], ui_colors['gold'], (config.VIRTUAL_WIDTH / 2, stats_y), ui_colors['text_shadow'], align="center")
            
            stats_y += 60
            draw_text_with_shadow(surface, f"Score to Impress: {format_large_number(dating_score_threshold)}", 
                                  assets.fonts['small'], ui_colors['text'], (config.VIRTUAL_WIDTH / 2, stats_y), ui_colors['text_shadow'], align="center")
            
            # Position and draw the continue button
            dating_continue_btn.rect.center = (config.VIRTUAL_WIDTH / 2, config.VIRTUAL_HEIGHT - 120)
            dating_continue_btn.draw(surface, dt)
            
        else:
            # --- ORIGINAL GAME OVER UI ---
            if game_over and game_over_message: msg, color = (game_over_message, ui_colors['red'])
            else: msg, color = ("Victory!", ui_colors['green']) if you_won else ("Game Over!", ui_colors['red'])
            if not (score_update_animation and score_update_animation.is_active):
            # 1. Main Title
             title_y = 140
             draw_text_with_shadow(surface, msg, assets.fonts['large'], color, 
                                  (config.VIRTUAL_WIDTH / 2, title_y), ui_colors['text_shadow'], align="center")
            
            

            # 3. Center Statistics
             stats_y = 260
             draw_text_with_shadow(surface, f"Score: {fortiori_prefix}{format_large_number(score)}", 
                                  assets.fonts['font'], ui_colors['gold'], (config.VIRTUAL_WIDTH / 2, stats_y), ui_colors['text_shadow'], align="center")
            
             stats_y += 60
             draw_text_with_shadow(surface, f"Turns: {turn_count}  |  Cards Gained: {cards_gained}", 
                                  assets.fonts['small'], ui_colors['text'], (config.VIRTUAL_WIDTH / 2, stats_y), ui_colors['text_shadow'], align="center")

            # 4. History Lists
            # --- CHANGED: Use Counts Only (No Names) ---
             boss_count = len(defeated_bosses)
             buff_count = len(buffs_used_this_run)
             debuff_count = len([e for e in effects_history if e['type'] == 'debuff'])

             stats_y += 50
             history_font = assets.fonts['small']
            
            # Draw Boss Count
             draw_text_with_shadow(surface, f"Bosses Slain: {boss_count}", history_font, ui_colors['purple'], 
                                  (config.VIRTUAL_WIDTH / 2, stats_y), ui_colors['text_shadow'], align="center")
             stats_y += 35
            
            # Draw Buff Count
             draw_text_with_shadow(surface, f"Buffs Utilized: {buff_count}", history_font, ui_colors['green'], 
                                  (config.VIRTUAL_WIDTH / 2, stats_y), ui_colors['text_shadow'], align="center")
             stats_y += 35

            # Draw Debuff Count
             draw_text_with_shadow(surface, f"Debuffs Endured: {debuff_count}", history_font, ui_colors['red'], 
                                  (config.VIRTUAL_WIDTH / 2, stats_y), ui_colors['text_shadow'], align="center")
             stats_y += 35

            # Buttons
             screenshot_mode_btn.rect.center = (config.VIRTUAL_WIDTH / 2, config.VIRTUAL_HEIGHT - 220)
             screenshot_mode_btn.draw(surface, dt)

             if you_won:
                win_screen_buttons['main_menu'].rect.center = (config.VIRTUAL_WIDTH / 2 - 130, config.VIRTUAL_HEIGHT - 120)
                win_screen_buttons['endless'].rect.center = (config.VIRTUAL_WIDTH / 2 + 130, config.VIRTUAL_HEIGHT - 120)
                win_screen_buttons['main_menu'].draw(surface, dt)
                win_screen_buttons['endless'].draw(surface, dt)
             else:
                game_over_menu_button.rect.center = (config.VIRTUAL_WIDTH / 2, config.VIRTUAL_HEIGHT - 120)
                game_over_menu_button.draw(surface, dt)
                watch_ad_button.rect.center = (config.VIRTUAL_WIDTH / 2, config.VIRTUAL_HEIGHT - 200)
                watch_ad_button.draw(surface, dt)

    if not game_over and not you_won and not is_inspect_mode:
        inspect_button.draw(surface, dt)
    
    if card_info_popup: draw_card_info_popup(surface, card_info_popup, scaled_mouse_pos)
    if ingame_menu_open: draw_ingame_menu(surface, dt)
    if show_help_popup: draw_help_popup(surface, dt)
    if hovered_map_event_info: draw_tooltip(surface, hovered_map_event_info['text'], scaled_mouse_pos, width=hovered_map_event_info.get('width', 400))
    elif hovered_boss_name and current_boss: draw_tooltip(surface, current_boss['description'].split("Victory:")[0].strip(), scaled_mouse_pos, width=400)
    elif hovered_split_text: draw_tooltip(surface, _t("ui.hold_to_split", default="Hold a card to split it"), scaled_mouse_pos)
    elif show_card_tooltip and hovered_card and not holding_card and not card_info_popup: draw_tooltip(surface, _t("ui.rmb_to_learn_more", default="Click [RMB] to learn more"), scaled_mouse_pos, width=250)
    elif hovered_score_text: draw_tooltip(surface, _t("ui.score_tooltip", default="This is your current score. Don't let your next product be less than this!"), scaled_mouse_pos)
    elif hovered_last_product_text: draw_tooltip(surface, _t("ui.last_product_tooltip", default="This was the value of your last multiplication."), scaled_mouse_pos)
    elif hovered_info_panel_text: draw_tooltip(surface, hovered_info_panel_text, scaled_mouse_pos)
    if tutorial_manager and tutorial_manager.is_active: tutorial_manager.draw(surface)
    if is_zoomed and 'jumper_win' in permanent_buffs:
        zoom_level = 2.0
        zoomed_surface = pygame.transform.scale(surface, (int(config.VIRTUAL_WIDTH * zoom_level), int(config.VIRTUAL_HEIGHT * zoom_level)))
        view_x = zoom_target[0] * zoom_level - (config.VIRTUAL_WIDTH / 2)
        view_y = zoom_target[1] * zoom_level - (config.VIRTUAL_HEIGHT / 2)
        view_x = max(0, min(view_x, config.VIRTUAL_WIDTH * (zoom_level - 1)))
        view_y = max(0, min(view_y, config.VIRTUAL_HEIGHT * (zoom_level - 1)))
        surface.blit(zoomed_surface, (0,0), area=pygame.Rect(view_x, view_y, config.VIRTUAL_WIDTH, config.VIRTUAL_HEIGHT))

def draw_jumper_debuff_choice(surface, dt):
    """Draws the 3 debuff choices for the Jumper boss."""
    
    theme = options.THEME_DATA.get(options.game_settings['active_theme'], options.THEME_DATA['Royal'])
    ui_colors = theme['ui']

    overlay = pygame.Surface((config.VIRTUAL_WIDTH, config.VIRTUAL_HEIGHT), pygame.SRCALPHA)
    overlay.fill(ui_colors.get('dark_bg', (20, 22, 30, 220)))
    surface.blit(overlay, (0, 0))
    
    draw_text_with_shadow(surface, _t("ui.choose_debuff", default="Choose a Debuff"), assets.fonts['large'], ui_colors['red'], (config.VIRTUAL_WIDTH / 2, 80), ui_colors['text_shadow'], align="center")

    card_fonts = {'title': assets.fonts['small'], 'desc': assets.fonts['tiny']}
    
    # Iterate over the buttons that were created by the boss logic
    for i, btn in enumerate(jumper_choice_buttons):
        if i >= len(jumper_debuff_choices):
            continue # Safety check
            
        debuff_id = jumper_debuff_choices[i]
        debuff_info = db.DEBUFF_DATA.get(debuff_id, {})
        
        card_w, card_h = btn.rect.width, btn.rect.height
        art_size = (int(card_w * 0.6), int(card_w * 0.6))
        artwork = db.get_artwork(debuff_id, art_size)
        
        
        target_hover = 1.0 if btn.is_hovered else 0.0
        hover_speed = 0.25 if target_hover > btn.hover_intensity else 0.20
        btn.hover_intensity += (target_hover - btn.hover_intensity) * hover_speed
        btn.hover_intensity = max(0.0, min(1.0, btn.hover_intensity))
        
        target_press = 1.0 if btn.is_pressed else 0.0
        btn.press_intensity += (target_press - btn.press_intensity) * 0.3
        btn.press_intensity = max(0.0, min(1.0, btn.press_intensity))
        
        # 2. Create the card surface (this is new every frame, which is fine)
        card_surface = pygame.Surface((card_w, card_h), pygame.SRCALPHA)
        
        draw_pretty_style_card(
            card_surface, card_surface.get_rect(),
            debuff_info.get('name', 'Unknown'),
            debuff_info.get('description', ''),
            artwork, ui_colors, card_fonts
        )
        
        # 3. Apply hover/press transforms, just like draw_buff_selection
        hover_intensity = btn.hover_intensity
        press_intensity = btn.press_intensity
        
        idle_timer = pygame.time.get_ticks() / 1000.0 + i * 1.5
        idle_x = math.sin(idle_timer * 0.4) * 1.5
        idle_y = math.cos(idle_timer * 0.6) * 1.0
        
        lerp_factor = 1.0 - hover_intensity
        final_x_offset = idle_x * lerp_factor
        final_y_offset = (idle_y * lerp_factor) - (15 * hover_intensity) + (4 * press_intensity)
        final_scale = 1.0 + (0.05 * hover_intensity) - (0.02 * press_intensity)

        final_w = int(card_w * final_scale)
        final_h = int(card_h * final_scale)
        
        # 4. Scale the card surface
        if abs(final_scale - 1.0) < 0.001:
            transformed_surface = card_surface
        else:
            if final_w > 0 and final_h > 0:
                try:
                    transformed_surface = pygame.transform.smoothscale(card_surface, (final_w, final_h))
                except (ValueError, pygame.error):
                    transformed_surface = card_surface
            else:
                transformed_surface = card_surface

        # 5. Blit the final, transformed card to the screen
        card_rect = btn.rect 
        final_rect = transformed_surface.get_rect(center=card_rect.center)
        final_rect.x += final_x_offset
        final_rect.y += final_y_offset
        surface.blit(transformed_surface, final_rect)
        
def draw_text_outlined(surface, text, font, color, outline_color, pos, center=False):
    """Renders text with a simple 1px outline."""
    text_surf = font.render(text, True, color)
    outline_surf = font.render(text, True, outline_color)

    text_rect = text_surf.get_rect()
    if center:
        text_rect.center = pos
    else:
        text_rect.topleft = pos

    surface.blit(outline_surf, (text_rect.x - 1, text_rect.y))
    surface.blit(outline_surf, (text_rect.x + 1, text_rect.y))
    surface.blit(outline_surf, (text_rect.x, text_rect.y - 1))
    surface.blit(outline_surf, (text_rect.x, text_rect.y + 1))
    
    surface.blit(text_surf, text_rect)

def draw_buff_selection(surface, dt):
    global buff_choice_surfaces, buff_choice_shatter_particles
    
    # Update animation
    buff_selection_anim.update(dt)
    
    # Create the popup surface first
    popup_surface = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    
    theme = options.THEME_DATA.get(options.game_settings['active_theme'], options.THEME_DATA['Royal'])
    ui_colors = theme['ui']

    overlay = pygame.Surface((config.VIRTUAL_WIDTH, config.VIRTUAL_HEIGHT), pygame.SRCALPHA)
    overlay.fill(ui_colors.get('dark_bg', (20, 22, 30, 220)))
    popup_surface.blit(overlay, (0, 0))
    
    draw_text_with_shadow(popup_surface, "Choose a Buff", assets.fonts['font'], ui_colors['text'], (config.VIRTUAL_WIDTH / 2, 80), ui_colors['text_shadow'], align="center")
    
    # Add instruction text
    draw_text_with_shadow(popup_surface, "Hold [LMB] to claim.", assets.fonts['small'],
                         ui_colors['text'], (config.VIRTUAL_WIDTH / 2, 130),
                         ui_colors['text_shadow'], align="center")
    
    # Calculate hold progress for the held button
    current_progress = 0.0
    held_button_index = held_buff_choice_info.get('button_index')
    if held_button_index is not None and 'start_time' in held_buff_choice_info:
        # --- MODIFICATION: Changed duration to 1 second ---
        HOLD_DURATION_MS = 1000
        # --- END MODIFICATION ---
        elapsed_time = pygame.time.get_ticks() - held_buff_choice_info['start_time']
        current_progress = min(1.0, elapsed_time / HOLD_DURATION_MS)
    
    # Draw shatter particles if shattering
    if held_buff_choice_info.get('is_shattering'):
        for p in buff_choice_shatter_particles:
            p.draw(popup_surface)
    
    for i, btn in enumerate(buff_choice_buttons):
        if i >= len(buff_choice_surfaces): continue
        
        # Skip drawing the card that's shattering
        if held_buff_choice_info.get('is_shattering') and i == held_button_index:
            continue

        pre_rendered_card = buff_choice_surfaces[i]
        card_w, card_h = pre_rendered_card.get_size()
        
        hover_intensity = btn.hover_intensity
        press_intensity = btn.press_intensity
        
        idle_timer = pygame.time.get_ticks() / 1000.0 + i * 1.5
        idle_x = math.sin(idle_timer * 0.4) * 1.5
        idle_y = math.cos(idle_timer * 0.6) * 1.0
        
        lerp_factor = 1.0 - hover_intensity
        final_x_offset = idle_x * lerp_factor
        final_y_offset = (idle_y * lerp_factor) - (15 * hover_intensity) + (4 * press_intensity)
        final_scale = 1.0 + (0.05 * hover_intensity) - (0.02 * press_intensity)

        # Add shake effect if being held
        shake_x, shake_y = 0, 0
        if i == held_button_index and current_progress > 0:
            shake_intensity = current_progress * 8
            shake_freq = 30 + current_progress * 20
            shake_time = pygame.time.get_ticks() / 1000.0 * shake_freq
            shake_x = math.sin(shake_time * 2.5) * shake_intensity
            shake_y = math.cos(shake_time * 3.1) * shake_intensity

        final_w = int(card_w * final_scale)
        final_h = int(card_h * final_scale)
        
        if abs(final_scale - 1.0) < 0.001:
            transformed_surface = pre_rendered_card.copy()
        else:
            if final_w > 0 and final_h > 0:
                try:
                    transformed_surface = pygame.transform.smoothscale(pre_rendered_card, (final_w, final_h))
                except (ValueError, pygame.error):
                    transformed_surface = pre_rendered_card.copy()
            else:
                transformed_surface = pre_rendered_card.copy()
        
        # --- REMOVED: Deleted the liquid fill effect ---
        # if i == held_button_index and current_progress > 0:
        #     draw_buff_liquid_on_card(transformed_surface, current_progress, card_id=i)
        # --- END REMOVAL ---

        card_rect = btn.rect 
        final_rect = transformed_surface.get_rect(center=card_rect.center)
        final_rect.x += final_x_offset + shake_x
        final_rect.y += final_y_offset + shake_y
        popup_surface.blit(transformed_surface, final_rect)

    # Apply fade effect
    alpha = buff_selection_anim.get_alpha()
    popup_surface.set_alpha(alpha)
    surface.blit(popup_surface, (0, 0))

class Particle:
    """A simple particle for visual effects like shattering."""
    def __init__(self, pos, vel, life, size, color, gravity=400.0):
        self.pos = pygame.Vector2(pos)
        self.vel = pygame.Vector2(vel)
        self.life = life
        self.max_life = life
        self.size = size
        self.color = color
        self.gravity = gravity

    def update(self, dt):
        self.life -= dt
        self.vel.y += self.gravity * dt
        self.pos += self.vel * dt

    def draw(self, surf):
        if self.life <= 0: return
        progress = self.life / self.max_life
        alpha = max(0, min(255, int(255 * progress)))
        current_size = max(1, int(self.size * progress))
        if alpha > 0:
            pygame.draw.circle(surf, (*self.color, alpha), self.pos, current_size)

# This will hold the particles for the buff shattering effect
buff_shatter_particles = []

# Add this at the top of your file with other globals
buff_progress_states = {}  # Stores {buff_id: progress_value} for each buff

def update_buff_inventory_hold_state(mouse_pos, mouse_pressed):
    """
    Updates the held buff state based on continuous mouse position/button state.
    Call this in your main update loop, not just in event handling.
    """
    global held_buff_info, buff_inventory, buff_inventory_top_card_index
    
    if not show_buff_inventory or not buff_inventory:
        return
    
    if held_buff_info.get('is_shattering'):
        return
    
    card_w, card_h = 300, 420
    top_card_rect = pygame.Rect(0, 0, card_w, card_h)
    top_card_rect.center = (config.VIRTUAL_WIDTH / 2, config.VIRTUAL_HEIGHT / 2)
    is_mouse_over_top_card = top_card_rect.collidepoint(mouse_pos)
    
    # If we're filling but mouse is no longer pressed or not over card, start draining
    if held_buff_info.get('state') == 'filling':
        if not mouse_pressed[0] or not is_mouse_over_top_card:
            held_buff_info['state'] = 'draining'


def draw_buff_inventory(surface, dt, scaled_mouse_pos):
    """Draws an interactive, animated stack of buff cards with hold-to-activate and liquid effects."""
    global buff_shatter_particles, held_buff_info, show_buff_inventory, buff_inventory, buff_progress_states
    theme = options.THEME_DATA[options.game_settings['active_theme']]
    ui_colors = theme['ui']

    overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    overlay.fill(ui_colors.get('dark_bg', (20, 22, 30, 220)))
    surface.blit(overlay, (0, 0))

    draw_text_with_shadow(surface, _t("ui.your_buffs", default="Your Buffs"), assets.fonts['large'], ui_colors['text'],
                         (config.VIRTUAL_WIDTH / 2, 80), ui_colors['text_shadow'], align="center")

    # Handle shattering animation
    if held_buff_info.get('is_shattering', False):
        held_buff_info['shatter_timer'] -= dt

        for p in buff_shatter_particles[:]:
            p.update(dt)
            if p.life <= 0:
                buff_shatter_particles.remove(p)
            else:
                p.draw(surface)

        if held_buff_info['shatter_timer'] <= 0:
            buff_id = held_buff_info.get('id')
            if buff_id:
                bf.apply_buff(buff_id, sys.modules[__name__])
                buffs_used_this_run.add(buff_id)
                if buff_id in buff_inventory:
                    buff_inventory.remove(buff_id)
                if buff_id in buff_progress_states:
                    del buff_progress_states[buff_id]

            held_buff_info.clear()
            show_buff_inventory = False

        buff_inventory_back_button.draw(surface, dt, disabled=True)
        return

    draw_text_with_shadow(surface, _t("ui.hold_lmb_to_activate", default="Hold [LMB] for 1.5s to activate."), assets.fonts['small'],
                         ui_colors['text'], (config.VIRTUAL_WIDTH / 2, 130),
                         ui_colors['text_shadow'], align="center")

    if not buff_inventory:
        draw_text_with_shadow(surface, _t("ui.no_buffs_inventory", default="No buffs in inventory."), assets.fonts['font'],
                             ui_colors['text'], (config.VIRTUAL_WIDTH / 2, config.VIRTUAL_HEIGHT / 2),
                             ui_colors['text_shadow'], align="center")
        buff_inventory_back_button.draw(surface, dt)
        return

    card_w, card_h = 300, 420
    top_card_rect = pygame.Rect(0, 0, card_w, card_h)
    top_card_rect.center = (config.VIRTUAL_WIDTH / 2, config.VIRTUAL_HEIGHT / 2)
    is_hovered = top_card_rect.collidepoint(scaled_mouse_pos) and not held_buff_info.get('is_shattering')

    current_progress = 0.0
    top_buff_id = buff_inventory[buff_inventory_top_card_index]

    if held_buff_info.get('id') == top_buff_id and 'start_time' in held_buff_info:
        mouse_pressed = pygame.mouse.get_pressed()

        if mouse_pressed[0] and is_hovered:
            HOLD_DURATION_MS = 1500
            elapsed_time = pygame.time.get_ticks() - held_buff_info['start_time']
            current_progress = min(1.0, elapsed_time / HOLD_DURATION_MS)

            if current_progress >= 1.0:
                # REMOVED: No longer need to stop a looping sound
                # sound_manager.stop_channel(held_buff_info.get('hold_channel'))
                
                # Activation Sequence
                sound_manager.play_sfx('card_split')
                held_buff_info['is_shattering'] = True
                held_buff_info['shatter_timer'] = 0.5
                buff_shatter_particles.clear()

                # Create shatter particles
                shatter_surf = pygame.Surface((card_w, card_h), pygame.SRCALPHA)
                buff_info = bf.BUFF_DATA.get(top_buff_id, {})
                draw_pretty_style_card(shatter_surf, shatter_surf.get_rect(),
                                       buff_info.get('name'), buff_info.get('description'),
                                       bf.get_artwork(top_buff_id, (int(card_w*0.6), int(card_w*0.6))),
                                       ui_colors, {'title': assets.fonts['small'], 'desc': assets.fonts['tiny']})
                pw, ph = 12, 12
                for y in range(0, card_h, ph):
                    for x in range(0, card_w, pw):
                        pos = (top_card_rect.x + x, top_card_rect.y + y)
                        dx = (pos[0] + pw/2) - top_card_rect.centerx
                        dy = (pos[1] + ph/2) - top_card_rect.centery
                        dist = math.hypot(dx, dy) or 1
                        vel_x = (dx/dist) * random.uniform(80, 150)
                        vel_y = (dy/dist) * random.uniform(80, 150) - 200
                        p = Particle(pos, (vel_x, vel_y), life=random.uniform(1.0, 2.0),
                                   size=random.uniform(6, 10), color=(200, 255, 220), gravity=500)
                        buff_shatter_particles.append(p)

    buff_progress_states[top_buff_id] = current_progress

    # Draw all cards in the stack
    num_buffs = len(buff_inventory)
    draw_order = [(buff_inventory_top_card_index + i) % num_buffs for i in range(num_buffs)]

    if not hasattr(draw_buff_inventory, 'hover_intensity'):
        draw_buff_inventory.hover_intensity = 0.0

    target_hover = 1.0 if is_hovered else 0.0
    draw_buff_inventory.hover_intensity += (target_hover - draw_buff_inventory.hover_intensity) * 0.1

    for i in reversed(draw_order):
        depth = (i - buff_inventory_top_card_index + num_buffs) % num_buffs
        
        buff_id = buff_inventory[i]

        base_pos = pygame.Vector2(config.VIRTUAL_WIDTH / 2, config.VIRTUAL_HEIGHT / 2)
        base_scale = 1.0 - 0.08 * depth
        if depth > 0:
            base_pos.x += 45 * depth
            base_pos.y += 20 * depth

        anim_rot, anim_y_offset, anim_scale = 0, 0, 1.0

        # Scroll animation
        if depth == 0 and buff_inventory_scroll_anim['timer'] > 0:
            anim = buff_inventory_scroll_anim
            progress = 1.0 - (anim['timer'] / anim['duration'])
            bounce = math.sin(progress * math.pi)
            anim_rot = 15 * bounce * anim['direction']
            anim_y_offset = -40 * bounce
            anim_scale = 1.0 + 0.1 * bounce

        # Idle animation
        time = pygame.time.get_ticks() / 1000.0 + i * 2.0
        idle_rot = math.sin(time * 0.9) * (1.2 - depth * 0.3)
        idle_y = math.cos(time * 0.8) * (2.0 - depth * 0.5)

        # Shake and Hover animation (for top card only)
        shake_x, shake_y = 0, 0
        hover_y = 0
        if depth == 0:
            # Shake effect from holding
            if current_progress > 0:
                shake_intensity = current_progress * 8
                shake_freq = 30 + current_progress * 20
                shake_time = pygame.time.get_ticks() / 1000.0 * shake_freq
                shake_x = math.sin(shake_time * 2.5) * shake_intensity
                shake_y = math.cos(shake_time * 3.1) * shake_intensity

            # Hover lift effect
            hover_y = -15 * draw_buff_inventory.hover_intensity

        final_pos = base_pos + pygame.Vector2(shake_x, idle_y + anim_y_offset + shake_y + hover_y)
        final_rot = idle_rot + anim_rot
        final_scale = base_scale * anim_scale

        buff_info = bf.BUFF_DATA.get(buff_id, {})
        card_surface = pygame.Surface((card_w, card_h), pygame.SRCALPHA)

        draw_pretty_style_card(card_surface, card_surface.get_rect(),
                               buff_info.get('name', 'Unknown'),
                               buff_info.get('description', ''),
                               bf.get_artwork(buff_id, (int(card_w*0.6), int(card_w*0.6))),
                               ui_colors, {'title': assets.fonts['small'], 'desc': assets.fonts['tiny']})

        # Draw liquid fill on the card surface before rotating
        progress_to_draw = current_progress if depth == 0 else 0.0
        if depth == 0 and progress_to_draw > 0:
            draw_buff_liquid_on_card(card_surface, progress_to_draw)

        scaled_surf = pygame.transform.rotozoom(card_surface, final_rot, final_scale)
        final_rect = scaled_surf.get_rect(center=final_pos)
        surface.blit(scaled_surf, final_rect)

    buff_inventory_back_button.draw(surface, dt)

_liquid_mask_cache = {}
_liquid_state = {}

def draw_buff_liquid_on_card(card_surface, progress, card_id=0):
    """Organic pulpy liquid with natural curves and thick consistency."""
    import pygame, math, random
    
    if progress <= 0:
        return
    
    w, h = card_surface.get_size()
    key = (w, h)
    
    # cache mask
    if key not in _liquid_mask_cache:
        mask = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=14)
        _liquid_mask_cache[key] = mask
    mask = _liquid_mask_cache[key]
    
    # per-card state
    st = _liquid_state.setdefault(card_id, {
        "blob_positions": [(random.random(), random.random()) for _ in range(20)],
        "pulp_chunks": [],
        "last_progress": 0.0,
        "flow_nodes": [random.random() * math.pi * 2 for _ in range(8)],
        "goop_phase": random.random() * math.pi * 2,
        "sticky_strands": []
    })
    
    t = pygame.time.get_ticks() * 0.001
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    
    # Direct fill height - no smoothing
    fill_h = h * progress
    y_base = h - fill_h
    
    # Add pulp chunks when rising
    if progress > st["last_progress"] and random.random() < 0.3:
        for _ in range(random.randint(3, 8)):
            st["pulp_chunks"].append({
                "x": random.uniform(20, w-20),
                "y": y_base + random.uniform(-10, 10),
                "size": random.uniform(4, 12),
                "wobble": random.random() * math.pi * 2,
                "float_speed": random.uniform(0.5, 2.0),
                "rotation": random.random() * 360
            })
    
    # Clean old pulp
    st["pulp_chunks"] = [p for p in st["pulp_chunks"] if p["y"] > y_base - 20][:30]
    st["last_progress"] = progress
    
    # Thick goopy color palette
    def goop_color(variation, alpha=255):
        # Rich, saturated colors with variation
        base_hue = (t * 0.1 + variation) % 1.0
        if base_hue < 0.3:  # Purple to pink
            r = int(200 + 55 * math.sin(base_hue * math.pi))
            g = int(50 + 100 * math.sin(base_hue * math.pi * 2))
            b = int(180 + 75 * math.cos(base_hue * math.pi))
        elif base_hue < 0.6:  # Pink to orange
            r = int(255 - 50 * math.sin(base_hue * math.pi))
            g = int(100 + 100 * math.sin(base_hue * math.pi * 3))
            b = int(100 + 80 * math.cos(base_hue * math.pi * 2))
        else:  # Orange to teal
            r = int(100 + 100 * math.sin(base_hue * math.pi * 2))
            g = int(180 + 75 * math.cos(base_hue * math.pi))
            b = int(200 + 55 * math.sin(base_hue * math.pi * 3))
        return (r, g, b, int(alpha))
    
    # Draw thick base liquid with bulging curves
    for layer in range(5):
        pts = []
        
        # Create organic bulging surface
        for i in range(80):  # Many points for smooth curves
            x = (i / 79) * w
            
            # Multiple overlapping sine waves for thick, goopy movement
            bulge1 = math.sin(t * 0.8 + x * 0.015 + st["flow_nodes"][0]) * 15
            bulge2 = math.sin(t * 0.6 - x * 0.02 + st["flow_nodes"][1]) * 20
            bulge3 = math.cos(t * 1.1 + x * 0.025 + st["flow_nodes"][2]) * 10
            
            # Create thick lumps that move up
            lump_pos = (x / w) * 6
            lump = math.sin(lump_pos + t * 0.5) * 8 * math.cos(lump_pos * 2)
            
            # Sticky drips that hang and stretch
            drip = 0
            if i % 10 < 3:  # Create drip points
                drip_phase = t * 2 + i * 0.5
                drip = math.sin(drip_phase) * 15 * max(0, math.cos(drip_phase * 0.5))
            
            # Combine all deformations
            total_deform = bulge1 + bulge2 + bulge3 + lump + drip
            
            # Make lower layers thicker/bulgier
            layer_factor = 1.0 - (layer * 0.15)
            y = y_base + total_deform * layer_factor - layer * 8
            
            # Add some random jitter for organic feel
            y += math.sin(t * 20 + x * 0.1) * 2
            
            pts.append((x, y))
        
        # Close the shape with curves at bottom
        pts.append((w, h))
        pts.append((0, h))
        
        # Layer colors - darker at bottom, lighter on top
        alpha = 200 - layer * 30
        col = goop_color(layer * 0.2, alpha)
        pygame.draw.polygon(surf, col, pts)
    
    # Draw thick pulp chunks floating in the liquid
    for pulp in st["pulp_chunks"]:
        pulp["wobble"] += 0.05
        pulp["rotation"] += 2
        
        # Make pulp float and bob
        pulp["y"] += math.sin(pulp["wobble"]) * pulp["float_speed"]
        pulp["x"] += math.cos(pulp["wobble"] * 0.7) * 0.5
        
        # Draw pulp as irregular blob
        pulp_surf = pygame.Surface((int(pulp["size"]*2), int(pulp["size"]*2)), pygame.SRCALPHA)
        center = pulp["size"]
        
        # Create irregular pulp shape
        points = []
        for angle in range(0, 360, 30):
            rad = math.radians(angle + pulp["rotation"])
            # Vary radius for irregular shape
            r = pulp["size"] * (0.7 + 0.3 * math.sin(angle * 3 + pulp["wobble"]))
            x = center + math.cos(rad) * r
            y = center + math.sin(rad) * r
            points.append((x, y))
        
        # Pulp color - slightly different from liquid
        pulp_color = goop_color(pulp["wobble"] * 0.1, 180)
        pygame.draw.polygon(pulp_surf, pulp_color, points)
        
        # Add highlight for 3D effect
        highlight = (255, 255, 255, 40)
        pygame.draw.circle(pulp_surf, highlight, 
                          (int(center - pulp["size"]*0.3), int(center - pulp["size"]*0.3)), 
                          int(pulp["size"]*0.3))
        
        surf.blit(pulp_surf, (pulp["x"] - pulp["size"], pulp["y"] - pulp["size"]))
    
    # Draw sticky strands connecting to sides
    for i in range(3):
        strand_y = y_base + math.sin(t + i * 2) * 20
        
        # Left side strand
        ctrl_x = 30 + math.sin(t * 2 + i) * 20
        ctrl_y = strand_y + math.cos(t * 1.5 + i) * 15
        
        pts = []
        for j in range(20):
            t_param = j / 19
            # Bezier curve for strand
            x = (1-t_param)**2 * 0 + 2*(1-t_param)*t_param * ctrl_x + t_param**2 * (w//4)
            y = (1-t_param)**2 * strand_y + 2*(1-t_param)*t_param * ctrl_y + t_param**2 * (strand_y - 10)
            pts.append((x, y))
        
        if len(pts) > 1:
            pygame.draw.lines(surf, goop_color(i * 0.3, 120), False, pts, 3)
    
    # Add thick foam/froth at top surface
    foam_pts = []
    for i in range(60):
        x = (i / 59) * w
        
        # Thick frothy foam with lots of variation
        foam_height = 0
        foam_height += math.sin(t * 3 + x * 0.05) * 4
        foam_height += math.cos(t * 2.5 - x * 0.03) * 3
        foam_height += math.sin(t * 4 + x * 0.08) * 2
        
        # Random bubbles popping
        if random.random() < 0.02:
            foam_height += random.uniform(5, 10)
        
        y = y_base + foam_height - 5
        foam_pts.append((x, y))
    
    # Draw thick foam line
    if len(foam_pts) > 1:
        for thickness in range(4, 0, -1):
            alpha = 60 + thickness * 20
            pygame.draw.lines(surf, (255, 255, 255, alpha), False, foam_pts, thickness)
    
    # Surface bubbles
    for _ in range(int(progress * 10)):
        if random.random() < 0.3:
            bx = random.randint(10, w-10)
            by = y_base + random.randint(-15, 5)
            size = random.randint(2, 6)
            pygame.draw.circle(surf, (255, 255, 255, 80), (bx, by), size)
            pygame.draw.circle(surf, (255, 255, 255, 160), (bx-size//3, by-size//3), 1)
    
    # Apply mask
    surf.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    card_surface.blit(surf, (0, 0))
def clear_foam_cache(card_id=None):
    """Reset cached wave/visibility state."""
    global _liquid_state
    if card_id is None:
        _liquid_state.clear()
    elif card_id in _liquid_state:
        del _liquid_state[card_id]

      
def draw_debuff_popup(surface, dt):
    debuff_popup_anim.update(dt)
    
    popup_surface = pygame.Surface(surface.get_size(), pygame.SRCALPHA)

    theme = options.THEME_DATA.get(options.game_settings['active_theme'], options.THEME_DATA['Royal'])
    ui_colors = theme['ui']

    overlay = pygame.Surface((config.VIRTUAL_WIDTH, config.VIRTUAL_HEIGHT), pygame.SRCALPHA)
    overlay.fill(ui_colors.get('dark_bg', (20, 22, 30, 220)))
    popup_surface.blit(overlay, (0, 0))

    if current_debuff_info:
        card_w, card_h = 350, 450
        card_rect = pygame.Rect((config.VIRTUAL_WIDTH - card_w) / 2, (config.VIRTUAL_HEIGHT - card_h) / 2 - 50, card_w, card_h)

        art_size = (int(card_w * 0.7), int(card_w * 0.7))
        artwork = db.get_artwork(current_debuff_info['id'], art_size)
        card_fonts = {'title': assets.fonts['font'], 'desc': assets.fonts['small']}

        draw_pretty_style_card(
            popup_surface,
            card_rect,
            current_debuff_info['name'],
            current_debuff_info['description'],
            artwork,
            ui_colors,
            card_fonts
        )

        debuff_popup_ok_button.rect.center = (config.VIRTUAL_WIDTH / 2, card_rect.bottom + 50)
        debuff_popup_ok_button.draw(popup_surface, dt)
    
    # Apply fade
    alpha = debuff_popup_anim.get_alpha()
    popup_surface.set_alpha(alpha)
    surface.blit(popup_surface, (0, 0))

def draw_boss_outcome_popup(surface, dt):
    """Draws the popup summarizing the result of the boss fight."""
    if outcome_popup_anim:
        outcome_popup_anim.update(dt)

    popup_surf = pygame.Surface(surface.get_size(), pygame.SRCALPHA)

    overlay = pygame.Surface((config.VIRTUAL_WIDTH, config.VIRTUAL_HEIGHT), pygame.SRCALPHA)
    overlay.fill(options.THEME_DATA[options.game_settings['active_theme']]['ui']['dark_bg'])
    popup_surf.blit(overlay, (0, 0))

    box_w, box_h = 700, 400
    box_rect = pygame.Rect((config.VIRTUAL_WIDTH - box_w)/2, (config.VIRTUAL_HEIGHT - box_h)/2, box_w, box_h)

    title_text = boss_outcome_info.get('title', 'Victory!')
    title_color = boss_outcome_info.get('color', options.THEME_DATA[options.game_settings['active_theme']]['ui']['green'])

    draw_panel(popup_surf, box_rect)

    draw_text_with_shadow(popup_surf, title_text, assets.fonts['large'], title_color, (box_rect.centerx, box_rect.top + 60), options.THEME_DATA[options.game_settings['active_theme']]['ui']['text_shadow'], align="center")

    desc_lines = wrap_text(boss_outcome_info.get('description', ''), assets.fonts['small'], box_w - 80)

    line_y = box_rect.top + 150
    for line in desc_lines:
        draw_text_with_shadow(popup_surf, line, assets.fonts['small'], options.THEME_DATA[options.game_settings['active_theme']]['ui']['text'], (box_rect.centerx, line_y), options.THEME_DATA[options.game_settings['active_theme']]['ui']['text_shadow'], align="center")
        line_y += 30

    temp_button_surface = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    boss_outcome_ok_button.rect.center = (box_rect.centerx, box_rect.bottom - 60)
    boss_outcome_ok_button.draw(temp_button_surface, dt)
    popup_surf.blit(temp_button_surface, (0,0))

    # Apply fade-in animation
    if outcome_popup_anim:
        alpha = outcome_popup_anim.get_alpha()
        popup_surf.set_alpha(alpha)

    surface.blit(popup_surf, (0, 0))

def draw_effects_history(surface, dt):
    """MODIFIED: Reworked to be scalable, readable, and more visually organized."""
    global effects_history_scroll_offset

    # --- 1. Get current settings ---
    theme = options.THEME_DATA.get(options.game_settings['active_theme'], options.THEME_DATA['Royal'])
    ui_colors = theme['ui']
    scale = options.TEXT_SCALES.get(options.game_settings.get('text_scale', 'Small'), 1.0)
    font_name = 'readable' if options.game_settings.get('readability_mode') else 'pixel'

    # --- 2. Define layout and draw main panel ---
    box_w, box_h = int(1000 * scale), int(700 * scale)
    box_rect = pygame.Rect((config.VIRTUAL_WIDTH - box_w)/2, (config.VIRTUAL_HEIGHT - box_h)/2, box_w, box_h)
    draw_panel(surface, box_rect, "Run History", assets.fonts['large'])

    # --- 3. Define content area for scrolling text ---
    header_h = int(120 * scale)
    footer_h = int(80 * scale)
    padding = int(40 * scale)
    content_rect = pygame.Rect(box_rect.x + padding, box_rect.y + header_h,
                               box_rect.width - padding * 2, box_rect.height - header_h - footer_h)

    # --- 4. Pre-calculate total content height for scrolling ---
    total_content_height = 0
    if not effects_history:
        # Center the "no history" message if empty
        draw_text_with_shadow(surface, _t("ui.no_history", default="No debuffs or boss outcomes recorded yet."), assets.fonts['font'],
                              ui_colors['text'], box_rect.center, ui_colors['text_shadow'], align="center")
    else:
        # Get scaled fonts
        font_turn = assets.get_font(font_name, int(24 * scale))
        font_name_style = assets.get_font(font_name, int(22 * scale))
        font_desc = assets.get_font(font_name, int(18 * scale))
        
        entry_padding_y = int(15 * scale)
        entry_padding_x = int(20 * scale)
        entry_spacing = int(20 * scale)
        line_spacing = int(5 * scale)

        for event in effects_history:
            entry_height = entry_padding_y * 2
            
            # Height of "Turn X" header
            entry_height += font_turn.get_height() + line_spacing * 2
            
            # Calculate wrapped description height
            desc_width = content_rect.width - (entry_padding_x * 2)
            desc_lines = wrap_text(event['description'], font_desc, desc_width)
            desc_h = len(desc_lines) * (font_desc.get_height() + line_spacing)
            
            entry_height += desc_h
            total_content_height += entry_height + entry_spacing

    # --- 5. Scrolling logic ---
    max_scroll = max(0, total_content_height - content_rect.height)
    effects_history_scroll_offset = max(0, min(effects_history_scroll_offset, max_scroll))
    
    # --- 6. Draw content onto a separate surface for clipping ---
    if effects_history:
        content_surface = pygame.Surface(content_rect.size, pygame.SRCALPHA)
        current_y = entry_spacing / 2 - effects_history_scroll_offset

        for i, event in enumerate(effects_history):
            # Calculate this entry's height again for drawing its box
            entry_height = entry_padding_y * 2 + font_turn.get_height() + line_spacing * 2
            desc_width = content_rect.width - (entry_padding_x * 2)
            desc_lines = wrap_text(event['description'], font_desc, desc_width)
            desc_h = len(desc_lines) * (font_desc.get_height() + line_spacing)
            entry_height += desc_h

            # Draw container for the entry
            entry_rect = pygame.Rect(0, current_y, content_rect.width, entry_height)
            
            # Alternating background color for clarity
            bg_color = (*ui_colors['base_bottom'][:3], 40) if i % 2 == 0 else (*ui_colors['base_top'][:3], 40)
            pygame.draw.rect(content_surface, bg_color, entry_rect, border_radius=10)
            pygame.draw.rect(content_surface, ui_colors['purple'], entry_rect, width=2, border_radius=10)
            
            # --- Draw content inside the container ---
            inner_y = current_y + entry_padding_y
            
            # Event name and turn number
            entry_color = ui_colors['red'] if event['type'] == 'debuff' else ui_colors['gold']
            name_text = event.get('name', 'Outcome')
            turn_text = f"Turn {event['turn']}"
            
            draw_text_with_shadow(content_surface, name_text, font_name_style, entry_color,
                                  (entry_padding_x, inner_y), ui_colors['text_shadow'])
            
            turn_rect = draw_text_with_shadow(content_surface, turn_text, font_turn, ui_colors['text'],
                                              (content_rect.width - entry_padding_x, inner_y),
                                              ui_colors['text_shadow'], align="topright", get_rect=True)
            inner_y += max(font_name_style.get_height(), turn_rect.height) + line_spacing * 2

            # Divider line
            pygame.draw.line(content_surface, ui_colors['border_dark'], (entry_padding_x, inner_y),
                             (content_rect.width - entry_padding_x, inner_y), 2)
            inner_y += line_spacing * 2
            
            # Description text
            for line in desc_lines:
                draw_text_with_shadow(content_surface, line, font_desc, ui_colors['text'],
                                      (entry_padding_x, inner_y), ui_colors['text_shadow'])
                inner_y += font_desc.get_height() + line_spacing

            current_y += entry_height + entry_spacing

        # Blit the clipped content surface to the main screen
        surface.blit(content_surface, content_rect.topleft)

    # --- 7. Draw the back button ---
    effects_history_back_button.rect.center = (box_rect.centerx, box_rect.bottom - (footer_h / 2))
    effects_history_back_button.draw(surface, dt)


def draw_modifier_list(surface, dt):
    """Draws a panel showing all currently active buffs and debuffs."""
    global modifier_list_scroll_offset

    theme = options.THEME_DATA.get(options.game_settings['active_theme'], options.THEME_DATA['Royal'])
    ui_colors = theme['ui']

    overlay = pygame.Surface((config.VIRTUAL_WIDTH, config.VIRTUAL_HEIGHT), pygame.SRCALPHA)
    overlay.fill(ui_colors.get('dark_bg', (20, 22, 30, 220)))
    surface.blit(overlay, (0, 0))

    box_w, box_h = 800, 600
    box_rect = pygame.Rect((config.VIRTUAL_WIDTH - box_w)/2, (config.VIRTUAL_HEIGHT - box_h)/2, box_w, box_h)
    draw_panel(surface, box_rect, "Active Modifiers", assets.fonts['large'])

    # Content area for scrolling
    content_y_start = box_rect.top + 100
    content_h = box_rect.height - 180
    content_rect = pygame.Rect(box_rect.x + 40, content_y_start, box_rect.width - 80, content_h)
    content_surface = pygame.Surface(content_rect.size, pygame.SRCALPHA)

    current_y = 10
    line_spacing = 5
    section_spacing = 25
    
    def draw_modifier_entry(name, desc, color, duration_text=""):
        nonlocal current_y
        name_font = assets.fonts['small']
        desc_font = assets.fonts['tiny']
        
        display_name = f"{name}{duration_text}"
        
        name_rect = draw_text_with_shadow(content_surface, display_name, name_font, color, (10, current_y), ui_colors['text_shadow'], get_rect=True)
        current_y += name_rect.height + line_spacing
        
        desc_lines = wrap_text(desc, desc_font, content_rect.width - 20)
        for line in desc_lines:
            draw_text_with_shadow(content_surface, line, desc_font, ui_colors['text'], (25, current_y), ui_colors['text_shadow'])
            current_y += desc_font.get_height() + line_spacing
        current_y += 15 # Padding after entry
        
    # --- Draw Buffs ---
    draw_text_with_shadow(content_surface, "Buffs", assets.fonts['font'], ui_colors['green'], (5, current_y), ui_colors['text_shadow'])
    pygame.draw.line(content_surface, ui_colors['green'], (5, current_y + 35), (content_rect.width - 5, current_y + 35), 1)
    current_y += 45

    active_and_perm_buffs = sorted(list(active_buffs.keys()) + list(permanent_buffs))
    if not active_and_perm_buffs:
        draw_text_with_shadow(content_surface, "None", assets.fonts['small'], ui_colors['text'], (15, current_y), ui_colors['text_shadow'])
        current_y += 40
    else:
        for buff_id in active_and_perm_buffs:
            info = bf.BUFF_DATA.get(buff_id)
            if not info: continue
            
            duration_text = ""
            if buff_id in active_buffs:
                buff_state = active_buffs[buff_id]
                if 'duration' in buff_state:
                    duration_text = f" ({buff_state['duration']} turns left)"
                elif 'count' in buff_state:
                    duration_text = f" ({buff_state['count']} charges left)"
            elif buff_id in permanent_buffs:
                duration_text = " (Permanent)"
                
            draw_modifier_entry(info['name'], info['description'], ui_colors['green'], duration_text)

    current_y += section_spacing

    # --- Draw Debuffs ---
    draw_text_with_shadow(content_surface, "Debuffs", assets.fonts['font'], ui_colors['red'], (5, current_y), ui_colors['text_shadow'])
    pygame.draw.line(content_surface, ui_colors['red'], (5, current_y + 35), (content_rect.width - 5, current_y + 35), 1)
    current_y += 45

    active_and_perm_debuffs = sorted(list(active_debuffs.keys()) + list(permanent_debuffs))
    if not active_and_perm_debuffs:
        draw_text_with_shadow(content_surface, "None", assets.fonts['small'], ui_colors['text'], (15, current_y), ui_colors['text_shadow'])
        current_y += 40
    else:
        for debuff_id in active_and_perm_debuffs:
            info = db.DEBUFF_DATA.get(debuff_id)
            if not info: continue

            duration_text = ""
            if debuff_id in active_debuffs:
                debuff_state = active_debuffs[debuff_id]
                if 'duration' in debuff_state and debuff_state['duration'] is not None:
                    # Subtract 1 because duration ticks down at the start of a turn, so the UI should show remaining turns.
                    turns_left = debuff_state['duration'] - 1 
                    duration_text = f" ({turns_left} turns left)" if turns_left > 0 else " (Ends next turn)"
                elif 'count' in debuff_state:
                     duration_text = f" (x{debuff_state['count']} stacks)"
            elif debuff_id in permanent_debuffs:
                duration_text = " (Permanent)"

            draw_modifier_entry(info['name'], info['description'], ui_colors['red'], duration_text)
            
    # Scrolling logic
    total_content_height = current_y
    max_scroll = max(0, total_content_height - content_rect.height)
    modifier_list_scroll_offset = max(0, min(modifier_list_scroll_offset, max_scroll))

    # Blit the scrolled content
    surface.blit(content_surface, content_rect.topleft, (0, modifier_list_scroll_offset, content_rect.width, content_rect.height))

    modifier_list_back_button.rect.center = (box_rect.centerx, box_rect.bottom - 45)
    modifier_list_back_button.draw(surface, dt)

def handle_card_scroll_chain(cards_in_stack, scroll_direction):
    """Handle chained scroll effects across multiple cards."""
    for i, card in enumerate(cards_in_stack):
        # Delay each card's animation slightly for chain effect
        delay = i * 50  # 50ms delay between cards
        
        # Schedule the scroll animation
        if delay == 0:
            card.trigger_scroll_animation()
        else:
            # You could use a timer system or just trigger immediately with varying intensities
            card.trigger_scroll_animation()
            # Add extra wobble for chained cards
            card.wobble_intensity += i * 0.5
        
        # Chance to trigger number explosion on high wobble
        if card.wobble_intensity > 8.0 and random.random() < 0.3:
            card.trigger_number_explosion()

def draw_ingame_menu(surface, dt):
    # Get theme colors
    theme = options.THEME_DATA.get(options.game_settings['active_theme'], options.THEME_DATA['Royal'])
    ui_colors = theme['ui']

    # Draw overlay
    overlay = pygame.Surface((config.VIRTUAL_WIDTH, config.VIRTUAL_HEIGHT), pygame.SRCALPHA)
    overlay.fill(ui_colors.get('dark_bg', (20, 22, 30, 220)))
    surface.blit(overlay, (0, 0))
    
    # --- MODIFIED: Fixed panel size and layout from game-1.py ---
    menu_width = 300
    menu_height = 320
    menu_rect = pygame.Rect((config.VIRTUAL_WIDTH - menu_width) / 2, (config.VIRTUAL_HEIGHT - menu_height) / 2, menu_width, menu_height)
    
    # Use draw_panel for gradient background
    draw_panel(surface, menu_rect)
    
    # Draw Title
    draw_text_with_shadow(surface, _t("ui.paused", default="Paused"), assets.fonts['font'], ui_colors['text'], 
                          (menu_rect.centerx, menu_rect.y + 40), ui_colors['text_shadow'], align="center")
    
    # Position buttons with fixed spacing
    btn_y = menu_rect.y + 90
    spacing = 60
    ingame_menu_buttons['resume'].rect.center = (menu_rect.centerx, btn_y)
    ingame_menu_buttons['settings'].rect.center = (menu_rect.centerx, btn_y + spacing)
    ingame_menu_buttons['help'].rect.center = (menu_rect.centerx, btn_y + spacing * 2)
    ingame_menu_buttons['main_menu'].rect.center = (menu_rect.centerx, btn_y + spacing * 3)
    
    for btn in ingame_menu_buttons.values():
        btn.draw(surface, dt)

def initialize_shop_items():
    """Initializes the shop with a corrected, organized two-column layout."""
    global shop_buttons, shop_buff_choice, shop_buff_sold
    shop_buff_sold = False

    item_costs = {
        'buy_buff': 5, 'reroll_buffs': 1, 'buy_1_life': 3, 'buy_10_lives': 25,
        'buy_split': 8, 'buy_card': 12
    }

    shop_buff_choice = random.choice(list(bf.BUFF_DATA.keys()))

    # --- DEFINE A NEW TWO-COLUMN LAYOUT ---
    center_x = config.VIRTUAL_WIDTH / 2
    
    card_width = 320
    card_height = 450
    purchase_btn_width = 320
    purchase_btn_height = 70
    column_gap = 50
    
    # Calculate X positions for the two columns
    left_col_x = center_x - card_width - (column_gap / 2)
    right_col_x = center_x + (column_gap / 2)

    # Vertical positioning
    card_y = config.VIRTUAL_HEIGHT / 2 - card_height / 2 + 30
    
    # Center the stack of four purchase buttons vertically
    purchase_btn_spacing = 15
    purchase_btn_total_h = 4 * purchase_btn_height + 3 * purchase_btn_spacing
    purchase_btn_y_start = config.VIRTUAL_HEIGHT / 2 - purchase_btn_total_h / 2 + 40
    
    small_button_y = card_y + card_height + 25

    shop_buttons = {
        # Left Column (Buff Card and Reroll Button)
        'buy_buff': Button(left_col_x, card_y, card_width, card_height, "", font=assets.fonts['small']),
        'reroll': Button(left_col_x, small_button_y, card_width, 60, f"Reroll ({item_costs['reroll_buffs']}c)", font=assets.fonts['small']),

        # Right Column (Standard Purchases & Exit)
        'life_1': Button(right_col_x, purchase_btn_y_start, purchase_btn_width, purchase_btn_height, f"Buy 1 Life ({item_costs['buy_1_life']}c)", font=assets.fonts['small']),
        'life_10': Button(right_col_x, purchase_btn_y_start + (purchase_btn_height + purchase_btn_spacing), purchase_btn_width, purchase_btn_height, f"Buy 10 Lives ({item_costs['buy_10_lives']}c)", font=assets.fonts['small']),
        'split': Button(right_col_x, purchase_btn_y_start + 2 * (purchase_btn_height + purchase_btn_spacing), purchase_btn_width, purchase_btn_height, f"Buy 1 Split ({item_costs['buy_split']}c)", font=assets.fonts['small']),
        'card': Button(right_col_x, purchase_btn_y_start + 3 * (purchase_btn_height + purchase_btn_spacing), purchase_btn_width, purchase_btn_height, f"Buy New Card ({item_costs['buy_card']}c)", font=assets.fonts['small']),
        'exit': Button(right_col_x, small_button_y, purchase_btn_width, 60, "Close Shop", font=assets.fonts['small']),
    }

def draw_shop(surface, dt):
    shop_anim.update(dt)
    
    popup_surface = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    
    global shop_flash_effect
    theme = options.THEME_DATA.get(options.game_settings['active_theme'], options.THEME_DATA['Royal'])
    ui_colors = theme['ui']

    overlay = pygame.Surface((config.VIRTUAL_WIDTH, config.VIRTUAL_HEIGHT), pygame.SRCALPHA)
    overlay.fill(ui_colors.get('dark_bg', (20, 22, 30, 220)))
    popup_surface.blit(overlay, (0, 0))
    
    box_w, box_h = 800, 650
    box_rect = pygame.Rect((config.VIRTUAL_WIDTH - box_w)/2, (config.VIRTUAL_HEIGHT - box_h)/2, box_w, box_h)
    draw_panel(popup_surface, box_rect, "The Shop", assets.fonts['large'])

    if shop_flash_effect['timer'] > 0:
        shop_flash_effect['timer'] -= dt * 1000
        if shop_flash_effect['timer'] <= 0:
            shop_flash_effect['key'] = None

    for key, btn in shop_buttons.items():
        if key != 'buy_buff': 
            if key == 'reroll' and shop_buff_sold:
                continue
            btn.draw(popup_surface, dt)
    
    buff_panel_rect = shop_buttons['buy_buff'].rect
    buff_info = bf.BUFF_DATA[shop_buff_choice]
    buff_title = f"{buff_info['name']} (5c)" if not shop_buff_sold else _t('ui.sold')
    buff_desc = "" if shop_buff_sold else buff_info['description']
    art_size = (int(buff_panel_rect.width * 0.7), int(buff_panel_rect.width * 0.7))
    artwork = bf.get_artwork(shop_buff_choice, art_size)
    
    draw_pretty_style_card(
        popup_surface, buff_panel_rect, buff_title, buff_desc, artwork,
        ui_colors, {'title': assets.fonts['small'], 'desc': assets.fonts['tiny']}
    )

    if shop_flash_effect['key'] is not None and shop_flash_effect['timer'] > 0:
        flash_button = shop_buttons.get(shop_flash_effect['key'])
        if flash_button:
            flash_alpha = int(200 * (shop_flash_effect['timer'] / 150.0))
            flash_surface = pygame.Surface(flash_button.rect.size, pygame.SRCALPHA)
            pygame.draw.rect(flash_surface, (*shop_flash_effect['color'], flash_alpha), flash_surface.get_rect(), border_radius=8)
            popup_surface.blit(flash_surface, flash_button.rect.topleft)
    
    # Apply fade
    alpha = shop_anim.get_alpha()
    popup_surface.set_alpha(alpha)
    surface.blit(popup_surface, (0, 0))

def draw_help_popup(surface, dt):
    # --- THIS IS THE FIX ---
    # Determine which font to use for details based on the setting.
    detail_font = assets.fonts['readable'] if options.game_settings.get('readability_mode') else assets.fonts['small']
    # --- END OF FIX ---

    theme = options.THEME_DATA.get(options.game_settings['active_theme'], options.THEME_DATA['Royal'])
    ui_colors = theme['ui']

    overlay = pygame.Surface((config.VIRTUAL_WIDTH, config.VIRTUAL_HEIGHT), pygame.SRCALPHA)
    overlay.fill(ui_colors.get('dark_bg', (20, 22, 30, 220)))
    surface.blit(overlay, (0, 0))

    box_w, box_h = 1000, 650
    box_rect = pygame.Rect((config.VIRTUAL_WIDTH - box_w) / 2, (config.VIRTUAL_HEIGHT - box_h) / 2, box_w, box_h)
    draw_panel(surface, box_rect)
    draw_text_with_shadow(surface, _t("ui.how_to_play"), assets.fonts['large'], ui_colors['gold'], (box_rect.centerx, box_rect.top + 50), ui_colors['text_shadow'], align="center")

    tab_y = box_rect.top + 110
    total_tab_width = sum(btn.rect.width for btn in help_popup_tabs.values()) + (len(help_popup_tabs) - 1) * 10
    current_x = box_rect.centerx - total_tab_width / 2

    for name, btn in help_popup_tabs.items():
        btn.rect.topleft = (current_x, tab_y)
        btn.draw(surface, dt, active_tab=(help_active_tab == name))
        current_x += btn.rect.width + 10
    
    content_x = box_rect.left + 50
    content_width = box_rect.width - 100
    current_y = tab_y + help_popup_tabs['basic'].rect.height + 30
    
    # --- USE THE CORRECT assets.fonts['font'] ---
    line_height_small = detail_font.get_height() + 8
    section_spacing = 20

    if help_active_tab == 'basic':
        draw_text_with_shadow(surface, _t("ui.tapping_holding"), assets.fonts['font'], ui_colors['text'], (content_x, current_y), ui_colors['text_shadow'])
        current_y += line_height_small + 10
        
        help_text_1 = _t("ui.help_1")
        
        # --- USE THE CORRECT assets.fonts['font'] ---
        lines = wrap_text(help_text_1, detail_font, content_width)
        for line in lines:
            # --- USE THE CORRECT assets.fonts['font'] ---
            draw_text_with_shadow(surface, line, detail_font, options.THEME_DATA[options.game_settings['active_theme']]['ui']['text'], (content_x + 15, current_y), ui_colors['text_shadow'])
            current_y += line_height_small

    elif help_active_tab == 'advanced':
        draw_text_with_shadow(surface, _t("ui.card_milestones"), assets.fonts['font'], ui_colors['text'], (content_x, current_y), ui_colors['text_shadow'])
        current_y += line_height_small + 5
        help_text_3 = _t("ui.help_2")
        # --- USE THE CORRECT assets.fonts['font'] ---
        lines = wrap_text(help_text_3, detail_font, content_width)
        for line in lines:
            # --- USE THE CORRECT assets.fonts['font'] ---
            draw_text_with_shadow(surface, line, detail_font, options.THEME_DATA[options.game_settings['active_theme']]['ui']['text'], (content_x + 15, current_y), ui_colors['text_shadow'])
            current_y += line_height_small

    elif help_active_tab == 'win':
        draw_text_with_shadow(surface, _t("ui.the_goal"), assets.fonts['font'], ui_colors['text'], (content_x, current_y), ui_colors['text_shadow'])
        current_y += line_height_small + 10
        help_text_4 = _t("ui.help_3")
        # --- USE THE CORRECT assets.fonts['font'] ---
        lines = wrap_text(help_text_4, detail_font, content_width)
        for line in lines:
            # --- USE THE CORRECT assets.fonts['font'] ---
            draw_text_with_shadow(surface, line, detail_font, options.THEME_DATA[options.game_settings['active_theme']]['ui']['text'], (content_x + 15, current_y), ui_colors['text_shadow'])
            current_y += line_height_small
        
        current_y += section_spacing

        draw_text_with_shadow(surface, _t("ui.ultimate_victory"), assets.fonts['font'], ui_colors['text'], (content_x, current_y), ui_colors['text_shadow'])
        current_y += line_height_small + 10
        help_text_5 = _t("ui.help_4")
        # --- USE THE CORRECT assets.fonts['font'] ---
        lines = wrap_text(help_text_5, detail_font, content_width)
        for line in lines:
            # --- USE THE CORRECT assets.fonts['font'] ---
            draw_text_with_shadow(surface, line, detail_font, ui_colors['gold'], (content_x + 15, current_y), ui_colors['text_shadow'])
            current_y += line_height_small

    help_popup_back_button.rect.center = (box_rect.centerx, box_rect.bottom - 45)
    help_popup_back_button.draw(surface, dt)

def draw_tooltip(surface, text, mouse_pos, width=400):
    # --- THIS IS THE FIX ---
    # Determine which font to use for the tooltip based on the setting.
    tooltip_font = assets.fonts['readable'] if options.game_settings.get('readability_mode') else assets.fonts['tiny']
    # --- END OF FIX ---

    scale_name = options.game_settings.get('text_scale', 'Small')
    scale = options.TEXT_SCALES.get(scale_name, 1.0)

    scaled_width = int(width * scale)
    padding = int(10 * scale)

    # Use the selected font for wrapping text
    lines = wrap_text(text, tooltip_font, scaled_width - (padding * 2))

    # Use the selected font for calculating the total box height
    box_height = len(lines) * tooltip_font.get_height() + (padding * 2)

    box_rect = pygame.Rect(mouse_pos[0] + 15, mouse_pos[1] + 15, scaled_width, box_height)

    if box_rect.right > config.VIRTUAL_WIDTH: box_rect.right = mouse_pos[0] - 15
    if box_rect.bottom > config.VIRTUAL_HEIGHT: box_rect.bottom = mouse_pos[1] - 15

    tooltip_surf = pygame.Surface(box_rect.size, pygame.SRCALPHA)
    tooltip_surf.fill((20, 20, 25, 230))
    r = tooltip_surf.get_rect()
    theme = options.THEME_DATA.get(options.game_settings.get('active_theme', 'Royal'), options.THEME_DATA['Royal'])
    ui_colors = theme['ui']
    pygame.draw.lines(tooltip_surf, ui_colors['border_light'], False, [(r.left, r.bottom-1), (r.left, r.top), (r.right-1, r.top)], 1)
    pygame.draw.lines(tooltip_surf, ui_colors['border_dark'], False, [(r.right-1, r.top+1), (r.right-1, r.bottom-1), (r.left, r.bottom-1)], 1)
    surface.blit(tooltip_surf, box_rect)

    # Use the selected font for placing the text inside the box
    for i, line in enumerate(lines):
        draw_text(line, tooltip_font, theme['ui']['text'], surface, box_rect.x + padding, box_rect.y + padding + i * tooltip_font.get_height())

def draw_card_info_popup(surface, card, mouse_pos):
    """Enhanced UI with proper text containment, detailed styling, and full scrolling support."""
    global card_info_scroll_offset, card_info_scrollbar_track_rect, card_info_scrollbar_handle_rect
    global card_info_scrollbar_dragging, card_info_scrollbar_drag_offset
    
    # Determine font based on readability mode
    detail_font = assets.fonts['readable'] if options.game_settings.get('readability_mode') else assets.fonts['small']
    
    scale_name = options.game_settings.get('text_scale', 'Small')
    scale = options.TEXT_SCALES.get(scale_name, 1.0)
    
    all_cards_in_stack = ([card] + card.stacked_cards)[::-1]
    num_cards = len(all_cards_in_stack)
    
    theme_name = options.game_settings['active_theme']
    ui_colors = options.THEME_DATA[theme_name]['ui']
    
    # Dynamic sizing based on number of cards
    base_width = int(580 * scale)
    base_height = int(450 * scale) if num_cards <= 5 else int(700 * scale)
    box_rect = pygame.Rect((config.VIRTUAL_WIDTH - base_width) / 2, 
                           (config.VIRTUAL_HEIGHT - base_height) / 2, 
                           base_width, base_height)
    
    # Main panel
    title = _t("ui.card_stack_details", default="Card Stack Details ({num_cards} card{s_suffix})").format(
        num_cards=num_cards, s_suffix='s' if num_cards != 1 else ''
    )
    draw_panel(surface, box_rect, title, assets.fonts['font'])
    
    # Decorative header underline
    header_line_y = box_rect.top + int(75 * scale)
    pygame.draw.line(surface, ui_colors['gold'], 
                    (box_rect.left + int(25 * scale), header_line_y),
                    (box_rect.right - int(25 * scale), header_line_y), 
                    int(3 * scale))
    
    # Content area setup with proper padding
    content_padding = int(30 * scale)
    content_y = box_rect.top + int(95 * scale)
    content_h = box_rect.height - int(110 * scale)
    scrollbar_width = int(20 * scale)
    scrollbar_margin = int(10 * scale)
    content_w = box_rect.width - (content_padding * 2) - scrollbar_width - scrollbar_margin
    content_rect = pygame.Rect(box_rect.x + content_padding, content_y, content_w, content_h)
    
    # Draw content background frame
    content_frame = pygame.Rect(content_rect.x - int(5 * scale), 
                                content_rect.y - int(5 * scale),
                                content_rect.width + int(10 * scale),
                                content_rect.height + int(10 * scale))
    pygame.draw.rect(surface, ui_colors['base_bottom'], content_frame, border_radius=int(8 * scale))
    pygame.draw.rect(surface, ui_colors['purple'], content_frame, width=int(2 * scale), border_radius=int(8 * scale))
    
    # Pre-calculate all card heights for proper box sizing
    card_heights = []
    for c in all_cards_in_stack:
        card_height = int(20 * scale)  # Top padding
        card_height += assets.fonts['font'].get_height() + int(10 * scale)  # Value section with padding
        card_height += detail_font.get_height() + int(8 * scale)  # Lives section
        
        if c.get_risk_percentage() > 0:
            card_height += detail_font.get_height() + int(8 * scale)  # Risk section
        
        # --- START ADDITION: FROSTY HEIGHTS INFO HEIGHT ---
        game_module = sys.modules[__name__]
        if game_module.current_play_style == 'Frosty Heights' or 'Frosty Heights' in game_module.mixed_styles:
             card_height += detail_font.get_height() + int(8 * scale)
        # --- END ADDITION ---

        if c.statuses:
            card_height += detail_font.get_height() + int(8 * scale)  # Effects header
            card_height += len(c.statuses) * (detail_font.get_height() + int(6 * scale))  # Each effect
        else:
            card_height += detail_font.get_height() + int(8 * scale)  # No effects message
        
        card_height += int(15 * scale)  # Bottom padding
        card_heights.append(card_height)
    
    # Calculate total content height
    card_spacing = int(25 * scale)
    total_content_height = int(15 * scale) + sum(card_heights) + (card_spacing * max(0, num_cards - 1))
    
    # Scrolling logic - enable if more than 1 card OR content exceeds visible area
    max_scroll = max(0, total_content_height - content_h)
    # --- MODIFICATION IS HERE ---
    # Share the correctly calculated max_scroll with the input handler.
    handle_card_info_popup_input.max_scroll = max_scroll
    # --- END MODIFICATION ---
    card_info_scroll_offset = max(0, min(card_info_scroll_offset, max_scroll))
    show_scrollbar = num_cards > 1 or max_scroll > 0
    
    # Create clipped content surface
    content_surface = pygame.Surface(content_rect.size, pygame.SRCALPHA)
    
    # Draw each card with properly sized boxes
    current_y = int(10 * scale) - card_info_scroll_offset
    
    for i, c in enumerate(all_cards_in_stack):
        card_inner_height = card_heights[i]
        
        # Card container dimensions
        card_box_width = content_w - int(20 * scale)
        card_box_x = int(10 * scale)
        
        # Draw card container box
        card_box = pygame.Rect(card_box_x, current_y, card_box_width, card_inner_height)
        
        # Gradient background effect (alternating)
        if i % 2 == 0:
            bg_color = (*ui_colors['base_top'][:3], 45)
        else:
            bg_color = (*ui_colors['purple'][:3], 25)
        
        pygame.draw.rect(content_surface, bg_color, card_box, border_radius=int(10 * scale))
        
        # Border - gold for top card, purple for others
        border_color = ui_colors['gold'] if i == 0 else ui_colors['purple']
        border_width = int(3 * scale) if i == 0 else int(2 * scale)
        pygame.draw.rect(content_surface, border_color, card_box, 
                        width=border_width, border_radius=int(10 * scale))
        
        # Card number badge (for stacks)
        if num_cards > 1:
            badge_size = int(32 * scale)
            badge_x = card_box.right - badge_size - int(10 * scale)
            badge_y = card_box.top + int(10 * scale)
            badge_rect = pygame.Rect(badge_x, badge_y, badge_size, badge_size)
            
            # Badge background
            pygame.draw.circle(content_surface, border_color, badge_rect.center, badge_size // 2)
            pygame.draw.circle(content_surface, ui_colors['base_top'], badge_rect.center, 
                             badge_size // 2 - int(2 * scale))
            
            # Badge number
            badge_text = f"{i + 1}"
            badge_surface = detail_font.render(badge_text, True, ui_colors['text'])
            badge_pos = (badge_rect.centerx - badge_surface.get_width() // 2,
                        badge_rect.centery - badge_surface.get_height() // 2)
            content_surface.blit(badge_surface, badge_pos)
        
        # Content positioning (inside the box)
        inner_x = card_box.x + int(15 * scale)
        inner_y = card_box.y + int(15 * scale)
        inner_width = card_box.width - int(30 * scale)
        
        # Adjust inner width if badge exists
        available_width = inner_width - (int(45 * scale) if num_cards > 1 else 0)
        
        # === VALUE SECTION ===
        value_height = assets.fonts['font'].get_height() + int(6 * scale)
        value_box = pygame.Rect(inner_x, inner_y, available_width, value_height)
        pygame.draw.rect(content_surface, (*ui_colors['gold'][:3], 30), value_box, border_radius=int(5 * scale))
        
        value_text = _t("ui.card_value", default="Value: {value}").format(value=format_large_number(c.value))
        value_x = value_box.x + int(10 * scale)
        value_y = value_box.y + int(3 * scale)
        draw_text_with_shadow(content_surface, value_text, assets.fonts['font'], 
                            ui_colors['gold'], (value_x, value_y), 
                            ui_colors['text_shadow'])
        inner_y += value_height + int(8 * scale)
        
        # === LIVES SECTION ===
        lives_color = ui_colors['green'] if c.lives > 2 else (ui_colors['red'] if c.lives == 1 else (255, 180, 0))
        lives_text = _t("ui.card_lives", default="Lives: {lives}").format(lives=c.lives)
        
        lives_height = detail_font.get_height() + int(4 * scale)
        lives_box = pygame.Rect(inner_x, inner_y, available_width, lives_height)
        # Extract RGB values and create the color tuple properly
        lives_rgb = lives_color[:3] if isinstance(lives_color, (tuple, list)) else lives_color[:3]
        lives_bg_color = (*lives_rgb, 20)
        pygame.draw.rect(content_surface, lives_bg_color, 
                        lives_box, border_radius=int(4 * scale))
        
        lives_x = lives_box.x + int(10 * scale)
        lives_y = lives_box.y + int(2 * scale)
        draw_text_with_shadow(content_surface, lives_text, detail_font, 
                            lives_color, (lives_x, lives_y), 
                            ui_colors['text_shadow'])
        inner_y += lives_height + int(8 * scale)
        
        # === RISK SECTION ===
        risk_percentage = c.get_risk_percentage()
        if risk_percentage > 0:
            risk_height = detail_font.get_height() + int(4 * scale)
            risk_box = pygame.Rect(inner_x, inner_y, available_width, risk_height)
            risk_alpha = min(60, 20 + risk_percentage // 2)
            pygame.draw.rect(content_surface, (*ui_colors['red'][:3], risk_alpha), 
                           risk_box, border_radius=int(4 * scale))
            
            risk_color = ui_colors['red'] if risk_percentage >= 50 else (255, 150, 0)
            risk_text = _t("ui.card_risk", default="Break Chance: {percentage}%").format(percentage=risk_percentage)
            
            risk_x = risk_box.x + int(10 * scale)
            risk_y = risk_box.y + int(2 * scale)
            
            draw_text_with_shadow(content_surface, risk_text, detail_font, 
                                risk_color, (risk_x, risk_y), 
                                ui_colors['text_shadow'])
            inner_y += risk_height + int(8 * scale)

        # --- NEW: PRESENT INFO SECTION ---
        if c.is_gift:
            present_height = detail_font.get_height() + int(4 * scale)
            present_box = pygame.Rect(inner_x, inner_y, available_width, present_height)
            
            # Stylized background for the present info
            pygame.draw.rect(content_surface, (*ui_colors['gold'][:3], 40), 
                           present_box, border_radius=int(4 * scale))
            
            present_text = _t("ui.card_gift", default="Random Number Activated")
            present_color = ui_colors['gold']
            
            present_x = present_box.x + int(10 * scale)
            present_y = present_box.y + int(2 * scale)
            draw_text_with_shadow(content_surface, present_text, detail_font, 
                                present_color, (present_x, present_y), 
                                ui_colors['text_shadow'])
            inner_y += present_height + int(8 * scale)
        # --- END NEW: PRESENT INFO SECTION ---
        
        # --- START NEW SECTION: FROSTY HEIGHTS INFO ---
        game_module = sys.modules[__name__]
        if game_module.current_play_style == 'Frosty Heights' or 'Frosty Heights' in game_module.mixed_styles:
            frost_height = detail_font.get_height() + int(4 * scale)
            frost_box = pygame.Rect(inner_x, inner_y, available_width, frost_height)
            
            frost_text = ""
            frost_color = (180, 220, 255)
            
            if c.is_frozen:
                if c.shatter_timer > 0:
                    frost_text = _t("ui.card_shattering_in", default="SHATTERING in: {turns} turn{s_suffix}").format(
                        turns=c.shatter_timer, s_suffix='s' if c.shatter_timer != 1 else ''
                    )
                    frost_color = (255, 150, 150)
                else:
                    frost_text = _t("ui.card_frozen_now", default="Frozen (Shattering next turn)")
                    frost_color = (255, 100, 100)
            else:
                if c.freeze_timer > 0:
                    frost_text = _t("ui.card_freezing_in", default="Freezing in: {turns} turn{s_suffix}").format(
                        turns=c.freeze_timer, s_suffix='s' if c.freeze_timer != 1 else ''
                    )
                else:
                    frost_text = _t("ui.card_freezing_now", default="Freezing (Next turn)")
                    frost_color = (200, 230, 255)

            frost_alpha = 60 if c.is_frozen else 30
            pygame.draw.rect(content_surface, (*frost_color[:3], frost_alpha), 
                           frost_box, border_radius=int(4 * scale))
            
            frost_x = frost_box.x + int(10 * scale)
            frost_y = frost_box.y + int(2 * scale)
            draw_text_with_shadow(content_surface, frost_text, detail_font, 
                                frost_color, (frost_x, frost_y), 
                                ui_colors['text_shadow'])
            inner_y += frost_height + int(8 * scale)
        # --- END NEW SECTION ---

        # === EFFECTS SECTION ===
        if c.statuses:
            # Effects header
            effects_height = detail_font.get_height() + int(4 * scale)
            effects_header_box = pygame.Rect(inner_x, inner_y, available_width, effects_height)
            pygame.draw.rect(content_surface, (*ui_colors['green'][:3], 25), 
                           effects_header_box, border_radius=int(4 * scale))
            
            effects_header = _t("ui.card_active_effects", default="Active Effects:")
            header_x = effects_header_box.x + int(8 * scale)
            header_y = effects_header_box.y + int(2 * scale)
            draw_text_with_shadow(content_surface, effects_header, detail_font, 
                                ui_colors['green'], (header_x, header_y), 
                                ui_colors['text_shadow'])
            inner_y += effects_height + int(6 * scale)
            
            # Each effect in its own box
            for status_id in sorted(list(c.statuses)):
                status_name = bf.STATUS_EFFECT_DATA.get(status_id, {}).get('name', 
                                                                           status_id.replace('_', ' ').title())
                
                effect_height = detail_font.get_height() + int(4 * scale)
                effect_box = pygame.Rect(inner_x + int(10 * scale), inner_y, 
                                        available_width - int(20 * scale), effect_height)
                pygame.draw.rect(content_surface, (*ui_colors['base_bottom'][:3], 40), 
                               effect_box, border_radius=int(3 * scale))
                
                status_text = f"- {status_name}"
                status_x = effect_box.x + int(8 * scale)
                status_y = effect_box.y + int(2 * scale)
                draw_text_with_shadow(content_surface, status_text, detail_font, 
                                    ui_colors['text'], (status_x, status_y), 
                                    ui_colors['text_shadow'])
                inner_y += effect_height + int(4 * scale)
        else:
            # No effects box
            no_effects_height = detail_font.get_height() + int(4 * scale)
            no_effects_box = pygame.Rect(inner_x, inner_y, available_width, no_effects_height)
            pygame.draw.rect(content_surface, (*ui_colors['base_bottom'][:3], 30), 
                           no_effects_box, border_radius=int(4 * scale))
            
            no_effects_text = _t("ui.card_no_effects", default="No active effects")
            no_effects_x = no_effects_box.x + int(10 * scale)
            no_effects_y = no_effects_box.y + int(2 * scale)
            draw_text_with_shadow(content_surface, no_effects_text, detail_font, 
                                (130, 130, 130), (no_effects_x, no_effects_y), 
                                ui_colors['text_shadow'])
        
        current_y += card_inner_height + card_spacing
    
    # Blit content with clipping
    surface.blit(content_surface, content_rect.topleft)
    
    # Enhanced scrollbar
    if show_scrollbar:
        scrollbar_x = content_rect.right + scrollbar_margin
        card_info_scrollbar_track_rect = pygame.Rect(scrollbar_x, content_rect.top, 
                                                     scrollbar_width, content_rect.height)
        
        # Track with inset shadow effect
        pygame.draw.rect(surface, (0, 0, 0, 100), card_info_scrollbar_track_rect, border_radius=int(10 * scale))
        pygame.draw.rect(surface, ui_colors['base_bottom'], 
                        card_info_scrollbar_track_rect, border_radius=int(10 * scale))
        
        # Handle calculation
        handle_h = max(int(40 * scale), content_rect.height * (content_rect.height / total_content_height))
        scroll_percentage = card_info_scroll_offset / max_scroll if max_scroll > 0 else 0
        handle_y = card_info_scrollbar_track_rect.y + scroll_percentage * (card_info_scrollbar_track_rect.height - handle_h)
        
        card_info_scrollbar_handle_rect = pygame.Rect(scrollbar_x + int(2 * scale), handle_y, 
                                                      scrollbar_width - int(4 * scale), handle_h)
        
        # Handle with depth effect
        pygame.draw.rect(surface, ui_colors['purple'], 
                        card_info_scrollbar_handle_rect, border_radius=int(9 * scale))
        
        # Highlight on handle
        highlight = pygame.Rect(card_info_scrollbar_handle_rect.x + int(3 * scale), 
                               card_info_scrollbar_handle_rect.y + int(3 * scale),
                               card_info_scrollbar_handle_rect.width - int(6 * scale), 
                               handle_h // 3)
        pygame.draw.rect(surface, (255, 255, 255, 60), highlight, border_radius=int(7 * scale))
        
        # Scroll indicator dots
        if max_scroll > 0:
            if scroll_percentage < 0.1:
                dot_color = ui_colors['green']
            elif scroll_percentage > 0.9:
                dot_color = ui_colors['red']
            else:
                dot_color = ui_colors['gold']
            
            dot_radius = int(3 * scale)
            dot_x = scrollbar_x + scrollbar_width // 2
            for j in range(3):
                dot_y = card_info_scrollbar_handle_rect.centery - int(10 * scale) + j * int(10 * scale)
                pygame.draw.circle(surface, dot_color, (dot_x, dot_y), dot_radius)
    else:
        card_info_scrollbar_track_rect = None
        card_info_scrollbar_handle_rect = None
        
def handle_card_info_popup_input(event, mouse_pos):
    """Handle input events for the card info popup (mouse wheel and scrollbar dragging)."""
    global card_info_scroll_offset, card_info_scrollbar_dragging, card_info_scrollbar_drag_offset
    global card_info_scrollbar_track_rect, card_info_scrollbar_handle_rect

    # Get the correctly calculated max_scroll from the drawing function
    max_scroll = getattr(handle_card_info_popup_input, 'max_scroll', 0)
    if max_scroll <= 0:
        return False # No scrolling is possible, so don't handle any scroll events.

    scale_name = options.game_settings.get('text_scale', 'Small')
    scale = options.TEXT_SCALES.get(scale_name, 1.0)

    # --- MOUSE WHEEL SCROLLING ---
    if event.type == pygame.MOUSEWHEEL:
        scroll_speed = int(45 * scale)
        card_info_scroll_offset -= event.y * scroll_speed
        card_info_scroll_offset = max(0, min(card_info_scroll_offset, max_scroll))
        return True

    # --- SCROLLBAR DRAGGING ---
    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
        if card_info_scrollbar_handle_rect and card_info_scrollbar_handle_rect.collidepoint(mouse_pos):
            card_info_scrollbar_dragging = True
            # Store the difference between the mouse click and the handle's top
            card_info_scrollbar_drag_offset = mouse_pos[1] - card_info_scrollbar_handle_rect.y
            return True
        elif card_info_scrollbar_track_rect and card_info_scrollbar_track_rect.collidepoint(mouse_pos):
            # Jump scroll when clicking on the track
            jump_direction = -1 if mouse_pos[1] < card_info_scrollbar_handle_rect.centery else 1
            card_info_scroll_offset += jump_direction * card_info_scrollbar_track_rect.height
            card_info_scroll_offset = max(0, min(card_info_scroll_offset, max_scroll))
            return True

    if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
        if card_info_scrollbar_dragging:
            card_info_scrollbar_dragging = False
            return True

    if card_info_scrollbar_dragging and event.type == pygame.MOUSEMOTION:
        if card_info_scrollbar_track_rect and card_info_scrollbar_handle_rect:
            # Calculate new handle position based on mouse movement
            relative_y = mouse_pos[1] - card_info_scrollbar_track_rect.y - card_info_scrollbar_drag_offset
            scrollable_range = card_info_scrollbar_track_rect.height - card_info_scrollbar_handle_rect.height

            if scrollable_range > 0:
                scroll_percentage = relative_y / scrollable_range
                card_info_scroll_offset = scroll_percentage * max_scroll
                card_info_scroll_offset = max(0, min(card_info_scroll_offset, max_scroll))
            return True

    return False

# Add this line right after the function definition to initialize the attribute
handle_card_info_popup_input.max_scroll = 0

# Initialize global variables (add these at the top of your file with other globals)
card_info_scroll_offset = 0
card_info_scrollbar_track_rect = None
card_info_scrollbar_handle_rect = None
card_info_scrollbar_dragging = False
card_info_scrollbar_drag_offset = 0

buff_card_anim_states = {} 
_particle_system = None

class Particle:
    """A simple particle for visual effects like shattering."""
    def __init__(self, pos, vel, life, size, color, gravity=400.0):
        self.pos = pygame.Vector2(pos)
        self.vel = pygame.Vector2(vel)
        self.life = life
        self.max_life = life
        self.size = size
        self.color = color
        self.gravity = gravity

    def update(self, dt):
        self.life -= dt
        self.vel.y += self.gravity * dt
        self.pos += self.vel * dt

    def draw(self, surf):
        if self.life <= 0: return
        
        # Fade out alpha and size
        progress = self.life / self.max_life
        alpha = max(0, min(255, int(255 * progress)))
        current_size = max(1, int(self.size * progress))
        
        if alpha > 0:
            # The color tuple for drawing needs alpha as the last element
            draw_color = (*self.color[:3], alpha)
            pygame.draw.circle(surf, draw_color, self.pos, current_size)

class ParticleSystem:
    def __init__(self):
        self.particles = []

    def spawn(self, pos, n=6, color=(255, 220, 120)):
        for _ in range(n):
            ang = random.uniform(0, math.pi * 2)
            speed = random.uniform(80, 320)
            vel = (math.cos(ang) * speed, math.sin(ang) * speed * 0.7 - random.uniform(40, 140))
            p = Particle(pos, vel, life=random.uniform(0.35, 0.9), size=random.uniform(2, 6), color=color)
            self.particles.append(p)

    def update(self, dt):
        for p in self.particles:
            p.update(dt)
        # keep list compact
        self.particles = [p for p in self.particles if p.life > 0]

    def draw(self, surf):
        for p in self.particles:
            p.draw(surf)


def _ensure_particle_system():
    global _particle_system
    if _particle_system is None:
        _particle_system = ParticleSystem()
    return _particle_system

def handle_events(event, mouse_pos):
    global coins, holding_card, hold_start_time, hovered_card, you_won, endless_mode, ingame_menu_open, show_help_popup, temp_video_settings, card_info_popup, card_info_scroll_offset, card_info_scrollbar_dragging, hovered_split_text, card_hover_start_time, show_card_tooltip, hovered_score_text, hovered_last_product_text, hovered_map_event_info, game_map, show_buff_selection, show_buff_inventory, buff_inventory, show_debuff_popup, current_debuff_info, held_buff_info, hovered_boss_name, show_effects_history, effects_history_scroll_offset, buff_inventory_scroll_offset, show_boss_outcome_popup, boss_outcome_info, current_map_index, help_active_tab, last_scroll_time, scroll_chain_count, show_shop, waiting_for_life_target, shop_buff_sold,hovered_info_panel_text, buff_inventory_flip_animations, show_modifier_list, modifier_list_scroll_offset, is_zoomed, zoom_target, show_jumper_debuff_choice, jumper_choice_buttons, temporary_boss_debuffs
    global buff_inventory_top_card_index
    global screenshot_mode_active
    global dating_mode_active, SAVE_FILE, dating_continue_btn
    global score, last_product, score_before_boss, last_product_before_boss, fortiori_prefix, fortiori_index
    
    if screenshot_mode_active:
        # If any key pressed or mouse clicked, revert
        if event.type in [pygame.K_ESCAPE, pygame.K_SPACE, pygame.K_RETURN, pygame.MOUSEBUTTONDOWN]:
            screenshot_mode_active = False
            return None
        return None
    global held_buff_choice_info, buff_choice_shatter_particles
    if game_over or you_won:
        if screenshot_mode_btn.handle_event(event, mouse_pos):
            screenshot_mode_active = True
            return None
        if dating_mode_active:
             # Wait for the player to click the continue button instead of returning instantly
             if dating_continue_btn.handle_event(event, mouse_pos):
                 sound_manager.play_sfx('ui_click')
                 SAVE_FILE = 'savegame.json'
                 dating_mode_active = False
                 return {'action': 'dating_result', 'won': you_won}
             return None
        if not (score_update_animation and score_update_animation.is_active):
            if you_won:
                if win_screen_buttons['main_menu'].handle_event(event, mouse_pos):
                    player_stats.update_on_game_end(score, fortiori_prefix, fortiori_index, True, max_cards_this_run, buffs_used_this_run, defeated_bosses)
                    delete_save_file()
                    sound_manager.play_adaptive_music('main_menu')
                    return {'new_state': 'landing'}
                if win_screen_buttons['endless'].handle_event(event, mouse_pos):
                    if active_challenge_id:
                       player_stats.check_and_unlock_challenge_achievements()
                    endless_mode = True; you_won = False; game_map = mg.generate_map(200, config_options={'mode': 'normal'}); current_map_index = -1; continue_turn_after_animation(0)
            elif game_over:
                if watch_ad_button is not None and watch_ad_button.handle_event(event, mouse_pos):
                    def on_ad_success():
                        global game_over
                        game_over = False
                        # Recover 3 cards
                        for _ in range(3):
                            cards.append(Card(None))
                        reposition_cards()
                        sound_manager.play_adaptive_music('main_menu')
                    mobile_api.mobile_ads.show_rewarded_ad(on_ad_success)
                    return None
                if game_over_menu_button is not None and game_over_menu_button.handle_event(event, mouse_pos):
                    mobile_api.mobile_ads.on_game_end()
                    player_stats.update_on_game_end(score, fortiori_prefix, fortiori_index, False, max_cards_this_run, buffs_used_this_run, defeated_bosses)
                    sound_manager.play_adaptive_music('main_menu')
                    return {'new_state': 'landing'}
        return None
    
    global is_inspect_mode
    if is_inspect_mode:
        if inspect_button.handle_event(event, mouse_pos):
            is_inspect_mode = False
            return None
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for c in cards:
                if c.get_screen_rect().collidepoint(mouse_pos):
                    card_info_popup = {'card': c, 'scroll_y': 0}
                    sound_manager.play_sfx('ui_click')
                    break
            # Also allow clicking on stacks or anything else
        
        # If card info is open inside inspect mode, allow closing it
        if card_info_popup:
            if event.type in [pygame.MOUSEBUTTONDOWN]:
                if not getattr(card_info_popup, 'rect', pygame.Rect(0,0,0,0)).collidepoint(mouse_pos):
                    card_info_popup = None
                    sound_manager.play_sfx('ui_click')
            return None
            
        return None
        
    if not game_over and not you_won and not is_modal_ui_active and not (score_update_animation and score_update_animation.is_active):
        if inspect_button.handle_event(event, mouse_pos):
            is_inspect_mode = True
            sound_manager.play_sfx('ui_click')
            return None
    
    
    is_modal_ui_active = (
        ingame_menu_open or show_help_popup or card_info_popup or
        show_buff_selection or show_buff_inventory or show_debuff_popup or
        show_effects_history or show_boss_outcome_popup or show_shop or show_modifier_list or
        show_jumper_debuff_choice
    )
    
    # --- ADDED: JUMPER DEBUFF CHOICE HANDLING ---
    if show_jumper_debuff_choice:
        for i, btn in enumerate(jumper_choice_buttons):
            if btn.handle_event(event, mouse_pos):
                chosen_debuff_id = jumper_debuff_choices[i]
                db.apply_debuff(chosen_debuff_id, sys.modules[__name__]) 
                if chosen_debuff_id in sys.modules[__name__].active_debuffs:
                    sys.modules[__name__].active_debuffs[chosen_debuff_id]['duration'] = 99
                
                temporary_boss_debuffs.append(chosen_debuff_id)
                
                show_jumper_debuff_choice = False
                # REMOVED: continue_turn_after_animation(0) 
                # Removing this line allows the player to take their turn after choosing.
                return None
        return None # Consume all other input
    # --- END JUMPER MODIFICATION ---
    
    if show_shop:
        # Check if animation is completing (going out)
        if shop_anim.direction == -1 and not shop_anim.is_active:
            show_shop = False
            sound_manager.revert_to_previous_music()
        
        clicked_button_key = None
        for key, btn in shop_buttons.items():
            if btn.handle_event(event, mouse_pos):
                clicked_button_key = key
                break
        if clicked_button_key:
            success = False
            if clicked_button_key == 'exit':
                sound_manager.play_sfx('ui_click')
                shop_anim.start()
                shop_anim.direction = -1
                success = True
            elif clicked_button_key == 'reroll' and coins >= 1:
                coins -= 1; initialize_shop_items(); sound_manager.play_sfx('ui_click'); success = True
            elif clicked_button_key == 'buy_buff' and not shop_buff_sold and coins >= 5:
                coins -= 5
                buff_inventory.append(shop_buff_choice)
                shop_buff_sold = True
                sound_manager.play_sfx('buff_select')
                success = True
            elif clicked_button_key == 'life_1' and coins >= 3:
                _handle_buy_one_life(); success = True
            elif clicked_button_key == 'life_10' and coins >= 25:
                _handle_buy_ten_lives(); success = True
            elif clicked_button_key == 'split' and coins >= 8:
                _handle_buy_split(); success = True
            elif clicked_button_key == 'card' and coins >= 12:
                _handle_buy_card(); success = True
            
            if success:
                shop_flash_effect = {'key': clicked_button_key, 'timer': 300, 'color': (255, 255, 220)}
            else:
                shop_flash_effect = {'key': clicked_button_key, 'timer': 300, 'color': (255, 100, 100)}
                sound_manager.play_sfx('error')
            return None
        if is_modal_ui_active:
             return None

    if tutorial_manager and tutorial_manager.is_active:
        if tutorial_manager.handle_event(event, mouse_pos):
            return None 
    
    if silhouette_generation_animation and silhouette_generation_animation.is_active:
        return None

    if show_boss_outcome_popup:
        is_clickable = not (outcome_popup_anim and outcome_popup_anim.is_active)
        if is_clickable and boss_outcome_ok_button.handle_event(event, mouse_pos):
            was_won = boss_outcome_info.get('won', False)
            boss_manager.end_boss_fight(sys.modules[__name__], won=was_won)
            if tutorial_manager and tutorial_manager.is_active and 'post_boss_info' not in tutorial_manager.completed_triggers:
                tutorial_manager._set_step('post_boss_info')
            if was_won:
               
                score = score_before_boss
                last_product = last_product_before_boss
                
            show_boss_outcome_popup = False
            boss_outcome_info = {}
            if not game_over and not you_won:
                continue_turn_after_animation(0)

    if card_info_popup:
        if handle_card_info_popup_input(event, mouse_pos):
            return None 

        if event.type == pygame.MOUSEBUTTONDOWN:
            scale_name = options.game_settings.get('text_scale', 'Small')
            scale = options.TEXT_SCALES.get(scale_name, 1.0)
            num_cards = len([card_info_popup] + card_info_popup.stacked_cards)
            box_w = int(580 * scale)
            box_h = int(450 * scale) if num_cards <= 5 else int(700 * scale)
            popup_rect = pygame.Rect((config.VIRTUAL_WIDTH - box_w) / 2, (config.VIRTUAL_HEIGHT - box_h) / 2, box_w, box_h)
            
            if event.button == 3 or (event.button == 1 and not popup_rect.collidepoint(mouse_pos)):
                card_info_popup = None
                card_info_scrollbar_dragging = False
                return None
        
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            card_info_popup = None
            card_info_scrollbar_dragging = False
            return None

        return None

    if boss_intro_animation and boss_intro_animation.is_active: return None

    if show_help_popup:
        if help_popup_back_button.handle_event(event, mouse_pos) or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
            show_help_popup = False
            ingame_menu_open = True
        for name, btn in help_popup_tabs.items():
            if btn.handle_event(event, mouse_pos):
                help_active_tab = name
                break
        return None

    if show_effects_history:
        if event.type == pygame.MOUSEWHEEL:
            effects_history_scroll_offset -= event.y * 30
        if effects_history_back_button.handle_event(event, mouse_pos):
            show_effects_history = False
        return None

    if show_debuff_popup:
        # ONLY handle the "OK" button click here.
        # The animation completion and debuff application are
        # correctly handled in the main update() loop.
        if debuff_popup_ok_button.handle_event(event, mouse_pos):
            debuff_popup_anim.start()
            debuff_popup_anim.direction = -1
        return None # Consume all other input

    if show_buff_inventory:
        # Stop Condition: Close via back button, ESC, or TAB
        if buff_inventory_back_button.handle_event(event, mouse_pos) or (event.type == pygame.KEYDOWN and (event.key == pygame.K_ESCAPE or event.key == pygame.K_TAB)):
            sound_manager.play_sfx('ui_click')
            show_buff_inventory = False
            # REMOVED: No longer need to stop a looping sound
            # sound_manager.stop_channel(held_buff_info.get('hold_channel'))
            held_buff_info.clear()
            return None

        if buff_inventory:
                # Stop Condition: Scrolling with the mouse wheel
            if event.type == pygame.MOUSEWHEEL and buff_inventory_scroll_anim['timer'] <= 0:
                    scroll_direction = -1 if event.y > 0 else 1
                    num_buffs = len(buff_inventory)
                    if num_buffs > 1:
                        sound_manager.play_sfx('card_slide')
                        # REMOVED: No longer need to stop a looping sound
                        # sound_manager.stop_channel(held_buff_info.get('hold_channel'))
                        held_buff_info.clear()

                        buff_inventory_top_card_index = (buff_inventory_top_card_index + scroll_direction + num_buffs) % num_buffs
                        buff_inventory_scroll_anim['timer'] = buff_inventory_scroll_anim['duration']
                        buff_inventory_scroll_anim['direction'] = scroll_direction
                    return None

            card_w, card_h = 300, 420
            top_card_rect = pygame.Rect(0, 0, card_w, card_h)
            top_card_rect.center = (config.VIRTUAL_WIDTH / 2, config.VIRTUAL_HEIGHT / 2)

            # Start Condition: Pressing the left mouse button
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and top_card_rect.collidepoint(mouse_pos):
                if not held_buff_info.get('is_shattering'):
                    sound_manager.play_sfx('ui_click')
                    # MODIFICATION: Play the hold sound once, don't loop
                    sound_manager.play_sfx('buff_hold')
                    
                    top_buff_id = buff_inventory[buff_inventory_top_card_index]

                    # MODIFICATION: Simplified held_buff_info, no channel needed
                    held_buff_info = {
                        'id': top_buff_id,
                        'start_time': pygame.time.get_ticks(),
                    }
                return None # Consume the event

            # Stop Condition: Releasing the left mouse button
            if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                if 'start_time' in held_buff_info:
                    # REMOVED: No looping sound to stop
                    # sound_manager.stop_channel(held_buff_info.get('hold_channel'))
                    held_buff_info.clear()
                return None # Consume the event

        return None
    
    if show_buff_selection:
    # Check if animation is completing (going out)
      if buff_selection_anim.direction == -1 and not buff_selection_anim.is_active:
        show_buff_selection = False
        sound_manager.revert_to_previous_music()
        held_buff_choice_info.clear()  # Clean up hold state
        buff_choice_shatter_particles.clear()
    
    # Only handle buff selection input if not shattering
      if not held_buff_choice_info.get('is_shattering'):
        # Handle mouse button down - start holding
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, btn in enumerate(buff_choice_buttons):
                if btn.rect.collidepoint(mouse_pos):
                    # sound_manager.play_sfx('ui_click')  <-- REMOVE
                    # sound_manager.play_sfx('buff_hold') <-- REMOVE
                    held_buff_choice_info = {
                        'id': buff_choices[i],
                        'start_time': pygame.time.get_ticks(),
                        'button_index': i,
                        'hold_channel': None,     # <--- ADD
                        'played_tap_sound': False # <--- ADD
                    }
                    return None  # Consume the event
        
        # Handle mouse button up - cancel hold
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if 'start_time' in held_buff_choice_info:
                # --- START MODIFICATION ---
                # Stop the holding sound if it was playing
                hold_channel = held_buff_choice_info.get('hold_channel')
                if hold_channel:
                    hold_channel.stop()

                # If we released *before* the hold sound started, it's a tap.
                if not held_buff_choice_info.get('played_tap_sound'):
                     sound_manager.play_sfx('ui_click')
                # --- END MODIFICATION ---
                
                held_buff_choice_info.clear()
                return None  # Consume the event
    
      return None  # Block all other input while buff selection is open
    
    if show_modifier_list:
        if event.type == pygame.MOUSEWHEEL:
            modifier_list_scroll_offset -= event.y * 30
        if modifier_list_back_button.handle_event(event, mouse_pos) or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
            show_modifier_list = False
        return None
    
    if ingame_menu_open:
        if ingame_menu_buttons['resume'].handle_event(event, mouse_pos) or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE): 
            ingame_menu_open = False
        elif ingame_menu_buttons['settings'].handle_event(event, mouse_pos):
          sound_manager.play_sfx('ui_click')
          ingame_menu_open = False
          return {'action': 'open_settings', 'background': sky_background}
        elif ingame_menu_buttons['help'].handle_event(event, mouse_pos):
            sound_manager.play_sfx('ui_click')
            ingame_menu_open = False
            show_help_popup = True
            help_active_tab = 'basic'
        elif ingame_menu_buttons['main_menu'].handle_event(event, mouse_pos):
            sound_manager.play_sfx('ui_click')
            save_game()
            ingame_menu_open = False
            
            if dating_mode_active:
                # Return to Dating Menu; do NOT trigger game over/loss
                sound_manager.play_adaptive_music('main_menu') 
                return {'action': 'back_to_dating_menu'}
            else:
                sound_manager.play_adaptive_music('main_menu')
                return {'new_state': 'landing'}
        return None
    
    if is_modal_ui_active:
        hovered_info_panel_text = None
        hovered_split_text = False
        hovered_score_text = False
        hovered_last_product_text = False
        hovered_boss_name = False
        hovered_map_event_info = None
        show_card_tooltip = False
        if hovered_card:
            parent = find_top_level_parent(hovered_card)
            if parent: parent.is_hovered_by_mouse = False
            hovered_card = None
    else:
        hovered_info_panel_text = None
        if 'coins_panel' in globals():
            coins_panel.handle_event(event, mouse_pos)
            if coins_panel.is_hovered:
                hovered_info_panel_text = coins_panel.tooltip_text

        if 'splits_panel' in globals():
            splits_panel.handle_event(event, mouse_pos)
            if splits_panel.is_hovered:
                hovered_info_panel_text = splits_panel.tooltip_text

        if 'turn_panel' in globals():
            turn_panel.handle_event(event, mouse_pos)
            if turn_panel.is_hovered:
                hovered_info_panel_text = turn_panel.tooltip_text

        hovered_split_text = split_text_rect.collidepoint(mouse_pos) if split_text_rect else False
        
        if current_boss:
            hovered_score_text = False
            hovered_last_product_text = False
        else:
            hovered_score_text = score_text_rect.collidepoint(mouse_pos) if score_text_rect else False
            if options.game_settings.get('scoring_operation', 'multiply') == 'multiply':
              hovered_last_product_text = last_product_text_rect.collidepoint(mouse_pos) if last_product_text_rect else False
            else:
               hovered_last_product_text = False
            
        hovered_boss_name = boss_name_rect.collidepoint(mouse_pos) if boss_name_rect else False

        hovered_map_event_info = None
        if event.type == pygame.MOUSEMOTION and not hide_map_ui:
            for map_index, rect in map_icon_rects.items():
                if rect.collidepoint(mouse_pos):
                    event_data = game_map[map_index]
                    text, width = "Unknown Event", 250
                    if event_data['type'] == mg.SPLIT: text = f"Gain One Split :)"
                    elif event_data['type'] == mg.EMPTY: text = "Nothing ever happens..."
                    elif event_data['type'] == mg.BUFF: text = "Choose one of three buffs :D "
                    elif event_data['type'] == mg.DEBUFF: text = "Receive a debuff >:)"
                    elif event_data['type'] == mg.BOSS: text = "Boss, Big Boss"
                    elif event_data['type'] == mg.STORE: text = "buy things here"
                    hovered_map_event_info = {'text': text, 'width': width}; break

    is_paused_for_multiply = (
        animation_active or (scoring_animation and scoring_animation.is_active) or
        (score_update_animation and score_update_animation.is_active) or
        (intro_animation and intro_animation.is_active) or
        scoring_phase_state != 'idle' or
        (boss_intro_animation and boss_intro_animation.is_active)
    )
    is_paused_by_tutorial = (
        tutorial_manager and tutorial_manager.is_active and
        tutorial_manager.steps[tutorial_manager.current_step_index]['id'] != 'waiting_for_event'
    )
    is_fully_paused = is_paused_for_multiply or is_paused_by_tutorial or is_modal_ui_active

    list_btn_disabled = is_fully_paused
    menu_btn_disabled = is_fully_paused
    history_btn_disabled = is_fully_paused
    multiply_btn_disabled = is_fully_paused and not (is_paused_by_tutorial and tutorial_manager.steps[tutorial_manager.current_step_index]['target'] == 'multiply_button')
    buffs_btn_disabled = (is_fully_paused or not buff_inventory) and not (is_paused_by_tutorial and tutorial_manager.steps[tutorial_manager.current_step_index]['target'] == 'buffs_button')
    can_interact_with_cards = not is_fully_paused or (is_paused_by_tutorial and tutorial_manager.steps[tutorial_manager.current_step_index]['id'] in ['tap_card', 'split_gained', 'stack_created'])

    
    if not is_modal_ui_active:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE: ingame_menu_open = True; return None
            # --- ADDED: JUMPER ZOOM ---
            if event.key == pygame.K_SPACE and 'jumper_win' in permanent_buffs:
                is_zoomed = True
            # --- END JUMPER ZOOM ---
            if event.key == pygame.K_TAB:
                if not buffs_btn_disabled:
                    show_buff_inventory = True
                    buff_inventory_scroll_offset = 0
                    if tutorial_manager and tutorial_manager.is_active:
                        current_step = tutorial_manager.steps[tutorial_manager.current_step_index]
                        if current_step['id'] == 'buff_gained':
                            tutorial_manager.advance_step()
                    return None
        # --- ADDED: JUMPER ZOOM ---
        if event.type == pygame.KEYUP:
            if event.key == pygame.K_SPACE:
                is_zoomed = False
        
        if event.type == pygame.MOUSEMOTION:
            zoom_target = mouse_pos
        # --- END JUMPER ZOOM ---
    if ingame_menu_toggle_button.handle_event(event, mouse_pos, disabled=menu_btn_disabled): 
        ingame_menu_open = True; return None
    
   
   
    if effects_history_btn.handle_event(event, mouse_pos, disabled=history_btn_disabled):
        show_effects_history = True; effects_history_scroll_offset = 0; return None

    if multiply_btn.handle_event(event, mouse_pos, disabled=multiply_btn_disabled):
        if tutorial_manager and tutorial_manager.is_active:
            current_step = tutorial_manager.steps[tutorial_manager.current_step_index]
            if current_step['id'] == 'multiply':
                tutorial_manager.advance_step()
        
        multiply_btn.start_cooldown()
        start_turn()

    if buffs_btn.handle_event(event, mouse_pos, disabled=buffs_btn_disabled):
        if tutorial_manager and tutorial_manager.is_active:
          current_step = tutorial_manager.steps[tutorial_manager.current_step_index]
          if current_step['id'] == 'buff_gained':
            tutorial_manager.advance_step()
    
        show_buff_inventory = True
        buff_inventory_top_card_index = 0
        buff_inventory_scroll_anim['timer'] = 0.0
        return None

    if ingame_menu_toggle_button.handle_event(event, mouse_pos, disabled=menu_btn_disabled): 
        ingame_menu_open = True; return None
    
    if can_interact_with_cards:
        if event.type == pygame.MOUSEWHEEL and hovered_card:
           top_level_card = find_top_level_parent(hovered_card)
           if top_level_card and top_level_card.stacked_cards:
              current_time = pygame.time.get_ticks()
              if current_time - last_scroll_time < 250:
                scroll_chain_count += 1
              else:
                scroll_chain_count = 1
              last_scroll_time = current_time

              intensity = min(1.0, scroll_chain_count / 4.0)
              original_stack = [top_level_card] + top_level_card.stacked_cards
              props_to_swap = [(c.value, c.clicks, c.lives, c.statuses) for c in original_stack]

              if event.y > 0:
               props_to_swap.insert(0, props_to_swap.pop())
              else:
               props_to_swap.append(props_to_swap.pop(0))

              for i, card in enumerate(original_stack):
                card.value, card.clicks, card._lives, card.statuses = props_to_swap[i]

              handle_card_scroll_animation(original_stack, intensity, event.y)
              top_level_card._mark_dirty()

              return None

        newly_hovered = None
        if not holding_card:
             for card in reversed(cards):
                  stack_to_check = [card] + card.stacked_cards
                  for i in range(len(stack_to_check) - 1, -1, -1):
                    c = stack_to_check[i]
                    if c.get_screen_rect().collidepoint(mouse_pos):
                        newly_hovered = c
                        break
                  if newly_hovered:
                    break

        if hovered_card != newly_hovered:
            if hovered_card:
                parent = find_top_level_parent(hovered_card)
                if parent: parent.is_hovered_by_mouse = False

            hovered_card = newly_hovered
            show_card_tooltip = False

            if newly_hovered:
                sound_manager.play_sfx('hover')

            if hovered_card:
                parent = find_top_level_parent(hovered_card)
                if parent: parent.is_hovered_by_mouse = True
                card_hover_start_time = pygame.time.get_ticks()

        if event.type == pygame.MOUSEBUTTONDOWN:
            if hovered_card and not holding_card:
                top_level_card = find_top_level_parent(hovered_card)
                if top_level_card:
                    if event.button == 1:
                        holding_card = top_level_card; hold_start_time = pygame.time.get_ticks()
                        holding_card.is_hovered_by_mouse = False; hovered_card = None
                    elif event.button == 3: 
                        sound_manager.play_sfx('ui_click')
                        card_info_popup = top_level_card; card_info_scroll_offset = 0
        
        if event.type == pygame.MOUSEBUTTONUP and holding_card and event.button == 1:
            clicked_card = None
            stack_to_check = [holding_card] + holding_card.stacked_cards
            for i in range(len(stack_to_check) - 1, -1, -1):
                c = stack_to_check[i]
                if c.get_screen_rect().collidepoint(mouse_pos): clicked_card = c; break
            
            # --- THIS IS THE FIX ---
            if clicked_card and pygame.time.get_ticks() - hold_start_time < 1500:
                # Check for Witch's Curse debuff
                if 'witchs_curse' in active_debuffs:
                    clicked_card.value = 1
                    clicked_card.flash_timer = 60 # Add a flash effect
                    clicked_card._mark_dirty()
                    # Remove the debuff after it's used
                    del active_debuffs['witchs_curse']
                    sound_manager.play_sfx('debuff') # Play a sound
                    # Show a modifier animation
                    bf.show_modifier_animation(sys.modules[__name__], "Cursed!", clicked_card, color=(150, 50, 200))
                else:
                    # If not cursed, tap as normal
                    clicked_card.tap()
            # --- END FIX ---
            
            holding_card = None
            
    return None

def start_turn():
    global scoring_animation, active_buffs, score, active_debuffs, game_speed_multiplier, show_boss_outcome_popup, boss_outcome_info, current_boss, is_turn_processing, current_play_style, mixed_styles, boss_hp_text_rect
    
    
    if is_turn_processing:
        return
    is_turn_processing = True

    if options.game_settings.get('presents_mode', False):
        for card in get_all_cards():
            if card.alive and card.is_gift:
                bonus = random.randint(-3, 3)
                card.value += bonus
                card._mark_dirty()
                # Show an animation to let the player know the gift gave a bonus
                bf.show_modifier_animation(sys.modules[__name__], f"+{bonus} Gift!", card, color=(255, 100, 100))

    # --- FIX 2: Check ALL bosses for victory/defeat conditions ---
    if current_boss:
        boss_id = current_boss.get('id')
        boss_info = boss_manager.BOSS_DATA.get(boss_id)
       
        # Removed the "boss_id != 'gambler'" check so logic runs for everyone
        if boss_info and 'check_victory_condition' in boss_info:
            won = boss_info['check_victory_condition'](sys.modules[__name__])
            if won:
                trigger_boss_outcome(won=True)
                return
            else:
                # If victory check failed, check if turns ran out
                if current_boss.get('turns_left', 1) <= 1:
                    trigger_boss_outcome(won=False)
                    return
                # If turns remain, continue the turn normally (allows player to play cards)
                else:
                    continue_turn_after_animation(0)
                    return
    
    target_rect = score_text_rect
    if current_boss and boss_hp_text_rect:
        target_rect = boss_hp_text_rect
    elif not score_text_rect:
        target_rect = pygame.Rect(0,0,1,1)
        target_rect.center = (config.VIRTUAL_WIDTH / 2, 110)

    game_state_for_anim = {
        'game_module': sys.modules[__name__],
        'current_boss': current_boss,
        'permanent_buffs': permanent_buffs,
        'active_debuffs': active_debuffs,
        'score': score,
        'fortiori_prefix': fortiori_prefix,
        'fortiori_index': fortiori_index,
        'play_style': current_play_style, 
        'mixed_styles': mixed_styles,
    }

    if score_text_rect:
        anim_start_pos = (score_text_rect.centerx, score_text_rect.bottom + 20)
        anim_end_pos = (anim_start_pos[0], anim_start_pos[1] - 50)

        if not current_boss and 'diminisher_loss' in permanent_debuffs:
            modifier_animations.append(animations.ScoreModifierAnimation(
                "Target Score x2", 
                anim_start_pos, 
                anim_end_pos, 
                options.THEME_DATA[options.game_settings['active_theme']]['ui']['red'], 
                assets.fonts['small']
            ))

        if 'lords_greed' in active_debuffs:
            modifier_animations.append(animations.ScoreModifierAnimation(
                "Target Score x1.1", 
                anim_start_pos, 
                anim_end_pos, 
                options.THEME_DATA[options.game_settings['active_theme']]['ui']['red'], 
                assets.fonts['small'], 
                delay=200
            ))

    if not current_boss and sky_background: 
        sky_background.trigger_boss_transition(False)

    debuffs_to_remove = []
    for debuff_id, data in active_debuffs.items():
        if 'duration' in data:
            data['duration'] -= 1
            if data['duration'] <= 0: debuffs_to_remove.append(debuff_id)
    for debuff_id in debuffs_to_remove: del active_debuffs[debuff_id]

    buffs_to_remove = []
    for buff_id, data in active_buffs.items():
        if 'duration' in data:
            data['duration'] -= 1
            if data['duration'] <= 0: buffs_to_remove.append(buff_id)
    for buff_id in buffs_to_remove: del active_buffs[buff_id]

    game_speed_multiplier = 1.0

    if 'nrg_drink' in active_buffs:
        game_speed_multiplier *= 10.0

    if 'granny' in active_debuffs:
        game_speed_multiplier *= 0.25 
    if 'humbling_blow' in active_debuffs:
        target = db.get_random_card(sys.modules[__name__], 1)
        if target:
            target[0].statuses.add('voided_turn')
            target[0]._mark_dirty()

    if current_play_style == 'Frosty Heights' or 'Frosty Heights' in mixed_styles:
        for card in get_all_cards():
            if not card.alive: continue

            if card.is_frozen:
                card.shatter_timer -= 1
                if card.shatter_timer <= 0:
                    card.trigger_shatter_effect(sky_background)
            else:
                card.freeze_timer -= 1
                if card.freeze_timer <= 0:
                    card.is_frozen = True
                    card.shatter_timer = 5
                    card.flash_timer = 60
                    bf.show_modifier_animation(sys.modules[__name__], "Frozen!", card, color=(180, 220, 255))
            card._mark_dirty()

    cards_to_kill = []
    for card in get_all_cards():
        debuffs_on_card = list(card.debuff_timers.keys())

        for status_id in debuffs_on_card:
            card.debuff_timers[status_id] -= 1
            if card.debuff_timers[status_id] <= 0:
                card.statuses.discard(status_id)
                card._mark_dirty()
                del card.debuff_timers[status_id]
                if status_id == 'marked_for_death':
                    cards_to_kill.append(card)
    for card in cards_to_kill:
        card.trigger_shatter_effect(sky_background)

    if 'the_plague' in active_debuffs:
        newly_plagued = set()
        for i, parent_card in enumerate(cards):
            cards_in_this_stack = [parent_card] + parent_card.stacked_cards
            for card in cards_in_this_stack:
                if 'plagued' in card.statuses:
                    if card.value > 1:
                        card.value -= 1
                        card.flash_timer = 30
                        card._mark_dirty()
                       
                               
                                
                        if card.value == 1:
                            if i > 0:
                                left_neighbor_stack = [cards[i-1]] + cards[i-1].stacked_cards
                                if not any('plagued' in c.statuses for c in left_neighbor_stack):
                                    newly_plagued.add(cards[i-1])

                            if i < len(cards) - 1:
                                right_neighbor_stack = [cards[i+1]] + cards[i+1].stacked_cards
                                if not any('plagued' in c.statuses for c in right_neighbor_stack):
                                    newly_plagued.add(cards[i+1])
        for card_to_infect in newly_plagued:
            card_to_infect.statuses.add('plagued')
            card_to_infect.flash_timer = 60
            card_to_infect._mark_dirty()
    if any('specter' in c.statuses for c in get_all_cards()):
        for c in get_all_cards():
            if c.alive and 'specter' not in c.statuses:
                c.value = max(1, c.value-1)
                c._mark_dirty()

    for card in get_all_cards():
        if 'veteran' in card.statuses:
            card.value += 2
            card.flash_timer = 30
            card._mark_dirty()
            bf.show_modifier_animation(sys.modules[__name__], "+2 Veteran", card)

    if 'countryside_robbery' in active_buffs:
        if turn_count > 0 and not current_boss:
            original_score = score
            score //= turn_count
            bf.show_modifier_animation(sys.modules[__name__], f"Score / {turn_count} = {score - original_score}", color=options.THEME_DATA[options.game_settings['active_theme']]['ui']['red'])
        del active_buffs['countryside_robbery']

    cards_to_animate = [c for c in get_all_cards() if c.alive and 'blackout' not in c.statuses and 'voided_turn' not in c.statuses]
    
    if cards_to_animate:
        if 'road_sign_win' in permanent_buffs:
            for c in cards_to_animate:
                risk_val = c.get_risk_percentage()
                if risk_val > 0:
                    c.temp_road_sign_bonus = risk_val
                    c.value += risk_val
                    c._mark_dirty()
        sound_manager.play_sfx('multiply')
        scoring_animation = animations.ScoringAnimation(
            cards_to_animate,
            assets.fonts['font'],
            assets.fonts['large'],
            assets.font_path_pixel,
            sound_manager,
            game_state_for_anim,
            travel_end_rect=target_rect,
            play_style=current_play_style, 
            mixed_styles=mixed_styles      
        )
    else:
        scoring_animation = None
        continue_turn_after_animation(0)
        
def update(dt):
    global show_buff_selection, show_debuff_popup, show_shop, current_debuff_info
    global cards, animation_active, holding_card, scoring_animation, score_update_animation, game_over, screen_shake, cards_lost, show_card_tooltip, game_over_sound_triggered, score_pixel_anim, last_prod_pixel_anim, scoring_phase_state, score_travel_animation, score_blink_timer, pending_product, pending_score, score, last_product, modifier_animations, active_buffs, game_speed_multiplier, held_buff_info, show_buff_inventory, permanent_debuffs, boss_hp_pixel_anim, pending_boss_hp, max_cards_this_run, buffs_used_this_run, pending_scored_card_count, win_music_triggered, you_won, current_boss, sky_background, is_chill_mode, score_transition_animation, achieved_milestones, fortiori_prefix, fortiori_index, boss_hp_text_rect
    global map_scroll_offset, target_map_scroll_offset, map_timeline_anim_timer, timekeeper_timer, game_speed_multiplier
    global held_buff_choice_info, buff_choice_shatter_particles 
    global request_video_mode_change

    

    if request_video_mode_change:
        new_res = request_video_mode_change['resolution']
        is_fs = request_video_mode_change['fullscreen']
        
        # Force the Pygame display to change with proper scaling flags
        flags = pygame.DOUBLEBUF | pygame.HWSURFACE
        if is_fs:
            flags |= pygame.FULLSCREEN | pygame.SCALED
        else:
            flags |= pygame.RESIZABLE | pygame.SCALED
            
        pygame.display.set_mode(new_res, flags)
        
        # Post a VIDEORESIZE event to force main.py to recalculate viewport and mouse scaling
        pygame.event.post(pygame.event.Event(pygame.VIDEORESIZE, {'size': new_res, 'w': new_res[0], 'h': new_res[1]}))
        
        # Clear the request so it doesn't loop forever
        request_video_mode_change = None
        
    modifier_animations = [anim for anim in modifier_animations if anim.is_active]

    # ... (Buff selection logic remains unchanged, omitted for brevity) ...
    if show_buff_selection and held_buff_choice_info.get('start_time'):
        if held_buff_choice_info.get('is_shattering'):
            held_buff_choice_info['shatter_timer'] -= dt
            for p in buff_choice_shatter_particles[:]:
                p.update(dt)
                if p.life <= 0:
                    buff_choice_shatter_particles.remove(p)
            if held_buff_choice_info['shatter_timer'] <= 0:
                chosen_buff_id = held_buff_choice_info.get('id')
                if chosen_buff_id:
                    sound_manager.play_sfx('buff_select')
                    buff_inventory.append(chosen_buff_id)
                    bf.show_modifier_animation(sys.modules[__name__], f"Stored: {bf.BUFF_DATA[chosen_buff_id]['name']}")
                held_buff_choice_info.clear()
                buff_choice_shatter_particles.clear()
                buff_selection_anim.start()
                buff_selection_anim.direction = -1
        else:
            mouse_pressed = pygame.mouse.get_pressed()
            button_index = held_buff_choice_info.get('button_index')
            if button_index is not None and mouse_pressed[0]:
                mouse_pos = pygame.mouse.get_pos()
                scale_x = config.VIRTUAL_WIDTH / pygame.display.get_surface().get_width()
                scale_y = config.VIRTUAL_HEIGHT / pygame.display.get_surface().get_height()
                mouse_pos = (int(mouse_pos[0] * scale_x), int(mouse_pos[1] * scale_y))
                btn_rect = buff_choice_buttons[button_index].rect
                if btn_rect.collidepoint(mouse_pos):
                    HOLD_DURATION_MS = 1000
                    TAP_THRESHOLD_MS = 150 
                    elapsed_time = pygame.time.get_ticks() - held_buff_choice_info['start_time']
                    if elapsed_time > TAP_THRESHOLD_MS and not held_buff_choice_info.get('hold_channel') and not held_buff_choice_info.get('played_tap_sound'):
                        ch = sound_manager.play_sfx('buff_hold', return_channel=True)
                        held_buff_choice_info['hold_channel'] = ch
                        held_buff_choice_info['played_tap_sound'] = True
                    if elapsed_time >= HOLD_DURATION_MS:
                        hold_channel = held_buff_choice_info.get('hold_channel')
                        if hold_channel: hold_channel.stop()
                        sound_manager.play_sfx('card_split')
                        held_buff_choice_info['is_shattering'] = True
                        held_buff_choice_info['shatter_timer'] = 0.5
                        buff_choice_shatter_particles.clear()
                        card_surface = buff_choice_surfaces[button_index]
                        card_w, card_h = card_surface.get_size()
                        pw, ph = 12, 12
                        for y in range(0, card_h, ph):
                            for x in range(0, card_w, pw):
                                pos = (btn_rect.x + x, btn_rect.y + y)
                                dx = (pos[0] + pw/2) - btn_rect.centerx
                                dy = (pos[1] + ph/2) - btn_rect.centery
                                dist = math.hypot(dx, dy) or 1
                                vel_x = (dx/dist) * random.uniform(80, 150)
                                vel_y = (dy/dist) * random.uniform(80, 150) - 200
                                p = Particle(pos, (vel_x, vel_y), life=random.uniform(1.0, 2.0),
                                           size=random.uniform(6, 10), color=(200, 255, 220), gravity=500)
                                buff_choice_shatter_particles.append(p)
                else:
                    hold_channel = held_buff_choice_info.get('hold_channel')
                    if hold_channel: hold_channel.stop()
                    held_buff_choice_info.clear()
    
    if show_buff_selection and buff_selection_anim:
        buff_selection_anim.update(dt)
        if not buff_selection_anim.is_active and getattr(buff_selection_anim, 'direction', 0) == -1:
            show_buff_selection = False
            sound_manager.revert_to_previous_music()
            setattr(buff_selection_anim, 'direction', 0)
    if show_debuff_popup and debuff_popup_anim:
      debuff_popup_anim.update(dt)
      if not debuff_popup_anim.is_active and getattr(debuff_popup_anim, 'direction', 0) == -1:
        if current_debuff_info:
            effects_history.append({
                'turn': turn_count,
                'type': 'debuff',
                'name': current_debuff_info.get('name', 'Unknown Debuff'),
                'description': current_debuff_info.get('description', '')
            })
            db.apply_debuff(current_debuff_info['id'], sys.modules[__name__])
            current_debuff_info = None
        show_debuff_popup = False
        sound_manager.revert_to_previous_music()
        setattr(debuff_popup_anim, 'direction', 0)
    if show_shop and shop_anim:
        shop_anim.update(dt)
        if not shop_anim.is_active and getattr(shop_anim, 'direction', 0) == -1:
            show_shop = False
            setattr(shop_anim, 'direction', 0)

    base_speed = 1.0
    if 'timekeeper_win' in permanent_buffs:
        base_speed = 2.0
    elif 'timekeeper_loss' in permanent_debuffs:
        base_speed = 0.25
    
    game_speed_multiplier = base_speed
    
    if 'nrg_drink' in active_buffs:
        game_speed_multiplier *= 10.0
    if 'granny' in active_debuffs:
        game_speed_multiplier *= 0.25

    if current_boss and current_boss['id'] == 'timekeeper':
        timekeeper_timer -= dt / 1000.0 
        if timekeeper_timer <= 0:
            game_speed_multiplier = random.choice([0.25, 2.0])
            timekeeper_timer = random.uniform(3, 5)
            bf.show_modifier_animation(sys.modules[__name__], f"Speed: {game_speed_multiplier}x!")

    # --- KEY FIX: SEPARATE LOGIC SPEED FROM VISUAL SPEED ---
    logic_dt = dt * game_speed_multiplier 
    
    # Cap the dt passed to background effects to avoid physics explosion
    # 50ms is roughly 3x speed, which looks fast but remains stable
    visual_dt = min(logic_dt, 50) 

    target_variant = None

    if show_buff_inventory and buff_inventory_scroll_anim['timer'] > 0:
        buff_inventory_scroll_anim['timer'] = max(0.0, buff_inventory_scroll_anim['timer'] - logic_dt)
    if you_won: target_variant = 'win'
    elif game_over: target_variant = 'game_over'
    elif show_shop: target_variant = 'shop'
    elif show_buff_selection or show_debuff_popup: target_variant = 'popup'
    elif current_boss: target_variant = 'boss'
    else:
        if sky_background: target_variant = 'night' if sky_background.night_intensity > 0.5 or is_chill_mode else 'day'
    if target_variant and sound_manager.current_track_variant != target_variant:
        sound_manager.play_adaptive_music(target_variant)
        
    if silhouette_generation_animation and silhouette_generation_animation.is_active:
        sky_background.update(visual_dt, turn_count, bool(current_boss), is_chill_mode, score, get_turns_until_next_boss(), get_turns_since_last_boss(), False)
        silhouette_generation_animation.update(visual_dt)
        if not silhouette_generation_animation.is_active and intro_animation: intro_animation.start()
        return
        
    map_timeline_anim_timer += logic_dt
    map_scroll_offset = target_map_scroll_offset
    is_scoring_phase = scoring_phase_state != 'idle' or \
        (scoring_animation and scoring_animation.is_active) or \
        (score_update_animation and score_update_animation.is_active) or \
        (score_travel_animation and score_travel_animation.is_active) or \
        (boss_hp_pixel_anim and boss_hp_pixel_anim.is_active) or \
        (score_transition_animation and score_transition_animation.is_active)
        
    # Pass the CLAMPED visual_dt to the background
    if sky_background: sky_background.update(visual_dt, turn_count, bool(current_boss), is_chill_mode, score, get_turns_until_next_boss(), get_turns_since_last_boss(), is_scoring_phase)
    
    if boss_intro_animation and boss_intro_animation.is_active:
        boss_intro_animation.update(logic_dt) 
        if not boss_intro_animation.is_active and tutorial_manager and tutorial_manager.is_active: tutorial_manager.check_triggers()
        return 
    
    if hovered_card and not show_card_tooltip and not holding_card and pygame.time.get_ticks() - card_hover_start_time > 500: show_card_tooltip = True
    if fire_system: fire_system.update(logic_dt)
    if screen_shake and screen_shake.is_active: screen_shake.update(logic_dt)
    if intro_animation and intro_animation.is_active:
        intro_animation.update(logic_dt)
        for card in get_all_cards():
            if card.pop_in_animation.is_active: card.pop_in_animation.update(logic_dt)
        if not intro_animation.is_active and tutorial_manager: tutorial_manager.start()
        return
    if tutorial_manager and tutorial_manager.is_active:
        tutorial_manager.check_triggers()
        tutorial_manager.update(logic_dt)
    for card in get_all_cards():
        if card.pop_in_animation.is_active: card.pop_in_animation.update(logic_dt)

    if scoring_animation and scoring_animation.is_active:
        scoring_animation.update(logic_dt)
        for card in cards: card.update(logic_dt)

        if not scoring_animation.is_active:
            if 'road_sign_win' in permanent_buffs:
                for c in get_all_cards(): 
                    if hasattr(c, 'temp_road_sign_bonus'):
                        c.value -= c.temp_road_sign_bonus
                        del c.temp_road_sign_bonus
                        c._mark_dirty()
            if current_boss and current_boss['id'] == 'gambler':
                if scoring_animation.is_game_over:
                    continue_turn_after_animation(0)
                else:
                    trigger_boss_outcome(won=True)
                scoring_animation = None
                return
            
            if tutorial_manager and tutorial_manager.is_active and tutorial_manager.steps[tutorial_manager.current_step_index]['id'] == 'waiting_for_score':
                tutorial_manager.advance_step()

            if scoring_animation.is_game_over:
                game_over = True
                delete_save_file()
            else:
                final_product = scoring_animation.final_product_value
                if current_boss:
                    old_hp = current_boss['hp']
                    
                    # --- REPLACEMENT START ---
                    # 1. Get Prefixes and Indices
                    player_prefix = getattr(scoring_animation, 'fortiori_prefix', fortiori_prefix)
                    player_index = getattr(scoring_animation, 'fortiori_index', fortiori_index)
                    
                    boss_prefix = current_boss.get('prefix', "")
                    boss_index = current_boss.get('prefix_index', 0)

                    # 2. Compare Lengths First (Magnitude)
                    if len(player_prefix) > len(boss_prefix):
                         new_hp = 0 # Player is a whole tier above (e.g. "AA" vs "Z")
                    elif len(player_prefix) < len(boss_prefix):
                         new_hp = old_hp # Player is a whole tier below
                    else:
                        # 3. If lengths are equal, compare the Index (e.g. "B" vs "A")
                        if player_index > boss_index:
                            new_hp = 0 
                        elif player_index < boss_index:
                            new_hp = old_hp
                        else:
                            # Exact same tier: Calculate damage normally
                            new_hp = max(0, old_hp - final_product)
                    ui_colors = options.THEME_DATA[options.game_settings['active_theme']]['ui']
                    target_center = None
                    if boss_hp_text_rect:
                        target_center = boss_hp_text_rect.center
                    else:
                        target_center = (config.VIRTUAL_WIDTH / 2, 110) 

                    boss_hp_pixel_anim = animations.PixelNumberUpdate(
                        "", old_hp, new_hp, assets.fonts['font'], 
                        target_center, ui_colors['red'], ui_colors['text_shadow']
                    )
                    pending_boss_hp = new_hp
                    scoring_phase_state = 'boss_hp_pixelating'
                else:
                    card_count = len(scoring_animation.cards_to_score)
                    new_score, product, new_prefix, new_index = process_multiplication(
                        scoring_animation.final_product_value, 
                        card_count, 
                        execute=True,
                        prefix_from_anim=scoring_animation.fortiori_prefix,
                        index_from_anim=scoring_animation.fortiori_index
                    )
                    pending_score = new_score
                    pending_product = product
                    old_prefix_for_anim = fortiori_prefix
                    fortiori_prefix = new_prefix
                    fortiori_index = new_index
                    
                    ui_colors = options.THEME_DATA[options.game_settings['active_theme']]['ui']
                    score_pixel_anim = animations.PixelNumberUpdate(
                        "", score, pending_score, assets.fonts['font'], 
                        score_text_rect.center, ui_colors['text'], ui_colors['text_shadow'],
                        prefix=fortiori_prefix, old_prefix=old_prefix_for_anim
                    )
                    scoring_phase_state = 'SCORE_UPDATING'
            scoring_animation = None
    
    elif scoring_phase_state == 'boss_hp_pixelating':
        if boss_hp_pixel_anim:
            boss_hp_pixel_anim.update(logic_dt)
            if not boss_hp_pixel_anim.is_active:
                boss_hp_pixel_anim = None
                current_boss['hp'] = pending_boss_hp
                if current_boss['hp'] <= 0:
                    trigger_boss_outcome(won=True)
                elif current_boss.get('turns_left', 1) <= 0:
                    trigger_boss_outcome(won=False)
                else:
                    continue_turn_after_animation(0)
                scoring_phase_state = 'idle'

    elif scoring_phase_state == 'SCORE_UPDATING':
        if score_pixel_anim:
            score_pixel_anim.update(logic_dt)
            if not score_pixel_anim.is_active:
                prev_score = score
                score = pending_score
                if options.game_settings.get('scoring_operation', 'multiply') == 'multiply':
                    last_product = pending_product
           
                else:
                    last_product = 0

                if dating_mode_active and score >= dating_score_threshold:
                    you_won = True
                    game_over = True
                    is_turn_processing = False
                    score_pixel_anim = None
                    scoring_phase_state = 'idle'
                    try:
                        if os.path.exists('dating_run.json'): os.remove('dating_run.json')
                    except: pass
                    return

                milestone_check_score = prev_score + last_product
                next_milestone = 10**len(str(prev_score)) if prev_score > 0 else 10
                newly_added_cards = []
                while next_milestone <= milestone_check_score:
                    if next_milestone not in achieved_milestones:
                        grant_card = (len(achieved_milestones) < 13) or (random.randint(1, 2) == 1)
                        is_matrix_mode = (current_play_style == 'The Matrix' or 'The Matrix' in mixed_styles)
                        if active_challenge_id == 'you_are_done':
                            grant_card = False
                        if grant_card and not is_matrix_mode:
                            new_card = add_new_card()
                            if next_milestone > 1000: new_card.lives = 0
                            newly_added_cards.append(new_card)
                        achieved_milestones.append(next_milestone)
                    next_milestone *= 10
                if newly_added_cards:
                    reposition_cards()
                    for card in newly_added_cards:
                        start_pos = card.rect.center
                        if card.parent_card: start_pos = card.parent_card.get_screen_rect().center
                        else: card.rect.topleft = (card.target_x, card.target_y); card.is_moving = False
                        card.pop_in_animation.start(start_pos)

                if 'troll' in active_debuffs: del active_debuffs['troll']

                continue_turn_after_animation(last_product)
                score_pixel_anim = None
                scoring_phase_state = 'idle'

    elif not any([game_over, you_won, ingame_menu_open, card_info_popup, show_buff_selection, show_buff_inventory, show_debuff_popup, show_effects_history, show_boss_outcome_popup, show_help_popup]):
        for card in cards: card.update(logic_dt)
        original_card_count = len(cards); new_cards_list = []; card_structure_changed = False
        for card in cards:
            for i in range(len(card.stacked_cards) - 1, -1, -1):
                if card.stacked_cards[i].removed_after_fall:
                    card.stacked_cards.pop(i); cards_lost += 1; card_structure_changed = True
            if card.removed_after_fall:
                cards_lost += 1; card_structure_changed = True
                if card.stacked_cards:
                    promoted_card = card.stacked_cards.pop(0)
                    promoted_card.rect = card.rect.copy(); promoted_card.target_x, promoted_card.target_y = card.target_x, card.target_y
                    promoted_card.parent_card = None; promoted_card.stacked_cards = card.stacked_cards
                    for child in promoted_card.stacked_cards: child.parent_card = promoted_card
                    new_cards_list.append(promoted_card)
            else: new_cards_list.append(card)
        cards = new_cards_list
        max_cards_this_run = max(max_cards_this_run, len(get_all_cards()))
        if not cards and not you_won: game_over = True; delete_save_file()
        animation_active = any(c.is_moving or c.is_falling for c in get_all_cards())
        if len(cards) != original_card_count or card_structure_changed: reposition_cards()
        if holding_card and split >= 1 and pygame.time.get_ticks() - hold_start_time >= 1500:
            split_card(holding_card); holding_card = None


def reposition_cards():
    num_cards = len(cards)
    if num_cards == 0: return
    total_width = num_cards * config.CARD_WIDTH + (num_cards - 1) * CARD_SPACING
    start_x = (config.VIRTUAL_WIDTH - total_width) / 2
    for i, card in enumerate(cards):
        target_x = start_x + i * (config.CARD_WIDTH + CARD_SPACING); target_y = config.VIRTUAL_HEIGHT - 300
        if not card.pop_in_animation.is_active:
             card.target_x, card.target_y = target_x, target_y
             if card.rect.topleft != (target_x, target_y): card.is_moving = True

def add_new_card(value=None):
    """Creates a new card and adds it to the list, but does not position it."""
    global cards_gained, active_challenge_id
    sound_manager.play_sfx('card_pop')
    cards_gained += 1
    new_card = Card(0, 0, value if value is not None else random.randint(1, 3))
  
    # --- MODIFIED: Presents Mode Challenge Check ---
    if active_challenge_id == 'presents_mode':
        if random.random() < 0.5:
            new_card.is_gift = True
            
    if active_challenge_id == 'weed_plants':
        if new_card.get_risk_percentage() < 25:
            new_card.clicks = 13 
            new_card._mark_dirty()

    if 'chemist_loss' in permanent_debuffs:
        new_card.clicks = 10 
    
    if len(cards) < max_cards:
        cards.append(new_card)
    else:
        eligible_cards = [c for c in cards if c.alive] or cards
        if eligible_cards:
            parent_card = random.choice(eligible_cards)
            new_card.parent_card = parent_card
            parent_card.stacked_cards.append(new_card)
        else:
             cards.append(new_card)
             
    return new_card

def split_card(card_to_split):
    global cards, split, cards_gained, tutorial_manager

    if card_to_split.is_frozen: return
    if card_to_split.stacked_cards:
        actual_card_to_split = card_to_split.stacked_cards[-1]
    else:
        # If there's no stack, the card to split is the one we were given.
        actual_card_to_split = card_to_split
    
  
    if card_to_split not in cards or not actual_card_to_split.alive or split < 1: return


    if tutorial_manager and tutorial_manager.is_active and tutorial_manager.steps[tutorial_manager.current_step_index]['id'] == 'split_gained':
        tutorial_manager.advance_step()

    split -= 1
    sound_manager.play_sfx('split')
    if actual_card_to_split.value <= 1: 
        actual_card_to_split.trigger_shatter_effect(sky_background)
        return
    
    original_lives = actual_card_to_split.lives
    original_statuses = actual_card_to_split.statuses.copy()
    original_debuff_timers = actual_card_to_split.debuff_timers.copy()

    # --- MODIFIED: For Architect Buff ---
    if 'architect_win' in permanent_buffs:
        # 3-WAY SPLIT
        v1 = actual_card_to_split.value // 3
        v2 = (actual_card_to_split.value - v1) // 2
        v3 = actual_card_to_split.value - v1 - v2
        c1 = actual_card_to_split.clicks // 3
        c2 = (actual_card_to_split.clicks - c1) // 2
        c3 = actual_card_to_split.clicks - c1 - c2

        actual_card_to_split.value = max(1, v1)
        actual_card_to_split.clicks = c1
        
        # Create card 2
        new_card2 = Card(0, 0, max(1, v2))
        new_card2.is_gift = actual_card_to_split.is_gift
        new_card2.clicks = c2
        new_card2.lives = original_lives
        new_card2.statuses = original_statuses.copy()
        new_card2.debuff_timers = original_debuff_timers.copy()

        # Create card 3
        new_card3 = Card(0, 0, max(1, v3))
        new_card3.is_gift = actual_card_to_split.is_gift
        new_card3.clicks = c3
        new_card3.lives = original_lives
        new_card3.statuses = original_statuses.copy()
        new_card3.debuff_timers = original_debuff_timers.copy()
        
        cards_gained += 2 # Gained two extra cards
        
        # Place the new cards
        if len(cards) < max_cards:
            cards.insert(cards.index(card_to_split) + 1, new_card3) # Card 3
        else:
            new_card3.parent_card = card_to_split
            card_to_split.stacked_cards.append(new_card3)

        if len(cards) < max_cards:
            cards.insert(cards.index(card_to_split) + 1, new_card2) # Card 2
        else:
            new_card2.parent_card = card_to_split
            card_to_split.stacked_cards.append(new_card2)

        # Reposition and animate all
        reposition_cards()
        all_new_cards = [card_to_split, new_card2, new_card3]
        for card in all_new_cards:
            if not card.parent_card:
                card.rect.topleft = (card.target_x, card.target_y)
                card.is_moving = False
            card.pop_in_animation.start(card_to_split.get_screen_rect().center)

    else:
        # ORIGINAL 2-WAY SPLIT
        v1 = actual_card_to_split.value // 2; v2 = actual_card_to_split.value - v1
        c1 = actual_card_to_split.clicks // 2
        c2 = actual_card_to_split.clicks - c1
        
        actual_card_to_split.value = max(1, v1)
        actual_card_to_split.clicks = c1
        actual_card_to_split._mark_dirty()
        
        cards_gained += 1
        
        if len(cards) >= max_cards:
            new_stacked_card = Card(0, 0, max(1, v2))
            new_stacked_card.is_gift = actual_card_to_split.is_gift
            new_stacked_card.clicks = c2
            new_stacked_card.lives = original_lives
            new_stacked_card.parent_card = card_to_split
            new_stacked_card.statuses = original_statuses
            new_stacked_card.debuff_timers = original_debuff_timers
            card_to_split.stacked_cards.append(new_stacked_card)
            new_stacked_card.pop_in_animation.start(card_to_split.get_screen_rect().center)
        else:
            new_card2 = Card(card_to_split.rect.x, card_to_split.rect.y, max(1, v2))
            new_card2.is_gift = actual_card_to_split.is_gift
            new_card2.flash_timer = 30
            new_card2.clicks = c2
            new_card2.lives = original_lives
            new_card2.statuses = original_statuses
            new_card2.debuff_timers = original_debuff_timers
            cards.insert(cards.index(card_to_split) + 1, new_card2)
            reposition_cards()
            for card in [card_to_split, new_card2]:
                card.rect.topleft = (card.target_x, card.target_y)
                card.is_moving = False
                card.pop_in_animation.start(card.rect.center)
    # --- END MODIFICATION ---

    # --- ADDED: For Chemist Debuff (apply *after* splitting) ---
    if 'chemist_loss' in permanent_debuffs:
        for card in get_all_cards(): # Just reset all cards to be safe
             if card.alive:
                 card.clicks = 10
    # --- END MODIFICATION ---

def _start_boss_fight():
    """Internal logic to begin a boss encounter."""
    global current_boss, score_before_boss, last_product_before_boss, boss_intro_animation, score, last_product
    
    boss_manager.start_boss_fight(sys.modules[__name__])

    if current_boss:
        score_before_boss = score
        last_product_before_boss = last_product
        # sound_manager.play_adaptive_music('boss') # <-- REMOVE THIS LINE
        boss_intro_animation = animations.BossIntroAnimation(current_boss, assets.fonts['large'], assets.fonts['small'], sky_background)
        boss_intro_animation.start()

def trigger_boss_outcome(won):
    """Sets up the boss fight outcome popup info and starts its animation."""
    global show_boss_outcome_popup, boss_outcome_info, outcome_popup_anim
    if not current_boss:
        return

    info = boss_manager.get_boss_outcome_details(sys.modules[__name__], won)
    
    boss_outcome_info = info
    show_boss_outcome_popup = True
    
    # --- FIX ---
    # Use duration=800 (not duration_ms)
    outcome_popup_anim = animations.DissolvePixelationAnimation(duration=400)
    # Set direction to 1 (for fade-in)
    outcome_popup_anim.direction = 1
    # Call the correct start() method
    outcome_popup_anim.start()
    # --- END FIX ---




def continue_turn_after_animation(product):
    global turn_count, current_map_index, map_completion_anims, score, map_scroll_offset, is_turn_processing, you_won

    for card in get_all_cards(): card.statuses.discard('voided_turn')

    if game_over or you_won:
        is_turn_processing = False # Unlock even if game over
        return

    turn_count += 1

    # --- CHECK CHALLENGE WIN CONDITIONS ---
    if active_challenge_id == 'corn_road' and turn_count >= 21:
        you_won = True
        # Mark challenge as completed
        if hasattr(player_stats, 'completed_challenges'):
            if active_challenge_id not in player_stats.completed_challenges:
                player_stats.completed_challenges.add(active_challenge_id)
                player_stats.save_stats()
        is_turn_processing = False
        return
    # --- END CHALLENGE WIN CHECK ---

    # --- ADDED: Architect Stack Collapse Check ---
    if 'architect_loss' in permanent_debuffs:
        for stack in cards:
            cards_in_stack = [stack] + stack.stacked_cards
            if len(cards_in_stack) >= 5 and random.random() < 0.30:
                # Find a random *living* card in the stack to destroy
                living_cards_in_stack = [c for c in cards_in_stack if c.alive]
                if living_cards_in_stack:
                    card_to_destroy = random.choice(living_cards_in_stack)
                    # Use trigger_shatter_effect to properly destroy it
                    card_to_destroy.trigger_shatter_effect(sky_background)
                    bf.show_modifier_animation(sys.modules[__name__], "Collapsed!", stack, color=(255, 100, 100))
    # --- END MODIFICATION ---

    if current_boss:
        boss_manager.handle_boss_turn_start(sys.modules[__name__])
    else:
        # STEP 1: Process the tile you are LEAVING (at the current index).
        if 0 <= current_map_index < len(game_map):
            map_completion_anims[current_map_index] = animations.MapIconPixelate(duration_ms=500)

            if game_map[current_map_index].get('type') != mg.BOSS:
                game_map[current_map_index]['type'] = mg.EMPTY
        
        # STEP 2: NOW, move to the NEW tile by incrementing the index.
        current_map_index += 1
        target_map_scroll_offset = current_map_index * 52
        map_timeline_anim_timer = 0.0
        
        # STEP 3: Handle the event on the NEW tile.
        handle_map_event()

    save_game()
    
    # --- RESET THE GUARD ---
    is_turn_processing = False
    # -----------------------

def handle_map_event():
    global split, show_buff_selection, buff_choices, buff_choice_buttons, buff_choice_surfaces, you_won
    if current_map_index >= len(game_map):
        if endless_mode:
            game_map.extend(mg.generate_map(100, config_options={'mode': 'chill'}))
        else:

            # --- CHECK CHALLENGE WIN CONDITIONS FOR MAP COMPLETION ---
            if active_challenge_id in ['weed_plants', 'you_are_done']:
                you_won = True
                # Mark challenge as completed
                if hasattr(player_stats, 'completed_challenges'):
                    if active_challenge_id not in player_stats.completed_challenges:
                        player_stats.completed_challenges.add(active_challenge_id)
                        player_stats.save_stats()
            # --- END CHALLENGE WIN CHECK ---
            return 
    event = game_map[current_map_index]
    if event["type"] == mg.SPLIT: 
        split += event.get('count', 1)
    elif event["type"] == mg.BUFF:
        show_buff_selection = True
        buff_selection_anim.start()
        buff_selection_anim.direction = 1
        permanent_boss_effects = {boss_data.get('reward_id') for boss_data in boss_manager.BOSS_DATA.values()}

        permanent_boss_effects.update({boss_data.get('penalty_id') for boss_data in boss_manager.BOSS_DATA.values()})
        all_available_buff_ids = [
            id for id in bf.BUFF_DATA.keys() 
            if id not in permanent_boss_effects and not id.endswith('_win') and not id.endswith('_loss')
        ]
        
        buff_choices = random.sample(all_available_buff_ids, 3) if len(all_available_buff_ids) >= 3 else all_available_buff_ids
  

        buff_choice_buttons.clear()
        
        # Pre-render card surfaces to prevent lag
        buff_choice_surfaces.clear()
        card_w, card_h = 280, 380
        
        theme = options.THEME_DATA.get(options.game_settings['active_theme'], options.THEME_DATA['Royal'])
        ui_colors = theme['ui']
        card_fonts = {'title': assets.fonts['small'], 'desc': assets.fonts['tiny']}
        art_size = (int(card_w * 0.6), int(card_w * 0.6))
        
        for buff_id in buff_choices:
            buff_info = bf.BUFF_DATA.get(buff_id, {})
            artwork = bf.get_artwork(buff_id, art_size)
            card_surface = pygame.Surface((card_w, card_h), pygame.SRCALPHA)
            draw_pretty_style_card(
                card_surface, card_surface.get_rect(),
                buff_info.get('name', 'Unknown'), buff_info.get('description', ''),
                artwork, ui_colors, card_fonts
            )
            buff_choice_surfaces.append(card_surface)
        
        num_cards = len(buff_choices)
        card_spacing = 40
        total_width = (num_cards * card_w) + ((num_cards - 1) * card_spacing)
        start_x = (config.VIRTUAL_WIDTH - total_width) / 2
        y_pos = (config.VIRTUAL_HEIGHT - card_h) / 2

        for i in range(num_cards):
            x = start_x + i * (card_w + card_spacing)
            buff_choice_buttons.append(Button(x, y_pos, card_w, card_h, ""))

    elif event["type"] == mg.DEBUFF:
        chosen_debuff_id = random.choice(list(db.DEBUFF_DATA.keys()))
        db.show_debuff_popup(sys.modules[__name__], chosen_debuff_id)
        debuff_popup_anim.start()
        debuff_popup_anim.direction = 1
    elif event["type"] == mg.BOSS:
        _start_boss_fight()
    elif event["type"] == mg.STORE: 
        global show_shop
        show_shop = True
        shop_anim.start()
        shop_anim.direction = 1
        initialize_shop_items()

def trigger_score_modifier_animations(product, scored_card_count):
    global modifier_animations
    modifier_animations.clear()
    calculate_final_score_and_animate(product, scored_card_count, animate=True)
def process_multiplication(calculated_product, scored_card_count, execute=True, prefix_from_anim=None, index_from_anim=None):
    global score, last_product, game_over, achieved_milestones, you_won, fire_system, active_buffs, active_debuffs, current_boss, fortiori_prefix, fortiori_index, permanent_buffs, active_challenge_id

    prev_score = score
    
    # This is the numerical value of the new product (e.g., 5.4e20)
    product_val = calculate_final_score_and_animate(calculated_product, scored_card_count, animate=False)
    
    # Get the prefix state of the new product
    product_prefix = prefix_from_anim if prefix_from_anim is not None else ""
    product_index = index_from_anim if index_from_anim is not None else 0

    # Get the prefix state of the current total score
    current_score_prefix = fortiori_prefix
  
    if len(product_prefix) > len(current_score_prefix):
        new_score_val = product_val
        new_prefix = product_prefix
        new_index = product_index

    # Case 2: Score has a larger prefix (e.g., Score is "FO", Product is "F")
    # The Product is negligible. Score remains unchanged.
    elif len(current_score_prefix) > len(product_prefix):
        new_score_val = prev_score
        new_prefix = current_score_prefix
        new_index = fortiori_index

    # Case 3: Prefixes are equal length (e.g., both are "F" or both are "")
    # We add the numbers together.
    else:
        # Check scoring operation (Add vs Multiply mode)
        if options.game_settings.get('scoring_operation', 'multiply') == 'add':
            # In 'Add' mode, the new product usually *replaces* the score in this codebase's logic, 
            # but if we follow standard accumulation:
            new_score_val = product_val 
            # (If you intended 'Add' mode to accumulate, change to: prev_score + product_val)
        else:
            # Standard Multiply Mode: Accumulate score
            if 'erosion_win' in permanent_buffs:
                 new_score_val = prev_score + product_val
            else:
                 new_score_val = prev_score + product_val
        
        new_prefix = current_score_prefix
        new_index = fortiori_index

    score_to_beat = prev_score
    if 'diminisher_loss' in permanent_debuffs: score_to_beat *= 2
    if 'lords_greed' in active_debuffs: score_to_beat = int(score_to_beat * 1.10)
    
    
    if len(new_prefix) < len(current_score_prefix):
        game_over = True
    elif len(new_prefix) == len(current_score_prefix) and new_score_val <= score_to_beat:
        game_over = True
    
    # --- Rollover Check (e.g., 10^120 crossed) ---
    temp_score = new_score_val
    temp_prefix = new_prefix
    temp_index = new_index

    while temp_score >= FORTIORI_THRESHOLD:
        temp_score = 1 # Reset numerical value
        # Append next letter
        if not temp_prefix: 
            temp_prefix = FORTIORI_WORD[temp_index]
        else: 
            temp_prefix += FORTIORI_WORD[temp_index]
            
        temp_index = (temp_index + 1) % len(FORTIORI_WORD)
    
    final_score = temp_score
    
    # --- Execute card milestone logic if actually updating score ---
    if execute:
        # Check for milestones
        if options.game_settings.get('scoring_operation', 'multiply') == 'multiply':
             milestone_check_score = prev_score + product_val
             pass 

    return final_score, calculated_product, temp_prefix, temp_index
