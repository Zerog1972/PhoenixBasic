# Matrice instructions — PhoenixBasic (476 tokens, 517 noms)

> **Générée**, jamais écrite à la main :
> `python tools/matrix_instructions.py --refresh`
> (relit `keywords.c`, `parser.c`, `codegen.c`, `runtime/*.c`, `main.c`,
> rejoue `tools/probe_features.py` et croise avec `tests/`).
> Le squelette des verdicts est dans la légende ; une ligne qui choque se vérifie
> à la source pointée, pas dans cette page.

**Lecture.** Une colonne = une preuve relisible, pas une opinion.

| Colonne | Preuve |
|---|---|
| `L` | *implicite* : chaque ligne du tableau part d'une entrée de `src/lexer/keywords.c` — donc **tous** ces mots sont lexés. Le jour où un `TOK_*` est câblé sans entrée, `make lint` bloque (classe **D10**) |
| `P` | dispatch dans `src/parser/parser.c` (`case TOK_x:` ou emploi en expression) |
| `C` | nœud AST fabriqué traité par le `switch` de `src/codegen/codegen.c` (fall-through fusionné) |
| `V` | au moins un opcode émis par ce cas est servi par la VM (`src/runtime/*.c`) |
| `B` | cas de fonction dans `src/runtime/vm_builtin.c` |
| `M` | ordre de l'éditeur traité dans `src/main.c` (`strieq(line,"…")`) |
| `S` | `tools/probe_features.py` : statut **documenté → statut observé**, pour une sonde **dont le mot est le sujet** |
| `T` | `tests/test_*.bas` où le mot est **sujet** d'une ligne (tête d'instruction ou fonction appelée) |
| `Autre` | le mot n'est apparu que **accessoirement** dans une sonde ou un `.bas` écrit pour autre chose — ce n'est pas une preuve |

**Le sujet, pas la mention.** Une sonde `D5` qui écrit `ON ERROR GOTO h : RESUME` prouve
`RESUME`, pas `GOTO` : `GOTO` n'y est qu'un moyen. Le filtre `subjects()` retient la tête
de chaque ligne et les fonctions en tête d'expression ; tout le reste descend en colonne
`Autre`. Sans ce filtre, `IF` était déclaré « partiel, sonde VAUX-FAUX » par la seule
culpabilité d'un `IF` voisin d'une sonde fausse — exactement le piège des fausses
reproductions documenté pour **D1**. 

**Règle des verdicts (`Impl`).**
`oui` ⇔ cas de fonction réel (`B`, hors stub) ou chaîne complète `P`+`C`+`V` ou ordre
éditeur (`M`) ou constante.
`partiel` ⇔ reconnu par le parser mais chaîne incomplète, **ou** cas dont le corps ne fait
que `push` d'une constante (stub — le bloc « Stubs AES sans périphérique » de
`vm_builtin.c` est détecté mécaniquement), **ou** sonde-sujet `STUB`/`PARTIEL`/`VAUX-FAUX`/
en échec, **ou** forme acceptée mais sans effet (`W:`/`L:`).
`non` ⇔ token lexé sans aucun dispatch (le mot est écrit, puis jeté : classe **D10**), ou
sonde-sujet `MANquant` sur une forme rejetée.
`n/a` ⇔ mot de syntaxe (`THEN`, `TO`, `NEXT`, `OB_*`…) : sa correction se juge sur
l'instruction mère.

**Règle des verdicts (`Testé`).**
`oui` ⇔ sonde-**sujet** avec **valeur attendue**, ou `.bas`-sujet, ou sonde d'écart qui
prouve l'absence. `partiel` ⇔ sonde-sujet sans valeur attendue (elle constate l'exécution,
pas le résultat — ce que `PLAN.md` interdit pour une ligne ✅), ou simple mention
accessoire. `non` ⇔ aucune preuve. ⚠️ `oui` ici ne veut pas dire « 144 sondes », mais
« au moins une preuve d'exécution pour **ce** mot ».

**Limite assumée.** Les verdicts `oui` **sans** colonne `S` sont une **lecture de code**,
pas une exécution : ils n'engagent pas comme les 144 lignes de la sonde.


## Synthèse

| Famille | Tokens | impl oui | partiel | non | n/a | test oui | partiel | non |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1. Contrôle de flux | 34 | 17 | 3 | 0 | 14 | 27 | 5 | 2 |
| 10. Console / clavier | 33 | 19 | 13 | 0 | 1 | 15 | 4 | 14 |
| 11. Fichiers | 37 | 28 | 9 | 0 | 0 | 25 | 4 | 8 |
| 12. Mémoire | 17 | 17 | 0 | 0 | 0 | 11 | 0 | 6 |
| 13. Graphismes | 40 | 25 | 11 | 4 | 0 | 19 | 13 | 8 |
| 14. Son | 5 | 3 | 1 | 1 | 0 | 5 | 0 | 0 |
| 15. Événements / temps | 8 | 7 | 1 | 0 | 0 | 8 | 0 | 0 |
| 16. TOS / système | 18 | 10 | 8 | 0 | 0 | 12 | 4 | 2 |
| 17. AES | 73 | 5 | 58 | 10 | 0 | 11 | 2 | 60 |
| 18. VDI | 19 | 0 | 7 | 12 | 0 | 2 | 2 | 15 |
| 19. Entrées / divers | 29 | 15 | 8 | 5 | 1 | 16 | 4 | 9 |
| 2. Programme / éditeur | 45 | 32 | 10 | 2 | 1 | 16 | 5 | 24 |
| 3. Procédures / fonctions | 7 | 4 | 1 | 2 | 0 | 4 | 2 | 1 |
| 4. Tableaux et MAT | 8 | 7 | 1 | 0 | 0 | 7 | 0 | 1 |
| 5. Opérateurs | 8 | 8 | 0 | 0 | 0 | 7 | 1 | 0 |
| 6. Maths | 40 | 38 | 2 | 0 | 0 | 37 | 2 | 1 |
| 7. Conversion / types | 24 | 21 | 2 | 1 | 0 | 13 | 0 | 11 |
| 8. Chaînes | 22 | 20 | 1 | 1 | 0 | 18 | 1 | 3 |
| 9. Bits | 9 | 9 | 0 | 0 | 0 | 1 | 2 | 6 |
| **Total** | **476** | **285** | **136** | **38** | **17** | **254** | **51** | **171** |

## 1. Contrôle de flux

