from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class TechNexusWarrantyClaim(models.Model):
    _name = 'technexus.warranty.claim'
    _description = 'Demande SAV & Arbitrage de Garantie Croisée'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    name = fields.Char(
        string="Référence SAV",
        required=True,
        copy=False,
        readonly=True,
        default="Nouveau",
    )
    passport_id = fields.Many2one(
        'technexus.hardware.passport',
        string="Passeport Matériel",
        required=True,
        tracking=True,
    )
    partner_id = fields.Many2one(
        'res.partner',
        related='passport_id.partner_id',
        store=True,
        string="Client B2B",
    )
    product_id = fields.Many2one(
        'product.product',
        related='passport_id.product_id',
        store=True,
        string="Produit Fini",
    )
    currency_id = fields.Many2one(
        'res.currency',
        related='passport_id.currency_id',
        store=True,
        string="Devise",
    )
    component_line_id = fields.Many2one(
        'technexus.passport.component',
        string="Composant Défaillant",
        required=True,
        domain="[('passport_id', '=', passport_id)]",
        tracking=True,
    )
    supplier_id = fields.Many2one(
        'res.partner',
        related='component_line_id.supplier_id',
        store=True,
        string="Fournisseur Composant",
    )
    incident_date = fields.Date(
        string="Date de la panne",
        required=True,
        default=fields.Date.context_today,
        tracking=True,
    )
    months_since_delivery = fields.Integer(
        string="Ancienneté (mois)",
        compute='_compute_arbitration',
        store=True,
    )
    symptom = fields.Text(
        string="Symptôme constaté",
        required=True,
    )
    diagnostic_notes = fields.Text(string="Notes de diagnostic")
    arbitration_decision = fields.Selection(
        [
            ('supplier_rma', 'RMA Fournisseur (0 DH)'),
            ('internal_coverage', 'Prise en Charge Interne TechNexus'),
            ('out_of_warranty', 'Hors Garantie Client (Facturable)'),
        ],
        string="Décision d'Arbitrage",
        compute='_compute_arbitration',
        store=True,
        tracking=True,
    )
    net_company_cost = fields.Monetary(
        string="Coût Net TechNexus (DH)",
        compute='_compute_arbitration',
        store=True,
        currency_field='currency_id',
    )
    state = fields.Selection(
        [
            ('draft', 'Déclarée'),
            ('diagnosed', 'Diagnostiquée'),
            ('arbitrated', 'Arbitrée'),
            ('closed', 'Clôturée'),
        ],
        string="Statut",
        default='draft',
        required=True,
        tracking=True,
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'Nouveau') == 'Nouveau':
                vals['name'] = (
                    self.env['ir.sequence'].next_by_code('technexus.warranty.claim')
                    or 'Nouveau'
                )
        return super().create(vals_list)

    @api.onchange('passport_id')
    def _onchange_passport_id(self):
        if self.component_line_id and self.component_line_id.passport_id != self.passport_id:
            self.component_line_id = False

    @api.depends(
        'incident_date',
        'passport_id.delivery_date',
        'passport_id.customer_warranty_end',
        'component_line_id.supplier_warranty_end',
        'component_line_id.total_cost',
    )
    def _compute_arbitration(self):
        for rec in self:
            deliv = rec.passport_id.delivery_date
            inc = rec.incident_date
            if deliv and inc and inc >= deliv:
                rd = relativedelta(inc, deliv)
                rec.months_since_delivery = rd.years * 12 + rd.months
            else:
                rec.months_since_delivery = 0

            cust_end = rec.passport_id.customer_warranty_end
            sup_end = rec.component_line_id.supplier_warranty_end
            comp_cost = rec.component_line_id.total_cost if rec.component_line_id else 0.0

            if not inc or not cust_end:
                rec.arbitration_decision = False
                rec.net_company_cost = 0.0
            elif inc > cust_end:
                rec.arbitration_decision = 'out_of_warranty'
                rec.net_company_cost = 0.0
            elif sup_end and inc <= sup_end:
                rec.arbitration_decision = 'supplier_rma'
                rec.net_company_cost = 0.0
            else:
                rec.arbitration_decision = 'internal_coverage'
                rec.net_company_cost = comp_cost

    @api.constrains('incident_date', 'passport_id')
    def _check_incident_date_after_delivery(self):
        for rec in self:
            if (
                rec.incident_date
                and rec.passport_id.delivery_date
                and rec.incident_date < rec.passport_id.delivery_date
            ):
                raise ValidationError(
                    "La date de panne ne peut pas être antérieure à la date de livraison du passeport matériel."
                )

    @api.constrains('component_line_id', 'passport_id')
    def _check_component_belongs_to_passport(self):
        for rec in self:
            if rec.component_line_id and rec.component_line_id.passport_id != rec.passport_id:
                raise ValidationError(
                    "Le composant défaillant sélectionné n'appartient pas à ce passeport matériel."
                )

    def action_diagnose(self):
        for rec in self:
            if rec.passport_id.state == 'draft':
                raise UserError("Le passeport lié doit d'abord avoir sa BoM éclatée ou être activé.")
            rec.state = 'diagnosed'
        return True

    def action_arbitrate(self):
        for rec in self:
            if rec.state not in ('draft', 'diagnosed'):
                raise UserError("Seule une demande déclarée ou diagnostiquée peut être arbitrée.")
            rec.state = 'arbitrated'
        return True

    def action_close(self):
        for rec in self:
            if rec.state != 'arbitrated':
                raise UserError("Veuillez d'abord arbitrer le dossier avant de le clôturer.")
            rec.state = 'closed'
        return True

    def action_reset_draft(self):
        self.write({'state': 'draft'})
        return True
