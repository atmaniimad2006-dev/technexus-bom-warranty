from odoo import api, fields, models
from odoo.exceptions import ValidationError


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    warranty_supplier_months = fields.Integer(
        string="Garantie fournisseur (mois)",
        default=0,
        help="Durée de garantie accordée par le fournisseur pour ce composant acheté.",
    )
    warranty_customer_months = fields.Integer(
        string="Garantie client par défaut (mois)",
        default=24,
        help="Durée de garantie commerciale accordée au client B2B sur ce produit fini.",
    )

    @api.constrains('warranty_supplier_months', 'warranty_customer_months')
    def _check_warranty_durations(self):
        for rec in self:
            if rec.warranty_supplier_months < 0 or rec.warranty_customer_months < 0:
                raise ValidationError(
                    "Les durées de garantie fournisseur et client doivent être supérieures ou égales à 0 mois."
                )
