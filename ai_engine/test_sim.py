from core.battle_state import GameState, PokemonState
from search.engine import get_best_turn

def run_engine_test():
    state = GameState()
    
    # השחקן: סאבלאי עם 1% חיים, בריא לחלוטין
    state.player_active[0] = PokemonState(
        name="Sableye", item="Mental Herb", ability="Prankster", 
        nature="Bold", max_hp=150, hp_percent=1.0, speed=70
    )
    # משבצת ב' ריקה
    
    # היריב: צ'ריזארד מורעל עם 1% חיים
    state.opponent_active[0] = PokemonState(
        name="Charizard", item="Life Orb", ability="Blaze", 
        nature="Timid", max_hp=150, hp_percent=1.0, speed=167, status="Poison"
    )
    
    # היריב: סניסלר מורעל עם 1% חיים
    state.opponent_active[1] = PokemonState(
        name="Sneasler", item="Focus Sash", ability="Unburden", 
        nature="Jolly", max_hp=150, hp_percent=1.0, speed=189, status="Poison"
    )

    print("🔮 Asking AI for the best move (2v1 Poison Checkmate)...")
    # מספיק פה סימולציה 1 לכל ענף כי אין שום מתקפה שדורשת גלגול נזק מורכב
    best_combo = get_best_turn(state, simulations_per_branch=1) 
    
    print("\n✅ AI RECOMMENDATION:")
    print(f"Slot 0 Action: {best_combo[0].move_name if best_combo[0].action_type == 'MOVE' else best_combo[0].action_type}")
    print(f"Target: {best_combo[0].target}")

if __name__ == "__main__":
    run_engine_test()