| Instruction | Rôle | Impl. | Testé | P | C | V | B | M | Sondes sujet (doc→obs) | Test .bas (sujet) | Sondes/sujets en écart | Note |
|---|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|---|---|---|---|
| BREAK | mot de syntaxe | **n/a** | **partiel** | ✔ |  |  |  |  | — | — | — | .bas access.×1 | exerciée accessoirement |
| CASE | mot de syntaxe | **n/a** | **oui** | ✔ |  |  |  |  | — | flow | — | .bas access.×4, suite C×1 | programme .bas (sujet) |
| CONT | ordre éditeur | **oui** | **partiel** | ✔ | ✔ | ✔ |  | ✔ | — | — | — | .bas access.×1 | exerciée accessoirement |
| DEFAULT | mot de syntaxe | **n/a** | **oui** | ✔ |  |  |  |  | — | flow | — | — | programme .bas (sujet) |
| DO | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | — | flow, fsfirst | — | — | programme .bas (sujet) |
| DOWNTO | mot de syntaxe | **n/a** | **partiel** | ✔ |  |  |  |  | — | — | — | .bas access.×1 | exerciée accessoirement |
| ELSE | mot de syntaxe | **n/a** | **oui** | ✔ |  |  |  |  | — | andnp, appeq, arcom, barec | — | .bas access.×3 | programme .bas (sujet) |
| END | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | — | fsfirst | — | sonde access.×144, .bas access.×28, suite C×2 | programme .bas (sujet) |
| ENDFUNC | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | — | fun, if, win2026 | — | — | programme .bas (sujet) |
| ENDIF | mot de syntaxe | **n/a** | **oui** | ✔ |  |  |  |  | — | andnp, appeq, arcom, barec | — | suite C×1 | programme .bas (sujet) |
| ENDPROC | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | — | win2026 | — | — | programme .bas (sujet) |
| ENDSELECT | mot de syntaxe | **n/a** | **oui** | ✔ |  |  |  |  | — | flow | — | — | programme .bas (sujet) |
| EXIT | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | — | flow | — | — | programme .bas (sujet) |
| FATAL | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | OK→OK×1 | — | — | .bas access.×1, suite C×1 | sonde + valeur attendue |
| FOR | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | OK→OK×4 | arrfill, atari, bounds, flow | — | .bas access.×1, suite C×2 | sonde + valeur attendue |
| GOSUB | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | — | arcom, barec, datam, defn | — | sonde access.×8, .bas access.×1 | programme .bas (sujet) |
| GOTO | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | MANquant→PARSE×1 · OK→OK×7 · STUB→OK×1 | bounds, fsfirst, onerror, ongto | ON KEY(n) GOSUB | sonde access.×1 | sonde en écart où le mot est sujet sans être le sujet de la sonde : cause non établie · sonde + valeur attendue |
| IF | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | OK→OK×22 · VAUX-FAUX→VALUE×1 | andnp, appeq, arcom, arrfill | EOF sur fichier vide | suite C×2 | sonde en écart où le mot est sujet sans être le sujet de la sonde : cause non établie · sonde + valeur attendue |
| LOOP | mot de syntaxe | **n/a** | **oui** | ✔ |  |  |  |  | — | flow, fsfirst | — | — | programme .bas (sujet) |
| NEXT | mot de syntaxe | **n/a** | **oui** | ✔ |  |  |  |  | OK→OK×4 | arrfill, atari, bounds, flow | — | sonde access.×1, .bas access.×2, suite C×2 | sonde + valeur attendue |
| ON | instruction | **partiel** | **oui** | ✔ | ✔ | ✔ |  |  | CRASH→TIMEOUT×1 · MANquant→PARSE×1 · OK→OK×2 · STUB→OK×2 | bounds, onerr, onerror, ongto | ON ERROR sans echappement (D5), ON KEY(n) GOSUB | sonde access.×4, .bas access.×18, suite C×1 | sonde en échec (défaut ouvert) · sonde + valeur attendue |
| QUIT | ordre éditeur | **oui** | **non** | ✔ | ✔ | ✔ |  | ✔ | — | — | — | — | aucune sonde, aucun test |
| REPEAT | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | — | flow | — | — | programme .bas (sujet) |
| RESUME | instruction | **partiel** | **oui** | ✔ | ✔ | ✔ |  |  | CRASH→TIMEOUT×1 · OK→OK×1 | bounds, onerror, prioa | ON ERROR sans echappement (D5) | .bas access.×1, suite C×1 | sonde en échec (défaut ouvert) · sonde + valeur attendue |
| RETURN | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | MANquant→PARSE×1 · MANquant→VALUE×2 · OK→OK×5 · STUB→OK×1 | arcom, barec, datam, defn | L: par reference, ON KEY(n) GOSUB, W: par reference | — | sonde en écart où le mot est sujet sans être le sujet de la sonde : cause non établie · sonde + valeur attendue |
| RUN | ordre éditeur | **oui** | **non** | ✔ | ✔ | ✔ |  | ✔ | — | — | — | — | aucune sonde, aucun test |
| SELECT | instruction | **partiel** | **oui** | ✔ |  | ✔ |  |  | — | flow | — | suite C×1 | programme .bas (sujet) |
| STEP | mot de syntaxe | **n/a** | **oui** | ✔ |  |  |  |  | — | fordo | — | .bas access.×2 | programme .bas (sujet) |
| STOP | instruction | **oui** | **partiel** | ✔ | ✔ | ✔ |  |  | — | — | — | sonde access.×2, .bas access.×1, suite C×1 | exerciée accessoirement |
| THEN | mot de syntaxe | **n/a** | **oui** | ✔ |  |  |  |  | — | if | — | sonde access.×23, .bas access.×7 | programme .bas (sujet) |
| TO | mot de syntaxe | **n/a** | **partiel** | ✔ |  |  |  |  | — | — | — | sonde access.×11, .bas access.×10, suite C×1 | exerciée accessoirement |
| UNTIL | mot de syntaxe | **n/a** | **oui** | ✔ |  |  |  |  | — | flow | — | .bas access.×1, suite C×1 | programme .bas (sujet) |
| WEND | mot de syntaxe | **n/a** | **oui** | ✔ |  |  |  |  | — | flow | — | suite C×1 | programme .bas (sujet) |
| WHILE | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | — | flow | — | suite C×2 | programme .bas (sujet) |

## 10. Console / clavier

| Instruction | Rôle | Impl. | Testé | P | C | V | B | M | Sondes sujet (doc→obs) | Test .bas (sujet) | Sondes/sujets en écart | Note |
|---|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|---|---|---|---|
| AT | mot de syntaxe | **n/a** | **oui** | ✔ |  |  |  |  | OK→OK×1 | — | — | sonde access.×23, .bas access.×9 | sonde + valeur attendue |
| CLS | ordre éditeur | **oui** | **partiel** | ✔ | ✔ | ✔ |  | ✔ | — | — | — | suite C×1 | exerciée accessoirement |
| COLOR | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | — | win2026 | — | sonde access.×2, suite C×1 | programme .bas (sujet) |
| CONIN | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | win2026 | — | — | programme .bas (sujet) |
| CONOUT | fonction | **oui** | **partiel** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | .bas access.×1 | exerciée accessoirement |
| CONOUTI | fonction | **partiel** | **oui** | ✔ | ✔ | ✔ | ✔ |  | MANquant→PARSE×1 · OK→OK×1 | win2026 | CONOUTI(n) en fonction | — | 1 forme(s) OK, 1 en écart · sonde + valeur attendue |
| CRSCOL | fonction | **oui** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | aucune sonde, aucun test |
| CRSLIN | fonction | **oui** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | aucune sonde, aucun test |
| HIDEM | instruction | **oui** | **non** | ✔ | ✔ | ✔ |  |  | — | — | — | — | aucune sonde, aucun test |
| HTAB | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | new2026 | — | — | programme .bas (sujet) |
| KEY | fonction | **partiel** | **oui** | ✔ | ✔ | ✔ | ✔ |  | MANquant→PARSE×1 · OK→OK×1 | prioa, win2026 | KEY(n) en fonction | sonde access.×2 | 1 forme(s) OK, 1 en écart · sonde + valeur attendue |
| KEYDEF | fonction | **oui** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | aucune sonde, aucun test |
| KEYGET | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | prioa | — | sonde access.×1 | programme .bas (sujet) |
| KEYLOOK | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | prioa | — | — | programme .bas (sujet) |
| KEYPAD | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | prioa | — | — | programme .bas (sujet) |
| KEYPRESS | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | prioa | — | — | programme .bas (sujet) |
| KEYTEST | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | prioa | — | — | programme .bas (sujet) |
| LOCATE | instruction | **oui** | **non** | ✔ | ✔ | ✔ |  |  | — | — | — | — | aucune sonde, aucun test |
| LPOS | fonction | **partiel** | **non** |  |  |  | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| MOUSE | fonction | **partiel** | **partiel** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | .bas access.×1 | stub : rend une constante, aucun appel système · exerciée accessoirement |
| MOUSEK | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| MWOUT | instruction | **oui** | **non** | ✔ | ✔ | ✔ |  |  | — | — | — | — | aucune sonde, aucun test |
| PADT | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| PADX | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| PADY | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| POS | fonction | **oui** | **partiel** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | .bas access.×1 | exerciée accessoirement |
| PRINT, WRITE, LPRINT | instruction | **partiel** | **oui** | ✔ |  | ✔ |  |  | ?→-×1 · DOIT-ECHOUER→RUNTIME×7 · MANquant→PARSE×7 · MANquant→RUNTIME×1 · MANquant→VALUE×2 · OK→OK×63 · PARTIEL→OK×1 · PARTIEL→RUNTIME×1 · STUB→OK×12 · VAUX-FAUX→VALUE×3 | andnp, appeq, arcom, atari | BEEP freq,duree, BPUT/BGET vmem, CONOUTI(n) en fonction | sonde access.×7, .bas access.×3, suite C×3 | sonde VAUX-FAUX (valeur fausse) · sonde + valeur attendue |
| SETMOUSE | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| SHOWM | instruction | **oui** | **non** | ✔ | ✔ | ✔ |  |  | — | — | — | — | aucune sonde, aucun test |
| STICK | fonction | **partiel** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | prioa | — | — | stub : rend une constante, aucun appel système · programme .bas (sujet) |
| TOUCH | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| USING | mot de syntaxe | **partiel** | **oui** | ✔ |  |  |  |  | VAUX-FAUX→VALUE×1 | — | PRINT USING ^^ (exposant) | — | sonde VAUX-FAUX (valeur fausse) · sonde d'écart (constate l'absence) |
| VTAB | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | new2026 | — | — | programme .bas (sujet) |

## 11. Fichiers

