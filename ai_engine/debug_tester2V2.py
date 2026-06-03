from core.battle_state import GameState, PokemonState
from search.engine import get_best_turn

# ייבוא הפונקציה שקוראת את קובצי ה-TXT (וודא ששם הקובץ 'team_parser' נכון אצלך)
from core.team_parser import parse_showdown_team 

def create_2v2_endgame_scenario(my_team_file="MY_TEAM.txt", opp_team_file="OPP_TEAM.txt") -> GameState:
    state = GameState()
    state.debug_mode = True # מכריח את המנוע להשתמש במתקפות מהקובץ
    
    # 1. קריאת הנתונים הגולמיים מהפארסר
    my_team_data = parse_showdown_team(my_team_file)
    opp_team_data = parse_showdown_team(opp_team_file)
    
    # 2. פונקציית עזר להמרת המילון של הפארסר לאובייקט PokemonState פעיל
    def dict_to_pokemon(p_dict):
        if not p_dict: return None
        
        poke = PokemonState(
            name=p_dict["name"],
            item=p_dict["item"],
            ability=p_dict["ability"],
            nature=p_dict["nature"],
            known_moves=p_dict.get("known_moves", [])
        )
        poke.speed = p_dict.get("spe_points", 0)
        
        # מניפולציית ה-1HP (מוות פתאומי לסוף משחק)
        poke.hp_percent = 1.0  
        poke.is_fainted = False
        poke.status = "Healthy"
        
        return poke

    # 3. שיבוץ לזירה - לוקחים אך ורק את 2 הראשונים מכל קובץ (2v2 טהור)
    state.player_active[0] = dict_to_pokemon(my_team_data[4]) if len(my_team_data) > 4 else None
    state.player_active[1] = dict_to_pokemon(my_team_data[5]) if len(my_team_data) > 5 else None
    
    state.opponent_active[0] = dict_to_pokemon(opp_team_data[0]) if len(opp_team_data) > 0 else None
    state.opponent_active[1] = dict_to_pokemon(opp_team_data[1]) if len(opp_team_data) > 1 else None
    
    # מוודאים שהספסל נשאר ריק לגמרי
    state.player_bench = []
    state.opponent_bench = []
            
    return state


def run_tester():
    print("⚔️ Initializing 2v2 Sudden Death Scenario (1 HP)...")
    
    # בניית הלוח מקבצי הטקסט
    # ודא שהקבצים MY_TEAM.txt ו-OPP_TEAM.txt נמצאים באותה תיקייה שממנה אתה מריץ את הקוד
    state = create_2v2_endgame_scenario("MY_TEAM.txt", "OPP_TEAM.txt")
    
    # הפעלת ה-AI שיחפש את המהלך המנצח
    best_turn = get_best_turn(state, simulations_per_branch=1, log_tree=True)
    
    print("\n🏆 AI Selected Best Turn:")
    print(f"Slot 0: {best_turn[0]}")
    print(f"Slot 1: {best_turn[1]}")


# נקודת ההתחלה של הקובץ (מריץ את הטסטר כשמפעילים את הקובץ בפייתון)
if __name__ == "__main__":
    run_tester()