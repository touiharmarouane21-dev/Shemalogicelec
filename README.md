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
	.)	le schéma des portes logiques (AND, OR, NOT, XOR)
	.)	la table de vérité complète
	.)	la liste des composants (circuits 74HC04, 74HC08, 74HC32, 74HC86) avec la quantité exacte
	.)	le câblage broche par broche, puce par puce
	.)	un export JSON du résultat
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
- Jusqu'à 8 variables.
- Pas encore de simplification de Karnaugh.
- Un seul CI par type de porte est attribué dans cette version ; si trop de portes sont nécessaires, l'application affiche une erreur.
- Brochage DIP-14 classique des 74HC04/08/32/86 : vérifier impérativement la fiche technique du fabricant.
- Chaque CI : broche 14 au +5 V, broche 7 au GND. Ajouter un condensateur de découplage 100 nF. Les entrées CMOS inutilisées doivent être fixées à 0 ou 1.
- Outil pédagogique, pas un outil certifié pour montage réel.
