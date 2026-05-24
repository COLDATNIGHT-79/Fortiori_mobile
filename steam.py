import os
import time
import threading
import traceback

# This helps find the steam_api64.dll file when running on Windows
try:
    os.add_dll_directory(os.getcwd())
except AttributeError:
    # This function doesn't exist on non-Windows platforms, which is fine.
    pass

try:
    from steamworks import STEAMWORKS, SteamNotRunningException
except (ImportError, ModuleNotFoundError) as e:
    print(f"⚠️ Could not import steamworks library. Steam features will be disabled. Error: {e}")
    STEAMWORKS = None
    SteamNotRunningException = None

# --- Global State Variables ---
steam_obj = None
is_steam_running = False
# This flag is crucial. It tells the AchievementManager when it's safe to send unlock commands.
stats_ready = False 
app_id = None
# --- NEW: Define the App ID for the wallpaper DLC ---
WALLPAPER_DLC_APP_ID = 4083350


def initialize_steam():
    """
    Initializes the STEAMWORKS class and starts a background thread
    to wait for user stats to be synchronized. This prevents the game from freezing on startup.
    """
    global steam_obj, is_steam_running, app_id
    
    if not STEAMWORKS:
        print("-> Steamworks library not found. Skipping initialization.")
        return

    try:
        print("🚀 Initializing STEAMWORKS class...")
        steam_obj = STEAMWORKS()
        steam_obj.initialize()
        app_id = steam_obj.app_id
        is_steam_running = True
        print(f"✅ STEAMWORKS Initialized Successfully. App ID: {app_id}")
        
        # Start the stat initialization process in a separate thread.
        threading.Thread(target=_initialize_stats_thread, daemon=True).start()
        
    except (SteamNotRunningException, Exception) as e:
        print(f"❌ Steam is not running or a critical error occurred during initialization: {e}")
        is_steam_running = False

def _initialize_stats_thread():
    """
    BACKGROUND THREAD: Requests stats and waits for the confirmation callback from Steam.
    Once the callback is received, it sets the global 'stats_ready' flag.
    """
    global stats_ready
    if not is_steam_running:
        return

    print("THREAD: 🔄 Requesting initial user stats from Steam...")
    # RequestCurrentStats() is asynchronous. It returns immediately.
    # Steam will send a 'UserStatsReceived_t' callback when it's done.
    if not steam_obj.UserStats.RequestCurrentStats():
        print("THREAD: ❌ Failed to send stats request to Steam.")
        return

    print("THREAD: ⏳ Waiting for Steam to synchronize stats and run callbacks...")
    
    # Wait for the callback to be processed by the main thread.
    timeout = 30  # Wait up to 30 seconds
    start_time = time.time()
    print(f"THREAD: ⏳ Waiting up to {timeout}s for Steam to synchronize stats...")
    
    while time.time() - start_time < timeout:
        # A reliable way to check if the callback has been received is to see if
        # we can get data that is only available after sync, like an achievement's name.
        # This will only succeed after the main thread's `run_callbacks()` has processed the response.
        try:
            if steam_obj.UserStats.GetNumAchievements() > 0 and steam_obj.UserStats.GetAchievementName(0):
                stats_ready = True
                print("THREAD: ✅ Steam stats are now ready! Achievements can be unlocked.")
                # Log available achievements
                _log_available_achievements()
                # We must call this on the main instance so it can process its queue.
                achievement_manager.process_pending_unlocks()
                return # Exit the thread successfully
        except Exception as e:
            print(f"THREAD: Error checking achievement data: {e}")
        
        time.sleep(0.5) # Wait a bit before checking again

    print("THREAD: ⚠️ WARNING: Steam stats failed to initialize within the time limit.")

def _log_available_achievements():
    """Log all configured achievements for debugging purposes."""
    try:
        count = steam_obj.UserStats.GetNumAchievements()
        print(f"🔎 Found {count} achievements configured for this App ID:")
        
        for idx in range(count):
            api_name = steam_obj.UserStats.GetAchievementName(idx)
            is_unlocked = steam_obj.UserStats.GetAchievement(api_name)  # Fixed: Remove unpacking
            status = "✅ Unlocked" if is_unlocked else "🔒 Locked"
            print(f"  [{status}] - API Name: {api_name}")
            
    except Exception as e:
        print(f"Error logging achievements: {e}")

def get_achievement_status(api_name):
    """Get the current status of an achievement."""
    if not is_steam_running or not stats_ready:
        return False
    
    try:
        is_unlocked = steam_obj.UserStats.GetAchievement(api_name)  # Remove the unpacking
        return is_unlocked
    except Exception as e:
        print(f"Error getting achievement status for '{api_name}': {e}")
        return False

def get_all_achievements():
    """Get all configured achievements and their status."""
    if not is_steam_running or not stats_ready:
        return []
    
    achievements = []
    try:
        count = steam_obj.UserStats.GetNumAchievements()
        for idx in range(count):
            api_name = steam_obj.UserStats.GetAchievementName(idx)
            is_unlocked = steam_obj.UserStats.GetAchievement(api_name)  # Remove the unpacking
            achievements.append({
                'api_name': api_name,
                'unlocked': is_unlocked
            })
    except Exception as e:
        print(f"Error getting all achievements: {e}")
    
    return achievements

