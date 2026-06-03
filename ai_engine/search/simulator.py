import copy
import random
import requests
from typing import List, Tuple
from search.action_ordering import get_action_order_score
from core.battle_state import GameState, PokemonState
from search.legal_moves import Action

DEBUG_MODE = False

def log_debug(hook_name: str, details: str):
    if DEBUG_MODE:
        print(f"  [HOOK MISSED] {hook_name}: {details} (Not fully implemented yet)")

# ==========================================
# The Forward Model / Simulator
# ==========================================

def simulate_turn(state: GameState, actions: List[Action]) -> GameState:
    new_state = copy.deepcopy(state)

    switches = [a for a in actions if a.action_type == "SWITCH"]
    moves = [a for a in actions if a.action_type == "MOVE"]
    # מיון דינמי חכם: נעזר ב-Cache מול סמוגון כדי לדרג Priority ו-Speed
    moves.sort(
        key=lambda a: get_action_order_score(a, _get_pokemon_from_action(new_state, a)), 
        reverse=True
    )

    # תעדוף מהלכים: דוחף את Protect לראש התור כדי שיופעל לפני שהיריבים תוקפים
    moves.sort(key=lambda a: 4 if a.move_name == "Protect" else 0, reverse=True)

    # 1. אירועי כניסה ויציאה (Switching)
    for switch_action in switches:
        _execute_switch(new_state, switch_action)
        trigger_on_switch_in(new_state, switch_action.active_slot, switch_action.is_player)

    # 2+3. אירועי מתקפות (The Attack Loop)
    for move_action in moves:
        attacker = _get_pokemon_from_action(new_state, move_action)
        target = _get_target_from_action(new_state, move_action)

        if not attacker or attacker.is_fainted:
            continue 

       # ---> Auto-Redirection (Smart Targeting) <---
        # אנחנו צריכים להפנות מחדש גם אם הפוקימון מת, וגם אם המשבצת ריקה מראש (None)
        if target is None or target.is_fainted:
            if move_action.target in ["opp_0", "opp_1"]:
                other_slot = 1 if move_action.target == "opp_0" else 0
                
                # מי הצוות שמגן? (אם התוקף הוא שחקן, המגן הוא היריב, ולהפך)
                defending_team = new_state.opponent_active if move_action.is_player else new_state.player_active
                potential_target = defending_team[other_slot]
                
                if potential_target and not potential_target.is_fainted:
                    target = potential_target
                    log_debug("Redirection", f"{attacker.name}'s attack redirected to {target.name}!")
                else:
                    continue # שתי המשבצות ריקות או מתות - המתקפה נכשלת
            else:
                continue # אם זה Target כמו self או ally ואין שם אף אחד, המתקפה נכשלת
        # ----------------------------------------

        if not trigger_on_before_move(new_state, attacker, move_action.move_name):
            continue
            
        modified_move = trigger_on_modify_move(new_state, attacker, move_action.move_name)

        if not trigger_on_try_hit(new_state, attacker, target, modified_move):
            continue

        # --- חישוב מטרות חיות עבור מתקפות Spread ---
        target_side = new_state.opponent_active if move_action.target.startswith("opp") else new_state.player_active
        living_targets = sum(1 for p in target_side if p and not p.is_fainted and p.hp_percent > 0)
        is_active_doubles = living_targets > 1
        # ----------------------------------------

        # קריאה ל-API של סמוגון ב-Node.js
        raw_damage = 0.0
        try:
            crit_boost = 0
            if attacker.item in ["Scope Lens", "Razor Claw"]: crit_boost += 1
            if attacker.ability == "Super Luck": crit_boost += 1

            payload = {
                "gen": 9,
                "attacker": {"name": attacker.name, "item": attacker.item, "ability": attacker.ability, "nature": attacker.nature, "status": attacker.status},
                "defender": {"name": target.name, "item": target.item, "ability": target.ability, "nature": target.nature},
                "move_name": modified_move,
                "attacker_crit_boost": crit_boost,
                "is_active_doubles": is_active_doubles
            }
            res = requests.post("http://localhost:3000/calculate_damage", json=payload)
            
            if res.status_code == 200:
                data = res.json()
                normal_rolls = data.get('normal_rolls_percent', [0.0])
                crit_rolls = data.get('crit_rolls_percent', [0.0])
                crit_chance = data.get('crit_chance', 0.04167)
                
                # --- דגימת מונטה קרלו ---
                is_crit = random.random() < crit_chance
                
                if is_crit:
                    raw_damage = random.choice(crit_rolls)
                    log_debug("DamageCalc", f"CRITICAL HIT! ({modified_move}) Rolled {raw_damage:.1f}%")
                else:
                    raw_damage = random.choice(normal_rolls)
                    
        except Exception as e:
            log_debug("NodeJS_Calc", f"Failed to calculate damage for {modified_move} - {e}")
        
        # --- שורת ההגנה הראשונה (אם השרת החזיר null/None בטעות) ---
        if raw_damage is None:
            raw_damage = 0.0

        actual_damage = trigger_on_damage(new_state, target, raw_damage)
        
        # --- שורת ההגנה השנייה (אם פונקציית ה-Hook לא החזירה כלום) ---
        if actual_damage is None:
            actual_damage = 0.0

        target.hp_percent -= actual_damage

        trigger_on_damaged(new_state, attacker, target)
        trigger_on_after_move_secondary(new_state, attacker, target, modified_move)

        if target.hp_percent <= 0:
            target.is_fainted = True
            trigger_on_faint(new_state, target)
            
        if attacker.hp_percent <= 0:
            attacker.is_fainted = True
            trigger_on_faint(new_state, attacker)

        trigger_on_after_move(new_state, attacker)

        # === העצירה הקשיחה: אם מישהו הפסיד, עוצרים באמצע התור ===
        if is_game_over(new_state):
            log_debug("GameOver", "Match ended mid-turn!")
            break

    # 4. אירועי סוף תור (Residuals)
    # הרעל וכו' יופעלו אך ורק אם המשחק לא הסתיים!
    if not is_game_over(new_state):
        trigger_on_residual(new_state)

    return new_state


