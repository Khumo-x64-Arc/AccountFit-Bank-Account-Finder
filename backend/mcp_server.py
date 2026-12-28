"""Accountfit as an MCP server, so an AI app such as Claude Desktop can check South African bank accounts.

It uses the same calculator and account data as the website. It's read-only: it doesn't open the website's database,
needs no API key, and can't see users, chats or payments.

    pip install -r requirements-mcp.txt
    python mcp_server.py          (an AI app normally starts this for you: see the README)
"""
from typing import Annotated, Any, Literal

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field

from banking import engine

CATALOGUE = engine.catalogue()
ACCOUNTS = {a["slug"]: a for a in CATALOGUE["accounts"]}
# The website's starting values for anything the person hasn't said. A test compares them with FinancialProfile.
DEFAULTS = {
    "credit_card": False, "overdraft": False, "lounge": False, "switch_shops": False, "level": 3, "balance": 0, "groceries": 0, "grocer": "other",
    "healthy_share": 30, "pharmacy": 0, "pharmacy_store": "other", "baby": 0, "fuel": 0, "fuel_brand": "other", "rides": 0, "other_card": 0,
    "local_flights": 0, "local_fare": 1500, "intl_trips": 0, "intl_fare": 15000, "hotels": 0, "car_hire": 0, "cash_draws": 2, "cash_amount": 500,
    "cash_at": "own", "debits": 4, "efts": 4, "instants": 0, "instant_amount": 500, "deposit": 0,
}
SOURCE = f"Bank details are from Discovery Bank's comparison tool, {CATALOGUE['as_of']}. The bank decides and may run a credit check. This is information, not financial advice."

server = MCPServer("accountfit", instructions=(
    "Finds which South African bank accounts a person qualifies for and what each would cost or pay them a month. "
    "Income must be before tax. Ask for it if you don't have it, and never guess spending. Quote only figures these tools return. " + SOURCE))
READ_ONLY = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)

Rand = Annotated[float, Field(ge=0, le=1_000_000)]
Income = Annotated[float, Field(gt=0, le=1_000_000, description="Income before tax, in rand a MONTH")]
Grocer = Literal["checkers", "picknpay", "woolworths", "spar", "foodlovers", "other"]
Pharmacy = Literal["clicks", "dischem", "other"]
Fuel = Literal["engen", "bp", "shell", "sasol", "caltex", "other"]


def label(a):
    return f"{a['bank']} {a['name']}"


def figures(r):
    return {"net_a_month": round(r["net"], 2), "fee": round(r["monthly_fee"], 2), "transaction_charges": round(r["transaction_charges"], 2),
            "rewards": round(r["rewards"], 2), "interest": round(r["interest"], 2)}


@server.tool(annotations=READ_ONLY)
def find_accounts(
    income: Income,
    groceries: Annotated[Rand, Field(description="Rand a month")] = 0, grocer: Grocer = "other",
    pharmacy: Annotated[Rand, Field(description="Rand a month")] = 0, pharmacy_store: Pharmacy = "other",
    fuel: Annotated[Rand, Field(description="Rand a month")] = 0, fuel_brand: Fuel = "other",
    other_card: Annotated[Rand, Field(description="Other card spending, rand a month")] = 0,
    balance: Annotated[Rand, Field(description="Balance usually kept in the account, rand")] = 0,
    level: Annotated[int, Field(ge=1, le=5, description="Effort put into the bank's rewards programme, 1 (none) to 5 (top tier)")] = 3,
    credit_card: Annotated[bool, Field(description="They want accounts that come with a credit card included")] = False,
    overdraft: Annotated[bool, Field(description="They must have an overdraft")] = False,
    lounge: Annotated[bool, Field(description="They must have airport lounge visits")] = False,
    limit: Annotated[int, Field(ge=1, le=20)] = 5,
) -> dict[str, Any]:
    """The bank accounts a person qualifies for, best first. A positive net_a_month pays them, and a negative one costs them."""
    given = {k: v for k, v in locals().items() if k in DEFAULTS or k == "income"}
    rows = engine.rank(list(ACCOUNTS.values()), {**DEFAULTS, **given})
    return {"qualifies_for": len(rows), "accounts_checked": len(ACCOUNTS), "best_first": [{"account": label(a), "slug": a["slug"], **figures(r)} for a, r in rows[:limit]], "note": SOURCE}


@server.tool(annotations=READ_ONLY)
def explain_account(slug: Annotated[str, Field(max_length=60, description="From find_accounts or list_accounts")], income: Income | None = None) -> dict[str, Any]:
    """Fees, benefits and requirements of one account. With an income, also says whether that income is enough."""
    a = ACCOUNTS.get(slug)
    if not a:
        raise ToolError("There's no account with that slug. Use list_accounts to find it.")
    out = {"account": label(a), "minimum_income_a_year": a["min_annual_income"], "maximum_income_a_year": a["max_annual_income"], "monthly_fee": float(a["monthly_fee"]),
           "comes_with_credit_card": a["needs_credit_card"], "details": dict(a["criteria"]), "about": a["note"], "note": SOURCE}
    if income:
        reasons = engine.blockers(a, {**DEFAULTS, "income": income, "credit_card": True})  # judge income alone
        out |= {"income_is_enough": not reasons, "why_not": reasons}
    return out


@server.tool(annotations=READ_ONLY)
def list_accounts(bank: Annotated[str | None, Field(max_length=40, description="Part of a bank's name. Leave out for every bank.")] = None) -> dict[str, Any]:
    """Every account in the data with its slug, minimum income and monthly fee."""
    rows = [a for a in ACCOUNTS.values() if not bank or bank.strip().lower() in a["bank"].lower()]
    if not rows:
        raise ToolError(f"No bank matches that. Banks: {', '.join(sorted({a['bank'] for a in ACCOUNTS.values()}))}.")
    return {"accounts": [{"account": label(a), "slug": a["slug"], "minimum_income_a_year": a["min_annual_income"], "monthly_fee": float(a["monthly_fee"])} for a in rows]}


if __name__ == "__main__":
    server.run()  # talks over standard input and output, so nothing here may print