| Instruction | Rôle | Impl. | Testé | P | C | V | B | M | Sondes sujet (doc→obs) | Test .bas (sujet) | Sondes/sujets en écart | Note |
|---|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|---|---|---|---|
| BGET | fonction | **partiel** | **oui** | ✔ | ✔ | ✔ | ✔ |  | MANquant→PARSE×1 · OK→OK×7 · PARTIEL→RUNTIME×1 | — | BGET #n, var (GFA), BPUT/BGET vmem | — | sonde PARTIEL · sonde + valeur attendue |
| BLOAD | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | OK→OK×1 | — | — | — | sonde + valeur attendue |
| BPUT | fonction | **partiel** | **oui** | ✔ | ✔ | ✔ | ✔ |  | DOIT-ECHOUER→PARSE×1 · OK→OK×5 · PARTIEL→RUNTIME×1 | — | BGET #n, var (hors spec), BPUT/BGET vmem | — | sonde PARTIEL · sonde + valeur attendue |
| BSAVE | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | OK→OK×1 | — | — | — | sonde + valeur attendue |
| CHDIR | fonction | **oui** | **partiel** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | suite C×1 | exerciée accessoirement |
| CHDRIVE | fonction | **partiel** | **partiel** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | suite C×1 | stub : rend une constante, aucun appel système · exerciée accessoirement |
| CLOSE | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | DOIT-ECHOUER→PARSE×1 · MANquant→PARSE×1 · MANquant→RUNTIME×2 · OK→OK×19 · PARTIEL→RUNTIME×3 · VAUX-FAUX→VALUE×1 | chain, file, fsfirst | BGET #n, var (GFA), BGET #n, var (hors spec), BPUT/BGET vmem | .bas access.×1 | sonde en écart où le mot est sujet sans être le sujet de la sonde : cause non établie · sonde + valeur attendue |
| CLOSEW | instruction | **oui** | **non** | ✔ | ✔ | ✔ |  |  | — | — | — | — | aucune sonde, aucun test |
| DFREE | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | prioa | — | suite C×1 | programme .bas (sujet) |
| DIR | fonction | **oui** | **partiel** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | .bas access.×4 | exerciée accessoirement |
| EOF | fonction | **partiel** | **oui** | ✔ | ✔ | ✔ | ✔ |  | OK→OK×2 · VAUX-FAUX→VALUE×1 | — | EOF sur fichier vide | .bas access.×1, suite C×2 | sonde VAUX-FAUX (valeur fausse) · sonde + valeur attendue |
| ERROR | instruction | **partiel** | **oui** | ✔ | ✔ | ✔ |  |  | CRASH→TIMEOUT×1 · OK→OK×1 | onerr, onerror | ON ERROR sans echappement (D5) | sonde access.×1, .bas access.×2, suite C×1 | sonde en échec (défaut ouvert) · sonde + valeur attendue |
| EXIST | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | OK→OK×1 | prioa | — | suite C×2 | sonde + valeur attendue |
| FATTR | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | fsfirst | — | — | programme .bas (sujet) |
| FIELD | fonction | **partiel** | **oui** | ✔ | ✔ | ✔ | ✔ |  | MANquant→RUNTIME×2 · OK→OK×8 · PARTIEL→RUNTIME×2 | — | FIELD 1 champ, FIELD multi-champs, FIELD/PUT#/GET# round-trip | suite C×1 | sonde PARTIEL · sonde + valeur attendue |
| FILES | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | new2026 | — | .bas access.×1 | programme .bas (sujet) |
| FILESELECT | instruction | **oui** | **non** | ✔ | ✔ | ✔ |  |  | — | — | — | — | aucune sonde, aucun test |
| FNAME | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | fsfirst | — | — | programme .bas (sujet) |
| FPOS | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | fsfirst | — | — | programme .bas (sujet) |
| FRE | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| FSEL_INPUT | instruction | **oui** | **non** | ✔ | ✔ | ✔ |  |  | — | — | — | — | aucune sonde, aucun test |
| GET | fonction | **partiel** | **oui** | ✔ | ✔ | ✔ | ✔ |  | MANquant→RUNTIME×1 · OK→OK×4 | — | FIELD/PUT#/GET# round-trip | sonde access.×10, .bas access.×1, suite C×1 | 2 forme(s) OK, 1 en écart · sonde + valeur attendue |
| KILL | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | OK→OK×19 · VAUX-FAUX→VALUE×1 | chain, file, fsfirst, new2026 | EOF sur fichier vide | suite C×2 | sonde en écart où le mot est sujet sans être le sujet de la sonde : cause non établie · sonde + valeur attendue |
| LOC | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | OK→OK×2 | — | — | .bas access.×2, suite C×1 | sonde + valeur attendue |
| LOF | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | OK→OK×1 | — | — | — | sonde + valeur attendue |
| MKDIR | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | fsfirst, new2026 | — | suite C×1 | programme .bas (sujet) |
| NAME, RENAME | fonction | **oui** | **partiel** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | .bas access.×1, suite C×1 | exerciée accessoirement |
| OPEN | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | DOIT-ECHOUER→PARSE×1 · MANquant→PARSE×1 · MANquant→RUNTIME×2 · OK→OK×19 · PARTIEL→RUNTIME×3 · VAUX-FAUX→VALUE×1 | chain, file, fsfirst | BGET #n, var (GFA), BGET #n, var (hors spec), BPUT/BGET vmem | sonde access.×1, .bas access.×1, suite C×1 | sonde + valeur attendue |
| OPENW | instruction | **oui** | **non** | ✔ | ✔ | ✔ |  |  | — | — | — | — | aucune sonde, aucun test |
| PSAVE | instruction | **oui** | **non** | ✔ | ✔ | ✔ |  |  | — | — | — | — | aucune sonde, aucun test |
| PUT | fonction | **partiel** | **oui** | ✔ | ✔ | ✔ | ✔ |  | MANquant→RUNTIME×1 · OK→OK×9 | — | FIELD/PUT#/GET# round-trip | sonde access.×16, .bas access.×2, suite C×1 | 3 forme(s) OK, 1 en écart · sonde + valeur attendue |
| READ | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | DOIT-ECHOUER→RUNTIME×1 | datam | READ au-dela de DATA | sonde access.×2, suite C×1 | programme .bas (sujet) |
| RECORD | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | OK→OK×1 | — | — | — | sonde + valeur attendue |
| RELSEEK | fonction | **oui** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | aucune sonde, aucun test |
| RESTORE | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | datam | — | suite C×1 | programme .bas (sujet) |
| RMDIR | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | fsfirst, new2026 | — | suite C×1 | programme .bas (sujet) |
| SEEK | fonction | **oui** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | aucune sonde, aucun test |

## 12. Mémoire

| Instruction | Rôle | Impl. | Testé | P | C | V | B | M | Sondes sujet (doc→obs) | Test .bas (sujet) | Sondes/sujets en écart | Note |
|---|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|---|---|---|---|
| BASEPAGE | instruction | **oui** | **non** | ✔ | ✔ | ✔ |  |  | — | — | — | — | aucune sonde, aucun test |
| CARD | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | prioa | — | — | programme .bas (sujet) |
| DPEEK | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | datam, prioa | — | — | programme .bas (sujet) |
| DPOKE | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | — | datam, prioa | — | suite C×1 | programme .bas (sujet) |
| GETSIZE | instruction | **oui** | **non** | ✔ | ✔ | ✔ |  |  | — | — | — | — | aucune sonde, aucun test |
| HIMEM | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | prioa | — | — | programme .bas (sujet) |
| LPEEK | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | datam, prioa | — | — | programme .bas (sujet) |
| LPOKE | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | — | datam, prioa | — | suite C×1 | programme .bas (sujet) |
| MALLOC | fonction | **oui** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | aucune sonde, aucun test |
| MFREE | fonction | **oui** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | aucune sonde, aucun test |
| PEEK | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | OK→OK×6 · PARTIEL→RUNTIME×1 | datam, prioa | BPUT/BGET vmem | — | sonde en écart où le mot est sujet sans être le sujet de la sonde : cause non établie · sonde + valeur attendue |
| POKE | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | OK→OK×4 · PARTIEL→RUNTIME×1 | datam, prioa | BPUT/BGET vmem | suite C×1 | sonde en écart où le mot est sujet sans être le sujet de la sonde : cause non établie · sonde + valeur attendue |
| RESERVE | instruction | **oui** | **non** | ✔ | ✔ | ✔ |  |  | — | — | — | — | aucune sonde, aucun test |
| SDPOKE | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | — | datam, prioa | — | suite C×1 | programme .bas (sujet) |
| SLPOKE | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | — | datam, prioa | — | suite C×1 | programme .bas (sujet) |
| SPOKE | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | — | datam, prioa | — | suite C×1 | programme .bas (sujet) |
| V:, VARPTR | instruction | **oui** | **non** | ✔ | ✔ | ✔ |  |  | — | — | — | — | aucune sonde, aucun test |

## 13. Graphismes