# ==========================================
# פונקציות ה-Hooks 
# ==========================================

def trigger_on_switch_in(state: GameState, slot: int, is_player: bool):
    log_debug("onSwitchIn", f"Slot {slot} (Player: {is_player})")

def trigger_on_before_move(state: GameState, pokemon: PokemonState, move: str) -> bool:
    if pokemon.status == "Sleep":
        return False

    # --- מכניקת Protect ---
    if move == "Protect":
        # מחשב סיכוי: 100% -> 33.3% -> 11.1%
        success_chance = 1.0 / (3 ** pokemon.consecutive_protects)
        
        if random.random() < success_chance:
            pokemon.is_protected = True
            pokemon.consecutive_protects += 1
            log_debug("Protect", f"🛡️ {pokemon.name} protected itself! (Chance: {success_chance:.1%})")
        else:
            pokemon.consecutive_protects = 0
            log_debug("Protect", f"❌ {pokemon.name}'s Protect failed!")
            
        # מחזירים False כדי שהמנוע לא ינסה לשלוח את Protect למחשבון הנזק
        return False 
    else:
        # אם הפוקימון השתמש במתקפה אחרת, המונה מתאפס
        pokemon.consecutive_protects = 0

    return True

def trigger_on_modify_move(state: GameState, pokemon: PokemonState, move: str) -> str:
    return move

def trigger_on_try_hit(state: GameState, attacker: PokemonState, target: PokemonState, move: str) -> bool:
    if not target: return False
    
    # --- חסימת Protect ---
    if target.is_protected:
        log_debug("Protect", f"🛡️ {attacker.name}'s {move} was blocked by {target.name}'s Protect!")
        return False # המתקפה נכשלת! לא יורד נזק.
        
    return True

def trigger_on_damage(state: GameState, target: PokemonState, raw_damage: float) -> float:
    return raw_damage

