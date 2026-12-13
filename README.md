# GFA Basic 3.5 — Émulateur pour Atari ST

Interpréteur compatible **GFA Basic 3.5 pour Atari ST**, écrit en **C ANSI (C89)**.

Analyse, compile et exécute des programmes `.bas` GFA Basic 3.5. Émule les appels
TOS (GEMDOS, BIOS, XBIOS, AES partiel) et fournit un environnement console avec
un **framebuffer graphique rendu en ANSI** dans le terminal (C89 pur, aucune
librairie externe).

## Démarrage rapide

```bash
make          # compiler l'émulateur
./build/gfabasic demo_cplt.bas   # exécuter la démo
./build/gfabasic                     # mode interactif (REPL)
```

## Tests

```bash
mingw32-make test-all   # 451 assertions C exécutées (7 suites) + 36 programmes BASIC
                      # sous MSYS2 : export PATH=/c/Apps/mingw64/bin:$PATH
                      # (sous cmd.exe, seul `mingw32-make` existe)
./build/gfabasic tests/test_if.bas   # un programme de test isolé (IF/THEN/ELSE)
```

## Compilation Atari ST (Windows 11)

Le projet est en **C89 strict** avec une couche d'abstraction OS (`os_layer.c`)
qui cible aussi bien Windows que l'**Atari ST** (via gcc-mintelf).

### Prérequis

- **MSYS2** (installé automatiquement par `build_atari.bat` si absent)
- Toolchain **m68k-atari-mintelf** (gcc 68000 + binutils + mintlib + fdlibm)

### Build .PRG

```bat
build_atari.bat
```

Ce script installe MSYS2 + la toolchain (via `setup_msys2_toolchain.sh`),
puis compile :

```
build\atari\GFABASIC.PRG   (~288 Ko, BSS ~400 Ko → tient en 1 Mo)
```

Résultat : un **exécutable TOS Atari ST M68K** à copier sur disquette/CF
ou à lancer dans Hatari/Steem.

### Tester le .PRG (émulateur Hatari)

```bat
run_atari.bat
```

