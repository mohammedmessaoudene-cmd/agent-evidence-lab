# Pourquoi une facture peut-elle rester en attente après correction ?

**Invoice Evidence Lab 1.0.0 · Mohammed Messaoudene**

Ouvrez [le simulateur](simulator.html) hors ligne. Les deux lots contiennent six et quatre pièces, chacune à 1 €. Acceptez les six premières et trois des quatre suivantes. La dernière est rejetée.

| Cible de la facture | Facture de 10 € | Autre dossier à 9 € |
|---|---|---|
| Ligne de commande | Une pièce facturée en trop | Rapprochement réussi |
| Échéance immédiate unique | Montant supérieur à la valeur acceptée | Rapprochement réussi |
| Échéance exigeant l’acceptation des dix pièces | Condition non satisfaite | Condition toujours non satisfaite |

Avec 10 € facturés, l’assistant peut annoncer l’échec du rapprochement dans les trois hypothèses. Pour expliquer la cause exacte, il lui faut davantage d’information. Ramener la facture à 9 € ne change pas le fait qu’une pièce a été rejetée.

**Essai inverse.** Passez à 8 € en gardant neuf pièces acceptées. Une facture par ligne peut couvrir huit pièces. L’échéance immédiate porte ici sur la totalité de la valeur acceptée, soit 9 €. Le montant de 8 € ne correspond donc pas.

## Ce que le programme vérifie

```sh
python -I -B -S -X utf8 audit.py
python -I -B -S -X utf8 audit.py 6 3 10 match
python -I -B -S -X utf8 audit.py 6 3 10 reason
```

La deuxième commande répond `failed`. La troisième répond `unknown` et produit une paire de contrats compatibles donnant des motifs différents. Avec une preuve que la facture porte sur la ligne, ajoutez `line` après `reason`. Le résultat devient `quantity_match`.

Sur les 350 résumés synthétiques, il suffit de connaître les quantités acceptées et le montant pour établir le verdict dans 176 cas. Pour établir la réussite ou le premier motif précis, un seul résumé suffit sans connaître la cible. Le programme essaie aussi les sept ensembles non vides de cibles envisageables pour chaque résumé et chaque objectif.

À coût égal, consulter directement la cible seulement quand c’est nécessaire est aussi efficace pour le verdict et plus économique pour l’explication que les questions binaires. À coût différent, le choix peut changer. Les [hypothèses et calculs](METHOD.md) décrivent des unités de lecture fictives. Ils ne mesurent ni des euros économisés, ni le travail humain.

Aucune transaction. Un rapprochement réussi ne donne pas le droit de payer. La grille ne traite ni taxes, ni tolérances, ni facturation antérieure, ni litige déjà ouvert. Le [brouillon étudié](https://github.com/KomalSrinivasan/ucp/blob/db5244801ecee17e4c80a72637a1c27dd000b7d2/docs/specification/shopping/extensions/b2b-reconciliation.md#L132-L248) est une proposition. Le logiciel n’en couvre qu’un sous-ensemble. Les sources et le rôle des assistants IA figurent dans le [guide général](README.md).
