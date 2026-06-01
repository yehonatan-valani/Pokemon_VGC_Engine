import os
from prompt_toolkit import prompt
from prompt_toolkit.completion import WordCompleter

# ייבוא מהמודולים החדשים שלנו בארכיטקטורה המסודרת
from core.battle_state import GameState, PokemonState
from core.data_manager import fetch_and_load_db, get_pokemon_meta
from core.team_parser import parse_showdown_team
from interface.excel_exporter import generate_speed_tiers_excel
import config

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def phase_team_preview(db):
    print("\n" + "="*50)
    print(" 👁️  PHASE 1: TEAM PREVIEW")
    print("="*50)
    print("Start typing the opponent's Pokemon (Use Tab/Arrows to autocomplete):")
    
    pokemon_names = list(db['data'].keys())
    poke_completer = WordCompleter(pokemon_names, ignore_case=True, match_middle=True)
    
    opponent_roster = []
    for i in range(6):
        poke_name = prompt(f"  [{i+1}/6] Pokemon name: ", completer=poke_completer).strip().title()
        
        if poke_name:
            new_poke = PokemonState(name=poke_name)
            meta = get_pokemon_meta(db, poke_name)
            
            if meta:
                new_poke.meta_data = meta
                items_str = ", ".join([f"{item['name']} ({item['prob']}%)" for item in meta['items']])
                print(f"      => Top Items: {items_str}")
            else:
                print("      => ⚠️ No meta data found for this Pokemon.")
                
            opponent_roster.append(new_poke)
            
    print("\n✅ Opponent's roster successfully registered!")
    return opponent_roster

def convert_to_pokemon_state(poke_dict) -> PokemonState:
    """ממיר את המילון של הקבוצה שלך לאובייקט State ומשערך HP ברמה 50"""
    # חישוב HP גס לפי רמה 50 ב-VGC (בסיס + 75 לערך מקסימלי, או +60 ללא השקעה)
    # כרגע נשתמש בברירת מחדל של 150 HP עד שנמשוך את הבסיס האמיתי מסמוגון
    estimated_hp = 150 
    
    return PokemonState(
        name=poke_dict['name'],
        item=poke_dict['item'],
        ability=poke_dict['ability'],
        nature=poke_dict['nature'],
        max_hp=estimated_hp,
        hp_percent=100.0,
        speed=100 # גם פה נצטרך לעדכן את פונקציית המהירות שבנינו קודם!
    )
    )

def phase_select_leads(state: GameState, my_team_parsed: list, opp_roster: list):
    clear_screen()
    print("\n" + "="*50)
    print(" ⚔️  PHASE 2: SELECT LEADS (BRING 4)")
    print("="*50)
    
    # --- בחירת הקבוצה שלך ---
    print("\n[YOUR TEAM]")
    for i, p in enumerate(my_team_parsed):
        print(f"  {i+1}. {p['name']} (@{p['item']})")
        
    print("\nEnter 4 numbers separated by spaces.")
    print("The FIRST TWO are your LEADS. The LAST TWO are your BENCH.")
    while True:
        try:
            selection = input("Your selection (e.g., 1 4 2 5): ").strip().split()
            if len(selection) == 4:
                indices = [int(x) - 1 for x in selection]
                
                # הצבה בלוח
                state.player_active[0] = convert_to_pokemon_state(my_team_parsed[indices[0]])
                state.player_active[1] = convert_to_pokemon_state(my_team_parsed[indices[1]])
                state.player_bench.append(convert_to_pokemon_state(my_team_parsed[indices[2]]))
                state.player_bench.append(convert_to_pokemon_state(my_team_parsed[indices[3]]))
                break
            else:
                print("⚠️ Please enter exactly 4 numbers.")
        except:
            print("⚠️ Invalid input. Try again.")

    # --- בחירת לידים של היריב ---
    print("\n" + "-"*50)
    print("[OPPONENT'S ROSTER]")
    for i, p in enumerate(opp_roster):
        print(f"  {i+1}. {p.name}")
        
    print("\nEnter 2 numbers separated by spaces for the opponent's LEADS.")
    while True:
        try:
            selection = input("Opponent's leads (e.g., 2 6): ").strip().split()
            if len(selection) == 2:
                indices = [int(x) - 1 for x in selection]
                
                # הצבה בלוח
                state.opponent_active[0] = opp_roster[indices[0]]
                state.opponent_active[1] = opp_roster[indices[1]]
                
                # היריב בחר 4 פוקימונים, אבל אנחנו יודעים כרגע רק על 2 (הלידים).
                # שאר ה-4 יישארו בגדר "אפשרויות ספסל" שנגלה בהמשך הקרב.
                break
            else:
                print("⚠️ Please enter exactly 2 numbers.")
        except:
            print("⚠️ Invalid input. Try again.")
            
    print("\n✅ Board is set!")
    state.print_board()

def game_loop(state: GameState):
    """כאן תתחיל הלולאה האינסופית של התורות"""
    print("\n" + "="*50)
    print(" 🔄 ENTERING GAME LOOP (TURN 1)")
    print("="*50)
    # TODO: לקרוא למנוע החיפוש, לקבל המלצה, ולבקש דיווח מהמשתמש על מה שקרה.

def main():
    clear_screen()
    print("🏆 Welcome to VGC Chess Engine 🏆\n")
    
    db = fetch_and_load_db()
    current_state = GameState()
    
    # שלב 1: Team Preview + אקסל
    opp_roster = phase_team_preview(db)
    generate_speed_tiers_excel("my_team.txt", opp_roster)
    
    # טעינת הקבוצה שלך מהקובץ
    my_team_parsed = parse_showdown_team("my_team.txt")
    
    if not my_team_parsed:
        print("\n❌ Cannot proceed without a valid my_team.txt file.")
        return
        
    # שלב 2: הצבת הכלים על הלוח
    phase_select_leads(current_state, my_team_parsed, opp_roster)
    
    # שלב 3: התחלת הקרב
    game_loop(current_state)

if __name__ == "__main__":
    main()