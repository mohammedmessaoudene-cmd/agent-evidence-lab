# Rounding Relay · Guide en français

**Question.** Un premier outil transmet « 99,95 %, arrondi ». Un deuxième outil doit écrire une légende à une décimale. Peut-il annoncer 100,0 % ?

Avec les demi-unités arrondies vers le haut, 99,945 % et 99,954 % produisent le même tableau. Pourtant, en repartant des valeurs d'origine, les légendes sont respectivement 99,9 % et 100,0 %. Si la distinction importe, demander la valeur source.

## Essayer les deux lecteurs

Dans le dossier extrait avec Python 3.11 et Node.js 20, lancer sous PowerShell

```powershell
Get-Content examples.tsv | python -I -B -S -X utf8 relay.py
Get-Content examples.tsv | node relay.mjs
python -I -B -S -X utf8 check.py
```

Les deux premières commandes lisent les [treize exemples](examples.tsv). La troisième vérifie les deux programmes sur toute la grille. Elle s'arrête avec une erreur en cas d'écart. Aucun compte, paquet complémentaire ni accès au réseau requis.

Chaque ligne contient quatre champs séparés par une tabulation. Indiquer la règle, le nombre affiché à deux décimales, la mention d'arrondi et la source à trois décimales ou un tiret si elle manque. Employer un point décimal, sans symbole de pourcentage. La règle `up` départage les demi-unités vers le haut et `even` vers le chiffre pair. La mention `exact` indique que la valeur source égale le nombre affiché, `rounded` qu'elle en diffère et `unknown` qu'on l'ignore.

- `display` indique la légende calculée directement depuis la source, si elle peut être déterminée.
- `warn` signale qu'une valeur inférieure à cent est affichée comme 100,0 % par arrondi direct.
- `null` signifie que l'information manque pour cette question. L'autre réponse peut être certaine.
- `invalid` signifie que la ligne est mal formée ou contradictoire.

**Lire le résultat.** Sur les 100 001 pourcentages de la grille, avec les demi-unités vers le haut, arrondir deux fois change 5 000 légendes, dont cinq passages injustifiés à 100,0 %. Si le premier outil précise si sa valeur est exacte ou arrondie, neuf valeurs de départ restent indécidables pour l'avertissement. Ce nombre monte à seize sans cette mention. Ces décomptes ne mesurent pas le risque en situation réelle.

[Contrat des entrées](README.md) · [Méthode et limites](METHOD.md) · [Résultats attendus](expected.json) · [Licence MIT](LICENSE).
