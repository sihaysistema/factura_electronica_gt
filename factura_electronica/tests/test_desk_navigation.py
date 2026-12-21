# -*- coding: utf-8 -*-
# Copyright (c) 2026, Si Hay Sistema and contributors
# For license information, please see license.txt
"""Dock and Sidebar shipped for Frappe v16. No Frappe site is required."""

from __future__ import unicode_literals

import csv
import json
import os
import unittest

_APP_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
_MODULE_ROOT = os.path.join(_APP_ROOT, "factura_electronica")
_WORKSPACE = os.path.join(
    _MODULE_ROOT, "workspace", "factura_electronica", "factura_electronica.json"
)
_DOCK = os.path.join(_APP_ROOT, "dock", "factura_electronica", "factura_electronica.json")
_SIDEBAR = os.path.join(
    _MODULE_ROOT, "sidebar", "factura_electronica", "factura_electronica.json"
)
_TRANSLATIONS = os.path.join(_APP_ROOT, "translations", "es.csv")

# Optional apps. Sidebar rows must not name their DocTypes: a missing target
# is dropped by Frappe, but a shipped link to an absent app is still a phantom.
_OPTIONAL_APP_DOCTYPES = (
    "Expense Claim Detail",
    "Identification Document Type",
)

_SECTION_LABELS = (
    "Invoicing",
    "Purchases",
    "Retentions",
    "Taxes",
    "Reports",
    "Configuration",
)

_TRANSLATED_LABELS = {
    "Home": "Inicio",
    "Invoicing": "Facturación",
    "Purchases": "Compras",
    "Retentions": "Retenciones",
    "Taxes": "Impuestos",
    "Reports": "Reportes",
    "Configuration": "Configuración",
}


def _load_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def _doctype_index():
    index = {}
    folder = os.path.join(_MODULE_ROOT, "doctype")
    for name in os.listdir(folder):
        path = os.path.join(folder, name, name + ".json")
        if os.path.isfile(path):
            doc = _load_json(path)
            index[doc["name"]] = doc
    return index


def _report_index():
    index = {}
    folder = os.path.join(_MODULE_ROOT, "report")
    for name in os.listdir(folder):
        path = os.path.join(folder, name, name + ".json")
        if os.path.isfile(path):
            doc = _load_json(path)
            index[doc["name"]] = doc
    return index


def _workspace_targets(workspace):
    targets = {("Workspace", workspace["name"])}
    for row in workspace.get("shortcuts") or []:
        if row.get("link_to") and row.get("type"):
            targets.add((row["type"], row["link_to"]))
    for row in workspace.get("links") or []:
        if row.get("type") == "Link" and row.get("link_to") and row.get("link_type"):
            targets.add((row["link_type"], row["link_to"]))
    return targets


def _sidebar_targets(sidebar):
    targets = set()
    for row in sidebar.get("items") or []:
        if row.get("type") == "Link" and row.get("link_to") and row.get("link_type"):
            targets.add((row["link_type"], row["link_to"]))
    return targets


def _translation_map():
    mapping = {}
    with open(_TRANSLATIONS, encoding="utf-8") as handle:
        for row in csv.reader(handle):
            if len(row) >= 2 and row[0]:
                mapping[row[0]] = row[1]
    return mapping


