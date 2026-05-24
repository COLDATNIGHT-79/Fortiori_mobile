import pygame
import sys
import os

# --- Mobile Display Setup ---
# Mobile builds use the device's native resolution.
RESOLUTIONS = [
    (0, 0)
]

THEMES = [
    "Royal",
    "Synthwave",
    "Ancient",
    "The Matrix",
    "Frosty Heights", 
    "The Stage",      
    "Jungle",          
    "Flower Bed"
]

CHALLENGES_DATA = {
    'corn_road': {
        'name': "Corn Road",
        'description': "Survive 20 turns. Every single turn applies a random debuff.",
        'condition': 'survive',
        'target': 20,
        'completed': False
    },
    'day_stalker': {
        'name': "Day Stalker",
        'description': "Fight all Normal Bosses followed by one random Endgame Boss.",
        'condition': 'boss_rush_normal',
        'completed': False
    },
    'night_prowler': {
        'name': "Night Prowler",
        'description': "Fight every single boss in the game back-to-back.",
        'condition': 'boss_rush_all',
        'completed': False
    },
    'weed_plants': {
        'name': "Weed Plants",
        'description': "All cards start with +25% Risk.",
        'condition': 'risk_modifier',
        'completed': False
    },
    'you_are_done': {
        'name': "You Are Done",
        'description': "You will NOT gain any new cards.",
        'condition': 'hardcore_add',
        'completed': False
    },
    'presents_mode': {
        'name': "Gifts 4 U",
        'description': "All cards have a 50% chance to be a 'Present'. Presents give a random value bonus (-3 to +3).",
        'condition': 'presents_mode',
        'completed': False
    }
}
PLAY_STYLES = ['Royal', 'Ancient', 'Synth', 'The Matrix', 'Frosty Heights', 'The Stage', 'Jungle', 'Flower Bed','Mix' ]
MAIN_MENU_TRACKS = ['default', 'alternate']
PLAY_STYLE_DATA = {
    'Royal': {
        'description': "Classic Fortiori",
        'theme': 'Royal'
    },
    'Ancient': {
        'description': "Start with 3 cards and One buff. Risk only increases by 1%",
        'theme': 'Ancient'
    },
    'Synth': {
        'description': "All empty map nodes are replaced by a random event",
        'theme': 'Synthwave'
    },
    'The Matrix': {
        'description': "Start with 10 cards, you dont get anymore cards.",
        'theme': 'The Matrix' 
    },
    'Frosty Heights': {
        'description': "Cards freeze after 10 turns, then shatter after 5 more. Losing a life resets the freeze timer only.",
        'theme': 'Frosty Heights'
    },
    'The Stage': {
        'description': "Tapping one card taps all cards at once.",
        'theme': 'The Stage'
    },
    'Jungle': {
        'description': "No shops, no coins. A purer experience.",
        'theme': 'Jungle'
    },
    'Flower Bed': {
        'theme': 'Flower Bed',
        'description': "Cards with lives add instead of multplying."
    },
    'Mix': {
        'description': "Combines the gameplay and themes of two other random styles (excluding Royal)."
    }
}

