import pygame
import os
import sys
import time
import json
import threading
import atexit
import glob
from datetime import datetime

IS_WINDOWS = os.name == 'nt'
if IS_WINDOWS:
    import ctypes
    import win32gui
    import win32con
    import win32api
    import winreg
    from pystray import MenuItem as item, Menu, Icon
    from PIL import Image, ImageGrab

try:
    from wallpaper import WallpaperScene
    from asset_manager import assets
except ImportError as e:
    print(f"Error: Could not import required modules: {e}")
    print("Please ensure 'wallpaper.py' and 'asset_manager.py' are in the same directory as this script.")
    input("Press Enter to exit.")
    sys.exit()

# --- CONSTANTS ---
USER_DIR = os.path.expanduser("~")
SAVES_DIR = os.path.join(USER_DIR, "Documents", "Fortiori Wallpapers")

app_state = {
    "running": True,
    "paused": False,
    "wallpaper_thread": None,
    "tray_icon": None,
    "original_wallpaper": None,
    "pending_preset": None, # New: Stores path of preset to load
}


def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        base_path = sys._MEIPASS
    except AttributeError:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# --- Wallpaper and System Functions ---

def setup_true_wallpaper(pygame_window_hwnd):
    """ Sets the Pygame window as a true desktop wallpaper, behind the icons. """
    if not IS_WINDOWS:
        return
    try:
        progman = win32gui.FindWindow("Progman", None)
        win32gui.SendMessageTimeout(progman, 0x052C, 0, 0, win32con.SMTO_NORMAL, 1000)
        target_worker_w = 0
        worker_w_hwnd = 0
        while True:
            worker_w_hwnd = win32gui.FindWindowEx(None, worker_w_hwnd, "WorkerW", None)
            if not worker_w_hwnd:
                break
            h_view = win32gui.FindWindowEx(worker_w_hwnd, None, "SHELLDLL_DefView", None)
            if h_view:
                target_worker_w = win32gui.FindWindowEx(None, worker_w_hwnd, "WorkerW", None)
                break
        if not target_worker_w:
            raise Exception("Could not find the target WorkerW for wallpaper.")
        win32gui.SetParent(pygame_window_hwnd, target_worker_w)
    except Exception as e:
        print(f"An error occurred while setting up the real-time wallpaper: {e}")
        quit_application()

def save_current_wallpaper():
    """Saves the path of the current desktop wallpaper."""
    if not IS_WINDOWS: return
    print("Saving current wallpaper...")
    try:
        path = win32gui.SystemParametersInfo(win32con.SPI_GETDESKWALLPAPER, 512, 0)
        app_state["original_wallpaper"] = path.strip('\x00')

        if app_state["original_wallpaper"]:
            print(f"Saved current wallpaper path: {app_state['original_wallpaper']}")
        else:
            print("Could not retrieve wallpaper path (it is likely a solid color).")

    except Exception as e:
        print(f"Warning: Could not get current wallpaper path. It will not be restored. Error: {e}")
        app_state["original_wallpaper"] = None

def restore_original_wallpaper():
    """Restores the original wallpaper and forces a shell refresh to clear artifacts."""
    if not IS_WINDOWS or not app_state.get("original_wallpaper"):
        return

    wallpaper_path = app_state["original_wallpaper"]
    if not wallpaper_path or not os.path.exists(wallpaper_path):
        print(f"Warning: Original wallpaper path not found or invalid. Cannot restore.")
        return
        
    print(f"Forcefully restoring original wallpaper and refreshing shell...")
    print(f"Path: {wallpaper_path}")
    try:
        SPI_SETDESKWALLPAPER = 0x0014
        SPIF_UPDATEINIFILE = 0x01
        SPIF_SENDWININICHANGE = 0x02

        ctypes.windll.user32.SystemParametersInfoW(
            SPI_SETDESKWALLPAPER,
            0,
            wallpaper_path,
            SPIF_UPDATEINIFILE | SPIF_SENDWININICHANGE
        )

        SHCNE_ASSOCCHANGED = 0x08000000
        SHCNF_FLUSH = 0x1000
        ctypes.windll.shell32.SHChangeNotify(SHCNE_ASSOCCHANGED, SHCNF_FLUSH, None, None)

        print("Original wallpaper restored and shell refreshed successfully.")
    except Exception as e:
        print(f"An error occurred during the wallpaper restoration/shell refresh: {e}")


def take_screenshot(location):
    """Captures the screen and saves it to the specified location."""
    print(f"Taking screenshot, saving to: {location}")
    save_dir = None
    if location == "desktop":
        save_dir = os.path.join(os.path.expanduser('~'), 'Desktop')

    if not save_dir or not os.path.isdir(save_dir):
        print(f"Error: Save directory '{save_dir}' not found.")
        return

    try:
        screenshot = ImageGrab.grab()
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        filename = f"screenshot_{timestamp}.png"
        save_path = os.path.join(save_dir, filename)
        screenshot.save(save_path)
        print(f"Screenshot saved to {save_path}")
    except Exception as e:
        print(f"Failed to take screenshot: {e}")


# --- Tray Icon Actions ---

def toggle_pause(icon, menu_item):
    """Toggles the paused state of the wallpaper animation."""
    app_state["paused"] = not app_state["paused"]
    print(f"Animation {'Paused' if app_state['paused'] else 'Resumed'}")

def quit_application():
    """Shuts down the application cleanly."""
    print("Quit requested. Shutting down...")
    app_state["running"] = False
    if app_state["tray_icon"]:
        app_state["tray_icon"].stop()

