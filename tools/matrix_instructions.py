#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Matrice « mot-cle x implemente x teste » — PhoenixBasic.

Chaque colonne est une preuve relisible a la main ; les verdicts sont DERIVES
de ces preuves (regle dans la legende), ils ne remplacent pas une exécution.

  L lexer    src/lexer/keywords.c            : le mot est lexique (sinon il ne
                                               peut PAS etre ecrit : classe D10)
  P parser   src/parser/parser.c             : dispatch (case TOK_X:) ou emploi
                                               dans une expression (op == TOK_X)
  C codegen  src/codegen/codegen.c           : le noeud AST fabrique est traite
                                               par le switch (fall-through inclus)
  V VM       src/runtime/*.c                 : au moins un opcode emis est servi
  B builtin  src/runtime/vm_builtin.c        : cas direct de fonction
  M REPL     src/main.c                      : strieq(line, "...") = ordre diteur
  S sonde    tools/probe_features.py         : statut documente -> statut observe
  T tests    tests/test_*.bas, tests/test_*.c
"""
import re, os, sys, json, glob, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))


def read(*p):
    return open(os.path.join(ROOT, *p), encoding="utf-8", errors="replace").read()


def case_map(text, kind, merge_fallthrough=True):
    """label -> corps effectifs. Un `case` sans break/return tombe dans le suivant."""
    labs = [(m.start(), m.end(), m.group(1))
            for m in re.finditer(r"case\s+(%s_[A-Z0-9_]+)\s*:|default\s*:" % kind, text)]
    out = collections.defaultdict(list)
    for i, (start, colon, label) in enumerate(labs):
        if label is None:
            continue
        stop = labs[i + 1][0] if i + 1 < len(labs) else len(text)
        own = text[colon:stop]
        if merge_fallthrough and not re.search(r"\b(break|return|continue)\b", own):
            j, acc = i + 1, [own]
            while j < len(labs) and labs[j][2] is not None:
                s2 = labs[j][1]
                e2 = labs[j + 1][0] if j + 1 < len(labs) else len(text)
                seg = text[s2:e2]
                acc.append(seg)
                if re.search(r"\b(break|return|continue)\b", seg):
                    break
                j += 1
            own = "\n".join(acc)
        out[label].append(own)
    return out


P = read("src", "parser", "parser.c")
CG = read("src", "codegen", "codegen.c")
RT = "".join(read("src", "runtime", f) for f in
             ("runtime.c", "vm_statement.c", "vm_builtin.c", "vmem.c"))
MAIN = read("src", "main.c")
VM = read("src", "runtime", "vm_builtin.c")

tokcase = case_map(P, "TOK")
astcase = case_map(CG, "AST")
OPS_RT = set(re.findall(r"case\s+(OP_[A-Z0-9_]+)\s*:", RT))
BUILTIN = set(re.findall(r"case\s+(TOK_[A-Z0-9_]+)\s*:", VM))
# corps effectif d'un cas de builtin (etiquettes consecutives partageant le corps)
VMCASE = case_map(VM, "TOK")
STUBS = set()
for tk, blks in VMCASE.items():
    body = "\n".join(blks)
    appels = [a for a in re.findall(r"\b(?:gfa_|os_|tos_|gfx_|mat_|str_|file_|rt_)\w*\s*\(", body)
              if not a.startswith(("gfa_value_push", "gfa_value_pop"))]
    if not appels and re.search(r"push_(?:long|float)\(rt,\s*[-0-9xA-Fa-f]+\)", body):
        STUBS.add(tk)
    if re.search(r"/\*[^*]*(fake|stub|not impl|no-op|placeholder)", body, re.I):
        STUBS.add(tk)
# Commandes de l'editeur : strieq exact, et prefixe ecrit EN MINUSCULE dans la
# source (les entrees EN MAJUSCULE de strnicmp_local sont la table « est-ce une
# ligne de programme ? », pas une commande).
REPL = {y.lower() for y in re.findall(r'strieq\(line,\s*"([A-Za-z_?]+)"\)', MAIN)}
REPL |= {y for y in re.findall(r'strnicmp_local\(line,\s*"([a-z_]+)[^"]*"', MAIN)}

PBODY = {}
for m in re.finditer(r"^\w[\w \t\*]*?\b(parse_\w+)\s*\([^;{)]*\)\s*\{", P, re.M):
    i, d = m.end() - 1, 0
    while i < len(P):
        if P[i] == "{":
            d += 1
        elif P[i] == "}":
            d -= 1
            if d == 0:
                break
        i += 1
    PBODY[m.group(1)] = P[m.end() - 1:i]
CBODY = {}
for m in re.finditer(r"^\w[\w \t\*]*?\b(cg_\w+)\s*\([^;{)]*\)\s*\{", CG, re.M):
    i, d = m.end() - 1, 0
    while i < len(CG):
        if CG[i] == "{":
            d += 1
        elif CG[i] == "}":
            d -= 1
            if d == 0:
                break
        i += 1
    CBODY[m.group(1)] = CG[m.end() - 1:i]

GENERIC = {"parse_expression", "parse_primary", "parse_statement", "parse_program",
           "parse_block", "parse_factor", "parse_term", "parse_unary", "parse_args",
           "parse_simple_expr", "parse_comparison", "parse_label_ref"}


def asts_for(tok):
    out, generic = set(), False
    for blk in tokcase.get(tok, []):
        out |= set(re.findall(r"ast_create\w*\(\s*(AST_[A-Z0-9_]+)", blk))
        for fn in re.findall(r"\b(parse_\w+)\s*\(", blk):
            if fn in GENERIC:
                generic = True
                continue
            body = PBODY.get(fn, "")
            out |= set(re.findall(r"ast_create\w*\(\s*(AST_[A-Z0-9_]+)", body))
    return out, generic


def ops_for(ast):
    ops = set()
    for blk in astcase.get(ast, []):
        ops |= set(re.findall(r"\bOP_[A-Z0-9_]+\b", blk))
        for fn in set(re.findall(r"\b(cg_\w+)\s*\(", blk)):
            ops |= set(re.findall(r"\bOP_[A-Z0-9_]+\b", CBODY.get(fn, "")))
    return ops


# --------------------------------------------------------------- sujets
ALLNAMES = None


def subjects(text):
    """Mots-cles en POSITION DE SUJET : tete d'instruction, ou fonction appelee
    dans une expression. Un mot citeAccessoirement (IF, THEN dans une sonde qui
    teste autre chose) n'est PAS une preuve pour ce mot.
    """
    out = set()
    for ln in text.splitlines():
        t = ln.strip()
        t = re.sub(r"^\d+[\s:]+", "", t)          # numero de ligne
        # boilerplate : une ligne « END » nue ne prouve rien sur END
        if t.upper() in ("END", "STOP", "CONT", "QUIT", "BYE"):
            continue
        t = re.sub(r"^\*.*$", "", t)               # commentaire
        if not t:
            continue
        m = re.match(r"([A-Za-z_][A-Za-z_0-9$%&|!?:]*)", t)
        if m:
            out.add(m.group(1).upper())
        # fonction en tete d'expression : x = LEN(...) ; PRINT "a"; LEN(a$)
        for m in re.finditer(r"[=;,(+\-*/]\s*([A-Za-z_][A-Za-z_0-9$%&|!?]*)\s*\(?", t):
            out.add(m.group(1).upper())
        # PRINT LISTE : PRINT LEN(a$) ; PRINT TAB(3)
        for m in re.finditer(r"^PRINT\s+([A-Za-z_][A-Za-z_0-9$%&|!?]*)", t):
            out.add(m.group(1).upper())
    return out & (ALLNAMES or set())


# --------------------------------------------------------------- sondes
import probe_features as pf  # noqa: E402

import subprocess
os.makedirs(os.path.join(ROOT, ".audit"), exist_ok=True)
_ptxt = os.path.join(ROOT, ".audit", "probe.txt")
if "--refresh" in sys.argv or not os.path.exists(_ptxt):
    with open(_ptxt, "w", encoding="utf-8", errors="replace") as fh:
        subprocess.run([sys.executable, os.path.join(ROOT, "tools", "probe_features.py")],
                       stdout=fh, check=False)
raw = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", open(_ptxt, encoding="utf-8",
                                                    errors="replace").read())
