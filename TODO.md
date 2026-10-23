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
2. **Écarts de sémantique, dans l'ordre : D8' → D10 → D14 → D1 → D2 → D3 → D11 →
   D5 → D4.** D8' d'abord : `MAT` rend des valeurs fausses (`b() + a()` → `5` au lieu
   de `7`) — deux causes isolées, l'opérande d'expression non relié au tableau et
   `base` non hérité dans `mat_create_array()`. Puis **D10**, le plus court à réparer
   et le plus bête (`CEIL(2.1)` → `0` faute d'entrée dans `keywords.c`, `CINT(7.9)` →
   `7.9` faute de `case` dans `vm_builtin.c`), et **D14** (les stubs `SHEL_*` ne
   dépilent pas leurs arguments : `SHEL_FIND(0)` rend `0`). Puis D1 `BGET/BPUT`
   (syntaxe GFA + décalage d'octet), D2 `FIELD` multi-champs, D3 round-trip random
   I/O vide, **D11** (`EVERY`/`AFTER` ne déclenchent jamais le handler), D5 `RESUME`
   nu (boucle), D4 `MAT XCPY`/`MAT NEG`. Reste alors D12 (`BEEP` à arguments, `WAVE`),
   D13 (`KEY(n)`, `CONOUTI(n)`, `ON KEY(n)`), D15 (`PRINT USING "^^"`) et D16
   (`ESC Y` de `PRINT AT` à cantonner à MiNT).
3. **Priorité B — 5 items** : `BITBLT`, `VSETCOLOR`, `ARECT`, `BOUNDARY`, `DRAW(q)`.
4. **Décision produit AES** (fenêtres GEM ou console + framebuffer ANSI ?) — bloque C1/C2/C3.

Les défauts **ouverts** (D1…D6, D7′, D8′ et D10…D16, ces sept-la ouverts le
2026-10-22 par l'audit « README vs binaire ») et les défauts **corrigés** (D7…D9)
sont détaillés, avec leur preuve d'exécution et leur cause, dans
[`PLAN.md`](PLAN.md#défauts-connus). Les sondes qui les tiennent sont au nombre de
**113** (`make probe`) — dont deux en mode `POLLUTION`, seules à voir `KEY n,s$` et
`PRINT AT`.

## Règle de maintenance

Ne **jamais** écrire ici un statut de fonctionnalité. Mettre à jour `PLAN.md`, puis
régénérer la preuve :

```bash
mingw32-make test-all
python tools/probe_features.py --markdown
```
