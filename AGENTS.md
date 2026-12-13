# PhoenixBasic — GFA Basic 3.5 Emulator (C89)

> Interpréteur GFA Basic 3.5 pour Atari ST, écrit en C ANSI (C89).

## Architecture

Arborescence **réelle** (les répertoires ci-dessous sont frères de `runtime/`, ils ne sont **pas** dedans — cf. `INCLUDES` du Makefile) :

```
src/
 ├── main.c         (REPL, éditeur de lignes, exécution d'un fichier .bas)
 ├── lexer/         (token.h, keywords.c/h, lexer.c/h)
 ├── parser/        (ast.c/h, parser.c/h — LL(1) récursif)
 ├── codegen/       (codegen.c/h — AST → bytecode)
 ├── runtime/       (runtime.c/h — VM à pile, call stack, erreurs)
 │    ├── vm_builtin.c   (opcode OP_CALL_BUILTIN : fonctions intégrées)
 │    ├── vm_statement.c (opcodes instructions : PRINT, fichiers, gfx, MAT…)
 │    ├── vm_internal.h  (contrat VM_ADV/VM_RET0 entre modules VM)
 │    ├── vmem.c/h       (mémoire virtuelle 68k — PEEK/POKE ; adresse
│    │                  masquée sur 1 Mo, jamais pointeur hôte — D24)
│    └── shel_env.c/h   (environnement shell hôte — SHEL_FIND/READ/GET/PUT)
 ├── memory/        (memory.c — symboles, tableaux, DATA)
 ├── builtins/      (gfamath.c/h, strings.c/h, matrix.c/h, bit_ops.c/h)
 ├── io/            (files.c/h)
 ├── events/        (events.c/h — ON ERROR ; timers EVERY/AFTER armés mais
 │                   dispatchés : le GOSUB est joué par la boucle VM)
 ├── sound/         (sound.c/h — BEEP, SOUND)
 ├── tos/           (tos.c/h — GEMDOS, BIOS, XBIOS)
 ├── graphics/      (gfx.c/h — framebuffer ANSI, sans SDL2)
 └── utils/         (os_layer.c/h — abstraction fichiers, console, temps)
build/  (objets .o, dépendances .d)
tests/  (test_*.c, test_*.bas, fatal_stop.bas = fixture de test_fatal.c)
```

> 📕 **Source de référence du comportement GFA : le « GFA-BASIC 3.5 Interpreter
> Reference » (ST Format, août 1991), texte intégral
> <http://freddo.chez.com/GfaBasic/GFABASIC.TXT>.** Le `cahier-des-charges-gfabasic.md`
> donne les signatures, ce manuel donne la **sémantique**. `make probe` verrouille la
> vérité **mesurée** ; seul ce texte garde la vérité **attendue**, et les deux ne se
> remplacent pas. Faute de l'avoir consulté, **D1** a vécu un jour entier sur deux
> affirmations fausses : une « forme GFA `BGET #n, var` » qui n'existe pas (le manuel ne
> connait que `BGET #i,adr,cnt`, déjà implémentée) et un décalage d'octet qui n'existait
> pas non plus. Avant de corriger : **reproduire**. Avant de reproduire : **citer** — et
> une reproduction qu'on n'a pas vue échouer n'est pas une reproduction (celle de D1
> employait `OPEN "f" FOR BINARY AS #1`, forme que cet interpréteur ne connait pas).

> ⚠️ **Convention de stockage des tableaux — à connaître avant toute retouche sur
> `MAT` ou sur l’accès à indices.** Le VM (`OP_ARRAY_LOAD`/`OP_ARRAY_STORE`,
> `src/runtime/runtime.c`) range le **premier indice le plus vite** ; `mat_offset()`
> de `src/builtins/matrix.c` doit employer **la même** convention. Elles divergeaient
> (dernier indice le plus vite côté `MAT`) : chaque vue était cohérente avec elle-
> même, et un programme qui écrivait `a(0,1)=2` puis faisait `MAT PRINT a()` lisait la
> **transposée** de ce qu’il avait écrit, sans un message — défaut **D17**, corrigé le
> 2026-10-23. Leçon générale : quand deux couches affichent le même tableau, la sonde
> doit **franchir les deux vues sur la même case** ; aucune des deux ne peut
> autodetecter un désaccord d’ordre.
>
> **Le garde-fou mécanique est `tests/test_rt.c` → `test_matrix_layout`** : il écrit par
> la vue `a(r,c)` et relit par la vue MAT. Il a fallu une opération **non invariante par
> permutation** — une copie (`MAT CPY`) lit et écrit avec la MEME convention, donc elle
> reste correcte même quand les deux vues sont d’accord entre elles et fausses vis-à-vis
> du VM ; une première version du test, bâtie sur `CPY`, a laissé passer une transposée
> réinjectée. C’est `MAT ONE` sur 2×3 qui attrape la régression (vérifié). La fonction
> morte `gfa_var_array_get_element` portait d’ailleurs la formule inverse : alignée le
> 2026-10-23 pour qu’il n’existe plus qu’une convention en tête.