| Instruction | Rôle | Impl. | Testé | P | C | V | B | M | Sondes sujet (doc→obs) | Test .bas (sujet) | Sondes/sujets en écart | Note |
|---|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|---|---|---|---|
| ACLIP | instruction | **oui** | **partiel** | ✔ | ✔ | ✔ |  |  | OK→OK×1 | — | — | — | sonde sans valeur attendue |
| ALINE | instruction | **oui** | **partiel** | ✔ | ✔ | ✔ |  |  | OK→OK×1 | — | — | — | sonde sans valeur attendue |
| APOLY | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | OK→OK×1 | poly | — | — | sonde + valeur attendue |
| ARECT | non parsé | **non** | **oui** |  |  |  |  |  | MANquant→PARSE×1 | — | ARECT | — | forme rejetée (sonde MANquant) · sonde d'écart (constate l'absence) |
| BITBLT | non parsé | **non** | **oui** |  |  |  |  |  | MANquant→PARSE×1 | — | BITBLT | — | forme rejetée (sonde MANquant) · sonde d'écart (constate l'absence) |
| BOUNDARY | non parsé | **non** | **oui** |  |  |  |  |  | MANquant→PARSE×1 | — | BOUNDARY | .bas access.×1 | forme rejetée (sonde MANquant) · sonde d'écart (constate l'absence) |
| BOX | instruction | **partiel** | **partiel** | ✔ |  |  |  |  | OK→OK×1 | — | — | sonde access.×2, suite C×1 | sonde sans valeur attendue |
| CIRCLE | instruction | **partiel** | **partiel** | ✔ |  |  |  |  | — | — | — | suite C×1 | exerciée accessoirement |
| CLEARW | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | — | new2026 | — | — | programme .bas (sujet) |
| CLIP | instruction | **oui** | **partiel** | ✔ | ✔ | ✔ |  |  | OK→OK×1 | — | — | sonde access.×1 | sonde sans valeur attendue |
| CURVE | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | OK→OK×1 | poly | — | — | sonde + valeur attendue |
| DRAW | instruction | **partiel** | **oui** | ✔ | ✔ | ✔ |  |  | MANquant→PARSE×1 · OK→OK×1 | new2026 | DRAW(q) | sonde access.×1, .bas access.×1 | 1 forme(s) OK, 1 en écart · programme .bas (sujet) |
| FILL | instruction | **oui** | **partiel** | ✔ | ✔ | ✔ |  |  | OK→OK×1 | — | — | sonde access.×1, .bas access.×2 | sonde sans valeur attendue |
| GRAF_DRAGBOX | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| GRAPHICS | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | — | win2026 | — | — | programme .bas (sujet) |
| HARDCOPY | instruction | **partiel** | **oui** | ✔ | ✔ | ✔ |  |  | PARTIEL→OK×1 | — | — | — | sonde PARTIEL · sonde + valeur attendue |
| HLINE | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | OK→OK×1 | new2026, poly | — | — | programme .bas (sujet) |
| MODE | instruction | **oui** | **partiel** | ✔ | ✔ | ✔ |  |  | OK→OK×1 | — | — | .bas access.×1 | sonde sans valeur attendue |
| PBOX | instruction | **partiel** | **partiel** | ✔ |  |  |  |  | — | — | — | suite C×1 | exerciée accessoirement |
| PCIRCLE | instruction | **partiel** | **partiel** | ✔ |  |  |  |  | — | — | — | suite C×1 | exerciée accessoirement |
| PELLIPSE | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | OK→OK×1 | new2026 | — | — | programme .bas (sujet) |
| PLOT | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | OK→OK×1 | new2026, win2026 | — | — | programme .bas (sujet) |
| POINT | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | OK→OK×1 | win2026 | — | .bas access.×1 | programme .bas (sujet) |
| POLYFILL | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | OK→OK×1 | poly | — | — | sonde + valeur attendue |
| POLYLINE | instruction | **partiel** | **oui** | ✔ | ✔ | ✔ |  |  | ?→-×1 · DOIT-ECHOUER→RUNTIME×3 · MANquant→PARSE×1 · OK→OK×1 | poly | POLYLINE > 128 pts (err 27), POLYLINE pts sur pile, POLYLINE sur scalaire (err 15) | — | 1 forme(s) OK, 5 en écart · sonde + valeur attendue |
| POLYMARK | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | OK→OK×1 | poly | — | — | sonde + valeur attendue |
| PRBOX | instruction | **oui** | **partiel** | ✔ | ✔ | ✔ |  |  | OK→OK×1 | — | — | — | sonde sans valeur attendue |
| PTST | fonction | **oui** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | aucune sonde, aucun test |
| RBOX | instruction | **oui** | **partiel** | ✔ | ✔ | ✔ |  |  | OK→OK×1 | — | — | sonde access.×1 | sonde sans valeur attendue |
| RC_COPY | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| RC_INTERSECT | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| SETCOLOR | instruction | **oui** | **partiel** | ✔ | ✔ | ✔ |  |  | OK→OK×1 | — | — | sonde access.×1 | sonde sans valeur attendue |
| SETDRAW | instruction | **oui** | **partiel** | ✔ | ✔ | ✔ |  |  | OK→OK×1 | — | — | — | sonde sans valeur attendue |
| SPRITE | fonction | **partiel** | **non** |  |  |  | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| TEXT | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | OK→OK×1 | win2026 | — | sonde access.×1 | programme .bas (sujet) |
| TITLEW | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | — | new2026 | — | — | programme .bas (sujet) |
| TOPW | instruction | **oui** | **non** | ✔ | ✔ | ✔ |  |  | — | — | — | — | aucune sonde, aucun test |
| VSYNC | non parsé | **non** | **non** |  |  |  |  |  | — | — | — | — | aucune sonde, aucun test |
| WINDOW | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | — | win2026 | — | — | programme .bas (sujet) |
| WINDTAB | instruction | **oui** | **non** | ✔ | ✔ | ✔ |  |  | — | — | — | — | aucune sonde, aucun test |

## 14. Son

| Instruction | Rôle | Impl. | Testé | P | C | V | B | M | Sondes sujet (doc→obs) | Test .bas (sujet) | Sondes/sujets en écart | Note |
|---|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|---|---|---|---|
| BEEP | instruction | **partiel** | **oui** | ✔ | ✔ | ✔ |  |  | MANquant→PARSE×1 · OK→OK×1 | win2026 | BEEP freq,duree | suite C×1 | 1 forme(s) OK, 1 en écart · sonde + valeur attendue |
| DMACONTROL | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | win2026 | — | — | programme .bas (sujet) |
| DMASOUND | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | win2026 | — | — | programme .bas (sujet) |
| SOUND | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | OK→OK×1 | win2026 | — | — | sonde + valeur attendue |
| WAVE | fonction | **non** | **oui** |  |  |  | ✔ |  | MANquant→PARSE×1 | — | WAVE instruction | — | stub : rend une constante, aucun appel système · forme rejetée (sonde MANquant) · sonde d'écart (constate l'absence) |

## 15. Événements / temps

| Instruction | Rôle | Impl. | Testé | P | C | V | B | M | Sondes sujet (doc→obs) | Test .bas (sujet) | Sondes/sujets en écart | Note |
|---|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|---|---|---|---|
| AFTER | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | OK→OK×2 | — | — | sonde access.×2, .bas access.×2, suite C×1 | sonde + valeur attendue |
| DATE, DATE$ | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | prioa, win2026 | — | — | programme .bas (sujet) |
| DELAY | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | prioa, win2026 | — | — | programme .bas (sujet) |
| EVERY | instruction | **partiel** | **oui** | ✔ | ✔ | ✔ |  |  | DOIT-ECHOUER→RUNTIME×1 · OK→OK×2 | — | EVERY label inconnu | suite C×1 | 2 forme(s) OK, 1 en écart · sonde + valeur attendue |
| PAUSE | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | prioa, win2026 | — | — | programme .bas (sujet) |
| SETTIME | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | OK→OK×1 | sett | — | suite C×1 | sonde + valeur attendue |
| TIME, TIME$ | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | OK→OK×1 | prioa | — | .bas access.×1 | sonde + valeur attendue |
| TIMER | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | prioa, win2026 | — | — | programme .bas (sujet) |

## 16. TOS / système

