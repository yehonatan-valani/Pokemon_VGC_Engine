from core.battle_state import GameState, PokemonState
from search.simulator import get_winner

# --- משקולות בסיס ---
WEIGHT_FAINTED = 1000.0      
WEIGHT_HP_PERCENT = 2.0      
WEIGHT_STAT_BOOST = 30.0     

# מילון סטטוסים - מדורג לפי החומרה שלהם ב-VGC
STATUS_PENALTIES = {
    "Healthy": 0.0,
    "Sleep": -150.0,      # משתק את הפוקימון לחלוטין (לפחות לזמן הקרוב)
    "Freeze": -150.0,     # כמו שינה, רק נדיר יותר
    "Paralysis": -80.0,   # חותך מהירות (קריטי) וסיכוי לא לזוז
    "Burn": -80.0,        # פוגע קשה בתוקפים פיזיים + נזק שיורי
    "Poison": -30.0,      # נזק שיורי קל, פחות משפיע בקרבות VGC קצרים
    "Toxic": -60.0        # נזק מצטבר, בעייתי לפוקימונים הגנתיים
}

def evaluate_pokemon(pokemon: PokemonState, is_physical_attacker: bool = False) -> float:
    """מעריך פוקימון בודד בהתחשב בסוג הסטטוס והמצב שלו"""
    if not pokemon:
        return 0.0
    
    if pokemon.is_fainted or pokemon.hp_percent <= 0:
        return -WEIGHT_FAINTED
        
    score = pokemon.hp_percent * WEIGHT_HP_PERCENT
    
    for stat, boost in pokemon.boosts.items():
        score += (boost * WEIGHT_STAT_BOOST)
        
    # שקלול חכם של סטטוסים
    if pokemon.status in STATUS_PENALTIES:
        penalty = STATUS_PENALTIES[pokemon.status]
        
        # בונוס מחשבה: Burn גרוע פי 2 אם הפוקימון הוא תוקף פיזי (למשל Sneasler)
        if pokemon.status == "Burn" and is_physical_attacker:
            penalty *= 2.0
            
        score += penalty
        
    return score

def evaluate_speed_control(state: GameState, is_player: bool) -> float:
    """
    מחשב את הערך האמיתי של מצב המהירות כרגע (Tailwind vs Trick Room).
    לוקח בחשבון אם אנחנו כבר מהירים יותר, ואם Trick Room פעיל.
    """
    score = 0.0
    tw_turns = state.tailwind_player if is_player else state.tailwind_opponent
    tr_turns = state.trick_room
    
    # שליפת הפוקימונים הפעילים על המגרש
    my_active = state.player_active if is_player else state.opponent_active
    opp_active = state.opponent_active if is_player else state.player_active
    
    # סינון פוקימונים חיים בלבד
    my_alive = [p for p in my_active if p and not p.is_fainted and p.hp_percent > 0]
    opp_alive = [p for p in opp_active if p and not p.is_fainted and p.hp_percent > 0]
    
    if not my_alive or not opp_alive:
        return 0.0

    # מציאת המהירות המקסימלית בכל צד על המגרש כרגע
    my_max_speed = max([p.speed for p in my_alive], default=0)
    opp_max_speed = max([p.speed for p in opp_alive], default=0)

    # --- לוגיקת Trick Room ---
    if tr_turns > 0:
        # תחת TR, הפוקימון האיטי יותר הוא המהיר. נתגמל אם אנחנו איטיים יותר.
        if my_max_speed < opp_max_speed:
            score += 80.0 * (tr_turns / 5.0)
            
        # אם יש TR, טיילוינד הוא נזק עצמי מוחלט! עונש כבד.
        if tw_turns > 0:
            score -= 50.0 
            
        return score

    # --- לוגיקת Tailwind (אין Trick Room) ---
    if tw_turns > 0:
        # אם הפוקימונים שלנו כבר יותר מהירים משל היריב גם בלי הבוסט - הטיילוינד מיותר
        if my_max_speed > opp_max_speed * 1.5:
            return 0.0 
            
        # ספירת פוקימונים שנשארו ליריב
        opp_team = state.opponent_active + state.opponent_bench if is_player else state.player_active + state.player_bench
        living_opponents = sum(1 for p in opp_team if p and not p.is_fainted and p.hp_percent > 0)
        
        if living_opponents <= 1:
            return 20.0 # יתרון מזערי מול פוקימון אחרון
            
        # אם הטיילוינד קריטי ומשנה את מאזן המהירות
        score += 100.0 * (tw_turns / 4.0)

    return score

def evaluate_state(state: GameState) -> float:
    # 1. השתלטות (Override): בודקים אם המשחק הוכרע
    winner = get_winner(state)
    if winner == "Player":
        return 10000.0  # ניצחון מוחלט (הכי חשוב)
    elif winner == "Opponent":
        return -10000.0 # הפסד מוחלט
    elif winner == "Mutual_KO":
        # ב-VGC אנחנו רוצים שה-AI ישאף לניצחון נקי, ולא ייקח סיכונים של התעלפות הדדית.
        # לכן, גם התעלפות הדדית מקבלת אצלנו בינתיים ציון של הפסד.
        return -10000.0 
        
    # 2. אם המשחק עדיין נמשך, מחשבים נקודות לפי HP, סטטוסים וכו'
    player_score = 0.0
    opponent_score = 0.0
    
    for p in state.player_active:
        player_score += evaluate_pokemon(p)
    for p in state.player_bench:
        player_score += evaluate_pokemon(p)
        
    for p in state.opponent_active:
        opponent_score += evaluate_pokemon(p)
    for p in state.opponent_bench:
        opponent_score += evaluate_pokemon(p)
        
    player_score += evaluate_speed_control(state, is_player=True)
    opponent_score += evaluate_speed_control(state, is_player=False)
        
    return player_score - opponent_score