Ce script crée une **image disquette** `build\atari\GFABASIC.ST`
(via `make_floppy.py`, motif FAT12 720 Ko) puis lance Hatari :
```
hatari.exe --tos tos.img --disk-a build\atari\GFABASIC.ST --auto A:\GFABASIC.PRG --machine st --memsize 4
```
- `--disk-a GFABASIC.ST` : insère l'image disquette dans le lecteur A:
  (méthode universelle — n'exige pas le support GEMDOS HD, absent de certains compilages Hatari)
- `--auto A:\GFABASIC.PRG` : démarre automatiquement le programme depuis la disquette
- `--machine st` : Atari ST 68000
- `--memsize 4` : 4 Mo de RAM
- Mode interactif : tapez `QUIT` pour sortir
- La fenêtre Hatari ferme quand le programme se termine

### Test automatisé non interactif (Hatari)

```bat
run_atari_test.bat
```

Exécute automatiquement `tests\test_atari.bas` dans Hatari et affiche le
résultat (console Atari + erreurs Hatari).

Principe :
1. **Compile** `tools\runner.c` en `RUNNER.PRG` (`make -f Makefile.atari runner`) —
   un mini-launcher TOS qui utilise `Pexec()` pour lancer `GFABASIC.PRG`
   avec `A:\TEST.BAS` en argument (sans lui, les arguments ne peuvent pas être
   passés automatiquement à un PRG autostarté par Hatari).
2. **Construit** une disquette multi-fichiers `GFABASIC.ST` contenant
   GFABASIC.PRG, RUNNER.PRG et TEST.BAS (`make_floppy.py --multi`).
3. **Lance** Hatari avec :
   - `--auto A:\RUNNER.PRG` : démarre le launcher (qui lance GFA Basic)
   - `--conout 2` : redirige la console VT52 vers `simulation_console.txt`
   - `--benchmark` : mode le plus rapide (vitesse CPU maximale) — indispensable,
     car le runtime GFA en C compilé est trop lent en mode cycle-exact du 68000
   - `--run-vbls 4000` : arrêt automatique après 4000 VBL
4. **Affiche** la console Atari et les diagnostics (Bus Errors, panics).

Points d'attention corrigés durant les tests :
- **`argv[argc-1]`** : sous MiNT/Pexec, la cmdline GEMDOS inclut le nom du
  programme en premier token (`argv[1]`), le fichier `.bas` passe donc en
  dernier argument.
- **`RUNNER.PRG` ne doit PAS être strippé** : le strip des PRG contigus
  `elf32-atariprg` cassait le crt0 (Bus Error au démarrage).
- **Framebuffer graphique statique (BSS) 320×200 sous `GFA_TARGET_MINT`** :
  le `malloc(256 Ko)` de la mintlib bouclait avec le gros BSS du programme.
- **`load_file()` en lecture progressive** (sans `fseek`/`ftell`) pour être
  fiable sous GEMDOS.

**Installation manuelle des outils** (le script guide aussi) :

1. **Hatari** (émulateur Windows ≥ 2.6) : https://framagit.org/hatari/hatari/-/releases
   → décompressez `hatari.exe` dans `tools\hatari\`
2. **ROM TOS** : une ROM `tos.img` est fournie avec Hatari
   (ou **EmuTOS** libre : https://emutos.sourceforge.io/)
   → placez `tos.img` dans `tools\hatari\`

### Compilation manuelle (dans MSYS2)

```bash
pacman -S --needed --noconfirm make mingw-w64-x86_64-gcc
bash setup_msys2_toolchain.sh      # une seule fois
make -f Makefile.atari clean
make -f Makefile.atari
```

### Options de compilation croisée

| Option | Rôle |
|--------|------|
| `-m68000` | 68000 nu (ST/STE compatibles) |
| `-mnoshort` | `int` = 32 bits (le code suppose int 32 bits partout) |
| `-DGFA_TARGET_MINT` | Active la branche `osbind.h`/`_DTA`/`_base` de `os_layer.c` |
| `-Os` | Optimise la taille (RAM Atari limitée) |

> **Note** : l'ABI historique TOS (`-mshort`, `int` = 16 bits) casserait le code
> (buffers 4 096 lignes, tailles > 32767). Un audit complet serait nécessaire
> pour cibler l'ABI Pure C 1.1.

## Mode interactif (REPL)

Deux modes : **édition** (prompt `n]`) et **commande** (prompt `>`). Une ligne vide bascule.

| Commande | Description |
|----------|-------------|
| `LIST` | Liste le programme avec indentation automatique |
| `EDIT n` | Édite la ligne n (curseur ← → Home End Bksp Del) |
| `DELETE n` ou `n-m` | Supprime une ligne ou une plage |
| `INSERT n` | Insère une ligne avant la position n |
| `RUN ["fichier"]` | Exécute le programme (ou charge + exécute) |
| `LOAD "fichier"` | Charge un fichier `.bas` |
| `SAVE [A,] "fichier"` | Sauvegarde le programme |
| `NEW` | Efface le programme |
| `CLS` / `QUIT` | Efface l'écran / quitte |

Les mots-clés sont automatiquement mis en majuscules à la saisie.

## Fonctionnalités implémentées

| Catégorie | Détail |
|-----------|--------|
| **Contrôle de flux** | IF/THEN/ELSE/ENDIF, FOR/NEXT/STEP, FOR...DOWNTO, WHILE/WEND, REPEAT/UNTIL, SELECT/CASE/ENDSELECT, GOTO/GOSUB/RETURN/@, DO/LOOP [WHILE\|UNTIL], EXIT IF, ON x GOTO/GOSUB, STOP, END, QUIT |
| **Procédures/Fonctions** | PROCEDURE, FUNCTION, RETURN expr, ENDFUNC, LOCAL, VAR (by-ref), DEFFN/FN, récursion, appels sans parenthèses (`maProc 3, 7`) |
| **Tableaux 1D/2D** | DIM (`a(n)` couvre les indices `base..n` **inclus**), OPTION BASE 0/1, ERASE, ARRAYFILL, `DIM?` (borne déclarée, en chaîne), SWAP, QSORT, SSORT, INSERT, DELETE — tout indice hors bornes lève l'**erreur 16** en lecture comme en écriture |
| **Opérateurs** | `+` `-` `*` `/` `^` `=` `<>` `<` `>` `<=` `>=` `==` (approx.), AND OR XOR NOT EQV IMP MOD DIV, & (concat), ~ (NOT bit) |
| **Mathématiques** | 37 fonctions, **toutes effectives** : SIN/COS/TAN/ATN/ASIN/ACOS/SINQ/COSQ/SINH/COSH/TANH, EXP/LOG/LOG10/SQR, ABS/SGN/INT/FRAC/FIX/ROUND/CEIL/TRUNC, MIN/MAX/EVEN/ODD/PRED/SUCC, FACT/COMBIN/VARIAT, RND, DEG/RAD, CFLOAT/CINT (`CEIL` et `CINT` rendaient une valeur fausse sans lever d'erreur — corrigés le 2026-10-23 et tenus par la sonde) |
| **Chaînes** | 31 fonctions : LEN, ASC, CHR$, VAL, VAL?, LEFT$/RIGHT$/MID$, INSTR, RINSTR, UPPER$/LCASE$/LOWER$/, UCASE$, TRIM$, STR$, BIN$, HEX$, OCT$, SPACE$, STRING$, MKI$/MKL$/MKS$/MKF$/MKD$, CVI/CVL/CVS/CVF/CVD — aller-retours `MK*`/`CV*` vérifiés |
| **Opérateurs bits** | BTST, BSET, BCLR, BCHG, SHL, SHR, ROL, ROR |
| **Matrices** | `MAT a = <constante>` (SET), `MAT b() = a()` (CPY), `MAT b() = TRANS(a())`, `MAT PRINT a()` — valeurs vérifiées à l'exécution. Le reste est **listé en Limitations** (une seule ligne, plutôt qu'une liste non vérifiée) |
| **Print** | PRINT, PRINT #, PRINT AT(x,y), PRINT USING (formats #, ##.##, **, $$, +, -, virgules — format exposant `^^` implémenté le 2026-12-13, D15), INPUT, LINE INPUT, INPUT #, LINE INPUT #, INKEY$, CLS, LOCATE, LSET/RSET |
| **Fichiers** | OPEN/CLOSE (I/O/R/A/U), OPENW/CLOSEW, PRINT#/INPUT#, KILL, MKDIR, FILES, EXIST, CHAIN |
| **Mémoire** | PEEK/POKE/DPEEK/DPOKE/LPEEK/LPOKE/SPOKE/SDPOKE/SLPOKE (vmem 68k — adresse masquée sur l'espace 1 Mo, jamais un pointeur hôte : **D24** corrigé, big-endian comme le 68000), DATA/READ/RESTORE, MALLOC (partiel), BLOAD/BSAVE (aller-retour vérifié), BGET/BPUT (forme vmem `#n, addr, count` — voir Limitations), FRE/HIMEM |
| **Graphismes** | Framebuffer ANSI (640×400 → terminal ; 320×200 sur MiNT) : COLOR, SETCOLOR, LINE, ALINE, HLINE, BOX, PBOX, CIRCLE, PCIRCLE (**disque plein** — le drapeau de remplissage manquait et PCIRCLE dessinait un cercle de rayon 1 ; figé par la sonde `POINT` au centre), PLOT, POINT/PTST, DRAW (tortue), PELLIPSE, RBOX, SETDRAW, FILL, CLIP, ACLIP, TEXT, ATEXT, ACHAR, MODE, HARDCOPY, GET/PUT, WINDOW, MOUSE, POLYLINE, POLYFILL, POLYMARK, APOLY, CURVE en formes `n, pts&()` et `n, x(), y() [OFFSET x,y]` (manuel, complet depuis 2026-12-13 — D7′ clos) |
| **Son** | `SOUND ch, freq, dur, vol, env` ✓ ; `BEEP` **nu** ✓ — c'est la signature du cahier §8.18, fréquence et durée relèvent de `SOUND` ; `WAVE canal, env, forme, periode, duree, freq` **rejeté alors que le cahier le spécifie** — voir D12 |
| **Événements** | ON ERROR, ERROR, ERR, RESUME NEXT, FATAL, PAUSE, DELAY, WAIT ; `EVERY` (périodique) et `AFTER` (une seule fois) **déclenchent bien le `GOSUB`** — corrigé le 2026-10-23 : le timer était armé, le callback jamais enregistré, et rien ne permettait à un callback C de reprendre le fil du bytecode ; `PAUSE` et `DELAY` laissent passer les timers ; `ON BREAK` et `ON KEY GOSUB` parsés sans effet (D13) |
| **Système/TOS** | GEMDOS()/BIOS()/XBIOS()/VDISYS() (26 appels GEMDOS réels, 5 BIOS, 8 XBIOS), SYSTEM/EXEC, SHEL_*, FSFIRST/FSNEXT/FNAME, DIR$, DFREE, KILL, MKDIR, TIMER/DATE$/TIME$/SETTIME, CONIN ; `CONOUTI` et `KEY` **uniquement en instruction** — ce sont des extensions de l'émulateur, le cahier ne les définit pas (`KEYDEF`/`KEYGET`/`KEYTEST` oui, §8.20) ; `KEY n,"chaîne$"` charge le tampon que `KEYGET` relit |
| **Debug** | TRON, TROFF |
| **Édition** | LIST avec indentation, EDIT en place (← → Home End Bksp Del), INSERT, DELETE, LOAD/SAVE |

