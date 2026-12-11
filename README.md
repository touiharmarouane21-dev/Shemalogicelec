# Nouveautés Shemalogicelec V2
- Simplification automatique de l'expression (SymPy).
- Carte de Karnaugh pour 2 à 4 variables (ordre Gray).
- Portes NAND et NOR, en plus de AND, OR, NOT et XOR.
- Attribution des broches sur plusieurs circuits intégrés si nécessaire.
- Simulateur interactif avec interrupteurs et sortie logique.
- Export JSON du projet et CSV de la table de vérité.

## Shemalogicelec Version 1
shemalogicelec est un outil pour passer d'une équation logique à un vrai montage électronique.
Tu écris une expression comme A.B + A'.C et elle te donne :
1.	le schéma des portes logiques (AND, OR, NOT, XOR)
2.	la table de vérité complète
3.	la liste des composants (circuits 74HC04, 74HC08, 74HC32, 74HC86) avec la quantité exacte
4.	le câblage broche par broche, puce par puce
5.	un export JSON du résultat
L'appli partage les portes identiques pour économiser des composants, et ajoute automatiquement des circuits intégrés quand un seul ne suffit pas.
Utile pour les étudiants en électronique numérique, les TP et les petits montages sur breadboard.

## Windows
1. Installe Python 3.11+ depuis https://www.python.org/downloads/ (coche Add Python to PATH).
2. Décompresse ce ZIP.
3. Double-clique sur `lancer_windows.bat`.
4. Au premier lancement, les dépendances s'installent. Ouvre http://localhost:8501.

## macOS / Linux
Dans le terminal, depuis le dossier :
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```
Puis ouvre http://localhost:8501.

## Syntaxe acceptée
NON : `!A`, `~A`, `¬A`, `A'`
ET : `A . B`, `A*B`, `A AND B`
OU : `A+B`, `A OR B`
XOR : `A^B`, `A XOR B`
Parenthèses : `(A+B) . C`

Exemple : `A' . B + A . C`. Écris les ET explicitement : la juxtaposition `A'B` n'est pas encore prise en charge.

## Limites et sécurité
- Jusqu'à 8 variables pour la table de vérité ; Karnaugh affiché de 2 à 4 variables.
- La carte de Karnaugh affiche les valeurs en ordre Gray ; les regroupements ne sont pas dessinés automatiquement.
- Les portes XNOR sont acceptées dans les équations mais sont converties lors de la simplification en portes de base (AND/OR/NOT/XOR).
- Brochage indicatif pour les familles 74HC04/00/08/02/32/86 en DIP-14. Vérifier la fiche technique exacte du fabricant et la variante achetée.
- Pour tous les CI DIP-14 concernés : alimentation typique VCC broche 14 et GND broche 7, à confirmer sur la documentation constructeur. Ajouter un condensateur de découplage 100 nF par CI.
- Fixer les entrées CMOS inutilisées à un niveau logique défini. Pour une LED, ajouter une résistance série.
- Outil pédagogique, non certifié pour concevoir ou valider un montage réel.