| Instruction | Rôle | Impl. | Testé | P | C | V | B | M | Sondes sujet (doc→obs) | Test .bas (sujet) | Sondes/sujets en écart | Note |
|---|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|---|---|---|---|
| BIOS | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | — | prioa | — | suite C×1 | programme .bas (sujet) |
| CHAIN | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | chain | — | — | programme .bas (sujet) |
| EXEC | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | chain | — | — | programme .bas (sujet) |
| FGETDTA | fonction | **partiel** | **partiel** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | suite C×1 | stub : rend une constante, aucun appel système · exerciée accessoirement |
| FSETDTA | fonction | **partiel** | **partiel** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | suite C×1 | stub : rend une constante, aucun appel système · exerciée accessoirement |
| FSFIRST | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | fsfirst | — | suite C×2 | programme .bas (sujet) |
| FSNEXT | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | fsfirst | — | suite C×2 | programme .bas (sujet) |
| GEMDOS | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | — | prioa | — | suite C×2 | programme .bas (sujet) |
| GEMSYS | fonction | **partiel** | **partiel** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | suite C×1 | stub : rend une constante, aucun appel système · exerciée accessoirement |
| SHEL_ENVRN | fonction | **partiel** | **oui** | ✔ | ✔ | ✔ | ✔ |  | OK→OK×1 | new2026 | — | — | stub : rend une constante, aucun appel système · programme .bas (sujet) |
| SHEL_FIND | fonction | **partiel** | **oui** | ✔ | ✔ | ✔ | ✔ |  | STUB→OK×2 | — | — | — | sonde STUB · sonde + valeur attendue |
| SHEL_GET | fonction | **oui** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | aucune sonde, aucun test |
| SHEL_PUT | fonction | **oui** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | aucune sonde, aucun test |
| SHEL_READ | fonction | **partiel** | **oui** | ✔ | ✔ | ✔ | ✔ |  | STUB→OK×1 | — | — | — | sonde STUB · sonde + valeur attendue |
| SHEL_WRITE | fonction | **partiel** | **oui** | ✔ | ✔ | ✔ | ✔ |  | STUB→OK×1 | — | — | — | sonde STUB · sonde + valeur attendue |
| SYSTEM | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | OK→OK×1 | chain, win2026 | — | — | programme .bas (sujet) |
| VDISYS | fonction | **partiel** | **partiel** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | suite C×1 | stub : rend une constante, aucun appel système · exerciée accessoirement |
| XBIOS | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | — | prioa | — | suite C×1 | programme .bas (sujet) |

## 17. AES

| Instruction | Rôle | Impl. | Testé | P | C | V | B | M | Sondes sujet (doc→obs) | Test .bas (sujet) | Sondes/sujets en écart | Note |
|---|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|---|---|---|---|
| ALERT | instruction | **oui** | **partiel** | ✔ | ✔ | ✔ |  |  | — | — | — | sonde access.×2, .bas access.×1 | exerciée accessoirement |
| APPL_EXIT | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| APPL_FIND | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| APPL_INIT | fonction | **partiel** | **partiel** | ✔ | ✔ | ✔ | ✔ |  | STUB→OK×1 | — | — | — | stub : rend une constante, aucun appel système · sonde STUB · sonde sans valeur attendue |
| APPL_READ | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| APPL_TPLAY | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| APPL_TRECORD | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| APPL_WRITE | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| EVNT_BUTTON | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| EVNT_DCLICK | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| EVNT_KEYBD | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| EVNT_MESAG | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| EVNT_MOUSE | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| EVNT_MULTI | fonction | **partiel** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | win2026 | — | — | stub : rend une constante, aucun appel système · programme .bas (sujet) |
| EVNT_TIMER | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| FORM_ALERT | fonction | **partiel** | **oui** | ✔ | ✔ | ✔ | ✔ |  | STUB→OK×2 | win2026 | — | — | sonde STUB · sonde + valeur attendue |
| FORM_BUTTON | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| FORM_CENTER | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| FORM_DIAL | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| FORM_DO | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| FORM_ERROR | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| FORM_INPUT | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| FORM_KEYBD | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| MENU | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | sonde access.×1 | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| MENU_BAR | fonction | **partiel** | **oui** | ✔ | ✔ | ✔ | ✔ |  | STUB→OK×1 | win2026 | — | — | stub : rend une constante, aucun appel système · sonde STUB · programme .bas (sujet) |
| MENU_ICHECK | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| MENU_IENABLE | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| MENU_REGISTER | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| MENU_TEXT | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| MENU_TNORMAL | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| OBJC_ADD | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| OBJC_ADDMOVE | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| OBJC_CHANGE | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| OBJC_DELETE | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| OBJC_DRAW | fonction | **partiel** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | win2026 | — | — | stub : rend une constante, aucun appel système · programme .bas (sujet) |
| OBJC_EDIT | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| OBJC_FIND | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| OBJC_MOVE | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| OBJC_OFFSET | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| OBJC_ORDER | instruction | **oui** | **non** | ✔ | ✔ | ✔ |  |  | — | — | — | — | aucune sonde, aucun test |
| OBJC_PICK | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| OBJC_STATE | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| OBJC_TNORMAL | instruction | **oui** | **non** | ✔ | ✔ | ✔ |  |  | — | — | — | — | aucune sonde, aucun test |
| OB_ADR | non parsé | **non** | **non** |  |  |  |  |  | — | — | — | — | aucune sonde, aucun test |
| OB_FLAGS | non parsé | **non** | **non** |  |  |  |  |  | — | — | — | — | aucune sonde, aucun test |
| OB_H | fonction | **partiel** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | prioa | — | — | stub : rend une constante, aucun appel système · programme .bas (sujet) |
| OB_HEAD | non parsé | **non** | **non** |  |  |  |  |  | — | — | — | — | aucune sonde, aucun test |
| OB_NEXT | non parsé | **non** | **non** |  |  |  |  |  | — | — | — | — | aucune sonde, aucun test |
| OB_SPEC | non parsé | **non** | **non** |  |  |  |  |  | — | — | — | — | aucune sonde, aucun test |
| OB_STATE | non parsé | **non** | **non** |  |  |  |  |  | — | — | — | — | aucune sonde, aucun test |
| OB_TAIL | non parsé | **non** | **non** |  |  |  |  |  | — | — | — | — | aucune sonde, aucun test |
| OB_TYPE | non parsé | **non** | **non** |  |  |  |  |  | — | — | — | — | aucune sonde, aucun test |
| OB_W | fonction | **partiel** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | prioa | — | — | stub : rend une constante, aucun appel système · programme .bas (sujet) |
| OB_X | fonction | **partiel** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | prioa | — | — | stub : rend une constante, aucun appel système · programme .bas (sujet) |
| OB_Y | fonction | **partiel** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | prioa | — | — | stub : rend une constante, aucun appel système · programme .bas (sujet) |
| RSRC_FREE | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| RSRC_GADDR | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| RSRC_LOAD | fonction | **partiel** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | win2026 | — | — | stub : rend une constante, aucun appel système · programme .bas (sujet) |
| RSRC_OBFIX | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| RSRC_SADDR | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| SCRP_READ | instruction | **oui** | **non** | ✔ | ✔ | ✔ |  |  | — | — | — | — | aucune sonde, aucun test |
| SCRP_WRITE | instruction | **oui** | **non** | ✔ | ✔ | ✔ |  |  | — | — | — | — | aucune sonde, aucun test |
| WIND_CALC | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| WIND_CLOSE | fonction | **partiel** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | win2026 | — | — | stub : rend une constante, aucun appel système · programme .bas (sujet) |
| WIND_CREATE | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| WIND_DELETE | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| WIND_FIND | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| WIND_GET | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| WIND_OPEN | fonction | **partiel** | **oui** | ✔ | ✔ | ✔ | ✔ |  | STUB→OK×1 | win2026 | — | — | stub : rend une constante, aucun appel système · sonde STUB · programme .bas (sujet) |
| WIND_SET | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| WIND_UPDATE | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| W_HAND | non parsé | **non** | **non** |  |  |  |  |  | — | — | — | — | aucune sonde, aucun test |
| W_INDEX | non parsé | **non** | **non** |  |  |  |  |  | — | — | — | — | aucune sonde, aucun test |

## 18. VDI

