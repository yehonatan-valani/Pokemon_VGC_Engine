# config.py

FORMAT_CONFIG = {
    "generation": 9,
    # הכתובת למסד הנתונים של הפורמט הנוכחי
    "db_url": "https://www.smogon.com/stats/2026-04/chaos/gen9championsvgc2026regma-1760.json",
    
    # Feature Flags (דגלי תכונות) - מה חוקי בפורמט הזה?
    "mechanics": {
        "mega_evolution": True,
        "z_moves": False,
        "terastallization": False,  # יופעל כשנחזור ל-Reg G / VGC רגיל
        "dynamax": False
    }
}