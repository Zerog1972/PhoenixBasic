# Plan & État — PhoenixBasic

> **Document de référence pour l'état d'avancement.** `TODO.md` n'est qu'un pointeur
> vers ce fichier ; `README.md` ne fait qu'en résumer la ligne éditoriale.
> Si un désaccord apparaît entre les trois, **c'est ce fichier qui fait foi**,
> et en dessous de lui : le code, puis la sortie de `make test-all`.
>
> Dernière vérification : **2026-12-13**, MinGW-w64 (`gcc -ansi -pedantic-errors`).
> Les niveaux de preuve ont été rejoués : `make test-all` (exit 0, **451 assertions C**
> exécutées + **36 programmes `.bas`**), `make probe` (exit 0, **170 sondes**,
> 0 écart doc/binaire), `make lint` (exit 0), et `make test-san` (exit 1 pour cause
> de `libasan` absente — c'est son comportement documenté, jamais observé autrement).
> Passe du 2026-10-22 : **audit « README vs binaire »**, ouverture de **D10 à D16** et
> 19 sondes. Passe du 2026-10-23 : **D10, D13, D14 et D16 sont corrigés**, leurs sondes
> basculées de `VAUX-FAUX` à `OK` dans le même commit que le code ; **`make lint`**
> (`tools/check_keywords.py`) interdit désormais la classe de panne de D10 ; et la
> sonde sait injecter stdin, ce qui prouve enfin `INPUT`, `LINE INPUT`, `INPUT #` et
> `LINE INPUT #` — et fait tomber `MAT INPUT` : **D17** et **D18** sont ouverts.
> Seconde passe du même jour : **D17 et D18 sont corrigés**, et **D17 avait été mal
> décrit** — `MAT INPUT` n'y était pour rien, c'est l’accès scalaire et la vue `MAT`
> qui ne désignaient pas la même case (`mat_offset`, `src/builtins/matrix.c`).
> La même passe corrige trois causes de **D8'** (aliasing de la cible, base héritée,
> `MAT READ` et `MAT BASE` qui n’étaient pas câblés) et rend l’erreur 34 à un `READ`
> qui lisait au-delà des `DATA` au lieu de le dire.
> Troisième passe du même jour : **D1 était une double fausse alerte** — le manuel GFA
> 3.5 ne connait que `BGET #i,adr,cnt` (aucune forme à deux arguments) et l'aller-retour
> est exact octet pour octet. Sa vérification fait en revanche tomber **deux vrais
> défauts** : **D19** (`EOF(#n)` attendait une lecture échouée au lieu de regarder la
> position du pointeur) et **D20** (`LOC(#n)` rendait `pos/128 + 1`, convention des
> BASIC à pages de 128 octets, pas des octets).
>
> Quatrième passe du même jour : **D2 et D3 corrigés** — les enregistrements
> directs (`FIELD` multi-champs, `LSET`/`RSET` justifiés, `PUT#`/`GET#` qui touchent
> le disque, `RECORD #n,r`) fonctionnent, tenus par 8 sondes et 7 assertions C. Cinq
> causes emboîtées, dont **une que j'avais écrite puis vérifiée fausse** — voir la
> « quatrième passe » ci-dessous.
>
> Cinquième passe (**2026-12-13**) : **D5, D4, D12, D15 corrigés**, ainsi que le
> **solde des trois trous de D8'** (`MAT XCPY a()=b()` selon le manuel, produit
> scalaire `MAT a = 3 * a()`, et `ABS(a())` qui met désormais l'erreur au lieu de
> tout mettre à zéro). **D6 partiellement corrigé** : prefixes `L:`/`W:` sur les
> appels système et périphériques `CON:`/`STD:`/`VID:`/`LST:`/`PRN:` fonctionnent ;
> restent `AUX:`/`MID:`/`IKB:` et le passage typé de `PROCEDURE` (sondées).
> Ce travail a revelé **D21**, defaut **latent** du lexer : mon correctif W:/L: a
> fait rougir 10 tests `.bas` — la faute n'était pas au correctif, mais à
> `gfa_lexer_peek_token`, casse depuis toujours et jamais sondee. Découverte
> de passage : l'instruction `CALL` est absente du parser → **D22** ouvert.
>
> Sixième passe (même jour) : **Priorité B close** — `VSETCOLOR`, `ARECT`,
> `DRAW(q)`, `BITBLT`, `BOUNDARY` (forme du manuel : **un** argument, pas
> quatre comme l'annonçait l'audit). `SETDRAW`, « vérifié OK » depuis des
> semaines, était un **no-op** que sa sonde ne pouvait pas voir : il posait
> ses arguments sans effet — la forme et la vérification ont été corrigées.
> Trois défauts tombent avec (**D23**) : boussole turtle inversée vs le
> manuel, et tampon de commande turtle non terminé — comparaison d'un octet
> **non initialisé** de la pile pour chaque commande à deux lettres.
>
> **Décision produit (2026-12-13) : console + framebuffer ANSI** — pas de
> fenêtres GEM. C1 (AES) et C2 (`ON MENU`) sont clos par cette décision : les
> stubs aux valeurs factices deviennent le contrat documenté (sondé `STUB`),
> et le gel qui bloquait l'écriture de toute ligne AES est levé **en sens
> inverse** : aucune ligne de backend fenêtre ne sera écrite, volontairement.
> Le reste de la Priorité C survit à la décision : `SHEL_*`/`MERGE`, TOS
> étendu, et le passage typé C7 dont le manuel ne fournit aucune source.
> L'accès indexé aux tables VDI/AES (`CONTRL(i)`, `INTIN(i)`…) réclamé par
> l'audit est **fait le même jour** : le manuel n'en faisait pas un énoncé
> mais une équivalence `DPEEK(base + 2*i)` — désucrage pur parser, zéro
> opcode, et la parité aller‑retour avec `DPOKE CONTRL+4` est vérifiée par
> sondes sur la MEME case (leçon D17). Correction payée en route :
> **D25** — un `case` inséré au milieu d'une liste partagée de ~200
> builtins y faisait tomber tout le monde par fall‑through ; la ligne
> fautive (`DPOKE 4100,1234`) ne contenait même pas le mot-clé, et cette
> méprise a coûté de longues investigations — cf. section Défauts connus.
>
> Le même soir, la Priorité C perd deux items : les tables VDI indexées sont
> suivies de `SHEL_FIND`/`SHEL_READ`/`SHEL_GET`/`SHEL_PUT` **réellement
> implantés** (`src/runtime/shel_env.c`) et de la correction **D24**
> (`PEEK($FFFFFE08)` lisait hors du bloc vmem — la conversion adresse‑Atari →
> pointeur‑hôte n'était pas une émulation). La chasse de D24 avait déterré
> **D26**, un plantage latent du tas ; close le jour même : le Makefile a
> appris à sanitizer **avec clang quand gcc est nu**, `make test-san` a rendu
> sa **première sortie**, et cette sortie a nommé les coupables en trois
> minutes — le remplissage de `gfx_ellipse` écrivait à une adresse **repliée**
> (borne manquante, `PELLIPSE` passait `fill=1` alors que GEM dessine en
> contour) : muet à la page heap et aux watchpoints, évident pour UBSan. Le
> `free()` du bloc vmem est **de retour**, la mitigation provisoire effacée.
> Le job CI `windows-asan`, vert, est devenu **bloquant** ; sa première
> moisson compte aussi l'**UAF de `OP_INSERT_ELEM`** et un débordement signé
> du `TIMER` après 3 h. Récit complet à la « Septième passe », second tableau.
>
> Compteur : **2 défauts ouverts** (solde de D6, D22). **D7′ est clos** le
> même jour : forme manuelle `n, x(), y()`, bornes 27/28/29 et clause
> `OFFSET`, chacun tenu par une sonde vérifiée à l'effet (`POINT`). Était 8 au
> matin : **D12** (`WAVE`) et **D15** (`PRINT USING "^^"`) sont tombés dans
> la cinquième passe, **D4/D5/D8′(solde)/D21** aussi.
> Le document contient les corrections **D7 / D8 / D9** (`c8ab8a1`) et les passes de
> réécriture (`922a9b3`, `ede7896`).
> Toutes les lignes « ✅ vérifié » ci-dessous résultent d'une **exécution réelle**
> (voir [Méthode de vérification](#méthode-de-vérification)), pas d'une lecture de code.

---

## Vue d'ensemble

```
mingw32-make test-all      →  exit 0   (451 assertions C exécutées + 36 programmes .bas)
python tools/probe_features.py → exit 0   (173 sondes, 0 écart doc/binaire)
python tools/check_keywords.py → exit 0   (549 tokens, 0 token câblé jamais lexé)
```

PhoenixBasic est un interpréteur **GFA Basic 3.5** (BASIC historique de l'Atari ST)
en **C89 strict sans dépendance externe** : tokenisation → parsing LL(1) → AST →
codegen → bytecode (137 opcodes) → VM à pile. Double cible : hôte Windows/POSIX
et **Atari ST M68K** (`GFABASIC.PRG` via `Makefile.atari`).

| Priorité | Reste | Nature du reste |
|----------|-------|-----------------|
| ✅ Fait | — | Flux, procédures, maths, chaînes (31), bits (8), MAT (**14 formes du cahier justes + XCPY/scalaire depuis 2026-12-13**), tableaux, graphismes ANSI, TOS partiel, vmem, FSFIRST, CHAIN/SYSTEM/EXEC |
| ✅ A — quick wins | 0/22 | terminé |
| ✅ B — moyen | **0/5** | clos le 2026-12-13 : `BITBLT`, `VSETCOLOR`, `BOUNDARY` (forme du manuel : **un** argument), `ARECT`, `DRAW(q)` — avec `SETDRAW` rendu réel et la boussole turtle corrigée (**D23**) |
| 🔴 Défauts | **2 ouverts** | résidu de **D6** (série `AUX:`/`MID:`/`IKB:`, passage typé `PROCEDURE`), **D22** réduit à son solde — `CALL` **parse et dit non** (erreur 9, rattrapable `ON ERROR`) depuis 2026-12-13, l'exécution 68k restant hors périmètre — **D7′ clos le 2026-12-13** (forme manuelle `n, x(), y()` + `OFFSET`, `OP_POLY_GFX2`) — **D4, D5, D12, D15 et le solde de D8′ corrigés le 2026-12-13** (cinquième passe), avec le défaut latent **D21** (`peek` du lexer) découvert en route ; **D2 et D3 corrigés le 2026-10-23** (quatrième passe) ; **D1 retiré : double fausse alerte** ; **D10, D11, D13, D14, D16 corrigés le 2026-10-23** ; **D24, D26 et l'UAF de `OP_INSERT_ELEM` corrigés le 2026-12-13** (septième passe — D26 démasquée par la première sortie de `make test-san`, rendu possible par le repli clang du Makefile). Les 3 défauts de **sécurité mémoire** (AV des polygones, contrôle des bornes, tri) restent **corrigés depuis le 2026-10-19** et tenus par `tests/test_poly.bas` / `tests/test_bounds.bas` — voir [Défauts connus](#défauts-connus) |
| 🟢 C — lourd | **décidé le 2026-12-13 : console + framebuffer ANSI** | C1 (AES) et C2 (`ON MENU`) **clos par décision** : les stubs sont le contrat. C4 (`MAT`) clos à l'exécution. C3 : **accès indexé des tables fait** (équivalence du manuel, D25 payée en route) — la forme `CONTRL ct(), 0` n'existe pas au manuel et reste `MANquant`. C5 (`SHEL_*`) : **fait le soir même** pour `FIND`/`READ`/`GET`/`PUT` (implantations réelles, `shel_env.c`) — restent les stubs assumés `SHEL_WRITE`/`SLEEP`/`FWATCH`/`REDIR`/`OVL*` et `MERGE`. Reste aussi TOS étendu et la référence-à-trouver du passage typé C7 |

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

**État 2026-12-14 : 173 sondes, 173 cohérentes, 0 écart → exit 0**, et `make lint`
(549 tokens) → exit 0. La sonde est
**bloquante** en CI (job `windows-mingw`, étape `make probe`) : une fonction annoncée
qui cesserait de se comporter comme l'annonce ce document fait échouer la construction.
Les écarts assumés d'hier (écriture et lecture hors bornes acceptées en silence) ont
été fermés par la correction **D8**, pas en changeant le document.

Les 8 sondes ajoutées le 2026-10-20 portent toutes sur `MAT` et **imposent une valeur
de sortie** : c'est ce qui manquait pour voir `MAT a = b() + a()` rendre `5` au lieu
de `7`. Une sonde sans valeur attendue ne regarde que le code retour — et le code
retour était 0.

Les **19 sondes ajoutées le 2026-10-22** portent sur ce que la sonde ne regardait
pas du tout : mathématiques (`CEIL`, `CINT`), son (`SOUND`, `BEEP` nu / à arguments,
`WAVE`), clavier et console (`KEY`, `CONOUTI`, `ON KEY`), événements (`EVERY`,
`AFTER`), valeur de retour des stubs (`SHEL_FIND`, `FORM_ALERT`) et deux formats
`PRINT`. Elles apportent un statut nouveau, **`POLLUTION`** : une sonde dont la
valeur attendue est présente **mais** qui a émis une sous-chaîne interdite
(`KEY 1,"abc"` qui affichait `abc`, `PRINT AT` qui émettait un `ESC Y` VT52 sur un
terminal ANSI — les deux sont corrigés le 2026-10-23, les sondes restent). Sans ce
mode, ces deux-là étaient invisibles à une simple recherche de sous-chaîne : le
marqueur de fin, lui, était bien là.

**La garde joue bien dans les deux sens** — vérifié, pas supposé. En rejouant la
sonde avec les affirmations d'avant cette passe (`CEIL`, `CINT`, `EVERY`, `AFTER`,
`WAVE`, `BEEP freq,duree`, `KEY(n)`, `CONOUTI(n)`, `ON KEY(n)`, `SHEL_FIND(0)`,
`PRINT USING "^^"`, `PRINT AT`, `KEY n,s$` annoncées comme faites), elle rend
**13 écarts et exit 1** : `doc=OK` contre `sonde=VALUE`, `PARSE` ou `POLLUTION`.
Invariablement, réparer le code sans changer la ligne fait échouer la sonde le
jour même.

**Ce que la sonde ne peut toujours pas voir** : `CONIN` lit un caractère au clavier
console (`os_con_input_key()`), pas l'entrée standard — injecter stdin ne le nourrit
pas (il rend `0` sans attendre, ce qui ne prouverait rien). Il reste documenté « ✅ »
sans preuve d'exécution, comme `STICK`/`STRIG`/`TOUCH`/`JSR`/`PEEK` 24 bits.

**Ce qui vient de changer** : la sonde sait injecter l'entrée standard (7ᵉ élément du
tuple). `INPUT`, `LINE INPUT`, `INPUT #` et `LINE INPUT #` sont passés de « ✅ sur
parole » à « ✅ prouvé par exécution » — et `MAT INPUT`, sondé pour la première fois,
**tombe** : voir **D17**.

Règles d'écriture de ce document :

1. Une ligne passe en ✅ **seulement** si la sonde ou un test l'exécute sans erreur
   **et** si sa valeur de sortie est conforme. « Le code lit le case » n'est pas un ✅.
2. Les signatures sont notées entre parenthèses quand elles diffèrent du vrai GFA
   (ex. `ALINE(4 args)` : la couleur GFA n'est pas acceptée).
3. La date en tête doit être changée à chaque exécution de la sonde.
4. Une ligne ✅ **sans sonde** est une ligne non vérifiée, peu importe qu'un test C
   existe par ailleurs. Les sections « Son », « Événements » et « Système / TOS »
   de la version du 2026-10-20 étaient ✅ avec **zéro sonde** : c'est exactement
   comme cela que `WAVE`, `EVERY`, `AFTER`, `KEY(n)` et `CONOUTI(n)` ont pu être
   annoncés pendant deux mois sans jamais avoir fonctionné (D11 à D13). **Et un
   garde-fou peut être aveugle lui-même** : la première version du test de convention de
   stockage reposait sur `MAT CPY`, qui lit et écrit avec la MEME convention — une copie
   est invariante par permutation, donc le test passait même avec la transposée
   réinjectée. C'est `MAT ONE` sur 2×3, opération non invariante, qui attrape la
   régression (vérifié en la réinjectant). Leçon : **prouver qu'un test échoue avant de
   lui faire confiance** — la même règle que pour une sonde, appliquée aux tests C.
5. **Un défaut annoncé peut être faux.** D1 (ouvert le 2026-10-22) tenait sur deux
   affirmations jamais confrontées à une source de référence, et sa « reproduction »
   utilisait une forme d'`OPEN` que l'interpréteur ne connait pas : elle n'avait jamais
   pu échouer. La source primaire tranche — ici le **GFA-BASIC 3.5 Interpreter
   Reference** (ST Format, août 1991), texte intégral : <http://freddo.chez.com/GfaBasic/GFABASIC.TXT>.
   `make probe` gardant la vérité **mesurée**, c'est ce texte qui garde la vérité
   **attendue** ; les deux sont nécessaires et ne se remplacent pas.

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

### Maths (37 sur 37) / Chaînes (31) / Bits (8)
`test_mathyp.bas`, `test_strbi.bas`, `test_strop.bas` ; sondes `D10`, `D12`, `D13`.
Les 37 noms mathématiques et les 31 noms de chaînes du `README.md` ont été exécutés
un par un (2026-10-22) : **les chaînes et les 8 opérateurs bits rendent la valeur
attendue** ; en maths, deux noms rendaient **une valeur fausse sans erreur**
(`CEIL(2.1)` → `0`, `CINT(7.9)` → `7.9`) et sont **corrigés depuis le 2026-10-23**
(**D10**). Le décompte est donc **37 sur 37**, tenu par les sondes `CEIL(2.1) = 3` et
`CINT(7.9) = 7` ; les négatifs sont justes aussi (`CINT(-7.9)` → `-7`, troncature vers
zéro comme `FIX`).

### PRINT / entrée console
PRINT, PRINT #, PRINT USING, PRINT zones 16 colonnes (`test_print.c` 13/13),
INKEY$, CLS, PAUSE, DELAY, WAIT.
**Réserves mesurées (2026-10-22) :** de 7 formats `PRINT USING` annoncés par le
README, **6 sont vérifiés justes** (`#`, `##.##`, `**`, `$$`, `+`, `-`) et le format
exposant `^^` est rendu littéralement → **D15**. `PRINT AT` et `LOCATE` placent le curseur
et n'émettent plus, depuis le 2026-10-23, que la séquence ANSI sur l'hôte (la VT-52
est confinée à la cible MiNT) → **D16 corrigé**. `INPUT`, `LINE INPUT`, `INPUT #` et `LINE INPUT #`
sont **non sondables** (blocage console) : leur ✅ repose sur la revue de code, pas
sur une exécution.

### Fichiers
OPEN/CLOSE (I/O/R/A/U), OPENW/CLOSEW, PRINT#/INPUT#, KILL, MKDIR, FILES, EXIST,
DIR$, DFREE, FSFIRST/FSNEXT/FNAME/FATTR — `tests/test_file.bas`, `test_fsfirst.bas`.
**BLOAD/BSAVE** : aller-retour vmem vérifié (`BSAVE "f",1000,1010` → `POKE 0` → `BLOAD` → `PEEK(1000)=65` ✅).
> `BGET`/`BPUT` : forme **`BGET #i,adr,cnt`** (vmem) — **la seule que connaisse le
> manuel GFA 3.5** — et aller-retour vérifié octet pour octet. **D1**, qui affirmait le
> contraire sur les deux points, est **retiré** ; voir « Troisième passe » ci-dessous.

### Mémoire
vmem 68k big-endian : PEEK/POKE/DPEEK/DPOKE/LPEEK/LPOKE/SPOKE/SDPOKE/SLPOKE,
`BYTE{}/CARD{}/WORD{}/LONG{}/SINGLE{}/DOUBLE{}`, HIMEM, DATA/READ/RESTORE, MALLOC (partiel).
L'adressage est un **masque sur l'espace 1 Mo** (`addr & (VMEM_SIZE-1)`), jamais
une conversion adresse→pointeur hôte (**D24**, corrigé 2026-12-13 ; deux faits
épinglés par `tests/test_rt.c` : big-endian comme le 68000, masque sur 20 bits —
`$FFFFFE08` se replie en `$00FFFFE08`). Le bloc n'est **pas libéré** à l'arrêt
(**D26** fermée le jour même — voir Septième passe).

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
| `POLYLINE`/`POLYFILL`/`POLYMARK`/`APOLY`/`CURVE` | `n, pts&()` **et** `n, x(), y() [OFFSET x,y]` (manuel) | ✅ corrigé 2026-10-19 (**D7**) — tracé vérifié par `POINT(x,y)` dans `tests/test_poly.bas` ; ✅ **D7′ clos le 2026-12-13** : forme manuelle à deux tableaux + clause `OFFSET` (`OP_POLY_GFX2`, bornes 27/28/29), tenus par sondes à l'effet et `tests/test_polyo.bas` |
| `SETCOLOR n, val` | **2** (pas `r,g,b`) | ✅ |
| `MODE n`, `HARDCOPY` | 1 / 0 | ✅ (HARDCOPY sans effet) |
| `GET x1,y1,x2,y2,buf$` · `PUT x,y,buf$` | 5 / 3 (buffer **chaîne**) | ✅ |
| `MOUSE/MOUSEX/MOUSEY/MOUSEK/SETMOUSE` | — | ✅ (valeurs d'hôte) |

### Son, événements, erreurs
**Vérifié par sonde (groupe `D12`) :** `SOUND ch, freq, dur, vol, env` et `BEEP` **nu**.
**Déclassé depuis le 2026-10-22 :** `WAVE …` est rejeté alors que le cahier §8.18 le
spécifie — aucun handler d'instruction dans `parser.c` → **D12**. `BEEP 440,5` est
rejeté **lui aussi, mais conformément au cahier** qui définit `BEEP` sans argument.
**Déclassé également :** `EVERY` et `AFTER` arment le timer mais ne déclenchent
**jamais** le handler → **D11**, corrigé dans la seconde passe du même jour.
ON ERROR/ERROR/ERR/**RESUME NEXT**/FATAL restent vérifiés (`tests/test_onerror.bas`,
`test_fatal.c` 6/6 : FATAL arrête **sans** appeler ON ERROR, code retour non nul) ;
TRON/TROFF vérifiés (`RESUME` nu → D5).

### Système / TOS
`GEMDOS()`, `BIOS()`, `XBIOS()`, `VDISYS()` câblés au codegen ; **26 appels GEMDOS
réels** dans `tos.c` (+ 5 BIOS, + 8 XBIOS — le « ~15 » de la version précédente
était une sous-déclaration) ; SYSTEM/EXEC (`os_system`) ; **CHAIN** (hook
`gfa_runtime_set_chain_fn`, `test_chain.bas`) ; `SHEL_ENVRN` (vraie variable
d'environnement) ; TIMER/DATE$/TIME$/SETTIME (SETTIME vérifié :
`SETTIME "12:00:00",…` → `TIME$ = 12:00:00`), `FSFIRST`/`FSNEXT`/`FNAME`, `DIR$`,
`DFREE`, `EXIST`, `CONIN`.
**Extensions, pas des défauts :** `KEY` et `CONOUTI` sont des **extensions de
l'émulateur en forme d'instruction** — le cahier ne définit ni `KEY`, ni `CONOUTI`,
ni `ON KEY` (il définit `KEYDEF`/`KEYGET`/`KEYLOOK`/`KEYTEST`, §8.20) ; leurs formes
`...(n)` sont donc rejetées sans que ce soit un défaut. `ON KEY GOSUB` reste un stub.
**Corrigés le 2026-10-23 :** `KEY n,chaine$` charge le tampon clavier émulé (relu par
`KEYGET`) au lieu de l'afficher → **D13** ; les stubs `SHEL_*` dépilent leurs
arguments, `SHEL_FIND(0)` rend 1 comme `SHEL_FIND` nu → **D14**.

### REPL / éditeur
LIST indentée, EDIT au curseur, INSERT, DELETE, LOAD/SAVE, RUN, NEW, CLS,
majusculation des mots-clés à la saisie.

---

## ✅ Priorité B — close le 2026-12-13

Les cinq tokens « présents mais non câblés » sont implémentés, chacun dans le
même commit que la bascule de sa sonde. Deux des cinq formes annoncées ici ont
été **corrigen au contact du manuel** — la table ci-dessous est celle de l'audit
2026-10, l'implémentation suit le texte :

| # | Instruction | Ce que le manuel dit réellement | Ce qui a été fait |
|---|-------------|--------------------------------|-------------------|
| B-1 | `BITBLT sx,sy,w,h TO dx,dy` | (non documenté au node cherché ; forme gardée) | `OP_BITBLT_GFX` (210) : capture→tampon→restitution (recouvrement source/destination possible). Sonde par l'**effet** : pixel recopié relu à la destination |
| B-2 | `VSETCOLOR n, val` | même registre que `SETCOLOR` | alias de dispatch, comme `DEC`/`PC` |
| B-3 | `ARECT x1,y1,x2,y2` | rectangle **absolu** (homologue de `BOX` relatif) | mode GFX_STMT 28 → `OP_BOX_GFX` sans translation |
| B-4 | ~~`BOUNDARY x1,y1,x2,y2`~~ | **`BOUNDARY n`** — un seul argument : `vsf_perimeter`, interrupteur du contour des formes remplies (« n zero = no border, n non zero = border »). La forme à quatre arguments de l'audit n'existe pas | flag `gfx_boundary` (défaut 1, défaut VDI), appliqué là où l'effet est mesurable : contour des polygones remplis. Getteur pour les 3 assertions C (GFA n'a pas de fonction de relecture) |
| B-5 | `DRAW(q)` | node DRAW, forme `DRAW(i)` ; ST NEWS (GFA 3.0) : `DRAW(0)`/`DRAW(1)` = X/Y du curseur | `AST_DRAW_QUERY` émis par `parse_primary` ; l'opcode d'interrogation (`OP_DRAW_QUERY`, 0=X/1=Y/2=angle) existait déjà — seul le chemin « expression » manquait |

Trois défauts ont été déterrés en chemin, tous tenus par sonde (**D23**, et
`SETDRAW` qui n'était pas une sonde mais un no-op) : `SETDRAW` jetait ses
arguments sans effet ; la boussole turtle était inversée par rapport au manuel
(0 = haut, 90 = droite, sens horaire — l'émulateur faisait 0 = est, anti-horaire) ;
et le parseur turtle ne terminait pas son tampon de commande, comparant un octet
**non initialisé** de la pile pour toute commande à deux lettres. Récit complet
à la « Sixième passe du 2026-12-13 ».

**D7′ est clos le 2026-12-13** : `POLYLINE n, x(), y() [OFFSET x_off, y_off]`,
la forme que le manuel définit réellement (l'unique tableau de paires
implémenté depuis 2026-10 est une extension conservée), bornes GFA 27/28/29,
`OP_POLY_GFX2`, `OFFSET` dans le bit 2 de `operand2` (leçon D7 : l'union n'a
pas de troisième slot). Sondes vérifiées à l'effet (`POINT`), plus
`tests/test_polyo.bas` : base et `OFFSET` dans le même programme.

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

### Corrigés le 2026-10-23 — cinq des sept défauts ouverts de la veille

Les cinq ont été **ouverts hier** par l'audit « README vs binaire », avec leur sonde
écrite **avant** le correctif et décrivant l'état cassé ; la bascule de `VAUX-FAUX` à
`OK` fait partie du même commit que le code. Les deux restants du lot sont **D12**
(`WAVE`) et **D15** (`PRINT USING "^^"`).

| ID | Symptôme d'origine | Cause racine (constatée dans le code) | Correction | Régression |
|----|--------------------|----------------------------------------|------------|------------|
| **D10** | `CEIL(2.1)` → `0` et `CINT(7.9)` → `7.9`, sans la moindre erreur | Deux **câblages manquants**, pas deux bugs d'arithmétique : `CEIL` **absent de la table de `keywords.c`** (le mot était lexé comme un identifiant, donc les `case TOK_CEIL_TOK` du parser et de la VM étaient du code mort) ; `CINT` lexée et parsée mais **sans aucun `case`** dans `vm_builtin.c`, `gfa_cint()` n'étant appelée de nulle part | `{"CEIL", TOK_CEIL_TOK}` dans `keywords.c` ; `case TOK_CINT` appelant `gfa_cint()` dans `vm_builtin.c` | sondes `CEIL(2.1) = 3` et `CINT(7.9) = 7` ; **`tools/check_keywords.py`** interdit désormais tout `TOK_` câblé mais non lexé (même famille de panne) |
| **D13** | `KEY 1,"abc"` **affichait `abc`** et ne chargeait aucune touche | Le cas `TOK_KEY` partageait celui de `CONOUT` : `os_con_output_string(v2->data.s)`. Le tampon clavier émulé (`runtime.h` → `keybuf[32]`, déjà utilisé par `KEYPRESS`/`KEYGET`) n'était jamais alimenté | `KEY n,chaine$` verse chaque caractère dans le tampon via le nouveau `gfa_keybuf_push()` ; plus aucune écriture console | sonde `KEY n,s$ charge le buffer` : attend `KEYGET` = 65 **et** interdit `AB` à l'écran (contrôle des deux faces) |
| **D14** | `SHEL_FIND` nu rendait `1` (valeur documentée) mais `SHEL_FIND(0)` rendait `0` | Les stubs `SHEL_FIND`/`READ`/`WRITE`/`GET`/`PUT` ne dépilaient pas leurs arguments, et le filet de fin de fonction (`vm_builtin.c`) **tronque la pile par le haut** : c'était donc le *résultat* du stub qui était jeté, et le dernier argument qui restait au sommet | les cinq stubs dépilent exactement `argc_call` valeurs (cordes incluses) puis rendent la leur | sondes `SHEL_FIND nu` **et** `SHEL_FIND(0)` — c'est l'**écart entre les deux** qui constituait le défaut ; `SHEL_READ`/`SHEL_WRITE` épinglées sur marqueur (`SR=0`, `SW=0`) |
| **D16** | `PRINT AT(3,4);"Z"` affichait `Y#"Z` | `os_con_cursor_goto()` émettait ANSI **puis** VT-52 (`ESC Y l c`) sans aucune condition ; un terminal ANSI ignore `ESC Y` et affiche les deux octets de paramètre qui le suivent | émission VT-52 confinée sous `#ifdef GFA_TARGET_MINT` — sur Atari c'est le protocole natif du clavier-écran, on ne la supprime donc pas | sonde `PRINT AT sans parasite` (`POLLUTION` : émission interdite `ESC Y`) |

**Ce que ces quatre corrections apprennent à la méthode.** La sonde a été écrite la
veille en décrivant l'état cassé ; le correctif n'a fait que la faire passer de
`VAUX-FAUX` à `OK`, et **rien d'autre n'a été touché d'abord**. C'est le seul des trois
niveaux de preuve qui ne dépend pas de la discipline de celui qui écrit le correctif :
sans elle, `CEIL` aurait été « réparé » en silence et la ligne du README serait restée
injustifiée trois ans de plus.

### Ouverts

À traiter **avant** d'ajouter de nouvelles surfaces : chacun est un écart silencieux
entre le programme GFA de l'utilisateur et son exécution. **D4, D5, D8′ (solde),
D12, D15 et le défaut latent D21 ont été corrigés le 2026-12-13** — voir
« Cinquième passe du 2026-12-13 » plus bas.

| ID | Symptôme | Reproduction | Cause / piste | Impact |
|----|----------|--------------|---------------|--------|
| **D6** (solde) | `MID:`/`IKB:` refusés à l’ouverture (`AUX:` est **fait** le 2026-12-13 : adossé au fichier `aux.emu`, aller‑retour sondé) ; `W:`/`L:` sur un appel de `PROCEDURE` n’a aucun effet de passage (`W:incw(x)` laisse `x = 5`) ; la coupure 16 bits réelle des arguments **non préfixés** d’appels système n’est pas modélisée | sondes `AUX: aller-retour`, `Rejet MID:`, `Rejet IKB:`, C7 | MIDI et clavier matériel sans équivalent hôte ; sémantique C7 non confirmée par le manuel (le `L:`/`W:` documenté ne vaut que pour les appels système et `CALL`) | **Très faible** : la carte périphériques du manuel est complète — `CON:`/`STD:`/`VID:`/`LST:`/`PRN:` (flux std) et `AUX:` (fichier) — sauf le matériel pur |

| **D22** (solde) | Exécution réelle de `CALL addr` (code machine 68k, manuel node « CALL ») impossible sur l'hôte | sondes `CALL refuse a l'execution (D22)` (RUNTIME 9) et `CALL: ON ERROR rattrape l'erreur 9 (D22)` (PARTIEL) | L'hôte n'a pas de cœur 68k et ne l'émulera pas ici. Depuis 2026-12-13 : **l'énoncé parse** (parenthésé ou non, arguments évalués, préfixes `L:`/`W:` acceptés) puis **dit non** — erreur 9, rattrapable par `ON ERROR`. Ce qui restait : le rejet en parse faisait tomber le programme ENTIER, sans sortie ni rattrapage | **Faible** et assumé : l'appel de 68k n'a de sens que couplé à un cœur CPU, hors périmètre |

### Corrigés le 2026-10-23 (seconde passe) — `MAT`, `PRINT #`, DATA

Cinq corrections, **deux rectifications du présent document**, et **deux attentes de
sonde fausses** reconnues ici. La leçon des deux dernières : une sonde écrit ce qu'elle
attend, pas ce que fait la machine — quand elle échoue, la première hypothèse doit être
la sienne, pas la culpabilité du code.

| ID | Symptôme d'origine | Cause racine (constatée dans le code) | Correction | Régression |
|----|--------------------|----------------------------------------|------------|------------|
| **D17** | `a(0,0)=1 : a(0,1)=2 : a(1,0)=3 : a(1,1)=4` puis `MAT PRINT a()` affichait `1 3 / 2 4` | **Ce n'était pas `MAT INPUT`** (description d'ouverture, fausse). Le VM range les tableaux **premier indice le plus vite** (`OP_ARRAY_LOAD`, `runtime.c:478`), `mat_get`/`mat_set` les rangeaient **dernier indice le plus vite** : deux vues chacune cohérentes, mais transposees l'une de l'autre | `mat_offset()` unique, alignée sur la convention du VM. Le VM était le seul choix : il porte **tous** les acces (scalaire, QSORT, ARRAYFILL, DATA), `MAT` n'avait que ses deux fonctions comme porte d'entree | sonde `MAT PRINT vs acces indices` (memes cases, vues croisees) + `MAT INPUT ordre` |
| **D8′(1)** | `MAT a = b() + a()` → `5` au lieu de `7` ; `a() - b()` → `-2` au lieu de `3` ; `b() * a()` → `0` au lieu de `12` | La cause annoncee (« le nom du second operande n'arrive pas au codegen ») etait **fausse** : `parse_mat` renseignait bien `node->cond` et le codegen le poussait. Le vrai mecanisme : `gfa_matrix_ensure` **realloue et remet a zero le bloc de la cible**, et la cible EST l'une des deux sources. Les valeurs lues apres l'appel etaient donc des zeros | `mat_result_new` / `mat_result_store` : le calcul se fait dans un tampon, l'ecriture apres. Un simple test `dst == a` n'aurait pas suffi (les dimensions peuvent aussi changer) | sondes `MAT ADD`, `MAT SUB`, `MAT MUL` (valeurs attendues) |
| **D8′(2)** | Sous `OPTION BASE 1`, `MAT b() = a()` puis `PRINT b(2,2)` → erreur 16 | `gfa_matrix_ensure` ecrivait `base = 0` en dur dans une variable declaree en base 1 ; l'indice 2 tombait hors des bornes | la base de la variable est conservee, celle de la table (`OPTION BASE`, `MAT BASE`) s'applique aux creations | sonde `MAT sous OPTION BASE 1` (valeur attendue) |
| **D8′(4)** | `MAT READ a` → **Runtime error 34** sur un programme qui vient de declarer ses `DATA` | deux tables DATA : READ lit `program->data_*` (relevee par `cg_collect_data`), `gfa_matrix_read_data` parcourait `rt->data_*`, **jamais remplie** | `MAT READ` lit la table du bytecode ; `CLEAR` remet desormais le bon curseur a zero | sonde `MAT READ (cahier)` |
| **D8′(5)** | `MAT BASE = 1` → **Runtime error 15** | `MAT_OP_BASE` n'avait **aucun opcode** : il tombait dans le `else` du codegen et partait en `OP_MAT_CLR` sur une cible inconnue. Le noyau, lui, savait deja regler la base | opcode dedie `OP_MAT_BASE` (206) + valeur poussee sur la pile | sonde `MAT BASE = 1` |
| **D18** | `PRINT #1, 42; "bonjour"` ecrivait `42\nbonjour\n` | le retour ligne etait **dans** `OP_PRINT_CHAN`, emis donc apres chaque element, et le codegen jetait les separateurs de `PRINT #` | `OP_PRINT_CHAN_NL` et `OP_PRINT_CHAN_ZONE` (204, 205), emis par le codegen comme pour la console : une ligne par instruction, `;` colle (d'une instruction a l'autre), `,` zone de 16 colonnes | trois sondes `D18`, verifiees a la **relecture** (`LINE INPUT #`), pas a l'emission |
| **D11** | `EVERY` / `AFTER` | Trois maillons manquaient, pas un : (1) `gfa_events_register()` n'était appelée de nulle part, donc `gfa_events_poll()` trouvait `callbacks[GFA_EVENT_EVERY] == NULL` ; (2) l'étiquette `GOSUB` était écrasée à `0` dans `gfa_every(ticks, 0)` ; (3) **rien ne permettait à un callback C de reprendre le fil du bytecode** — un callback ne peut pas « revenir » dans une boucle d'interprétation. Le troisième est le défaut réel, et le seul que la lecture du source ne montrait pas : le module `events` savait QUAND déclencher, jamais COMMENT. Depuis : le callback dépose l'étiquette résolue dans `rt->timer_pending_ip[]` et la boucle d'exécution joue le GOSUB **entre deux instructions** (jamais au milieu, ce qui casserait l'instruction en cours) ; `PAUSE` et `DELAY` pollent aussi, par tranches de 20 ms | Les handlers tournent : `EVERY` se répète, `AFTER` une seule fois, et une étiquette inconnue donne l'erreur 20 au lieu du silence |
| *(sans ID)* | `DATA 1 : READ x : READ y` rendait `y = 0` en silence | `vm_exec_builtin` rendait `VM_ADV` dans **tous** les cas : l'erreur 34 etait enregistrree puis l'execution reprenait, et la reparation de pile fabriquait le 0 | erreur GFA 34 legee, arret par valeur de retour negative ; `ON ERROR` la capture (`ERR` → 34) | sonde `READ au-dela de DATA` |

**Ce que la sonde a faussement annonce, et qui est retire.** Trois affirmations de
cette table ou de la precedente ne résistaient pas à la relecture du cahier :

- `MAT MUL` : la sonde attendait `6666` (produit **element par element**). `MAT a = b()*a()`
  est une **multiplication matricielle** (cahier 11.2) : avec `a = 2` partout et
  `b = 3` partout, chaque case vaut `3*2 + 3*2 = 12`. **Le rendu `12` etait donc le bon**
  depuis le debut ; c'est l'attente qui est corrigee.
- `MAT DET` : la forme mesuree etait `PRINT DET(a())`, qui rend `0`. Ce n'est **pas**
  une ecriture GFA — le cahier (ligne 774) definit `MAT DET(a)`, et cette forme rend
  bien `-2` ; `MAT RANG` rend `2`, `MAT NORM` rend `√30`. La « cause n° 3 de D8' »
  (DET en expression) est donc **retiree**. Le `0` observe est celui de n'importe quel
  nom inconnu — comportement general, pas un defaut de `MAT`.
- `MAT a = CLR` / `= ONE` etaient sondes sous une forme qui n'existe pas : le cahier
  definit `MAT CLR a` et `MAT ONE a` (§11.2), et **ces formes fonctionnent**
  (`CLR` → zeros, `ONE` → identite `1 0 / 0 1`, verifie). Les formes `CON`, `IDENTITY`,
  `NEG` ne sont pas dans le cahier : elles relevent du meme piedge que `ABS` ci-dessus.
- **`D1` tout entier.** L'affirmation tenait depuis le 2026-10-22 sur deux jambes,
  jamais confrontées à une source de référence :

  - *« refuse la syntaxe GFA `BGET #n, var` »* — **cette syntaxe n'existe pas**. Le
    GFA-BASIC 3.5 Interpreter Reference (ST Format, août 1991) donne, sans variante :
    `BGET  Syntax: BGET #i,adr,cnt  — « Reads from a data channel into an area of
    memory … 'cnt' bytes are read in and stored in memory starting at address 'adr' »`
    et `BPUT  Syntax: BPUT #n,adr,cnt`. Le projet implémente **exactement** cette
    forme : ce qui était noté comme un manque était de la conformité.
  - *« aller-retour décalé d'un octet (`PEEK` → `0 66`) »* — **le décalage n'existe
    pas**. Reproduit : `BPUT #1,2000,2` écrit 2 octets (`od` du fichier : `65 66`),
    `BGET #2,3000,2` les rend `65,66` ; et une lecture `1 puis 2` rend `65` puis
    `66,67`, ce qui ne peut pas sortir juste si le pointeur avance mal.

  La reproduction elle-même était fautive : la fiche de bug écrivait
  `OPEN "f" FOR BINARY AS #1`, forme **que l'interpréteur ne connait pas** (GFA ouvre
  avec `OPEN "O", #1, f$`). Le défaut décrit n'avait donc jamais pu s'exécuter —
  **une reproduction qu'on n'a pas vue échouer n'est pas une reproduction.**

### Troisième passe du 2026-10-23 — vérifier un défaut avant de le corriger

Vérifier D1 était censé ouvrir un chantier de syntaxe ; ça a clos un défaut et fait
naître les deux suivants, dans le seul fichier où `BGET` touche le système de fichiers.

| ID | Symptôme **réel** | Cause racine | Correction | Garde |
|---|---|---|---|---|
| **D19** | `BGET` consomme exactement les derniers octets, `EOF(#n)` rend encore `0`. Un `WHILE NOT EOF(#n)` fait **une itération de trop** — sur `LINE INPUT`, cette itération remplit la variable d'une ligne vide parasite | `gfa_eof()` ne regardait que `feof()` de la libc, dont le drapeau ne se lève qu'**après** une lecture avoir heurté la fin. Or le manuel dit : « *Determines whether the **file pointer** … is at End Of the File* » — le critère est la **position** | `pos >= size` d'abord, `feof()` en **repli** uniquement (un canal de type périphérique déclare une taille de 0 : rendre `EOF` vrai à la position 0 casserait toute lecture clavier) | 2 sondes (binaire + texte) + 2 assertions C. Résidu assumé et **sondé** : `EOF` sur fichier **vide** regular reste faux d'une lecture, tant que la couche OS ne distingue pas un fichier régulier d'un périphérique |
| **D20** | `LOC(#n)` rend `1` à l'ouverture, `1` après 200 octets, `1` après 3 octets | `gfa_loc()` calculait `pos/128 + 1` en séquentiel et `pos/reel + 1` en random : la convention des BASIC à **fichiers pages de 128 octets**, importée ici sans source. Le manuel : « *The location is given in number of **bytes** from the start of the file* » | `LOC` rend la position brute en octets, y compris sur un canal random (la numérotation des enregistrements est le rôle de `SEEK`/`RELSEEK`) | 2 sondes + 3 assertions C. Les sondes prennent **200 et 150** exprès : la formule fausse y rend 2 dans les deux cas, donc elle ne peut pas satisfaire la sonde par accident (avec 1 octet, `1/128+1 = 1` et la sonde serait passée en restant fausse) |

**Leçon, et elle est distincte des précédentes.** `make probe` verrouille la vérité
**mesurée** ; rien dans le projet ne gardait la vérité **attendue**. Les trois passes de
la journée corrigeaient des écarts entre le README et le binaire ; D1 montrait qu'un
écart peut aussi être entre le **manuel** et le binaire, ou — comme ici — n'exister que
entre le manuel et la **fiche de défaut**. D'où la source de référence désormais citée
dans `AGENTS.md`, et la règle : **avant de corriger, reproduire ; avant de reproduire,
citer.**

### Quatrième passe du 2026-10-23 — les enregistrements directs (D2, D3)

`FIELD` multi-champs était annoncé cassé : il l'était. Le round-trip random
l'était beaucoup plus qu'écrit : **`OPEN "R"` ne créait jamais le fichier**, et le
programme continuait comme si de rien n'était. Mesuré avant correction : `EXIST(f$)`
valait `0` pendant et après le programme, et `LOF` valait `0` à la réouverture. Le
round-trip « marche » n'était que l'affectation `LSET` qui laissait la variable
chargée.

Cinq causes emboîtées, toutes mesurées — la donnée écrite est le résultat des cinq :

| # | Cause | Comment elle a été vue | Correction |
|---|---|---|---|
| 1 | `OS_FMODE_RANDOM = "r+b"` : **ne peut pas créer** | `EXIST(f$)` = `0` pendant et après | repli sur la création quand `r+b` échoue — sans rien détruire : on ne tente le repli que parce qu'il n'y avait rien à lire |
| 2 | `vm_statement.c:1051` **jette le code retour** de `gfa_open()` | le programme ne s'arrête pas sur un canal fermé | `runtime_error()` ; les codes de `gfa_open` sont déjà des numéros GFA (21/22/23/48/49/50), sauf `-33` (GEMDOS) à convertir |
| 3 | Le parser ne consommait **qu'un** champ (D2) | `PARSE_ERR` sur le deuxième `, 4 AS B$` | liste `[, num AS var$]…` (manuel : « *can be repeated* »), chaines `[canal, taille, nom, …]`, et vérification que la somme tient dans l'enregistrement |
| 4 | `LSET`/`RSET` = simple affectation : le champ n'était jamais rempli | fichier créé mais plein d'espaces (`DS=32,32`) | `PUT#` emballe les variables dans le buffer en appliquant la justification du dernier `LSET`/`RSET`, `GET#` les déballle |
| 5 | **Numérotation d'enregistrement 0-based** au lieu de 1 | `LOF(1)` = **24** après un seul `PUT #1,1` sur un enregistrement de 12 : écrit à l'offset 12 | `record_num - 1` à la frontière, comme l'écrit le manuel (« *'r' is number of the record … (1 to 65535)* ») |
| 6 | La variable champ n'était **jamais déclarée** | le fichier était plein d'espaces… jusqu'à ce qu'un `PRINT a$` soit ajouté, et alors tout marchait : c'est le `PRINT` qui déclarait la variable | `FIELD`/`LSET`/`GET` créent la variable texte si elle manque (GFA crée à la première référence) |

**Et une cause que j'ai écrite, puis reconnue fausse.** J'avais noté qu'un
`gfa_field()` dimensionnant le buffer à la taille du *premier champ* faisait écrire
`record_length` octets hors d'une zone de 4 — donc un dépassement de tas. **Faux** :
`gfa_open()` alloue déjà ce buffer à `record_len` pour tout canal Random, avant le
premier `FIELD`. Preuve : j'ai réinjecté la formule incriminée dans le test de taille —
il ne rougeait pas, parce qu'il n'y avait rien à réparer. Le commentaire est corrigé
dans `files.c`/`files.h`, l'assertion de taille reste (c'est un invariant dont dépendent
`PUT#`/`GET#`, et il n'était nommé par aucun test), mais **nommée comme invariant
vérifié, pas comme correction**.

Ce qui reste hors périmètre, dans le même paragraphe du manuel : la seconde forme de
`FIELD`, `FIELD #n, num AT(pointeur)`, qui loge des variables **numériques** dans
l'enregistrement (exemple du manuel : `FIELD #2,4 AS a$,2 AT(*b&),8 AT(*c#),6 AS d$`).

### Cinquième passe du 2026-12-13 — `RESUME`, `MAT`, `WAVE`, `USING "^^"`, `L:`/`W:`, périphériques — et le défaut latent **D21**

Six correctifs, **un défaut latent déterré** et **une découverte ouverte (D22)**.
Trois niveaux de preuve rejoués après chaque commit : `make test-all`, `make probe`,
`make lint`.

| ID | Symptôme d'origine | Cause racine (constatée) | Correction | Régression |
|----|--------------------|--------------------------|------------|------------|
| **D5** | `RESUME` nu dans un handler non échappé : **rejoue la faute en boucle silencieuse**, puis `0xC0000005` | `OP_RESUME` repartait sur un opcode du milieu de l'énoncé sans assainir la pile, et le re-trap rejouait la même faute indéfiniment | `RESUME` rejoue **l'énoncé entier** depuis son marqueur `OP_LINE_NUM` (émis par `cg_statement()` en tête de chaque énoncé de l'AST), avec restauration de la pile ; garde anti-récursion : une **seconde** faute au même énoncé devient fatale ; `resume_ip = -1` à l'entrée → `RESUME` nu hors contexte rend l'erreur 92 au lieu de boucler | `tests/test_resume.bas` ; sonde basculée CRASH→`DOIT-ECHOUER` + sonde positive « retry legitime » |
| **D4** | `MAT XCPY a()=b()` → *Runtime error 15* ; `MAT a = NEG(a())` idem | mots-clés lexiqués mais **aucun chemin AST→opcode** | `OP_MAT_XCPY` (207) — le manuel est précis : « b is transposed while copying to a », implémenté et sondé ainsi ; `NEG(a())` : le manuel ne le définit **pas** en forme d'affectation → erreur explicite au lieu du 15 muet | `tests/test_matx.bas` ; sonde `MAT XCPY a()=b() (manuel)` OK, ancienne forme `XCPY(a(),1,1,2)` laissée `MANquant` (forme hors manuel) |
| **D8′ (solde)** | `MAT a = 3 * a()` refusé ; `MAT a = ABS(a())` **mettait la matrice à zéro sans erreur** | `3 * a()` : le parseur abandonnait sur le `*` ; `ABS` étant un scalaire, `a()` retombait en scalaire vide → 0 | `OP_MAT_SCALAR` (208) avec rembobinage du lexer (`mat_lexer_save/restore`) pour reconnaître `scalaire * matrice()` ; `ABS(matrice)` : **rejet explicite en parse** — une forme hors cahier doit échouer, pas détruire silencieusement | sondes `MAT a = 3 * a()` (scalaire en place et variable) OK, `MAT a = ABS(a()) refuse` `MANquant` (l'ancien comportement « zéro silencieux » était le pire des mondes) |
| **D12** | `WAVE 1,0,3,100,10,440` → erreur de parse | `TOK_WAVE` lexiqué, le cas `vm_builtin.c` existait mais **inatteignable** : aucun handler d'instruction (classe D10, côté parser cette fois) | `parse_wave_stmt` → `AST_WAVE` → `OP_WAVE` (209) → `gfa_sound()` | sonde `WAVE instruction` basculée `MANquant`→`OK` |
| **D15** | `PRINT USING "##.^^"; 12345` rendait `12.^^` littéral | seule la séquence **exactement** `^^^^` activait l'exposant ; les autres traversaient le formateur | toute **séquence de `^`** active le format exposant ; nombre de chiffres d'exposant = `carets − 1` ; mantisse ajustée à la largeur `#` avant le point (exemple du *GFA-Basic Compendium*) | sondes à sortie verrouillée : `16.00E+00`, `1.02E+03` ; `tests/test_using.bas` |
| **D21** | **latent, aucune sonde ne le voyait** : `gfa_lexer_peek_token` rembobinait `pos/line/column` après avoir scanné le token en avance, mais la branche `has_peek` de `gfa_lexer_next` adopte ce token **sans le re-scanner** → le scan suivant **réémettait le token peeké** | mon correctif W:/L: (qui peek dans `parse_builtin_call`) a fait rougir **10 tests `.bas`** le jour même : `STR$(f)` rendait `)` deux fois. La suite était verte depuis toujours : aucun de ses 427 assertions ne consommait un peek dans un contexte non ambigu. Les six sites existants de `peek_token` s'en sortaient par leurs propres rembobinages ou par chance | `peek_token` ne restaure plus que le token courant et l'état d'erreur : le curseur reste **volontairement** avancé après le token peeké (contrat `has_peek`) | 15 assertions dans `tests/test_lex.c` (54/54), **les deux faces** : peek consommé (`b` ne doit pas doubler) et peek non consommé (`)` ne doit pas doubler) |
| **D6 (partiel)** | `L:`/`W:` du manuel refusés en argument d'appel système ; `OPEN "O", #1, "CON:"` ouvrait un fichier nommé `CON:` | `TOK_L_COLON`/`TOK_W_COLON` déclarés mais **jamais émis** (classe D10 côté lexer) ; pas de flux périphérique dans `os_layer` | reconnaissance `L:`/`W:` dans `parse_builtin_call` (identité : valeurs internes 32 bits — les appels TOS émulés ne dérivent pas de pointeurs) ; `os_device_stream()` : `CON:`/`STD:`/`VID:` → stdout/stdin, `LST:`/`PRN:` → stderr, `AUX:`/`MID:`/`IKB:` → erreur 21 ; drapeau `is_device` : `CLOSE` ne `fclose` plus les flux standards | groupe de sondes **D6** : 8 sondes (préfixes, périphériques, `STDOUT-VIVANT` après `CLOSE`, rejet `AUX:`, `CALL` → D22) |

**Leçon de la passe — un API peut être cassé sans qu'aucun test ne le voie.**
D21 vivait dans `peek_token` depuis l'origine ; 427 assertions vertes ne prouvaient
que ce que la suite exerçait. La corruption n'apparaissait que pour un appeulant
**consommant** le peek puis poursuivant — motif inexistant avant W:/L:. Quand un
**correctif** fait rougir des tests sur des fichiers qui ne le concernent pas, la
première hypothèse est le terrain commun (ici `peek`), pas chacun des tests.

### Sixième passe du 2026-12-13 — Priorité B close, `SETDRAW` no-op démasqué, boussole **D23**

Les cinq items B sont câblés, chacun avec sa sonde basculée dans le même commit.
Mais le worth de la passe est ce que la vérification a révélé :

| Constat | Preuve | Correction |
|---------|--------|------------|
| **`SETDRAW` était un no-op** — et sa sonde disait « OK » depuis des semaines | la sonde vérifiait « ça s'exécute sans erreur », jamais l'effet. `OP_WINDOW_STMT` sub 7 tombait dans le `else` qui jette la pile | `SETDRAW x,y,w` écrit `turtle_x/y/angle` (le manuel : abréviation de `DRAW "MA",x,y,"TT",w`) ; sonde réécrite sur l'**effet** (`DRAW(0..2)` relit les valeurs) |
| **Boussole turtle inversée (D23)** : « TT 90 FD 10 » montait au lieu d'aller à droite | figure du node DRAW : 0 = haut, 90 = droite, sens **horaire** ; le code faisait `(cos, −sin)` — convention mathématique (0 = est, anti-horaire) | vecteur `(sin, −cos)` ; `RT` augmente / `LT` diminue, normalisé 0..359 ; 3 sondes (TT 90, RT/LT, `LT 10` depuis 0 = 350) |
| **Tampon de commande turtle non terminé** : les commandes à deux lettres (`FD`, `BK`…) ne partaient que **par hasard** | `char cmd[5]` déclaré par itération, seul `cmd[4]` était écrit ; les comparaisons testent `cmd[2] == '\0'` → lecture d'un octet **non initialisé** de la pile (classe ASan, jamais jouée) | le mot est terminé à sa longueur ; le cast `(int)` des coordonnées devient un arrondi (`cos(90°) = 6,1e-17` faisait passer y de 20 à 19) |
| **Init lazy de la tortue sur état tout-nul** : `SETDRAW 0,0,0` légitime expédiait la tortue au centre (160,100) angle 90 | `DRAW(0)` renvoyait 160/100 après `SETDRAW 0,0,0` | initialisation une fois pour toutes dans `gfa_runtime_init` |
| **`BOUNDARY` n'existe pas en 4 arguments** : la table B de l'audit 2026-10 inventait `BOUNDARY x1,y1,x2,y2` | node BOUNDARY : « `BOUNDARY n` … vsf_perimeter … n zero = no border, n non zero = border » | la **sonde a été corrigée avant l'implémentation** ; flag défaut 1 (défaut VDI 104), effet mesurable sur le contour des polygones remplis (pour un rectangle ou disque pleins, bordure = remplissage même pixel — limité et écrit) ; getteur + 3 assertions C |
| **`OP_PUSH_CONST` lit `operand.float_val`** : une constante poussée par `emit_int` revient en dénormal lu `0` | l'assertion `BOUNDARY 7 rallume` rougeait là où `BOUNDARY 0 eteint` passait **par coïncidence** | les tests C poussent leurs constantes par `emit_float` ; les vieux cas `emit_int(bc, OP_PUSH_CONST, …)` de test_gfx ne testaient donc que l'absence de crash — à revoir à l'occasion |

Leçon : une sonde qui vérifie « ça s'exécute » ne dit rien de l'effet. Les trois
défauts D23 vivaient derrière des sondes `OK` — c'est la forme **valeur**
(`DRAW(0)=…`) qui les a tués, rendue possible par B-5 lui-même.

### Septième passe du 2026-12-13 — tables VDI/AES indexées, payée en **D25**

Le manuel ne fait pas de `CONTRL` un énoncé d'initialisation (forme
`CONTRL ct(), 0` que l'audit 2026-10 croyait devoir exister) : node CONTRL,
« With an index after this function, the appropriate parameter block is
accessed directly. `CONTRL(2)=x is the same as DPOKE CONTRL+4,x` ». L'accès
indexé est donc une **équivalence d'adresse**, pas un sous-système : lecture
`CONTRL(i)` → `DPEEK(base + 2*i)`, écriture `CONTRL(i)=x` → `DPOKE(base +
2*i, x)` — désucrage pur parser, **zéro opcode**, et la convention d'octets
est par construction celle de `DPEEK`/`DPOKE` (le programme qui écrit par
l'un lit par l'autre : deux sondes franchissent les deux vues sur la MEME
case, leçon D17 appliquée avant d'écrire). Les sept tables sont couvertes
(`CONTRL/INTIN/INTOUT/PTSIN/PTSOUT/GINTIN/GINTOUT`, adresses dans
`src/runtime/vdi_addrs.h`, source unique partagée parser + VM). La forme
`CONTRL ct(), 0` hors manuel reste `MANquant`, désormais avec un message
plutôt qu'un no-op.

| Constat | Leçon |
|---------|-------|
| **D25 — fall-through C** : le premier `case` des tables indexées a été posé au MILIEU de la liste partagée de ~200 builtins qui se terminait par un `return` unique. Tous les appels parenthésés (`PEEK(…)`, `DPEEK(…)`) tombaient dans le `if` des tables et lisaient `DPEEK(2*adresse)` | une ligne fautive (`DPOKE 4100,1234`) **sans le mot-clé** rendait `0` ; l'investigation a d'abord cherché un bogue `DPOKE`/vmem là où le code exécuté n'avait rien à voir avec CONTRL. Insérer un `case` dans une **chute sans fin** (liste de labels partageant un seul corps) déplace le point d'entrée de TOUS les labels qui précèdent. Le groupe doit être posé **derrière le `return` final** de la liste, jamais dans son cours |
| Deuxième piège du même correctif : consommer le mot-clé avant de rappeler `parse_builtin_call`, qui le consomme lui-même — le second `next()` dévorait le jeton suivant | `parse_builtin_call` attend que le courant **soit** le mot-clé ; tout repli vers lui doit laisser le courant intact |
| Troisième : le désucrage construisait `AST_DPEEK`, que seul `cg_statement` connaissait — en position **expression**, `cg_expression` rendait 0 | le chemin « même AST que l'appel explicite » (`AST_CALL` + `TOK_DPEEK`) est le seul qui traverse les deux moitiés du codegen sans rien y ajouter |

Leçon de méthode, la plus chère de la journée : quand un symptôme apparaît
sur une ligne qui **ne contient pas** le mot-clé touché par le correctif, la
première hypothèse doit être que le correctif a déplacé du **contrôle de
flux** (switch, chute, chaîne de `case`), pas qu'il a cassé la sémantique de
la ligne. Trois reproductions successives sur des bancs d'essai différents
n'auraient rien donné : le banc d'essai était juste.

#### Septième passe, second tableau — `SHEL_*` réels, **D24**, et **D26** conçue puis fermée le jour même

`SHEL_FIND` cherche réellement le fichier (trouvé = 1, absent = 0 — l'invariant
du manuel, plus une valeur de stub) ; `SHEL_READ` remplit commande et paramètres
depuis l'arène du shell (`shel_env.c`, alimentée par l'argv du vrai processus) ;
`SHEL_GET`/`SHEL_PUT` lisent et écrivent le tampon interne. `SHEL_WRITE`,
`SHEL_SLEEP`, `FWATCH`, `REDIR`, `OVL*` restent des stubs documentés. Les sondes
`SHEL_FIND` sont devenues **auto‑suffisantes** : le programme de test crée son
fichier (`OPEN`/`KILL`), la valeur testée ne dépend donc plus de l'hôte.

| Constat | Leçon |
|---------|-------|
| **D24** : `PEEK($FFFFFE08)` plantait — l'implémentation convertissait l'adresse en pointeur hôte au lieu de masquer | la correction réelle était déjà posée (`vmem_wrap`) mais **les tests qui devaient la prouver n'avaient jamais été insérés** (le script d'insertion avait échoué sur un `
` dans une chaîne C, avalé par un `&&` dont la commande précédente était morte). Épinglés cette fois par les **vrais noms d'API** (`vmem_read_card`, pas `vmem_peek`) : deux erreurs de sémantique découvertes à l'exécution, que le test « écrit de tête » aurait cachées — `vmem` est **big-endian** (comme le 68000) et le masque est `VMEM_SIZE-1` = **20 bits** |
| Le plantage qui a occupé la soirée n'était **pas D24** : il se reproduisait avec le binaire HEAD pur | un crash *apparu après tes modifications* doit d'abord être **essayé sur HEAD** ; ici HEAD craquait pareil (`PELLIPSE` → stdout fichier) et la semaine de soupçons sur `shel_env.c` (le lien seul « suffisait ») reposait sur un banc où le comparant n'existait pas |
| `test_os` n'affichait pas la ligne `Resultat : n/n` que l'outillage compte ; les totaux documentés (441) derivaient du grep d'un autre fichier | le **compte d'assertions se lit à l'exécution**, suite par suite : 451 réelles (os 102, rt 208, lex 54, par 23, gfx 45, print 13, fatal 6) + **36** programmes `.bas` (le « 33 » que charriaient les docs était le compteur *interne* d'un `.bas`, pas le nombre de programmes) |
| **D26 conçu → FERMÉE le jour même** : le `free()` du bloc vmem cassait dans `ntdll!RtlFreeHeap` **seulement quand stdout était un fichier** ; muet à la page heap, au watchpoint d'en‑tête, à la page de garde. La première sortie de `make test-san` (le Makefile sait maintenant sanitizer **avec clang quand gcc est nu**) a nommé le coupable : le **remplissage** de `gfx_ellipse` — un `py` négatif évaluait `(size_t)py * g_width` en offset énorme, l'écriture se **repliait avant** le framebuffer, sur les méta‑données du tas. `PELLIPSE` passait `fill=1` alors que GEM dessine en **contour** (`pellipse` = outline, `pfellipse` = rempli, et GFA n'expose pas le second) | une écriture à adresse **repliée** est hors de portée de tout watchpoint posé sur une adresse connue — seul un outil qui vérifie **l'arithmétique d'adresse avant le write** (UBSan `pointer-overflow`, ASan) la voit. Les bornes sont remises aux deux remplissages (ellipse, polygone), `PELLIPSE` rendu au contour du manuel, le `free()` revenu et vérifié sous ASan. La suite entière (C + `.bas` + fixture FATAL) tourne désormais sous sanitizeurs et le job CI est **bloquant** |
| **`PCIRCLE` dessinait un cercle de rayon 1** : le codegen n'émettait pas le drapeau de remplissage et la VM dépilait le rayon comme drapeau — toujours vrai. Découvert en passant les 22 assertions `TEST_ASSERT(1, "…without crash")` de `test_gfx` à des **assertions d'effet** (`POINT`), et deux sondes (`PCIRCLE` centre allumé, `PELLIPSE` centre éteint — l'invariant du contour). `gfx_fill_circle` dessinait d'ailleurs des **anneaux** de Bresenham, pas un disque : le centre d'un « plein » restait vide | une assertion qui ne regarde que le code retour laisse vivre un cercle creux rempli d'anneaux ; la forme pleine du manuel (`PCIRCLE`) et la forme contour (`PELLIPSE`) sont maintenant toutes deux tenues par `POINT`, de part et d'autre |
| **UAF de `OP_INSERT_ELEM`** (`vm_statement.c`) : `vv` était libéré **puis** lu par `gfa_value_to_float(vv)` ; `test_new2026.bas` l'exécutait depuis toujours, la suite était verte | deuxième prise du premier jour de sanitisation : la valeur est lue **avant** la libération. Un opcode qui « rend 0 ou une valeur plausible » avec une lecture dans un bloc rendu ne se voit **qu'**avec des allocateurs méfiants |
| **`TIMER` débordé après 3 h** : `delta_ms * 200` dépasse `long` 32 bits au‑delà de 10 737 418 ms | UBSan l'a sonné, corrigé en 64 bits côté MSVC et par factorisation exacte (`200/1000 = 1/5`, `q*40` jamais débordé) côté C89 strict — l'arithmétique « petit signal × constante » mérite un regard 32 bits partout où le delta vient du mur |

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

> **Cette analyse a été corrigée le 2026-10-23 ; les trois trous restants
> (`MAT XCPY`forme manuelle, `3 * a()`, `ABS(a())`) le ont été le 2026-12-13 —
> voir « Cinquième passe » plus haut. Elle est conservée parce qu'elle
> est l'état d'un audit, et parce que deux de ses trois conclusions étaient fausses.
> Les causes réelles et les correctifs sont dans la section
> « Corrigés le 2026-10-23 (seconde passe) » ci-dessus ; les formes mesurées ici
> n'étaient pas toutes celles du cahier (`MAT a = CLR` n'existe pas, le cahier définit
> `MAT CLR a` — qui, lui, fonctionne).

**Cause mesurée le 2026-10-20 — deux défauts distincts.**

1. **[REPRIS] « Le second opérande des expressions n'arrive pas à l'opération. »
   **`b() + a()`
   rend `b()` (5), `a() - b()` rend `-b()` (−2), `b() * a()` et `ABS(a())` rendent `0` :
   quatre valeurs fausses, un seul pattern, celui d'un opérande lu dans une matrice
   vide. Le contrat du VM est pourtant explicite : pour `OP_MAT_ADD`/`SUB`/`MUL`
   (`src/runtime/vm_statement.c:1939-1947`), les deux sources sont des **noms de
   tableau**, `src1` porté par `operand2.index2` et `src2` **dé-pilé comme une
   chaîne**. Si ce qui est sur la pile n'est pas ce nom, `src2` reste `NULL` et
   l'opération porte sur une matrice de zéros — sans erreur.
   Ce n'est **pas** l'arithmétique qui est fausse : `matrix.c:175` calcule bien
   `mat_get(a,…) + mat_get(b,…)`. Et `CPY`/`TRANS`, qui ne composent pas deux
   opérandes, fonctionnent. Le point à instruire était donc le **câblage émis par
   codegen** (`src/codegen/codegen.c:1108-1117`), pas `matrix.c`.

   *C'était faux.* Le câblage était bon : `parse_mat` renseigne `node->cond` et le
   codegen pousse bien le nom. L'observation était juste (`b() + a()` rend `b()`),
   l'interprétation non : la cible étant realouee et remise a zero par
   `gfa_matrix_ensure` **avant** la lecture des sources, toute forme qui a la cible
   pour l'une des sources lisait des zeros. D'ou le `-2` de `a() - b()` (0 − 2), qui
   ne s'expliquait pas par un operande manquant mais parfaitement par un aliasing.
2. **[CONFIRMEE puis corrigee] Toute matrice créée par `MAT` est en base 0**
   (`v->value.arr.base = 0` dans `gfa_matrix_ensure`), alors que la variable `DIM`ée
   peut être en `OPTION BASE 1`. Une forme qui recrée le tableau de résultat (`CPY`,
   `TRANS`, les expressions) écrit donc dans un tableau dont les bornes ne
   correspondent plus à la déclaration — d'où l'erreur 16 de la sonde « MAT sous
   OPTION BASE 1 ». En revanche le `3 * a()` refusé n'a **rien à voir avec la base** :
   son RHS part en `MAT_OP_SET` avec un scalaire évalué à 0, et c'est le trou qui
   reste ouvert dans D8'.
3. **[RETIRE] « `DET` est un défaut distinct. »** La mesure utilisait
   `PRINT DET(a())`, qui rend `0`. Cette écriture n'est pas du GFA : le cahier
   (ligne 774) définit `MAT DET(a)`, et cette forme rend bien `-2` (sonde
   `MAT DET (valeur)`). `DET` nu n'est pas dans la table des mots-clés, donc il rend
   `0` comme n'importe quelle variable inconnue — comportement général du langage,
   pas un défaut de `MAT`. `MAT RANG` et `MAT NORM` sont justes eux aussi.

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

**Ce qui reste à réparer dans `MAT`, dans l'ordre** (les trois causes ci-dessus ont
été traitées le 2026-10-23, voir la section « seconde passe ») :

1. `MAT a = 3 * a()` — le produit d'une matrice par un scalaire, qui part aujourd'hui
   en `MAT_OP_SET` avec un scalaire valu 0 ;
2. `MAT XCPY(a(), …)` — défaut **D4**, mots-clés lexiqués mais sans chemin AST→opcode ;
3. les formes **hors cahier** `ABS`/`NEG`/`CON`/`IDENTITY`, qui ne méritent pas d'être
   implémentées mais méritent un refus : `MAT a = ABS(a())` met la matrice à zéro sans
   erreur, parce que `ABS` est un mot-clé scalaire et que la ligne se lit
   `MAT a = ABS(a)`.

Une re-audit complet des formes du cahier a été joué le 2026-10-23 : **les 14 formes
spécifiées sont justes** (`SET`, `CLR`, `ONE`, `CPY`, `ADD`, `SUB`, `MUL`, `TRANS`,
`INV`, `DET`, `QDET`, `RANG`, `NORM`, `PRINT`) — à vérifier avant d'ouvrir un nouveau
défaut `MAT`, la moitié de ceux qui l'ont été venaient d'une écriture hors spec.

### D10 → D16 en détail : l'audit « README vs binaire » du 2026-10-22, corrigé le 2026-10-23

Sept défauts d'une même famille, découverts de la même façon : le README ou ce
document annonce une fonction, **aucune sonde ne la regarde**, et le binaire fait
autre chose. La table « Ouverts » ci-dessus donne pour chacun la reproduction et la
cause ; cette section ne garde que ce qui ne tient pas dans une ligne de table.

**0. L'audit a aussi produit trois retraits.** Trois écarts annoncés avec l'assurance
« GFA fait autrement » sont en fait **conformes**, et c'est le cahier des charges qui
tranche, mieux que moi :

- **`BEEP 440,5` est rejeté, et c'est correct.** Le §8.18 du cahier définit `BEEP`
  **sans argument** (« signal sonore système ») ; fréquence et durée appartiennent à
  `SOUND canal, freq, duree, vol, enveloppe`, qui fonctionne. `parser.c:1094` est
  conforme à la spécification. La sonde `BEEP freq,duree` reste donc `MANquant`
  **sans que ce soit un défaut** : elle trace la limite, et son basculement en `OK`
  signalerait un vrai changement de spécification.
- **`KEY(n)`, `CONOUTI(n)` et `ON KEY(n) GOSUB` ne sont pas des syntaxes GFA.** Le
  cahier ne contient **aucune** ligne `KEY`, `CONOUTI` ni `ON KEY` : il définit
  `KEYDEF`/`KEYGET`/`KEYLOOK`/`KEYPAD`/`KEYPRESS`/`KEYTEST` (§8.20) et, côté AES,
  `ON MENU KEY GOSUB` (§8.19) — jamais `ON KEY(n)`. Ces mots sont des **extensions
  maison** de l'émulateur, en forme d'instruction ; leurs formes `...(n)` restent
  sondees `MANquant` comme trace, non comme promesse.
- **Le cahier ne détaille pas les formats de `PRINT USING`** (il n'en donne que la
  signature, §8.16). C'est le `README.md` qui liste `^^`. **D15** reste donc un écart
  *README vs binaire* : soit on l'implémente, soit on le retire du README — sans
  chercher une référence GFA qu'on ne peut pas sourcer.

**1. Le mode de panne de D10 est mécanique, donc vérifiable mécaniquement.** Un
mot-clé absent de la table de `keywords.c` ne provoque **aucune** erreur : le lexer
produit un identifiant, le parser accepte `identifiant(...)`, la VM rend `0`.
Comparaison menée le 2026-10-22 entre les `TOK_*` de `token.h` utilisés hors du lexer
et ceux qui ont une entrée dans la table. Résultat, hors ponctuation et tokens
synthétiques (`TOK_COMMA`, `TOK_ON_KEY`, `TOK_L_COLON`…) : `TOK_CEIL_TOK`,
`TOK_STICK_TOK`, `TOK_STRIG_TOK`, `TOK_PAD_TOK`, `TOK_TOUCH_TOK`.
`STICK`/`STRIG`/`PADX`/`TOUCH` ne sont revendiqués **ni par le README ni par ce
fichier** (ils n'existent que dans le cahier des charges) : pas de divergence
documentaire, mais ils partagent la cause de D10 et leur `case`
(`vm_builtin.c:918-919`) est du code mort. **Règle à en tirer** : avant tout `case
TOK_X` nouveau dans `parser.c` ou `vm_builtin.c`, vérifier que `{"X", TOK_X}` existe.

**2. ~~`EVERY`/`AFTER` (D11) ne sont pas « à finir », ils sont à brancher~~ — CORRIGÉ
le 2026-10-23, et la description ci-dessous sous-estimait le travail.** Il manque
deux choses, de deux côtés différents : (a) `vm_statement.c` ne transmet pas
l'étiquette (`gfa_every(ticks, 0)`) ; (b) le runtime n'enregistre jamais de callback,
alors que le mécanisme de déclenchement existe déjà et est appelé depuis la boucle
d'exécution (`gfa_events_poll()`, `runtime.c:197`). **Piege pour la sonde :** `PAUSE`
est une seule instruction, donc la boucle de la VM ne repasse pas par
`gfa_events_poll()` pendant qu'il attend — une sonde `EVERY` + `PAUSE` ne prouverait
rien, même après réparation. D'où la boucle `FOR` de 2000 iterations (~85 ms pour
~10 ms d'intervalle demandé) des sondes `D11` ; elle doit rester courte, la sonde en
exécute 118 — dont six qui attendent sur stdin (15 s de timeout chacune).

**3. D14 est un défaut de contrat, pas de valeur.** Un builtin appelé en expression
doit dépiler ses arguments puis rendre la sienne. Les stubs `SHEL_*` rendent la leur
sans dépiler : la valeur imprimée est le dernier argument, et surtout la pile garde
une valeur fantôme. **Test d'écriture à retenir : essayer le stub avec et sans
argument** (`SHEL_FIND` → 1, `SHEL_FIND(0)` → 0) ; l'écart entre les deux *est* le
défaut.

**4. Deux défauts « juste mais pas propre », invisibles à une sous-chaîne attendue :**
`KEY n,s$` (le marqueur de fin est bien là, `abc` aussi) et `PRINT AT` (le texte est
bien positionné, `Y#"` aussi). C'est pour eux qu'existe le statut **`POLLUTION`** :
la valeur attendue est contrôlée **puis** une sous-chaîne interdite cherchée ; une
sonde déjà en échec n'est pas doublement marquée.

**Ordre d'exécution retenu, et où on en est** (du faux silencieux au cosmétique) :
**D10 ✅** (deux lignes de câblage, deux fausses valeurs tuées) → **D14 ✅** (dépiler
`argc` dans les cinq stubs) → **D13 ✅** (`KEY n,s$` silencieux, alimente `keybuf`) →
**D16 ✅** (`ESC Y` sous `#ifdef GFA_TARGET_MINT`) → **D11 ✅** (callback enregistré,
GOSUB joué entre deux instructions, `PAUSE`/`DELAY` qui pollent). C'était le plus
structurel du lot, et le seul dont la cause était **trois défauts** au lieu d'un — dont
un que la description initiale ne voyait pas : même correctement branché, un callback C
ne peut pas reprendre le fil d'une boucle d'interprétation. → **D12 ⏳** (handler
d'instruction `WAVE`) →
**D15 ⏳** (format `^`, ou le retirer du README).

## 🟢 Priorité C — restant après la décision produit du 2026-12-13

> **Décision produit (2026-12-13) : console + framebuffer ANSI.** PhoenixBasic
> ne supporte **pas** les fenêtres GEM. Ce gel levé, les items concernés ne
> sont plus « à faire » : les stubs AES/VDI deviennent le **contrat documenté**
> (valeurs factices inoffensives, sondées `STUB`), et aucun backend Fenêtre/
> GRAF/objet-tree n'est écrit — volontairement, pas par retard.

| # | Domaine | État réel vérifié | Reste |
|---|---------|-------------------|-------|
| **C1** | **GEM AES** (~45 fonctions) | ⏸️ **clos par la décision produit** : stubs retournant des valeurs factices inoffensives (`APPL_INIT()`→1, `WIND_OPEN(7,…)`→7), sondés `STUB`. Les énoncés `WINDOW`/`CLEARW`/`TITLEW` existants dessinent dans le framebuffer ANSI — c'est le produit | Rien : l'arbre `OBJECT` et les événements GEM sont **hors périmètre** par décision, pas par dette |
| **C2** | `ON MENU …` (6 variantes) | ⏸️ **clos par la même décision** (dépendait de C1) : parsé, sans effet — documenté comme tel | Rien |
| **C3** | **VDI** (`CONTRL`, `INTIN/INTOUT/PTSIN/PTSOUT`, `V_*`) | ✅ **accès indexé fait le 2026-12-13** : `CONTRL(i)`, `INTIN(i)`, `INTOUT(i)`, `PTSIN(i)`, `PTSOUT(i)`, `GINTIN(i)`, `GINTOUT(i)` en lecture ET en écriture, désucrés `DPEEK`/`DPOKE(base+2*i)` — équivalence exacte du node CONTRL, parité vérifiée à l'effet sur la même case (3 sondes). Les mots nus rendent l'adresse de table ; les blocs mémoire sont la vmem (`PEEK`/`DPOKE` y ont accès) | La forme `CONTRL ct(), 0` de l'audit **n'existe pas au manuel** : reste `MANquant` avec message d'erreur plutôt que no-op. `WORK_OUT` nu : adresse factice, hors indexation (le manuel ne l'indexe pas) |
| **C4** | **MAT** | ✅ **clos le 2026-12-13** : les 14 formes du cahier §11.2 sont justes et sondées (`ADD`/`SUB`/`MUL`/`DET`/`RANG`/`NORM`/`INV`/`READ`/`BASE`/…), plus `XCPY` selon le manuel et le produit scalaire ; `ABS(matrice)`, forme hors cahier, est refusée explicitement | Rien |
| **C5** | **Fichiers random** `FIELD`/`GET#`/`PUT#`/`LSET`/`RSET`/`RECORD` | ✅ **fait le 2026-10-23** : table de champs par canal, buffer à la taille de l'enregistrement, `LSET`/`RSET` justifiés, `RECORD #n,r`, numérotation 1-based | La forme `FIELD #n, num AT(pointeur)` du manuel (variables numériques dans l'enregistrement) reste hors périmètre |
| **C6** | **Shell / processus** | ✅ `SYSTEM`, `EXEC`, `CHAIN` (testé) ; ✅ `SHEL_ENVRN`. ✅ **D14 corrigé le 2026-10-23** (dépilation `argc_call`) puis **réellement implanté le 2026-12-13** : `SHEL_FIND` cherche le fichier (1/0, invariant du manuel), `SHEL_READ` remplit commande+paramètres depuis l'argv du processus hôte (`shel_env.c`), `SHEL_GET`/`SHEL_PUT` lisent/écrivent le tampon interne. ⏳ restent stubs : `SHEL_WRITE`, `SHEL_SLEEP`, `FWATCH`, `REDIR`, `OVL*` ; `MERGE` est **no-op silencieux** | `SHEL_WRITE`, `MERGE` (sémantique sans table de lignes à définir) |
| **C7** | **`W:` / `L:`** | ✅ **la forme du manuel est faite le 2026-12-13** : préfixes `L:`/`W:` en argument d'appel système (`XBIOS(5,L:x,…)`), sondées D6. ⏳ le passage typé **par référence** de `PROCEDURE` (`W:incw(x)`) reste sans effet — mais le manuel ne documente `L:`/`W:` **que** pour les appels système et `CALL` : cette attente n'a pas de source | Avant d'écrire du code : **trouver la référence** GFA qui définit ce passage (règle AGENTS : citer avant d'ouvrir). À défaut, clore comme « hors manuel » et retirer la sonde C7 de l'attente |
| **C8** | **TOS** (GEMDOS/BIOS/XBIOS étendu) | ✅ **26 appels GEMDOS réels** dans `tos.c` (+ 5 BIOS, + 8 XBIOS), `GEMDOS()/BIOS()/XBIOS()` émis. ⏳ le reste de la table → `-32` (EINVFN) | `Fgetdta/Fsetdta/Fsfirst/Fsnext`, XBIOS `Setscreen/Setpalette`, `Pexec` (optionnel) |

---

## Fichiers à toucher par priorité

| Fichier | À faire | C |
|---|---|---|
| `src/runtime/vm_statement.c` | ✅ `OP_RESUME` (**D5**), `MAT CLR/ONE/CON/ABS` (**D8'**) faits | fenêtres AES/VDI : clos par décision 2026-12-13 |
| `src/io/files.c` + `src/runtime/vm_statement.c` | ✅ fait le 2026-10-23 : `;`/`,` de `PRINT #` avec colonne d'impression par canal (**D18**) ; `EOF` sur la position du pointeur (**D19**) ; `LOC` en octets (**D20**) | buffer champs random I/O (**D3**) — `BGET`/`BPUT` (**D1**) n'avait rien à corriger |
| `src/lexer/keywords.c` | ✅ fait le 2026-10-23 : `{"CEIL", TOK_CEIL_TOK}` (**D10**) ; `tools/check_keywords.py` bloque désormais tout `TOK_` câblé mais non lexé | mapper `STICK`/`STRIG`/`PAD`/`TOUCH` le jour où ils doivent être revendiqués |
| `src/parser/parser.c` | ✅ `FIELD` multi-champs et `RECORD` le 2026-10-23 (**D2**) · `MAT XCPY`/`NEG`/`CLR` (**D4**, **D8'**), scalaire `MAT a = 3*a()` (**D8'**), handler d'instruction `WAVE` (**D12**), préfixes `L:`/`W:` en argument d'appel système le 2026-12-13 (**D6**), `POLYLINE n,x(),y() OFFSET`, `CALL` parsé + refus erreur 9 (**D22**), tables VDI/AES indexées `CONTRL(i)…` (désucrage DPEEK/DPOKE, **D25** payée en route) le 2026-12-13 | `SHEL_*`, `MERGE` |
| `src/codegen/codegen.c` | câbler le **nom du second opérande** des expressions `MAT` (`codegen.c:1108-1117`, **D8'**), handlers `BITBLT`/`VSETCOLOR`/`ARECT`/`BOUNDARY`/`DRAW(q)` (B-1…B-5) | call frames typés (**si** une source GFA les définit) |
| `src/runtime/vm_builtin.c` | ✅ fait le 2026-10-23 : `case TOK_CINT` (**D10**), stubs `SHEL_*` qui dépilent `argc` (**D14**), `KEY n,s$` sans echo (**D13**) | SHEL_* / MERGE (fenêtres AES/VDI : clos par décision) |
| `src/runtime/vm_statement.c` + `src/events/events.c` | ✅ **fait le 2026-10-23** : étiquette résolue, callback enregistré, GOSUB joué par la boucle VM (`timer_pending_ip`) | `ON MENU`, break |
| `src/utils/os_layer.c` | ✅ fait le 2026-10-23 : `ESC Y` (VT-52) sous `#ifdef GFA_TARGET_MINT` seulement (**D16**) · fait le 2026-12-13 : périphériques `CON:`/`STD:`/`VID:`/`LST:`/`PRN:` et garde `fclose` sur les flux standards (**D6**) | domaine `__unix__` ; périphériques série `AUX:`/`MID:`/`IKB:` |
| formatage `PRINT` (`vm_statement.c`, `tests/test_print.c`) | format `^` (exposant) de `PRINT USING` (**D15**) | — |
| `src/graphics/gfx.c/h` | `gfx_boundary` (B-4), capture/restaure pour `BITBLT` (B-1) | backend VDI |
| `tools/probe_features.py` | sondes B-1…B-5 ; une sonde `MAT` pour `INV`/`RANG`/`NORM`/`INPUT` | AES/VDI sémantiques |
| `src/builtins/matrix.c` | ✅ fait le 2026-10-23 : `mat_offset` unique aligné sur le VM (**D17**), tampon de calcul anti-aliasing (`mat_result_new`/`_store`, **D8'**), base héritée au lieu de 0 en dur (**D8'**), `MAT READ` sur la table DATA du bytecode | produit scalaire × matrice, `INV`/`RANG`/`NORM` au-dela de 32x32 |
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
| `-MMD -MP` (`DEPFLAGS`) | ✅ | Les dépendances d'en-têtes sont générées par le compilateur. Avant : toute règle objet dépendait de `$(wildcard src/*/*.h)`, donc toucher `gfx.h` recompilait les **20** modules de `SRCS` ; aujourd'hui 5 fichiers pour `gfx.h` (`gfx.c`, `main.c`, `runtime.c`, `vm_builtin.c`, `vm_statement.c`) et **7** pour `runtime.h`. Variable séparée de `CFLAGS` parce que la CI passe `CFLAGS=...` en ligne de commande, ce qui annule tout `+=` du Makefile. |
| `make probe` / `make probe-md` | ✅ | Enveloppe de `tools/probe_features.py` (construit l'exécutable avant). **173 sondes** au 2026-12-14 ; statuts `OK` / `VALUE` / `POLLUTION` / `PARSE` / `RUNTIME` / `CRASH` / `TIMEOUT`. Une sonde peut **interdire une émission** (6ᵉ élément — seul mode qui voie une pollution comme l'écho de `KEY n,s$`) et **injecter stdin** (7ᵉ élément : c'est ce qui prouve `INPUT`, `LINE INPUT`, `INPUT #`, `LINE INPUT #` et révèle D17). |
| `make lint` | ✅ | Enveloppe de `tools/check_keywords.py` : **549 tokens**, aucun `TOK_*` câblé dans `parser.c`/`vm_builtin.c` sans entrée dans `keywords.c` — la classe exacte de **D10**. La dette assumée est dans `ALLOWLIST`, une raison par entrée. Intégré à `make test-all` et à la CI. |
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
2. **Écarts sémantiques ensuite : D8' → D10 → D14 → D5 → D4** (D1 retiré : double
   fausse alerte ; D2 et D3 corrigés dans la quatrième passe).
   Une instruction acceptée qui ne fait pas ce qu'elle promet (`MAT a = b() + a()` qui
   rend `5` au lieu de `7`, `CEIL(2.1)` qui rend `0`, `EVERY` qui ne déclenche rien)
   est plus grave qu'une instruction refusée. Les sondes des deux lots sont écrites
   (`MAT` : 16 formes dont 9 avec valeur attendue ; D10…D16 : 19 sondes dont 2
   `POLLUTION`). **Le premier travail est maintenant le code**, et D10 tient
   littéralement en deux lignes : `{"CEIL", TOK_CEIL_TOK}` dans `keywords.c`, un
   `case TOK_CINT` dans `vm_builtin.c`. Voir « **D8' en détail** » et
   « **D10 → D16 en détail** » plus bas.
3. **Puis B-1…B-5** (~1 jour) : la Priorité B est alors **fermée** et le BASIC
   « console + graphique ANSI » complet.
4. **Trancher la question AES (C1)** avant tout développement : c'est un produit
   différent (boucle d'événements, fenêtres, ressources `.RSC`) du REPL console.
   Tant que la décision n'est pas prise, C1/C2/C3 restent gelés.
5. **Discipline de la sonde** — c'est ce qui a menti entre août et octobre 2026 :
   une ligne ✅ exige une sonde qui **compare une valeur**, pas seulement « ça ne
   plante pas ». Les sondes `MAT` sans `expect` de ce fichier sont exactement le
   piège qui a produit la fausse couverture C4.
