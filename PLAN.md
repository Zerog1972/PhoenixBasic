# Plan & État — PhoenixBasic

> **Document de référence pour l'état d'avancement.** `TODO.md` n'est qu'un pointeur
> vers ce fichier ; `README.md` ne fait qu'en résumer la ligne éditoriale.
> Si un désaccord apparaît entre les trois, **c'est ce fichier qui fait foi**,
> et en dessous de lui : le code, puis la sortie de `make test-all`.
>
> Dernière vérification : **2026-10-19**, MinGW-w64 (`gcc -ansi -pedantic-errors`),
> base `5b1f4f6` + corrections **D7 / D8 / D9** non encore committées.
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

# 2. Sonde de couverture réelle : 86 mini-programmes .bas, un par fonction GFA.
#    Chaque sonde porte l'affirmation de la documentation (OK / MANquant / STUB /
#    PARTIEL / CRASH / DOIT-ECHOUER) et la sonde vérifie que le comportement
#    observé est BIEN celui qui est documenté.
#    -> exit 0 si documentation et exécutable sont cohérents, exit 1 sinon.
python tools/probe_features.py                    # table lisible
python tools/probe_features.py --markdown         # prêt à coller dans ce fichier
```

**État 2026-10-19 : 86 sondes, 86 cohérentes, 0 écart → exit 0.** La sonde peut donc
être **bloquante** en CI : toute fonction annoncée qui cesserait de se comporter
comme l'annonce ce document fait désormais échouer la construction. Les écarts
assumés d'hier (`écriture/lecture hors bornes` acceptés silencieusement) ont été
fermés par la correction **D8**, non en changeant le document.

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
| **D8'** | **`MAT` est loin d'être complet**, alors que ce document annonçait « fait : SET/CLR/ONE/CPY/…/PRINT ». Réalité exécutée le 2026-10-19 : `MAT a = 2` (SET) ✅, `MAT b() = a()` (CPY) ✅, `MAT PRINT a()` ✅ ; `MAT a = CLR` → **erreur de parse** ; `MAT a = ONE`, `MAT a = CON`, `MAT m = CON(2,2)` → **Runtime error 15** ; `MAT a = ABS(a())` s'exécute mais **rend `0`** au lieu de la valeur absolue | `DIM a(1,1) : MAT a = CLR` (et les autres lignes ci-dessus), sondes `D11`/`D8'` | Setteurs `CLR`/`ONE`/`CON` non câblés ; `ABS` écrit dans un buffer non relié à la variable | **Élevé** : c'était le seul domaine « calcul matriciel » revendiqué à tort comme terminé |

## 🟢 Priorité C — 7 items lourds