# sortie de la sonde : « --- section --- » puis une ligne par sonde, dans l'ordre
# de PROBES. On apparie positionnellement : deux sondes peuvent porter le meme
# nom (cas de « FIELD multi-champs », heritee et D2-D3).
OBS = {}
sec = None
seen = collections.Counter()
for line in raw.splitlines():
    h = re.match(r"^--- (.+) ---$", line.strip())
    if h:
        sec = h.group(1).strip()
        continue
    m = re.match(r"^  (.+?)\s{2,}([A-Z]+)\s+\(doc:\s*([A-Za-z-]+)\s*\)", line)
    if m:
        key = (sec, m.group(1), seen[(sec, m.group(1))])
        seen[(sec, m.group(1))] += 1
        OBS[key] = (m.group(2), m.group(3))
KWPRE = {}
for _n, _t in re.findall(r'\{\s*"([^"]+)"\s*,\s*(TOK_[A-Z0-9_]+)\s*\}',
                         read("src", "lexer", "keywords.c")):
    KWPRE.setdefault(_n.upper(), []).append(_t)
ALLNAMES = set(KWPRE)

PROBE = [dict(name=p[0], sec=p[1], prog=("\n".join(p[2]) if isinstance(p[2], (list, tuple))
                                          else str(p[2])).upper(),
              expect=(p[3] if len(p) > 3 else None), doc=(p[4] if len(p) > 4 else "?"),
              subj=None)
         for p in pf.PROBES]
