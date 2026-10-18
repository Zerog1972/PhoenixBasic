/*
 * test_fatal.c - Semantique FATAL : arret du programme, handler ON ERROR ignore
 * ==============================================================================
 * Cahier des charges, section 11 : « FATAL : erreur fatale, termine le
 * programme ». Un FATAL ne doit donc pas etre rattrape par ON ERROR et le
 * processus rend un code retour non nul.
 *
 * Consequence sur la suite de tests : un programme test_*.bas doit sortir a 0
 * (convention de la cible test-bas), alors qu'un FATAL sort en erreur. Le cas
 * est donc isole dans une fixture dediee (tests/fatal_stop.bas, hors motif
 * test_*.bas) et verifie ici de bout en bout : code retour du processus plus
 * contenu reel de la sortie (le gestionnaire ne doit pas s'executer).
 *
 * Usage :
 *   test_fatal <emulateur> <fixture-fatal.bas> [<programme-temoin.bas>]
 *
 * Le programme-temoin (optionnel) sert de controle positif : il doit rendre 0,
 * ce qui prouve que l'outil distingue arret normal et arret fatal.
 *
 * Retourne 0 si tout passe, 1 si un test echoue, 2 en cas d'appel incorrect.
 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define CAPTURE_FILE "__test_fatal.tmp"
#define MAX_CMD      1024
#define MAX_OUTPUT   (64 * 1024)

static int g_tests_run    = 0;
static int g_tests_passed = 0;
static int g_tests_failed = 0;

#define TEST_ASSERT(expr, msg) do { \
    g_tests_run++; \
    if (expr) { \
        g_tests_passed++; \
        printf("  [PASS] %s\n", msg); \
    } else { \
        g_tests_failed++; \
        printf("  [FAIL] %s (line %d)\n", msg, __LINE__); \
    } \
} while(0)

/*
 * append_text - Ajoute src a dst[0..*len] en garantissant la terminaison.
 * Retourne 0 si la place manque (aucune ecriture partielle de plus d'un
 * element n'est faite), 1 sinon.
 */
static int append_text(char *dst, size_t cap, size_t *len, const char *src)
{
    size_t i;

    if (*len >= cap) return 0;
    for (i = 0; src[i] != '\0'; i++) {
        if (*len + 1u >= cap) { dst[*len] = '\0'; return 0; }
        dst[(*len)++] = src[i];
    }
    dst[*len] = '\0';
    return 1;
}

/*
 * append_path_native - Ajoute un chemin en convertissant '/' en '\' sous
 * Windows : system() passe par cmd.exe, qui ne resout pas un nom de programme
 * ecrit avec des barres obliques.
 */
static int append_path_native(char *dst, size_t cap, size_t *len, const char *path)
{
    size_t i;

    if (*len >= cap) return 0;
    for (i = 0; path[i] != '\0'; i++) {
        char c = path[i];
#ifdef _WIN32
        if (c == '/') c = '\\';
#endif
        if (*len + 1u >= cap) { dst[*len] = '\0'; return 0; }
        dst[(*len)++] = c;
    }
    dst[*len] = '\0';
    return 1;
}

/*
 * path_is_simple - Verifie qu'un chemin ne contient ni espace ni guillemet.
 * Indispensable car la commande est construite sans protections : cmd.exe,
 * appele par system(), ne resout pas une ligne qui demarre par un chemin entre
 * guillemets (message « Le chemin d'acces specifie est introuvable »), alors
 * que la meme commande sans guillemets fonctionne. Les chemins relatifs utilises
 * par la cible test-fatal (build/..., tests/...) satisfont toujours cette
 * contrainte ; on prefere echouer explicitement plutot que lancer une commande
 * tronquee.
 */
static int path_is_simple(const char *path)
{
    size_t i;

    for (i = 0; path[i] != '\0'; i++) {
        if (path[i] == ' ' || path[i] == '"') return 0;
    }
    return 1;
}

/*
 * read_all - Lit integralement un fichier texte dans une chaine allouee.
 * Retourne NULL en cas d'echec ou de depassement de MAX_OUTPUT.
 * L'appelant doit liberer le resultat.
 */
