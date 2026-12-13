# TechNexus BoM Warranty & Passport (`technexus_bom_warranty`)

Module **Odoo 19.0 Community** développé dans le cadre du module **Processus Métiers & ERP** (Filière MGSI 2 — ENSA Khouribga, USMS) pour l'entreprise simulée **TechNexus Solutions / `edu_Nexus`**.

## 1. Problème Métier Résolu
Dans les TP4–TP5, TechNexus assemble des PC portables (`PF1`, `PF2`) sur **3 niveaux de nomenclature (`BoM`)** à partir de composants achetés chez 4 fournisseurs distincts (`DisplayTech Maroc`, `Intel Corporation Maroc`, `Nvidia Tech SARL`, `Kingston Memory SARL`), puis les vend à des clients B2B (`Atlas Tech Distribution SARL`) sous une garantie commerciale globale de **24 mois**.

Odoo standard et les modules RMA 1-pour-1 de l'App Store ne savent pas :
1. **Éclater récursivement** une nomenclature multi-niveaux (`PF1 -> S1 -> A2 + A3`) jusqu'aux composants achetés pour comparer leurs garanties fournisseurs (`12m`, `24m`, `36m`, `60m`) à la garantie client (`24m`).
2. **Quantifier automatiquement l'exposition financière** liée aux écarts de garantie (ex. écran `A1` garanti 12 mois chez DisplayTech $\rightarrow$ **1 800 DH de risque**, soit **74,3 %** de couverture valeur).
3. **Arbitrer automatiquement les sinistres SAV** selon la date de panne (`RMA Fournisseur (0 DH)` vs `Prise en Charge Interne TechNexus` vs `Hors Garantie Client`) et recalculer la **marge résiduelle réelle** (`2 500 DH -> 700 DH`).

## 2. Structure du Dépôt
- `technexus_bom_warranty/` : module Odoo 19 installable (`__manifest__.py`, 4 modèles Python, sécurité Odoo 19 `res.groups.privilege`, vues `<list>` / `<form>` / `<search>` / `<kanban>` / `<graph>`, rapport PDF QWeb, données de démo autonomes).
- `data_csv/` & `scripts/seed_technexus.py` : données nettoyées (MAD, Maroc) pour réinitialiser l'environnement TechNexus Solutions en local.

## 3. Installation Locale (Odoo 19.0 Community & PostgreSQL 16)
1. Cloner ce dépôt et ajouter le dossier parent de `technexus_bom_warranty` dans `addons_path` de votre `odoo.conf` (ou placer/lier le module dans `AppData\Local\OpenERP S.A.\Odoo\addons\19.0`).
2. Créer ou utiliser la base locale `technexus_solutions` (langue `fr_FR`, pays `MA`, devise `MAD`) :
   ```powershell
   python "C:\Program Files\Odoo 19.0.20260817\server\odoo-bin" module install -c "C:\Program Files\Odoo 19.0.20260817\server\odoo.conf" -d technexus_solutions technexus_bom_warranty
   ```
3. (Optionnel) Pour recréer les données TP de TechNexus Solutions :
   ```powershell
   python scripts/seed_technexus.py --url http://localhost:8069 --db technexus_solutions --user admin --password admin
   ```

## 4. Équipe & Encadrement
- **Trinôme MGSI 2 :** Imad ATMANI, Walid BENSALEH, Haytam ELGUEROUA
- **Encadrement :** Pr. Aya BOUCHANTOUF / Pr. Lamghari — ENSA Khouribga (USMS)
