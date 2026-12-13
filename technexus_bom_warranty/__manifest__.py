{
    'name': 'TechNexus BoM Warranty & Passport',
    'version': '19.0.1.0.0',
    'category': 'Manufacturing/Manufacturing',
    'summary': 'Passeport Matériel As-Built & Arbitrage de Garanties Croisées sur Nomenclature Multi-Niveaux',
    'description': """
Module Odoo 19 sur-mesure conçu pour TechNexus Solutions (ENSA Khouribga — MGSI 2).
Permet :
- La saisie des durées de garantie fournisseur sur composants et garantie client sur produits finis.
- L'éclatement récursif des nomenclatures multi-niveaux (PF -> Semi-finis -> Composants achetés).
- La détection automatique des trous de garantie et du risque financier en DH (MAD).
- L'arbitrage SAV automatisé (RMA Fournisseur vs Prise en charge interne vs Hors garantie) et calcul de la marge résiduelle.
- L'édition d'un Certificat de Garantie As-Built & Exposition Risque en PDF (QWeb).
    """,
    'author': 'Imad ATMANI, Walid BENSALEH, Haytam ELGUEROUA — ENSA Khouribga',
    'website': 'https://github.com/atmaniimad2006-dev/technexus-bom-warranty',
    'depends': [
        'base',
        'mail',
        'sale_management',
        'purchase',
        'mrp',
        'stock',
    ],
    'data': [
        'security/security_groups.xml',
        'security/ir.model.access.csv',
        'data/ir_sequence_data.xml',
        'views/product_template_views.xml',
        'views/passport_views.xml',
        'views/claim_views.xml',
        'views/menus.xml',
        'report/passport_report.xml',
    ],
    'demo': [
        'demo/demo_data.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