> ⚠️ Un mot-clé **absent de la table de `keywords.c`** n'est jamais lexé : le `case`
> correspondant du parser et du runtime devient du **code mort** et l'expression rend
> `0` sans erreur (`{"CEIL", TOK_CEIL_TOK}` a manqué pendant des mois — défaut
> **D10** de `PLAN.md`, corrigé le 2026-10-23). **`make lint`**
> (`tools/check_keywords.py`, intégré à `make test-all` et à la CI) bloque désormais
> tout `TOK_*` câblé dans `parser.c`/`vm_builtin.c` sans entrée dans la table : on
> n’ajoute pas une exception à `ALLOWLIST` sans une raison écrite.

## Règles C89 Strictes

- **Commentaires** : `/* */` uniquement, pas de `//`
- **Déclarations** : toutes les variables en début de bloc `{`
- **Pas de VLA** (variable-length arrays)
- **Pas de `alloca`** — `malloc`/`free` uniquement
- **Fonctions** : prototype obligatoire avant usage
- **Types mixtes** : pas de déclarations après des instructions
- **Inline** : pas de `inline` (C89 ne le supporte pas)
- **For** : pas de `for (int i = 0; ...)` — déclarer `i` avant
- **// comments** interdits même dans les .h

## Conventions de nommage

| Élément | Règle | Exemple |
|---------|-------|---------|
| Types (typedef struct) | PascalCase | `ParserState`, `GfaVarType` |
| Fonctions publiques | snake_case | `parse_expression()`, `lex_next_token()` |
| Fonctions statiques | snake_case | `match_keyword()`, `emit_bytecode()` |
| Macros | UPPER_CASE | `MAX_TOKEN_LEN`, `OP_ADD` |
| Constantes enum | TOK_UPPER_CASE | `TOK_IF`, `OP_ADD` |
| Variables | snake_case | `current_token`, `program_counter` |

## Compilation

```bash
make          # Compile tout
make app      # Compile l'émulateur
make test-all # Toutes les suites : 451 assertions C + 36 programmes BASIC (100 %)
make test-os  # Test os_layer uniquement
make test-rt  # Test runtime uniquement
make test-lexer  # Test lexer uniquement
make test-parser # Test parser uniquement
make test-tos-gfx # Tests TOS + graphique
make test-print   # Mise en forme PRINT (points-virgules, virgules, zones 16 colonnes)
make test-fatal   # Semantique FATAL (arret sans ON ERROR, code retour non nul)
make test-bas    # Programmes BASIC uniquement

# Sous Windows, `make` n'est pas sur le PATH : utiliser `mingw32-make`
# (ex. `export PATH=/c/Apps/mingw64/bin:$PATH && mingw32-make test-all`).

# Sonde « documentation vs binaire » : un mini-programme .bas par fonction GFA,
# chacun portant l'affirmation de PLAN.md (OK / MANquant / STUB / PARTIEL / CRASH /
# DOIT-ECHOUER / VAUX-FAUX, statut POLLUTION pour les emissions parasites).
# Exit 1 des que le document et l'executable divergent,
# dans un sens comme dans l'autre (forme annoncee cassee ET forme reparee non
# documentee). Etape BLOQUANTE de la CI.
make probe        # ou : python tools/probe_features.py — 169 sondes
make probe-md     # tableau Markdown pour PLAN.md
make lint         # ou : python tools/check_keywords.py — 549 tokens (classe D10)

# Suites C + .bas rejouees sous AddressSanitizer + UBSan. La cible detecte
# l'absence de libasan/libubsan chez gcc et se REPLIE SUR CLANG (runtime en
# DLL, detection active par compilation d'un tick) ; sans ni l'un ni l'autre
# elle rend 1 avec la commande d'installation au lieu de simuler un succes.
# Job CI `windows-asan` : BLOQUANT depuis le 2026-12-13 (sa premiere sortie a
# devoile l'UAF de OP_INSERT_ELEM et les ecrans repliees de gfx_ellipse —
# cause racine de D26 — pendant que la suite ordinaire etait verte).
make test-san

make clean    # Nettoie build/
```