## Architecture

```
src/
 ├── main.c         (REPL, éditeur de lignes, exécution d'un fichier .bas)
 ├── lexer/         (516 mots-clés, tokens, EOL)
 ├── parser/        (LL(1), AST, labels 2-pass)
 ├── codegen/       (AST → bytecode, 137 opcodes)
 ├── runtime/       (VM à pile, call stack, erreurs)
 │    ├── vm_builtin.c    (fonctions intégrées, ~2000 lignes)
 │    ├── vm_statement.c  (opcodes instructions, ~2200 lignes)
 │    └── vmem.c/h        (mémoire virtuelle 68k pour PEEK/POKE)
 ├── memory/        (symboles, tableaux, DATA)
 ├── builtins/      (maths 37/37 depuis D10 ; chaînes 31 ; bits 8/8 ; MAT 4 formes/16)
 ├── io/            (fichiers, BLOAD/BSAVE/BGET/BPUT)
 ├── events/        (ON ERROR ; timers EVERY/AFTER, GOSUB joué par la boucle VM)
 ├── sound/         (BEEP, SOUND)
 ├── tos/           (GEMDOS, BIOS, XBIOS, AES partiel)
 ├── graphics/      (framebuffer ANSI, C89 pur, sans SDL2)
 └── utils/         (os_layer.c/h — fichiers, console, temps : Windows + MiNT)
```