_seen = collections.Counter()
for _p in PROBE:
    _p["subj"] = subjects(_p["prog"])
    _p["key"] = (_p["sec"], _p["name"], _seen[(_p["sec"], _p["name"])])
    _seen[(_p["sec"], _p["name"])] += 1
    _p["obs"] = OBS.get(_p["key"], ("-", "?"))
# les sondes d'un defaut portent sur le defaut, meme si le mot n'est pas dans
# leur libelle (table tenue a la main, une entree par defaut de PLAN.md)
SECTION_EXTRA = {"D5": {"RESUME", "ERROR"}}
BAS = {}
for f in glob.glob(os.path.join(ROOT, "tests", "test_*.bas")):
    b = os.path.basename(f)
    txt = read("tests", b).upper()
    BAS[b] = (txt, subjects(txt))
CT = {os.path.basename(f): read("tests", os.path.basename(f))
      for f in glob.glob(os.path.join(ROOT, "tests", "test_*.c"))}

FAM_TXT = {
 "1. Contrôle de flux": "IF THEN ELSE ELSEIF ENDIF FOR TO STEP DOWNTO NEXT WHILE WEND REPEAT UNTIL DO LOOP SELECT CASE DEFAULT ENDSELECT GOTO GOSUB RETURN ON EXIT STOP END CONT QUIT FATAL ENDPROC ENDFUNC ENDSELECT RESUME BREAK RUN",
 "2. Programme / éditeur": "REM LET CLR CLEAR LIST LLIST AUTO LOAD SAVE MERGE RENUM DELETE INSERT TRACE TRON TROFF DEBUG DUMP MONITOR LINE DATA STORE OPTION DEFNUM DEFSTR DEFFLT DEFDBL DEFFN DEFLINE DEFLIST DEFBIT DEFBYT DEFMARK DEFMOUSE DEFTEXT DEFWRD DEFFILL VAR VARIAT TYPE ABSOLUTE LOCAL SIZE VOID NEW",
 "3. Procédures / fonctions": "PROC PROCEDURE FUNCTION FN CALL RCALL INLINE",
 "4. Tableaux et MAT": "DIM ERASE ARRAYFILL ARRPTR QSORT SSORT SWAP MAT",
 "5. Opérateurs": "AND OR NOT XOR EQV IMP MOD DIV",
 "6. Maths": "ABS ACOS ASIN ATAN ATN CEIL CFLOAT COS COSH COSQ DEG EXP FACT FIX FLOAT FRAC INT LOG LOG10 MAX MIN PI RAND RANDOMIZE RND ROUND SGN SIN SINH SINQ SQR TAN TANH TRUNC EVEN ODD COMBIN PRED SUCC INFOW RAD",
 "7. Conversion / types": "CHR HEX BIN OCT DEC CVI CVD CVF CVL CVS MKI MKD MKF MKL MKS STR VAL CINT LONG WORD BYTE SINGLE DOUBLE TRUE FALSE RANDOM",
 "8. Chaînes": "ACHAR ASC INKEY LEFT LEN LSET RSET MID RIGHT RINSTR INSTR SPACE SPC STRING TRIM UCASE LCASE UPPER LOWER ERR$ INPMID TRACE$ INP?",
 "9. Bits": "BCHG BCLR BSET BTST ROL ROR SHL SHR MSHRINK",
 "10. Console / clavier": "PRINT AT HTAB VTAB LPOS POS CLS COLOR CRSCOL CRSLIN LOCATE CONIN CONOUT CONOUTI KEY KEYDEF KEYGET KEYLOOK KEYPRESS KEYTEST STICK PADX PADY PADT TOUCH MOUSE MOUSEK SETMOUSE SHOWM HIDEM MWOUT USING LPRINT KEYPAD",
 "11. Fichiers": "OPEN CLOSE FIELD GET PUT BGET BPUT READ RESTORE EOF LOF LOC SEEK RELSEEK FPOS KILL NAME RENAME MKDIR RMDIR CHDIR CHDRIVE DIR FILES EXIST FNAME FILESELECT FSEL_INPUT FATTR FRE DFREE BLOAD BSAVE PSAVE OPENW CLOSEW RECORD WRITE ERROR",
 "12. Mémoire": "PEEK POKE DPEEK DPOKE LPEEK LPOKE SPOKE SLPOKE SDPOKE VARPTR RESERVE MALLOC MFREE GETSIZE HIMEM BASEPAGE CARD",
 "13. Graphismes": "ACLIP ALINE APOLY ARECT BOX BITBLT BOUNDARY CIRCLE CLIP CURVE DRAW FILL GRAF_DRAGBOX GRAPHICS HARDCOPY HLINE MODE PBOX PCIRCLE PELLIPSE PLOT POINT POLYFILL POLYLINE POLYMARK PTST RBOX SETCOLOR SETDRAW SPRITE VSYNC TEXT WINDOW CLEARW CLOSEW TITLEW TOPW WINDTAB PRBOX RC_COPY RC_INTERSECT",
 "14. Son": "BEEP SOUND WAVE DMACONTROL DMASOUND",
 "15. Événements / temps": "AFTER EVERY TIMER DELAY PAUSE DATE TIME SETTIME",
 "16. TOS / système": "BIOS XBIOS GEMDOS GEMSYS VDISYS FSFIRST FSNEXT FGETDTA FSETDTA EXEC SYSTEM CHAIN SHEL_ENVRN SHEL_FIND SHEL_GET SHEL_PUT SHEL_READ SHEL_WRITE SUPER",
 "17. AES": "APPL_EXIT APPL_FIND APPL_INIT APPL_READ APPL_TPLAY APPL_TRECORD APPL_WRITE ALERT EVNT_BUTTON EVNT_DCLICK EVNT_KEYBD EVNT_MESAG EVNT_MOUSE EVNT_MULTI EVNT_TIMER FORM_ALERT FORM_BUTTON FORM_CENTER FORM_DIAL FORM_DO FORM_ERROR FORM_INPUT FORM_KEYBD MENU MENU_BAR MENU_ICHECK MENU_IENABLE MENU_REGISTER MENU_TEXT MENU_TNORMAL OBJC_ADD OBJC_ADDMOVE OBJC_CHANGE OBJC_DELETE OBJC_DRAW OBJC_EDIT OBJC_FIND OBJC_MOVE OBJC_OFFSET OBJC_ORDER OBJC_PICK OBJC_STATE OBJC_TNORMAL RSRC_FREE RSRC_GADDR RSRC_LOAD RSRC_OBFIX RSRC_SADDR WIND_CALC WIND_CLOSE WIND_CREATE WIND_DELETE WIND_FIND WIND_GET WIND_OPEN WIND_SET WIND_UPDATE OB_ADR OB_FLAGS OB_H OB_HEAD OB_NEXT OB_SPEC OB_STATE OB_TAIL OB_TYPE OB_W OB_X OB_Y W_HAND W_INDEX SCRP_READ SCRP_WRITE",
 "18. VDI": "V_CLRWK V_CLSVWK V_CLSWK V_OPNVWK V_OPNWK V_UPDWK VDIBASE VQT_EXTENT VQT_NAME VST_LOAD_FONTS VST_UNLOAD_FONTS CONTRL INTIN INTOUT PTSIN PTSOUT WORK_OUT GINTIN GINTOUT VSETCOLOR ADDRIN ADDROUT",
 "19. Entrées / divers": "INPUT ADD MUL SUB INC RECALL SGET SPUT TAB VAL? STE? TT? W: L: C: V: LPENX LPENY",
}
ASSIGN = {}
for fam, txt in FAM_TXT.items():
    for n in txt.split():
        ASSIGN.setdefault(n, fam)