static char *read_all(const char *path)
{
    FILE   *fp;
    long    size;
    size_t  got;
    char   *buf;

    fp = fopen(path, "rb");
    if (fp == NULL) return NULL;

    if (fseek(fp, 0, SEEK_END) != 0) { fclose(fp); return NULL; }
    size = ftell(fp);
    if (size < 0 || size > MAX_OUTPUT) { fclose(fp); return NULL; }
    if (fseek(fp, 0, SEEK_SET) != 0) { fclose(fp); return NULL; }

    buf = (char *)malloc((size_t)size + 1u);
    if (buf == NULL) { fclose(fp); return NULL; }

    got = (size > 0) ? fread(buf, 1, (size_t)size, fp) : 0;
    buf[got] = '\0';
    fclose(fp);
    return buf;
}

/*
 * run_program - Lance l'emulateur sur un programme .bas, sortie capturee.
 * stdout et stderr sont fusionnes dans CAPTURE_FILE.
 * Retourne le statut de system() (0 = arret normal) et depose dans *out_text la
 * sortie lue (allouee, a liberer) ou NULL si la capture est indisponible.
 *
 * Seule la nullite du statut est exploree : c'est la seule interpretation
 * portable (POSIX rend un statut wait(), cmd.exe rend le code retour).
 */
static int run_program(const char *app, const char *prog, char **out_text)
{
    char cmd[MAX_CMD];
    size_t len = 0;
    int  status;

    *out_text = NULL;

    if (!path_is_simple(app) || !path_is_simple(prog)) {
        fprintf(stderr, "test_fatal: chemin avec espace ou guillemet non gere :\n"
                        "  %s\n  %s\n", app, prog);
        return -1;
    }

    if (!append_path_native(cmd, MAX_CMD, &len, app))              return -1;
    if (!append_text(cmd, MAX_CMD, &len, " "))                     return -1;
    if (!append_path_native(cmd, MAX_CMD, &len, prog))             return -1;
    if (!append_text(cmd, MAX_CMD, &len, " > " CAPTURE_FILE " 2>&1"))
        return -1;

    remove(CAPTURE_FILE);
    status = system(cmd);

    *out_text = read_all(CAPTURE_FILE);
    return status;
}

int main(int argc, char **argv)
{
    const char *app;
    const char *fatal_prog;
    const char *control_prog;
    char *out_fatal;
    char *out_control;
    int   status;

    if (argc < 3) {
        fprintf(stderr, "Usage: %s <emulateur> <fixture-fatal.bas> [temoin.bas]\n",
                argv[0]);
        return 2;
    }

    app          = argv[1];
    fatal_prog   = argv[2];
    control_prog = (argc > 3) ? argv[3] : NULL;

    printf("========================================\n");
    printf(" Tests FATAL / ON ERROR (bout en bout)\n");
    printf("========================================\n");
    printf("\n--- Fixture : %s ---\n", fatal_prog);

    status = run_program(app, fatal_prog, &out_fatal);

    TEST_ASSERT(status != 0,
        "FATAL termine le processus avec un code retour non nul");
    TEST_ASSERT(out_fatal != NULL,
        "Sortie de l'emulateur recuperable");

    if (out_fatal != NULL) {
        printf("      sortie capturee : %s", out_fatal);
        TEST_ASSERT(strstr(out_fatal, "KO FATAL") == NULL,
            "Le gestionnaire ON ERROR n'est pas appele apres FATAL");
        TEST_ASSERT(strstr(out_fatal, "APRES FATAL") == NULL,
            "L'execution s'arrete avant l'instruction suivant FATAL");
        TEST_ASSERT(strstr(out_fatal, "AVANT FATAL") != NULL,
            "Les emissions precedant FATAL sont conservees");
    }

    if (control_prog != NULL) {
        printf("\n--- Controle positif : %s ---\n", control_prog);
        out_control = NULL;
        status = run_program(app, control_prog, &out_control);
        TEST_ASSERT(status == 0,
            "Un programme sans FATAL rend le code retour 0");
        if (out_control != NULL) free(out_control);
    }

    if (out_fatal != NULL) free(out_fatal);

    printf("\n========================================\n");
    printf(" Resultat : %d/%d reussis, %d echoues\n",
           g_tests_passed, g_tests_run, g_tests_failed);
    printf("========================================\n");

    remove(CAPTURE_FILE);

    if (g_tests_failed > 0) {
        printf("\n*** %d TEST(S) ECHOUES ***\n", g_tests_failed);
        return 1;
    }

    printf("\n*** TOUS LES TESTS ONT REUSSI ***\n");
    return 0;
}
