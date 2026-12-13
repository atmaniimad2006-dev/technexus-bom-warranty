from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class TechNexusHardwarePassport(models.Model):
    _name = 'technexus.hardware.passport'
    _description = 'Passeport Matériel As-Built & Analyse de Garantie'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    name = fields.Char(
        string="Référence",
        required=True,
        copy=False,
        readonly=True,
        default="Nouveau",
    )
    serial_number = fields.Char(
        string="N° de Série (S/N)",
        required=True,
        copy=False,
        tracking=True,
    )
    product_id = fields.Many2one(
        'product.product',
        string="Produit Fini",
        required=True,
        tracking=True,
        domain="[('product_tmpl_id.bom_ids', '!=', False)]",
    )
    product_tmpl_id = fields.Many2one(
        'product.template',
        related='product_id.product_tmpl_id',
        store=True,
        string="Modèle d'article",
    )
    bom_id = fields.Many2one(
        'mrp.bom',
        string="Nomenclature (BoM)",
        tracking=True,
        domain="[('product_tmpl_id', '=', product_tmpl_id)]",
    )
    sale_order_id = fields.Many2one(
        'sale.order',
        string="Commande Client",
        tracking=True,
    )
    sale_line_id = fields.Many2one(
        'sale.order.line',
        string="Ligne de commande",
        domain="[('order_id', '=', sale_order_id)]",
        tracking=True,
    )
    production_id = fields.Many2one(
        'mrp.production',
        string="Ordre de Fabrication",
        tracking=True,
    )
    partner_id = fields.Many2one(
        'res.partner',
        string="Client B2B",
        tracking=True,
    )
    company_id = fields.Many2one(
        'res.company',
        string="Société",
        required=True,
        default=lambda self: self.env.company,
    )
    currency_id = fields.Many2one(
        'res.currency',
        related='company_id.currency_id',
        store=True,
        string="Devise",
    )
    delivery_date = fields.Date(
        string="Date de livraison",
        required=True,
        default=fields.Date.context_today,
        tracking=True,
    )
    customer_warranty_months = fields.Integer(
        string="Garantie client (mois)",
        required=True,
        default=24,
        tracking=True,
    )
    customer_warranty_end = fields.Date(
        string="Fin garantie client",
        compute='_compute_customer_warranty_end',
        store=True,
    )
    state = fields.Selection(
        [
            ('draft', 'Brouillon'),
            ('exploded', 'BoM Éclatée'),
            ('active', 'Actif'),
            ('expired', 'Expiré'),
        ],
        string="Statut",
        default='draft',
        required=True,
        tracking=True,
    )

    component_line_ids = fields.One2many(
        'technexus.passport.component',
        'passport_id',
        string="Composants As-Built (Feuilles BoM)",
    )
    claim_ids = fields.One2many(
        'technexus.warranty.claim',
        'passport_id',
        string="Sinistres / Demandes SAV",
    )
    claim_count = fields.Integer(
        string="Nb SAV",
        compute='_compute_claim_count',
    )

    bom_total_cost = fields.Monetary(
        string="Coût BoM (DH)",
        compute='_compute_financial_kpis',
        store=True,
        currency_field='currency_id',
    )
    sale_price = fields.Monetary(
        string="Prix de Vente HT",
        compute='_compute_financial_kpis',
        store=True,
        currency_field='currency_id',
    )
    initial_margin = fields.Monetary(
        string="Marge Brute Initiale",
        compute='_compute_financial_kpis',
        store=True,
        currency_field='currency_id',
    )
    covered_value = fields.Monetary(
        string="Valeur Couverte",
        compute='_compute_financial_kpis',
        store=True,
        currency_field='currency_id',
    )
    risk_exposure_dh = fields.Monetary(
        string="Exposition Risque (DH)",
        compute='_compute_financial_kpis',
        store=True,
        currency_field='currency_id',
    )
    coverage_pct = fields.Float(
        string="Couverture Valeur (%)",
        compute='_compute_financial_kpis',
        store=True,
        digits=(5, 1),
    )
    sav_cost_total = fields.Monetary(
        string="Coût SAV Interne Cumulé",
        compute='_compute_financial_kpis',
        store=True,
        currency_field='currency_id',
    )
    residual_margin = fields.Monetary(
        string="Marge Résiduelle",
        compute='_compute_financial_kpis',
        store=True,
        currency_field='currency_id',
    )
    notes = fields.Text(string="Notes techniques")

    _serial_number_uniq = models.Constraint(
        'unique(serial_number)',
        'Ce numéro de série est déjà attribué à un passeport matériel !',
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'Nouveau') == 'Nouveau':
                vals['name'] = (
                    self.env['ir.sequence'].next_by_code('technexus.hardware.passport')
                    or 'Nouveau'
                )
        return super().create(vals_list)

    @api.onchange('product_id')
    def _onchange_product_id(self):
        if self.product_id:
            self.customer_warranty_months = (
                self.product_id.product_tmpl_id.warranty_customer_months or 24
            )
            boms = self.env['mrp.bom'].search(
                [('product_tmpl_id', '=', self.product_id.product_tmpl_id.id)],
                limit=1,
            )
            self.bom_id = boms[:1]

    @api.onchange('sale_order_id')
    def _onchange_sale_order_id(self):
        if self.sale_order_id:
            if not self.partner_id:
                self.partner_id = self.sale_order_id.partner_id
            if not self.sale_line_id:
                matching = self.sale_order_id.order_line.filtered(
                    lambda l: l.product_id == self.product_id
                )
                if matching:
                    self.sale_line_id = matching[0]

    @api.onchange('sale_line_id')
    def _onchange_sale_line_id(self):
        if self.sale_line_id:
            if not self.sale_order_id:
                self.sale_order_id = self.sale_line_id.order_id
            if not self.partner_id:
                self.partner_id = self.sale_line_id.order_id.partner_id
            if self.sale_line_id.product_id and self.sale_line_id.product_id.product_tmpl_id.bom_ids:
                self.product_id = self.sale_line_id.product_id

    @api.depends('delivery_date', 'customer_warranty_months')
    def _compute_customer_warranty_end(self):
        for rec in self:
            if rec.delivery_date:
                rec.customer_warranty_end = rec.delivery_date + relativedelta(
                    months=rec.customer_warranty_months or 0
                )
            else:
                rec.customer_warranty_end = False

    def _compute_claim_count(self):
        for rec in self:
            rec.claim_count = len(rec.claim_ids)

    @api.depends(
        'component_line_ids.total_cost',
        'component_line_ids.risk_exposure_dh',
        'component_line_ids.gap_months',
        'product_id.lst_price',
        'sale_line_id.price_unit',
        'claim_ids.net_company_cost',
        'claim_ids.state',
    )
    def _compute_financial_kpis(self):
        for rec in self:
            bom_cost = sum(rec.component_line_ids.mapped('total_cost'))
            risk = sum(rec.component_line_ids.mapped('risk_exposure_dh'))
            covered = sum(
                rec.component_line_ids.filtered(lambda l: l.gap_months == 0).mapped('total_cost')
            )
            sale_unit = (
                rec.sale_line_id.price_unit
                if rec.sale_line_id
                else (rec.product_id.lst_price if rec.product_id else 0.0)
            )
            sav_cost = sum(
                rec.claim_ids.filtered(lambda c: c.state in ('arbitrated', 'closed')).mapped(
                    'net_company_cost'
                )
            )
            rec.bom_total_cost = bom_cost
            rec.sale_price = sale_unit
            rec.initial_margin = sale_unit - bom_cost
            rec.covered_value = covered
            rec.risk_exposure_dh = risk
            rec.coverage_pct = (covered / bom_cost * 100.0) if bom_cost > 0 else 0.0
            rec.sav_cost_total = sav_cost
            rec.residual_margin = (sale_unit - bom_cost) - sav_cost

    @api.constrains('customer_warranty_months')
    def _check_customer_warranty_months(self):
        for rec in self:
            if rec.customer_warranty_months < 0:
                raise ValidationError(
                    "La durée de garantie client doit être supérieure ou égale à 0 mois."
                )

    @api.constrains('state', 'component_line_ids')
    def _check_active_requires_exploded_bom(self):
        for rec in self:
            if rec.state in ('active', 'expired') and not rec.component_line_ids:
                raise ValidationError(
                    "Impossible d'activer un passeport sans composants issus d'une nomenclature éclatée. "
                    "Veuillez d'abord cliquer sur « Éclater BoM »."
                )

    def _find_bom_for_product(self, product):
        bom = self.env['mrp.bom'].search(
            [
                '|',
                ('product_id', '=', product.id),
                '&',
                ('product_id', '=', False),
                ('product_tmpl_id', '=', product.product_tmpl_id.id),
            ],
            order='sequence, id',
            limit=1,
        )
        return bom

    def _explode_bom_lines(self, bom, qty_factor=1.0, visited_boms=None):
        """Éclate récursivement une nomenclature multi-niveaux jusqu'aux composants feuilles achetés."""
        if visited_boms is None:
            visited_boms = set()
        if not bom or bom.id in visited_boms:
            return []

        visited = visited_boms | {bom.id}
        bom_base_qty = bom.product_qty or 1.0
        leaves = []

        for line in bom.bom_line_ids:
            comp = line.product_id
            line_qty = line.product_uom_id._compute_quantity(
                line.product_qty, comp.uom_id
            )
            effective_qty = qty_factor * (line_qty / bom_base_qty)
            sub_bom = line.child_bom_id or self._find_bom_for_product(comp)
            if sub_bom and sub_bom.id not in visited:
                leaves.extend(self._explode_bom_lines(sub_bom, effective_qty, visited))
            else:
                leaves.append((comp, effective_qty))
        return leaves

    def action_explode_bom(self):
        for rec in self:
            if rec.state in ('active', 'expired'):
                raise UserError("Impossible de ré-éclater la BoM sur un passeport déjà activé.")
            bom = rec.bom_id or rec._find_bom_for_product(rec.product_id)
            if not bom:
                raise UserError(
                    f"Aucune nomenclature (BoM) trouvée pour l'article « {rec.product_id.display_name} »."
                )
            rec.bom_id = bom
            raw_leaves = rec._explode_bom_lines(bom)
            if not raw_leaves:
                raise UserError("La nomenclature sélectionnée ne contient aucun composant exploitable.")

            aggregated = {}
            for comp, qty in raw_leaves:
                aggregated[comp.id] = aggregated.get(comp.id, 0.0) + qty

            rec.component_line_ids.unlink()
            line_vals = []
            for comp_id, qty in aggregated.items():
                comp = self.env['product.product'].browse(comp_id)
                seller = comp.seller_ids[:1]
                supplier = seller.partner_id if seller else False
                unit_cost = (
                    seller.price
                    if (seller and seller.price > 0)
                    else comp.standard_price
                )
                line_vals.append(
                    (
                        0,
                        0,
                        {
                            'component_id': comp.id,
                            'supplier_id': supplier.id if supplier else False,
                            'qty': qty,
                            'unit_cost': unit_cost,
                            'supplier_warranty_months': comp.product_tmpl_id.warranty_supplier_months,
                        },
                    )
                )
            rec.write({'component_line_ids': line_vals, 'state': 'exploded'})
        return True

    def action_activate(self):
        for rec in self:
            if not rec.component_line_ids:
                raise UserError("Veuillez d'abord éclater la nomenclature avant d'activer le passeport.")
            rec.state = 'active'
        return True

    def action_set_expired(self):
        self.write({'state': 'expired'})
        return True

    def action_reset_draft(self):
        for rec in self:
            if rec.claim_ids:
                raise UserError(
                    "Impossible de repasser en brouillon un passeport lié à des demandes SAV."
                )
            rec.state = 'draft'
        return True

    def action_view_claims(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': f"SAV — {self.name}",
            'res_model': 'technexus.warranty.claim',
            'view_mode': 'list,form,kanban',
            'domain': [('passport_id', '=', self.id)],
            'context': {'default_passport_id': self.id},
        }
