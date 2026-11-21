# Copyright 2026 Tecnativa - Carlos Dauden
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from lxml import etree

from odoo import Command
from odoo.tests import HttpCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestStockBarcodes(HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.ref("base.user_admin").group_ids = [
            Command.link(cls.env.ref("stock.group_production_lot").id),
            Command.link(cls.env.ref("stock.group_tracking_lot").id),
        ]
        cls.stock = cls.env.ref("stock.warehouse0").lot_stock_id
        customers = cls.env.ref("stock.stock_location_customers")
        Product = cls.env["product.product"]
        cls.product = Product.create(
            {"name": "Tour product", "is_storable": True, "barcode": "1234567890128"}
        )
        cls.product_lot = Product.create(
            {
                "name": "Tour lot product",
                "is_storable": True,
                "tracking": "lot",
                "barcode": "2345678901234",
            }
        )
        cls.lot = cls.env["stock.lot"].create(
            {"name": "TOUR-LOT", "product_id": cls.product_lot.id}
        )
        Quant = cls.env["stock.quant"]
        Quant._update_available_quantity(cls.product, cls.stock, 10)
        Quant._update_available_quantity(cls.product_lot, cls.stock, 10, lot_id=cls.lot)
        cls.picking = cls.env["stock.picking"].create(
            {
                "picking_type_id": cls.env.ref("stock.picking_type_out").id,
                "location_id": cls.stock.id,
                "location_dest_id": customers.id,
                "move_ids": [
                    Command.create(
                        {
                            "product_id": product.id,
                            "product_uom_qty": 3,
                            "location_id": cls.stock.id,
                            "location_dest_id": customers.id,
                        }
                    )
                    for product in (cls.product, cls.product_lot)
                ],
            }
        )
        cls.picking.action_confirm()
        cls.picking.action_assign()

    def test_open_barcode_screen(self):
        action = self.picking.action_barcode_scan()
        session = self.env[action["res_model"]].browse(action["res_id"])
        self.assertEqual(session._capture_document(), self.picking)
        self.assertEqual(
            action["views"],
            [
                (
                    self.env.ref("stock_barcodes.stock_capture_session_view_form").id,
                    "form",
                )
            ],
        )
        self.assertEqual(action["path"], "barcode-reader")

    def test_guided_current_card(self):
        """In guided mode the operation to capture now is the first card and
        the next one takes its place once captured"""
        self.picking._capture_profile().guided = True
        session = self.env["stock.capture.session"].browse(
            self.picking.action_barcode_scan()["res_id"]
        )
        first = session.card_line_ids[0]
        self.assertEqual(first, session.card_line_id)
        first.with_context(
            capture_session_id=session.id
        ).action_capture_card_remaining()
        self.assertTrue(first.picked)
        self.assertNotEqual(session.card_line_id, first)
        self.assertEqual(session.card_line_ids[0], session.card_line_id)

    def _card_modes(self, action):
        arch = self.env["stock.capture.session"].get_views(
            [(action["views"][0][0], "form")]
        )["views"]["form"]["arch"]
        return etree.fromstring(arch).xpath(
            "//field[@name='card_move_ids' or @name='card_line_ids']/@mode"
        )

    def test_cards_on_wide_screens(self):
        """The profile can show the pending operations as cards on wide
        screens too, instead of a table"""
        action = self.picking.action_barcode_scan()
        self.assertEqual(self._card_modes(action), ["list,kanban", "list,kanban"])
        self.picking._capture_profile().cards_on_wide_screens = True
        action = self.picking.action_barcode_scan()
        self.assertEqual(self._card_modes(action), ["kanban", "kanban"])

    def test_open_batch(self):
        batch = self.env["stock.picking.batch"].create(
            {"picking_ids": [Command.set(self.picking.ids)]}
        )
        batch.action_confirm()
        action = batch.action_capture_open()
        self.assertEqual(action["path"], "barcode-reader")
        session = self.env[action["res_model"]].browse(action["res_id"])
        self.assertEqual(len(session.card_line_ids), 2)

    def test_cards_grouped_on_first_load(self):
        """The web client reads the screen without the context of its cards:
        the card of a group still shows the quantity of the whole group"""
        self.picking._capture_profile().card_group = "location_product"
        lot_2 = self.env["stock.lot"].create(
            {"name": "TOUR-LOT-2", "product_id": self.product_lot.id}
        )
        self.env["stock.quant"]._update_available_quantity(
            self.product_lot, self.stock, 5, lot_id=lot_2
        )
        picking = self.env["stock.picking"].create(
            {
                "picking_type_id": self.picking.picking_type_id.id,
                "location_id": self.stock.id,
                "location_dest_id": self.picking.location_dest_id.id,
                "move_ids": [
                    Command.create(
                        {
                            "product_id": self.product_lot.id,
                            "product_uom_qty": 11,
                            "location_id": self.stock.id,
                            "location_dest_id": self.picking.location_dest_id.id,
                        }
                    )
                ],
            }
        )
        picking.action_confirm()
        picking.action_assign()
        self.assertEqual(len(picking.move_line_ids), 2)
        session = self.env["stock.capture.session"].browse(
            picking.action_barcode_scan()["res_id"]
        )
        spec = {"card_line_ids": {"fields": {"capture_card_quantity": {}}}}
        cards = session.web_read(spec)[0]["card_line_ids"]
        self.assertEqual([card["capture_card_quantity"] for card in cards], [11])

    def test_validate_batch(self):
        """A validated batch goes back to the batches in progress of its
        operation type, to read the next one"""
        batch = self.env["stock.picking.batch"].create(
            {"picking_ids": [Command.set(self.picking.ids)]}
        )
        batch.action_confirm()
        session = self.env["stock.capture.session"].browse(
            batch.action_capture_open()["res_id"]
        )
        for card in session.card_line_ids:
            card.with_context(
                capture_session_id=session.id
            ).action_capture_card_remaining()
        action = session.action_validate()
        self.assertEqual(batch.state, "done")
        self.assertEqual(action["res_model"], "stock.picking.batch")
        self.assertEqual(action["target"], "main")
        self.assertEqual(
            action["context"]["search_default_picking_type_id"],
            [self.picking.picking_type_id.id],
        )
        self.assertTrue(action["context"]["search_default_in_progress"])

    def test_main_menu(self):
        # A warehouse user, who cannot read window actions
        user = new_test_user(
            self.env, login="stock_user", groups="stock.group_stock_user"
        )
        BarcodesAction = self.env["stock.barcodes.action"].with_user(user)
        tiles = BarcodesAction.get_main_menu()
        deliveries = next(t for t in tiles if t["name"] == "Deliveries")
        self.assertGreaterEqual(deliveries["count"], 1)
        action = BarcodesAction.browse(deliveries["id"]).open_action()
        self.assertEqual(action["res_model"], "stock.picking.type")
        self.assertTrue(action["context"]["search_default_capture_outgoing"])
        inventory = self.env.ref("stock_barcodes.stock_barcodes_action_inventory")
        action = inventory.with_user(user).open_action()
        session = self.env[action["res_model"]].browse(action["res_id"])
        self.assertEqual(session._capture_document(), self.stock)

    def test_ready_transfers_help(self):
        action = self.env.ref("stock.picking_type_out").action_barcode_ready_pickings()
        Picking = self.env["stock.picking"].with_context(**action["context"])
        help_message = Picking.get_empty_list_help("")
        self.assertIn("No transfers ready to read", help_message)
        # Not the stock help offering to install the barcode application
        self.assertNotIn("action_install_barcode", help_message)
        self.assertIn(
            "action_install_barcode",
            self.env["stock.picking"].get_empty_list_help(""),
        )

    def test_action_barcode(self):
        inventory = self.env.ref("stock_barcodes.stock_barcodes_action_inventory")
        inventory.barcode = "MENU-INVENTORY"
        action = self.env["stock.barcodes.action"].open_by_barcode("MENU-INVENTORY")
        self.assertEqual(action["res_model"], "stock.capture.session")
        self.assertFalse(self.env["stock.barcodes.action"].open_by_barcode("NOPE"))

    def test_scan_tour(self):
        admin = self.env.ref("base.user_admin")
        session_id = self.picking.with_user(admin).action_barcode_scan()["res_id"]
        self.start_tour(
            f"/odoo/barcode-reader/{session_id}", "stock_barcodes_scan", login="admin"
        )
        self.assertEqual(self.picking.state, "done")
        move = self.picking.move_ids.filtered(lambda m: m.product_id == self.product)
        self.assertEqual(move.quantity, 3)
        move_lot = self.picking.move_ids - move
        self.assertEqual(move_lot.quantity, 1)
        self.assertEqual(move_lot.move_line_ids.lot_id, self.lot)
        backorder = self.env["stock.picking"].search(
            [("backorder_id", "=", self.picking.id)]
        )
        self.assertEqual(backorder.move_ids.product_uom_qty, 2)
