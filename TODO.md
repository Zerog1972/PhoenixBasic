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
2. **Écarts de sémantique, dans l'ordre : D8' → D1 → D2 → D3 → D11 → D5 → D4 → D12 →
   D15.**
   **Fait le 2026-10-23** (sondes basculées de `VAUX-FAUX` à `OK` avec le code) :
   **D10** (`CEIL`/`CINT`), **D13** (`KEY n,s$` charge le tampon au lieu de
   s'afficher), **D14** (stubs `SHEL_*` qui dépilent `argc`), **D16** (`ESC Y`
   confinée à MiNT).
   Restent, dans l'ordre : **D8'** — `MAT` rend des valeurs fausses (`b() + a()` → `5`
   au lieu de `7`), deux causes isolées (opérande d'expression non relié au tableau,
   `base` non hérité dans `mat_create_array()`) ; puis D1 `BGET/BPUT` (syntaxe GFA +
   décalage d'octet), D2 `FIELD` multi-champs, D3 round-trip random I/O vide,
   **D11** (`EVERY`/`AFTER` : timer armé, callback jamais enregistré, étiquette
   écrasée à 0), D5 `RESUME` nu (boucle), D4 `MAT XCPY`/`MAT NEG`, D12 (handler
   d'instruction `WAVE` — `BEEP` sans argument est conforme au cahier §8.18, ce n'est
   pas un défaut), D15 (`PRINT USING "^^"`, ou le retirer du README), **D17**
   (`MAT INPUT` remplit en ordre colonne alors que ses prompts sont en ordre ligne —
   une matrice saisie ressort transposée) et **D18** (`PRINT #` écrit un élément par
   ligne : `;` et `,` sont ignorés, donc un fichier produit ici n'est pas lisible par
   un vrai GFA).
3. **Priorité B — 5 items** : `BITBLT`, `VSETCOLOR`, `ARECT`, `BOUNDARY`, `DRAW(q)`.
4. **Décision produit AES** (fenêtres GEM ou console + framebuffer ANSI ?) — bloque C1/C2/C3.

Les défauts **ouverts** (D1…D6, D7′, D8′, D11, D12, D15, D17, D18) et les défauts
**corrigés** (D7…D9 le 2026-10-19 ; D10, D13, D14, D16 le 2026-10-23, ouverts la
veille par l'audit « README vs binaire ») sont détaillés, avec leur preuve d'exécution
et leur cause, dans [`PLAN.md`](PLAN.md#défauts-connus). Les sondes qui les tiennent
sont au nombre de **118** (`make probe`, bloquante en CI) — dont deux en mode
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
