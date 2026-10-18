/*
 * test_print.c - Tests de mise en forme de PRINT (points-virgules, virgules)
 *
 * Reference GFA Basic 3.5 (GFABasic.HYP, noeud PRINT) :
 *   - un point-virgule colle les elements les uns aux autres, sans espace
 *     ajoutee ; en fin d'instruction il supprime le retour a la ligne ;
 *   - une virgule deplace le curseur "une position apres la prochaine colonne
 *     divisible par 16", soit les colonnes 1, 17, 33, ... ; si cela depasse la
 *     fin de ligne, le curseur va en colonne 1 de la ligne suivante ;
 *   - sans separateur final, le curseur passe au debut de la ligne suivante.
 *
 * Deux modes :
 *   test_print            : pilote. Lance chaque cas dans un processus fils,
 *                           capture stdout vers un fichier, compare exactement.
 *   test_print --run f    : execute le programme contenu dans f sur stdout.
 *
 * La capture passe par un fils pour ne jamais perturber la stdout du pilote.
 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "parser.h"
#include "ast.h"
#include "codegen.h"
#include "runtime.h"


#define MAX_CAPTURE      (64 * 1024)
#define PRINT_ZONE_WIDTH 16     /* colonnes 1, 17, 33... (doc GFA)  */
#define LINE_WIDTH       80     /* largeur de ligne console         */

#ifdef _WIN32
#define REDIR_STDERR    " 2>nul"
#else
#define REDIR_STDERR    " 2>/dev/null"
#endif

/* Chemin du programme courant, utilise pour se relancer en mode fils.
 * Sous Windows l'extension .exe est ajoutee par le compilateur mais pas
 * toujours presente dans argv[0] : on resout le fichier reel. */
static const char *g_prog_path = "test_print";
static char g_prog_buf[MAX_CAPTURE];

static int tests_run = 0;
static int tests_failed = 0;

/* Colonne visee par une virgule depuis la colonne 'col' (1-indexee) :
 * premiere colonne > col dont le predecesseur est divisible par 16. */
static int zone_target(int col)
{
    return ((col / PRINT_ZONE_WIDTH) + 1) * PRINT_ZONE_WIDTH + 1;
}

/* ------------------------------------------------------------------ */
/* Mode fils : executer un programme .bas sur stdout                   */
/* ------------------------------------------------------------------ */

static int execute_source_file(const char *path)
{
    FILE *f;
    long sz;
    char *source;
    gfa_runtime *rt;
    gfa_parser *parser;
    gfa_bytecode *bc = NULL;
    ast_node *ast;
    int rc;

    f = fopen(path, "rb");
    if (f == NULL) {
        fprintf(stderr, "cannot open %s\n", path);
        return 2;
    }
    fseek(f, 0, SEEK_END);
    sz = ftell(f);
    fseek(f, 0, SEEK_SET);
    source = (char *)malloc((size_t)sz + 1);
    if (source == NULL) {
        fclose(f);
        return 2;
    }
    if (sz > 0 && fread(source, 1, (size_t)sz, f) == 0) {
        /* fichier vide : programme sans instruction */
    }
    source[sz] = '\0';
    fclose(f);

    rt = gfa_runtime_init();
    if (rt == NULL) {
        free(source);
        return 2;
    }
    parser = gfa_parser_init(source);
    ast = gfa_parser_parse(parser);
    if (ast == NULL || parser->error_count > 0) {
        fprintf(stderr, "parse error (%d)\n", parser->error_count);
        gfa_parser_free(parser);
        gfa_runtime_shutdown(rt);
        free(source);
        return 3;
    }
    rc = gfa_codegen_compile(rt->globals, ast, &bc,
                             (gfa_label_info *)parser->labels,
                             parser->label_count);
    gfa_parser_free(parser);
    if (rc != 0 || bc == NULL) {
        fprintf(stderr, "codegen error\n");
        gfa_runtime_shutdown(rt);
        free(source);
        return 4;
    }
    if (gfa_runtime_load(rt, bc) != 0) {
        fprintf(stderr, "load error\n");
        gfa_runtime_shutdown(rt);
        free(source);
        return 5;
    }
    rc = gfa_runtime_execute(rt);

    gfa_runtime_shutdown(rt);
    free(source);
    return (rc != 0) ? 1 : 0;
}

/* ------------------------------------------------------------------ */
/* Pilote                                                              */
/* ------------------------------------------------------------------ */

/* Ecrire un source dans un fichier .bas, fins de ligne CRLF comme les
 * programmes GFA saisis par l'editeur. */