KW = {}
for name, tok in re.findall(r'\{\s*"([^"]+)"\s*,\s*(TOK_[A-Z0-9_]+)\s*\}',
                            read("src", "lexer", "keywords.c")):
    KW.setdefault(tok, []).append(name)

rows = []
for tok, names in KW.items():
    asts, generic = asts_for(tok)
    ops = set().union(*[ops_for(a) for a in asts]) if asts else set()
    rop = sorted(o for o in ops if o in OPS_RT)
    has_case = bool(tokcase.get(tok))
    expr_use = bool(re.search(r"(==|!=)\s*%s|%s\s*(==|\|\|)" % (tok, tok), P))
    clause = bool(re.search(r"(==|!=)\s*%s" % tok, P)) and not asts
    B = tok in BUILTIN
    repl = any(n.lower() in REPL for n in names)

    # ---- preuves d'execution : SUJET (la sonde porte sur ce mot) ou mention
    subj_hits, mention, ecart_hits = [], [], []
    keys = {n.upper() for n in names}
    punct = {k for k in keys if any(c in k for c in ":?")}
    for pr in PROBE:
        o = pr["obs"]
        hit = any(n.upper() in pr["subj"] for n in names) or bool(
            punct & SECTION_EXTRA.get(pr["sec"], set()))
        if not hit and punct:
            hit = any(re.search(r"^\s*" + re.escape(k), prln, re.M)
                      for k in punct for prln in pr["prog"].splitlines())
        if hit:
            owns = any((k in pr["name"].upper()) if any(c in k for c in ":?")
                       else re.search(r"\b" + re.escape(k.rstrip("$")) + r"\b",
                                      pr["name"].upper())
                       for k in keys) or bool(keys & SECTION_EXTRA.get(pr["sec"], set()))
            subj_hits.append((pr["name"], bool(pr["expect"]), o[1], o[0], owns))
        elif any(re.search(re.escape(n.upper()) + r"\$?\b", pr["prog"]) for n in names):
            mention.append(pr["name"])
    bas_s = sorted({b for b, (txt, sub) in BAS.items()
                    if any(n.upper() in sub for n in names)})
    bas_m = sorted({b for b, (txt, sub) in BAS.items()
                    if b not in bas_s and
                    any(re.search(re.escape(n.upper()) + r"\$?\b", txt) for n in names)})
    ctl = sorted({f for n in names for f, t in CT.items()
                  if re.search(r'"[^"]*\b%s\s' % re.escape(n.upper()), t)})
    hits = subj_hits

    # ---- rôle
    if B:
        role = "fonction"
    elif any(n in ("TRUE", "FALSE", "PI") for n in names):
        role = "constante"
    elif repl:
        role = "ordre éditeur"
    elif has_case and asts:
        role = "instruction"
    elif expr_use and any(k in names[0] for k in
                          ("AND", "OR", "NOT", "XOR", "EQV", "IMP", "MOD", "DIV")):
        role = "opérateur"
    elif has_case:
        role = "instruction"
    elif clause:
        role = "mot de syntaxe"
    else:
        role = "non parsé"

    # ---- verdict implémentation (derive des preuves)
    if role in ("constante", "ordre éditeur", "opérateur"):
        impl = "oui" if (B or repl or expr_use) else "non"
    elif role == "mot de syntaxe":
        impl = "n/a"
    elif role == "fonction":
        impl = "partiel" if tok in STUBS else "oui"
    elif role == "instruction":
        if has_case and rop and all(a in astcase for a in asts):
            impl = "oui"
        elif has_case:
            impl = "partiel"
        else:
            impl = "non"
    else:
        impl = "non"

    docs = [h[2] for h in hits]
    obss = [h[3] for h in hits]
    n_ok = sum(1 for h in hits if h[3] == "OK")
    n_bad = len(hits) - n_ok
    own_ok = sum(1 for h in hits if h[3] == "OK" and h[4])
    own_bad = [h for h in hits if h[3] != "OK" and h[4]]
    docs_own = {h[2] for h in hits if h[4]}
    docs_s = set(docs)
    notes = []
    if tok in STUBS and role == "fonction":
        notes.append("stub : rend une constante, aucun appel système")
    if hits and (own_bad or own_ok):
        d, o = docs_own, [h[3] for h in hits if h[4]]
        if any(x in ("CRASH", "TIMEOUT") for x in o):
            impl = "partiel"; notes.append("sonde en échec (défaut ouvert)")
        elif "VAUX-FAUX" in d:
            impl = "partiel"; notes.append("sonde VAUX-FAUX (valeur fausse)")
        elif "PARTIEL" in d or "STUB" in d:
            impl = "partiel"; notes.append("sonde %s" %
                                           "/".join(sorted({x for x in d
                                                            if x in ("PARTIEL", "STUB")})))
        elif own_ok and own_bad:
            impl = "partiel"; notes.append("%d forme(s) OK, %d en écart"
                                           % (own_ok, len(own_bad)))
        elif not own_ok and "MANquant" in d:
            if any(h[3] == "VALUE" for h in hits if h[4]):
                impl = "partiel"
                notes.append("forme acceptée mais sans effet (sonde MANquant/VALUE)")
            else:
                impl = "non"; notes.append("forme rejetée (sonde MANquant)")
    elif hits and any(h[3] != "OK" for h in hits):
        notes.append("sonde en écart où le mot est sujet sans être le sujet "
                     "de la sonde : cause non établie")
    if False:
        if any(o in ("CRASH", "TIMEOUT") for o in obss):
            impl = "partiel"; notes.append("sonde en échec (défaut ouvert)")
        elif "VAUX-FAUX" in docs_s:
            impl = "partiel"; notes.append("sonde VAUX-FAUX (valeur fausse)")
        elif "PARTIEL" in docs_s or "STUB" in docs_s:
            impl = "partiel"; notes.append("sonde %s" %
                                           "/".join(sorted({d for d in docs_s
                                                            if d in ("PARTIEL", "STUB")})))
        elif n_ok and n_bad:
            impl = "partiel"
            notes.append("%d forme(s) OK, %d en écart" % (n_ok, n_bad))
        elif not n_ok and "MANquant" in docs_s:
            impl = "non"; notes.append("forme rejetée (sonde MANquant)")
        if n_ok and n_bad and "défaut ouvert" not in " ".join(notes) and \
           "VAUX-FAUX" not in " ".join(notes):
            notes.append("certaines formes marchent")

    # ---- verdict test
    pos = [h for h in hits if h[3] == "OK" and h[1]]
    exe = [h for h in hits if h[3] == "OK" and not h[1]]
    ecart = [h for h in hits if h[3] not in ("OK", "-")]
    if pos:
        test, tnote = "oui", "sonde + valeur attendue"
    elif bas_s:
        test, tnote = "oui", "programme .bas (sujet)"
    elif exe:
        test, tnote = "partiel", "sonde sans valeur attendue"
    elif ecart:
        test, tnote = "oui", "sonde d'écart (constate l'absence)"
    elif bas_m or ctl:
        test, tnote = "partiel", "exerciée accessoirement"
    else:
        test, tnote = "non", "aucune sonde, aucun test"

    fams = sorted({ASSIGN.get(n) for n in names} - {None})
    rows.append(dict(
        names=sorted(names, key=len), fam=fams[0] if fams else "19. Entrées / divers",
        role=role, impl=impl, test=test, P=(has_case or expr_use),
        C=(bool(asts) and all(a in astcase for a in asts)),
        V=bool(rop), B=B, repl=repl, nops=len(rop),
        asts=[a.replace("AST_", "") for a in sorted(asts)][:3],
        probes=sorted({h[0] for h in hits}),
        pstat=sorted(collections.Counter(
            "%s→%s" % (h[2], h[3]) for h in hits).items()),
        pecart=sorted({h[0] for h in hits if h[3] != "OK"})[:3],
        bas=[b.replace("test_", "").replace(".bas", "") for b in bas_s][:4],
        men=len(mention), men_bas=len(bas_m), nc=len(ctl),
        note=" · ".join(notes + [tnote])))

