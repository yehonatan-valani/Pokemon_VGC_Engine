import requests
import openpyxl
from openpyxl.styles import PatternFill, Font, Alignment
import math
import os
from core.team_parser import parse_showdown_team

def get_my_base_speed(name, is_mega):
    query_name = f"{name}-Mega" if is_mega else name
    url = "http://localhost:3000/speed_tiers"
    try:
        res = requests.post(url, json={"gen": 9, "pokemon_name": query_name})
        if res.status_code == 200:
            return res.json()['base_speed']
        if is_mega:
            res = requests.post(url, json={"gen": 9, "pokemon_name": name})
            if res.status_code == 200:
                return res.json()['base_speed']
    except:
        pass
    return 100

def calc_actual_speed(base_speed, spe_points, nature):
    raw = base_speed + 20 + spe_points
    if nature in ['Jolly', 'Timid', 'Naive', 'Hasty']:
        return math.floor(raw * 1.1)
    elif nature in ['Brave', 'Relaxed', 'Quiet', 'Sassy']:
        return math.floor(raw * 0.9)
    return raw

def fetch_opponent_speeds(opponent_roster):
    url = "http://localhost:3000/speed_tiers"
    results = []
    for opp in opponent_roster:
        try:
            res = requests.post(url, json={"gen": 9, "pokemon_name": opp.name})
            if res.status_code == 200:
                data = res.json()
                data['name'] = opp.name
                results.append(data)
        except Exception as e:
            print(f"⚠️ Connection error for {opp.name}: {e}")
    return results

def generate_speed_tiers_excel(team_txt_file, opponent_roster):
    output_filename = os.path.join("..", "MATCH SPEED TIERS.xlsx")
    
    print("\n📊 Generating Match Speed Tiers Excel...")
    
    my_team_parsed = parse_showdown_team(team_txt_file)
    if not my_team_parsed:
        print(f"❌ Error: Could not read or parse '{team_txt_file}'. Excel generation aborted.")
        return

    opp_speeds = fetch_opponent_speeds(opponent_roster)
    if not opp_speeds:
        print("❌ No opponent speed data fetched. Excel generation aborted.")
        return

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Speed Tiers"

    headers = ["My Pokemon", "Speed", "Eff Speed", "", "Opp Pokemon", "Base Speed", 
               "Max", "Neo", "0 EV", "Neg", "Scarf + Max", "Scarf + Neu"]
    
    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_num, value=header)
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal="center")

    # הגדרת שלושת הצבעים שלנו
    green_fill = PatternFill(start_color="92D050", end_color="92D050", fill_type="solid")
    yellow_fill = PatternFill(start_color="FFFF00", end_color="FFFF00", fill_type="solid")
    red_fill = PatternFill(start_color="FF0000", end_color="FF0000", fill_type="solid")

    current_row = 2

    for my_poke in my_team_parsed:
        my_name = my_poke["name"]
        base_spd = get_my_base_speed(my_name, my_poke["is_mega"])
        my_actual_speed = calc_actual_speed(base_spd, my_poke["spe_points"], my_poke["nature"])
        
        my_eff = my_actual_speed
        if "Choice Scarf" in my_poke["item"]:
            my_eff = math.floor(my_eff * 1.5)

        for opp_stat in opp_speeds:
            ws.cell(row=current_row, column=1, value=my_name)
            ws.cell(row=current_row, column=2, value=my_actual_speed)
            ws.cell(row=current_row, column=3, value=my_eff)
            
            ws.cell(row=current_row, column=5, value=opp_stat['name'])
            ws.cell(row=current_row, column=6, value=opp_stat['base_speed'])
            
            cols_to_compare = [
                (7, opp_stat['max']),
                (8, opp_stat['neu']),
                (9, opp_stat['zero_ev']),
                (10, opp_stat['neg']),
                (11, opp_stat['scarf_max']),
                (12, opp_stat['scarf_neu'])
            ]

            for col_idx, opp_val in cols_to_compare:
                cell = ws.cell(row=current_row, column=col_idx, value=opp_val)
                cell.alignment = Alignment(horizontal="center")
                
                # הלוגיקה המעודכנת: ירוק (מהיר יותר), צהוב (שיוויון), אדום (איטי יותר)
                if my_eff > opp_val:
                    cell.fill = green_fill
                elif my_eff == opp_val:
                    cell.fill = yellow_fill
                else:
                    cell.fill = red_fill
                    
            current_row += 1
            
        current_row += 1 

    for col in ['A', 'E', 'K', 'L']:
        ws.column_dimensions[col].width = 16

    wb.save(output_filename)
    print(f"✅ Excel file 'MATCH SPEED TIERS.xlsx' created successfully in the main folder!")