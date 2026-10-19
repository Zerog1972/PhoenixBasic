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

1. **Sécurité mémoire (avant tout le reste)** — D8 aucun contrôle des bornes de
   tableaux (`z(5)=99` sur `DIM z(2)` passe → corruption du tas), D9 `SSORT`
   non déterministe / abort `0xC0000409`, D7 `POLYLINE`/`POLYFILL`/`POLYMARK`/
   `APOLY`/`CURVE` en forme `n, pts&()` → AV systématique (union `operand` écrasée
   dans `codegen.c`).
2. **Écarts de sémantique** — D1 `BGET/BPUT` (syntaxe GFA + décalage d'octet),
   D2 `FIELD` multi-champs, D3 round-trip random I/O vide, D5 `RESUME` nu (boucle),
   D4 `MAT XCPY`/`MAT NEG`, D10 `DIM?` inutilisable en expression.
3. **Priorité B — 5 items** : `BITBLT`, `VSETCOLOR`, `ARECT`, `BOUNDARY`, `DRAW(q)`.
4. **Décision produit AES** (fenêtres GEM ou console + framebuffer ANSI ?) — bloque C1/C2/C3.

Les 10 défauts (D1…D10) sont détaillés avec leur preuve d'exécution et leur cause
dans [`PLAN.md`](PLAN.md#défauts-connus).

## Règle de maintenance

Ne **jamais** écrire ici un statut de fonctionnalité. Mettre à jour `PLAN.md`, puis
régénérer la preuve :

```bash
mingw32-make test-all
python tools/probe_features.py --markdown
```
