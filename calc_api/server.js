const express = require('express');
// הוספנו את Field לכאן כדי שהספרייה תכיר אותו!
const { calculate, Pokemon, Move, Field } = require('@smogon/calc'); 

const app = express();
app.use(express.json());

app.post('/calculate_damage', (req, res) => {
    try {
        const { gen, attacker, defender, move_name, attacker_crit_boost, is_active_doubles } = req.body;
        const calcGen = gen || 9;

        const p1 = new Pokemon(calcGen, attacker.name, {
            level: 50, item: attacker.item, ability: attacker.ability, nature: attacker.nature, status: attacker.status === "Healthy" ? "" : attacker.status.toLowerCase()
        });

        const p2 = new Pokemon(calcGen, defender.name, {
            level: 50, item: defender.item, ability: defender.ability, nature: defender.nature
        });

        // יצירת מגרש שמתעדכן דינמית בין Doubles ל-Singles
        const field = new Field({ gameType: is_active_doubles ? 'Doubles' : 'Singles' });

        const attackMoveNormal = new Move(calcGen, move_name);
        const attackMoveCrit = new Move(calcGen, move_name, { isCrit: true });
        
        // העברת ה-field לתוך פונקציית החישוב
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

        res.json({
            normal_rolls_percent: normalRolls,
            crit_rolls_percent: critRolls,
            crit_chance: critChance,
            description: resultNormal.desc()
        });

    } catch (error) {
        console.error("Damage Calc Error:", error.message);
        res.status(500).json({ error: error.message });
    }
});

// --- נקודת קצה לשליפת נתונים גולמיים על מתקפות מסמוגון ---
app.post('/move_info', (req, res) => {
    try {
        const { gen, move_name } = req.body;
        // סמוגון שולף את כל המידע על המתקפה ממסד הנתונים שלו
        const move = new Move(gen || 9, move_name); 
        
        res.json({ 
            priority: move.priority || 0,
            target: move.target || "any"
        });
    } catch (error) {
        // אם המתקפה לא קיימת, נחזיר קדימות רגילה (0)
        res.json({ priority: 0, target: "any" }); 
    }
});

const PORT = 3000;
app.listen(PORT, () => console.log(`Calc server running on port ${PORT}`));