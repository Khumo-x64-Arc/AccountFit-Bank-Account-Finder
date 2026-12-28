<p align="center">
  <img src="external/favicon.svg" alt="AccountFit logo" height="110">
</p>

<h1 align="center">AccountFit</h1>

<p align="center">
  Find out which South African bank accounts you qualify for, and what each one would really cost you.
</p>

<p align="center">
  <a href="https://accountfit.onrender.com/"><img src="external/live-demo.svg" alt="Live demo" height="40"></a>
  <a href="https://render.com/deploy?repo=https://github.com/Khumo-x64-Arc/AccountFit-Bank-Account-Finder"><img src="https://render.com/images/deploy-to-render-button.svg" alt="Deploy to Render" height="40"></a>
</p>

<p align="center">
  <sub>The demo runs on a free plan, so the first page can take about a minute to load. Please use made-up details. No real payments are taken.</sub>
</p>

<p align="center">
  <a href="#features">Features</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#file-structure">File structure</a> ·
  <a href="#run-it-on-your-computer">Run it</a> ·
  <a href="#deploy-to-render">Deploy</a> ·
  <a href="#api">API</a>
</p>

<p align="center">
  <img src="external/Home_Screen.png" alt="The home screen, with accounts ranked for an income of R28,000 a month" width="850">
</p>

## Overview

Comparing bank accounts usually means visiting each bank's site and working out the fees and rewards yourself. AccountFit does it in one place. You enter your income before tax and what you spend, and it ranks the accounts you qualify for in a list that works like a playlist, with the best match first.

- **71 account options from 9 banks:** Absa, Capitec, Discovery, FNB, GoTyme, Investec, Nedbank, RMB and Standard Bank
- **One monthly figure for each account:** what it pays or costs you after fees, transaction charges, rewards and interest
- **No sign-up needed:** guests get their full ranking, and their answers aren't stored on the server
- **An AI chatbot** that finds accounts through conversation, with safeguards on every message
- **Two plans:** Free, and Plus at R100 a month through PayFast

| Part | Built with |
|---|---|
| Front end | Angular 22, TypeScript |
| Back end | Python, Django 5.2, Django REST Framework |
| Database | PostgreSQL, or SQLite on your own computer |
| AI | Groq API, Model Context Protocol (MCP) |
| Payments | PayFast |
| Hosting | Docker, Render |

> [!NOTE]
> AccountFit gives information, not financial advice. It isn't connected to any bank, and the bank always makes the final decision. The people, chats and payments in the screenshots are test data.

## Features

### Find accounts without signing up

<p align="center">
  <img src="external/1-landing.png" alt="The landing page, with the Free and Plus plans" width="600">
</p>

The landing page leads straight into the app. Only your income before tax is needed. Everything else makes the ranking more exact: groceries, fuel, pharmacy, travel, card spending, balance, cash withdrawals, debit orders and payments, and which shops you use.

Your ranking then appears in the app:

- **Top options** shows your best matches, and **Best from each bank** shows the strongest account at every bank.
- **Account details** breaks the monthly figure into its parts and lists all 16 comparison criteria.
- **Out of reach** shows the accounts you don't qualify for, with the reason for each.
- **The reward level slider** re-ranks everything from level 1 (no effort) to level 5 (top tier), because many rewards depend on how many of the bank's goals you meet.

Guest answers stay in the browser tab. If you sign up in the same tab, they move to your new account.

### Ask the account chatbot

<p align="center">
  <img src="external/3-chatbot.png" alt="A chat where the assistant lists the accounts someone qualifies for" width="850">
</p>

<p align="center">
  <img src="external/groq.png" alt="Powered by Groq" height="90">
</p>

You can describe your situation instead of filling in a form, for example: "I earn R28,000 a month before tax and spend R4,000 at Checkers". The chatbot needs a free account so that you can return to your chats.

1. The model picks out the facts you gave and passes them to a calculator through **tool calling**.
2. The calculator, not the AI, decides which accounts you qualify for and does every sum.
3. Two helper models review the result, one for costs and one for risks. The main model then writes the answer. This is a small **mixture of agents**.
4. The best three accounts appear as cards, with the facts that were used, so you can spot a mistake.

Chats are saved, and you can reopen, continue or delete them. A chat changes your saved profile only when you press **Save these answers to my profile**.

### Safeguards

