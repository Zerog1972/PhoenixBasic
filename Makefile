# Makefile - GFA Basic 3.5 Emulator (C89)
# ========================================
# Le code est C89 strict et portable :
#   - hote de developpement : gcc --ansi -pedantic-errors (Windows/Unix)
#   - Atari ST : compilateur Pure C 1.1 (voir cible "atari" et GFABASIC.PRJ)
#
CC       = gcc
CFLAGS   = -ansi -pedantic-errors -Wall -Wextra -O2

# --- Dependances d'en-tetes automatiques ------------------------------------
# -MMD ecrit un .fichier.d a cote de chaque .o, -MP evite l'erreur « No such file
# or directory » quand un .d reference un en-tete supprime. Avant cela la regle
# dependait de $(wildcard src/*/*.h) : changer gfx.h recompilait les 20 modules.
# Variable separee et non CFLAGS += parce que la CI passe CFLAGS="..." sur la
# ligne de commande, ce qui rend tout += dans le Makefile inoperant.
DEPFLAGS = -MMD -MP

INCLUDES = -Isrc/utils -Isrc/builtins -Isrc/io -Isrc/events -Isrc/sound \
           -Isrc/tos -Isrc/runtime -Isrc/memory -Isrc/lexer -Isrc/parser \
           -Isrc/codegen -Isrc/graphics

# Pas de dependance externe : uniquement libc C89
GFX_LIBS  =

BUILDDIR  = build
TESTDIR   = tests

# --- Commandes portables Windows (cmd) / Unix (sh/bash) ---
# Utilise $(SHELL) plutot que $(OS) : sous MSYS2/cygwin, OS=Windows_NT
# mais SHELL=/bin/sh. Il faut donc detecter le shell Unix si present.
ifneq ($(findstring sh,$(SHELL)),)
  MKDIR  = mkdir -p
  TOUCH  = touch
  RMDIR  = rm -rf
  RM     = rm -f
else
  MKDIR  = mkdir
  TOUCH  = type nul >
  RMDIR  = rmdir /S /Q
  RM     = del /Q
endif

# --- Suffixe executable -----------------------------------------------
# MinGW (comme MSVC) produit <nom>.exe meme quand le -o ne le porte pas.
# Sans suffixe, une cible qui depend de l'application n'est jamais satisfaite :
# « No rule to make target 'build/gfabasic' » sous Windows, donc test-bas et
# test-all impossibles. On interroge la chaine d'outils quand un shell POSIX est
# disponible : sous MSYS2/Git-Bash, OS=Windows_NT ne renseigne pas le compilateur.
ifneq ($(findstring sh,$(SHELL)),)
  EXE := $(shell $(CC) -dumpmachine 2>/dev/null | grep -i mingw >/dev/null && echo .exe)
else
# cmd.exe : plate-forme Windows, chaine d'outils Windows
  EXE = .exe
endif

# Tous les .c et leurs objets
SRCS = src/utils/os_layer.c src/builtins/strings.c src/builtins/gfamath.c \
       src/builtins/bit_ops.c src/builtins/matrix.c \
       src/io/files.c src/events/events.c src/sound/sound.c src/tos/tos.c \
       src/runtime/runtime.c src/runtime/vm_builtin.c src/runtime/vm_statement.c \
       src/runtime/vmem.c src/runtime/shel_env.c src/memory/memory.c \
       src/lexer/keywords.c src/lexer/lexer.c \
       src/parser/ast.c src/parser/parser.c \
       src/codegen/codegen.c \
       src/graphics/gfx.c

# En-tetes : toute modification d'un .h force la recompilation de tous
# les objets (grossier mais fiable — aucun tracking fin de dependances).
# Les .d generationnels (DEPFLAGS) remplacent la dependance globale aux en-tetes.

OBJS = $(patsubst src/%.c,$(BUILDDIR)/%.o,$(SRCS))

# Application principale
APP = $(BUILDDIR)/gfabasic$(EXE)

# Binaire execute par les recettes de test. Par defaut celui du build normal ;
# test-san le remplace par la version instrumentee (meme boucle, meme oracle).
APP_RUN = $(APP)

# cmd.exe n'accepte pas les barres obliques dans le nom d'un programme lance :
# variante a barres inverse utilisee par les recettes tournees sous cmd.
ifneq ($(findstring sh,$(SHELL)),)
  APPCMD = $(APP)
else
  APPCMD = $(subst /,\,$(APP))