| Instruction | Rôle | Impl. | Testé | P | C | V | B | M | Sondes sujet (doc→obs) | Test .bas (sujet) | Sondes/sujets en écart | Note |
|---|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|---|---|---|---|
| ADDRIN, CONTRL, ADDROUT, VDIBASE | fonction | **non** | **oui** | ✔ | ✔ | ✔ | ✔ |  | MANquant→PARSE×1 | — | CONTRL stmt | — | stub : rend une constante, aucun appel système · forme rejetée (sonde MANquant) · sonde d'écart (constate l'absence) |
| GINTIN | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| GINTOUT | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| INTIN | fonction | **partiel** | **partiel** | ✔ | ✔ | ✔ | ✔ |  | STUB→OK×1 | — | — | — | stub : rend une constante, aucun appel système · sonde STUB · sonde sans valeur attendue |
| INTOUT | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| PTSIN | fonction | **partiel** | **partiel** | ✔ | ✔ | ✔ | ✔ |  | STUB→OK×1 | — | — | — | stub : rend une constante, aucun appel système · sonde STUB · sonde sans valeur attendue |
| PTSOUT | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| VQT_EXTENT | non parsé | **non** | **non** |  |  |  |  |  | — | — | — | — | aucune sonde, aucun test |
| VQT_NAME | non parsé | **non** | **non** |  |  |  |  |  | — | — | — | — | aucune sonde, aucun test |
| VSETCOLOR | non parsé | **non** | **oui** |  |  |  |  |  | MANquant→PARSE×1 | — | VSETCOLOR | — | forme rejetée (sonde MANquant) · sonde d'écart (constate l'absence) |
| VST_LOAD_FONTS | non parsé | **non** | **non** |  |  |  |  |  | — | — | — | — | aucune sonde, aucun test |
| VST_UNLOAD_FONTS | non parsé | **non** | **non** |  |  |  |  |  | — | — | — | — | aucune sonde, aucun test |
| V_CLRWK | non parsé | **non** | **non** |  |  |  |  |  | — | — | — | — | aucune sonde, aucun test |
| V_CLSVWK | non parsé | **non** | **non** |  |  |  |  |  | — | — | — | — | aucune sonde, aucun test |
| V_CLSWK | non parsé | **non** | **non** |  |  |  |  |  | — | — | — | — | aucune sonde, aucun test |
| V_OPNVWK | non parsé | **non** | **non** |  |  |  |  |  | — | — | — | — | aucune sonde, aucun test |
| V_OPNWK | non parsé | **non** | **non** |  |  |  |  |  | — | — | — | — | aucune sonde, aucun test |
| V_UPDWK | non parsé | **non** | **non** |  |  |  |  |  | — | — | — | — | aucune sonde, aucun test |
| WORK_OUT | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |

## 19. Entrées / divers

| Instruction | Rôle | Impl. | Testé | P | C | V | B | M | Sondes sujet (doc→obs) | Test .bas (sujet) | Sondes/sujets en écart | Note |
|---|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|---|---|---|---|
| ADD | non parsé | **non** | **partiel** |  |  |  |  |  | — | — | — | .bas access.×2 | exerciée accessoirement |
| ATEXT | instruction | **oui** | **partiel** | ✔ | ✔ | ✔ |  |  | OK→OK×1 | — | — | — | sonde sans valeur attendue |
| BMOVE | fonction | **oui** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | aucune sonde, aucun test |
| C: | mot de syntaxe | **n/a** | **non** | ✔ |  |  |  |  | — | — | — | — | aucune sonde, aucun test |
| DIM? | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | OK→OK×1 | arrfill, bounds | — | suite C×1 | sonde + valeur attendue |
| DIR$ | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | prioa | — | — | programme .bas (sujet) |
| INC | non parsé | **non** | **non** |  |  |  |  |  | — | — | — | — | aucune sonde, aucun test |
| INPUT | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | OK→OK×2 | file | — | sonde access.×7, .bas access.×1 | sonde + valeur attendue |
| INPUT$ | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | prioa | — | — | programme .bas (sujet) |
| LPENX | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| LPENY | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| MOUSEX | fonction | **partiel** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | prioa | — | — | stub : rend une constante, aucun appel système · programme .bas (sujet) |
| MOUSEY | fonction | **partiel** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | prioa | — | — | stub : rend une constante, aucun appel système · programme .bas (sujet) |
| MUL | non parsé | **non** | **oui** |  |  |  |  |  | — | new2026 | — | — | programme .bas (sujet) |
| OUT | fonction | **oui** | **partiel** |  |  |  | ✔ |  | — | — | — | .bas access.×6 | exerciée accessoirement |
| RECALL | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | — | win2026 | — | — | programme .bas (sujet) |
| SGET | fonction | **oui** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | aucune sonde, aucun test |
| SPUT | fonction | **oui** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | aucune sonde, aucun test |
| STE? | fonction | **partiel** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | prioa | — | — | stub : rend une constante, aucun appel système · programme .bas (sujet) |
| STRIG | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |
| SUB | non parsé | **non** | **oui** |  |  |  |  |  | — | new2026 | — | sonde access.×8, .bas access.×19 | programme .bas (sujet) |
| TAB | non parsé | **non** | **partiel** |  |  |  |  |  | — | — | — | .bas access.×1 | exerciée accessoirement |
| TT? | fonction | **partiel** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | prioa | — | — | stub : rend une constante, aucun appel système · programme .bas (sujet) |
| VAL? | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | prioa, win2026 | — | — | programme .bas (sujet) |
| W: | instruction | **partiel** | **oui** | ✔ |  |  |  |  | MANquant→VALUE×1 | — | W: par reference | — | forme acceptée mais sans effet (sonde MANquant/VALUE) · sonde d'écart (constate l'absence) |
| _C | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | prioa | — | — | programme .bas (sujet) |
| _DATA | fonction | **oui** | **non** |  |  |  | ✔ |  | — | — | — | — | aucune sonde, aucun test |
| _X | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | prioa | — | — | programme .bas (sujet) |
| _Y | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | prioa | — | — | programme .bas (sujet) |

## 2. Programme / éditeur

| Instruction | Rôle | Impl. | Testé | P | C | V | B | M | Sondes sujet (doc→obs) | Test .bas (sujet) | Sondes/sujets en écart | Note |
|---|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|---|---|---|---|
| ABSOLUTE | instruction | **oui** | **non** | ✔ | ✔ | ✔ |  |  | — | — | — | — | aucune sonde, aucun test |
| AUTO | instruction | **oui** | **non** | ✔ | ✔ | ✔ |  |  | — | — | — | — | aucune sonde, aucun test |
| CLEAR | instruction | **oui** | **non** | ✔ | ✔ | ✔ |  |  | — | — | — | — | aucune sonde, aucun test |
| CLR | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | DOIT-ECHOUER→PARSE×1 | new2026 | MAT a = CLR | .bas access.×1 | programme .bas (sujet) |
| DATA | instruction | **partiel** | **oui** | ✔ | ✔ |  |  |  | DOIT-ECHOUER→RUNTIME×1 · OK→OK×1 | datam | READ au-dela de DATA | — | sonde + valeur attendue |
| DEBUG | instruction | **oui** | **non** | ✔ | ✔ | ✔ |  |  | — | — | — | — | aucune sonde, aucun test |
| DEFBIT | instruction | **oui** | **non** | ✔ | ✔ | ✔ |  |  | — | — | — | — | aucune sonde, aucun test |
| DEFBYT | instruction | **oui** | **non** | ✔ | ✔ | ✔ |  |  | — | — | — | — | aucune sonde, aucun test |
| DEFDBL | instruction | **oui** | **non** | ✔ | ✔ | ✔ |  |  | — | — | — | — | aucune sonde, aucun test |
| DEFFILL | instruction | **partiel** | **non** | ✔ | ✔ |  |  |  | — | — | — | — | aucune sonde, aucun test |
| DEFFLT | instruction | **oui** | **non** | ✔ | ✔ | ✔ |  |  | — | — | — | — | aucune sonde, aucun test |
| DEFFN | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | — | defn | — | — | programme .bas (sujet) |
| DEFLINE | instruction | **partiel** | **non** | ✔ | ✔ |  |  |  | — | — | — | — | aucune sonde, aucun test |
| DEFLIST | non parsé | **non** | **non** |  |  |  |  |  | — | — | — | — | aucune sonde, aucun test |
| DEFMARK | instruction | **partiel** | **non** | ✔ |  |  |  |  | — | — | — | — | aucune sonde, aucun test |
| DEFMOUSE | instruction | **partiel** | **non** | ✔ |  |  |  |  | — | — | — | — | aucune sonde, aucun test |
| DEFNUM | instruction | **oui** | **non** | ✔ | ✔ | ✔ |  |  | — | — | — | — | aucune sonde, aucun test |
| DEFSTR | instruction | **oui** | **non** | ✔ | ✔ | ✔ |  |  | — | — | — | — | aucune sonde, aucun test |
| DEFTEXT | instruction | **partiel** | **non** | ✔ |  |  |  |  | — | — | — | — | aucune sonde, aucun test |
| DEFWRD | instruction | **oui** | **non** | ✔ | ✔ | ✔ |  |  | — | — | — | — | aucune sonde, aucun test |
| DELETE | ordre éditeur | **oui** | **oui** | ✔ | ✔ | ✔ |  | ✔ | OK→OK×1 | new2026 | — | — | sonde + valeur attendue |
| DUMP | instruction | **oui** | **non** | ✔ | ✔ | ✔ |  |  | — | — | — | — | aucune sonde, aucun test |
| INSERT | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ | ✔ | OK→OK×1 | new2026 | — | — | sonde + valeur attendue |
| LET | instruction | **oui** | **partiel** | ✔ | ✔ | ✔ |  |  | — | — | — | .bas access.×2 | exerciée accessoirement |
| LINE | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | OK→OK×6 | — | — | sonde access.×8, .bas access.×4, suite C×2 | sonde + valeur attendue |
| LIST | ordre éditeur | **oui** | **non** |  |  |  |  | ✔ | — | — | — | — | aucune sonde, aucun test |
| LLIST | instruction | **oui** | **non** | ✔ | ✔ | ✔ |  |  | — | — | — | — | aucune sonde, aucun test |
| LOAD | ordre éditeur | **oui** | **partiel** |  |  |  |  | ✔ | — | — | — | sonde access.×1, .bas access.×1 | exerciée accessoirement |
| LOCAL | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | — | fun | — | — | programme .bas (sujet) |
| MERGE | instruction | **partiel** | **partiel** | ✔ | ✔ | ✔ |  |  | STUB→OK×1 | — | — | — | sonde STUB · sonde sans valeur attendue |
| MONITOR | instruction | **oui** | **non** | ✔ | ✔ | ✔ |  |  | — | — | — | — | aucune sonde, aucun test |
| NEW | ordre éditeur | **oui** | **oui** | ✔ | ✔ | ✔ |  | ✔ | — | win2026 | — | — | programme .bas (sujet) |
| OPTION | instruction | **partiel** | **oui** | ✔ | ✔ |  |  |  | DOIT-ECHOUER→RUNTIME×1 · OK→OK×2 | arcom, bounds, new2026, win2026 | OPTION BASE 1 : indice 0 | — | 2 forme(s) OK, 1 en écart · sonde + valeur attendue |
| REM | instruction | **partiel** | **oui** | ✔ | ✔ |  |  |  | — | andnp, arrfill, bounds, chain | — | sonde access.×1, suite C×1 | programme .bas (sujet) |
| RENUM | ordre éditeur | **oui** | **non** | ✔ | ✔ | ✔ |  | ✔ | — | — | — | — | aucune sonde, aucun test |
| SAVE | ordre éditeur | **oui** | **non** |  |  |  |  | ✔ | — | — | — | sonde access.×1 | aucune sonde, aucun test |
| SIZE | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | fsfirst | — | — | programme .bas (sujet) |
| STORE | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | — | win2026 | — | .bas access.×1 | programme .bas (sujet) |
| TRACE, TRACE$ | non parsé | **non** | **partiel** |  |  |  |  |  | — | — | — | .bas access.×1 | exerciée accessoirement |
| TROFF | ordre éditeur | **oui** | **oui** | ✔ | ✔ | ✔ |  | ✔ | — | win2026 | — | — | programme .bas (sujet) |
| TRON | ordre éditeur | **oui** | **oui** | ✔ | ✔ | ✔ |  | ✔ | — | win2026 | — | — | programme .bas (sujet) |
| TYPE | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | prioa | — | — | programme .bas (sujet) |
| VAR | mot de syntaxe | **n/a** | **non** | ✔ |  |  |  |  | — | — | — | — | aucune sonde, aucun test |
| VARIAT | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | matcom, win2026 | — | — | programme .bas (sujet) |
| VOID | fonction | **partiel** | **partiel** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | .bas access.×1 | stub : rend une constante, aucun appel système · exerciée accessoirement |