<p align="center">
  <img src="external/4-chatbot-safeguards.png" alt="A stopped message, followed by a helpline reply to someone who may be at risk" width="850">
</p>

| Step | What happens |
|---|---|
| Before sending | ID, card, account and phone numbers and email addresses are removed |
| On the message | A safety model checks it against a written policy. A stopped message isn't kept or passed on |
| Someone at risk | They're shown the SADAG Suicide Crisis Helpline instead of a refusal |
| If the check fails | Nothing is sent |
| On the answer | Rand amounts, percentages and full account names must be in the data, or a plain answer replaces it. The safety model checks the answer too |
| Limits | 10 messages a minute, 40 a day, 1,000 characters each |

These lower the risk but don't remove it. Pattern matching can miss a personal detail, and the model can misread a fact.

### Compare accounts side by side (Plus)

<p align="center">
  <img src="external/6-compare.png" alt="Three accounts compared across the criteria" width="850">
</p>

Save accounts to your library, then compare up to four across all 16 criteria. You can download the comparison as a CSV file for Excel.

### Free and Plus plans

<p align="center">
  <img src="external/7-plan.png" alt="The plan page, with an active Plus subscription and its payment history" width="850">
</p>

| | Free | Plus |
|---|---|---|
| Price | R0 | R100 a month |
| Full ranking and account details | Yes | Yes |
| Chatbot | Yes | Yes |
| Saved accounts | Up to 5 | No limit |
| Side-by-side comparison | No | Up to 4 accounts |
| CSV download | No | Yes |

<p align="center">
  <img src="external/payfast.jpeg" alt="PayFast by Network" height="150">
</p>

People pay on PayFast's own page, so AccountFit never sees a card number. A payment counts only after four checks: PayFast's signature, its server address, the merchant and amount, and a confirmation from PayFast. Returning to the site after paying proves nothing by itself.

Cancelling stops future payments, and Plus lasts until the paid month ends. A late renewal gets three extra days.

### Staff insights

<p align="center">
  <img src="external/5-staff-insights.png" alt="Sign-up and question totals, with the staff agent below them" width="850">
</p>

A second agent answers staff questions such as "How many people signed up this month?" and "What do people ask most?". It chooses from five read-only queries: sign-ups, question topics, recent questions, chatbot activity and accounts suggested. It can't write SQL. Questions reach it without the person's name, contact details or amounts.

The page is only for staff accounts, which you make with `python manage.py createsuperuser`.

### Works on a phone

<p align="center">
  <img src="external/9-mobile.png" alt="The chatbot, home and plan screens on a phone" width="850">
</p>

On small screens, a bar at the bottom replaces the side library, and the ranking, chatbot and plans all still work.

### Privacy

The privacy notice was written around South Africa's Protection of Personal Information Act (POPIA). It says what is collected, why, and who else receives it. People can download their data or delete their account from inside the app. The app won't start in live mode until the operator's details are filled in.

<details>
<summary>See the full privacy notice page</summary>
<p align="center">
  <img src="external/8-privacy-notice.png" alt="The privacy notice page, before the operator's details are filled in" width="600">
</p>
</details>

### Use it from an AI app (MCP)

`backend/mcp_server.py` lets apps that support the Model Context Protocol, such as Claude Desktop, use the calculator. It has three read-only tools: `find_accounts`, `explain_account` and `list_accounts`. It needs no API key, and it can't see users, chats or payments. See [MCP server](#mcp-server) for the setup.

## How it works

```mermaid
flowchart LR
    A[Angular app] -->|/api/| B[Django]
    B --> C[Calculator<br>engine.py]
    C --> D[Account data<br>catalogue.json]
    B --> E[(PostgreSQL<br>or SQLite)]
    B -->|chat messages| F[Groq models]
    F -->|tool calls| B
    B -->|checkout| G[PayFast]
    G -->|payment notice| B
    H[AI app such as<br>Claude Desktop] --> I[MCP server]
    I --> C
```

For each account, the calculator first checks whether you qualify: your income, and must-haves such as an overdraft or lounge visits. Then it works out:

```
monthly result = rewards + interest - monthly fee - transaction charges
```

It applies each bank's reward tiers, partner shops and spending limits. Accounts are ranked by that result. The website, the chatbot and the MCP server all use the same calculator, so they agree with each other.

## File structure