endif

.PHONY: all app runtime lint test-os test-rt test-lexer test-parser test-tos-gfx test-print test-fatal test-bas test-all test-san probe probe-md clean distclean

all: app
	@echo "=========================================="
	@echo " GFA Basic 3.5 - $(APP)"
	@echo " Usage: $(APP) [fichier.bas]"
	@echo "=========================================="

# Regle explicite sur le fichier du binaire : sans elle, les cibles de test qui
# dependent de $(APP) echouent (« No rule to make target ... ») car une cible
# nommee « app » ne declare aucun fichier produit.
$(APP): $(OBJS) src/main.c
	-@$(MKDIR) $(BUILDDIR)
	$(CC) $(CFLAGS) $(INCLUDES) -o $(APP) src/main.c $(OBJS) -lm
	@echo "Application built: $(APP)"

app: $(APP)

runtime: $(OBJS)
	@echo "All modules compiled ($(words $(OBJS)) objects)."

# Regle generique : les dependances d'en-tetes viennent du .d genere par -MMD
$(BUILDDIR)/%.o: src/%.c | $(BUILDDIR)/dirs
	$(CC) $(CFLAGS) $(DEPFLAGS) $(INCLUDES) -c $< -o $@

$(BUILDDIR)/dirs:
	-@$(MKDIR) $(BUILDDIR)/utils $(BUILDDIR)/builtins $(BUILDDIR)/io
	-@$(MKDIR) $(BUILDDIR)/events $(BUILDDIR)/sound $(BUILDDIR)/tos
	-@$(MKDIR) $(BUILDDIR)/runtime $(BUILDDIR)/memory
	-@$(MKDIR) $(BUILDDIR)/lexer $(BUILDDIR)/parser $(BUILDDIR)/codegen
	-@$(MKDIR) $(BUILDDIR)/graphics
	-@$(TOUCH) $(BUILDDIR)/dirs

# Tests
test-os: $(BUILDDIR)/utils/os_layer.o $(TESTDIR)/test_os.c
	$(CC) $(CFLAGS) -Isrc/utils -o $(BUILDDIR)/test_os$(EXE) $(TESTDIR)/test_os.c $(BUILDDIR)/utils/os_layer.o -lm
	@$(BUILDDIR)/test_os$(EXE)

test-rt: $(OBJS) $(TESTDIR)/test_rt.c
	$(CC) $(CFLAGS) $(INCLUDES) -o $(BUILDDIR)/test_rt$(EXE) $(TESTDIR)/test_rt.c $(OBJS) -lm
	@$(BUILDDIR)/test_rt$(EXE)

test-lexer: $(OBJS) $(TESTDIR)/test_lex.c
	$(CC) $(CFLAGS) $(INCLUDES) -o $(BUILDDIR)/test_lex$(EXE) $(TESTDIR)/test_lex.c $(OBJS) -lm
	@$(BUILDDIR)/test_lex$(EXE)

test-parser: $(OBJS) $(TESTDIR)/test_par.c
	$(CC) $(CFLAGS) $(INCLUDES) -o $(BUILDDIR)/test_par$(EXE) $(TESTDIR)/test_par.c $(OBJS) -lm
	@$(BUILDDIR)/test_par$(EXE)

test-tos-gfx: $(OBJS) $(TESTDIR)/test_gfx.c
	$(CC) $(CFLAGS) $(INCLUDES) -o $(BUILDDIR)/test_gfx$(EXE) $(TESTDIR)/test_gfx.c $(OBJS) -lm
	@$(BUILDDIR)/test_gfx$(EXE)

# Mise en forme PRINT : points-virgules, virgules et zones de 16 colonnes
test-print: $(OBJS) $(TESTDIR)/test_print.c
	$(CC) $(CFLAGS) $(INCLUDES) -o $(BUILDDIR)/test_print$(EXE) $(TESTDIR)/test_print.c $(OBJS) -lm
	@$(BUILDDIR)/test_print$(EXE)

# Semantique FATAL : arret du programme SANS appel du gestionnaire ON ERROR.
# Le processus doit rendre un code retour non nul : verifie de bout en bout par
# tests/test_fatal.c sur la fixture tests/fatal_stop.bas (hors motif test_*.bas).
test-fatal: $(APP) $(TESTDIR)/test_fatal.c $(TESTDIR)/fatal_stop.bas
	$(CC) $(CFLAGS) -o $(BUILDDIR)/test_fatal$(EXE) $(TESTDIR)/test_fatal.c
	@$(BUILDDIR)/test_fatal$(EXE) $(APPCMD) $(TESTDIR)/fatal_stop.bas $(TESTDIR)/test_if.bas

