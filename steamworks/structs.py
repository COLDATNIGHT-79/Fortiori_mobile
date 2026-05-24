from ctypes import *


# --- SECTION 1: Existing Structs (from your file) ---

class FindLeaderboardResult_t(Structure):
    """ Represents the STEAMWORKS LeaderboardFindResult_t call result type """
    _fields_ = [
        ("leaderboardHandle", c_uint64),
        ("leaderboardFound", c_uint32)
    ]


class CreateItemResult_t(Structure):
    _fields_ = [
        ("result", c_int),
        ("publishedFileId", c_uint64),
        ("userNeedsToAcceptWorkshopLegalAgreement", c_bool)
    ]


class SubmitItemUpdateResult_t(Structure):
    _fields_ = [
        ("result", c_int),
        ("userNeedsToAcceptWorkshopLegalAgreement", c_bool),
        ("publishedFileId", c_uint64)
    ]


class ItemInstalled_t(Structure):
    _fields_ = [
        ("appId", c_uint32),
        ("publishedFileId", c_uint64)
    ]


class SubscriptionResult(Structure):
    _fields_ = [
        ("result", c_int32),
        ("publishedFileId", c_uint64)
    ]

class MicroTxnAuthorizationResponse_t(Structure):
    _fields_ = [
        ("appId", c_uint32),
        ("orderId", c_uint64),
        ("authorized", c_bool)
    ]

# --- SECTION 2: Missing Structs (Add this) ---
# These are the definitions required for handling achievement and stat callbacks.

class UserStatsReceived_t(Structure):
    """
    Called when stats and achievements have been received from the server.
    """
    _fields_ = [
        ("m_nGameID", c_uint64),      # The App ID for which stats are being received
        ("m_eResult", c_int),        # EResult enum (1 for success)
        ("m_steamIDUser", c_uint64)  # The Steam ID of the user whose stats are received
    ]


class UserStatsStored_t(Structure):
    """
    Result of a request to store the user's stats.
    """
    _fields_ = [
        ("m_nGameID", c_uint64),      # The App ID for which stats are being stored
        ("m_eResult", c_int)         # EResult enum (1 for success)
    ]