## Plan de développement

**[`PLAN.md`](PLAN.md) est l'unique source de vérité pour l'état d'avancement** :
inventaire vérifié **à l'exécution**, priorités B/C et défauts connus. Cette section
ne doit jamais contenir de compteur d'état (c'est exactement ainsi que la
documentation avait dérivé entre août et octobre 2026).

```bash
mingw32-make probe      # doc vs binaire : exit 1 dès qu'une affirmation est fausse
mingw32-make probe-md   # tableau Markdown pour PLAN.md
mingw32-make lint       # tables de mots-clés : exit 1 si un token est câblé sans être lexé
mingw32-make test-san   # suites C + .bas sous ASan + UBSan — si gcc est nu,
                        # repli automatique sur clang (runtime en DLL) ; job CI
                        # bloquant depuis 2026-12-13
```

En deux lignes : **Priorité B = close le 2026-12-13** (`BITBLT`, `VSETCOLOR`,
`BOUNDARY`, `ARECT`, `DRAW(q)` implémentés, avec `SETDRAW` rendu réel et la
boussole turtle corrigée — voir PLAN.md « Sixième passe »), **Priorité C —
décidée le 2026-12-13 : console + framebuffer ANSI** (AES et `ON MENU` clos
par décision, les stubs sont le contrat ; accès indexé des tables
VDI/AES fait (`CONTRL(i)=x` ≡ `DPOKE CONTRL+4,x`, lire le manuel node CONTRL) et
`SHEL_FIND`/`READ`/`GET`/`PUT` réels ; reste `SHEL_WRITE`/`MERGE`,
TOS étendu, et la référence-à-trouver du passage typé `W:`/`L:`), et **2
défauts ouverts** (solde de D6 —
périphériques série —, D22 — `CALL` parse et dit non, l'exécution 68k restant
hors périmètre).
(`OFFSET` est parsé, lui : D7′ est clos le 2026-12-13.)