class TestDeskNavigation(unittest.TestCase):
    def test_dock_file_mounts_on_erpnext_and_opens_the_app_sidebar(self):
        dock = _load_json(_DOCK)
        self.assertEqual(dock["doctype"], "Dock")
        self.assertEqual(dock["name"], "factura_electronica")
        self.assertEqual(dock["app"], "factura_electronica")
        self.assertEqual(dock["standard"], 1)
        self.assertEqual(dock["mount_on"], "erpnext")
        self.assertEqual(len(dock["items"]), 1)
        row = dock["items"][0]
        self.assertEqual(row["link_type"], "Sidebar")
        self.assertEqual(row["link_to"], "Factura Electronica")
        self.assertEqual(row["title"], "Factura Electronica")
        self.assertTrue(row.get("icon"))
        self.assertFalse(row.get("hidden"))

    def test_sidebar_file_is_the_module_shell(self):
        sidebar = _load_json(_SIDEBAR)
        self.assertEqual(sidebar["doctype"], "Sidebar")
        self.assertEqual(sidebar["name"], "Factura Electronica")
        self.assertEqual(sidebar["title"], "Factura Electronica")
        self.assertEqual(sidebar["module"], "Factura Electronica")
        self.assertEqual(sidebar["app"], "factura_electronica")
        self.assertEqual(sidebar["standard"], 1)
        home = sidebar["items"][0]
        self.assertEqual(home["type"], "Link")
        self.assertEqual(home["label"], "Home")
        self.assertEqual(home["link_type"], "Workspace")
        self.assertEqual(home["link_to"], "Factura Electronica")
        self.assertEqual(home["child"], 0)

    def test_sidebar_sections_are_collapsible_and_hold_child_links(self):
        sidebar = _load_json(_SIDEBAR)
        sections = []
        current = None
        children = {label: [] for label in _SECTION_LABELS}
        for row in sidebar["items"][1:]:
            if row["type"] == "Section Break":
                self.assertEqual(row["collapsible"], 1)
                self.assertEqual(row["child"], 0)
                current = row["label"]
                sections.append(current)
                continue
            self.assertEqual(row["type"], "Link")
            self.assertEqual(row["child"], 1)
            self.assertIsNotNone(current)
            children[current].append(row["link_to"])
        self.assertEqual(tuple(sections), _SECTION_LABELS)
        for label in _SECTION_LABELS:
            self.assertTrue(children[label], label)

    def test_every_sidebar_link_points_at_an_existing_record(self):
        sidebar = _load_json(_SIDEBAR)
        doctypes = _doctype_index()
        reports = _report_index()
        workspace = _load_json(_WORKSPACE)
        pages_dir = os.path.join(_MODULE_ROOT, "page")
        self.assertFalse(os.path.isdir(pages_dir))

        for row in sidebar["items"]:
            if row["type"] != "Link":
                continue
            link_type = row["link_type"]
            link_to = row["link_to"]
            if link_type == "Workspace":
                self.assertEqual(link_to, workspace["name"])
            elif link_type == "DocType":
                self.assertIn(link_to, doctypes)
                self.assertFalse(doctypes[link_to].get("istable"))
            elif link_type == "Report":
                self.assertIn(link_to, reports)
            else:
                self.fail("unexpected link_type {0} for {1}".format(link_type, link_to))
            self.assertNotIn(link_to, _OPTIONAL_APP_DOCTYPES)

    def test_sidebar_mirrors_the_workspace_and_includes_every_report(self):
        workspace = _load_json(_WORKSPACE)
        sidebar = _load_json(_SIDEBAR)
        sidebar_targets = _sidebar_targets(sidebar)
        for target in _workspace_targets(workspace):
            self.assertIn(target, sidebar_targets, target)

        reports = _report_index()
        for name in reports:
            self.assertIn(("Report", name), sidebar_targets, name)

        for name in (
            "GT Monthly Sales History",
            "GT Sales Ledger",
            "GT Item Sales History",
            "GT Item Sales Analytics",
            "VAT and Income Tax Retention Report",
        ):
            self.assertIn(("Report", name), sidebar_targets)

    def test_child_tables_are_left_out_of_the_sidebar(self):
        sidebar_targets = _sidebar_targets(_load_json(_SIDEBAR))
        for name, doc in _doctype_index().items():
            if doc.get("istable"):
                self.assertNotIn(("DocType", name), sidebar_targets, name)

    def test_standalone_doctypes_are_on_the_sidebar(self):
        sidebar_targets = _sidebar_targets(_load_json(_SIDEBAR))
        for name, doc in _doctype_index().items():
            if not doc.get("istable"):
                self.assertIn(("DocType", name), sidebar_targets, name)

    def test_reports_keep_the_reportes_facelec_role(self):
        for name, doc in _report_index().items():
            roles = {row.get("role") for row in doc.get("roles") or []}
            self.assertIn("Reportes Facelec", roles, name)

    def test_workspace_file_is_unchanged_in_name_and_public_flag(self):
        workspace = _load_json(_WORKSPACE)
        self.assertEqual(workspace["name"], "Factura Electronica")
        self.assertEqual(workspace["label"], "Factura Electronica")
        self.assertEqual(workspace["public"], 1)
        self.assertEqual(workspace["is_hidden"], 0)

    def test_old_workspace_sidebar_folder_is_not_shipped(self):
        self.assertFalse(os.path.isdir(os.path.join(_APP_ROOT, "workspace_sidebar")))

    def test_install_hooks_do_not_touch_dock_or_sidebar(self):
        install_py = os.path.join(_APP_ROOT, "install.py")
        with open(install_py, encoding="utf-8") as handle:
            source = handle.read()
        self.assertNotIn("Dock", source)
        self.assertNotIn("Sidebar", source)
        hooks_py = os.path.join(_APP_ROOT, "hooks.py")
        with open(hooks_py, encoding="utf-8") as handle:
            hooks = handle.read()
        self.assertIn("add_to_apps_screen", hooks)
        self.assertIn("/desk/sales-invoice", hooks)

    def test_section_labels_are_english_and_translated(self):
        sidebar = _load_json(_SIDEBAR)
        translations = _translation_map()
        labels = [row["label"] for row in sidebar["items"] if row.get("label")]
        for english, spanish in _TRANSLATED_LABELS.items():
            self.assertIn(english, labels)
            self.assertEqual(translations.get(english), spanish)
        for label in labels:
            self.assertNotRegex(label, r"[áéíóúñÁÉÍÓÚÑ]")


if __name__ == "__main__":
    unittest.main()