## 3. Procédures / fonctions

| Instruction | Rôle | Impl. | Testé | P | C | V | B | M | Sondes sujet (doc→obs) | Test .bas (sujet) | Sondes/sujets en écart | Note |
|---|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|---|---|---|---|
| CALL | non parsé | **non** | **partiel** |  |  |  |  |  | — | — | — | .bas access.×3 | exerciée accessoirement |
| FN | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | — | defn, win2026 | — | — | programme .bas (sujet) |
| FUNCTION | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | — | if, proc, win2026 | — | .bas access.×1 | programme .bas (sujet) |
| INLINE | non parsé | **non** | **partiel** |  |  |  |  |  | — | — | — | .bas access.×1 | exerciée accessoirement |
| PROC | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | — | win2026 | — | — | programme .bas (sujet) |
| PROCEDURE | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | MANquant→VALUE×2 · OK→OK×1 | arcom, barec, datam, defn | L: par reference, W: par reference | .bas access.×1, suite C×1 | sonde en écart où le mot est sujet sans être le sujet de la sonde : cause non établie · sonde + valeur attendue |
| RCALL | fonction | **partiel** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | stub : rend une constante, aucun appel système · aucune sonde, aucun test |

## 4. Tableaux et MAT

| Instruction | Rôle | Impl. | Testé | P | C | V | B | M | Sondes sujet (doc→obs) | Test .bas (sujet) | Sondes/sujets en écart | Note |
|---|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|---|---|---|---|
| ARRAYFILL | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | — | arrfill | — | suite C×1 | programme .bas (sujet) |
| ARRPTR | instruction | **oui** | **non** | ✔ | ✔ | ✔ |  |  | — | — | — | — | aucune sonde, aucun test |
| DIM | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | ?→-×1 · DOIT-ECHOUER→PARSE×1 · DOIT-ECHOUER→RUNTIME×10 · MANquant→PARSE×1 · MANquant→RUNTIME×1 · OK→OK×32 · VAUX-FAUX→VALUE×1 | arcom, arrfill, bounds, new2026 | CONTRL stmt, MAT ABS (valeur), MAT XCPY | — | sonde + valeur attendue |
| ERASE | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | — | arcom, bounds | — | — | programme .bas (sujet) |
| MAT | instruction | **partiel** | **oui** | ✔ | ✔ | ✔ |  |  | DOIT-ECHOUER→PARSE×1 · DOIT-ECHOUER→RUNTIME×5 · MANquant→RUNTIME×1 · OK→OK×15 · VAUX-FAUX→VALUE×1 | new2026 | MAT ABS (valeur), MAT XCPY, MAT a = 3 * a() | suite C×1 | sonde VAUX-FAUX (valeur fausse) · sonde + valeur attendue |
| QSORT | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | OK→OK×2 | bounds, new2026 | — | — | sonde + valeur attendue |
| SSORT | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | OK→OK×1 | bounds, new2026 | — | — | sonde + valeur attendue |
| SWAP | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | OK→OK×1 | swap | — | — | sonde + valeur attendue |

## 5. Opérateurs

| Instruction | Rôle | Impl. | Testé | P | C | V | B | M | Sondes sujet (doc→obs) | Test .bas (sujet) | Sondes/sujets en écart | Note |
|---|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|---|---|---|---|
| AND | opérateur | **oui** | **oui** | ✔ |  |  |  |  | — | andnp | — | sonde access.×4, .bas access.×12 | programme .bas (sujet) |
| DIV | opérateur | **oui** | **partiel** | ✔ |  |  |  |  | — | — | — | .bas access.×1 | exerciée accessoirement |
| EQV | opérateur | **oui** | **oui** | ✔ |  |  |  |  | — | andnp | — | .bas access.×1 | programme .bas (sujet) |
| IMP | opérateur | **oui** | **oui** | ✔ |  |  |  |  | — | andnp | — | .bas access.×1 | programme .bas (sujet) |
| MOD | opérateur | **oui** | **oui** | ✔ |  |  |  |  | — | andnp | — | .bas access.×3 | programme .bas (sujet) |
| NOT | opérateur | **oui** | **oui** | ✔ |  |  |  |  | — | andnp, matcom, oper, prioa | — | .bas access.×3, suite C×1 | programme .bas (sujet) |
| OR | opérateur | **oui** | **oui** | ✔ |  |  |  |  | — | andnp | — | sonde access.×9, .bas access.×12 | programme .bas (sujet) |
| XOR | opérateur | **oui** | **oui** | ✔ |  |  |  |  | — | andnp | — | .bas access.×1 | programme .bas (sujet) |

## 6. Maths

