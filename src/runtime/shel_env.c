/* shel_env.c — contexte « shell » pour la famille SHEL_* du manuel.
 *
 * Decisions produit (console + framebuffer ANSI, 2026-12-13) :
 *  - SHEL_READ(cmd$, tail$) : manuel node « SHEL_READ » — « identify the
 *    command by which it was invoked ». Sur l'hote, la commande est le
 *    programme .bas execute (nom de fichier en majuscules, style ST),
 *    et le « tail » est le chemin complet tel qu'il a ete passe. En mode
 *    interactif : cmd$ = "CON", tail$ = "".
 *  - SHEL_GET / SHEL_PUT : buffer d'environnement GEMDOS (DESKTOP.INF
 *    sur le ST). L'hote n'a pas de DESKTOP.INF : le buffer est interne,
 *    PUT y ecrit, GET y lit a la suite. La PAIRE est auto-coherente,
 *    c'est le contrat minimal honnete.
 *  - SHEL_FIND(path$) : existence du fichier dans le repertoire courant
 *    (le manuel cherche le chemin courant puis la racine A: ; l'hote n'a
 *    pas de A: — limitation ecrite). Rend 1 trouve / 0 absent.
 *  - SHEL_WRITE : redemarrage d'application par l'AES — hors produit,
 *    rend 0 (le manuel definit 0 comme « error »).
 */
#include "os_layer.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>

#define SHEL_ENV_SIZE 512

static char g_cmd[128]  = "CON";
static char g_tail[256] = "";
static char g_env[SHEL_ENV_SIZE];
static long g_env_len   = 0;
static long g_env_pos   = 0;

/* Chemin d'un fichier .bas vers son nom ST-style (basename, majuscules). */
void shel_env_set_command(const char *program_path)
{
    size_t i, start, len;
    if (program_path == NULL || program_path[0] == '\0') {
        strcpy(g_cmd, "CON");
        g_tail[0] = '\0';
        return;
    }
    start = 0;
    for (i = 0; program_path[i] != '\0'; i++) {
        if (program_path[i] == '\\' || program_path[i] == '/'
            || program_path[i] == ':') {
            start = i + 1;
        }
    }
    len = strlen(program_path + start);
    if (len >= sizeof(g_cmd)) len = sizeof(g_cmd) - 1;
    for (i = 0; i < len; i++) {
        g_cmd[i] = (char)toupper((unsigned char)program_path[start + i]);
    }
    g_cmd[len] = '\0';
    /* tail : chemin complet, borne a la taille du tampon. */
    len = strlen(program_path);
    if (len >= sizeof(g_tail)) len = sizeof(g_tail) - 1;
    memcpy(g_tail, program_path, len);
    g_tail[len] = '\0';
}

const char *shel_env_cmd(void)  { return g_cmd; }
const char *shel_env_tail(void) { return g_tail; }

/* SHEL_PUT : remplace le buffer et remet le curseur de lecture a zero
   (le DESKTOP.INF relu remplace l'ancien — choix documente). */
long shel_env_put(const char *data, long len)
{
    long i;
    if (data == NULL || len <= 0) return 0;
    if (len > SHEL_ENV_SIZE) len = SHEL_ENV_SIZE;
    for (i = 0; i < len; i++) g_env[i] = data[i];
    g_env_len = len;
    g_env_pos = 0;
    return len;
}

/* SHEL_GET : lit « want » octets a la position courante ; rend le nombre
   reellement lu (0 = erreur / fin). */
long shel_env_get(char *out, long want, long cap)
{
    long n, i;
    if (out == NULL || want <= 0) return 0;
    n = g_env_len - g_env_pos;
    if (n > want) n = want;
    if (n > cap)  n = cap;
    if (n <= 0)   return 0;
    for (i = 0; i < n; i++) out[i] = g_env[g_env_pos + i];
    g_env_pos += n;
    return n;
}
