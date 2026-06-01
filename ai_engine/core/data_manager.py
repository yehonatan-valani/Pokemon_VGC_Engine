import json
import os
import urllib.request
import config

DB_FILE = "meta_database.json"

def fetch_and_load_db():
    if not os.path.exists(DB_FILE):
        print("⏳ Downloading Meta Database (Chaos JSON)... This might take a moment.")
        # שימוש בכתובת מתוך קובץ ההגדרות שלנו!
        req = urllib.request.Request(config.FORMAT_CONFIG["db_url"], headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req) as response:
            data = json.loads(response.read().decode())
            with open(DB_FILE, 'w', encoding='utf-8') as f:
                json.dump(data, f)
        print("✅ Database downloaded!")
    
    with open(DB_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)

def get_top_3_options(data_dict):
    total = sum(data_dict.values())
    if total == 0: return []
    sorted_items = sorted(data_dict.items(), key=lambda x: x[1], reverse=True)[:3]
    return [{"name": k, "prob": round((v / total) * 100, 1)} for k, v in sorted_items]

def get_pokemon_meta(db, pokemon_name):
    base_name = pokemon_name.title()
    
    forms_usage = {}
    total_usage = 0
    for name, poke_data in db.get('data', {}).items():
        if name == base_name or name.startswith(base_name + "-"):
            usage = sum(poke_data.get('Abilities', {}).values())
            forms_usage[name] = usage
            total_usage += usage
            
    if total_usage == 0:
        return None
        
    aggregated_items = {}
    for name, usage in forms_usage.items():
        weight = usage / total_usage
        
        # ---> Feature Flag Check: האם מגה התפתחויות פעילות בפורמט? <---
        if config.FORMAT_CONFIG["mechanics"]["mega_evolution"] and "-Mega" in name:
            stone_name = base_name + "ite"
            if name.endswith("-Y"): stone_name += " Y"
            elif name.endswith("-X"): stone_name += " X"
            aggregated_items[stone_name] = aggregated_items.get(stone_name, 0) + (weight * 100)
            
        # ---> Feature Flag Check: האם טרה פעיל? <---
        elif config.FORMAT_CONFIG["mechanics"]["terastallization"]:
            # (בעתיד: אגרגציה של טרה במקום מגה תכנס לפה)
            base_items = db['data'][name].get('Items', {})
            base_item_total = sum(base_items.values())
            if base_item_total > 0:
                for item, count in base_items.items():
                    item_prob = (count / base_item_total) * weight * 100
                    aggregated_items[item] = aggregated_items.get(item, 0) + item_prob
                    
        else:
            base_items = db['data'][name].get('Items', {})
            base_item_total = sum(base_items.values())
            if base_item_total > 0:
                for item, count in base_items.items():
                    item_prob = (count / base_item_total) * weight * 100
                    aggregated_items[item] = aggregated_items.get(item, 0) + item_prob

    sorted_items = sorted(aggregated_items.items(), key=lambda x: x[1], reverse=True)[:3]
    final_items = [{"name": k, "prob": round(v, 1)} for k, v in sorted_items]
    
    best_form = max(forms_usage, key=forms_usage.get)
    poke_data = db['data'][best_form]
    
    meta = {
        "items": final_items,
        "abilities": get_top_3_options(poke_data.get('Abilities', {})),
        "spreads": get_top_3_options(poke_data.get('Spreads', {})),
        "moves": get_top_3_options(poke_data.get('Moves', {}))[:6]
    }
    
    return meta