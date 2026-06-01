import requests

def test_smogon_calc():
    url = "http://localhost:3000/calc"
    
    # הגדרת ה-Game State המינימלי לבדיקה
    payload = {
        "gen": 9,
        "attacker": {
            "name": "Kingambit",
            "evs": {"atk": 252},
            "nature": "Adamant"
        },
        "defender": {
            "name": "Flutter Mane",
            "evs": {"hp": 4, "def": 0}
        },
        "move": {
            "name": "Kowtow Cleave"
        }
    }
    
    try:
        print("📡 Sending request to local Smogon Calc API...")
        response = requests.post(url, json=payload)
        response.raise_for_status()
        data = response.json()
        
        print("\n✅ Calculation Successful!\n")
        print(f"📖 Description: {data['description']}")
        print(f"🎲 Damage Rolls (Absolute HP): {data['damage_range']}")
        
    except requests.exceptions.ConnectionError:
        print("❌ Error: Could not connect to the API. Is the Node.js server running on port 3000?")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    test_smogon_calc()