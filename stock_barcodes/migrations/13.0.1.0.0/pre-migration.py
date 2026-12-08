from odoo.addons.stock_barcodes.hooks import pre_init_hook
from openupgradelib import openupgrade

@openupgrade.migrate()
def migrate(env, version):
    pre_init_hook(env.cr)
