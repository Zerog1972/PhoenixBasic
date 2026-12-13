/* shel_env.h — contexte shell de la famille SHEL_* (voir shel_env.c). */
#ifndef SHEL_ENV_H
#define SHEL_ENV_H

#ifdef __cplusplus
extern "C" {
#endif

/* Arme le contexte « programme invoque par » : nom ST-style (majuscules)
   dans cmd, chemin complet dans tail. NULL ou vide => « CON » interactif. */
void shel_env_set_command(const char *program_path);

const char *shel_env_cmd(void);
const char *shel_env_tail(void);

/* Buffer d'environnement (equivalent du bloc DESKTOP.INF). */
long shel_env_put(const char *data, long len);
long shel_env_get(char *out, long want, long cap);

#ifdef __cplusplus
}
#endif

#endif /* SHEL_ENV_H */