test-all: lint test-os test-rt test-lexer test-parser test-tos-gfx test-print test-fatal test-bas
	@echo "=== All tests done ==="

# Lint « token cablé mais jamais lexé » : la classe exacte du defaut D10
# (CEIL avait un case dans le parser ET dans la VM, mais aucune entree dans la
# table de src/lexer/keywords.c : le mot etait lexé comme identifiant et rendait
# 0 sans erreur). Un case mort coute une ligne a ecrire, une fausse valeur
# silencieuse coute des mois : la regle est donc mecanique et bloquante.
#
#    python tools/check_keywords.py --list    # détail + dette assumee
#
# Un token reellement delibere (synthetique, ou code mort argue) entre dans
# ALLOWLIST avec une raison ; c'est tout l'interet du fichier.
lint:
	@$(PYTHON) tools/check_keywords.py

# Boucle de test portable : syntaxe differente entre sh et cmd.exe.
#
# Deux oracles, pour que la suite ne soit pas muette :
#   1. code retour : un programme test_*.bas doit rendre 0 ;
#   2. marquer d'echec dans la sortie : les branches d'erreur des .bas ecrivent
#      « KO … », « … : FAIL » ou « ECHEC/ECHECS ». Aucun programme vert n'emmet
#      ces sous-chaines (verifie sur toute la suite), donc leur presence signale
#      une branche d'erreur declenchee alors que le programme s'arretait a 0.
#
# Sous cmd, cumuler un compteur exigerait la delayed expansion (!var!) : arret au
# premier echec, et oracle 2 non assure (pas de equivalent simple de grep dans
# une boucle for mono-ligne). La CI doit donc tourner sous sh.
TESTBAS_OUT = $(BUILDDIR)/test_bas.out
ifneq ($(findstring sh,$(SHELL)),)
  TESTBAS_LOOP = fails=0; for f in $(TESTDIR)/test_*.bas; do echo "--- $$f ---"; $(APP_RUN) "$$f" > $(TESTBAS_OUT) 2>&1; st=$$?; cat $(TESTBAS_OUT); if [ $$st -ne 0 ]; then echo "ECHEC (code retour != 0) : $$f"; fails=$$((fails+1)); elif grep -Eq 'KO|ECHEC|FAIL' $(TESTBAS_OUT); then echo "ECHEC (marqueur d'erreur dans la sortie) : $$f"; fails=$$((fails+1)); fi; done; if [ $$fails -ne 0 ]; then echo "*** $$fails programme(s) .bas en echec ***"; exit 1; fi
else
  TESTBAS_GLOB = $(subst /,\,$(TESTDIR))\test_*.bas
  TESTBAS_LOOP = for %f in ($(TESTBAS_GLOB)) do @(echo --- %~nxf --- & $(subst /,\,$(APP_RUN)) "%f" || exit 1)
endif

test-bas: $(APP)
	@echo "=== Running BASIC tests ==="
	@$(TESTBAS_LOOP)
	@echo "=== All BASIC tests done ==="

# --- ASan / UBSan : la suite .bas rejouee sous sanitizeurs --------------------
#
# Pourquoi cette cible existe : la suite etait verte pendant que l'interpreteur
# ecrivait hors des blocs (D7/D8 corriges le 2026-10-19). Un code retour 0 ne
# dit rien de l'integrite memoire ; ASan le dit.
#
# La cible refuse de simuler un succes : si la chaine d'outils ne fournit pas
# libasan/libubsan (c'est le cas de MinGW-w64 nu, verifie par -print-file-name),
# elle rend 1 avec la commande d'installation.
SAN_FLAGS  = -g -O1 -fno-omit-frame-pointer -fsanitize=address,undefined              -fno-sanitize-recover=all

SANBUILDDIR = $(BUILDDIR)/san
SANOBJS     = $(patsubst src/%.c,$(SANBUILDDIR)/%.o,$(SRCS))
SAN_APP     = $(SANBUILDDIR)/gfabasic$(EXE)

