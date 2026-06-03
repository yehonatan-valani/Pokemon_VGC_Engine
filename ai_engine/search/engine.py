import itertools
import csv
import copy
from search.simulator import simulate_turn, get_winner
from typing import List, Tuple
from core.battle_state import GameState
from search.legal_moves import get_legal_actions_for_slot, Action
from search.simulator import simulate_turn

# ==========================================
# 1. פונקציית ההערכה (Heuristic)
# ==========================================
def evaluate_state(state: GameState) -> float:
    """
    נותן ציון מספרי למצב הלוח (Fitness). 
    ציון חיובי גבוה = אנחנו מנצחים. ציון שלילי = היריב מנצח.
    """
    score = 0.0
    
    # פרמטר א': הפרש אחוזי חיים (HP)
    for p in state.player_active + state.player_bench:
        if p and not p.is_fainted:
            score += p.hp_percent
            
    for p in state.opponent_active + state.opponent_bench:
        if p and not p.is_fainted:
            score -= p.hp_percent
            
    # פרמטר ב': בונוס ענק על הריגות (Faints) ועונש על מיתות שלנו
    player_faints = sum(1 for p in state.player_active + state.player_bench if not p or p.is_fainted)
    opp_faints = sum(1 for p in state.opponent_active + state.opponent_bench if not p or p.is_fainted)
    
    score -= player_faints * 150.0  # עונש כבד על איבוד פוקימון
    score += opp_faints * 150.0     # פרס גדול על הריגת יריב
    
    return score

