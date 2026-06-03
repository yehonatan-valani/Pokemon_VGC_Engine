from core.battle_state import GameState, PokemonState
from search.engine import get_best_turn

def create_priority_trap_scenario() -> GameState:

    state = GameState()
    state.debug_mode = True # <--- הוספנו את זה! המנוע יודע לא לגעת במטא
    """
    טסט "מלכודת הפריורטי מול הגנות": 
    ליריבים עכשיו יש Protect. ה-AI חייב להבין שמתקפה היא הימור מסוכן מדי,
    ושרק Protect מבטיח הישרדות וניצחון ודאי מהרעל.
    """
    state = GameState()
    
    # --- הפוקימון שלי ---
    basculegion = PokemonState(
        name="Basculegion", 
        hp_percent=1.0, # 1% חיים
        speed=98 
    )
    basculegion.known_moves = ["Protect", "Aqua Jet", "Wave Crash", "Phantom Force"]
    state.player_active[0] = basculegion
    
    # --- פוקימוני היריב ---
    charizard = PokemonState(
        name="Charizard", 
        hp_percent=1.0, 
        speed=167, 
        status="Poison" 
    )
    # הוספנו Protect לצ'ריזארד
    charizard.known_moves = ["Heat Wave", "Protect"] 
    state.opponent_active[0] = charizard
    
    sneasler = PokemonState(
        name="Sneasler", 
        hp_percent=1.0, 
        speed=189, 
        status="Poison" 
    )
    # הוספנו Protect לסניסלר
    sneasler.known_moves = ["Close Combat", "Protect"]
    state.opponent_active[1] = sneasler

    return state

def run_tester():
    print("🛠️ Injecting Priority Trap Scenario...")
    state = create_priority_trap_scenario()
    
    print("🧠 Engine is calculating optimal move...")
    try:
        best_combo = get_best_turn(state, simulations_per_branch=1, log_tree=True)
        
        # הדפסה גולמית כדי לראות בדיוק מה המנוע פלט לפני שאנחנו מעבדים את זה
        print(f"\n🕵️ RAW AI OUTPUT (Debug): {best_combo}")
        
        print("\n✅ AI RECOMMENDATION:")
        
        # בדיקה אם המנוע החזיר משהו ריק
        if not best_combo:
            print("⚠️ The engine returned an empty result or None!")
            return
            
        # אם המנוע מחזיר Action בודד (כי זה פוקימון אחד שלנו) במקום רשימה, נהפוך אותו לרשימה
        if not isinstance(best_combo, (list, tuple)):
            best_combo = [best_combo]
            
        for i, action in enumerate(best_combo):
            if hasattr(action, 'action_type'):
                # === התוספת החדשה: דילוג על סלוטים ריקים ===
                if action.action_type in ['NONE', 'PASS']:
                    continue
                    
                action_name = action.move_name if action.action_type == 'MOVE' else action.action_type
                target = getattr(action, 'target', 'N/A')
                print(f"Slot {i} Action: {action_name} (Target: {target})")
            else:
                print(f"Slot {i} Action: {action}")
                
    except Exception as e:
        print(f"\n❌ CRITICAL ERROR during AI calculation:")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    run_tester()