ASAN_LIB  := $(shell $(CC) -print-file-name=libasan.a 2>/dev/null)
UBSAN_LIB := $(shell $(CC) -print-file-name=libubsan.a 2>/dev/null)
ifneq ($(ASAN_LIB),libasan.a)
ifneq ($(UBSAN_LIB),libubsan.a)
  HAVE_SAN = 1
  SAN_CC = $(CC)
endif
endif
# $(CC) est nu : repli sur clang, dont le runtime ASan/UBSan est fourni en
# DLL (Windows). Detection ACTIVE — compiler un tick, car -print-file-name
# ment sur certains clang (il rend le nom sans que la lib existe).
ifeq ($(HAVE_SAN),)
SAN_CC := $(shell clang -g -O1 -fsanitize=address,undefined -shared-libsan src/utils/os_layer.c -Isrc/utils -c -o $(BUILDDIR)/san_probe.o 2>/dev/null && echo clang)
ifeq ($(SAN_CC),clang)
  SAN_RT_DIR := $(shell clang -print-runtime-dir 2>/dev/null)
  HAVE_SAN = 1
  SAN_RT = -shared-libsan
endif
endif

# Drapeaux des objets sanitizeurs : clang n'accepte pas -ansi -pedantic-errors
# (le code est en C89 strict, gnu89 suffit) et lie le runtime en DLL partagee.
ifeq ($(SAN_CC),clang)
SAN_CFLAGS = $(filter-out -ansi -pedantic-errors,$(CFLAGS)) -std=gnu89 $(SAN_RT)
else
SAN_CFLAGS = $(CFLAGS)
endif

$(SANBUILDDIR)/dirs:
	-@$(MKDIR) $(SANBUILDDIR)/utils $(SANBUILDDIR)/builtins $(SANBUILDDIR)/io
	-@$(MKDIR) $(SANBUILDDIR)/events $(SANBUILDDIR)/sound $(SANBUILDDIR)/tos
	-@$(MKDIR) $(SANBUILDDIR)/runtime $(SANBUILDDIR)/memory
	-@$(MKDIR) $(SANBUILDDIR)/lexer $(SANBUILDDIR)/parser $(SANBUILDDIR)/codegen
	-@$(MKDIR) $(SANBUILDDIR)/graphics
	-@$(TOUCH) $(SANBUILDDIR)/dirs

$(SANBUILDDIR)/%.o: src/%.c | $(SANBUILDDIR)/dirs
	$(SAN_CC) $(SAN_CFLAGS) $(SAN_FLAGS) $(INCLUDES) -c $< -o $@

# -lm n'existe pas sous MSVC (le math.h de l'UCRT est natif) : filtre selon le
# compilateur des sanitizeurs.
SAN_LIBS = $(if $(filter clang,$(SAN_CC)),-lwinmm -luser32,-lm)

# Objets des suites de test, compiles avec les sanitizeurs : sans eux, la
# sanitisation ne voit que l'interpreteur et laisserait passer un UAF de test.
# Suites autonomes sous sanitizeurs. Sont excludees de cette boucle :
#  - test_print : elle se re-invoque elle-meme par system() et se relaie
#    donc elle-meme — sa sanitisation complete demande un harnais ;
#  - test_fatal : est lancee avec l'emulateur en argv (voir regle
#    test-fatal) — elle est sanitizee par la boucle .bas, qui rejoue sa
#    fixture sous ASan.
SANTSTESTS = os rt lex par gfx

$(SANBUILDDIR)/tests/%.o: tests/test_%.c | $(SANBUILDDIR)/dirs
	-@$(MKDIR) $(SANBUILDDIR)/tests
	$(SAN_CC) $(SAN_CFLAGS) $(SAN_FLAGS) $(INCLUDES) -c $< -o $@

$(SANBUILDDIR)/test_%.exe: $(SANBUILDDIR)/tests/%.o $(SANOBJS)
	-@$(MKDIR) $(SANBUILDDIR)
	$(SAN_CC) $(SAN_CFLAGS) $(SAN_FLAGS) -o $@ $< $(SANOBJS) $(SAN_LIBS)
	@for d in "$(SAN_RT_DIR)" "$(SAN_RT_DIR)/../windows"; do \
	  if [ -f "$$d/clang_rt.asan_dynamic-x86_64.dll" ]; then \
	    cp -f "$$d/clang_rt.asan_dynamic-x86_64.dll" $(SANBUILDDIR)/; break; fi; done

