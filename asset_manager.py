import pygame
import sys
import os
import hashlib
import shutil
import zipfile

def resource_path(relative_path):
    """Get absolute path to resource, works for dev and for PyInstaller"""
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(os.path.dirname(__file__))
    return os.path.join(base_path, relative_path)

def get_cache_dir(app_name="Fortiori"):
    """Gets a platform-specific, user-local cache directory."""
    try:
        from jnius import autoclass
        # Android specific cache dir
        PythonActivity = autoclass('org.kivy.android.PythonActivity')
        cache_dir = PythonActivity.mActivity.getCacheDir().getAbsolutePath()
        path = os.path.join(cache_dir, app_name)
    except Exception:
        if sys.platform == "win32":
            path = os.path.join(os.environ.get('APPDATA', ''), app_name, 'cache')
        else: # macOS and Linux
            path = os.path.join(os.path.expanduser('~'), '.cache', app_name)
    os.makedirs(path, exist_ok=True)
    return path

class AssetsManager:
    """A singleton class to load and manage all game assets from encrypted archives."""
    
    # --- ARCHIVE CONFIG ---
    # We now use standard .zip files instead of encrypted .dlls for mobile performance
    ASSETS_ARCHIVE = "assets.zip"
    BUFFS_ARCHIVE = "buffs.zip"
    DEBUFFS_ARCHIVE = "debuffs.zip"
    DATING_ARCHIVE = "dating.zip"
    
    def __init__(self):
        self.game_icon = None
        self.title_image = None
        self.mungo_bg = None
        self.lmb_icon_raw = None
        self.rmb_icon_raw = None
        self.scroll_icon_raw = None
        self.fonts = {}
        self.font_path_pixel = ""
        self.font_path_readable = ""
        self.tutorial_icons = {}
        
        self.use_cache = False
        self.cache_dir = get_cache_dir()

    def _unpack_archive(self, archive_name, subfolder):
        """Generic unpacker for standard zip archive to a specific cache subfolder."""
        archive_path_abs = resource_path(archive_name)
        target_dir = os.path.join(self.cache_dir, subfolder)
        hash_file = os.path.join(self.cache_dir, f'{subfolder}.md5')

        if not os.path.exists(archive_path_abs):
            print(f"⚠️ Archive '{archive_name}' not found. Cache for '{subfolder}' will not be built.")
            return False

        try:
            with open(archive_path_abs, 'rb') as f:
                current_hash = hashlib.md5(f.read()).hexdigest()
        except Exception as e:
            print(f"Error reading archive {archive_name}: {e}")
            return False
        
        stored_hash = None
        if os.path.exists(hash_file):
            with open(hash_file, 'r') as f:
                stored_hash = f.read()

        if current_hash == stored_hash and os.path.exists(target_dir):
            return True

        print(f"⚙️ Extracting '{archive_name}' to {target_dir}...")
        
        if os.path.exists(target_dir):
            shutil.rmtree(target_dir)
        os.makedirs(target_dir, exist_ok=True)

        try:
            with zipfile.ZipFile(archive_path_abs, 'r') as zip_ref:
                zip_ref.extractall(target_dir)
            
            with open(hash_file, 'w') as f:
                f.write(current_hash)
            
            print(f"✅ '{archive_name}' extracted successfully.")
            return True
        except Exception as e:
            print(f"❌ Failed to extract '{archive_name}': {e}")
            return False

    def initialize(self, text_scale_options, current_settings):
        print("Asset manager initializing...")
        
        assets_ok = self._unpack_archive(self.ASSETS_ARCHIVE, "assets")
        buffs_ok = self._unpack_archive(self.BUFFS_ARCHIVE, "buffs")
        debuffs_ok = self._unpack_archive(self.DEBUFFS_ARCHIVE, "debuffs")
        dating_ok = self._unpack_archive(self.DATING_ARCHIVE, "dating")

        self.use_cache = assets_ok and buffs_ok and debuffs_ok and dating_ok
        
        if not self.use_cache:
            print("⚠️ Warning: One or more archives failed to load. Some assets may be missing.")

        self._load_font_paths()
        self._load_images()
        self.load_fonts(text_scale_options, current_settings)
        self.load_tutorial_icons()
        print("Asset loading complete.")

    def get_cache_path(self, subfolder, filename):
        return os.path.join(self.cache_dir, subfolder, filename)

    def _get_file_path(self, filename):
        return os.path.join(self.cache_dir, 'assets', filename)

    def _load_image_from_cache(self, filename):
        path = self._get_file_path(filename)
        try:
            return pygame.image.load(path)
        except Exception:
            return pygame.Surface((32, 32))

    def _load_font_paths(self):
        try:
            from localization import get_font_paths
            pixel, readable = get_font_paths()
            self.font_path_pixel = pixel
            self.font_path_readable = readable
        except ImportError:
            self.font_path_pixel = "alagard.ttf"
            self.font_path_readable = "Lato.ttf"

    def _load_font_from_cache(self, filename, size):
        # 1. Try assets cache
        path1 = self._get_file_path(filename)
        if os.path.exists(path1):
            return pygame.font.Font(path1, size)
            
        # 2. Fallback from pixel to readable if pixel fails
        try:
            from localization import get_font_paths
            pixel_file, readable_file = get_font_paths()
            if filename == pixel_file and filename != readable_file:
                fb_path1 = self._get_file_path(readable_file)
                if os.path.exists(fb_path1): return pygame.font.Font(fb_path1, size)
        except Exception:
            pass
            
        # 3. Default pygame font fallback
        return pygame.font.SysFont('Arial', size)

    def reload_fonts_for_language(self, text_scale_options, current_settings):
        """Reloads fonts after a language change. Call this when the user switches languages."""
        self._load_font_paths()
        self.load_fonts(text_scale_options, current_settings)
        self.load_tutorial_icons()

    # --- RESTORED METHOD ---
    def get_font(self, font_type, size):
        """Returns a loaded font object from cache."""
        import options
        if options.game_settings.get('readability_mode', False) and font_type != 'extra_large':
            font_type = 'readable'
            
        # 1. First, check if we have this exact type and size cached directly from load_fonts
        # Actually load_fonts only stores specific pre-defined sizes. So `get_font` needs to cache dynamically.
        cache_key = f"{font_type}_{size}"
        if hasattr(self, '_dynamic_fonts_cache'):
            if cache_key in self._dynamic_fonts_cache:
                return self._dynamic_fonts_cache[cache_key]
        else:
            self._dynamic_fonts_cache = {}

        # 2. If not in cache, load it and store it
        if font_type == 'pixel': 
            path = self.font_path_pixel
        elif font_type == 'readable': 
            path = self.font_path_readable
        else: 
            path = self.font_path_pixel
            
        try:
            loaded_font = self._load_font_from_cache(path, size)
            self._dynamic_fonts_cache[cache_key] = loaded_font
            return loaded_font
        except Exception as e:
            print(f"Error loading font {path} at size {size}: {e}")
            fb_font = pygame.font.Font(None, size)
            self._dynamic_fonts_cache[cache_key] = fb_font
            return fb_font
            
    def get_dating_image(self, filename):
        """Loads an image from the 'dating' cache using a case-insensitive lookup if needed."""
        path = os.path.join(self.cache_dir, 'dating', filename)
        if not os.path.exists(path):
            # Try to find case-insensitive match
            directory = os.path.join(self.cache_dir, 'dating')
            if os.path.exists(directory):
                for f in os.listdir(directory):
                    if f.lower() == filename.lower():
                        path = os.path.join(directory, f)
                        break
        
        try:
            return pygame.image.load(path).convert_alpha()
        except Exception as e:
            print(f"Error loading dating image {filename}: {e}")
            return pygame.Surface((64, 64))
    # -----------------------

    def _load_images(self):
        try:
            self.game_icon = self._load_image_from_cache("game.ico")
        except Exception as e:
            print(f"Warning: Could not load 'game.ico': {e}")
            self.game_icon = pygame.Surface((32, 32))
            
        try:
            loaded_image = self._load_image_from_cache("title.png").convert_alpha()
            width, height = loaded_image.get_size()
            new_size = (int(width * 0.7), int(height * 0.7))
            self.title_image = pygame.transform.smoothscale(loaded_image, new_size)
        except Exception as e:
            print(f"Warning: Could not load 'title.png': {e}")
            self.title_image = pygame.Surface((400, 150), pygame.SRCALPHA)
            
        try:
            self.mungo_bg = self._load_image_from_cache("mungo.png").convert()
        except Exception as e:
            print(f"Warning: Could not load 'mungo.png': {e}")
            self.mungo_bg = None
            
        try:
            self.lmb_icon_raw = self._load_image_from_cache("lmb_icon.png").convert_alpha()
            self.rmb_icon_raw = self._load_image_from_cache("rmb_icon.png").convert_alpha()
            self.scroll_icon_raw = self._load_image_from_cache("scroll_icon.png").convert_alpha()
        except Exception as e:
            print(f"Warning: Could not load tutorial icons: {e}")

    def load_fonts(self, text_scale_options, current_settings):
        scale_name = current_settings.get('text_scale', 'Small')
        scale = text_scale_options.get(scale_name, 1.0)
        
        is_readable_mode = current_settings.get('readability_mode', False)
        
        # Decide which base font path to use for scale calculations
        active_font_path = self.font_path_readable if is_readable_mode else self.font_path_pixel

        # PressStart2P and DotGothic16 are denser than alagard — scale sizes
        font_name_lower = os.path.basename(active_font_path).lower()
        if 'pressstart' in font_name_lower:
            font_scale = 0.55  # PressStart2P is very dense
        elif 'dotgothic' in font_name_lower:
            font_scale = 0.70  # DotGothic16 is moderately dense
        elif 'notosans' in font_name_lower:
            font_scale = 0.75  # NotoSans used as pixel fallback or in readable mode
        else:
            font_scale = 1.0  # alagard or Lato default

        font_sizes = {
            'large': int(96 * scale * font_scale),
            'extra_large': int(120 * scale * font_scale),
            'font': int(42 * scale * font_scale),
            'small': int(30 * scale * font_scale),
            'tiny': int(28 * scale * font_scale),
        }

        default_font = pygame.font.Font(None, 30)

        for key, size in font_sizes.items():
            # If readability_mode is true, map ALL primary font keys to the readable font cache
            path_to_load = self.font_path_readable if is_readable_mode and key != 'extra_large' else self.font_path_pixel
            
            try:
                self.fonts[key] = self._load_font_from_cache(path_to_load, max(10, size))
            except Exception as e:
                print(f"Warning: Could not load active font for '{key}': {e}")
                self.fonts[key] = default_font

        try:
            readable_size = int(32 * scale)
            self.fonts['readable'] = self._load_font_from_cache(self.font_path_readable, readable_size)
        except Exception as e:
            print(f"Warning: Could not load readable font: {e}")
            self.fonts['readable'] = default_font

    def load_tutorial_icons(self):
        small_font = self.fonts.get('small')
        if not small_font:
            return

        icon_height = small_font.get_height()
        self.tutorial_icons.clear()

        icon_map = {
            '[LMB]': self.lmb_icon_raw,
            '[RMB]': self.rmb_icon_raw,
            '[SCROLL]': self.scroll_icon_raw
        }

        for key, raw_icon in icon_map.items():
            if raw_icon:
                try:
                    self.tutorial_icons[key] = pygame.transform.smoothscale(raw_icon, (icon_height, icon_height))
                except Exception:
                    self.tutorial_icons[key] = pygame.Surface((icon_height, icon_height), pygame.SRCALPHA)
            else:
                self.tutorial_icons[key] = pygame.Surface((icon_height, icon_height), pygame.SRCALPHA)

assets = AssetsManager()