| Instruction | Rôle | Impl. | Testé | P | C | V | B | M | Sondes sujet (doc→obs) | Test .bas (sujet) | Sondes/sujets en écart | Note |
|---|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|---|---|---|---|
| ABS | fonction | **partiel** | **oui** | ✔ | ✔ | ✔ | ✔ |  | VAUX-FAUX→VALUE×1 | matcom, types | MAT ABS (valeur) | — | sonde VAUX-FAUX (valeur fausse) · programme .bas (sujet) |
| ACOS | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | matcom | — | — | programme .bas (sujet) |
| ASIN | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | matcom | — | — | programme .bas (sujet) |
| ATN, ATAN | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | matcom | — | — | programme .bas (sujet) |
| CEIL | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | OK→OK×1 | — | — | — | sonde + valeur attendue |
| CFLOAT | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | matcom | — | — | programme .bas (sujet) |
| COMBIN | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | matcom, win2026 | — | — | programme .bas (sujet) |
| COS | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | matcom | — | — | programme .bas (sujet) |
| COSH | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | matcom, mathyp | — | — | programme .bas (sujet) |
| COSQ | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | matcom | — | — | programme .bas (sujet) |
| DEG | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | matcom | — | — | programme .bas (sujet) |
| EVEN | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | matcom | — | .bas access.×1 | programme .bas (sujet) |
| EXP | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | matcom | — | — | programme .bas (sujet) |
| FACT | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | matcom | — | — | programme .bas (sujet) |
| FIX | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | matcom | — | — | programme .bas (sujet) |
| FLOAT, DOUBLE | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | prioa | — | .bas access.×1 | programme .bas (sujet) |
| FRAC | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | matcom | — | — | programme .bas (sujet) |
| INFOW | instruction | **oui** | **non** | ✔ | ✔ | ✔ |  |  | — | — | — | — | aucune sonde, aucun test |
| INT | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | matcom | — | sonde access.×105, .bas access.×31 | programme .bas (sujet) |
| LOG | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | matcom | — | — | programme .bas (sujet) |
| LOG10 | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | matcom | — | — | programme .bas (sujet) |
| MAX | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | matcom | — | .bas access.×1 | programme .bas (sujet) |
| MIN | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | matcom | — | — | programme .bas (sujet) |
| ODD | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | matcom | — | — | programme .bas (sujet) |
| PI | fonction | **oui** | **partiel** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | sonde access.×1, suite C×1 | exerciée accessoirement |
| PRED | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | matcom | — | — | programme .bas (sujet) |
| RAD | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | matcom | — | — | programme .bas (sujet) |
| RAND, RANDOM | fonction | **oui** | **partiel** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | .bas access.×2, suite C×1 | exerciée accessoirement |
| RANDOMIZE | fonction | **partiel** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | prioa | — | — | stub : rend une constante, aucun appel système · programme .bas (sujet) |
| RND | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | matcom, prioa | — | — | programme .bas (sujet) |
| ROUND | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | matcom | — | .bas access.×1 | programme .bas (sujet) |
| SGN | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | matcom | — | — | programme .bas (sujet) |
| SIN | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | matcom | — | sonde access.×1 | programme .bas (sujet) |
| SINH | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | matcom, mathyp | — | — | programme .bas (sujet) |
| SINQ | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | matcom | — | — | programme .bas (sujet) |
| SQR | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | matcom | — | — | programme .bas (sujet) |
| SUCC | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | matcom | — | — | programme .bas (sujet) |
| TAN | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | matcom | — | — | programme .bas (sujet) |
| TANH | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | matcom, mathyp | — | — | programme .bas (sujet) |
| TRUNC | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | matcom | — | — | programme .bas (sujet) |

## 7. Conversion / types

| Instruction | Rôle | Impl. | Testé | P | C | V | B | M | Sondes sujet (doc→obs) | Test .bas (sujet) | Sondes/sujets en écart | Note |
|---|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|---|---|---|---|
| BIN, BIN$ | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | strbi | — | sonde access.×1, .bas access.×2 | programme .bas (sujet) |
| BYTE | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | prioa, types | — | — | programme .bas (sujet) |
| CHR, CHR$ | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | strbi | — | — | programme .bas (sujet) |
| CINT | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | OK→OK×1 | — | — | — | sonde + valeur attendue |
| CVD, CVD$ | fonction | **oui** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | aucune sonde, aucun test |
| CVF, CVF$ | fonction | **oui** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | aucune sonde, aucun test |
| CVI, CVI$ | fonction | **oui** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | aucune sonde, aucun test |
| CVL, CVL$ | fonction | **oui** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | aucune sonde, aucun test |
| CVS, CVS$ | fonction | **oui** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | aucune sonde, aucun test |
| DEC | non parsé | **non** | **non** |  |  |  |  |  | — | — | — | — | aucune sonde, aucun test |
| FALSE | fonction | **partiel** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | appeq | — | .bas access.×2, suite C×2 | stub : rend une constante, aucun appel système · programme .bas (sujet) |
| HEX, HEX$ | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | strbi | — | — | programme .bas (sujet) |
| LONG | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | prioa, types | — | .bas access.×2 | programme .bas (sujet) |
| MKD, MKD$ | fonction | **oui** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | aucune sonde, aucun test |
| MKF, MKF$ | fonction | **oui** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | aucune sonde, aucun test |
| MKI, MKI$ | fonction | **oui** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | aucune sonde, aucun test |
| MKL, MKL$ | fonction | **oui** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | aucune sonde, aucun test |
| MKS, MKS$ | fonction | **oui** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | aucune sonde, aucun test |
| OCT, OCT$ | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | strbi | — | — | programme .bas (sujet) |
| SINGLE | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | prioa | — | .bas access.×1 | programme .bas (sujet) |
| STR, STR$ | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | arrfill, bounds, fsfirst, poly | — | .bas access.×1 | programme .bas (sujet) |
| TRUE | fonction | **partiel** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | appeq | — | .bas access.×2, suite C×2 | stub : rend une constante, aucun appel système · programme .bas (sujet) |
| VAL | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | strbi | — | .bas access.×4 | programme .bas (sujet) |
| WORD | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | prioa, types | — | — | programme .bas (sujet) |

## 8. Chaînes

| Instruction | Rôle | Impl. | Testé | P | C | V | B | M | Sondes sujet (doc→obs) | Test .bas (sujet) | Sondes/sujets en écart | Note |
|---|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|---|---|---|---|
| ACHAR | instruction | **oui** | **partiel** | ✔ | ✔ | ✔ |  |  | OK→OK×1 | — | — | — | sonde sans valeur attendue |
| ASC | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | strbi | — | — | programme .bas (sujet) |
| ERR, ERR$ | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | onerror | — | sonde access.×1, .bas access.×2, suite C×1 | programme .bas (sujet) |
| INKEY, INKEY$ | fonction | **oui** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | aucune sonde, aucun test |
| INP? | fonction | **oui** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | aucune sonde, aucun test |
| INPMID, INPMID$ | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | prioa | — | — | programme .bas (sujet) |
| INSTR | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | strbi | — | — | programme .bas (sujet) |
| LCASE, LCASE$ | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | strbi, strop, win2026 | — | — | programme .bas (sujet) |
| LEFT, LEFT$ | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | strbi, strop | — | — | programme .bas (sujet) |
| LEN | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | OK→OK×1 | new2026, prioa, strbi, strop | — | — | sonde + valeur attendue |
| LOWER, LOWER$ | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | win2026 | — | .bas access.×1 | programme .bas (sujet) |
| LSET | fonction | **partiel** | **oui** | ✔ | ✔ | ✔ | ✔ |  | OK→OK×7 · PARTIEL→RUNTIME×1 | new2026 | LSET | — | sonde PARTIEL · sonde + valeur attendue |
| MID, MID$ | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | strbi, strop | — | .bas access.×1 | programme .bas (sujet) |
| RIGHT, RIGHT$ | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | strbi, strop | — | — | programme .bas (sujet) |
| RINSTR | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | strbi | — | — | programme .bas (sujet) |
| RSET | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | OK→OK×1 | new2026 | — | — | sonde + valeur attendue |
| SPACE, SPACE$ | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | strbi | — | — | programme .bas (sujet) |
| SPC | non parsé | **non** | **non** |  |  |  |  |  | — | — | — | — | aucune sonde, aucun test |
| STRING, STRING$ | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | strbi | — | .bas access.×1 | programme .bas (sujet) |
| TRIM, TRIM$ | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | strbi, strop | — | — | programme .bas (sujet) |
| UCASE, UCASE$ | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | new2026 | — | — | programme .bas (sujet) |
| UPPER, UPPER$ | fonction | **oui** | **oui** | ✔ | ✔ | ✔ | ✔ |  | — | fsfirst, strbi, strop, win2026 | — | — | programme .bas (sujet) |

## 9. Bits

| Instruction | Rôle | Impl. | Testé | P | C | V | B | M | Sondes sujet (doc→obs) | Test .bas (sujet) | Sondes/sujets en écart | Note |
|---|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|---|---|---|---|
| BCHG | fonction | **oui** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | aucune sonde, aucun test |
| BCLR | fonction | **oui** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | aucune sonde, aucun test |
| BSET | fonction | **oui** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | aucune sonde, aucun test |
| BTST | fonction | **oui** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | aucune sonde, aucun test |
| MSHRINK | instruction | **oui** | **oui** | ✔ | ✔ | ✔ |  |  | — | win2026 | — | — | programme .bas (sujet) |
| ROL | fonction | **oui** | **partiel** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | .bas access.×2 | exerciée accessoirement |
| ROR | fonction | **oui** | **partiel** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | sonde access.×3, .bas access.×4 | exerciée accessoirement |
| SHL | fonction | **oui** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | aucune sonde, aucun test |
| SHR | fonction | **oui** | **non** | ✔ | ✔ | ✔ | ✔ |  | — | — | — | — | aucune sonde, aucun test |