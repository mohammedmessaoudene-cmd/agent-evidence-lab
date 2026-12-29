# Quand les agents se multiplient, que devient la ressource rare ?

**Mohammed Messaoudene · Version 1.0.0 · Logiciel de recherche sous licence MIT**

Une consultation peut retenir une chambre, une vérification peut mobiliser un chercheur et une mesure peut rendre un instrument indisponible. Le logiciel examine dix-huit décisions de ce type sur des cas synthétiques.

## Utilisation

Après extraction, ouvrir [le simulateur des six vendeurs](simulator.html) dans un navigateur. Pour reproduire tous les résultats, exécuter la commande suivante depuis ce dossier avec Python 3.11 et SQLite.

```sh
python -I -B -S -X utf8 run.py
```

Le programme compare les valeurs calculées à [la sortie de référence](expected.json). L’option `--json` affiche les nouvelles mesures sans comparaison. Aucun achat, compte, modèle d’IA ou instrument n’est nécessaire.

## Comment interpréter les résultats

- [Capacité partagée](CAPACITY.md). L’expiration d’un droit peut précéder la libération d’une ressource. Une attente fixe de 60 secondes entraîne encore trois reprises prématurées dans les quinze chronologies différées construites.
- [Coordination](COORDINATION.md). Trois juges peuvent répéter une seule mesure. La provenance déclarée aide à identifier ce cas. Des noms différents ne suffisent pas à établir l’indépendance.
- [Électronique](BENCH.md). Le plan adaptatif identifie huit défauts sur huit contre quatre pour le plan fixe sous un plafond de quatre secondes par cas. À trois secondes, le plan fixe l’emporte deux à zéro. Une dérive après le contrôle de référence rend les deux plans peu fiables.

Le [registre prospectif](ROADMAP.md) permet de juger séparément les dix-huit prévisions. Un essai reproductible ne prouve pas qu’une prévision se réalisera. Les durées, gestes, variations de prix et lectures de capteurs sont imposés par les scénarios. Les essais sur site et la réplication humaine restent ouverts. Des assistants d’IA ont contribué à la conception, au code, à la rédaction et aux contrôles contradictoires.
