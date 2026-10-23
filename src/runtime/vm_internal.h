/*
 * vm_internal.h - Declarations internes de la VM (entre modules .c)
 * ==============================================================
 * Cree par la decoupe de runtime.c (2026-08-19) :
 *   runtime.c      : coeur de la VM (boucle, opcodes de base, erreurs)
 *   vm_builtin.c   : opcode OP_CALL_BUILTIN (fonctions integrees)
 *   vm_statement.c : opcodes instructions (PRINT, fichiers, gfx, MAT...)
 *
 * En-tete interne : n'est pas destine aux modules externes.
 */

#ifndef VM_INTERNAL_H
#define VM_INTERNAL_H

#include "runtime.h"

/* Contrat de vm_exec_builtin() / vm_exec_statement() :
 * valeur retournee a vm_dispatch() dans runtime.c. */
#define VM_ADV   0   /* "break" : vm_dispatch fait rt->ip++       */
#define VM_RET0  1   /* instruction terminee, ne pas faire ip++   */

/* Declenche une erreur runtime (definie dans runtime.c).
   Retourne 1 si l'execution a saute dans un gestionnaire ON ERROR,
   0 sinon (erreur fatale). */
/*
 * Leve une erreur d'execution. code : voir gfa_error_code (events.h, cahier
 * 11.2) ; detail : complement de diagnostic ou NULL. Ne jamais passer le libelle
 * officiel : il est lu dans gfa_error_get_string(code).
 */
int runtime_error(gfa_runtime *rt, int code, const char *detail);

/* Execute OP_CALL_BUILTIN (vm_builtin.c) */
int vm_exec_builtin(gfa_runtime *rt, gfa_instruction *inst, os_int32 operand);

/*
 * vm_label_to_ip - Adresse d'instruction d'une etiquette, a partir de son
 * index dans la table des chaines du bytecode. Retourne -1 si l'etiquette
 * n'existe pas (l'appelant leve GFA_ERR_LABEL_NOT_FOUND).
 */
int vm_label_to_ip(gfa_runtime *rt, int str_idx);

/* Execute un opcode instruction (vm_statement.c) */
int vm_exec_statement(gfa_runtime *rt, gfa_instruction *inst, os_int32 operand);

#endif /* VM_INTERNAL_H */