def trigger_on_damaged(state: GameState, attacker: PokemonState, target: PokemonState):
    log_debug("onDamaged", f"{target.name} checking for Rough Skin/Helmet against {attacker.name}")

def trigger_on_after_move_secondary(state: GameState, attacker: PokemonState, target: PokemonState, move: str):
    log_debug("onAfterMoveSecondary", f"Checking stat drops/Defiant for {target.name}")
    # אם תרצה להשאיר את ה-White Herb של סניסלר להדגמה, תוכל להכניס את הבלוק שלו לכאן.

def trigger_on_faint(state: GameState, pokemon: PokemonState):
    log_debug("onFaint", f"Processing faint logic for {pokemon.name}")

def trigger_on_after_move(state: GameState, pokemon: PokemonState):
    pass 

def trigger_on_residual(state: GameState):
    if state.trick_room > 0: state.trick_room -= 1
    if state.tailwind_player > 0: state.tailwind_player -= 1
    if state.tailwind_opponent > 0: state.tailwind_opponent -= 1
        
    for p in state.player_active + state.opponent_active:
        if p and not p.is_fainted:
            p.is_protected = False # איפוס מגן מתור קודם
            
            # --- חישוב נזק מסטטוס (כוויה או רעל) ---
            if p.status in ["Burn", "Poison", "Bad Poison"]:
                p.hp_percent -= 12.5 # נזק סטנדרטי של שמינית מהחיים
                log_debug("onResidual", f"{p.name} took damage from {p.status}!")
                
                # אם הפוקימון מת מהרעל בסוף התור!
                if p.hp_percent <= 0:
                    p.is_fainted = True
                    trigger_on_faint(state, p)

# ==========================================
# עזרי שליפה (Internal Helpers)
# ==========================================
def _execute_switch(state: GameState, action: Action):
    active_team = state.player_active if action.is_player else state.opponent_active
    bench_team = state.player_bench if action.is_player else state.opponent_bench
    
    outgoing_poke = active_team[action.active_slot]
    incoming_poke = bench_team[action.switch_idx]
    
    active_team[action.active_slot] = incoming_poke
    bench_team[action.switch_idx] = outgoing_poke

def _get_pokemon_from_action(state: GameState, action: Action) -> PokemonState | None:
    active_team = state.player_active if action.is_player else state.opponent_active
    return active_team[action.active_slot]

def _get_target_from_action(state: GameState, action: Action) -> PokemonState | None:
    if action.target == "self":
        active_team = state.player_active if action.is_player else state.opponent_active
        return active_team[action.active_slot]
    elif action.target == "opp_0":
        return state.opponent_active[0] if action.is_player else state.player_active[0]
    elif action.target == "opp_1":
        return state.opponent_active[1] if action.is_player else state.player_active[1]
    elif action.target == "ally":
        ally_slot = 1 if action.active_slot == 0 else 0
        return state.player_active[ally_slot] if action.is_player else state.opponent_active[ally_slot]
    return None

def is_game_over(state: GameState) -> bool:
    player_alive = any(p and not p.is_fainted and p.hp_percent > 0 for p in state.player_active + state.player_bench)
    opp_alive = any(p and not p.is_fainted and p.hp_percent > 0 for p in state.opponent_active + state.opponent_bench)
    return not player_alive or not opp_alive

def get_winner(state: GameState) -> str:
    player_alive = any(p and not p.is_fainted and p.hp_percent > 0 for p in state.player_active + state.player_bench)
    opp_alive = any(p and not p.is_fainted and p.hp_percent > 0 for p in state.opponent_active + state.opponent_bench)
    
    if player_alive and not opp_alive: return "Player"
    if opp_alive and not player_alive: return "Opponent"
    if not player_alive and not opp_alive: 
        # חוקי VGC: אין באמת תיקו. אם שני הפוקימונים האחרונים התעלפו במקביל, 
        # המנצח נקבע לפי Tiebreakers (מי עשה את מתקפת הריקויל, או מי איטי יותר אם שניהם מתו מרעל).
        return "Mutual_KO" 
        
    return "None"