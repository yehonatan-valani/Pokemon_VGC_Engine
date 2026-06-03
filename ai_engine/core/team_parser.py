import re
import os

def parse_showdown_team(file_path):
    # 1. בדיקה שהקובץ קיים
    if not os.path.exists(file_path):
        print(f"❌ Parser Error: I cannot find the file! Make sure it is exactly at: {os.path.abspath(file_path)}")
        return []
        
    # 2. קריאת הקובץ
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # 3. בדיקה שהקובץ לא ריק
    if not content.strip():
        print(f"❌ Parser Error: The file '{file_path}' is completely empty! Did you forget to save it?")
        return []

    # מנרמל ירידות שורה וחותך בלוקים (חסין לרווחים נסתרים)
    content = content.replace('\r', '')
    blocks = re.split(r'\n\s*\n', content.strip())
    team = []

    for block in blocks:
        lines = block.strip().split('\n')
        if not lines or lines[0] == '': continue

        first_line = lines[0]
        if '@' in first_line:
            name = first_line.split('@')[0].strip()
            item = first_line.split('@')[1].strip()
        else:
            name = first_line.strip()
            item = ""

        ability = ""
        nature = "Hardy"
        spe_points = 0
        is_mega = False
        moves = [] # <--- הוספנו רשימת מתקפות

        for line in lines[1:]:
            line = line.strip()
            if line.startswith("Ability:"):
                ability = line.split(":")[1].strip()
            elif line.endswith("Nature"):
                nature = line.split(" ")[0].strip()
            elif "Spe " in line and "stat points:" in line:
                match = re.search(r'Spe\s+(\d+)', line)
                if match:
                    spe_points = int(match.group(1))
            elif "Mega Active" in line:
                is_mega = True
            elif line.startswith("- "): # <--- תופס את המתקפות של Showdown!
                moves.append(line.replace("- ", "").strip())

        team.append({
            "name": name,
            "item": item,
            "ability": ability,
            "nature": nature,
            "spe_points": spe_points,
            "is_mega": is_mega,
            "known_moves": moves # <--- שומרים את המתקפות למילון
        })
        
    print(f"✅ Successfully loaded {len(team)} Pokemon from your team!")
    return team