def is_dlc_installed(dlc_app_id):
    """Checks if a specific DLC is installed and owned according to Steam."""
    if not is_steam_running or not steam_obj:
        print("-> Cannot check DLC status, Steam is not running.")
        return False
    
    # Wait a moment for Steam to fully initialize
    if not stats_ready:
        print(f"-> DLC Check: Stats not ready yet, DLC check may be unreliable.")
    
    try:
        is_installed = steam_obj.Apps.IsDLCInstalled(dlc_app_id)
        print(f"-> Raw Steam API response for DLC {dlc_app_id}: {is_installed}")
        
        if is_installed:
            print(f"✅ DLC Check: App ID {dlc_app_id} is installed.")
        else:
            print(f"-> DLC Check: App ID {dlc_app_id} is NOT installed.")
        return is_installed
    except Exception as e:
        print(f"❌ An error occurred while checking for DLC {dlc_app_id}: {e}")
        traceback.print_exc()
        return False

class AchievementManager:
    """A robust system to handle unlocking achievements via a queue."""
    def __init__(self):
        self._pending_unlocks = set()
        self._unlocked_this_session = set()

    def unlock(self, api_name):
        """
        Public method to unlock an achievement.
        If Steam is ready, it unlocks immediately. Otherwise, it queues the achievement.
        This is the ONLY method other modules should call.
        """
        # Ensure we're working with bytes (Steam API format)
        if isinstance(api_name, str):
            api_name = api_name.encode('utf-8')
        elif not isinstance(api_name, bytes):
            api_name = str(api_name).encode('utf-8')
            
        print(f"🏆 Achievement unlock requested for: '{api_name.decode('utf-8')}'")
        
        if not is_steam_running:
            print("-> ❌ Steam is not running. Cannot unlock.")
            return False

        if api_name in self._unlocked_this_session:
            print(f"-> ✅ Already unlocked or processed '{api_name.decode('utf-8')}' in this session.")
            return True

        # Add to the session set immediately to prevent duplicate processing
        self._unlocked_this_session.add(api_name)

        if stats_ready:
            # If stats are ready, we can try to unlock right away.
            return self._unlock_now(api_name)
        else:
            # Otherwise, add it to our queue to be processed later.
            print(f"-> ⏳ Stats not ready. Queuing '{api_name.decode('utf-8')}'.")
            self._pending_unlocks.add(api_name)
            return True

    def _unlock_now(self, api_name):
        """Internal method that performs the actual unlock. Should only be called when stats_ready is True."""
        try:
            print(f"-> 🚀 Attempting to unlock '{api_name.decode('utf-8')}' on Steam...")
            is_unlocked = steam_obj.UserStats.GetAchievement(api_name)  # Remove the unpacking
            
            if not is_unlocked:
                # Set the achievement locally
                set_success = steam_obj.UserStats.SetAchievement(api_name)
                print(f"-> SetAchievement('{api_name.decode('utf-8')}') result: {set_success}")
                
                if set_success:
                    # IMPORTANT: StoreStats() pushes the changes to Steam's servers
                    # and triggers the UI popup for the user.
                    store_success = steam_obj.UserStats.StoreStats()
                    print(f"-> StoreStats() result: {store_success}")
                    
                    if store_success:
                        print(f"-> ✅ Successfully unlocked '{api_name.decode('utf-8')}'!")
                        return True
                    else:
                        print(f"-> ❌ Failed to store achievement '{api_name.decode('utf-8')}' to Steam servers.")
                        return False
                else:
                    print(f"-> ❌ Failed to set achievement '{api_name.decode('utf-8')}' locally.")
                    return False
            else:
                print(f"-> '{api_name.decode('utf-8')}' was already unlocked on Steam. No action needed.")
                return True
                
        except Exception:
            print(f"-> ❌ An unexpected error occurred while trying to unlock '{api_name.decode('utf-8')}':")
            print(traceback.format_exc())
            return False
            
    def process_pending_unlocks(self):
        """
        Called every frame from the main loop. If stats are ready,
        it processes and clears the achievement queue.
        """
        if stats_ready and self._pending_unlocks:
            print(f"-> 🔄 Stats are ready! Processing {len(self._pending_unlocks)} queued achievement(s).")
            # Create a copy to iterate over, as we're modifying the set
            for name in list(self._pending_unlocks):
                success = self._unlock_now(name)
                self._pending_unlocks.remove(name)
                if not success:
                    print(f"-> ⚠️ Failed to unlock queued achievement: {name.decode('utf-8')}")

    def get_pending_count(self):
        """Get the number of pending achievements waiting to be unlocked."""
        return len(self._pending_unlocks)

    def is_ready(self):
        """Check if the achievement system is ready to process unlocks."""
        return stats_ready and is_steam_running

# Create a single, global instance for the whole game to use.
achievement_manager = AchievementManager()

def shutdown_steam():
    """Properly shutdown the Steam API."""
    global steam_obj, is_steam_running, stats_ready
    
    if is_steam_running and steam_obj:
        print("🛑 Shutting down Steamworks...")
        try:
            steam_obj.unload()
            print("✅ Steamworks shut down successfully.")
        except Exception as e:
            print(f"⚠️ Warning during Steamworks shutdown: {e}")
        finally:
            steam_obj = None
            is_steam_running = False
            stats_ready = False