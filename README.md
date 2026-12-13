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
- `data_csv/` & `scripts/seed_technexus.py` : jeu de données TechNexus Solutions / `edu_Nexus` (MAD, Maroc) prêt à injecter via XML-RPC.
- `docs/Certificat_Garantie_Demo.pdf` : exemple de certificat PDF généré par le module.

## 3. Prérequis (Important)
- **Odoo 19.0 Community** installé localement (ex. installeur Windows `19.0.20260817` avec PostgreSQL 16 et `wkhtmltopdf`).
  > ⚠️ Incompatible avec Odoo 17/18 : le module utilise la syntaxe Odoo 19 (`<list>`, `res.groups.privilege`, `models.Constraint`, `is_storable`).
- **Git** et **Python 3** (le script `seed_technexus.py` n'utilise que la bibliothèque standard Python).
- **Linux / Docker uniquement :** installer `wkhtmltopdf` séparément pour l'export PDF QWeb (sous Windows, `wkhtmltopdf.exe` est déjà fourni dans `thirdparty\`).

## 4. Guide d'Installation pour les Collègues (Nouveau PC)

### Étape 1 — Cloner le dépôt GitHub
```powershell
git clone https://github.com/atmaniimad2006-dev/technexus-bom-warranty.git
cd technexus-bom-warranty
```

### Étape 2 — Déclarer le module dans Odoo 19
Odoo doit voir le sous-dossier `technexus_bom_warranty\` (celui qui contient `__manifest__.py`). Choisissez **une** des deux méthodes sous Windows :

- **Option A (recommandée, sans modifier `odoo.conf`) :** créer une jonction vers le dossier `addons\19.0` défini par `data_dir` dans `odoo.conf` (par défaut `%LOCALAPPDATA%\OpenERP S.A.\Odoo\addons\19.0`) :
  ```powershell
  mkdir "$env:LOCALAPPDATA\OpenERP S.A.\Odoo\addons\19.0" -Force | Out-Null
  cmd /c mklink /J "$env:LOCALAPPDATA\OpenERP S.A.\Odoo\addons\19.0\technexus_bom_warranty" "$PWD\technexus_bom_warranty"
  ```
- **Option B (via `odoo.conf`) :** ouvrir `C:\Program Files\Odoo 19.0.20260817\server\odoo.conf` et ajouter le chemin absolu vers le dossier cloné `technexus-bom-warranty` à la ligne `addons_path` (séparé par une virgule).

Puis **redémarrer le service Odoo** (PowerShell en Administrateur, ou via *Services Windows* `services.msc`) :
```powershell
Restart-Service odoo-server-19.0
```

### Étape 3 — Créer la base, installer les dépendances et peupler les données

#### Méthode 1 — Base complète TechNexus (`technexus_solutions`, recommandée)
1. **Créer la base locale** (`fr_FR`, pays `MA`, devise `MAD`, login `admin` / `admin`) depuis `http://localhost:8069/web/database/manager` **ou** via le Python d'Odoo :
   ```powershell
   & "C:\Program Files\Odoo 19.0.20260817\python\python.exe" "C:\Program Files\Odoo 19.0.20260817\server\odoo-bin" db init --language fr_FR --country MA --username admin --password admin technexus_solutions
   ```
   *(Si la commande `db init` demande des identifiants PostgreSQL différents de votre machine, créez simplement la base depuis `http://localhost:8069/web/database/manager` avec Pays = Maroc et Langue = Français.)*
2. **Installer les applications ERP et `technexus_bom_warranty`** :
   ```powershell
   & "C:\Program Files\Odoo 19.0.20260817\python\python.exe" "C:\Program Files\Odoo 19.0.20260817\server\odoo-bin" module install -c "C:\Program Files\Odoo 19.0.20260817\server\odoo.conf" -d technexus_solutions crm sale_management purchase stock mrp account contacts technexus_bom_warranty
   ```
   *(Alternative interface : Activer le mode développeur -> Applications -> **Mettre à jour la liste des applications** -> Installer **TechNexus BoM Warranty & Passport** ainsi que CRM, Comptabilité et Contacts.)*
3. **Peupler automatiquement les données TechNexus** (avec Odoo démarré sur `http://localhost:8069`) :
   ```powershell
   python scripts/seed_technexus.py --url http://localhost:8069 --db technexus_solutions --user admin --password admin
   ```
   Ce script idempotent crée l'entreprise `TechNexus Solutions` (Maroc / `MAD`), les 3 utilisateurs du trinôme, les 10 partenaires, les 18 articles + durées de garantie (`A1–A6`, `PF1–PF2`), les entrepôts `WH`/`HA`, les 4 nomenclatures 3 niveaux (`BOM-S1`, `BOM-S2`, `BOM-PF1`, `BOM-PF2`) et le flux complet TP5 (achats, 4 OF terminés, commande `S00001` livrée).

#### Méthode 2 — Depuis une sauvegarde `.zip` partagée par l'équipe
Restaurer le fichier `.zip` via `http://localhost:8069/web/database/manager`, puis réaliser uniquement les **Étapes 1 et 2** ci-dessus (clone + jonction/addons_path + redémarrage de `odoo-server-19.0`).

#### Méthode 3 — Test autonome sur base vierge avec données de démo
Lors de la création d'une nouvelle base, cocher **Données de démonstration** (ou ajouter `--with-demo` dans `odoo-bin db init`), puis installer uniquement `technexus_bom_warranty` : Odoo chargera `demo/demo_data.xml` automatiquement.

### Étape 4 — Connexion et comptes disponibles
Ouvrir `http://localhost:8069` (ou `/web/database/selector` si plusieurs bases existent). Menu principal : **Garanties & Passeports**.

| Compte | Mot de passe | Rôle attribué par le seed |
|---|---|---|
| `imad@technexus.ma` | `technexus123` | Responsable Qualité & Garanties (droits complets) |
| `haytam@technexus.ma` | `technexus123` | Responsable Qualité & Garanties (droits complets) |
| `walid@technexus.ma` | `technexus123` | Technicien Assemblage & SAV (lecture / création / modification, suppression restreinte) |
| `admin` | `admin` | Administrateur & Responsable Garanties |

### Étape 5 — Synchronisation quotidienne en équipe (`git pull`)
1. Récupérer les mises à jour : `git pull`
2. Si du code Python/XML du module a changé, redémarrer `odoo-server-19.0` puis mettre à jour le module :
   ```powershell
   Restart-Service odoo-server-19.0
   & "C:\Program Files\Odoo 19.0.20260817\python\python.exe" "C:\Program Files\Odoo 19.0.20260817\server\odoo-bin" module upgrade -c "C:\Program Files\Odoo 19.0.20260817\server\odoo.conf" -d technexus_solutions technexus_bom_warranty
   ```
3. Ne jamais pousser votre base PostgreSQL ni `filestore` dans Git : chacun conserve sa base locale synchronisée via Git + `scripts/seed_technexus.py`.

## 5. Équipe & Encadrement
- **Trinôme MGSI 2 :** Imad ATMANI, Walid BENSALEH, Haytam ELGUEROUA
- **Encadrement :** Pr. Aya BOUCHANTOUF / Pr. Lamghari — ENSA Khouribga (USMS)
