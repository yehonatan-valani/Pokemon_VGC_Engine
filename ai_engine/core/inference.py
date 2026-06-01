from core.battle_state import GameState, PokemonState

def process_turn_events(state: GameState, event_log: list[dict]):
    """
    מקבל את מצב הקרב ורשימת אירועים שקרו בתור האחרון (שהוזנו על ידי השחקן),
    ומעדכן את ה-State בהתאם למסקנות חדשות.
    """
    for event in event_log:
        event_type = event.get("type")
        target_name = event.get("target")
        
        # זיהוי פוקימון מטרה בצד היריב
        target_pokemon = _find_opponent_active(state, target_name)
        if not target_pokemon:
            continue
            
        # דוגמה 1: היריב איבד חיים מ-Recoil בלי מתקפת Recoil (זיהוי Life Orb)
        if event_type == "LOSE_HP_NO_ATTACK":
            if event.get("percent") == 10:
                print(f"🕵️ Inference: {target_pokemon.name} must be holding a Life Orb!")
                target_pokemon.item = "Life Orb"
                
        # דוגמה 2: היריב נרפא ב-1/16 בסוף התור (זיהוי Leftovers)
        elif event_type == "HEAL_END_TURN":
            if event.get("percent") == 6:  # 1/16 זה כ-6%
                print(f"🕵️ Inference: {target_pokemon.name} must be holding Leftovers!")
                target_pokemon.item = "Leftovers"
                
        # דוגמה 3: חפצים שנחשפו ישירות על ידי המשחק (למשל Berry נאכל)
        elif event_type == "ITEM_REVEALED":
            item = event.get("item")
            print(f"🕵️ Inference: {target_pokemon.name} revealed {item}!")
            target_pokemon.item = item

def _find_opponent_active(state: GameState, name: str) -> PokemonState | None:
    """עזר: מוצא את הפוקימון הפעיל של היריב לפי שם"""
    for p in state.opponent_active:
        if p and p.name == name:
            return p
    return None