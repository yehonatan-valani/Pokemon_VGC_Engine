const express = require('express');
const { calculate, Pokemon, Move, Field } = require('@smogon/calc'); 

const app = express();
app.use(express.json());

app.post('/calculate_damage', (req, res) => {
    try {
        const { gen, attacker, defender, move_name, attacker_crit_boost, is_active_doubles } = req.body;
        const calcGen = gen || 9;

        // עכשיו הפייתון שולח מחרוזות ריקות ("") במקום "Unknown", אז אפשר להעביר ישירות
        const p1 = new Pokemon(calcGen, attacker.name, {
            level: 50, 
            item: attacker.item, 
            ability: attacker.ability, 
            nature: attacker.nature, 
            status: attacker.status === "Healthy" ? "" : attacker.status.toLowerCase()
        });

        const p2 = new Pokemon(calcGen, defender.name, {
            level: 50, 
            item: defender.item, 
            ability: defender.ability, 
            nature: defender.nature
        });

        const field = new Field({ gameType: is_active_doubles ? 'Doubles' : 'Singles' });

        const attackMoveNormal = new Move(calcGen, move_name);
        const attackMoveCrit = new Move(calcGen, move_name, { isCrit: true });
        
        const resultNormal = calculate(calcGen, p1, p2, attackMoveNormal, field);
        const resultCrit = calculate(calcGen, p1, p2, attackMoveCrit, field);

        const maxHp = p2.stats.hp;
        const getPercentArray = (res) => {
            if (typeof res.damage === 'number') return [(res.damage / maxHp) * 100];
            return res.damage.map(d => (d / maxHp) * 100);
        };

        const normalRolls = getPercentArray(resultNormal);
        const critRolls = getPercentArray(resultCrit);

        let critChance = 0;
        if (attackMoveNormal.willCrit) {
            critChance = 1.0; 
        } else {
            const baseRatio = attackMoveNormal.critRatio || 0;
            const finalStage = baseRatio + (attacker_crit_boost || 0);

            if (finalStage <= 0) critChance = 1 / 24;
            else if (finalStage === 1) critChance = 1 / 8;
            else if (finalStage === 2) critChance = 1 / 2;
            else critChance = 1.0;
        }

        // הפתרון ההכרחי לבאג של סמוגון: מונע קריסה ביצירת מחרוזת הטקסט כשאין נזק
        let desc = "";
        try {
            desc = resultNormal.desc();
        } catch (descError) {
            desc = "0 damage (Immunity or failed)";
        }

        res.json({
            normal_rolls_percent: normalRolls,
            crit_rolls_percent: critRolls,
            crit_chance: critChance,
            description: desc
        });

    } catch (error) {
        console.error("Damage Calc Error:", error.message);
        res.status(500).json({ error: error.message });
    }
});

app.post('/move_info', (req, res) => {
    try {
        const { gen, move_name } = req.body;
        const move = new Move(gen || 9, move_name); 
        
        res.json({ 
            priority: move.priority || 0,
            target: move.target || "any"
        });
    } catch (error) {
        res.json({ priority: 0, target: "any" }); 
    }
});

const PORT = 3000;
app.listen(PORT, () => console.log(`Calc server running on port ${PORT}`));