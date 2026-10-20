# Plan & État — PhoenixBasic

> **Document de référence pour l'état d'avancement.** `TODO.md` n'est qu'un pointeur
> vers ce fichier ; `README.md` ne fait qu'en résumer la ligne éditoriale.
> Si un désaccord apparaît entre les trois, **c'est ce fichier qui fait foi**,
> et en dessous de lui : le code, puis la sortie de `make test-all`.
>
> Dernière vérification : **2026-10-20**, MinGW-w64 (`gcc -ansi -pedantic-errors`),
> base `ded6fab` — contient donc les corrections **D7 / D8 / D9** (`c8ab8a1`) et la
> première passe de réécriture de ce document (`922a9b3`).
> Toutes les lignes « ✅ vérifié » ci-dessous résultent d'une **exécution réelle**
> (voir [Méthode de vérification](#méthode-de-vérification)), pas d'une lecture de code.

---

## Vue d'ensemble

```
mingw32-make test-all      →  exit 0   (325 assertions C + 33 programmes .bas)
python tools/probe_features.py → exit 0   (86 sondes, 0 écart doc/binaire)
```

PhoenixBasic est un interpréteur **GFA Basic 3.5** (BASIC historique de l'Atari ST)
en **C89 strict sans dépendance externe** : tokenisation → parsing LL(1) → AST →
codegen → bytecode (137 opcodes) → VM à pile. Double cible : hôte Windows/POSIX
et **Atari ST M68K** (`GFABASIC.PRG` via `Makefile.atari`).

| Priorité | Reste | Nature du reste |
|----------|-------|-----------------|
| ✅ Fait | — | Flux, procédures, maths, chaînes, bits, MAT (hors 2 formes), tableaux, graphismes ANSI, TOS partiel, vmem, FSFIRST, CHAIN/SYSTEM/EXEC |
| ✅ A — quick wins | 0/22 | terminé |
| 🟠 B — moyen | **5 items** | `BITBLT`, `VSETCOLOR`, `BOUNDARY`, `ARECT`, `DRAW(q)` — tokens présents, parser absent |
| 🔴 Défauts | **6 bugs ouverts** | les 3 défauts de **sécurité mémoire** (AV systématique des polygones, absence de contrôle des bornes, tri non déterministe) sont **corrigés le 2026-10-19** et tenus par `tests/test_poly.bas` / `tests/test_bounds.bas` — voir [Défauts connus](#défauts-connus) |
| 🟢 C — lourd | **7 items** | AES, VDI/CONTRL, fichiers random, `W:`/`L:`, `SHEL_*`, `MERGE`, TOS étendu |

> **Sûreté mémoire (2026-10-19)** : `DIM a(n)` couvre désormais `0..n` inclus
> (GFA), tout indice hors bornes lève l'**erreur 16** en lecture comme en écriture,
> et les instructions de polygones ne provoquent plus de violation d'accès. Avant
> cette correction, `make test-all` était vert pendant que `z(5) = 99` écrivait hors
> du bloc alloué et que `DIM q(4) : QSORT q(), 0, 4` rendait un tableau faux. Le
> chantier **ASan/UBSan** est désormais ouvert (il aurait été faux positifs avant).

---

## Méthode de vérification

Un seul document « foi » n'a de valeur que s'il est **revérifiable mécaniquement**.

```bash
# 1. Suite complète (assertions C + programmes .bas)
mingw32-make test-all            # sous MSYS2 ; make test-all sur Unix

# 2. Sonde de couverture réelle : un mini-programme .bas par fonction GFA.
#    Chaque sonde porte l'affirmation de la documentation — OK / MANquant / STUB /
#    PARTIEL / CRASH / DOIT-ECHOUER / VAUX-FAUX (« s'exécute mais rend une valeur
#    fausse », le seul mode qui voie ADD/MUL/ABS de MAT) — et vérifie que le
#    comportement observé est BIEN celui qui est documenté.
#    -> exit 0 si documentation et exécutable sont cohérents, exit 1 sinon.
mingw32-make probe                                # ou : python tools/probe_features.py
mingw32-make probe-md                             # tableau prêt à coller dans ce fichier

# 3. Même suite .bas rejouée sous AddressSanitizer + UndefinedBehaviorSanitizer.
#    Refuse de simuler un succès : sans libasan/libubsan dans la chaîne d'outils
#    (cas d'un MinGW-w64 nu, donc de ce poste de développement), la cible rend 1
#    avec la commande d'installation au lieu de faire semblant de tester.
mingw32-make test-san
```

**État 2026-10-20 : 94 sondes, 94 cohérentes, 0 écart → exit 0.** La sonde est
**bloquante** en CI (job `windows-mingw`, étape `make probe`) : une fonction annoncée
qui cesserait de se comporter comme l'annonce ce document fait échouer la construction.
Les écarts assumés d'hier (écriture et lecture hors bornes acceptées en silence) ont
été fermés par la correction **D8**, pas en changeant le document.

Les 8 sondes ajoutées le 2026-10-20 portent toutes sur `MAT` et **imposent une valeur
de sortie** : c'est ce qui manquait pour voir `MAT a = b() + a()` rendre `5` au lieu
de `7`. Une sonde sans valeur attendue ne regarde que le code retour — et le code
retour était 0.

Règles d'écriture de ce document :

1. Une ligne passe en ✅ **seulement** si la sonde ou un test l'exécute sans erreur
   **et** si sa valeur de sortie est conforme. « Le code lit le case » n'est pas un ✅.
2. Les signatures sont notées entre parenthèses quand elles diffèrent du vrai GFA
   (ex. `ALINE(4 args)` : la couleur GFA n'est pas acceptée).
3. La date en tête doit être changée à chaque exécution de la sonde.

> Pièges connus de la sonde — à respecter dans tout programme .bas de test :
> **pas de lignes numérotées** (étiquettes nommées uniquement), **pas de `:`**
> séparateur, et un handler `ON ERROR … GOTO lbl` doit être **échappé par un `GOTO`**
> sinon la chute linéaire rejoue le handler.

---

## ✅ Implémenté et vérifié

### Contrôle de flux
IF/THEN/ELSE/ENDIF (inline + multi-lignes), FOR/NEXT/STEP/**DOWNTO**, WHILE/WEND,
REPEAT/UNTIL, DO/LOOP [WHILE|UNTIL], EXIT IF, SELECT/CASE/ENDSELECT, GOTO/GOSUB/RETURN,
ON n GOTO/GOSUB, STOP, END, QUIT [n] — `tests/test_flow.bas`, `test_if.bas`, `test_ongto.bas`.

### Procédures et fonctions
PROCEDURE/FUNCTION, RETURN expr, ENDFUNC, LOCAL, VAR (par référence), DEFFN/FN,
récursion, **appels sans parenthèses** (`maProc 3, 7` — `tests/test_barec.bas`, 6/6).

### Tableaux
DIM, OPTION BASE 0/1, ERASE, ARRAYFILL, DIM?, SWAP,
**QSORT / SSORT / INSERT / DELETE** — valeurs vérifiées à l'exécution :
`QSORT` tri correct, `DELETE d(1)` → `1 3 0`, `INSERT e(1), 9` → `1 9 2`.
**Bornes (corrigé 2026-10-19)** : `DIM a(n)` couvre `base..n` inclus — 0..4 pour
`OPTION BASE 0`, 1..3 pour `OPTION BASE 1` —, tout indice hors bornes lève l'erreur
16 en lecture et en écriture, et `DIM?` rend la borne déclarée (`DIM a(7)` → `"7"`,
`DIM b(2,4)` → `"2,4"`). Régression : `tests/test_bounds.bas`.

### Opérateurs
`+ - * / ^ = <> < > <= >= ==` (approx.) `AND OR XOR NOT EQV IMP MOD DIV &` (concat) `~` (NOT bit) — `test_oper.bas`, `test_arcom.bas`.

### Maths (35) / Chaînes (28) / Bits (8)
Conforme `README.md` ; `test_mathyp.bas`, `test_strbi.bas`, `test_strop.bas`.

### PRINT / entrée console
PRINT, PRINT #, PRINT AT, PRINT USING, PRINT zones 16 colonnes (`test_print.c` 13/13),
INPUT, INPUT #, LINE INPUT [#], INKEY$, CLS, LOCATE, PAUSE, DELAY, WAIT.

### Fichiers
OPEN/CLOSE (I/O/R/A/U), OPENW/CLOSEW, PRINT#/INPUT#, KILL, MKDIR, FILES, EXIST,
DIR$, DFREE, FSFIRST/FSNEXT/FNAME/FATTR — `tests/test_file.bas`, `test_fsfirst.bas`.
**BLOAD/BSAVE** : aller-retour vmem vérifié (`BSAVE "f",1000,1010` → `POKE 0` → `BLOAD` → `PEEK(1000)=65` ✅).
> `BGET`/`BPUT` : forme **`BGET #n, addr, count`** (vmem), pas la forme GFA
> `BGET #n, var` — et aller-retour décalé d'un octet. Voir **D1**.

### Mémoire
vmem 68k big-endian : PEEK/POKE/DPEEK/DPOKE/LPEEK/LPOKE/SPOKE/SDPOKE/SLPOKE,
`BYTE{}/CARD{}/WORD{}/LONG{}/SINGLE{}/DOUBLE{}`, HIMEM, DATA/READ/RESTORE, MALLOC (partiel).

### Graphismes (framebuffer ANSI, pas de SDL2)

| Instruction | Signature acceptée | Statut |
|---|---|---|
| `COLOR`, `WINDOW` | — | ✅ |
| `LINE`, `BOX`, `PBOX`, `CIRCLE`, `PCIRCLE` | — | ✅ |
| `PLOT x,y` · `POINT(x,y)` · `PTST(x,y)` | 2 / 1 / 1 | ✅ |
| `DRAW "prog$"` (tortue) | 1 | ✅ |
| `ALINE x1,y1,x2,y2` | **4** (pas la couleur) | ✅ |
| `HLINE x1,x2,y` | 3 | ✅ |
| `RBOX x1,y1,dx,dy` · `PRBOX` | **4** (relatif, pas « coins arrondis ») | ✅ |
| `PELLIPSE x,y,rx,ry,…` | 6 | ✅ |
| `SETDRAW mode,style,pattern,color` | 4 | ✅ |
| `FILL x,y[,lim]` | 2–3 | ✅ |
| `CLIP x1,y1,x2,y2` · `ACLIP` | **4** (`ACLIP` ne prend pas de tableau) | ✅ |
| `TEXT x,y,s$` · `ATEXT` · `ACHAR` | 3 | ✅ |
| `POLYLINE`/`POLYFILL`/`POLYMARK`/`APOLY`/`CURVE` | `n, pts&()` | ✅ corrigé 2026-10-19 (**D7**) — tracé vérifié par `POINT(x,y)` dans `tests/test_poly.bas` ; reste : forme « points sur la pile » non parsée (**D7'**) |
| `SETCOLOR n, val` | **2** (pas `r,g,b`) | ✅ |
| `MODE n`, `HARDCOPY` | 1 / 0 | ✅ (HARDCOPY sans effet) |
| `GET x1,y1,x2,y2,buf$` · `PUT x,y,buf$` | 5 / 3 (buffer **chaîne**) | ✅ |
| `MOUSE/MOUSEX/MOUSEY/MOUSEK/SETMOUSE` | — | ✅ (valeurs d'hôte) |

### Son, événements, erreurs
BEEP, SOUND, WAVE ; EVERY, AFTER ; ON ERROR/ERROR/ERR/**RESUME NEXT**/FATAL
(`tests/test_onerror.bas`, `test_fatal.c` 6/6 : FATAL arrête **sans** appeler ON ERROR,
code retour non nul) ; TRON/TROFF.

### Système / TOS
`GEMDOS()`, `BIOS()`, `XBIOS()`, `VDISYS()` câblés au codegen ; ~15 GEMDOS réels ;
SYSTEM/EXEC (`os_system`) ; **CHAIN** (hook `gfa_runtime_set_chain_fn`, `test_chain.bas`) ;
`SHEL_ENVRN` (vraie variable d'environnement) ; TIMER/DATE$/TIME$/SETTIME (SETTIME
vérifié : `SETTIME "12:00:00",…` → `TIME$ = 12:00:00`), CONIN, KEY/ON KEY.

### REPL / éditeur
LIST indentée, EDIT au curseur, INSERT, DELETE, LOAD/SAVE, RUN, NEW, CLS,
majusculation des mots-clés à la saisie.

---

## 🟠 Priorité B — reste 5 items

Tokens présents dans `keywords.c`, **aucun handler d'instruction dans `parser.c`**
→ erreur de parse (`tok=530 UNKNOWN`). Chacun demande : handler parser + émission
codegen + case runtime (les primitives `gfx_*` correspondantes existent déjà pour
la plupart dans `src/graphics/gfx.h`).

| # | Instruction | Travail | Primitive gfx |
|---|-------------|---------|---------------|
| B-1 | `BITBLT sx,sy,w,h TO dx,dy` | parser (forme `TO`) + codegen | `gfx_capture` + `gfx_restore` (déjà là) |
| B-2 | `VSETCOLOR n, val` | alias de `SETCOLOR` : 1 ligne dans le dispatch parser | `gfx_color_reg` (déjà là) |
| B-3 | `ARECT x1,y1,x2,y2` | rectangle absolu (homologue `BOX`) | `gfx_box` / `gfx_fill_box` |
| B-4 | `BOUNDARY x1,y1,x2,y2` | zone de remplissage pour `FILL` | à créer (`gfx_boundary`) |
| B-5 | `DRAW(q)` (forme fonction : position/angle du curseur tortue) | `parse_primary` + case builtin | état tortue déjà dans `gfx.c` |

**Effort estimé : ~1 jour.** C'est le dernier lot « BASIC », rien de structurel.

Ordre conseillé : B-2 ( trivialement l'alias ) → B-3 → B-5 → B-1 → B-4.

---

## Défauts connus

### Corrigés le 2026-10-19 — tenus par test de régression

C'étaient des **bugs de sûreté mémoire** : `make test-all` était vert pendant que
l'interpréteur écrivait hors de ses allocations. Chacun a désormais son programme
`.bas` de régression **et** ses sondes.

| ID | Symptôme d'origine | Cause racine (constatée dans le code) | Correction | Régression |
|----|--------------------|----------------------------------------|------------|------------|
| **D7** | `POLYLINE` / `POLYFILL` / `POLYMARK` / `APOLY` / `CURVE` en forme `n, pts&()` → **violation d'accès `0xC0000005` systématique**, même avec un tableau correctement initialisé, même avec `n = 0` | `codegen.c` émettait `cg_emit_ptr(ctx, OP_POLY_GFX, av)`, puis écrivait le **mode** dans `ctx->bc->code[idx].operand.int_val` : **le même champ de l'union `operand`** que `ptr_val`. Le pointeur était donc remplacé par `0..3` et la VM déréférençait `0x00000002`. | mode déplacé dans `operand2.index2` (helper `cg_set_poly_mode()`), relu via `has_operand2` ; le runtime contrôle l'extension sur les **données** du tableau au lieu de `total_elements` | `tests/test_poly.bas` (oracle réel `POINT(x,y)`), 5 sondes B-ok + 5 sondes d'erreur |
| **D8** | **Aucun contrôle des bornes de tableau** : `DIM z(2) : z(5) = 99` accepté et se relit ; `z(9)` rend la mémoire voisine (`1.1e+26`, `4.85e-28`) | `runtime.c` : le contrôle d'indice de `OP_ARRAY_LOAD`/`OP_ARRAY_STORE` était conditionné par `arr_base != 0` → **jamais appliqué avec la base 0, celle par défaut**. Et `DIM a(n)` allouait `n` cases alors que GFA couvre `0..n`. | contrôle **toujours actif** → `GFA_ERR_ARRAY_INDEX_TOO_LARGE` (**erreur 16**) en lecture comme en écriture ; conversion étendue→nombre de cases au `DIM` et à la recréation suivant `ERASE` ; `OPTION BASE 1` appliqué à **tous** les modes d'accès (avant : seuls `arr[i-1]` et le `DIM` connaissaient la base, donc `a(0)` relisait `a(n)`) ; `DIM?` rend la borne déclarée (`extent + base - 1`) | `tests/test_bounds.bas` (10 cas), sondes `D8` |
| **D9** | `DIM e(3) : SSORT e(), 0, 3` → **résultat non déterministe** : tri partiel (`1\|3\|4\|2`) ou **abort `0xC0000409`** selon l'état du tas | conséquence directe de D8 : `hi = n-1` sur un tableau de `n-1` cases, `gfa_array_quicksort`/`gfa_array_shellsort` lisaient hors allocation | résolu par D8 : la plage demandée tient dans le tableau | `tests/test_bounds.bas` (QSORT et SSORT sur `DIM` « juste ») |

Trois erreurs du cahier 11.2 sont appliquées aux instructions de polygones : **27**
(plus de 128 points — l'ancien code plafonnait à 32 puis tronçonnait en silence, ce
qui dessinait un polygone faux sans prévenir), **28** (tableau à plusieurs
dimensions) et **29** (`2*n` supérieur au nombre de cases), auxquelles s'ajoutent
**15** (variable non dimensionnée) et **20** (division par zéro dans la boucle
d'initialisation : `DIM t(0) : ERASE t` écrivait un élément hors allocation).

**Deux faux positifs refermés** — c'est la documentation qui était fausse, pas le code :

- `DIM?` : la première sonde écrivait `n = DIM?("z")` et concluait à un défaut.
  Cette syntaxe n'existe pas en GFA ; la forme réelle, `d$ = DIM?(a)` (argument =
  variable tableau, résultat = chaîne des bornes déclarées), **fonctionne** :
  `DIM z(4)` → `"4"`, `DIM m(1,2)` → `"1,2"`.
- `ARECT` : oubli dans la liste « non implémentées » du `README.md`, depuis ajoutée.

### Ouverts

À traiter **avant** d'ajouter de nouvelles surfaces : chacun est un écart silencieux
entre le programme GFA de l'utilisateur et son exécution.

| ID | Symptôme | Reproduction | Cause / piste | Impact |
|----|----------|--------------|---------------|--------|
| **D1** | `BGET`/`BPUT` : (a) refuse la syntaxe GFA `BGET #n, var` ; (b) aller-retour décalé d'un octet (`PEEK` → `0 66` au lieu de `65 66`) | `POKE 2000,65 : POKE 2001,66 : BPUT #1,2000,2` puis `BGET #1,2000,2` | `parser.c:1740/1759` exige 3 enfants (`chan, addr, count`) ; le runtime ne restitue pas `count` octets alignés sur `addr` | **Élevé** : le `README` annonce BGET/BPUT implémentés |
| **D2** | `FIELD #1, 4 AS A$, 4 AS B$` (multi-champs) → erreur de parse | 2 champs | `parser.c:345` ne consomme **qu'un** champ (taille + nom), pas de liste | **Élevé** : tout programme à enregistrements est bloqué |
| **D3** | Round-trip random I/O perd les données : `FIELD #1,4 AS A$ : A$="ABCD" : PUT #1` puis `GET #1` → `A$` vide | sonde `FIELD` | `gfa_put_channel`/`gfa_get_channel` n'écrivent ni ne lisent le buffer champ dans la variable | **Élevé** (cf. C5) |
| **D4** | `MAT XCPY(a(),1,1,2)` et `MAT a = NEG(a())` → *Runtime error 15* | sondes | mots-clés lexiqués (`keywords.c:668/671`) mais pas de chemin AST→opcode | Moyen |
| **D5** | `RESUME` nu dans un handler non échappé : rejoue l'instruction fautive en boucle (puis `0xC0000005`) | `ON ERROR GOTO h : ERROR 7 : h: : RESUME` (sans `GOTO` d'échappement) | `OP_RESUME` (`vm_statement.c`) n'assainit ni `resume_ip` ni le re-trap ; pas de garde anti-récursion d'erreur. `RESUME NEXT` **fonctionne** (`tests/test_onerror.bas`) | Moyen |
| **D6** | `W:`/`L:` non reconnus en argument de `OPEN`, et le typage `W:`/`L:` d'un paramètre n'a **aucun effet** (`W:incw(x)` avec `v = v + 1` laisse `x = 5`) | sonde `OPEN W:` ; C7 | Parser : modes d'accès absents ; call frames non typés | **Élevé** : E/S directes et passage typé |
| **D7'** | `POLYLINE`/`POLYFILL`/`APOLY`/`CURVE` n'acceptent **que** la forme `n, pts&()` ; `POLYLINE 2, 10,10,20,20` n'est pas parsé | sonde `POLYLINE pts sur pile` | La forme « points sur la pile » n'est émise que par la traduction interne de `HLINE` | **Faible** : résidu de D7 ; la forme des programmes GFA courants fonctionne |
| **D8'** | **`MAT` est loin d'être complet**, alors que ce document annonçait « fait : SET/CLR/ONE/CPY/…/PRINT ». Audit exécuté forme par forme le 2026-10-20 : **4 formes justes sur 16** (`SET`, `CPY`, `TRANS`, `PRINT`), **5 formes qui s'exécutent en rendant une valeur fausse** (`ADD`, `SUB`, `MUL`, `ABS`, `DET`), **7 formes refusées** (`CLR`, `ONE`, `CON`, `IDENTITY`, `NEG`, `3*a()`, `READ`) | 16 sondes `MAT` dans `tools/probe_features.py`, dont 9 avec valeur attendue | Table détaillée et cause identifiée : la section « **D8' en détail : `MAT` forme par forme** », plus bas dans ce document | **Élevé** : c'était le seul domaine « calcul matriciel » revendiqué à tort comme terminé |

### D8' en détail : `MAT` forme par forme

Audit du 2026-10-20. Chaque ligne a été **exécutée** avec `DIM a(1,1)` / `DIM b(1,1)`
— **2×2** depuis la correction D8, `OPTION BASE 0` — et la valeur est imprimée case par
case. La colonne « attendu » est celle du vrai GFA 3.5, pas une cible maison.

| Forme | Obtenu | Attendu (GFA) | Verdict |
|---|---|---|---|
| `MAT a = 2` | `2 2 2 2` | `2 2 2 2` | ✅ |
| `MAT b() = a()` | `3 3 3 3` | `3 3 3 3` | ✅ |
| `MAT b() = TRANS(a())` avec a = 1,2 / 3,4 | `1 3 2 4` | `1 3 2 4` | ✅ |
| `MAT PRINT a()` | `7 7 7 7` | idem | ✅ |
| `MAT a = b() + a()` (a=2, b=5) | `5 5 5 5` | `7 7 7 7` | ❌ valeur fausse |
| `MAT a = a() - b()` (a=5, b=2) | `-2 -2 -2 -2` | `3 3 3 3` | ❌ valeur fausse |
| `MAT a = b() * a()` (a=2, b=3) | `0 0 0 0` | `6 6 6 6` | ❌ valeur fausse |
| `MAT a = ABS(a())` (a=-3) | `0 0 0 0` | `3 3 3 3` | ❌ valeur fausse |
| `DET(a())` avec a = 1,2 / 3,4 | `0` | `-2` | ❌ valeur fausse |
| `MAT a = CLR` | erreur de parse | `0 0 0 0` | ❌ refusé |
| `MAT a = ONE` / `CON` / `IDENTITY(2)` | Runtime error 15 | 1 / 1..4 / I | ❌ refusé |
| `MAT a = NEG(a())` / `MAT XCPY(a(),1,1,2)` | Runtime error 15 | −3 / échange | ❌ refusé (= **D4**) |
| `MAT a = 3 * a()` | Runtime error 16 | `6 6 6 6` | ❌ refusé |
| `MAT READ a()` | Runtime error 34 | lit DATA | ❌ refusé |

**Cause mesurée — deux défauts distincts.**

1. **Le second opérande des expressions n'arrive pas à l'opération.** `b() + a()`
   rend `b()` (5), `a() - b()` rend `-b()` (−2), `b() * a()` et `ABS(a())` rendent `0` :
   quatre valeurs fausses, un seul pattern, celui d'un opérande lu dans une matrice
   vide. Le contrat du VM est pourtant explicite : pour `OP_MAT_ADD`/`SUB`/`MUL`
   (`src/runtime/vm_statement.c:1939-1947`), les deux sources sont des **noms de
   tableau**, `src1` porté par `operand2.index2` et `src2` **dé-pilé comme une
   chaîne**. Si ce qui est sur la pile n'est pas ce nom, `src2` reste `NULL` et
   l'opération porte sur une matrice de zéros — sans erreur.
   Ce n'est **pas** l'arithmétique qui est fausse : `matrix.c:175` calcule bien
   `mat_get(a,…) + mat_get(b,…)`. Et `CPY`/`TRANS`, qui ne composent pas deux
   opérandes, fonctionnent. Le point à instruire est donc le **câblage émis par
   codegen** (`src/codegen/codegen.c:1108-1117`), pas `matrix.c`.
2. **Toute matrice créée par `MAT` est en base 0** (`src/builtins/matrix.c:90`,
   `v->value.arr.base = 0`), alors que la variable `DIM`ée peut être en
   `OPTION BASE 1`. Une forme qui recrée le tableau de résultat (`CPY`, `TRANS`, les
   expressions) écrit donc dans un tableau dont les bornes ne correspondent plus à la
   déclaration — d'où l'erreur 16 de la sonde « MAT sous OPTION BASE 1 », et le
   `3 * a()` refusé.
3. **`DET` est un défaut distinct** : appelé en expression (`PRINT DET(a())`), il ne
   rend pas le déterminant de `1,2 / 3,4` (qui vaut `-2`) mais `0`. Il passe par le
   chemin « scalaire » (`x = MAT DET(a)`, `codegen.c:1241`), donc ni l'une ni l'autre
   des deux causes précédentes : à instruire à part.

**Ce que la correction D8 a changé (et ce qu'elle n'a pas cassé).** Comparaison
exécutée le 2026-10-20 entre le binaire construit sur `5b1f4f6` (avant D8) et celui
sur `c8ab8a1` (après), même batterie `MAT` en `OPTION BASE 1` :

| Forme | Avant D8 | Après D8 |
|---|---|---|
| `SET`, `CPY` (première case) | corrects | corrects |
| `CPY`, `ADD`, `SUB`, `MUL`, `TRANS` — lecture des cases 2..4 | **mémoire voisine** (`-5,13e-30…`) | **Runtime error 16** |
| `MAT a = 3 * a()` | `0 0 0 0` en silence | Runtime error 16 |

Aucune forme juste n'a été perdue : D8 a transformé une corruption silencieuse en
refus visible. Un programme qui lisait la mémoire voisine ne rendait pas un résultat
correct, il rendait un résultat aléatoire. Cette table est ici pour que personne ne
rejoue la correction des tableaux en croyant réparer `MAT`.

**Ordre de réparation proposé** : câbler le nom du second opérande dans codegen (fait
basculer `ADD`, `SUB`, `MUL`, `ABS` d'un coup) → faire hériter `base` du tableau source
à la création de matrice → setteurs `CLR`/`ONE`/`CON`/`IDENTITY` → `DET` → `READ`.
Les sondes correspondantes passent alors de `VAUX-FAUX` / `DOIT-ECHOUER` à `OK` :
**la sonde refuse l'écart dans les deux sens**, une forme réparée et non documentée
fait échouer `make probe` exactement comme une forme cassée annoncée faite.

## 🟢 Priorité C — 7 items lourds

| # | Domaine | État réel vérifié | Reste |
|---|---------|-------------------|-------|
| **C1** | **GEM AES** (~45 fonctions) | ⏳ stubs : les appels **ne plantent pas** mais retournent des valeurs factices (`APPL_INIT()`→1, `WIND_OPEN(7,…)`→7 = 1er argument). Aucun arbre `OBJECT`, aucun événement | Backend Fenêtre/GRAF/AES complet. **Décision produit requise** : PhoenixBasic supporte-t-il les fenêtres GEM, ou reste-t-il console + framebuffer ANSI ? À trancher avant d'écrire une ligne |
| **C2** | `ON MENU …` (6 variantes) | ⏳ parsé, sans effet | Dépend de C1 |
| **C3** | **VDI** (`CONTRL`, `INTIN/INTOUT/PTSIN/PTSOUT`, `V_*`) | ⏳ `INTIN/PTSIN/WORK_OUT` retournent 0 ; `CONTRL` inutilisable en position d'instruction (`tok=266`) | Interface VDI sur tableaux de paramètres + backend `gfx` |
| **C4** | **MAT** | ⚠️ Audit **terminé** le 2026-10-20 (16 formes exécutées, table dans **D8'**) : `SET`/`CPY`/`TRANS`/`PRINT` ✅ ; `ADD`/`SUB`/`MUL`/`ABS`/`DET` exécutés mais **faux** ; `CLR`/`ONE`/`CON`/`IDENTITY`/`NEG`/scalaire/`READ` refusés. `INV`/`RANG`/`NORM`/`INPUT` n'ont toujours **aucune** sonde et ne doivent pas être considérés comme faits | D8' d'abord : une seule correction de câblage d'opérande fait basculer `ADD`/`SUB`/`MUL`/`ABS` ensemble ; puis **D4** (`XCPY`, `NEG`), puis sondes `INV`/`RANG`/`NORM`/`INPUT` |
| **C5** | **Fichiers random** `FIELD`/`GET#`/`PUT#`/`LSET`/`RSET` | ⏳ parse mono-champ seulement, round-trip vide, `LSET`/`RSET` = simple affectation sans padding | Record I/O layer (buffer par canal + découpage champs) → voir **D2/D3** |
| **C6** | **Shell / processus** | ✅ `SYSTEM`, `EXEC`, `CHAIN` (testé) ; ✅ `SHEL_ENVRN`. ⏳ `SHEL_READ`/`SHEL_WRITE`/`SHEL_GET`/`SHEL_PUT` retournent 0, `SHEL_FIND` retourne 1, `MERGE` est **no-op silencieux** (`parser.c:834`) | `SHEL_READ` (cmdline hôte), `SHEL_WRITE`, `MERGE` (sémantique sans table de lignes à définir) |
| **C7** | **`W:` / `L:`** (passage typé par référence) | ❌ **parsé mais sans effet** : `W:incw(x)` avec `v = v + 1` laisse `x = 5` | AST + call frames : encapsuler l'argument en word/long partagé |
| **C8** | **TOS** (GEMDOS/BIOS/XBIOS étendu) | ✅ ~15 GEMDOS réels, `GEMDOS()/BIOS()/XBIOS()` émis. ⏳ ~50 fonctions → `-32` (EINVFN) | `Fgetdta/Fsetdta/Fsfirst/Fsnext`, XBIOS `Setscreen/Setpalette`, `Pexec` (optionnel) |

---

## Fichiers à toucher par priorité

| Fichier | À faire | C |
|---|---|---|
| `src/runtime/vm_statement.c` | garde `OP_RESUME` (**D5**), `MAT CLR/ONE/CON/ABS` (**D8'**) | AES/VDI |
| `src/io/files.c` + `src/runtime/vm_statement.c` | alignement `BGET`/`BPUT` (**D1**), buffer champs random I/O (**D3**) | — |
| `src/parser/parser.c` | syntaxe GFA `BGET #n, var` (**D1**), `FIELD` multi-champs (**D2**), `MAT XCPY`/`NEG`/`CLR` (**D4**, **D8'**), scalaire `MAT a = 3*a()` (**D8'**) | `CONTRL`, `SHEL_*`, `MERGE`, `W:`/`L:` (**D6**) |
| `src/codegen/codegen.c` | câbler le **nom du second opérande** des expressions `MAT` (`codegen.c:1108-1117`, **D8'**), handlers `BITBLT`/`VSETCOLOR`/`ARECT`/`BOUNDARY`/`DRAW(q)` (B-1…B-5) | champs AES/VDI, call frames typés |
| `src/runtime/vm_builtin.c` | `DRAW(q)` (B-5) | AES/VDI/SHEL |
| `src/graphics/gfx.c/h` | `gfx_boundary` (B-4), capture/restaure pour `BITBLT` (B-1) | backend VDI |
| `tools/probe_features.py` | sondes B-1…B-5 ; une sonde `MAT` pour `INV`/`RANG`/`NORM`/`INPUT` | AES/VDI sémantiques |
| `src/builtins/matrix.c` | faire hériter `base` du tableau source à la création de matrice (`matrix.c:90`, **D8'**), instruire `DET` | setteurs `CLR`/`ONE`/`CON` |
| `tests/` | `test_gfxadv.bas`, `test_mat.bas` (valeurs) | `test_random.bas`, `test_aes.bas` |

**Déjà faits le 2026-10-19** (ne pas refaire) : `src/runtime/runtime.c`
(contrôle d'indice permanent, erreur 16), `src/codegen/codegen.c` (`cg_set_poly_mode`,
extent `n+1` au `DIM`), `src/runtime/vm_statement.c` (`OP_POLY_GFX` relu dans
`operand2`, erreurs 15/27/28/29, `OP_DIM` après `ERASE`, `DIM?` en bornes déclarées),
`tests/test_bounds.bas`, `tests/test_poly.bas`.

---

## Outillage, CI et fins de ligne

Le projet ne contient pas que de l'interpréteur : ce qui rend l'état ci-dessus
revérifiable fait aussi partie du produit.

| Élément | État | Rôle |
|---|---|---|
| `.gitattributes` | ✅ ajouté le 2026-10-20 (`ded6fab`) | LF dans l'index **et** dans l'arbre de travail, CRLF seulement pour `.bat`/`.cmd`/`.PRJ` (les trois `.bat` du dépôt utilisent des étiquettes + `GOTO`, cas où `cmd.exe` est sensible au LF). Aucun blob n'a bougé : le dépôt était déjà 100 % LF, seules les copies de travail étaient en CRLF. |
| `-MMD -MP` (`DEPFLAGS`) | ✅ | Les dépendances d'en-têtes sont générées par le compilateur. Avant : toute règle objet dépendait de `$(wildcard src/*/*.h)`, donc toucher `gfx.h` recompilait les 19 modules ; aujourd'hui 5, et `runtime.h` 8. Variable séparée de `CFLAGS` parce que la CI passe `CFLAGS=...` en ligne de commande, ce qui annule tout `+=` du Makefile. |
| `make probe` / `make probe-md` | ✅ | Enveloppe de `tools/probe_features.py` (construit l'exécutable avant). |
| `make test-san` | ✅ écrit, ⚠️ **inexécutable sur ce poste** | Suite `.bas` rejouée sous ASan + UBSan, via `APP_RUN` (même boucle, même double oracle). La chaîne d'outils locale — MinGW-w64 GCC 16.1 — **ne fournit ni `libasan` ni `libubsan`** (`ld: cannot find -lasan`) : la cible le détecte avec `-print-file-name` et rend 1 avec `pacman -S mingw-w64-x86_64-libasan mingw-w64-x86_64-libubsan`, au lieu d'un succès muet. |
| `APP_RUN` | ✅ | Binaire exécuté par les recettes de test ; `test-san` le remplace par la version instrumentée, donc les deux modes partagent exactement le même oracle. |
| CI `windows-mingw` | ✅ 3 étapes | Suite complète, puis `CFLAGS=…-Werror`, puis **`make probe` en bloquant**. |
| CI `windows-asan` | ✅ ajouté, **`continue-on-error: true`** | Installe `libasan`/`libubsan` (que le poste de développement n'a pas) et lance `make test-san`. Non bloquant **volontairement** : sa sortie n'a jamais été observée, et l'interpréteur a encore des comportements à inventorier (`MAT`, D8'). **À rendre bloquant à la première sortie propre**, puis supprimer `continue-on-error`. |
| CI `linux-c89` | ✅ | C89 pedantique `-Werror` sur le noyau ; `src/utils/os_layer.c` exclu (sa branche non-`_WIN32` est celle de GEMDOS Atari, pas POSIX). Le domaine `__unix__` manque : c'est ce qui débloquerait une suite complète sous Linux, valgrind, ASan et la couverture. |

Deux limites à ne pas oublier :

- **`test-san` n'a jamais tourné.** Tant que ce n'est pas le cas, « la sûreté mémoire
  est corrigée » veut dire : les trois défauts connus (D7/D8/D9) sont corrigés et
  tenus par test, **pas** qu'il n'en reste plus aucun.
- La sonde compte le comportement **observable**. Elle ne voit pas une erreur de
  calcul dans un sous-système qu'elle n'exécute pas : d'où l'obligation, pour toute
  nouvelle ligne ✅, de donner une valeur attendue.

---

## Recommandations

1. **Sûreté mémoire : faite le 2026-10-19** (D7, D8, D9) — voir la table « Corrigés ».
   Deux conséquences, toutes deux réglées le 2026-10-20 :
   - la sonde rend **exit 0** et est **branchée en CI bloquante** (étape `make probe`
     du job `windows-mingw`) ;
   - une cible `make test-san` (ASan + UBSan) existe et tourne dans son propre job CI.
     **Elle n'a encore jamais produit de sortie** : le poste de développement n'a pas
     `libasan`. Première action utile de ce chantier : l'exécuter une fois sur une
     machine qui a les bibliothèques, et décider de la rendre bloquante.
2. **Écarts sémantiques ensuite : D8' → D1 → D2 → D3 → D5 → D4.** Une instruction
   acceptée qui ne fait pas ce qu'elle promet (`MAT a = b() + a()` qui rend `5` au lieu
   de `7`) est plus grave qu'une instruction refusée. Les sondes de `MAT` sont écrites
   (16 formes, 9 avec valeur attendue) : **le premier travail est maintenant le code**,
   et il tient en deux corrections — relier l'opérande des expressions, faire hériter
   `base` dans `mat_create_array()`. Voir la section « **D8' en détail** » plus bas.
3. **Puis B-1…B-5** (~1 jour) : la Priorité B est alors **fermée** et le BASIC
   « console + graphique ANSI » complet.
4. **Trancher la question AES (C1)** avant tout développement : c'est un produit
   différent (boucle d'événements, fenêtres, ressources `.RSC`) du REPL console.
   Tant que la décision n'est pas prise, C1/C2/C3 restent gelés.
5. **Discipline de la sonde** — c'est ce qui a menti entre août et octobre 2026 :
   une ligne ✅ exige une sonde qui **compare une valeur**, pas seulement « ça ne
   plante pas ». Les sondes `MAT` sans `expect` de ce fichier sont exactement le
   piège qui a produit la fausse couverture C4.
