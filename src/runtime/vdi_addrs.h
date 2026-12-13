/* vdi_addrs.h — adresses vmem des tables de parametres VDI/AES.
 *
 * Le manuel (nodes « CONTRL », « INTIN », « INTOUT », « PTSIN »,
 * « PTSOUT », « GINTIN », « GINTOUT ») definit ces noms comme l'adresse
 * de la table, avec acces par index : « CONTRL(2)=x is the same as
 * DPOKE CONTRL+4,x » — l'index designe un MOT, donc l'octet adresse
 * base + 2 * index.
 *
 * Ce fichier est la SEULE source de ces constantes : le VM (cas « appel
 * nu » de vm_builtin.c) et le parser (desugaring CONTRL(i) ->
 * DPEEK(base+2*i), CONTRL(i)=x -> DPOKE(base+2*i,x)) les partagent.
 * Une divergence ici ferait lire ailleurs que le DPOKE du manuel n'ecrit.
 */
#ifndef VDI_ADDRS_H
#define VDI_ADDRS_H

#define VDI_ADDR_CONTRL   0x1000L   /* table de controle VDI            */
#define VDI_ADDR_INTIN    0x1200L   /* bloc VDI d'entiers en entree     */
#define VDI_ADDR_INTOUT   0x1280L   /* bloc VDI d'entiers en sortie     */
#define VDI_ADDR_PTSIN    0x1300L   /* table VDI de points en entree    */
#define VDI_ADDR_PTSOUT   0x1380L   /* table VDI de points en sortie    */
#define VDI_ADDR_GINTIN   0x1400L   /* bloc AES d'entiers en entree     */
#define VDI_ADDR_GINTOUT  0x1480L   /* bloc AES d'entiers en sortie     */
#define VDI_ADDR_WORK_OUT 0x1500L   /* sortie etendue (non indexee)     */

#endif /* VDI_ADDRS_H */
