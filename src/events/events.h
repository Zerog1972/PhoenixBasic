/*
 * events.h - Gestion des evenements GFA Basic 3.5
 * ================================================
 * Implémente EVERY, AFTER, ON BREAK, ON ERROR, ON MENU et
 * la boucle d'evenements AES (EVNT_*).
 *
 * Reference : cahier-des-charges-gfabasic.md, sections 8.19, 11
 */

#ifndef GFA_EVENTS_H
#define GFA_EVENTS_H

#include "os_layer.h"

#ifdef __cplusplus
extern "C" {
#endif

/* ------------------------------------------------------------------ */
/* Types d'evenements                                                 */
/* ------------------------------------------------------------------ */

typedef enum {
    GFA_EVENT_NONE = 0,
    GFA_EVENT_EVERY,      /* Appel periodique (ticks)        */
    GFA_EVENT_AFTER,      /* Appel differe unique            */
    GFA_EVENT_ON_BREAK,   /* Interruption clavier (Ctrl+C)   */
    GFA_EVENT_ON_ERROR,   /* Erreur d'execution              */
    GFA_EVENT_ON_MENU,    /* Selection menu GEM              */
    GFA_EVENT_TIMER,      /* Minuteur AES (EVNT_TIMER)       */
    GFA_EVENT_KEYBD,      /* Evenement clavier AES           */
    GFA_EVENT_MOUSE,      /* Evenement souris AES            */
    GFA_EVENT_MESSAGE,    /* Message AES (EVNT_MESAG)        */
    GFA_EVENT_BUTTON,     /* Clics boutons AES               */
    GFA_EVENT_DCLICK,     /* Double-clic AES                 */
    GFA_EVENT_COUNT
} gfa_event_type;

/* ------------------------------------------------------------------ */
/* Codes d'erreur de l'interprete                                     */
/* ------------------------------------------------------------------ */

/*
 * Source de verite unique des codes d'erreur : cahier-des-charges-gfabasic.md,
 * section 11.2. Les numeros ET les libelles sont repris a l'identique dans la
 * table de events.c ; gfa_error_get_string() en est la seule lecture.
 *
 * Regle : ne jamais lever une erreur avec un nombre litteral. Un code doit etre
 * nomme ici, ce qui rend visible (et relisible) le choix de la section 11.2 au
 * moment ou on ecrit l'appel.
 *
 * Les creneaux reserves par GFA (94 a 97) sont utilises par l'emulateur pour les
 * quatre situations que la table officielle ne couvre pas ; ils sont marques EMU
 * et n'entrent en collision avec aucun sens GFA. Voir leurs commentaires.
 */
typedef enum {
    /* Arithmetique et conversions (11.2 #0 a #6) */
    GFA_ERR_DIV_ZERO              = 0,   /* Division by zero                        */
    GFA_ERR_OVERFLOW              = 1,   /* Overflow                                */
    GFA_ERR_NOT_INTEGER           = 2,   /* Not Integer -2147483648 .. 2147483647   */
    GFA_ERR_NOT_BYTE              = 3,   /* Not Byte 0 .. 255                       */
    GFA_ERR_NOT_WORD              = 4,   /* Not Word -32768 .. 32767                */
    GFA_ERR_SQRT_DOMAIN           = 5,   /* Square root only for positive numbers   */
    GFA_ERR_LOG_DOMAIN            = 6,   /* Logarithm only > 0                      */

    /* Systeme et limites (11.2 #8 a #13) */
    GFA_ERR_OUT_OF_MEMORY         = 8,   /* Out of memory                           */
    GFA_ERR_NOT_IMPLEMENTED       = 9,   /* Function or command not yet implemented */
    GFA_ERR_STRING_TOO_LONG       = 10,  /* String too long max. 32767 characters   */
    GFA_ERR_NOT_GFA_PROGRAM       = 11,  /* Not GFA-BASIC 3.5 program               */
    GFA_ERR_PROGRAM_TOO_LONG      = 12,  /* Program too long memory full NEW        */
    GFA_ERR_PROGRAM_FILE_SHORT    = 13,  /* Not GFA-BASIC program file too short    */

    /* Tableaux (11.2 #14 a #18) */
    GFA_ERR_ARRAY_DIM_TWICE       = 14,
    GFA_ERR_ARRAY_NOT_DIMENSIONED = 15,
    GFA_ERR_ARRAY_INDEX_TOO_LARGE = 16,
    GFA_ERR_DIM_INDEX_TOO_LARGE   = 17,
    GFA_ERR_WRONG_NUM_INDICES     = 18,

    /* Procedures, etiquettes (11.2 #19, #20 = #33 doublon officiel) */
    GFA_ERR_PROCEDURE_NOT_FOUND   = 19,
    GFA_ERR_LABEL_NOT_FOUND       = 20,

    /* Fichiers (11.2 #21 a #26, #37, #48 a #50, #52, #54, #55) */
    GFA_ERR_OPEN_MODE_INVALID     = 21,
    GFA_ERR_FILE_ALREADY_OPEN     = 22,
    GFA_ERR_FILE_HASH_WRONG       = 23,
    GFA_ERR_FILE_NOT_OPEN         = 24,
    GFA_ERR_INPUT_NOT_NUMERIC     = 25,
    GFA_ERR_END_OF_FILE           = 26,
    GFA_ERR_DISK_FULL             = 37,
    GFA_ERR_RECORD_LENGTH_WRONG   = 48,
    GFA_ERR_TOO_MANY_RFILES       = 49,
    GFA_ERR_NOT_AN_RFILE          = 50,
    GFA_ERR_FIELD_GT_RECORD       = 52,
    GFA_ERR_GET_FIELD_LEN_CHANGED = 54,
    GFA_ERR_GET_RECORD_NUMBER     = 55,

    /* Graphisme (11.2 #27 a #29, #60 a #62, #64) */
    GFA_ERR_TOO_MANY_POINTS       = 27,
    GFA_ERR_ARRAY_ONE_DIMENSION   = 28,
    GFA_ERR_POINTS_TOO_LARGE      = 29,
    GFA_ERR_SPRITE_LEN_WRONG      = 60,
    GFA_ERR_RESERVE_ERROR         = 61,
    GFA_ERR_MENU_ERROR            = 62,
    GFA_ERR_POINTER_ERROR         = 64,

    /* Merge, donnees, flux du programme (11.2 #30 a #35) */
    GFA_ERR_MERGE_NOT_ASCII       = 30,
    GFA_ERR_MERGE_LINE_TOO_LONG   = 31,
    GFA_ERR_SYNTAX                = 32,  /* Syntax error program aborted            */
    GFA_ERR_OUT_OF_DATA           = 34,
    GFA_ERR_DATA_NOT_NUMERIC      = 35,

    /* Flux de controle et gestion d'erreurs (11.2 #38 a #45, #69, #90 a #93) */
    GFA_ERR_DIRECT_MODE_FORBIDDEN = 38,
    GFA_ERR_GOSUB_NOT_POSSIBLE    = 39,
    GFA_ERR_CLEAR_NOT_ALLOWED     = 40,
    GFA_ERR_CONT_NOT_POSSIBLE     = 41,
    GFA_ERR_PARAM_MISSING         = 42,
    GFA_ERR_EXPR_TOO_COMPLEX      = 43,
    GFA_ERR_UNDEFINED_FUNCTION    = 44,
    GFA_ERR_TOO_MANY_PARAMETERS   = 45,
    GFA_ERR_ENDFUNC_WITHOUT_RET   = 69,
    GFA_ERR_LOCAL_ERROR           = 90,
    GFA_ERR_FOR_ERROR             = 91,
    GFA_ERR_RESUME_NOT_POSSIBLE   = 92,  /* Resume (next) not possible: Fatal/For/Local */
    GFA_ERR_STACK                 = 93,

    /* Parametres et types (11.2 #46, #47, #65 a #68, #71, #72) */
    GFA_ERR_PARAM_NOT_NUMBER      = 46,
    GFA_ERR_PARAM_NOT_STRING      = 47,
    GFA_ERR_ARRAY_TOO_SMALL       = 65,
    GFA_ERR_NO_VAR_ARRAY          = 66,
    GFA_ERR_ASIN_ACOS_DOMAIN      = 67,
    GFA_ERR_VAR_TYPE_MISMATCH     = 68,
    GFA_ERR_INDEX_TOO_LARGE       = 71,
    GFA_ERR_DATA_POINTER_INVALID  = 72,

    /* Operations matricielles MAT (11.2 #80 a #88) */
    GFA_ERR_MAT_ONE_TWO_DIM_ONLY  = 80,
    GFA_ERR_MAT_DIFFERENT_ORDER   = 81,
    GFA_ERR_VEC_PRODUCT_UNDEF     = 82,
    GFA_ERR_MAT_PRODUCT_UNDEF     = 83,
    GFA_ERR_SCALAR_PRODUCT_UNDEF  = 84,
    GFA_ERR_TRANSPOSITION_2D_ONLY = 85,
    GFA_ERR_NON_SQUARE_MATRIX     = 86,
    GFA_ERR_TRANSPOSITION_UNDEF   = 87,
    GFA_ERR_FACT_COMBIN_VARIAT    = 88,

    /* Divers (11.2 #98, #100) */
    GFA_ERR_STE_ONLY              = 98,
    GFA_ERR_VERSION_BANNER        = 100,

    /*
     * Extensions de l'emulateur dans le creneau reserve 94-97 de la section
     * 11.2. Chacune est justifiee : la table officielle ne definit aucun code
     * pour ce cas, et reutiliser un code documente aurait fait mentir ERR.
     */
    GFA_ERR_EMU_FILE_NOT_FOUND    = 94,  /* CHAIN/EXEC d'un fichier absent ; GFA     */
                                         /* remonte l'erreur DOS, non tablee ici     */
    GFA_ERR_EMU_INTERNAL          = 95,  /* Invariant interne viole (pointeur NULL   */
                                         /* apres verification) : bug d'emulateur    */
    GFA_ERR_EMU_SINGULAR_MATRIX   = 96,  /* MAT INV sur matrice singuliere ; la      */
                                         /* section 11.2 n'a pas de code singulier   */
    GFA_ERR_EMU_SIZE_LIMIT        = 97   /* Limite propre a l'emulateur (32x32 pour  */
                                         /* les operations MAT), sans equivalent GFA */
} gfa_error_code;

/* ------------------------------------------------------------------ */
/* Callback d'evenement                                               */
/* ------------------------------------------------------------------ */

/*
 * gfa_event_callback - Type de fonction appelee lors d'un evenement.
 * Retourne 0 pour continuer, non-zero pour arreter.
 */
typedef int (*gfa_event_callback)(gfa_event_type type, os_int32 data,
                                   void *user_data);

/* ------------------------------------------------------------------ */
/* API de gestion des evenements                                      */
/* ------------------------------------------------------------------ */

/*
 * gfa_events_init - Initialise le sous-systeme d'evenements.
 */
void gfa_events_init(void);

/*
 * gfa_events_shutdown - Arrete tous les evenements en cours.
 */
void gfa_events_shutdown(void);

/*
 * gfa_events_poll - Verifie et declenche les evenements arrivant
 * a echeance. A appeler regulierement dans la boucle principale.
 *
 * Retourne le nombre d'evenements declenches.
 */
int gfa_events_poll(void);

/*
 * gfa_events_register - Enregistre un callback pour un type d'evenement.
 * Retourne 0 si succes, -1 si erreur.
 */
int gfa_events_register(gfa_event_type type, gfa_event_callback callback,
                         void *user_data);

/*
 * gfa_events_unregister - Desactive le callback pour un type d'evenement.
 */
void gfa_events_unregister(gfa_event_type type);

/* ------------------------------------------------------------------ */
/* EVERY / AFTER                                                      */
/* ------------------------------------------------------------------ */

/*
 * gfa_every - Programme un appel periodique.
 * ticks : intervalle en 1/200emes de seconde
 * label : etiquette a appeler (index dans la table des etiquettes)
 *
 * Equivalent GFA : EVERY ticks GOSUB label
 */
int gfa_every(os_int32 ticks, int label_index);

/*
 * gfa_every_cont - Reactive les appels EVERY.
 * Equivalent GFA : EVERY CONT
 */
void gfa_every_cont(void);

/*
 * gfa_every_stop - Desactive les appels EVERY.
 * Equivalent GFA : EVERY STOP
 */
void gfa_every_stop(void);

/*
 * gfa_after - Programme un appel differe unique.
 * ticks : delai en 1/200emes de seconde
 * label : etiquette a appeler
 *
 * Equivalent GFA : AFTER ticks GOSUB label
 */
int gfa_after(os_int32 ticks, int label_index);

/*
 * gfa_after_cont - Reactive les appels AFTER.
 * Equivalent GFA : AFTER CONT
 */
void gfa_after_cont(void);

/*
 * gfa_after_stop - Desactive les appels AFTER.
 * Equivalent GFA : AFTER STOP
 */
void gfa_after_stop(void);

/* ------------------------------------------------------------------ */
/* ON BREAK / ON ERROR                                                */
/* ------------------------------------------------------------------ */

/*
 * gfa_on_break_gosub - Definit le gestionnaire d'interruption.
 * Equivalent GFA : ON BREAK GOSUB label
 */
void gfa_on_break_gosub(int label_index);

/*
 * gfa_on_break_cont - Continue apres une interruption.
 * Equivalent GFA : ON BREAK CONT
 */
void gfa_on_break_cont(void);

/*
 * gfa_on_error_gosub - Definit le gestionnaire d'erreurs.
 * Equivalent GFA : ON ERROR GOSUB label
 */
void gfa_on_error_gosub(int label_index);

/*
 * gfa_on_error_disable - Desactive le gestionnaire d'erreurs.
 */
void gfa_on_error_disable(void);

/*
 * gfa_error_raise - Declenche une erreur GFA.
 * error_code : code d'erreur GFA (0-100)
 * Equivalent GFA : ERROR n
 */
void gfa_error_raise(int error_code);

/*
 * gfa_error_get - Retourne le dernier code d'erreur.
 * Equivalent GFA : ERR
 */
int gfa_error_get(void);

/*
 * gfa_error_get_string - Retourne le message d'erreur.
 * Equivalent GFA : ERR$
 */
const char *gfa_error_get_string(int error_code);

/*
 * gfa_error_clear - Reinitialise l'etat d'erreur.
 */
void gfa_error_clear(void);

/* ------------------------------------------------------------------ */
/* ON MENU                                                            */
/* ------------------------------------------------------------------ */

/*
 * gfa_on_menu - Active la gestion des menus GEM.
 * Equivalent GFA : ON MENU
 */
void gfa_on_menu(void);

/*
 * gfa_on_menu_gosub - Associe une routine a un element de menu.
 * Equivalent GFA : ON MENU GOSUB n
 */
void gfa_on_menu_gosub(int menu_index, int label_index);

/*
 * gfa_on_menu_button - Associe un numero de bouton au menu.
 * Equivalent GFA : ON MENU BUTTON n
 */
void gfa_on_menu_button(int button_index, int label_index);

/*
 * gfa_on_menu_key_gosub - Routine pour raccourci clavier menu.
 * Equivalent GFA : ON MENU KEY GOSUB n
 */
void gfa_on_menu_key_gosub(int key_index, int label_index);

/*
 * gfa_on_menu_message_gosub - Routine pour message AES.
 * Equivalent GFA : ON MENU MESSAGE GOSUB
 */
void gfa_on_menu_message_gosub(int label_index);

/* ------------------------------------------------------------------ */
/* Break (Ctrl+C)                                                     */
/* ------------------------------------------------------------------ */

/*
 * gfa_break_check - Verifie si l'utilisateur a demande l'arret
 * (Ctrl+Shift+Alt sur Atari ST, Ctrl+C sur systemes modernes).
 * Retourne OS_TRUE si break demande, OS_FALSE sinon.
 */
int gfa_break_check(void);

/*
 * gfa_break_enable - Active la detection du break.
 */
void gfa_break_enable(void);

/*
 * gfa_break_disable - Desactive la detection du break.
 */
void gfa_break_disable(void);

#ifdef __cplusplus
}
#endif

#endif /* GFA_EVENTS_H */