```
AccountFit-Bank-Account-Finder/
├── backend/                     Django: the API, database, agents and payments
│   ├── banking/                 The main app
│   │   ├── engine.py            Who qualifies, and every calculation. No Django in it
│   │   ├── data/                Account data, and reference results used by the tests
│   │   ├── models.py            Database tables
│   │   ├── views.py, urls.py    The API
│   │   ├── serializers.py       Checks on incoming data
│   │   ├── services.py          Connects the engine to the database
│   │   ├── payfast.py           Checkout, payment notices and cancelling
│   │   ├── web.py               Caller's address, rate limits and health check
│   │   ├── agents/              The Groq agents
│   │   │   ├── accounts.py      Account chatbot and its helper models
│   │   │   ├── insights.py      Staff agent and its five queries
│   │   │   ├── guard.py         Safety policy and removal of personal numbers
│   │   │   ├── chat.py          Runs one message from start to finish
│   │   │   └── llm.py           Calls to Groq, and checks on figures
│   │   ├── management/commands/ check_chatbot, refresh_options, test_payment
│   │   ├── migrations/          Database changes, including loading the accounts
│   │   ├── static/logos/        Bank logos
│   │   └── tests.py, test_mcp.py
│   ├── config/                  Settings and top-level addresses
│   ├── web/                     The built Angular app, which Django serves
│   ├── mcp_server.py            MCP server
│   └── .env.example             Settings to copy into .env
├── frontend/                    Angular: everything people see
│   └── src/app/
│       ├── store.ts             App state and all calls to the API
│       ├── landing.ts           Landing page
│       ├── shell.ts             Layout: header, library and reward slider
│       ├── home.ts, accounts.ts, detail.ts    Ranking and account details
│       ├── profile.ts           Income and spending form
│       ├── chat.ts              Chatbot and staff insights
│       ├── compare.ts, plan.ts, auth.ts, privacy.ts
│       └── ui.ts                Shared parts, such as account covers and icons
├── external/                    Images in this README
├── Dockerfile                   Builds the front end and back end into one image
└── render.yaml                  Describes the web service and database to Render
```

How the parts fit together:

- **The two halves meet at `/api/`.** `store.ts` is the only front-end file that calls the API, and `views.py` answers.
- **`npm run build` writes to `backend/web`,** so one Django server delivers both the pages and the API.
- **Account data lives in `catalogue.json`.** After editing it, run `python manage.py refresh_options` to update the database.
- **To change a logo,** replace its file in `static/logos` and keep the name. If it has white lettering, add the bank to `LOGO_BACK` in `ui.ts`.

## Run it on your computer

You need Python 3.10 or newer. The Angular app is already built, so you don't need Node.

**Windows (Command Prompt)**

```bat
git clone https://github.com/Khumo-x64-Arc/AccountFit-Bank-Account-Finder.git
cd AccountFit-Bank-Account-Finder\backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py runserver
```

**Mac or Linux**

```bash
git clone https://github.com/Khumo-x64-Arc/AccountFit-Bank-Account-Finder.git
cd AccountFit-Bank-Account-Finder/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py runserver
```

Open http://localhost:8000. The ranking works straight away. The chatbot and payments need keys.

### Turn on the chatbot

1. Make a key at https://console.groq.com/keys and add it to `backend/.env` as `GROQ_API_KEY`.
2. Restart the server, then run `python manage.py check_chatbot`. It tries 11 examples against the real models, including unsafe messages, and saves nothing.

One answer can take up to seven Groq calls. Set `GROQ_MIXTURE=0` to skip the helper models, which is faster and cheaper. Groq retires models regularly, so you can change them with `GROQ_CHAT_MODEL`, `GROQ_GUARD_MODEL` and `GROQ_HELPER_MODELS`.

### Turn on payments

1. Make a sandbox account at https://sandbox.payfast.co.za and set a passphrase using only letters and numbers.
2. Add the merchant ID, merchant key and passphrase to `backend/.env`.
3. PayFast can't reach `localhost`, so run a tunnel such as `ngrok http 8000`. Set `SITE_URL` to its https address and `CLIENT_IP_HEADER=X-Forwarded-For`, then restart the server.

To try Plus without PayFast, run `python manage.py test_payment you@example.com`. It works only in development.

### Change the front end