static int write_source(const char *path, const char *src)
{
    FILE *f;
    const char *p;

    f = fopen(path, "wb");
    if (f == NULL) return -1;
    for (p = src; *p != '\0'; p++) {
        if (*p == '\n') fputc('\r', f);
        fputc(*p, f);
    }
    fclose(f);
    return 0;
}

/* Lire un fichier en supprimant les CR (normalisation des fins de ligne). */
static int read_normalized(const char *path, char *out, size_t out_sz)
{
    FILE *f;
    size_t n = 0;
    int c;

    out[0] = '\0';
    f = fopen(path, "rb");
    if (f == NULL) return -1;
    while ((c = fgetc(f)) != EOF) {
        if (c == '\r') continue;
        if (n + 1 < out_sz) out[n++] = (char)c;
    }
    out[n] = '\0';
    fclose(f);
    return 0;
}

/* Afficher une sortie avec les fins de ligne rendues visibles. */
static void show(const char *label, const char *text)
{
    printf("%s=[", label);
    for (; *text != '\0'; text++) {
        if (*text == '\n') printf("<NL>");
        else putchar(*text);
    }
    printf("]\n");
}

static void append_spaces(char *buf, int n)
{
    int i;
    for (i = 0; i < n; i++) {
        size_t len = strlen(buf);
        buf[len] = ' ';
        buf[len + 1] = '\0';
    }
}

static int file_exists(const char *path)
{
    FILE *f = fopen(path, "rb");
    if (f == NULL) return 0;
    fclose(f);
    return 1;
}

/* Convertir un chemin en separateurs natifs pour la coquille. cmd.exe ne
 * sait pas lancer un programme dont le chemin contient '/'. */
static void native_path(const char *from, char *to, size_t to_sz)
{
    size_t i;
    if (to_sz == 0) return;
    for (i = 0; i + 1 < to_sz && from[i] != '\0'; i++) {
#ifdef _WIN32
        to[i] = (from[i] == '/') ? '\\' : from[i];
#else
        to[i] = from[i];
#endif
    }
    to[i] = '\0';
}

/* Choisir argv[0] tel quel, ou avec .exe si c'est le nom reel du fichier. */
static void resolve_prog_path(const char *argv0)
{
    if (argv0 == NULL) return;
    if (file_exists(argv0)) {
        g_prog_path = argv0;
        return;
    }
    sprintf(g_prog_buf, "%s.exe", argv0);
    if (file_exists(g_prog_buf)) {
        g_prog_path = g_prog_buf;
        return;
    }
    g_prog_path = argv0;   /* dernier recours : laisser le shell resoudre */
}

/* Commande de lancement du fils : pas de guillemets, les chemins uses ici
 * n'en contiennent pas, et cmd.exe ne sait pas les traiter. */
static const char k_cmd_fmt[] = "%s --run %s > %s" REDIR_STDERR;

/* Executer 'src' dans un fils, capturer sa sortie, la comparer a 'expected'. */
static void check(const char *title, const char *src, const char *expected)
{
    static int case_no = 0;
    char src_path[128];
    char cap_path[128];
    char cmd[MAX_CAPTURE + 512];
    char actual[MAX_CAPTURE];
    char prog_native[1024];
    char src_native[256];
    char cap_native[256];

    tests_run++;
    sprintf(src_path, "build/pt_case%d.bas", case_no);
    sprintf(cap_path, "build/pt_cap%d.tmp", case_no);
    case_no++;

    if (write_source(src_path, src) != 0) {
        printf("  [FAIL] %s : ecriture du source impossible\n", title);
        tests_failed++;
        return;
    }

    native_path(g_prog_path, prog_native, sizeof(prog_native));
    native_path(src_path, src_native, sizeof(src_native));
    native_path(cap_path, cap_native, sizeof(cap_native));
    sprintf(cmd, k_cmd_fmt, prog_native, src_native, cap_native);
    if (system(cmd) == -1) {
        printf("  [FAIL] %s : lancement du fils impossible\n", title);
        tests_failed++;
        return;
    }
    if (read_normalized(cap_path, actual, sizeof(actual)) != 0) {
        printf("  [FAIL] %s : lecture de la sortie capturee impossible\n", title);
        tests_failed++;
        return;
    }

    if (strcmp(actual, expected) == 0) {
        printf("  [PASS] %s\n", title);
    } else {
        show("       attendu ", expected);
        show("       obtenu  ", actual);
        printf("  [FAIL] %s\n", title);
        tests_failed++;
    }
    remove(src_path);
    remove(cap_path);
}

