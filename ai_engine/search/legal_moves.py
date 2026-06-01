from dataclasses import dataclass
from typing import List, Tuple
import itertools
from core.battle_state import GameState, PokemonState

@dataclass
class Action:
    """
    מייצג פעולה בודדת של פוקימון יחיד על המגרש.
    """
    action_type: str     # "MOVE", "SWITCH", או "NONE" (אם הפוקימון מת/לא קיים)
    active_slot: int     # 0 (שמאל) או 1 (ימין)
    is_player: bool = True  # <--- התוספת החדשה
    move_name: str = ""  
    target: str = ""     # "opp_0" (שמאל יריב), "opp_1" (ימין יריב), "ally"
    switch_idx: int = -1 # אינדקס הפוקימון בספסל שאליו מחליפים

    def __str__(self):
        if self.action_type == "SWITCH":
            return f"[Slot {self.active_slot}] Switch to Bench {self.switch_idx}"
        elif self.action_type == "NONE":
            return f"[Slot {self.active_slot}] No Action (Fainted/Empty)"
        return f"[Slot {self.active_slot}] Use {self.move_name} on {self.target}"

def get_moves_for_pokemon(pokemon: PokemonState) -> List[str]:
    if pokemon.name == "Sneasler":
        return ["Close Combat", "Dire Claw"] # החלפנו לו מתקפה רק לטסט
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

    moves = get_moves_for_pokemon(pokemon)
    for move in moves:
        # חובה להעביר is_player=is_player כדי שהסימולטור יידע של מי הפעולה
        actions.append(Action(action_type="MOVE", active_slot=slot, is_player=is_player, move_name=move, target="opp_0"))
        actions.append(Action(action_type="MOVE", active_slot=slot, is_player=is_player, move_name=move, target="opp_1"))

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
    # כדי שהמכפלה הקרטזית לא תחזיר רשימה ריקה לגמרי.
    if not slot_0_actions:
        slot_0_actions = [Action(action_type="NONE", active_slot=0)]
    if not slot_1_actions:
        slot_1_actions = [Action(action_type="NONE", active_slot=1)]
        
    # מחשב את כל השילובים: כל פעולה אפשרית של חייל א' עם כל פעולה של חייל ב'
    combinations = list(itertools.product(slot_0_actions, slot_1_actions))
    
    return combinations