# Shemalogicelec
Shema logique et tableau de vérité grace a l’équation 

# Shemalogicelec Version 1

# Windows
1. Installe Python 3.11+ depuis https://www.python.org/downloads/ (coche Add Python to PATH).
2. Décompresse ce ZIP.
3. Double-clique sur `lancer_windows.bat`.
4. Au premier lancement, les dépendances s'installent. Ouvre http://localhost:8501.

# macOS / Linux
Dans le terminal, depuis le dossier :
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```
Puis ouvre http://localhost:8501.

# Syntaxe acceptée
NON : `!A`, `~A`, `¬A`, `A'`
ET : `A . B`, `A*B`, `A AND B`
OU : `A+B`, `A OR B`
XOR : `A^B`, `A XOR B`
Parenthèses : `(A+B) . C`

Exemple : `A' . B + A . C`. Écris les ET explicitement : la juxtaposition `A'B` n'est pas encore prise en charge.

# Limites et sécurité
- Jusqu'à 8 variables.
- Pas encore de simplification de Karnaugh.
- Un seul CI par type de porte est attribué dans cette version ; si trop de portes sont nécessaires, l'application affiche une erreur.
- Brochage DIP-14 classique des 74HC04/08/32/86 : vérifier impérativement la fiche technique du fabricant.
- Chaque CI : broche 14 au +5 V, broche 7 au GND. Ajouter un condensateur de découplage 100 nF. Les entrées CMOS inutilisées doivent être fixées à 0 ou 1.
- Outil pédagogique, pas un outil certifié pour montage réel.