rows.sort(key=lambda r: (r["fam"], r["names"][0]))
json.dump(rows, open(os.path.join(ROOT, ".audit", "matrix.json"), "w"), indent=1)

# ------------------------------------------------------------------ rendu
fams = sorted({r["fam"] for r in rows})
out = []
out.append("# Matrice instructions — PhoenixBasic (476 tokens, %d noms)\n" %
           sum(len(r["names"]) for r in rows))
out.append("""> **Générée**, jamais écrite à la main :
> `python tools/matrix_instructions.py --refresh`
> (relit `keywords.c`, `parser.c`, `codegen.c`, `runtime/*.c`, `main.c`,
> rejoue `tools/probe_features.py` et croise avec `tests/`).
> Le squelette des verdicts est dans la légende ; une ligne qui choque se vérifie
> à la source pointée, pas dans cette page.
""")
out.append("""**Lecture.** Une colonne = une preuve relisible, pas une opinion.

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
""")
out.append("\n## Synthèse\n")
out.append("| Famille | Tokens | impl oui | partiel | non | n/a | test oui | partiel | non |")
out.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
for f in fams:
    r = [x for x in rows if x["fam"] == f]
    out.append("| %s | %d | %d | %d | %d | %d | %d | %d | %d |" % (
        f, len(r),
        sum(x["impl"] == "oui" for x in r), sum(x["impl"] == "partiel" for x in r),
        sum(x["impl"] == "non" for x in r), sum(x["impl"] == "n/a" for x in r),
        sum(x["test"] == "oui" for x in r), sum(x["test"] == "partiel" for x in r),
        sum(x["test"] == "non" for x in r)))