| # | Domaine | État réel vérifié | Reste |
|---|---------|-------------------|-------|
| **C1** | **GEM AES** (~45 fonctions) | ⏳ stubs : les appels **ne plantent pas** mais retournent des valeurs factices (`APPL_INIT()`→1, `WIND_OPEN(7,…)`→7 = 1er argument). Aucun arbre `OBJECT`, aucun événement | Backend Fenêtre/GRAF/AES complet. **Décision produit requise** : PhoenixBasic supporte-t-il les fenêtres GEM, ou reste-t-il console + framebuffer ANSI ? À trancher avant d'écrire une ligne |
| **C2** | `ON MENU …` (6 variantes) | ⏳ parsé, sans effet | Dépend de C1 |
| **C3** | **VDI** (`CONTRL`, `INTIN/INTOUT/PTSIN/PTSOUT`, `V_*`) | ⏳ `INTIN/PTSIN/WORK_OUT` retournent 0 ; `CONTRL` inutilisable en position d'instruction (`tok=266`) | Interface VDI sur tableaux de paramètres + backend `gfx` |
| **C4** | **MAT** | ⚠️ **à ré-auditer forme par forme** : seuls `MAT a = <constante>`, `MAT b() = a()` et `MAT PRINT a()` sont vérifiés fonctionnels. `CLR`, `ONE`, `CON` sont refusés, `ABS` rend une valeur fausse → **D8'**. Les formes mathématiques (`ADD`/`SUB`/`MUL`/`TRANS`/`INV`/`DET`/`RANG`/`NORM`/`READ`/`INPUT`) héritées de l'ancien plan n'ont **aucune sonde** : elles ne doivent pas être considérées comme faites | D8' (`CLR`/`ONE`/`CON`/`ABS`), **D4** (`XCPY`, `NEG`), puis une sonde par forme |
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
| `src/parser/parser.c` | syntaxe GFA `BGET #n, var` (**D1**), `FIELD` multi-champs (**D2**), `MAT XCPY`/`NEG` (**D4**) | `CONTRL`, `SHEL_*`, `MERGE`, `W:`/`L:` (**D6**) |
| `src/codegen/codegen.c` | handlers `BITBLT`/`VSETCOLOR`/`ARECT`/`BOUNDARY`/`DRAW(q)` (B-1…B-5) | champs AES/VDI, call frames typés |
| `src/runtime/vm_builtin.c` | `DRAW(q)` (B-5) | AES/VDI/SHEL |
| `src/graphics/gfx.c/h` | `gfx_boundary` (B-4), capture/restaure pour `BITBLT` (B-1) | backend VDI |
| `tools/probe_features.py` | sondes B-1…B-5, une sonde **avec valeur attendue** par forme `MAT` | AES/VDI sémantiques |
| `tests/` | `test_gfxadv.bas`, `test_mat.bas` (valeurs) | `test_random.bas`, `test_aes.bas` |

**Déjà faits le 2026-10-19** (ne pas refaire) : `src/runtime/runtime.c`
(contrôle d'indice permanent, erreur 16), `src/codegen/codegen.c` (`cg_set_poly_mode`,
extent `n+1` au `DIM`), `src/runtime/vm_statement.c` (`OP_POLY_GFX` relu dans
`operand2`, erreurs 15/27/28/29, `OP_DIM` après `ERASE`, `DIM?` en bornes déclarées),
`tests/test_bounds.bas`, `tests/test_poly.bas`.

---

## Recommandations

1. **Sûreté mémoire : faite le 2026-10-19** (D7, D8, D9) — voir la table « Corrigés ».
   Deux conséquences immédiates :
   - la sonde `python tools/probe_features.py` rend **exit 0** : à brancher en CI
     **bloquante** (plus besoin de `continue-on-error`) ;
   - un build `-fsanitize=address,undefined` devient exploitable, ce qui était faux
     positifs avant. C'est aussi le prérequis du domaine `__unix__` d'`os_layer.c`
     (CI Linux + valgrind + couverture), voir `README.md`. Ajouter une cible
     `make test-san` fait partie du lot.
2. **Écarts sémantiques ensuite : D8' → D1 → D2 → D3 → D5 → D4.** Une instruction
   acceptée qui ne fait pas ce qu'elle promet (`MAT ABS` qui rend `0`) est plus grave
   qu'une instruction refusée ; `D8'` est premier parce que `MAT` était revendiqué
   « terminé » et que ses formes mathématiques (`ADD`/`MUL`/`INV`/`DET`…) n'ont
   aucune sonde : **le premier travail est d'écrire les sondes, pas le code**.
3. **Puis B-1…B-5** (~1 jour) : la Priorité B est alors **fermée** et le BASIC
   « console + graphique ANSI » complet.
4. **Trancher la question AES (C1)** avant tout développement : c'est un produit
   différent (boucle d'événements, fenêtres, ressources `.RSC`) du REPL console.
   Tant que la décision n'est pas prise, C1/C2/C3 restent gelés.
5. **Discipline de la sonde** — c'est ce qui a menti entre août et octobre 2026 :
   une ligne ✅ exige une sonde qui **compare une valeur**, pas seulement « ça ne
   plante pas ». Les sondes `MAT` sans `expect` de ce fichier sont exactement le
   piège qui a produit la fausse couverture C4.
