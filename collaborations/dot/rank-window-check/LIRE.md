# Rank Window Check · Guide en français

Deux moteurs renvoient B, A et C, A. La fusion place A en tête. Si les listes complètes sont B, A, C et C, A, B, les gagnants sont B et C. Le contrôle détermine quand le premier résultat peut être annoncé avec tous ses ex æquo.

## Essai sur votre machine

Dans le dossier extrait, avec CPython 3.11, ses sujets d'aide et SQLite FTS5, exécuter sous PowerShell

```powershell
Get-Content examples.jsonl | python -I -B -S -X utf8 window.py
python -I -B -S -X utf8 lab.py
```

La première commande traite [six exemples](examples.jsonl). Comparer aux [réponses attendues](expected.jsonl). La seconde construit deux index de recherche sur l'aide Python locale et vérifie les résultats. Le corpus peut changer avec la version installée.

Fournir deux listes depuis leur début avec des identifiants uniques, dans un ordre stable. Envoyer le préfixe entier à chaque appel. Une valeur vraie de `end` confirme que la liste est terminée. Les deux valeurs `snapshot` doivent identifier le même état réel et stable des données. Le logiciel ne vérifie pas cette garantie du fournisseur.

| Réponse | Décision |
| --- | --- |
| `complete` | Tous les gagnants figurent dans `top`. Une liste vide indique une recherche sans résultat. |
| `more` | Poursuivre la lecture dans le même état des données. |
| `restart` | Recommencer à partir d'une version commune. |
| `invalid` | Corriger l'entrée. |

Pour chaque rang r, on additionne les contributions 1/(60 + r). Les bornes du prochain rang permettent parfois d'écarter les concurrents encore invisibles.

Sur 40 requêtes choisies, lire deux résultats par index changeait le groupe de tête dans quatre cas. Le contrôle a retrouvé les 40 groupes complets avec 92 pages au lieu de 1 225 à taille égale. Un accès intégral sans pagination aurait demandé 80 lectures, en transmettant davantage de lignes. Aucun gain de temps n'est établi.

Avec deux connexions SQLite, un changement de version a produit deux premiers ex æquo qui n'avaient jamais coexisté. Garder une seule transaction de lecture a évité ce mélange.

[Méthode et limites](METHOD.md) · [Contrat des entrées](README.md) · [Résultats](observed.json) · [Licence MIT](LICENSE).
