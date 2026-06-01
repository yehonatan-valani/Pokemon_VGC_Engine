import requests
from core.battle_state import GameState, PokemonState
from search.legal_moves import Action

# מטמון (Cache) גלובלי. שומר קדימויות של מתקפות שכבר ביררנו מול סמוגון.
MOVE_PRIORITY_CACHE = {}

def get_move_priority(move_name: str) -> int:
    """
    שואב את הקדימות (Priority) של מתקפה. 
    בודק קודם בזיכרון, ואם חסר - שואל את השרת של סמוגון.
    """
    if move_name in MOVE_PRIORITY_CACHE:
        return MOVE_PRIORITY_CACHE[move_name]
        
    try:
        payload = {"gen": 9, "move_name": move_name}
        res = requests.post("http://localhost:3000/move_info", json=payload, timeout=2)
        
        if res.status_code == 200:
            priority = res.json().get('priority', 0)
            MOVE_PRIORITY_CACHE[move_name] = priority # שמירה למטמון לעתיד!
            return priority
    except Exception as e:
        print(f"Error fetching priority for {move_name}: {e}")
        
    # במקרה של שגיאה או מתקפה לא ידועה, נניח קדימות 0
    MOVE_PRIORITY_CACHE[move_name] = 0
    return 0

def get_action_order_score(action: Action, attacker: PokemonState) -> float:
    """
    מחשב ציון לסדר תור: קדימות (Priority) היא העיקר, מהירות (Speed) היא שובר שוויון.
    """
    # החלפות תמיד מתבצעות לפני כל המתקפות (Priority עצום)
    if action.action_type == "SWITCH":
        return 999999.0 
        
    if not attacker:
        return -999999.0
        
    # שאיבה דינמית של ה-Priority ממסד הנתונים של סמוגון! (אין יותר Hardcoding)
    base_priority = get_move_priority(action.move_name)
    
    # חישוב: קדימות מוכפלת במספר עצום כדי שמהירות לא תעקוף אותה לעולם.
    score = (base_priority * 10000.0) + attacker.speed
    
    return score