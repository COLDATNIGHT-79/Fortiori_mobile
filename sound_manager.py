import pygame
import io
import lzma
import options
import os
import sys
import hashlib
import shutil
import zipfile



def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    if getattr(sys, 'frozen', False):
        # We are running in a "frozen" bundle (a build)
        if hasattr(sys, '_MEIPASS'):
            # This is a ONE-FILE build
            base_path = sys._MEIPASS
        else:
            # This is a ONE-FOLDER build
            # sys.executable is the path to Fortiori.exe
            base_path = os.path.dirname(sys.executable)
    else:
        # We are running as a normal .py script
        base_path = os.path.abspath(os.path.dirname(__file__))
    
    return os.path.join(base_path, relative_path)

def get_cache_dir(app_name="Fortiori"):
    if sys.platform == "win32":
        path = os.path.join(os.environ['APPDATA'], app_name, 'cache')
    else:
        path = os.path.join(os.path.expanduser('~'), '.cache', app_name)
    os.makedirs(path, exist_ok=True)
    return path

class SoundManager:
    # --- FIX 1: Map the display names from options.py to the actual archive folder names ---
    THEME_TO_ARCHIVE_MAP = {
        'royal': 'royal',
        'ancient': 'ancient',
        'synthwave': 'synth',
        'the matrix': 'matrix',
        'frosty heights': 'frosty',
        'the stage': 'stage',
        'jungle': 'jungle',
        'flower bed': 'flowerbed',
        'hybrid': 'hybrid',  # Special name for the "Mix" play style
    }

    # Replaced DLLs with ZIPs
    ARCHIVE_CONFIG = {
        'music': { 'path': 'sounds.zip' },
        'universal': { 'path': 'universal.zip' },
        'royal': { 'path': 'royal.zip' },
        'ancient': { 'path': 'ancient.zip' },
        'matrix': { 'path': 'matrix.zip' },
        'stage': { 'path': 'stage.zip' },
        'frosty': { 'path': 'frosty.zip' },
        'hybrid': { 'path': 'hybrid.zip' },
        'jungle': { 'path': 'jungle.zip' },
        'synth': { 'path': 'synth.zip' },
        'flowerbed': { 'path': 'flowerbed.zip' },
    }

    def __init__(self):
        self.is_initialized = False
        self.universal_sounds = {}
        self.theme_sounds = {}
        self.music_tracks = {}
        self.music_channels = {}
        self.current_track_variant = None
        self.previous_track_variant = 'day'
        self.music_paused_by_user = False
        self.music_started = False
        self.cache_dir = get_cache_dir()
        self.use_cache = {}
        self.current_theme = 'royal' 

        self.is_crossfading = False
        self.crossfade_duration = 1000  
        self.crossfade_timer = 0
        self.fade_out_channel = None
        self.fade_in_channel = None
        self.fade_start_volume = 0
        self.fade_target_variant = None

        self.music_theme = {
            'main_menu': 'Fortiori_MainMenu.opus',
            'main_menu_alt': 'Fortiori_MainMenu2.opus',
            'day': 'Fortiori_Day.opus',
            'night': 'Fortiori_Night.opus',
            'popup': 'Fortiori_Popup.opus',
            'boss': 'Fortiori_Boss.opus',
            'game_over': 'Fortiori_GameOver.opus',
            'shop': 'Fortiori_Shop.opus',
            'win': 'Fortiori_Win.opus',
            
            'dating': 'Fortiori_Popup.opus',
        }

    def _load_archive(self, archive_name):
        archive_name = archive_name.lower()
        if archive_name not in self.ARCHIVE_CONFIG:
            print(f"❌ Unknown archive: '{archive_name}'. Cannot load sounds.")
            return False

        config = self.ARCHIVE_CONFIG[archive_name]
        archive_path_abs = resource_path(config['path'])
        
        archive_cache_dir = os.path.join(self.cache_dir, archive_name)
        os.makedirs(archive_cache_dir, exist_ok=True)
        cache_hash_file = os.path.join(archive_cache_dir, 'sounds.md5')
        
        try:
            with open(archive_path_abs, 'rb') as f:
                current_hash = hashlib.md5(f.read()).hexdigest()
        except FileNotFoundError:
            print(f"❌ Archive '{config['path']}' for '{archive_name}' not found.")
            self.use_cache[archive_name] = False
            return False

        stored_hash = None
        if os.path.exists(cache_hash_file):
            with open(cache_hash_file, 'r') as f:
                stored_hash = f.read()

        if current_hash == stored_hash:
            print(f"✅ Cache for '{archive_name}' is valid.")
            self.use_cache[archive_name] = True
            return True

        print(f"⚠️ Rebuilding cache for '{archive_name}'...")
        sound_files_dir = os.path.join(archive_cache_dir, 'sounds')
        if os.path.exists(sound_files_dir):
            shutil.rmtree(sound_files_dir)
        os.makedirs(sound_files_dir, exist_ok=True)
        
        try:
            with zipfile.ZipFile(archive_path_abs, 'r') as zip_ref:
                zip_ref.extractall(sound_files_dir)
            
            with open(cache_hash_file, 'w') as f: f.write(current_hash)
            
            self.use_cache[archive_name] = True
            print(f"✅ Cache for '{archive_name}' rebuilt successfully.")
            return True
        except Exception as e:
            print(f"❌ Failed to extract '{archive_name}' archive: {e}")
            self.use_cache[archive_name] = False
            return False

    def _get_file_path(self, filename, sound_type):
        if sound_type == 'theme':
            archive_name = self.current_theme
        else:
            archive_name = sound_type
        
        if not self.use_cache.get(archive_name, False):
            # Attempt to load the archive on-the-fly if cache is missing
            if not self._load_archive(archive_name):
                return None
            
        path = os.path.join(self.cache_dir, archive_name, 'sounds', filename.lower())
        return path if os.path.exists(path) else None

    def _get_or_load_sound(self, filename, sound_type):
        sound_cache = None
        if sound_type == 'universal':
            sound_cache = self.universal_sounds
        elif sound_type == 'theme':
            sound_cache = self.theme_sounds
        else:
            print(f"Error: Invalid sound type '{sound_type}' for loading.")
            return None

        if filename in sound_cache:
            return sound_cache[filename]

        filepath = self._get_file_path(filename, sound_type)
        if not filepath:
            archive_name = self.current_theme if sound_type == 'theme' else sound_type
            print(f"⚠️ SFX file '{filename}' missing from '{archive_name}' cache.")
            return None

        try:
            sound = pygame.mixer.Sound(filepath)
            sound_cache[filename] = sound
            return sound
        except pygame.error as e:
            print(f"Error loading SFX '{filename}': {e}")
            return None

    def _load_music_tracks(self):
        self.stop_music()
        self.music_tracks.clear()
        self.music_channels.clear()
        
        num_music_tracks = len(self.music_theme)
        pygame.mixer.set_reserved(num_music_tracks)
        print(f"Loading music from 'sounds.dll'. Reserving {num_music_tracks} channels.")

        for i, (variant, fname) in enumerate(self.music_theme.items()):
            filepath = self._get_file_path(fname, 'music')
            if not filepath:
                print(f"⚠️ Music file '{fname}' missing from 'music' cache (sounds.dll).")
                continue
            try:
                track = pygame.mixer.Sound(filepath)
                channel = pygame.mixer.Channel(i)
                channel.set_volume(0)
                self.music_tracks[variant] = track
                self.music_channels[variant] = channel
                # print(f"Loaded '{variant}' music from 'music' cache.")
            except pygame.error as e:
                print(f"Error loading music '{fname}': {e}")
        
        self.music_started = False

    # --- FIX 3: Replaced set_theme with robust version that uses the name map ---
    def set_theme(self, theme_name):
        # Normalize the incoming theme name (e.g., "The Matrix" -> "the matrix")
        normalized_theme = theme_name.lower()

        # Use the mapping to find the correct internal archive name (e.g., "matrix")
        archive_name = self.THEME_TO_ARCHIVE_MAP.get(normalized_theme)

        if not archive_name:
            print(f"❌ Unknown theme '{theme_name}'. Cannot find a corresponding sound archive.")
            return

        if not self.is_initialized or self.current_theme == archive_name:
            return

        print(f"🔊 Attempting to switch sound theme to: '{theme_name}' (archive: '{archive_name}')")

        if self._load_archive(archive_name):
            # If the new archive loads, clear old sounds and set the new theme.
            print(f"✅ Successfully loaded archive '{archive_name}'.")
            self.theme_sounds.clear()
            self.current_theme = archive_name
        else:
            # If it fails, do nothing. This keeps the last working theme active.
            print(f"❌ Failed to load archive '{archive_name}'. Sound theme will remain '{self.current_theme}'.")


    def init_mixer(self):
        try:
            pygame.mixer.pre_init(44100, -16, 2, 512)
            pygame.init()
            pygame.mixer.init()
            pygame.mixer.set_num_channels(24)

            # Pre-load essential archives
            self._load_archive('universal')
            self._load_archive('music')
            self._load_archive(self.current_theme) # Loads the default 'royal' theme
            
            self._load_music_tracks()
            
            self.is_initialized = True
        except pygame.error as e:
            print(f"FATAL Error initializing SoundManager mixer: {e}")
            self.is_initialized = False
    
    def play_sfx(self, name, return_channel=False):
        if not self.is_initialized or not options.game_settings['sound_on']:
            return None if return_channel else None # MODIFIED

        UNIVERSAL_SOUNDS = {'ui_click', 'pixelateIn', 'powerup'}

        sound_map = {
            # Universal sounds (from universal.dll)
            'ui_click':   'buttonHit.opus',
            'pixelateIn': 'pixelateIn.opus',
            'powerup':    'powerup.opus', # Example, add if you have it
            
            # Themed sounds (from the active theme's DLL)
            'hover':      'hover.opus',
            'multiply':   'cardTap.opus',
            'score_combine': 'score.opus',
            'score_land': 'impact.opus',
            'buff_select':'buffSelect.opus',
            'buff_hold':  'buffHold.opus',
            'card_pop':   'cardTap.opus',
            'error':      'reject.opus',
            'card_slide': 'scroll.opus',
            'scroll':     'scroll.opus',
            'cardTap':    'cardTap.opus',
            'cardRotate': 'cardThrow.opus',
            'split':      'cardSplit.opus',
            'card_split': 'cardSplit.opus',
            'cardShatter': 'cardShatter.opus',
        }
        
        base_filename = sound_map.get(name)
        if not base_filename:
            print(f"Warning: Unknown SFX name '{name}'")
            return None if return_channel else None # MODIFIED
            
        sound = None
        if name in UNIVERSAL_SOUNDS:
            sound = self._get_or_load_sound(base_filename, 'universal')
        else:
            sound = self._get_or_load_sound(base_filename, 'theme')
        
        if sound:
            volume = options.game_settings['sfx_volume']
            
            if name in ['hover', 'cardRotate']:
                volume *= 0.3
            
            # --- FIX 4: Volume adjustment for Ancient theme ---
            if self.current_theme == 'ancient' and name not in UNIVERSAL_SOUNDS:
                volume *= 2.0
            
            sound.set_volume(min(1.0, volume)) # Clamp volume at 1.0
            ch = pygame.mixer.find_channel()
            if ch:
                ch.play(sound)
                if return_channel: # <-- ADD THIS
                    return ch
        
        if return_channel: # <-- ADD THIS
            return None

    def play_card_tap(self, click_count):
        self.play_sfx('cardTap')

    def play_adaptive_music(self, variant):
        if not self.is_initialized:
            return

        if not self.music_started:
            print("🔊 Starting all music tracks (sync).")
            for v, ch in self.music_channels.items():
                track = self.music_tracks.get(v)
                if track and ch:
                    ch.play(track, loops=-1)
            self.music_started = True

        if not options.game_settings['sound_on']:
            if not self.music_paused_by_user:
                for ch in self.music_channels.values():
                    ch.set_volume(0)
                self.music_paused_by_user = True
            self.current_track_variant = variant
            return

        if self.music_paused_by_user:
            self.music_paused_by_user = False
            self.update_music_volume()

        active_variant = variant
        if variant == 'main_menu':
            track_choice = options.game_settings.get('main_menu_track', 'default')
            if track_choice == 'alternate':
                active_variant = 'main_menu_alt'

        if self.current_track_variant == active_variant or self.is_crossfading:
            return
        
        # --- THIS IS THE FIX ---
        # Handle the very first time music is played, when no track is currently active.
        if self.current_track_variant is None:
            print(f"▶️ Instantly starting first track: '{active_variant}'")
            target_channel = self.music_channels.get(active_variant)
            if target_channel:
                target_volume = options.game_settings.get('music_volume', 1.0)
                target_channel.set_volume(target_volume)
                self.current_track_variant = active_variant
            return
        # --- END OF FIX ---

        # For all subsequent track changes, use the crossfade.
        self.crossfade_to_track(active_variant)
        
        if variant in ['popup', 'shop'] and self.current_track_variant not in ['popup', 'shop']:
            self.previous_track_variant = self.current_track_variant


    def revert_to_previous_music(self):
        self.play_adaptive_music(self.previous_track_variant)

    def toggle_main_menu_music(self):
        if self.current_track_variant in ['main_menu', 'main_menu_alt']:
            self.current_track_variant = None
            self.play_adaptive_music('main_menu')

    def update_music_volume(self):
        if not self.is_initialized or self.music_paused_by_user:
            return
        volume = options.game_settings.get('music_volume', 1.0)
        if options.game_settings['sound_on']:
            ch = self.music_channels.get(self.current_track_variant)
            if ch:
                ch.set_volume(volume)
        else:
            for ch in self.music_channels.values():
                ch.set_volume(0)

    def stop_music(self):
        if not self.is_initialized:
            return
        for ch in self.music_channels.values():
            ch.stop()
        self.music_started = False
        self.current_track_variant = None

    def crossfade_to_track(self, target_variant):
        if self.is_crossfading or not self.current_track_variant:
            return

        print(f"Crossfading from '{self.current_track_variant}' to '{target_variant}'")
        self.fade_out_channel = self.music_channels.get(self.current_track_variant)
        self.fade_in_channel = self.music_channels.get(target_variant)

        if not self.fade_out_channel or not self.fade_in_channel:
            print("❌ Crossfade failed: one of the channels is missing.")
            return

        self.is_crossfading = True
        self.crossfade_timer = 0
        self.fade_start_volume = self.fade_out_channel.get_volume()
        self.fade_target_variant = target_variant

        # Ensure the target track is playing (it will be at volume 0 initially)
        self.fade_in_channel.set_volume(0)

    def update(self):
        if not self.is_crossfading:
            return

        self.crossfade_timer += 16.6 # Approximate time per frame in ms
        progress = min(1.0, self.crossfade_timer / self.crossfade_duration)

        target_volume = options.game_settings.get('music_volume', 1.0)

        # Fade out the old track
        if self.fade_out_channel:
            new_out_volume = self.fade_start_volume * (1.0 - progress)
            self.fade_out_channel.set_volume(new_out_volume)

        # Fade in the new track
        if self.fade_in_channel:
            new_in_volume = target_volume * progress
            self.fade_in_channel.set_volume(new_in_volume)

        # When the fade is complete
        if progress >= 1.0:
            print("✅ Crossfade complete.")
            self.is_crossfading = False
            self.current_track_variant = self.fade_target_variant
            
            # Finalize volumes to prevent tiny lingering sounds
            if self.fade_out_channel:
                self.fade_out_channel.set_volume(0)
            if self.fade_in_channel:
                self.fade_in_channel.set_volume(target_volume)

            # Clean up
            self.fade_out_channel = None
            self.fade_in_channel = None
sound_manager = SoundManager()