You need Node 22.22.3 or newer (22.x), or 24.15 or newer. Keep Django running, then in a second window:

```bash
cd frontend
npm install
npm start        # live reload at http://localhost:4200
npm run build    # writes the finished app to backend/web
```

### Run the tests

```bash
cd backend
pip install -r requirements-mcp.txt    # optional: includes the MCP tests
python manage.py test
```

### MCP server

After `pip install -r requirements-mcp.txt`, open Settings > Developer > Edit Config in Claude Desktop and add this, with your own full paths:

```json
{
  "mcpServers": {
    "accountfit": {
      "command": "C:\\path\\to\\backend\\.venv\\Scripts\\python.exe",
      "args": ["C:\\path\\to\\backend\\mcp_server.py"]
    }
  }
}
```

On Mac or Linux, the command ends in `.venv/bin/python`. Restart the app, then ask "I earn R28,000 a month before tax. Which bank accounts do I qualify for?"

## Deployment 

 A finished deployment on Render can be found on [live demo](https://accountfit.onrender.com/).





<details>
<summary>Run the Docker image yourself</summary>

```bash
docker build -t accountfit .
docker run -p 8000:10000 -e DJANGO_DEBUG=1 -e DJANGO_SECRET_KEY=local -e DATABASE_URL=sqlite:////tmp/db.sqlite3 accountfit
```

Open http://localhost:8000. The data disappears with the container. To host it somewhere other than Render, set `CLIENT_IP_HEADER` to the header your proxy uses for the caller's address, and only if the proxy sets that header itself. The PayFast check and login limit depend on it.

</details>



## Database

<p align="center">
  <img src="external/postgresql.png" alt="PostgreSQL logo" height="110">
</p>

SQLite is the default on your own computer. For PostgreSQL, set `DATABASE_URL=postgres://user:password@host/name` before running `migrate`.

| Table | Holds |
|---|---|
| `User` | Email (used to log in), first name, hashed password, privacy notice version seen |
| `FinancialProfile` | One per user: gross monthly income, spending, reward level, current account |
| `AccountOption` | 71 account options with income limits, fees, 16 criteria and reward rules |
| `QualifyingOption` | Each account a user qualifies for, with its rank and monthly result. Rebuilt on every profile save |
| `SavedOption` | The user's library |
| `Conversation`, `Message` | Chats with the agents, the facts given and the accounts shown |
| `Subscription` | Plus: status, PayFast token, paid-until date |
| `Payment` | Each confirmed payment. Kept without the person's details if they delete their account |

## API

Everything is under `/api/` and needs a login, except `session/`, `register/`, `login/`, `options/` and `billing/notify/`. Changes need Django's CSRF token.

| Address | Methods |
|---|---|
| `session/` | GET: who is signed in |
| `register/`, `login/` | POST (10 tries a minute) |
| `logout/` | POST |
| `profile/` | GET, PATCH: saves income and spending, then rebuilds the qualifying options |
| `options/` | GET: every account, with the user's result or the reason it's out of reach. POST: the same for a guest, storing nothing |
| `saved/<slug>/` | PUT, DELETE |
| `chats/` | GET: previous chats. POST: start one. Staff add `kind=insights` |
| `chats/<id>/` | GET, POST (next message), DELETE |
| `insights/` | GET (staff): sign-up and question totals |
| `compare/?slug=a&slug=b` | GET (Plus): two to four accounts. Add `&as=csv` for a file |
| `billing/` | GET: plan and payments. POST: start a checkout. DELETE: cancel |
| `billing/notify/` | POST: PayFast's payment notices |
| `me/` | GET: all the user's data. DELETE: the account and its data (needs the password) |

## Data and trademarks

Fees, income limits and benefits come from [Discovery Bank's public comparison tool](https://www.discovery.co.za/bank/product-comparison-tool), dated August 2026. Discovery is one of the banks compared. Reward tiers and limits come from the banks' reward pages, read in December 2026, plus one third-party guide for some FNB limits. Tiers that weren't found (Discovery, Investec, and some travel and card spending) are estimates. Confirm fees and eligibility with the bank before you apply.

Bank, Groq, PayFast and PostgreSQL names and logos belong to their owners and are used only to identify them. AccountFit isn't affiliated with any of them. The look borrows layout ideas from Spotify and Vercel, and uses the Geist font, which Vercel publishes under an open licence.
