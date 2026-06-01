import itertools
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
def get_best_turn(state: GameState, simulations_per_branch: int = 3) -> Tuple[Action, Action]:
    """
    מחשב את קומבינציית המהלכים הטובה ביותר לשני הפוקימונים שלנו.
    """
    # שלב א': שליפת כל המהלכים החוקיים לכל אחת מהמשבצות
    p_slot0_actions = get_legal_actions_for_slot(state, is_player=True, slot=0)
    p_slot1_actions = get_legal_actions_for_slot(state, is_player=True, slot=1)
    
    opp_slot0_actions = get_legal_actions_for_slot(state, is_player=False, slot=0)
    opp_slot1_actions = get_legal_actions_for_slot(state, is_player=False, slot=1)
    
    # אם לאחד הצדדים אין פוקימון במשבצת מסוימת, נדאג שתהיה לו פעולת "NONE"
    if not p_slot0_actions: p_slot0_actions = [Action("NONE", 0, True)]
    if not p_slot1_actions: p_slot1_actions = [Action("NONE", 1, True)]
    if not opp_slot0_actions: opp_slot0_actions = [Action("NONE", 0, False)]
    if not opp_slot1_actions: opp_slot1_actions = [Action("NONE", 1, False)]

    # שלב ב': יצירת כל הקומבינציות האפשריות (זוגות מהלכים)
    player_combos = list(itertools.product(p_slot0_actions, p_slot1_actions))
    opp_combos = list(itertools.product(opp_slot0_actions, opp_slot1_actions))
    
    best_player_score = float('-inf')
    best_player_combo = None
    
    print(f"🧠 AI Engine analyzing {len(player_combos)} player combos vs {len(opp_combos)} opponent combos...")
    
    # שלב ג': בחינת כל עתיד אפשרי (עץ החיפוש)
    for p_combo in player_combos:
        # אנחנו יוצאים מנקודת הנחה שהיריב יבחר את התגובה שהכי גרועה לנו
        worst_score_from_opp = float('inf') 
        
        for opp_combo in opp_combos:
            total_sim_score = 0.0
            
            # מריצים כל הסתעפות מספר פעמים כדי למצע את אקראיות ה-RNG (מונטה קרלו)
            for _ in range(simulations_per_branch):
                actions_to_simulate = [p_combo[0], p_combo[1], opp_combo[0], opp_combo[1]]
                future_state = simulate_turn(state, actions_to_simulate)
                
                # מעריכים כמה טוב הלוח יצא בסוף התור
                total_sim_score += evaluate_state(future_state)
                
            average_score = total_sim_score / simulations_per_branch
            
            # אם מצאנו תגובה של היריב שמורידה לנו את הציון, אנחנו מעדכנים את התרחיש הגרוע ביותר
            if average_score < worst_score_from_opp:
                worst_score_from_opp = average_score
        
        # אנחנו בוחרים את המהלך שלנו שנותן לנו את התוצאה הכי טובה מול ההגנה הכי טובה של היריב
        if worst_score_from_opp > best_player_score:
            best_player_score = worst_score_from_opp
            best_player_combo = p_combo
            
    return best_player_combo