THEME_DATA = {
    "Royal": {
        "sky": {
            "day_top": (90, 80, 160), "day_bottom": (210, 120, 130),
            "night_top": (30, 20, 65), "night_bottom": (75, 50, 120),
            "rainy_top": (80, 110, 140), "rainy_bottom": (110, 150, 170),
            "stormy_top": (30, 35, 50), "stormy_bottom": (50, 55, 70),
            "boss_top": (130, 15, 35), "boss_bottom": (50, 5, 15),
        },
        "ui": {
            'base_top': (110, 70, 140), 'base_bottom': (70, 40, 120),
            'border_light': (180, 170, 220), 'border_dark': (25, 30, 45),
            'text': (240, 235, 225), 'text_shadow': (45, 30, 50),
            'gold': (255, 215, 0), 'purple': (180, 160, 255),
            'red': (255, 100, 100), 'green': (100, 220, 100),
            'blue': (100, 150, 255),
            'dark_bg': (20, 22, 30, 220)
        },
        "card": {
            'base_top': (75, 60, 85), 'base_bottom': (55, 40, 65),
            'golden_top': (220, 190, 120), 'golden_bottom': (180, 140, 80),
            'border_main': (140, 130, 160), 'border_shadow': (25, 20, 35),
            'magic_border': (150, 130, 255),
        },
        "silhouette_params": {
            'layers': 3, 'base_y': [0.75, 0.82, 0.85], 'amplitude': [30, 40, 50],
            'frequency': [0.003, 0.004, 0.005], 'spikiness': [0.08, 0.12, 0.1],
        }
    },
    "Synthwave": {
        "sky": {
            "day_top": (255, 0, 255), "day_bottom": (0, 0, 255),
            "night_top": (48, 25, 52), "night_bottom": (20, 20, 70),
            "rainy_top": (100, 20, 120), "rainy_bottom": (10, 10, 100),
            "stormy_top": (20, 10, 25), "stormy_bottom": (10, 10, 40),
            "boss_top": (255, 107, 107), "boss_bottom": (28, 28, 28),
        },
        "ui": {
            'base_top': (20, 0, 30), 'base_bottom': (10, 0, 20),
            'border_light': (255, 0, 255), 'border_dark': (0, 255, 255),
            'text': (0, 255, 255), 'text_shadow': (255, 0, 255),
            'gold': (255, 255, 0), 'purple': (180, 100, 255),
            'red': (255, 50, 50), 'green': (50, 255, 50),
            'blue': (0, 150, 255),
            'dark_bg': (20, 10, 30, 220) 
        },
        "card": {
            'base_top': (30, 10, 40), 'base_bottom': (15, 5, 25),
            'golden_top': (255, 255, 0), 'golden_bottom': (200, 200, 0),
            'border_main': (0, 255, 255), 'border_shadow': (10, 10, 10),
            'magic_border': (255, 0, 255),
        },
        "silhouette_params": {
            'layers': 2, 'base_y': [0.8, 0.9], 'amplitude': [10, 15],
            'frequency': [0.01, 0.02], 'spikiness': [0.0, 0.0], 
        }
    },
    "Ancient": {
         "sky": {
             "day_top": (210, 180, 140), "day_bottom": (253, 245, 230),
             "night_top": (40, 40, 50), "night_bottom": (70, 70, 80),
             "rainy_top": (140, 130, 120), "rainy_bottom": (160, 155, 150),
             "stormy_top": (60, 55, 50), "stormy_bottom": (80, 75, 70),
             "boss_top": (139, 0, 0), "boss_bottom": (50, 20, 20)
         },
         "ui": {
             'base_top': (139, 115, 85), 'base_bottom': (101, 84, 62),
             'border_light': (205, 173, 0), 'border_dark': (54, 38, 11),
             'text': (240, 230, 200), 'text_shadow': (40, 30, 20),
             'gold': (255, 215, 0), 'purple': (148, 0, 211),
             'red': (205, 92, 92), 'green': (154, 205, 50),
             'blue': (100, 149, 237),
             'dark_bg': (40, 30, 20, 220) 
         },
         "card": {
             'base_top': (184, 134, 11), 'base_bottom': (139, 105, 20),
             'golden_top': (255, 215, 0), 'golden_bottom': (205, 173, 0),
             'border_main': (218, 165, 32), 'border_shadow': (88, 73, 33),
             'magic_border': (255, 255, 240)
         },
         "silhouette_params": {
             'layers': 3, 'base_y': [0.7, 0.8, 0.9], 'amplitude': [60, 50, 40],
             'frequency': [0.002, 0.003, 0.004], 'spikiness': [0.2, 0.3, 0.1]
         }
    },
    "The Matrix": {
         "sky": {
             "day_top": (0, 20, 0), "day_bottom": (0, 40, 0),
             "night_top": (0, 10, 0), "night_bottom": (0, 20, 0),
             "rainy_top": (0, 35, 0), "rainy_bottom": (0, 60, 0),
             "stormy_top": (0, 15, 0), "stormy_bottom": (0, 30, 0),
             "boss_top": (70, 0, 0), "boss_bottom": (20, 0, 0)
         },
         "ui": {
             'base_top': (0, 30, 0), 'base_bottom': (0, 15, 0),
             'border_light': (0, 255, 0), 'border_dark': (0, 50, 0),
             'text': (0, 255, 0), 'text_shadow': (0, 40, 0),
             'gold': (0, 255, 0), 'purple': (0, 200, 0),
             'red': (150, 255, 150), 'green': (50, 255, 50),
             'blue': (100, 255, 200),
             'dark_bg': (0, 20, 0, 220)
         },
         "card": {
             'base_top': (0, 55, 0), 'base_bottom': (0, 40, 0),
             'golden_top': (100, 255, 100), 'golden_bottom': (50, 200, 50),
             'border_main': (0, 255, 0), 'border_shadow': (0, 30, 0),
             'magic_border': (173, 255, 47)
         },
         "silhouette_params": {
             'layers': 1, 'base_y': [0.85], 'amplitude': [5],
             'frequency': [0.05], 'spikiness': [0.0]
         }
    },
    "Frosty Heights": {
        "sky": {
            "day_top": (180, 220, 255), "day_bottom": (255, 250, 245),
            "night_top": (10, 20, 60), "night_bottom": (60, 90, 140),
            "rainy_top": (120, 140, 170), "rainy_bottom": (160, 180, 200),
            "stormy_top": (40, 50, 80), "stormy_bottom": (80, 100, 130),
            "boss_top": (140, 40, 60), "boss_bottom": (60, 20, 40),
        },
        "ui": {
            'base_top': (100, 150, 200), 'base_bottom': (70, 110, 160),
            'border_light': (220, 240, 255), 'border_dark': (30, 50, 80),
            'text': (240, 250, 255), 'text_shadow': (20, 30, 50),
            'gold': (255, 240, 180), 'purple': (200, 180, 255),
            'red': (255, 140, 140), 'green': (140, 255, 200),
            'blue': (160, 200, 255), 'dark_bg': (15, 25, 45, 220)
        },
        "card": {
            'base_top': (120, 170, 220), 'base_bottom': (80, 130, 180),
            'golden_top': (255, 240, 180), 'golden_bottom': (230, 200, 120),
            'border_main': (200, 220, 250), 'border_shadow': (30, 50, 80),
            'magic_border': (220, 240, 255),
        },
        "silhouette_params": {
            'layers': 3, 'base_y': [0.75, 0.8, 0.85], 'amplitude': [200, 150, 80],
            'frequency': [0.001, 0.002, 0.003], 'spikiness': [0.3, 0.2, 0.1],
        }
    },
    "The Stage": {
        "sky": {
            "day_top": (15, 10, 50), "day_bottom": (120, 20, 90),
            "night_top": (10, 5, 25), "night_bottom": (50, 10, 40),
            "rainy_top": (40, 30, 60), "rainy_bottom": (60, 50, 80),
            "stormy_top": (20, 15, 30), "stormy_bottom": (40, 30, 50),
            "boss_top": (100, 10, 20), "boss_bottom": (40, 5, 10),
        },
        "ui": {
            'base_top': (80, 25, 70), 'base_bottom': (50, 15, 45),
            'border_light': (255, 100, 200), 'border_dark': (30, 10, 25),
            'text': (240, 220, 255), 'text_shadow': (40, 20, 35),
            'gold': (255, 215, 0), 'purple': (190, 140, 240),
            'red': (255, 80, 80), 'green': (80, 220, 150),
            'blue': (100, 180, 255), 'dark_bg': (20, 10, 35, 220)
        },
        "card": {
            'base_top': (219, 112, 147), 'base_bottom': (180, 90, 120),
            'golden_top': (255, 223, 0), 'golden_bottom': (218, 165, 32),
            'border_main': (255, 192, 203), 'border_shadow': (50, 20, 40),
            'magic_border': (0, 255, 255),
        },
        "silhouette_params": {
            'layers': 1, 'base_y': [0.88], 'amplitude': [5],
            'frequency': [0], 'spikiness': [0],
        }
    },
    "Jungle": {
        "sky": {
            "day_top": (154, 205, 50), "day_bottom": (240, 230, 140),
            "night_top": (0, 51, 0), "night_bottom": (21, 64, 4_8),
            "rainy_top": (107, 142, 35), "rainy_bottom": (85, 107, 47),
            "stormy_top": (34, 139, 34), "stormy_bottom": (0, 100, 0),
            "boss_top": (139, 0, 0), "boss_bottom": (47, 79, 79),
        },
        "ui": {
            'base_top': (85, 107, 47), 'base_bottom': (55, 68, 30),
            'border_light': (189, 183, 107), 'border_dark': (20, 40, 10),
            'text': (245, 245, 220), 'text_shadow': (30, 50, 20),
            'gold': (255, 215, 0), 'purple': (128, 0, 128),
            'red': (220, 20, 60), 'green': (173, 255, 47),
            'blue': (30, 144, 255), 'dark_bg': (20, 30, 10, 220)
        },
        "card": {
            'base_top': (46, 139, 87), 'base_bottom': (0, 100, 0),
            'golden_top': (255, 215, 0), 'golden_bottom': (184, 134, 11),
            'border_main': (107, 142, 35), 'border_shadow': (30, 50, 20),
            'magic_border': (154, 205, 50),
        },
        "silhouette_params": {
            'layers': 3, 'base_y': [0.7, 0.8, 0.9], 'amplitude': [50, 40, 30],
            'frequency': [0.008, 0.012, 0.015], 'spikiness': [0.4, 0.3, 0.2],
        }
    },
    "Flower Bed": {
        "sky": {
            'day_top': (255, 180, 160),        
            'day_bottom': (255, 220, 180),     
            'night_top': (60, 40, 100),         
            'night_bottom': (120, 80, 160),      
            'rainy_top': (80, 130, 140),       
            'rainy_bottom': (100, 150, 140),   
            'stormy_top': (30, 60, 70),        
            'stormy_bottom': (50, 80, 80),     
            'boss_top': (120, 110, 50),         
            'boss_bottom': (70, 30, 40),
        },
        "ui": {
            'base_top': (60, 80, 50),          
            'base_bottom': (40, 60, 30),      
            'border_light': (255, 200, 100),  
            'border_dark': (30, 40, 20),      
            'text': (245, 240, 220),          
            'text_shadow': (20, 30, 15),      
            'gold': (255, 215, 0),             
            'purple': (200, 150, 255),         
            'red': (255, 100, 120),            
            'green': (120, 220, 100),          
            'blue': (100, 180, 255),           
            'dark_bg': (20, 30, 15, 220),      
        },
        "card": {
            'base_top': (100, 80, 60),       
            'base_bottom': (80, 60, 40),    
            'golden_top': (240, 210, 150),     
            'golden_bottom': (220, 190, 130),  
            'border_main': (100, 160, 80),     
            'border_shadow': (40, 60, 30),     
            'magic_border': (255, 120, 200),   
        },
        "silhouette_params": {
            'layers': 4,
            'base_y': [0.93, 0.86, 0.78, 0.70], 
            'amplitude_min': [20, 30, 40, 60],
            'amplitude_max': [30, 50, 70, 100],
            'width_min': [40, 60, 80, 100],
            'width_max': [70, 100, 150, 180]
        }
    }
}

