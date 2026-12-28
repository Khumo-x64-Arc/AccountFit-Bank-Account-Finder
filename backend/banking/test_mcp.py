"""The MCP server, called by a real MCP client over standard input and output. Skipped if the mcp package isn't installed."""
import asyncio
import sys
from pathlib import Path
from unittest import SkipTest

from django.db import models
from django.test import TestCase

from .models import FinancialProfile
from .services import work_out_options

try:
    from mcp import Client, StdioServerParameters, stdio_client
except ImportError:
    raise SkipTest("Install requirements-mcp.txt to test the MCP server")

SCRIPT = Path(__file__).resolve().parent.parent / "mcp_server.py"


class McpTests(TestCase):
    def ask(self, *calls):
        async def run():
            # Started from another folder with no settings, as an AI app would
            async with Client(stdio_client(StdioServerParameters(command=sys.executable, args=[str(SCRIPT)], cwd="/"))) as c:
                return (await c.list_tools()).tools, [await c.call_tool(n, a) for n, a in calls]
        return asyncio.run(run())

    def test_same_answer_as_the_website(self):
        facts = {"income": 28000, "groceries": 4000, "grocer": "checkers", "fuel": 2000, "fuel_brand": "shell", "credit_card": True}
        tools, (r, lounge) = self.ask(("find_accounts", {**facts, "limit": 20}), ("find_accounts", {"income": 28000, "lounge": True}))
        self.assertEqual({t.name for t in tools}, {"find_accounts", "explain_account", "list_accounts"})
        self.assertTrue(all(t.annotations.read_only_hint for t in tools))
        rows = work_out_options(FinancialProfile(**facts))
        got = r.structured_content
        self.assertEqual(got["qualifies_for"], len(rows))
        self.assertEqual([(a["slug"], a["net_a_month"]) for a in got["best_first"]], [(o.account_id, float(o.net)) for o in rows[:20]])
        self.assertLess(lounge.structured_content["qualifies_for"], len(rows))

    def test_other_tools_and_bad_input(self):
        _, (all_, one, low, *bad) = self.ask(
            ("list_accounts", {}), ("list_accounts", {"bank": "capitec"}), ("explain_account", {"slug": "rmb", "income": 10000}),
            ("find_accounts", {"income": -1}), ("find_accounts", {}), ("find_accounts", {"income": 20000, "grocer": "tesco"}), ("explain_account", {"slug": "../.env"}), ("list_accounts", {"bank": "nope"}))
        self.assertEqual(len(all_.structured_content["accounts"]), 71)
        self.assertTrue(all("Capitec" in a["account"] for a in one.structured_content["accounts"]))
        self.assertFalse(low.structured_content["income_is_enough"])
        for r in bad:
            self.assertTrue(r.is_error)

    def test_defaults_match_the_website(self):
        sys.path.insert(0, str(SCRIPT.parent))
        from mcp_server import DEFAULTS
        fields = {f.name: f.default for f in FinancialProfile._meta.concrete_fields if f.default is not models.NOT_PROVIDED}
        self.assertEqual(DEFAULTS, {k: v for k, v in fields.items() if k in DEFAULTS})
        self.assertEqual(set(DEFAULTS) | {"income"}, set(FinancialProfile(income=1).as_engine_input()))