c = collections.Counter(x["impl"] for x in rows)
t = collections.Counter(x["test"] for x in rows)
out.append("| **Total** | **%d** | **%d** | **%d** | **%d** | **%d** | **%d** | **%d** | **%d** |" % (
    len(rows), c["oui"], c["partiel"], c["non"], c["n/a"],
    t["oui"], t["partiel"], t["non"]))

for f in fams:
    r = [x for x in rows if x["fam"] == f]
    out.append("\n## %s\n" % f)
    out.append("| Instruction | Rôle | Impl. | Testé | P | C | V | B | M | Sondes sujet (doc→obs) | Test .bas (sujet) | Sondes/sujets en écart | Note |")
    out.append("|---|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|---|---|---|---|")
    for x in r:
        autre = []
        if x.get("men"):
            autre.append("sonde access.×%d" % x["men"])
        if x.get("men_bas"):
            autre.append(".bas access.×%d" % x["men_bas"])
        if x.get("nc"):
            autre.append("suite C×%d" % x["nc"])
        out.append("| %s | %s | **%s** | **%s** | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            ", ".join(x["names"]), x["role"], x["impl"], x["test"],
            "✔" if x["P"] else "", "✔" if x["C"] else "", "✔" if x["V"] else "",
            "✔" if x["B"] else "", "✔" if x["repl"] else "",
            " · ".join("%s×%d" % (k, v) for k, v in x["pstat"]) or "—",
            ", ".join(x["bas"]) or "—",
            ", ".join(x["pecart"]) or "—", ", ".join(autre) or "—", x["note"]))
open(os.path.join(ROOT, ".audit", "matrix.md"), "w", encoding="utf-8").write("\n".join(out))
print("écrit: .audit/matrix.md (%d lignes)" % len(out))
print("| Famille | tok | oui | part | non | n/a || test oui | part | non |")
for f in fams:
    r = [x for x in rows if x["fam"] == f]
    print("| %-26s| %3d | %3d | %3d | %3d | %3d || %3d | %3d | %3d |" % (
        f, len(r), sum(x["impl"] == "oui" for x in r), sum(x["impl"] == "partiel" for x in r),
        sum(x["impl"] == "non" for x in r), sum(x["impl"] == "n/a" for x in r),
        sum(x["test"] == "oui" for x in r), sum(x["test"] == "partiel" for x in r),
        sum(x["test"] == "non" for x in r)))
print("TOTAL", dict(c), dict(t))
