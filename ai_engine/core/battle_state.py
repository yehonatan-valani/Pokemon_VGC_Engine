from dataclasses import dataclass, field
from typing import Dict, List, Optional
import copy

@dataclass
class PokemonState:
    name: str
    level: int = 50
    hp_percent: float = 100.0  # היריב תמיד מוצג באחוזים
    actual_hp: int = 0         # הפוקימונים שלנו במספרים מוחלטים
    speed: int = 100  # מהירות בפועל (כולל חפצים כמו Scarf)
    max_hp: int = 0
    item: str = ""
    ability: str = ""
    nature: str = ""
    evs: Dict[str, int] = field(default_factory=lambda: {"hp": 0, "atk": 0, "def": 0, "spa": 0, "spd": 0, "spe": 0})
    boosts: Dict[str, int] = field(default_factory=lambda: {"atk": 0, "def": 0, "spa": 0, "spd": 0, "spe": 0, "evasion": 0, "accuracy": 0})
    status: str = "Healthy"    # Poison, Burn, Paralysis, etc.
    is_fainted: bool = False
    meta_data: dict = field(default_factory=dict) # שומר את 3 החפצים/יכולות/פיזורים האפשריים
    # --- שדות אגנוסטיים לפורמטים השונים ---
    is_mega: bool = False
    tera_type: str = ""
    is_terastallized: bool = False
    is_dynamaxed: bool = False
    is_protected: bool = False
    consecutive_protects: int = 0
    known_moves: List[str] = field(default_factory=list)

    def clone(self):
        return copy.deepcopy(self)

@dataclass
class GameState:
    debug_mode: bool = False
    # פוקימונים פעילים על המגרש (Left, Right)
    player_active: List[Optional[PokemonState]] = field(default_factory=lambda: [None, None])
    opponent_active: List[Optional[PokemonState]] = field(default_factory=lambda: [None, None])
    
    # פוקימונים בספסל (עד 2 ב-VGC)
    player_bench: List[PokemonState] = field(default_factory=list)
    opponent_bench: List[PokemonState] = field(default_factory=list)
    
    # תנאי שדה
    weather: str = "None"
    terrain: str = "None"
    tailwind_player: int = 0   # מס' תורות שנותרו
    tailwind_opponent: int = 0 # מס' תורות שנותרו
    trick_room: int = 0  # מס' תורות שנותרו (משותף לשני השחקנים)

    def clone(self):
        """
        פונקציה קריטית: יוצרת עותק מנותק לחלוטין של הקרב.
        העותק הזה ישמש את מנוע הסימולציה כדי לבדוק "מה יקרה אם..."
        """
        return copy.deepcopy(self)

    def print_board(self):
        print("\n" + "="*30)
        print(f"🌦️ Weather: {self.weather} | 🌐 Terrain: {self.terrain}")
        print("-"*30)
        
        # הדפסת צד היריב
        opp_left = f"{self.opponent_active[0].name} ({self.opponent_active[0].hp_percent}%)" if self.opponent_active[0] else "Empty"
        opp_right = f"{self.opponent_active[1].name} ({self.opponent_active[1].hp_percent}%)" if self.opponent_active[1] else "Empty"
        print(f"🔴 OPPONENT: [ {opp_left} ] | [ {opp_right} ]")
        
        # הדפסת צד השחקן
        p_left = f"{self.player_active[0].name} ({self.player_active[0].actual_hp}/{self.player_active[0].max_hp})" if self.player_active[0] else "Empty"
        p_right = f"{self.player_active[1].name} ({self.player_active[1].actual_hp}/{self.player_active[1].max_hp})" if self.player_active[1] else "Empty"
        print(f"🔵 PLAYER:   [ {p_left} ] | [ {p_right} ]")
        print("="*30 + "\n")

# טסט קטן לבדיקה שהכל מוגדר נכון
if __name__ == "__main__":
    state = GameState()
    
    # הוספת פוקימונים ללוח כדוגמה
    state.player_active[0] = PokemonState(name="Charizard", actual_hp=153, max_hp=153)
    state.opponent_active[1] = PokemonState(name="Flutter Mane", hp_percent=100.0)
    
    state.print_board()
    
    # יצירת סימולציה דמיונית
    simulated_future = state.clone()
    simulated_future.weather = "Sun"
    simulated_future.opponent_active[1].hp_percent = 0.0 # דמיינו שהרגנו אותו
    
    print("🔮 Future State (Simulation):")
    simulated_future.print_board()
    
    print("🌍 Current Real State (Remains unchanged):")
    state.print_board()