$(SAN_APP): $(SANOBJS) src/main.c
	-@$(MKDIR) $(SANBUILDDIR)
	$(SAN_CC) $(SAN_CFLAGS) $(SAN_FLAGS) $(INCLUDES) -o $(SAN_APP) src/main.c $(SANOBJS) $(SAN_LIBS)
	@for d in "$(SAN_RT_DIR)" "$(SAN_RT_DIR)/../windows"; do \
	  if [ -f "$$d/clang_rt.asan_dynamic-x86_64.dll" ]; then \
	    cp -f "$$d/clang_rt.asan_dynamic-x86_64.dll" $(SANBUILDDIR)/; break; fi; done

# detect_leaks=0 : l'interpreteur alloue beaucoup et ne libere pas tout (les
# chaines des variables, les tableaux effaces). Les fuites sont un chantier
# distinct ; ce qu'on cherche ici, ce sont les debordements et le desindexation,
# qui restent mortels avec -fno-sanitize-recover=all.
test-san:
ifeq ($(HAVE_SAN),1)
ifneq ($(findstring sh,$(SHELL)),)
	@$(MAKE) --no-print-directory $(SAN_APP)
	@echo "=== Suites C sous ASan + UBSan ==="
	@rc=0; for t in $(SANTSTESTS); do \
	  $(MAKE) --no-print-directory $(SANBUILDDIR)/test_$$t.exe >/dev/null || exit 2; \
	  ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=print_stacktrace=1 \
	    $(SANBUILDDIR)/test_$$t.exe > $(SANBUILDDIR)/test_$$t.out 2>&1; st=$$?; \
	  if [ $$st -ne 0 ]; then echo "ECHEC sanitizeurs : test_$$t"; tail -25 $(SANBUILDDIR)/test_$$t.out; rc=1; fi; \
	done; [ $$rc -eq 0 ] || exit 1
	@echo "--- test_fatal (sous ASan, avec sa fixture) ---"
	@$(MAKE) --no-print-directory $(SANBUILDDIR)/test_fatal.exe >/dev/null || exit 2
	@ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=print_stacktrace=1 \
	  $(SANBUILDDIR)/test_fatal.exe "$(SAN_APP)" $(TESTDIR)/fatal_stop.bas $(TESTDIR)/test_if.bas \
	  > $(SANBUILDDIR)/test_fatal.out 2>&1 || { tail -25 $(SANBUILDDIR)/test_fatal.out; exit 1; }
	@echo "=== Suite .bas sous ASan + UBSan ==="
	@ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=print_stacktrace=1 $(MAKE) --no-print-directory test-bas APP_RUN=$(SAN_APP)
else
	@echo "test-san : sanitizeurs disponibles mais la boucle .bas exige un shell POSIX."
	@exit 1
endif
else
	@echo "test-san : ni $(CC) (constat: $(ASAN_LIB) / $(UBSAN_LIB)) ni clang (sonde a l'installation) ne fournissent de runtime ASan/UBSan."
	@echo "  Windows / MSYS2 : pacman -S mingw-w64-x86_64-libasan mingw-w64-x86_64-libubsan"
	@echo "  ou LLVM (clang embarque le runtime en DLL). La CI windows-asan installe"
	@echo "  ces paquets et execute cette cible."
	@exit 1
endif

# --- Sonde « documentation vs executable ------------------------------------
# Chaque ligne de tools/probe_features.py est une phrase de PLAN/README + le
# programme .bas qui doit la verifier. Sortie 1 des que l'ecart revient.
PYTHON ?= python

# Sonde « documentation vs binaire » : 118 mini-programmes .bas, un par fonction,
# chacun portant l'affirmation de PLAN.md. Bloquante en CI (job windows-mingw).
# Elle sait aussi injecter l'entree standard (7e element du tuple de sonde) : les
# entrees console (INPUT, LINE INPUT) et fichier (INPUT #, LINE INPUT #) sont donc
# prouvees par execution, plus seulement par revue de code. CONIN reste hors de
# portee : il lit le clavier console, pas stdin.
probe: $(APP)
	@$(PYTHON) tools/probe_features.py

probe-md: $(APP)
	@$(PYTHON) tools/probe_features.py --markdown

clean:
	-@$(RMDIR) $(BUILDDIR)
	-@$(RM) __test_*.tmp

distclean: clean

# Dependances d'en-tetes generees par -MMD (absentes au premier build : -include
# les tolere).
-include $(OBJS:.o=.d) $(SANOBJS:.o=.d)
