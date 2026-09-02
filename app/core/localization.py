"""
ZenithX ERP - Localization Support
"""

from typing import Dict, Any

_active_language = "English"

# We support EXACTLY these 7 languages as per the prompt
SUPPORTED_LANGUAGES = [
    "English",
    "Hindi",
    "Kannada",
    "Chinese",
    "Japanese",
    "Telugu",
    "Tamil"
]

TRANSLATIONS: Dict[str, Dict[str, str]] = {
    "Hindi": {
        "Save": "सहेजें (Save)",
        "Cancel": "रद्द करें (Cancel)",
        "OK": "ठीक है (OK)",
        "Error": "त्रुटि (Error)",
        "Success": "सफलता (Success)",
        "Company Profile": "कंपनी प्रोफाइल (Company Profile)",
        "Preferences": "प्राथमिकताएं (Preferences)",
        "Backup & Restore": "बैकअप और पुनर्स्थापना (Backup & Restore)",
        "Language:": "भाषा:",
        "Welcome back": "वापसी पर स्वागत है",
        "Welcome back,": "वापसी पर स्वागत है,",
        "Search companies by name, GSTIN, or city...": "नाम, GSTIN, या शहर से खोजें...",
        "Create New Company": "नई कंपनी बनाएं",
        "Logout": "लॉग आउट",
        "No companies found.": "कोई कंपनी नहीं मिली।"
    },
    "Kannada": {
        "Save": "ಉಳಿಸಿ (Save)",
        "Cancel": "ರದ್ದುಗೊಳಿಸಿ (Cancel)",
        "OK": "ಸರಿ (OK)",
        "Error": "ದೋಷ (Error)",
        "Success": "ಯಶಸ್ಸು (Success)",
        "Company Profile": "ಕಂಪನಿ ಪ್ರೊಫೈಲ್",
        "Preferences": "ಆದ್ಯತೆಗಳು",
        "Backup & Restore": "ಬ್ಯಾಕಪ್ ಮತ್ತು ಮರುಸ್ಥಾಪನೆ",
        "Language:": "ಭಾಷೆ:",
        "Welcome back": "ಮರಳಿ ಸ್ವಾಗತ",
        "Welcome back,": "ಮರಳಿ ಸ್ವಾಗತ,",
        "Search companies by name, GSTIN, or city...": "ಹೆಸರು, GSTIN, ಅಥವಾ ನಗರದಿಂದ ಹುಡುಕಿ...",
        "Create New Company": "ಹೊಸ ಕಂಪನಿ ರಚಿಸಿ",
        "Logout": "ಲಾಗ್ ಔಟ್",
        "No companies found.": "ಯಾವುದೇ ಕಂಪನಿಗಳು ಕಂಡುಬಂದಿಲ್ಲ."
    },
    "Chinese": {
        "Save": "保存 (Save)",
        "Cancel": "取消 (Cancel)",
        "OK": "确定 (OK)",
        "Error": "错误 (Error)",
        "Success": "成功 (Success)",
        "Company Profile": "公司简介",
        "Preferences": "偏好设置",
        "Backup & Restore": "备份与恢复",
        "Language:": "语言:",
        "Welcome back": "欢迎回来",
        "Welcome back,": "欢迎回来,",
        "Search companies by name, GSTIN, or city...": "按名称，GSTIN 或城市搜索...",
        "Create New Company": "创建新公司",
        "Logout": "登出",
        "No companies found.": "未找到公司。"
    },
    "Japanese": {
        "Save": "保存 (Save)",
        "Cancel": "キャンセル (Cancel)",
        "OK": "OK",
        "Error": "エラー (Error)",
        "Success": "成功 (Success)",
        "Company Profile": "会社概要",
        "Preferences": "設定",
        "Backup & Restore": "バックアップと復元",
        "Language:": "言語:",
        "Welcome back": "お帰りなさい",
        "Welcome back,": "お帰りなさい,",
        "Search companies by name, GSTIN, or city...": "名前、GSTIN、または都市で検索...",
        "Create New Company": "新しい会社を作成",
        "Logout": "ログアウト",
        "No companies found.": "会社が見つかりません。"
    },
    "Telugu": {
        "Save": "సేవ్ చేయండి (Save)",
        "Cancel": "రద్దు చేయండి (Cancel)",
        "OK": "సరే (OK)",
        "Error": "లోపం (Error)",
        "Success": "విజయం (Success)",
        "Company Profile": "కంపెనీ ప్రొఫైల్",
        "Preferences": "ప్రాధాన్యతలు",
        "Backup & Restore": "బ్యాకప్ మరియు పునరుద్ధరణ",
        "Language:": "భాష:",
        "Welcome back": "తిరిగి స్వాగతం",
        "Welcome back,": "తిరిగి స్వాగతం,",
        "Search companies by name, GSTIN, or city...": "పేరు, GSTIN, లేదా నగరం ద్వారా శోధించండి...",
        "Create New Company": "కొత్త కంపెనీని సృష్టించండి",
        "Logout": "లాగ్ అవుట్",
        "No companies found.": "ఎటువంటి కంపెనీలు కనుగొనబడలేదు."
    },
    "Tamil": {
        "Save": "சேமி (Save)",
        "Cancel": "ரத்து செய் (Cancel)",
        "OK": "சரி (OK)",
        "Error": "பிழை (Error)",
        "Success": "வெற்றி (Success)",
        "Company Profile": "நிறுவனத்தின் சுயவிவரம்",
        "Preferences": "விருப்பங்கள்",
        "Backup & Restore": "காப்பு மற்றும் மீட்டமை",
        "Language:": "மொழி:",
        "Welcome back": "மீண்டும் வரவேற்கிறோம்",
        "Welcome back,": "மீண்டும் வரவேற்கிறோம்,",
        "Search companies by name, GSTIN, or city...": "பெயர், GSTIN, அல்லது நகரம் மூலம் தேடவும்...",
        "Create New Company": "புதிய நிறுவனத்தை உருவாக்கு",
        "Logout": "வெளியேறு",
        "No companies found.": "நிறுவனங்கள் எதுவும் காணப்படவில்லை."
    }
}

def set_active_language(lang_code: str) -> None:
    """Set the globally active language for UI translation."""
    global _active_language
    if lang_code in SUPPORTED_LANGUAGES:
        _active_language = lang_code
    else:
        _active_language = "English"

def get_active_language() -> str:
    """Get the active language code."""
    return _active_language

def tr(key: str, context: str = "") -> str:
    """Translate a key into the active language."""
    if _active_language == "English":
        return key
    
    lang_dict = TRANSLATIONS.get(_active_language, {})
    return lang_dict.get(key, key)
