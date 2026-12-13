import argparse
import xmlrpc.client


def connect(url, db, username, password):
    common = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common", allow_none=True)
    uid = common.authenticate(db, username, password, {})
    if not uid:
        raise RuntimeError(f"Authentification échouée sur {url} (DB={db}, user={username})")
    models = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object", allow_none=True)

    def ex(model, method, *args, **kwargs):
        return models.execute_kw(db, uid, password, model, method, list(args), kwargs)

    return uid, ex


def get_or_create(ex, model, domain, vals):
    ids = ex(model, "search", domain, limit=1)
    if ids:
        return ids[0], False
    new_id = ex(model, "create", vals)
    return new_id, True


def ref_id(ex, xml_id):
    if "." not in xml_id:
        return False
    mod, name = xml_id.split(".", 1)
    rows = ex(
        "ir.model.data",
        "search_read",
        [["module", "=", mod], ["name", "=", name]],
        fields=["res_id"],
        limit=1,
    )
    return rows[0]["res_id"] if rows else False


def main():
    parser = argparse.ArgumentParser(description="Seed TechNexus Solutions / edu_Nexus dans Odoo 19.0")
    parser.add_argument("--url", default="http://localhost:8069")
    parser.add_argument("--db", default="technexus_solutions")
    parser.add_argument("--user", default="admin")
    parser.add_argument("--password", default="admin")
    parser.add_argument("--with-flows", action="store_true", default=True, help="Créer aussi les flux achats/OF/vente TP5")
    args = parser.parse_args()

    uid, ex = connect(args.url, args.db, args.user, args.password)
    print(f"[OK] Connecté à {args.url} (DB={args.db}, UID={uid})")

    # 1. Pays Maroc & Devise MAD + Mise à jour Société
    ma_ids = ex("res.country", "search", [["code", "=", "MA"]], limit=1)
    ma_id = ma_ids[0] if ma_ids else False
    mad_ids = ex("res.currency", "search", [["name", "=", "MAD"]], limit=1)
    mad_id = mad_ids[0] if mad_ids else False
    if mad_id:
        ex("res.currency", "write", [mad_id], {"active": True})

    company_ids = ex("res.company", "search", [], limit=1)
    company_id = company_ids[0]
    company_vals = {
        "name": "TechNexus Solutions",
        "street": "Boulevard Zerktouni, Technopark",
        "city": "Casablanca",
        "email": "contact@technexus.ma",
        "phone": "+212 522 00 00 00",
        "website": "https://technexus.ma",
    }
    if ma_id:
        company_vals["country_id"] = ma_id
    if mad_id:
        company_vals["currency_id"] = mad_id
    ex("res.company", "write", [company_id], company_vals)
    print("[OK] Société mise à jour : TechNexus Solutions (MAD, Maroc)")

    # 2. Utilisateurs du trinôme
    group_xmlids = [
        "base.group_user",
        "sales_team.group_sale_manager",
        "purchase.group_purchase_manager",
        "stock.group_stock_manager",
        "mrp.group_mrp_manager",
        "account.group_account_invoice",
    ]
    gids = [gid for gid in (ref_id(ex, x) for x in group_xmlids) if gid]
    mgr_warranty_gid = ref_id(ex, "technexus_bom_warranty.group_warranty_manager")
    tech_warranty_gid = ref_id(ex, "technexus_bom_warranty.group_warranty_technician")
    team_users = [
        ("Imad ATMANI", "imad@technexus.ma", mgr_warranty_gid),
        ("Walid BENSALEH", "walid@technexus.ma", tech_warranty_gid),
        ("Haytam ELGUEROUA", "haytam@technexus.ma", mgr_warranty_gid),
    ]
    for uname, login, warranty_gid in team_users:
        uid_existing = ex("res.users", "search", [["login", "=", login]], limit=1)
        if not uid_existing:
            user_gids = list(gids)
            if warranty_gid and warranty_gid not in user_gids:
                user_gids.append(warranty_gid)
            uvals = {
                "name": uname,
                "login": login,
                "email": login,
                "password": "technexus123",
            }
            if user_gids:
                uvals["group_ids"] = [(6, 0, user_gids)]
            ex("res.users", "create", uvals)
        elif warranty_gid:
            rec = ex("res.users", "read", uid_existing, fields=["group_ids"])[0]
            already_has_role = warranty_gid in rec["group_ids"] or (
                mgr_warranty_gid and mgr_warranty_gid in rec["group_ids"]
            )
            if not already_has_role:
                ex("res.users", "write", uid_existing, {"group_ids": [(4, warranty_gid)]})
    print("[OK] Utilisateurs du trinôme prêts (mot de passe initial : technexus123)")

    # 3. Partenaires (Clients & Fournisseurs)
    partners_spec = [
        ("Atlas Tech Distribution SARL", 1, 0, "Boulevard Zerktouni, Immeuble Horizon", "Casablanca", "contact@atlastech.ma", "+212 522 10 20 30"),
        ("TechMaroc SA", 1, 0, "Technopark Casablanca", "Casablanca", "achat@techmaroc.ma", "+212 522 30 40 50"),
        ("Cisco Systems MENA", 1, 1, "Casablanca Nearshore Park", "Casablanca", "mena@cisco-partner.ma", "+212 522 50 60 70"),
        ("assalam", 1, 0, "Quartier Administratif", "Khouribga", "contact@assalam.ma", "+212 523 40 50 60"),
        ("DisplayTech Maroc", 0, 1, "Zone Industrielle Sapino", "Casablanca", "sales@displaytech.ma", "+212 522 71 81 91"),
        ("Intel Corporation Maroc", 0, 1, "Marina Center", "Casablanca", "orders@intel-maroc.ma", "+212 522 72 82 92"),
        ("Nvidia Tech SARL", 0, 1, "Sidi Maarouf", "Casablanca", "distribution@nvidia-tech.ma", "+212 522 73 83 93"),
        ("Kingston Memory SARL", 0, 1, "Ain Sebaa", "Casablanca", "b2b@kingston-maroc.ma", "+212 522 74 84 94"),
        ("Dell Maroc", 0, 1, "Casanearshore", "Casablanca", "enterprise@dell-maroc.ma", "+212 522 75 85 95"),
        ("Disty Technologies", 0, 1, "Bd Abdelmoumen", "Casablanca", "commandes@disty.ma", "+212 522 76 86 96"),
    ]
    partners = {}
    for pname, cust_r, supp_r, street, city, email, phone in partners_spec:
        pid, _ = get_or_create(
            ex,
            "res.partner",
            [["name", "=", pname]],
            {
                "name": pname,
                "is_company": True,
                "customer_rank": cust_r,
                "supplier_rank": supp_r,
                "street": street,
                "city": city,
                "country_id": ma_id,
                "email": email,
                "phone": phone,
            },
        )
        partners[pname] = pid
    print(f"[OK] {len(partners)} partenaires clients/fournisseurs synchronisés")

    # 4. Taxes TVA 20% Maroc (l10n_ma)
    sale_tax_ids = ex("account.tax", "search", [["type_tax_use", "=", "sale"], ["amount", "=", 20.0]], limit=1)
    purch_tax_ids = ex("account.tax", "search", [["type_tax_use", "=", "purchase"], ["amount", "=", 20.0]], limit=1)

    # 5. Articles (Composants A1-A6, Semi-finis S1-S2, Produits finis PF1-PF2, Services & Réseau TP2-TP3)
    products_spec = [
        # code, name, type, is_storable, sale_ok, purchase_ok, list_price, standard_price, supplier_name
        ("A1", "A1 - Châssis & Écran 144Hz", "consu", True, False, True, 1.0, 1800.0, "DisplayTech Maroc"),
        ("A2", "A2 - Processeur Intel Core i7", "consu", True, False, True, 1.0, 2800.0, "Intel Corporation Maroc"),
        ("A3", "A3 - Puce Graphique RTX 4060", "consu", True, False, True, 1.0, 2400.0, "Nvidia Tech SARL"),
        ("A4", "A4 - Châssis & Écran 60Hz", "consu", True, False, True, 1.0, 900.0, "DisplayTech Maroc"),
        ("A5", "A5 - Processeur Intel Core i5", "consu", True, False, True, 1.0, 1500.0, "Intel Corporation Maroc"),
        ("A6", "A6 - Barrette Mémoire RAM 16Go", "consu", True, False, True, 1.0, 400.0, "Kingston Memory SARL"),
        ("S1", "S1 - Carte Mère Gamer Assemblée", "consu", True, False, False, 1.0, 5200.0, None),
        ("S2", "S2 - Carte Mère Pro Assemblée", "consu", True, False, False, 1.0, 2300.0, None),
        ("PF1", "PF1 - PC Portable Gamer Nitro 15", "consu", True, True, False, 9500.0, 7000.0, None),
        ("PF2", "PF2 - PC Portable Pro EcoSlim", "consu", True, True, False, 5200.0, 3200.0, None),
        ("SRV-AUDIT", "Audit des Systèmes d'Information", "service", False, True, False, 5000.0, 0.0, None),
        ("SRV-ERP", "Intégration et Paramétrage ERP", "service", False, True, False, 4500.0, 0.0, None),
        ("IT-SRV-NEX", "Serveur d'Entreprise Nexus Pro", "consu", True, True, False, 25000.0, 18000.0, None),
        ("IT-WS-CFG", "Station de travail configurée", "consu", True, True, False, 15000.0, 11000.0, None),
        ("NET-RTR", "Routeur Réseau", "consu", True, True, True, 250.0, 180.0, "Dell Maroc"),
        ("NET-CBL", "Cables", "consu", True, True, True, 30.0, 15.0, "Cisco Systems MENA"),
        ("NET-RJ45", "Câbles Réseau RJ45", "consu", True, False, True, 15.0, 10.0, "Cisco Systems MENA"),
        ("NET-HUB", "HUB", "consu", True, True, True, 40.0, 25.0, "Disty Technologies"),
    ]

    tmpls = {}
    variants = {}
    for code, name, ptype, storable, sale_ok, purch_ok, lprice, sprice, supp_name in products_spec:
        vals = {
            "default_code": code,
            "name": name,
            "type": ptype,
            "sale_ok": sale_ok,
            "purchase_ok": purch_ok,
            "list_price": lprice,
            "standard_price": sprice,
        }
        if ptype == "consu":
            vals["is_storable"] = storable
        if sale_ok and sale_tax_ids:
            vals["taxes_id"] = [(6, 0, sale_tax_ids)]
        if purch_ok and purch_tax_ids:
            vals["supplier_taxes_id"] = [(6, 0, purch_tax_ids)]

        tid, _ = get_or_create(ex, "product.template", [["default_code", "=", code]], vals)
        tmpls[code] = tid
        prod_ids = ex("product.product", "search", [["product_tmpl_id", "=", tid]], limit=1)
        variants[code] = prod_ids[0]

        if supp_name and supp_name in partners:
            get_or_create(
                ex,
                "product.supplierinfo",
                [["product_tmpl_id", "=", tid], ["partner_id", "=", partners[supp_name]]],
                {
                    "product_tmpl_id": tid,
                    "partner_id": partners[supp_name],
                    "price": sprice,
                    "min_qty": 1.0,
                    "delay": 2,
                },
            )
    print(f"[OK] {len(tmpls)} articles, services et tarifs fournisseurs synchronisés")

    # 5b. Durées de garantie (si le module technexus_bom_warranty est déjà installé)
    prod_fields = ex(
        "product.template",
        "fields_get",
        ["warranty_supplier_months", "warranty_customer_months"],
        attributes=["type"],
    )
    if "warranty_supplier_months" in prod_fields and "warranty_customer_months" in prod_fields:
        supplier_warranties = {
            "A1": 12,
            "A2": 36,
            "A3": 24,
            "A4": 12,
            "A5": 36,
            "A6": 60,
        }
        customer_warranties = {
            "PF1": 24,
            "PF2": 24,
        }
        for code, months in supplier_warranties.items():
            if code in tmpls:
                ex("product.template", "write", [tmpls[code]], {"warranty_supplier_months": months})
        for code, months in customer_warranties.items():
            if code in tmpls:
                ex("product.template", "write", [tmpls[code]], {"warranty_customer_months": months})
        print("[OK] Durées de garantie fournisseur (A1-A6) et client (PF1-PF2) appliquées")

    # 6. Entrepôts WH (TechNexus Principal) et HA (edu_Nexus - Entrepôt 2)
    wh1 = ex("stock.warehouse", "search", [["code", "=", "WH"]], limit=1)
    if wh1:
        ex("stock.warehouse", "write", wh1, {"name": "TechNexus Principal"})
    get_or_create(
        ex,
        "stock.warehouse",
        [["code", "=", "HA"]],
        {"name": "edu_Nexus - Entrepôt 2", "code": "HA"},
    )
    print("[OK] Entrepôts WH et HA prêts")

    # 7. Nomenclatures BoM 3 niveaux (S1, S2 puis PF1, PF2)
    boms_spec = [
        ("BOM-S1", "S1", [("A2", 1.0), ("A3", 1.0)]),
        ("BOM-S2", "S2", [("A5", 1.0), ("A6", 2.0)]),
        ("BOM-PF1", "PF1", [("S1", 1.0), ("A1", 1.0)]),
        ("BOM-PF2", "PF2", [("S2", 1.0), ("A4", 1.0)]),
    ]
    boms = {}
    for bcode, prod_code, lines in boms_spec:
        bid, _ = get_or_create(
            ex,
            "mrp.bom",
            [["code", "=", bcode]],
            {
                "code": bcode,
                "product_tmpl_id": tmpls[prod_code],
                "product_qty": 1.0,
                "type": "normal",
                "bom_line_ids": [
                    (0, 0, {"product_id": variants[c], "product_qty": q})
                    for c, q in lines
                ],
            },
        )
        boms[bcode] = bid
    print("[OK] 4 Nomenclatures BoM 3 niveaux prêtes (BOM-S1, BOM-S2, BOM-PF1, BOM-PF2)")

    # 8. Flux représentatifs TP5 (Achats A1-A6, Réception, OF S1/S2/PF1/PF2, CRM + Vente Atlas Tech + Livraison)
    existing_so = ex("sale.order", "search", [["partner_id", "=", partners["Atlas Tech Distribution SARL"]]], limit=1)
    if args.with_flows and not existing_so:
        # Achats A1-A6
        po_specs = [
            ("DisplayTech Maroc", [("A1", 10.0, 1800.0), ("A4", 10.0, 900.0)]),
            ("Intel Corporation Maroc", [("A2", 10.0, 2800.0), ("A5", 10.0, 1500.0)]),
            ("Nvidia Tech SARL", [("A3", 10.0, 2400.0)]),
            ("Kingston Memory SARL", [("A6", 20.0, 400.0)]),
        ]
        for supp_name, lines in po_specs:
            po_id = ex(
                "purchase.order",
                "create",
                {
                    "partner_id": partners[supp_name],
                    "order_line": [
                        (0, 0, {"product_id": variants[c], "product_qty": q, "price_unit": p})
                        for c, q, p in lines
                    ],
                },
            )
            ex("purchase.order", "button_confirm", [po_id])
            po_data = ex("purchase.order", "read", [po_id], fields=["picking_ids"])[0]
            for pk_id in po_data["picking_ids"]:
                pk = ex("stock.picking", "read", [pk_id], fields=["move_ids"])[0]
                for mv_id in pk["move_ids"]:
                    mv = ex("stock.move", "read", [mv_id], fields=["product_uom_qty"])[0]
                    ex("stock.move", "write", [mv_id], {"quantity": mv["product_uom_qty"], "picked": True})
                ex("stock.picking", "button_validate", [pk_id], context={"skip_sms": True})

        # Ordres de fabrication S1, S2 puis PF1, PF2 (5 unités chacun)
        for pcode, bcode in [("S1", "BOM-S1"), ("S2", "BOM-S2"), ("PF1", "BOM-PF1"), ("PF2", "BOM-PF2")]:
            mo_id = ex(
                "mrp.production",
                "create",
                {
                    "product_id": variants[pcode],
                    "bom_id": boms[bcode],
                    "product_qty": 5.0,
                },
            )
            ex("mrp.production", "action_confirm", [mo_id])
            ex("mrp.production", "write", [mo_id], {"qty_producing": 5.0})
            mo_data = ex("mrp.production", "read", [mo_id], fields=["move_raw_ids"])[0]
            for mv_id in mo_data["move_raw_ids"]:
                mv = ex("stock.move", "read", [mv_id], fields=["product_uom_qty"])[0]
                ex("stock.move", "write", [mv_id], {"quantity": mv["product_uom_qty"], "picked": True})
            ex("mrp.production", "button_mark_done", [mo_id])

        # Opportunité CRM + Commande Vente Atlas Tech Distribution SARL (2x PF1 + 2x PF2)
        lead_id = ex(
            "crm.lead",
            "create",
            {
                "name": "Équipement Informatique Entreprise — 2 PC Gamer & 2 PC Pro",
                "type": "opportunity",
                "partner_id": partners["Atlas Tech Distribution SARL"],
                "expected_revenue": 29400.0,
                "probability": 90.0,
            },
        )
        so_id = ex(
            "sale.order",
            "create",
            {
                "partner_id": partners["Atlas Tech Distribution SARL"],
                "opportunity_id": lead_id,
                "order_line": [
                    (0, 0, {"product_id": variants["PF1"], "product_uom_qty": 2.0, "price_unit": 9500.0}),
                    (0, 0, {"product_id": variants["PF2"], "product_uom_qty": 2.0, "price_unit": 5200.0}),
                ],
            },
        )
        ex("sale.order", "action_confirm", [so_id])
        so_data = ex("sale.order", "read", [so_id], fields=["picking_ids"])[0]
        for pk_id in so_data["picking_ids"]:
            pk = ex("stock.picking", "read", [pk_id], fields=["move_ids"])[0]
            for mv_id in pk["move_ids"]:
                mv = ex("stock.move", "read", [mv_id], fields=["product_uom_qty"])[0]
                ex("stock.move", "write", [mv_id], {"quantity": mv["product_uom_qty"], "picked": True})
            ex("stock.picking", "button_validate", [pk_id])

        print("[OK] Flux complets TP5 créés (Achats A1-A6, Réceptions, 4 OF terminés, CRM + Vente S00001 livrée)")

    print("\n✅ PHASE 0 TERMINÉE : Base technexus_solutions prête pour le module technexus_bom_warranty !")


if __name__ == "__main__":
    main()