TEXT_SCALES = {
    "Small": 1.25,
    "Medium": 1.45,
    "Large": 1.65,
}

game_settings = {
    'resolution': (0, 0),
    'fullscreen': True,
    'sound_on': True,
    'music_volume': 0.5,
    'main_menu_track': 'alternate',
    'sfx_volume': 0.7,
    'show_help_text': True,
    'show_silhouette': True,
    'silhouette_mode': 'Scrolling', 
    'show_rain': True,
    'use_black_background': False,
    'active_theme': THEMES[0],
    'crt_lines_intensity': 0.1,
    'gamma': 0.0,
    'readability_mode': False,
    'scoring_operation': 'multiply',
    'background_scroll_speed': 0.75, 
    'presents_mode': False, # Hard override: Defaults to False
    'language': 'en',
}


def apply_video_settings():
    """Applies the current video settings for mobile (forced fullscreen native resolution)."""
    flags = pygame.FULLSCREEN | pygame.SCALED
    # 0,0 tells Pygame to use the device's native resolution
    screen = pygame.display.set_mode((0, 0), flags)
    screen.fill((0, 0, 0))
    pygame.display.flip()
    return screen

def toggle_sound():
    """Toggles the sound_on setting."""
    game_settings['sound_on'] = not game_settings['sound_on']
    print(f"Sound toggled {'ON' if game_settings['sound_on'] else 'OFF'}")

