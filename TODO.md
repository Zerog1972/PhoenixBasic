# TODO — PhoenixBasic

> ⚠️ **Ce fichier ne fait plus foi de l'état d'avancement.**
> L'unique source de vérité est [`PLAN.md`](PLAN.md) (inventaire vérifié à l'exécution,
> priorités B/C, défauts connus). `README.md` reste la vitrine : démarrage, tests,
> limitations utilisateur.
>
> Historiquement, ce fichier dupliquait PLAN.md et a dérivé (il annonçait 267 tests,
> « appels de procédure sans parenthèses non supportés » et « BLOAD/BSAVE à faire » —
> les trois sont faux depuis longtemps). Il n'est plus entretenu que comme liste
> d'amorces.

## Prochaines actions (résumé — détail et preuves dans PLAN.md)

> **Sûreté mémoire : faite le 2026-10-19** (D7 AV systématique des polygones,
> D8 aucun contrôle des bornes de tableaux, D9 tri non déterministe) — tenue par
> `tests/test_bounds.bas` et `tests/test_poly.bas`. Ne pas refaire.

1. **Exécuter une fois `make test-san`** sur une machine qui a `libasan`/`libubsan`
   (ce n'est pas le cas du poste de développement actuel) : la cible et le job CI
   `windows-asan` existent, mais **aucune sortie n'a encore été observée**. À rendre
   bloquant dès la première sortie propre.
2. **Écarts de sémantique, dans l'ordre : D5 → D4 → D12 → D15 →
   D8' (reste).**
   **Fait le 2026-10-23** (sondes basculées de `VAUX-FAUX` à `OK` avec le code) :
   **D10** (`CEIL`/`CINT`), **D13** (`KEY n,s$` charge le tampon au lieu de
   s'afficher), **D14** (stubs `SHEL_*` qui dépilent `argc`), **D16** (`ESC Y`
   confinée à MiNT), **D17** (l'accès à indices et `MAT` ne désignaient pas la même
   case d'un tableau 2D — vue transposée ; convention unique `mat_offset`), **D18**
   (`PRINT #` : une ligne par instruction, `;` colle, `,` zone de 16), et trois
   causes de **D8'** : aliasing de la cible (`MAT a = a()-b()` lisait des zeros),
   base écrasée à 0 sous `OPTION BASE 1`, `MAT READ`/`MAT BASE` non câblés — plus
   l'erreur 34 d'un `READ` trop long, rendue en `0` silencieux, et **D11** (`EVERY`
   déclenche son `GOSUB`, `AFTER` une seule fois) : trois maillons manquaient — le
   callback jamais enregistré, l'étiquette écrasée à 0, et surtout rien pour qu'un
   callback C reprenne le fil du bytecode (le handler est donc joué par la boucle
   d'exécution, `PAUSE` et `DELAY` laissent passer les timers).
   et, en vérifiant **D1**, deux vrais défauts débusqués sous un faux : **D19**
   (`EOF(#n)` doit porter sur la **position** du pointeur, pas sur le résultat de la
   dernière lecture — `feof()` seul faisait faire une itération de trop à un
   `WHILE NOT EOF(#n)`) et **D20** (`LOC(#n)` rend des **octets** depuis le début du
   fichier, pas `pos/128 + 1`). **D1 lui-même est retiré** : le manuel GFA 3.5 ne
   connait que `BGET #i,adr,cnt` (déjà implémentée) et l'aller-retour est exact ; sa
   reproduction annoncée utilisait une forme d'`OPEN` que l'interpréteur ne connait
   pas, donc n'avait jamais pu échouer.
   Restent, dans l'ordre : D2 `FIELD` multi-champs, D3 round-trip random I/O vide,
   D5 `RESUME` nu (boucle),
   D4 `MAT XCPY`/`MAT NEG`, D12 (handler d'instruction `WAVE` — `BEEP` sans argument
   est conforme au cahier §8.18, ce n'est pas un défaut), D15 (`PRINT USING "^^"`, ou
   le retirer du README), et le solde de **D8'** : produit scalaire × matrice
   (`MAT a = 3 * a()`) et refus net des formes hors cahier (`MAT a = ABS(a())` met la
   matrice à zéro sans erreur). Les 14 formes du cahier 11.2 sont justes depuis ce
   jour — vérifier l'écriture avant d'ouvrir un nouveau défaut `MAT`.
   Quatrième passe : **D2 et D3 corrigés**, les enregistrements directs marchent
   (`FIELD` multi-champs, `LSET`/`RSET` justifiés, `PUT#`/`GET#` sur le disque,
   `RECORD #n,r`, numérotation 1-based). Cinq causes emboîtées, dont `OPEN "R"`
   appuyé sur `r+b` — qui ne sait pas créer — pendant que le runtime jetait le code
   d'erreur : `EXIST(f$)` valait `0` pendant ET après le programme. Et **une sixième
   que j'avais écrite fausse** (un « dépassement de tas » sur le buffer FIELD) :
   vérifiée en réinjectant la formule, aucun test ne rougeait — donc rien à réparer.
   Le manuel ne décrit qu'une forme non couverte : `FIELD #n, num AT(pointeur)`. Même règle hors
   `MAT` : vérifier la **source de référence** avant d'ouvrir un défaut (manuel
   GFA-BASIC 3.5, référence citée dans `AGENTS.md`).
3. **Priorité B — 5 items** : `BITBLT`, `VSETCOLOR`, `ARECT`, `BOUNDARY`, `DRAW(q)`.
4. **Décision produit AES** (fenêtres GEM ou console + framebuffer ANSI ?) — bloque C1/C2/C3.

Les défauts **ouverts** (D4…D6, D7′, D8′ réduit, D12, D15 — **D1 retiré : double
fausse alerte**) et les défauts **corrigés** (D7…D9 le 2026-10-19 ; D10, D11, D13,
D14, D16, D17, D18, D19, D20, puis D2 et D3 le 2026-10-23, les quatre premiers
ouverts la veille par l'audit « README vs binaire ») sont
détaillés, avec leur preuve d'exécution et leur cause, dans
[`PLAN.md`](PLAN.md#défauts-connus). Les sondes qui les tiennent
sont au nombre de **125** (`make probe`, bloquante en CI) — dont deux en mode
`POLLUTION` (seules à voir ce qu'une simple sous-chaîne attendue ne voit pas) et
plusieurs avec **stdin injecté** (`INPUT`, `LINE INPUT`, `INPUT #`, `LINE INPUT #`,
et `MAT INPUT` — c'est comme ça que D17 est tombé). `make lint` (548 tokens) bloque en
outre la classe de panne de D10 : un `TOK_*` câblé sans entrée dans `keywords.c`.

## Règle de maintenance

Ne **jamais** écrire ici un statut de fonctionnalité. Mettre à jour `PLAN.md`, puis
régénérer la preuve :

```bash
mingw32-make test-all
python tools/probe_features.py --markdown
```
