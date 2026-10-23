# -*- coding: utf-8 -*-
"""Met a jour la documentation apres la correction de D11 (EVERY / AFTER)."""
import io

def patch(path, pairs):
    with io.open(path, encoding='utf-8') as f:
        s = f.read()
    for old, new in pairs:
        n = s.count(old)
        if n != 1:
            raise SystemExit('%s : %d occurrence(s) de %r' % (path, n, old[:70]))
        s = s.replace(old, new)
    with io.open(path, 'w', encoding='utf-8') as f:
        f.write(s)
    print('%s : %d remplacements' % (path, len(pairs)))

def insert_after_line(path, needle, added):
    with io.open(path, encoding='utf-8') as f:
        lines = f.readlines()
    hits = [i for i, l in enumerate(lines) if needle in l]
    if len(hits) != 1:
        raise SystemExit('%s : %d lignes contenant %r' % (path, len(hits), needle))
    lines.insert(hits[0] + 1, added + '\n')
    with io.open(path, 'w', encoding='utf-8') as f:
        f.writelines(lines)
    print('%s : ligne inseree' % path)

# ---------------------------------------------------------------- PLAN.md
patch('PLAN.md', [
    ("""make test-all` (exit 0, 408 assertions
> C + 32 programmes `.bas`), `make probe` (exit 0, **125 sondes**)""",
     """make test-all` (exit 0, 413 assertions
> C + 32 programmes `.bas`), `make probe` (exit 0, **128 sondes**)"""),

    ("""> Compteur : **11 défauts ouverts** (était 15). Restent du lot du 2026-10-22 :
> **D11** (`EVERY`/`AFTER`), **D12** (`WAVE`) et **D15** (`PRINT USING "^^"`).""",
     """> Compteur : **10 défauts ouverts** (était 15). Restent du lot du 2026-10-22 :
> **D12** (`WAVE`) et **D15** (`PRINT USING "^^"`) — **D11** (`EVERY`/`AFTER`) est passé
> de l'autre côté dans la seconde passe de la journée."""),

    ("""mingw32-make test-all      →  exit 0   (408 assertions C exécutées + 32 programmes .bas)
python tools/probe_features.py → exit 0   (125 sondes, 0 écart doc/binaire)""",
     """mingw32-make test-all      →  exit 0   (413 assertions C exécutées + 32 programmes .bas)
python tools/probe_features.py → exit 0   (128 sondes, 0 écart doc/binaire)"""),

    ("""| 🔴 Défauts | **11 ouverts** | D1…D6, D7′, D8′ + **D11, D12, D15** (sur les 7 ouverts le 2026-10-22 ; **D10, D13, D14, D16 sont corrigés le 2026-10-23**, voir ci-dessous).""",
     """| 🔴 Défauts | **10 ouverts** | D1…D6, D7′, D8′ + **D12, D15** (sur les 7 ouverts le 2026-10-22 ; **D10, D11, D13, D14, D16 sont corrigés le 2026-10-23**, voir ci-dessous)."""),

    ("""**État 2026-10-23 : 125 sondes, 125 cohérentes, 0 écart → exit 0**, et `make lint`""",
     """**État 2026-10-23 : 128 sondes, 128 cohérentes, 0 écart → exit 0**, et `make lint`"""),

    ("""**Déclassé également :** `EVERY` et `AFTER` arment le timer mais ne déclenchent
**jamais** le handler → **D11**.""",
     """**Déclassé également :** `EVERY` et `AFTER` arment le timer mais ne déclenchent
**jamais** le handler → **D11**, corrigé dans la seconde passe du même jour."""),

    ("""| **D11** | `EVERY` / `AFTER` sont acceptés, le timer est armé, **le handler ne s'exécute jamais** — aucun son, aucun message, aucun code retour | `EVERY 2 GOSUB t` puis 2000 iterations (~85 ms, soit 17 fois l'intervalle demandé) : `t:` jamais entrée | `vm_statement.c:1196/1203` appelle `gfa_every(ticks, 0)` / `gfa_after(ticks, 0)` : **l'étiquette `GOSUB` n'est pas transmise** (0 en dur) et surtout **`gfa_events_register()` n'est appelée de nulle part**, donc `gfa_events_poll()` (`events.c:236`) trouve `callbacks[GFA_EVENT_EVERY] == NULL` et ne déclenche rien | **Élevé** : un programme piloté par le temps ne fait rien, et n'en dit rien. Ni test `.bas` ni sonde n'utilisait `EVERY`/`AFTER` avant cette passe |
""", ""),

    ("""**2. `EVERY`/`AFTER` (D11) ne sont pas « à finir », ils sont à brancher.** Il manque""",
     """**2. ~~`EVERY`/`AFTER` (D11) ne sont pas « à finir », ils sont à brancher~~ — CORRIGÉ
le 2026-10-23, et la description ci-dessous sous-estimait le travail.** Il manque"""),

    ("""**D16 ✅** (`ESC Y` sous `#ifdef GFA_TARGET_MINT`) → **D11 ⏳** (brancher callback +
étiquette — le plus structurel du lot) → **D12 ⏳** (handler d'instruction `WAVE`) →""",
     """**D16 ✅** (`ESC Y` sous `#ifdef GFA_TARGET_MINT`) → **D11 ✅** (callback enregistré,
GOSUB joué entre deux instructions, `PAUSE`/`DELAY` qui pollent). C'était le plus
structurel du lot, et le seul dont la cause était **trois défauts** au lieu d'un — dont
un que la description initiale ne voyait pas : même correctement branché, un callback C
ne peut pas reprendre le fil d'une boucle d'interprétation. → **D12 ⏳** (handler
d'instruction `WAVE`) →"""),

    ("""| `src/runtime/vm_statement.c` + `src/events/events.c` | transmettre l'étiquette `GOSUB` de `EVERY`/`AFTER` et enregistrer le callback consommé par `gfa_events_poll()` (**D11**) | `ON MENU`, break |""",
     """| `src/runtime/vm_statement.c` + `src/events/events.c` | ✅ **fait le 2026-10-23** : étiquette résolue, callback enregistré, GOSUB joué par la boucle VM (`timer_pending_ip`) | `ON MENU`, break |"""),

    ("""**125 sondes** au 2026-10-23 ; statuts `OK`""",
     """**128 sondes** au 2026-10-23 ; statuts `OK`"""),

    ("""2. **Écarts sémantiques ensuite : D8' → D10 → D14 → D1 → D2 → D3 → D11 → D5 → D4.**""",
     """2. **Écarts sémantiques ensuite : D8' → D10 → D14 → D1 → D2 → D3 → D5 → D4.**"""),

    ("""   annoncés pendant deux mois sans jamais avoir fonctionné (D11 à D13).""",
     """   annoncés pendant deux mois sans jamais avoir fonctionné (D11 à D13). **Et un
   garde-fou peut être aveugle lui-même** : la première version du test de convention de
   stockage reposait sur `MAT CPY`, qui lit et écrit avec la MEME convention — une copie
   est invariante par permutation, donc le test passait même avec la transposée
   réinjectée. C'est `MAT ONE` sur 2×3, opération non invariante, qui attrape la
   régression (vérifié en la réinjectant). Leçon : **prouver qu'un test échoue avant de
   lui faire confiance** — la même règle que pour une sonde, appliquée aux tests C."""),
])

