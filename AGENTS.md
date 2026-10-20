# PhoenixBasic — GFA Basic 3.5 Emulator (C89)

> Interpréteur GFA Basic 3.5 pour Atari ST, écrit en C ANSI (C89).

## Architecture

```
main.c ──┬── lexer/    (token.h, keywords.c/h, lexer.c/h)
         ├── parser/   (ast.c/h, parser.c/h — LL(1) récursif)
         ├── codegen/  (codegen.c/h — AST → bytecode)
         └── runtime/  (runtime.c/h — VM à pile, call stack, erreurs)
              ├── vm_builtin.c   (opcode OP_CALL_BUILTIN : fonctions intégrées)
              ├── vm_statement.c (opcodes instructions : PRINT, fichiers, gfx, MAT…)
              ├── vm_internal.h  (contrat VM_ADV/VM_RET0 entre modules VM)
              ├── vmem.c         (mémoire virtuelle 68k — PEEK/POKE)
              ├── memory/   (memory.c — symboles, tableaux, DATA)
              ├── builtins/ (gfamath.c/h, strings.c/h, matrix.c/h)
              ├── io/       (files.c/h)
              ├── events/   (events.c/h — EVERY, AFTER, ON ERROR)
              ├── sound/    (sound.c/h — BEEP, SOUND)
              ├── tos/      (tos.c/h — GEMDOS, BIOS, XBIOS)
              └── graphics/ (gfx.c/h — framebuffer ANSI, sans SDL2)
 utils/os_layer (os_layer.c/h — abstraction fichiers, console, temps)
 build/          (objets .o)
 tests/          (test_*.c, test_*.bas)
```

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
make test-all # Tous les tests : 325 assertions C + 33 programmes BASIC (100 %)
make test-os  # Test os_layer uniquement
make test-rt  # Test runtime uniquement
make test-lexer  # Test lexer uniquement
make test-parser # Test parser uniquement
make test-bas    # Programmes BASIC uniquement

# Sous Windows, `make` n'est pas sur le PATH : utiliser `mingw32-make`
# (ex. `export PATH=/c/Apps/mingw64/bin:$PATH && mingw32-make test-all`).

# Sonde « documentation vs binaire » : un mini-programme .bas par fonction GFA,
# chacun portant l'affirmation de PLAN.md (OK / MANquant / STUB / PARTIEL / CRASH /
# DOIT-ECHOUER / VAUX-FAUX). Exit 1 des que le document et l'executable divergent,
# dans un sens comme dans l'autre (forme annoncee cassee ET forme reparee non
# documentee). Etape BLOQUANTE de la CI.
make probe        # ou : python tools/probe_features.py
make probe-md     # tableau Markdown pour PLAN.md

# Suite .bas rejouee sous AddressSanitizer + UBSan. La cible detecte l'absence de
# libasan/libubsan (cas d'un MinGW-w64 nu) et rend 1 avec la commande d'installation
# au lieu de simuler un succes : job CI `windows-asan`, non bloquant pour l'instant.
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

- **Tests C** dans `tests/test_*.c` — macro `TEST_ASSERT` maison, sans framework externe
- **Tests BASIC** dans `tests/test_*.bas` — programmes .bas avec PRINT. Double
  oracle : code retour 0 **et** absence des marqueurs `KO` / `FAIL` / `ECHEC` dans
  la sortie (sinon une branche d'erreur muette passerait)
- État : `make test-all` = 325 assertions C (320 `TEST_ASSERT` + 5
  `TEST_ASSERT_INT_EQ`) + 33 programmes BASIC, 100 % verts (vérifié 2026-10-19,
  base `5b1f4f6` + corrections D7/D8/D9)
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
