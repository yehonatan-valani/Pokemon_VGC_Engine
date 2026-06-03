from dataclasses import dataclass
from typing import List, Tuple
import itertools
import requests # <--- ייבוא חדש בשביל ה-Cache
from core.battle_state import GameState, PokemonState

# ==========================================
# מטמון מטרות - חוסך פניות לשרת ה-Node.js
# ==========================================
MOVE_TARGETS_CACHE = {}

def get_valid_targets_for_move(move_name: str) -> List[str]:
    """
    שואב דינמית מסמוגון את המטרות החוקיות למתקפה.
    מתרגם את המטרות של סמוגון למערכת שלנו.
    """
    if move_name in MOVE_TARGETS_CACHE:
        return MOVE_TARGETS_CACHE[move_name]

    valid_targets = ["opp_0", "opp_1"] # ברירת מחדל
    
    try:
        res = requests.post("http://localhost:3000/move_info", json={"gen": 9, "move_name": move_name}, timeout=1)
        if res.status_code == 200:
            smogon_target = res.json().get("target", "normal")
            
            if smogon_target == "self":
                valid_targets = ["self"]
            elif smogon_target in ["ally", "adjacentAlly"]:
                valid_targets = ["ally"]
            elif smogon_target in ["allAdjacent", "allAdjacentFoes"]:
                valid_targets = ["opp_0", "opp_1"] 
            else:
                valid_targets = ["opp_0", "opp_1"]
                
    except Exception as e:
        print(f"⚠️ Cache Miss Error for move '{move_name}': {e}")
        
    MOVE_TARGETS_CACHE[move_name] = valid_targets
    return valid_targets

# ==========================================
# מחלקות ופונקציות הליבה
# ==========================================
@dataclass
class Action:
    """
    מייצג פעולה בודדת של פוקימון יחיד על המגרש.
    """
    action_type: str     # "MOVE", "SWITCH", או "NONE" (אם הפוקימון מת/לא קיים)
    active_slot: int     # 0 (שמאל) או 1 (ימין)
    is_player: bool = True  
    move_name: str = ""  
    target: str = ""     # "opp_0", "opp_1", "ally", "self"
    switch_idx: int = -1 # אינדקס הפוקימון בספסל שאליו מחליפים

    def __str__(self):
        if self.action_type == "SWITCH":
            return f"[Slot {self.active_slot}] Switch to Bench {self.switch_idx}"
        elif self.action_type == "NONE":
            return f"[Slot {self.active_slot}] No Action (Fainted/Empty)"
        return f"[Slot {self.active_slot}] Use {self.move_name} on {self.target}"


def get_moves_for_pokemon(pokemon: PokemonState) -> List[str]:
    if pokemon.name == "Sneasler":
        return ["Close Combat", "Dire Claw"] 
    elif pokemon.name == "Charizard":
        return ["Heat Wave", "Air Slash"]
    elif pokemon.name == "Sableye":
        return ["Protect", "Sunny Day", "Disable", "Encore"]
    return ["Tackle"]


def get_legal_actions_for_slot(state: GameState, is_player: bool, slot: int) -> List[Action]:
    actions = []
    active_team = state.player_active if is_player else state.opponent_active
    bench_team = state.player_bench if is_player else state.opponent_bench
    
    pokemon = active_team[slot]
    
    if not pokemon or pokemon.is_fainted or pokemon.hp_percent <= 0:
        return []

    # 1. קודם כל, לוקחים את המתקפות הידועות (מהטסטר, או מהיריב שחשף בקרב)
    moves = list(pokemon.known_moves)
    
    # 2. השלמת מתקפות מהמטא (אם אנחנו לא בטסטר)
    if not getattr(state, 'debug_mode', False): 
        # זמנית: אנחנו מרשים למנוע להשלים מתקפות גם לפוקימונים שלנו וגם ליריב
        if len(moves) < 4:
            meta_moves = get_moves_for_pokemon(pokemon) 
            for m in meta_moves:
                if m not in moves:
                    moves.append(m)
                if len(moves) == 4:
                    break

    # 3. בניית פעולות התקיפה בצורה דינמית (עם Cache)
    for move in moves:
        valid_targets = get_valid_targets_for_move(move)
        
        for target in valid_targets:
            actions.append(Action(
                action_type="MOVE", 
                active_slot=slot, 
                is_player=is_player, 
                move_name=move, 
                target=target
            ))

    # 4. בניית פעולות ההחלפה (Switch)
    for i, b_poke in enumerate(bench_team):
        if b_poke and not b_poke.is_fainted and b_poke.hp_percent > 0:
            actions.append(Action(action_type="SWITCH", active_slot=slot, is_player=is_player, switch_idx=i))
            
    return actions


def get_all_legal_turn_combinations(state: GameState, is_player: bool) -> List[Tuple[Action, Action]]:
    """
    הפונקציה המרכזית למנוע החיפוש:
    מחזירה את כל שילובי התור האפשריים (המכפלה של פעולות שמאל X פעולות ימין).
    """
    slot_0_actions = get_legal_actions_for_slot(state, is_player, 0)
    slot_1_actions = get_legal_actions_for_slot(state, is_player, 1)
    
    # מנגנון הגנה: אם אין פעולות (למשל הפוקימון מת), נדחוף פעולת "NONE"
    if not slot_0_actions:
        slot_0_actions = [Action(action_type="NONE", active_slot=0, is_player=is_player)]
    if not slot_1_actions:
        slot_1_actions = [Action(action_type="NONE", active_slot=1, is_player=is_player)]
        
    # מחשב את כל השילובים: כל פעולה אפשרית של חייל א' עם כל פעולה של חייל ב'
    combinations = list(itertools.product(slot_0_actions, slot_1_actions))
    
    return combinations