patch('PLAN.md', [(
    """| *(sans ID)* | `DATA 1 : READ x : READ y` rendait `y = 0` en silence |""",
    """| **D11** | `EVERY` / `AFTER` | Trois maillons manquaient, pas un : (1) `gfa_events_register()` n'était appelée de nulle part, donc `gfa_events_poll()` trouvait `callbacks[GFA_EVENT_EVERY] == NULL` ; (2) l'étiquette `GOSUB` était écrasée à `0` dans `gfa_every(ticks, 0)` ; (3) **rien ne permettait à un callback C de reprendre le fil du bytecode** — un callback ne peut pas « revenir » dans une boucle d'interprétation. Le troisième est le défaut réel, et le seul que la lecture du source ne montrait pas : le module `events` savait QUAND déclencher, jamais COMMENT. Depuis : le callback dépose l'étiquette résolue dans `rt->timer_pending_ip[]` et la boucle d'exécution joue le GOSUB **entre deux instructions** (jamais au milieu, ce qui casserait l'instruction en cours) ; `PAUSE` et `DELAY` pollent aussi, par tranches de 20 ms | Les handlers tournent : `EVERY` se répète, `AFTER` une seule fois, et une étiquette inconnue donne l'erreur 20 au lieu du silence |
| *(sans ID)* | `DATA 1 : READ x : READ y` rendait `y = 0` en silence |""")])