def save_settings(filename="settings.txt"):
    """Saves current settings to a file."""
    try:
        with open(filename, 'w') as f:
            settings_to_save = game_settings.copy()
            if 'resolution' in settings_to_save and isinstance(settings_to_save['resolution'], tuple):
                settings_to_save['resolution'] = f"{game_settings['resolution'][0]},{game_settings['resolution'][1]}"
            for key, value in settings_to_save.items():
                f.write(f"{key}={value}\n")
        print(f"Settings saved to {filename}")
    except Exception as e:
        print(f"Error saving settings: {e}")

def load_settings(filename="settings.txt"):
    """Loads settings from a file."""
    try:
        with open(filename, 'r') as f:
            for line in f:
                line = line.strip()
                if '=' in line:
                    key, value = line.split('=', 1)
                    
                    bool_keys = ['fullscreen', 'sound_on', 'show_help_text', 'show_silhouette', 'show_rain', 'use_black_background', 'readability_mode']
                    
                    # Removed filter related keys from float_keys
                    float_keys = ['music_volume', 'sfx_volume', 'crt_lines_intensity', 'gamma', 'background_scroll_speed']

                    if key in bool_keys:
                        game_settings[key] = value.lower() == 'true'
                    elif key in float_keys:
                        game_settings[key] = float(value)
                    elif key == 'menu_music_volume':
                        game_settings['music_volume'] = float(value)
                    elif key == 'resolution':
                        if value:
                            width, height = map(int, value.split(','))
                            game_settings[key] = (width, height)
                    
                    elif key == 'text_scale':
                        if value in TEXT_SCALES:
                            game_settings[key] = value
                    elif key == 'main_menu_track':
                        if value in MAIN_MENU_TRACKS:
                            game_settings[key] = value
                    elif key == 'active_theme':
                        if value in THEMES:
                            game_settings[key] = value
                    elif key == 'silhouette_mode':
                        if value in ['Static', 'Scrolling']:
                            game_settings[key] = value
                    elif key == 'language':
                        from localization import SUPPORTED_LANGUAGES
                        if value in SUPPORTED_LANGUAGES:
                            game_settings[key] = value
                    elif key != 'scale_mode':
                        # Ignore obsolete filter keys
                        if key not in ['active_filter', 'bw_amount', 'vibrant_boost', 'sepia_amount', 'scanlines_intensity', 'bloom_intensity', 'filter_intensity']:
                             game_settings[key] = value
        
        print(f"Settings loaded from {filename}")
        return True
    except FileNotFoundError:
        print(f"Settings file {filename} not found, using defaults")
        return False
    except Exception as e:
        print(f"Error loading settings: {e}")
        return False