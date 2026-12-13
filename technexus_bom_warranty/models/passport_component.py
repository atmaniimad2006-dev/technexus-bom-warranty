from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class TechNexusPassportComponent(models.Model):
    _name = 'technexus.passport.component'
    _description = 'Ligne Composant As-Built & Couverture Fournisseur'
    _order = 'gap_months desc, id'

    passport_id = fields.Many2one(
        'technexus.hardware.passport',
        string="Passeport",
        required=True,
        ondelete='cascade',
    )
    component_id = fields.Many2one(
        'product.product',
        string="Composant",
        required=True,
    )
    supplier_id = fields.Many2one(
        'res.partner',
        string="Fournisseur",
    )
    currency_id = fields.Many2one(
        'res.currency',
        related='passport_id.currency_id',
        store=True,
    )
    qty = fields.Float(
        string="Quantité",
        required=True,
        default=1.0,
    )
    unit_cost = fields.Monetary(
        string="Coût Unitaire",
        currency_field='currency_id',
    )
    total_cost = fields.Monetary(
        string="Coût Total",
        compute='_compute_component_metrics',
        store=True,
        currency_field='currency_id',
    )
    supplier_warranty_months = fields.Integer(
        string="Garantie Fournisseur (mois)",
        default=0,
    )
    supplier_warranty_end = fields.Date(
        string="Fin Garantie Fournisseur",
        compute='_compute_component_metrics',
        store=True,
    )
    gap_months = fields.Integer(
        string="Écart (mois)",
        compute='_compute_component_metrics',
        store=True,
        help="Mois non couverts par le fournisseur alors que le client est encore sous garantie.",
    )
    risk_exposure_dh = fields.Monetary(
        string="Exposition Risque (DH)",
        compute='_compute_component_metrics',
        store=True,
        currency_field='currency_id',
    )
    coverage_status = fields.Selection(
        [
            ('covered', 'Couvert'),
            ('partial_gap', 'Trou de Garantie'),
            ('uncovered', 'Non Garanti'),
        ],
        string="Couverture",
        compute='_compute_component_metrics',
        store=True,
    )

    @api.depends(
        'qty',
        'unit_cost',
        'supplier_warranty_months',
        'passport_id.delivery_date',
        'passport_id.customer_warranty_months',
    )
    def _compute_component_metrics(self):
        for rec in self:
            total = (rec.qty or 0.0) * (rec.unit_cost or 0.0)
            rec.total_cost = total

            deliv = rec.passport_id.delivery_date
            sup_m = rec.supplier_warranty_months or 0
            cust_m = rec.passport_id.customer_warranty_months or 0

            rec.supplier_warranty_end = (
                deliv + relativedelta(months=sup_m) if deliv else False
            )

            gap = max(0, cust_m - sup_m)
            rec.gap_months = gap
            rec.risk_exposure_dh = total if gap > 0 else 0.0

            if sup_m <= 0 and cust_m > 0:
                rec.coverage_status = 'uncovered'
            elif gap > 0:
                rec.coverage_status = 'partial_gap'
            else:
                rec.coverage_status = 'covered'

    @api.constrains('qty', 'supplier_warranty_months')
    def _check_positive_values(self):
        for rec in self:
            if rec.qty <= 0:
                raise ValidationError("La quantité du composant doit être strictement positive.")
            if rec.supplier_warranty_months < 0:
                raise ValidationError(
                    "La durée de garantie fournisseur du composant ne peut pas être négative."
                )