Six écarts de plus ont été **corrigés le 2026-12-13** : `RESUME` nu qui rejouait la
faute en **boucle silencieuse** (D5 — il rejoue désormais l'énoncé entier, avec garde
anti-récursion), `MAT XCPY a()=b()` selon le manuel (D4), le produit scalaire
`MAT a = 3 * a()` et le refus net de `MAT a = ABS(a())` qui **mettait la matrice à
zéro sans erreur** (solde de D8′), l'instruction `WAVE` (D12), le format exposant
`PRINT USING "^^"` rendu littéral (D15), et les préfixes `L:`/`W:` sur les appels
système + les périphériques `CON:`/`STD:`/`VID:`/`LST:`/`PRN:` (D6, en partie). Au
passage, un défaut **latent** du lexer : `gfa_lexer_peek_token` rembobinait le
curseur et faisait **réémettre** le token peeké à sa consommation (D21 —
`STR$(f)` rendait `)` deux fois dès qu'un appeulant consommait son peek ; la suite
n'en contenait aucun).

Onze écarts de ce genre ont été **corrigés le 2026-10-23** : `CEIL`/`CINT` (D10),
`KEY n,s$` (D13), `SHEL_*(…)` (D14), `PRINT AT` (D16), **`EVERY`/`AFTER` qui ne rappelaient
jamais leur handler** (D11 — le timer était armé, le callback jamais enregistré, et rien
ne permettait à un callback C de reprendre le fil du bytecode), l'**accord entre l'accès à
indices et les opérations `MAT` sur un tableau 2D** (D17 — un programme qui écrit
`a(0,1)=2` et fait `MAT PRINT a()` lisait la transposée) et `PRINT #` (D18 — une ligne
par instruction, `;` colle, `,` zone de 16), `EOF` qui **attendait une lecture échouée
au lieu de regarder la position du pointeur** (D19 — un `WHILE NOT EOF(#n)` faisait une
itération de trop), `LOC` qui rendait `pos/128 + 1` au lieu d'**octets** (D20), et les
**enregistrements directs** (D2/D3) : `OPEN "R"` ne créait jamais le fichier — `r+b` ne
sait pas créer — pendant que le runtime jetait le code d'erreur de l'ouverture ; le
round-trip n'était que l'affectation `LSET` qui gardait la variable chargée.
S'y ajoutent trois trous de câblage dans `MAT` (`MAT READ` qui ne trouvait jamais les
`DATA`, `MAT BASE = n` compilé en `MAT CLR`) et une erreur 34 qu'un `READ` trop long
rendait en un `0` silencieux. **Et un défaut retiré** : `BGET`/`BPUT` (D1) n'avait rien
d'anormal — la syntaxe qu'on lui reprochait d'ignorer n'existe pas dans le manuel, et
son aller-retour est exact. Table, causes et preuves dans `PLAN.md`.

## Limitations