# ==========================================
# 2. אלגוריתם החיפוש (Minimax + Monte Carlo)
# ==========================================
def get_best_turn(state: GameState, simulations_per_branch: int = 3, log_tree: bool = False) -> Tuple[Action, Action]:
    """
    מחשב את קומבינציית המהלכים הטובה ביותר לשני הפוקימונים שלנו.
    """
    # שלב א': שליפת כל המהלכים החוקיים
    p_slot0_actions = get_legal_actions_for_slot(state, is_player=True, slot=0)
    p_slot1_actions = get_legal_actions_for_slot(state, is_player=True, slot=1)
    
    opp_slot0_actions = get_legal_actions_for_slot(state, is_player=False, slot=0)
    opp_slot1_actions = get_legal_actions_for_slot(state, is_player=False, slot=1)
    
    # השלמת חסרים
    if not p_slot0_actions: p_slot0_actions = [Action(action_type="NONE", active_slot=0, is_player=True)]
    if not p_slot1_actions: p_slot1_actions = [Action(action_type="NONE", active_slot=1, is_player=True)]
    if not opp_slot0_actions: opp_slot0_actions = [Action(action_type="NONE", active_slot=0, is_player=False)]
    if not opp_slot1_actions: opp_slot1_actions = [Action(action_type="NONE", active_slot=1, is_player=False)]

    # שלב ב': מכפלה קרטזית
    player_combos = list(itertools.product(p_slot0_actions, p_slot1_actions))
    opp_combos = list(itertools.product(opp_slot0_actions, opp_slot1_actions))
    
    best_player_score = float('-inf')
    best_player_combo = None
    
    print(f"🧠 AI Engine analyzing {len(player_combos)} player combos vs {len(opp_combos)} opponent combos...")
    
    # === הכנה לרישום לאקסל ===
    tree_log_data = []
    
    def format_action(a):
        if not a or a.action_type in ['NONE', 'PASS']: return "NONE"
        if a.action_type == 'MOVE':
            return f"{a.move_name} (-> {getattr(a, 'target', 'N/A')})"
        return f"SWITCH({getattr(a, 'switch_idx', '')})"

    def generate_turn_summary(old_state: GameState, new_state: GameState) -> str:
        events = []
        for i in range(2):
            op, np = old_state.player_active[i], new_state.player_active[i]
            if op and np:
                if np.hp_percent < op.hp_percent: events.append(f"My {np.name} dropped to {np.hp_percent:.1f}%")
                if not op.is_fainted and np.is_fainted: events.append(f"💀 My {np.name} FAINTED")
                
            oo, no = old_state.opponent_active[i], new_state.opponent_active[i]
            if oo and no:
                if no.hp_percent < oo.hp_percent: events.append(f"Opp {no.name} dropped to {no.hp_percent:.1f}%")
                if not oo.is_fainted and no.is_fainted: events.append(f"💀 Opp {no.name} FAINTED")
                
        summary = " | ".join(events) if events else "No changes."
        
        # בדיקה מי ניצח והוספה לסיכום
        match_winner = get_winner(new_state)
        if match_winner == "Player":
            summary += " 🏆 RESULT: We Won!"
        elif match_winner == "Opponent":
            summary += " ❌ RESULT: Opponent Won!"
        elif match_winner == "Mutual_KO":
            summary += " ⚠️ RESULT: Mutual KO!"
            
        return summary

    # שלב ג': חיפוש העץ
    best_player_score = float('-inf')
    best_avg_score = float('-inf')  # <--- משתנה חדש לשבירת שוויון אגרסיבית
    best_player_combo = None

    for p_combo in player_combos:
        worst_score_from_opp = float('inf') 
        sum_scores_for_p_combo = 0.0 # סוכם את התוצאות מול כל תגובות היריב
        
        p_str = f"[{format_action(p_combo[0])}, {format_action(p_combo[1])}]"
        
        for opp_combo in opp_combos:
            total_sim_score = 0.0
            last_summary = ""
            
            for _ in range(simulations_per_branch):
                import copy
                state_copy = copy.deepcopy(state)
                actions_to_simulate = [p_combo[0], p_combo[1], opp_combo[0], opp_combo[1]]
                future_state = simulate_turn(state_copy, actions_to_simulate)
                
                total_sim_score += evaluate_state(future_state)
                
                if log_tree:
                    last_summary = generate_turn_summary(state, future_state)
                
            average_score = total_sim_score / simulations_per_branch
            sum_scores_for_p_combo += average_score
            
            if log_tree:
                o_str = f"[{format_action(opp_combo[0])}, {format_action(opp_combo[1])}]"
                tree_log_data.append({
                    "My Actions": p_str,
                    "Opponent Actions": o_str,
                    "Turn Summary": last_summary,
                    "Score": round(average_score, 2)
                })
            
            if average_score < worst_score_from_opp:
                worst_score_from_opp = average_score
        
        # חישוב הפוטנציאל הממוצע של המהלך שלנו
        avg_overall = sum_scores_for_p_combo / len(opp_combos)
        
        # === לוגיקת בחירה משודרגת (שובר השוויון האגרסיבי) ===
        if worst_score_from_opp > best_player_score:
            # אם מצאנו רצפה בטוחה יותר, ניקח אותה מיד
            best_player_score = worst_score_from_opp
            best_avg_score = avg_overall
            best_player_combo = p_combo
        elif worst_score_from_opp == best_player_score:
            # TIE BREAKER: אם הרצפה זהה (למשל שניהם 0.0), נבחר במהלך עם הפוטנציאל האגרסיבי הגבוה יותר!
            if avg_overall > best_avg_score:
                best_avg_score = avg_overall
                best_player_combo = p_combo
                
    # === יצירת קובץ ה-CSV בסיום החישוב ===
    if log_tree and tree_log_data:
        import csv
        try:
            with open('ai_tree_log.csv', mode='w', newline='', encoding='utf-8-sig') as file:
                writer = csv.DictWriter(file, fieldnames=["My Actions", "Opponent Actions", "Turn Summary", "Score"])
                writer.writeheader()
                writer.writerows(tree_log_data)
            print("📊 Tree log successfully exported to 'ai_tree_log.csv'")
        except PermissionError:
            print("⚠️ WARNING: Could not save 'ai_tree_log.csv' because the file is open in Excel. Close it to update the log!")
            
    return best_player_combo