def trigger_load_preset(filepath):
    """Signals the main wallpaper thread to load this file."""
    print(f"Queueing preset load: {filepath}")
    app_state["pending_preset"] = filepath

def get_recent_saves_menu():
    """Generates the menu items for the last 5 saves."""
    files = glob.glob(os.path.join(SAVES_DIR, "*.fw"))
    # Sort files by modification time (newest first)
    files.sort(key=os.path.getmtime, reverse=True)
    
    # Take top 5
    recent_files = files[:5]
    
    if not recent_files:
        return Menu(item("No saves found", lambda: None, enabled=False))

    menu_items = []
    for f in recent_files:
        name = os.path.splitext(os.path.basename(f))[0]
        # Use a default argument (path=f) to capture the current value of f in the lambda
        menu_items.append(item(name, lambda icon, it, path=f: trigger_load_preset(path)))
    
    return Menu(*menu_items)

# --- Main Wallpaper Loop (runs in a separate thread) ---

def run_wallpaper():
    """
    Initializes Pygame and runs the main wallpaper loop.
    This function is intended to be run in a separate thread.
    """
    print("Wallpaper thread started.")
    pygame.init()

    # --- Configuration ---
    width = win32api.GetSystemMetrics(win32con.SM_CXSCREEN)
    height = win32api.GetSystemMetrics(win32con.SM_CYSCREEN)
    screen = pygame.display.set_mode((width, height), pygame.NOFRAME)
    pygame.display.set_caption("Real-Time Wallpaper Engine")
    pygame_hwnd = pygame.display.get_wm_info()['window']
    
    setup_true_wallpaper(pygame_hwnd)
    
    clock = pygame.time.Clock()

    # --- Scene Setup ---
    print("Loading wallpaper scene from settings...")
    try:
        wallpaper_scene = WallpaperScene(width, height)
    except Exception as e:
        print(f"Failed to initialize WallpaperScene: {e}")
        import traceback
        traceback.print_exc()
        quit_application()
        return

    # Ensure UI is hidden in runner mode
    wallpaper_scene.ui_visible = False
    wallpaper_scene.load_settings()
    print("Scene loaded successfully.")

    # --- Main Loop ---
    while app_state["running"]:
        try:
            # --- Load Pending Preset (Real-Time Switch) ---
            if app_state["pending_preset"]:
                path = app_state["pending_preset"]
                print(f"Runner loading preset: {path}")
                try:
                    # Use the scene's internal manager to load
                    success = wallpaper_scene.preset_manager.load_preset(path, wallpaper_scene)
                    if success:
                        wallpaper_scene.current_preset_filename = path
                        print("Preset loaded successfully.")
                    else:
                        print("Failed to load preset data.")
                except Exception as e:
                    print(f"Error loading preset in runner: {e}")
                
                # Clear the pending state
                app_state["pending_preset"] = None


            # --- OPTIMIZATION: Cap FPS to 30 ---
            dt = clock.tick(30) 
            
            if app_state["paused"]:
                time.sleep(0.1) 
                continue

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    app_state["running"] = False
            
            wallpaper_scene.update(dt)

            screen.fill((0, 0, 0))
            wallpaper_scene.draw(screen, dt)
            pygame.display.update()

        except KeyboardInterrupt:
            app_state["running"] = False
        except Exception as e:
            if "pygame.error: display Surface quit" not in str(e):
                print(f"An unexpected error occurred in the wallpaper loop: {e}")
                import traceback
                traceback.print_exc()
            app_state["running"] = False

    pygame.quit()
    print("Wallpaper thread stopped.")

# --- Main Execution ---

def main():
    """
    Main function to set up the system tray icon and start the wallpaper thread.
    """
    print("Starting real-time wallpaper engine...")
    if not IS_WINDOWS:
        print("This application requires Windows to run.")
        sys.exit()

    if not os.path.exists("wallpaper_settings.json"):
        print("Error: 'wallpaper_settings.json' not found.")
        sys.exit()
    
    if not os.path.exists("assets.dll"):
        print("Error: 'assets.dll' not found.")
        sys.exit()

    save_current_wallpaper()
    atexit.register(restore_original_wallpaper)

    # --- Start Wallpaper Thread ---
    app_state["wallpaper_thread"] = threading.Thread(target=run_wallpaper)
    app_state["wallpaper_thread"].daemon = True
    app_state["wallpaper_thread"].start()

    # --- Setup System Tray Icon ---
    try:
        icon_image = assets.game_icon
        if icon_image is None:
            raise Exception("game_icon is None")
    except Exception as e:
        print(f"Warning: Could not load icon from asset manager ({e}). Using a default icon.")
        icon_image = Image.new('RGB', (64, 64), color='black')

    # Define menu items
    menu_items = [
        item('Pause', toggle_pause, checked=lambda item: app_state["paused"]),
        
        # --- NEW: Dynamic Last 5 Saves Menu ---
        item('Load Recent Save', get_recent_saves_menu()), 
        
        item(
            'Screenshot',
            Menu(
                item('Save to Desktop', lambda: take_screenshot('desktop')),
            )
        ),
        Menu.SEPARATOR,
        item('Quit', quit_application)
    ]
    
    app_state["tray_icon"] = Icon("WallpaperEngine", icon_image, "Wallpaper Engine", menu=Menu(*menu_items))
    
    print("Engine running in system tray. Right-click the icon for options.")
    app_state["tray_icon"].run()

    print("Main thread: Tray icon stopped, proceeding to shut down.")
    if app_state["wallpaper_thread"].is_alive():
        app_state["wallpaper_thread"].join()
    
    print("Wallpaper engine has shut down cleanly.")
    sys.exit()

if __name__ == '__main__':
    main()