# ---------------------------------------------------------------- README.md
patch('README.md', [
    ("""mingw32-make test-all   # 408 assertions C exécutées (7 suites) + 32 programmes BASIC""",
     """mingw32-make test-all   # 413 assertions C exécutées (7 suites) + 32 programmes BASIC"""),
    ("""| **Événements** | ON ERROR, ERROR, ERR, RESUME NEXT, FATAL, PAUSE, DELAY, WAIT ; `EVERY` / `AFTER` sont acceptés et arment le timer mais **le handler ne se déclenche jamais** (D11) ; `ON BREAK` et `ON KEY GOSUB` parsés sans effet (D3) |""",
     """| **Événements** | ON ERROR, ERROR, ERR, RESUME NEXT, FATAL, PAUSE, DELAY, WAIT ; `EVERY` (périodique) et `AFTER` (une seule fois) **déclenchent bien le `GOSUB`** — corrigé le 2026-10-23 : le timer était armé, le callback jamais enregistré, et rien ne permettait à un callback C de reprendre le fil du bytecode ; `PAUSE` et `DELAY` laissent passer les timers ; `ON BREAK` et `ON KEY GOSUB` parsés sans effet (D3) |"""),
    (""" ├── events/        (ON ERROR ; timers EVERY/AFTER non dispatchés, D11)""",
     """ ├── events/        (ON ERROR ; timers EVERY/AFTER, GOSUB joué par la boucle VM)"""),
    ("""`W:`/`L:`, `SHEL_*`, `MERGE`, TOS étendu), et surtout **11 défauts ouverts** — dont""",
     u"`W:`/`L:`, `SHEL_*`, `MERGE`, TOS étendu), et surtout **10 défauts ouverts** — dont"),
])

# ----------------------------------------------------------------- TODO.md
patch('TODO.md', [
    ("""- **11 défauts ouverts** : D1, D2, D3, D4, D5, D6, D7′, D8′, D11, D12, D15.""",
     """- **10 défauts ouverts** : D1, D2, D3, D4, D5, D6, D7′, D8′, D12, D15."""),
])

# --------------------------------------------------------------- AGENTS.md
patch('AGENTS.md', [
    (""" │                   non dispatchés : défaut D11 de PLAN.md)""",
     """ │                   dispatchés : le GOSUB est joué par la boucle VM)"""),
    ("""make test-all # Toutes les suites : 408 assertions C + 32 programmes BASIC (100 %)""",
     """make test-all # Toutes les suites : 413 assertions C + 32 programmes BASIC (100 %)"""),
    ("""make probe        # ou : python tools/probe_features.py — 125 sondes""",
     """make probe        # ou : python tools/probe_features.py — 128 sondes"""),
    ("""  externe. Sept suites : `test_os` (102 assertions), `test_rt` (183),""",
     """  externe. Sept suites : `test_os` (102 assertions), `test_rt` (188),"""),
    ("""- État : `make test-all` = **lint** + **408 assertions C exécutées** (somme des `n/n`""",
     """- État : `make test-all` = **lint** + **413 assertions C exécutées** (somme des `n/n`"""),
    ("""  `MAT PRINT a()` rend la meme ligne dans les deux conventions.""",
     """  `MAT PRINT a()` rend la meme ligne dans les deux conventions.
- **Le garde-fou est dans `tests/test_rt.c` (`test_matrix_layout`)** : il écrit par la vue
  `a(r,c)` et relit par la vue MAT. Il fallait une opération **non invariante par
  permutation** : `MAT CPY` lit et écrit avec la MEME convention, donc une copie reste
  correcte même quand les deux vues sont d'accord entre elles et fausses vis-à-vis de la
  VM. C'est `MAT ONE` sur 2×3 qui attrape la régression (vérifié en la réinjectant). La
  fonction morte `gfa_var_array_get_element` portait d'ailleurs la formule inverse —
  alignée le 2026-10-23 pour qu'il n'existe plus qu'une convention en tête."""),
])