/* Cas sans separateur ou avec point-virgule : attente litterale. */
static void run_semicolon_cases(void)
{
    check("PRINT \"A\";\"B\" : elements colles",
          "PRINT \"A\";\"B\"\n", "AB\n");

    check("PRINT 5 : litteral numerique unique imprime",
          "PRINT 5\n", "5\n");

    check("PRINT 1;2;3 : trois elements colles, sans espace",
          "PRINT 1;2;3\n", "123\n");

    check("PRINT \"A\"; : pas de saut de ligne final",
          "PRINT \"A\";\n", "A");

    check("PRINT seul : ligne vide",
          "PRINT\n", "\n");

    check("PRINT 1;\"x\";2 : melange nombres et chaines",
          "PRINT 1;\"x\";2\n", "1x2\n");
}

/* Cas avec virgule : les attendus sont calcules depuis la regle de zone. */
static void run_comma_cases(void)
{
    char expected[MAX_CAPTURE];
    char src[MAX_CAPTURE];
    char long_line[128];
    int i;

    /* PRINT "A",1  -- "A" en col 1, curseur en col 2, zone visee 17. */
    expected[0] = '\0';
    strcat(expected, "A");
    append_spaces(expected, zone_target(2) - 2);
    strcat(expected, "1\n");
    check("PRINT \"A\",1 : virgule -> colonne 17",
          "PRINT \"A\",1\n", expected);

    /* PRINT "x",1,2 -- zones 17 puis 33. */
    expected[0] = '\0';
    strcat(expected, "x");
    append_spaces(expected, zone_target(2) - 2);
    strcat(expected, "1");
    append_spaces(expected, zone_target(18) - 18);
    strcat(expected, "2\n");
    check("PRINT \"x\",1,2 : zones 17 puis 33",
          "PRINT \"x\",1,2\n", expected);

    /* PRINT "N=","42" -- virgule = zone, donc pas de colle. */
    expected[0] = '\0';
    strcat(expected, "N=");
    append_spaces(expected, zone_target(3) - 3);
    strcat(expected, "42\n");
    check("PRINT \"N=\",\"42\" : virgule -> colonne 17",
          "PRINT \"N=\",\"42\"\n", expected);

    /* Virgule terminale : avance en zone 17 et supprime le retour a la ligne. */
    expected[0] = '\0';
    strcat(expected, "A");
    append_spaces(expected, zone_target(2) - 2);
    check("PRINT \"A\", : zone terminale, pas de saut de ligne",
          "PRINT \"A\",\n", expected);

    /* Zone au-dela de la ligne : colonne 1 de la ligne suivante. */
    long_line[0] = '\0';
    for (i = 0; i < 7; i++) strcat(long_line, "0123456789");   /* 70 caracteres */
    sprintf(src, "PRINT \"%s\",7\n", long_line);
    expected[0] = '\0';
    strcat(expected, long_line);
    strcat(expected, "\n7\n");
    check("PRINT longue_ligne,7 : zone hors ligne -> nouvelle ligne",
          src, expected);
}

int main(int argc, char *argv[])
{
    if (argc >= 3 && strcmp(argv[1], "--run") == 0) {
        return execute_source_file(argv[2]);
    }
    if (argc > 0) resolve_prog_path(argv[0]);

    printf("========================================\n");
    printf(" Tests de mise en forme PRINT (GFA)\n");
    printf("========================================\n\n");

    /* Regle des zones, verifiee hors execution. */
    printf("--- Zones d'impression (calcul) ---\n");
    tests_run++;
    if (zone_target(1) == 17 && zone_target(16) == 33 &&
        zone_target(17) == 33 && zone_target(32) == 49) {
        printf("  [PASS] cibles de zone : 1->17, 16->33, 17->33, 32->49\n");
    } else {
        printf("  [FAIL] cibles de zone : 1->%d 16->%d 17->%d 32->%d\n",
               zone_target(1), zone_target(16),
               zone_target(17), zone_target(32));
        tests_failed++;
    }
    tests_run++;
    if (zone_target(LINE_WIDTH - 9) > LINE_WIDTH) {
        printf("  [PASS] zone au-dela de la ligne -> ligne suivante\n");
    } else {
        printf("  [FAIL] zone depuis col %d : attendue > %d, recue %d\n",
               LINE_WIDTH - 9, LINE_WIDTH, zone_target(LINE_WIDTH - 9));
        tests_failed++;
    }

    printf("\n--- Points-virgules (sortie reelle) ---\n");
    run_semicolon_cases();

    printf("\n--- Virgules et zones (sortie reelle) ---\n");
    run_comma_cases();

    printf("\n========================================\n");
    printf(" Resultat : %d/%d reussis, %d echoues\n",
           tests_run - tests_failed, tests_run, tests_failed);
    printf("========================================\n");

    return (tests_failed == 0) ? 0 : 1;
}