| Limitation | Détail |
|-----------|--------|
| Mots-clés comme noms | Certains mots (`add`, `val`, `double`, `inc`) sont réservés car le lexer n'est pas contextuel |
| Format flottant | IEEE-754 (double précision), pas le format GFA propriétaire 8 octets |
| GEM AES | **Décision produit 2026-12-13 : console + framebuffer ANSI — les fenêtres GEM sont hors périmètre.** APPL_INIT/EXIT, WIND_*, CLEARW/TITLEW s'exécutent sans erreur (les trois derniers dessinent dans le framebuffer ANSI) ; FORM_ALERT et le reste sont des stubs à valeur factice — c'est le contrat, pas une dette. Voir PLAN.md (Priorité C, C1/C2) |
| RESTORE label | Parse OK mais la restauration est globale (le label est ignoré au runtime) |
| `:` séparateur | Non supporté — une ligne = une instruction (conforme au vrai GFA Basic 3.5) |
| Lignes numérotées | Non supportées (`10 PRINT …`). Utiliser des étiquettes nommées (`deb:` / `GOTO deb`) : le lexer ne reconnaît pas un nombre en début de ligne comme numéro de ligne |
| `HTAB`, `VTAB` | Parsés sans effet (no-op) — utiliser LOCATE |
| `ON BREAK` | Parsé (CONT) mais sans gestion de breakpoint réelle |
| `MALLOC` | Partiel — le libéré n'est pas complet |
| Graphiques | `BITBLT`, `VSETCOLOR`, `BOUNDARY n` (un seul argument, cf. manuel), `ARECT`, `DRAW(i)` câblés le 2026-12-13. `BOUNDARY` : pour un rectangle ou un disque pleins, bordure et remplissage sont les mêmes pixels — le drapeau ne change visiblement que le contour des polygones remplis |
| Tortue (`DRAW` chaine) | Boussole du manuel : 0 = haut, 90 = droite, sens horaire (corrigé 2026-12-13 — l'émulateur suivait la convention mathématique). Le stylo part **levé** : dessiner exige `PD` dans la chaine, comme dans les exemples du manuel |
| `POLYLINE`/`POLYFILL`/`POLYMARK`/`APOLY`/`CURVE` | **Complet** : la forme `n, pts&()` ne provoque plus de violation d'accès (`tests/test_poly.bas`) ; la forme **manuelle** `n, x(), y() [OFFSET x_off, y_off]` (deux tableaux à une dimension) est supportée depuis 2026-12-13 (**D7′ clos**), bornes 27/28/29 ; 128 points maximum (erreur 27). `OFFSET` est un mot réservé par la même occasion |
| **Matrices (`MAT`)** | **Les 14 formes du cahier §11.2 sont justes** (mesurées, formées par sonde), `MAT XCPY a()=b()` (transposition à la copie, selon le manuel) et le produit scalaire `MAT a = 3 * a()` en plus depuis le 2026-12-13. `MAT a = ABS(a())`, forme **hors cahier**, est **refusée explicitement** — elle mettait la matrice à zéro silencieusement. `INV`/`RANG`/`NORM`/`INPUT`/`DET` sont sondés et justes. Voir PLAN.md **D4/D8′** |
| Random I/O (`GET#`/`PUT#`) | Fonctionnel depuis le 2026-10-23 (D3) — voir la ligne `FIELD` ci-dessous |
| `BGET` / `BPUT` | **Conforme au manuel GFA 3.5** : `BGET #i,adr,cnt` / `BPUT #n,adr,cnt`, la **seule** forme que le manuel connaisse, aller-retour vérifié octet pour octet. **D1 est retiré le 2026-10-23 : double fausse alerte** — la « forme GFA `BGET #n, var` » n'existe pas, et le décalage d'octet non plus. `adr` désigne la mémoire 68k émulée (vmem), comme `PEEK`/`POKE` |
| `FIELD` | **Multi-champs, aller-retour vérifié** depuis le 2026-10-23 (**D2/D3 corrigés**) : `FIELD #1, 4 AS A$, 4 AS B$` passe, `LSET` justifie à gauche, `RSET` à droite (espaces de comblement), `PUT #n,r` écrit l'enregistrement sur le disque, `GET #n,r` le déballle dans les variables, `RECORD #n,r` replace le curseur. Les numéros d'enregistrement partent de **1**, comme dans le manuel. Seule la seconde forme du manuel, `FIELD #n, num AT(pointeur)` (variables **numériques** dans l'enregistrement), reste hors périmètre |
| `SHEL_FIND`/`SHEL_READ`/`SHEL_GET`/`SHEL_PUT` | **Réels depuis le 2026-12-13** (`src/runtime/shel_env.c`) : `SHEL_FIND` cherche le fichier (trouvé = 1, absent = 0, invariant du manuel) ; `SHEL_READ` remplit commande et paramètres depuis l'argv du processus hôte ; `SHEL_GET`/`SHEL_PUT` lisent/écrivent le tampon interne. Stubs assumés : `SHEL_WRITE`, `SHEL_SLEEP`, `FWATCH`, `REDIR`, `OVL*` ; `MERGE` reste un no-op silencieux. `SHEL_ENVRN` est réel |
| `EVERY` / `AFTER` | **Fonctionnels depuis le 2026-10-23** (`EVERY` périodique, `AFTER` une seule fois). Deux bornes à connaître : le `GOSUB` est joué **entre deux instructions** — une instruction longue (tri, `MAT`, lecture) se termine d'abord — et l'appel de timer est **jeté** si le handler est déjà empilé 8 fois, pour qu'un `EVERY` court ne fasse pas déborder la pile. `PAUSE` et `DELAY` laissent passer les timers |
| `WAVE` | **Fonctionnel depuis le 2026-12-13** (`WAVE canal, enveloppe, forme, periode, duree, freq`, cahier §8.18) — l'instruction était lexiquée mais sans handler de parse ; le cas du runtime était inatteignable (D12). `SOUND` fonctionne. `BEEP` **nu** fonctionne et c'est conforme : le §8.18 le définit sans argument |
| `KEY`, `CONOUTI` | Extensions de l'émulateur, **en instruction seulement** : `KEY n,"chaîne$"`, `CONOUTI "texte"` ; pas de forme fonction (`PRINT KEY(0)`, `PRINT CONOUTI(65)` sont rejetés) et pas de `ON KEY(n)` — le cahier ne définit aucun de ces trois mots, il définit `KEYDEF`/`KEYGET`/`KEYLOOK`/`KEYTEST`. `KEY n,"chaîne$"` charge le tampon d'où `KEYGET` relit les codes ASCII (echo supprimé le 2026-10-23) |
| `PRINT USING "^^"` | **Fonctionnel depuis le 2026-12-13** : toute séquence de `^` active le format exposant, le nombre de chiffres d'exposant vaut `carets − 1` (`PRINT USING "###.##^^^"; 16` → `16.00E+00`). Voir PLAN.md **D15** |
| AES / VDI | Décision produit console + ANSI : `APPL_INIT`, `WIND_OPEN`, `FORM_ALERT`, `MENU_*` sont des stubs à valeurs factices (le contrat). **Fait** : les tables `CONTRL/INTIN/INTOUT/PTSIN/PTSOUT/GINTIN/GINTOUT` sont accessibles par index, en lecture comme en écriture (`CONTRL(2)=x` ≡ `DPOKE CONTRL+4,x`, conforme au manuel) ; la forme `CONTRL ct(), 0` n'existe pas au manuel et rend une erreur de syntaxe |
| `W:` / `L:` | **Préfixes de type d'appel système fonctionnels** depuis le 2026-12-13 : `XBIOS(25, 1, L:z)`, `BIOS(0, W:w)` passent (identité — les valeurs internes sont 32 bits ; la coupure 16 bits réelle des arguments non préfixés n'est pas modélisée). En revanche `W:`/`L:` sur un appel de `PROCEDURE` reste **sans effet de passage** : le manuel ne documente ce préfixe que pour les appels système et `CALL` |
| `RESUME` nu | **Fonctionnel depuis le 2026-12-13** (D5) : rejoue l'**énoncé entier** ; une seconde faute au même énoncé est fatale (garde anti-récursion) au lieu de boucler. `RESUME` hors contexte d'erreur → erreur 92. `RESUME NEXT` fonctionnait déjà |
| Périphériques | `OPEN "O", #1, "CON:"` (et `STD:`, `VID:` → sortie courante ; `LST:`, `PRN:` → flux d'erreur) ; `CLOSE` ne ferme pas les flux standards. `AUX:` (RS232 du manuel) est adossé au fichier `aux.emu` du répertoire courant — aller‑retour écriture/lecture vérifié par sonde. `MID:`/`IKB:` restent refusés par erreur visible : ni MIDI ni clavier matériel côté hôte |
| `CALL` | `CALL addr([x,y,...,L:x])` **parse** (forme du manuel, préfixes `L:`/`W:` acceptés) mais **refuse à l'exécution** : erreur 9, rattrapable par `ON ERROR` — l'hôte n'a pas de cœur 68k (D22). Le programme tourne normalement jusqu'à l'appel |