## Exécution

```bash
./build/gfabasic                    # Mode interactif (REPL)
./build/gfabasic demo_cplt.bas  # Exécute un fichier .bas
./build/gfabasic tests/test_if.bas  # Exécute les tests
```

## Tests

- **Tests C** dans `tests/test_*.c` — macro `TEST_ASSERT` maison, sans framework
  externe. Sept suites : `test_os` (102 assertions), `test_rt` (208),
  `test_lex` (54), `test_par` (23), `test_gfx` (45), `test_print` (13),
  `test_fatal` (6). Chaque suite rend `Resultat : n/n` : **le nombre
  d'assertions se lit a l'execution**, pas dans le source (un meme appel de
  macro dans une boucle compte plusieurs fois, et un `grep` de lignes compte
  aussi les `#define`)
- **Tests BASIC** dans `tests/test_*.bas` — programmes .bas avec PRINT. Double
  oracle : code retour 0 **et** absence des marqueurs `KO` / `FAIL` / `ECHEC` dans
  la sortie (sinon une branche d'erreur muette passerait)
- État : `make test-all` = **lint** + **451 assertions C exécutées** (somme des `n/n`
  des 7 suites) + **36 programmes BASIC** (`tests/test_*.bas`), 100 % verts
  (revérifié 2026-12-13). `tests/fatal_stop.bas` est une fixture de `test_fatal.c`,
  **pas** un test de la boucle `.bas` : il explique le « 33 » que portaient
  autrefois ce fichier et `PLAN.md`
- La sonde sait **injecter l'entrée standard** (7ᵉ élément du tuple de sonde) :
  `INPUT`, `LINE INPUT`, `INPUT #` et `LINE INPUT #` sont donc prouvés par
  exécution. `CONIN` y échappe : il lit le clavier console, pas stdin
- ⚠️ Deux fausses alertes relevées pendant l’audit, toutes deux nées d’un test mal
  écrit : « `INPUT #1, x, w$` ne marche pas » était faux (mon `OPEN` était bancal —
  la syntaxe est `OPEN "I", #1, f$`), et `LINE INPUT #` lit bien la ligne brute,
  virgules comprises. Écrire la sonde AVANT d’affirmer le défaut : c’est elle qui
  décide, pas la lecture du source.
- **Sémantique des tableaux (depuis le 2026-10-19)** : `DIM a(n)` couvre les
  indices `base..n` **inclus** (`OPTION BASE 0` → `0..n`, `OPTION BASE 1` → `1..n`) ;
  tout indice hors bornes lève l'**erreur GFA 16** en lecture et en écriture ;
  `DIM?` rend la **borne déclarée** (`DIM a(7)` → `"7"`), pas le nombre de cases.
  Toute nouvelle sonde ou test BASIC sur les tableaux doit suivre cette convention.
- ⚠️ **Suite verte ≠ interpréteur correct** : `tools/probe_features.py` révèle les
  defauts non couverts par les tests (`MAT CLR/ONE/CON/ABS`, `FIELD` multi-champs,
  `BGET`/`BPUT`…) → table « Defauts connus » de `PLAN.md`
- Tests BASIC à exécuter avec `./build/gfabasic tests/test_*.bas`

## Bytecode (VM à pile)

Les opcodes sont définis dans `src/runtime/runtime.h` et forment un bytecode
postfixé (notation polonaise inversée). La VM évalue tout sur une pile.

Exemples : `OP_ADD` dépile deux valeurs et empile le résultat.
`OP_PRINT` dépile une valeur et l'affiche. `OP_JMP` saute à une adresse.

## Variables GFA

| Suffixe | Type | Enum |
|---------|------|------|
| (aucun) | Float (double) | `GFA_VAR_FLOAT` |
| $ | String | `GFA_VAR_STRING` |
| % | Long (int32) | `GFA_VAR_LONG` |
| & | Word (int16) | `GFA_VAR_WORD` |
| \| | Byte (uint8) | `GFA_VAR_BYTE` |
| ! | Bool | `GFA_VAR_BOOL` |
