import os
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("mobile_api")

# Try to import pyjnius for Android native calls, fallback to stubs if not on Android
try:
    from jnius import autoclass
    ON_ANDROID = True
except ImportError:
    ON_ANDROID = False
    logger.warning("pyjnius not found. Falling back to mobile API stubs.")

# Load mobile state (Premium status, ad counts)
MOBILE_STATE_FILE = "mobile_state.json"

def _load_state():
    if os.path.exists(MOBILE_STATE_FILE):
        try:
            with open(MOBILE_STATE_FILE, "r") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load mobile state: {e}")
    return {"premium_active": False, "games_since_last_ad": 0}

def _save_state(state):
    try:
        with open(MOBILE_STATE_FILE, "w") as f:
            json.dump(state, f)
    except Exception as e:
        logger.error(f"Failed to save mobile state: {e}")

_current_state = _load_state()


class AdManager:
    """Manages AdMob Interstitial and Rewarded Ads via pyjnius."""
    def __init__(self):
        self.games_since_last_ad = _current_state.get("games_since_last_ad", 0)
        self.premium_active = _current_state.get("premium_active", False)
        
        if ON_ANDROID:
            # Initialize AdMob SDK here if needed
            # self.AdRequest = autoclass('com.google.android.gms.ads.AdRequest')
            # self.InterstitialAd = autoclass('com.google.android.gms.ads.interstitial.InterstitialAd')
            pass

    def update_premium_status(self, is_premium):
        self.premium_active = is_premium
        _current_state["premium_active"] = is_premium
        _save_state(_current_state)

    def show_rewarded_ad(self, on_success_callback, on_fail_callback=None):
        """Show a rewarded ad to continue the game."""
        logger.info("Showing Rewarded Ad (Stub)...")
        if ON_ANDROID:
            # TODO: Implement actual AdMob rewarded video call via pyjnius
            # For now, simulate success
            if on_success_callback:
                on_success_callback()
            self.games_since_last_ad = 0
            _current_state["games_since_last_ad"] = 0
            _save_state(_current_state)
        else:
            # Desktop fallback: simulate ad success immediately
            logger.info("[DESKTOP STUB] Ad watched successfully.")
            if on_success_callback:
                on_success_callback()
            self.games_since_last_ad = 0
            _current_state["games_since_last_ad"] = 0
            _save_state(_current_state)

    def show_interstitial(self):
        """Show an interstitial ad between games."""
        logger.info("Showing Interstitial Ad (Stub)...")
        if ON_ANDROID:
            # TODO: Implement actual AdMob interstitial call
            pass
        else:
            logger.info("[DESKTOP STUB] Interstitial ad displayed.")

    def on_game_end(self):
        """Called every time a game finishes to track interstitial timing."""
        if self.premium_active:
            return
            
        self.games_since_last_ad += 1
        logger.info(f"Games since last ad: {self.games_since_last_ad}")
        
        if self.games_since_last_ad >= 7:
            self.show_interstitial()
            self.games_since_last_ad = 0
            
        _current_state["games_since_last_ad"] = self.games_since_last_ad
        _save_state(_current_state)


class BillingManager:
    """Manages Google Play Billing for the $5.99 Fortiori Premium purchase."""
    def __init__(self):
        self.is_premium = _current_state.get("premium_active", False)
        if ON_ANDROID:
            # TODO: Initialize Google Play Billing Client
            pass

    def purchase_premium(self, on_success=None, on_cancel=None):
        """Trigger the Google Play purchase flow for Fortiori Premium."""
        logger.info("Initiating Premium Purchase ($5.99) (Stub)...")
        if ON_ANDROID:
            try:
                PythonActivity = autoclass('org.kivy.android.PythonActivity')
                Toast = autoclass('android.widget.Toast')
                String = autoclass('java.lang.String')
                context = PythonActivity.mActivity
                
                # Since we can't block the UI thread, we just run a Toast and simulate success
                # Real billing requires implementing BillingClientStateListener in a PythonJavaClass
                context.runOnUiThread(type('ToastRunnable', (autoclass('java.lang.Object'),), {
                    '__javainterfaces__': ['java/lang/Runnable'],
                    'run': lambda self: Toast.makeText(context, String("Launching Google Play Billing..."), Toast.LENGTH_SHORT).show()
                })())
            except Exception as e:
                logger.error(f"JNI Error: {e}")
            self._on_purchase_success(on_success)
        else:
            # Desktop fallback: simulate successful purchase
            logger.info("[DESKTOP STUB] Purchase successful.")
            self._on_purchase_success(on_success)

    def _on_purchase_success(self, callback):
        self.is_premium = True
        _current_state["premium_active"] = True
        _save_state(_current_state)
        # Inform AdManager
        mobile_ads.update_premium_status(True)
        if callback:
            callback()

    def check_purchases(self):
        """Restore purchases on startup."""
        if ON_ANDROID:
            # TODO: Query active purchases from Google Play
            pass
        return self.is_premium


class GamesServicesManager:
    """Manages Google Play Games Services for achievements and leaderboards."""
    def __init__(self):
        if ON_ANDROID:
            # TODO: Initialize GPGS client
            pass

    def unlock_achievement(self, achievement_id):
        """Unlock an achievement using its GPGS ID."""
        logger.info(f"Unlocking GPGS achievement: {achievement_id}")
        if ON_ANDROID:
            # TODO: Native call to Games.getAchievementsClient(...).unlock(achievement_id)
            pass
            
    def submit_score(self, leaderboard_id, score):
        """Submit high score to GPGS."""
        logger.info(f"Submitting score {score} to leaderboard {leaderboard_id}")
        if ON_ANDROID:
            # TODO: Native call
            pass


# Global instances to be imported by the game
mobile_ads = AdManager()
mobile_billing = BillingManager()
mobile_gpgs = GamesServicesManager()
