# Read Overlap Lab · Deux réponses exactes peuvent former une paire impossible

Un agent lit 0 dans le service A. Son collègue lit 1 dans le service B. Le premier relit 0. La paire (0, 1) a-t-elle vraiment existé ?

Dans le scénario suivant, les états successifs de (A, B) sont (0, 0), (1, 0), (1, 1), (1, 0), (0, 0). Les trois lectures ont lieu au début, au milieu et à la fin. Chaque réponse est exacte. Pourtant la paire (0, 1) n'apparaît jamais.

## Ce qu'il faut vérifier

Préférer une lecture commune quand le système la propose. Sinon, lire A, puis B, puis A. Les appels doivent se succéder sans chevauchement. Les deux lectures de A doivent attester la même valeur, la même génération et la même révision. Chaque modification doit faire avancer la révision sans possibilité de retour. Un redémarrage qui réutilise un numéro doit changer de génération. Chacune des trois lectures doit refléter un état réel pendant son appel.

Si ces conditions tiennent, les valeurs ont coexisté à l'instant de la lecture de B. Elles peuvent déjà avoir changé à la livraison. Le contrôle dépend des garanties annoncées par les services. Un simple numéro de version, une étiquette de contenu ou l'heure locale d'un autre ordinateur ne les établit pas.

## Exécution hors ligne

Extraire l'archive. Depuis le répertoire extrait, avec CPython 3.11 et SQLite, exécuter sous PowerShell

```powershell
Get-Content examples.jsonl | python -I -B -S -X utf8 overlap.py
python -I -B -S -X utf8 check.py
```

Le premier programme lit [sept exemples](examples.jsonl). Voir les [réponses attendues](answers.jsonl). Le second démarre les services dans des répertoires temporaires et vérifie les deux expériences. Il imprime un rapport ou signale un écart. Les lecteurs sont des programmes déterministes. Aucune connexion ou installation supplémentaire n'est requise si Python avec SQLite est disponible.

- `coexisted` indique que les deux valeurs ont coexisté à la lecture du milieu, sous les garanties déclarées.
- `unknown` indique que les preuves manquent ou se contredisent.
- `invalid` indique une entrée mal formée.

Consulter le [contrat d'entrée et la méthode](METHOD.md) pour renseigner les identifiants, les bornes d'appel et les garanties. Ne jamais utiliser le résultat pour autoriser directement une opération ultérieure.

## Résultat et limite

Dans les 769 scénarios construits, le contrôle par révision confirme 303 paires sans erreur à la lecture du milieu. Au moment de transmettre la réponse, 206 de ces paires ont déjà changé. En autorisant une quatrième lecture de B après une tentative indécise, on peut parfois garantir une autre paire à l'instant de la deuxième lecture de A. Parmi les 204 réponses récupérées, 132 diffèrent des valeurs du départ. Un agent tenu de confirmer la paire initiale doit conserver l'inconnue dans ces cas.

Deux témoins séparés cachent volontairement une ancienne réponse et une réutilisation de numéro après redémarrage. Le contrôleur se trompe dans ces deux cas. L'expérience montre pourquoi un service doit garantir lui-même ses déclarations. Les effectifs ne mesurent aucune fréquence d'incident en entreprise.

[Résultats initiaux](expected.json) · [Quatrième lecture](retry-results.json) · [Licence MIT](LICENSE).
