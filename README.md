# AccountFit-Bank-Account-Finder
 <p align= "center">
 <img src="external/favicon.svg" alt="Account Fit Logo" height="130">
 </p>

A Django and Angular app that shows which South African bank accounts someone qualifies for and what each would cost them based on their income level, expenses and rewards points they could receive from partner retail outlets they use day to day. It works without signing up. Signing up stores their answers, on a Free plan or Plus (R100 a month through PayFast).

Account Fit ranks the most compatible banking account in a tiered list similar to a Spotify playlist. The main premise of this application is to give the consumer a simple and easy way to determine which accounts they qualify without having to visit every single banking app and manually do a comparison and calculate potential savings and rewards.  

<p align= "center">
 <img src="external/1-landing.png" alt="Image of Landing Page" height="200"> 
  &nbsp;&nbsp;&nbsp;&nbsp;
 <img src="external/Home_Screen.png" alt="Image of Home Scree Logo" height="200"> 
 </p>



## Run it

You need Python 3.10 or newer. The Angular app is already built, so Node isn't needed just to run it.

Windows (Command Prompt):

    cd backend
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    copy .env.example .env
    python manage.py migrate
    python manage.py runserver

Mac or Linux: use `source .venv/bin/activate` in place of the third line, and `cp` in place of `copy`.
  

Open http://localhost:8000. To browse the database at http://localhost:8000/admin, first run `python manage.py createsuperuser`

## Change the front end

You need Node 22.22.3 or newer (22.x), or 24.15 or newer. Keep Django running, then in a second window:

    cd frontend
    npm install
    npm start          (live reload at http://localhost:4200)
    npm run build      (writes the finished app to backend/web)

## Payments (PayFast)  
<p align = "center"> 
 <img src = "external/payfast.jpeg" alt= "payfast logo" height= 130> 
</p>

AccountFit uses a PayFast API  as the online payment gateaway. 
A payment counts only after four checks: PayFast's signature, its server address, the merchant and amount, and a confirmation from PayFast. Returning to the site after paying proves nothing by itself. Cancelling stops future payments, and Plus lasts until the paid month ends. A late renewal gets three extra days. Subscriptions run for up to 120 months.

## The chatbot and the staff agent (Groq)

<p align = "center"> 
 <img src = "external/groq.png" alt= "groq logo" height= 130> 
</p>
Account fit uses a Groq API for its chatbot, which has guardrails and saves user chat history (provided they have signed up for an account). The app still runs without an API Key.

It tries both agents and the safeguards against the real models, using your key, and saves nothing. Run it again whenever you change a model or a prompt.


**Account chatbot** (`/app/chat`, needs a free account). The model asks questions and picks out facts. `engine.py` decides who qualifies and does every sum. After each check, two helper models review the result and the main model writes the final answer. `GROQ_MIXTURE=0` turns the helpers off, which is faster and cheaper. A chat changes the saved profile only when the person presses the button.
<img src = "external/chatbot.png alt= "groq logo" height= 130> 


**Staff agent** (`/app/insights`, staff only: make one with `createsuperuser`). It picks from five read-only queries: sign-ups, question topics, recent questions, chatbot activity and accounts suggested. It can't write SQL, and it sees questions without names, contact details or amounts. To add a question it can answer, add a function and a tool in `agents/insights.py`.

Safeguards, in order:

1. ID, card, account and phone numbers and email addresses are taken out before a message is stored or sent.
2. A safety model checks every message against the policy in `agents/guard.py`. A stopped message isn't kept or passed on. Someone who may be at risk is shown the SADAG helpline. If the check fails, nothing is sent.
3. Tool inputs are validated, and people reach only their own chats.
4. Every rand amount, percentage and full account name in an answer must be in the data. If not, a plain answer from the calculator or database is shown.
5. The safety model checks the answer too.
6. Limits: 10 messages a minute, 40 a day and 1,000 characters each (`settings.py`).

These lower the risk but don't remove it. The model can still misread a fact, so the app lists the facts it used under each answer.

## Database

<p align ="center">
 <img src ="external/postgresql.png" alt = "PostgreSQL logo" height = 130>
</p>
SQLite by default, in `backend/db.sqlite3`. For PostgreSQL set `DATABASE_URL=postgres://user:password@host/name` before `migrate`.

| Table | Holds |
|---|---|
| `User` | Email (used to log in), first name, hashed password, privacy notice version seen |
| `FinancialProfile` | One per user: gross monthly income, spending, reward level, current account |
| `AccountOption` | 71 account options with income limits, fees, 16 criteria and reward rules |
| `QualifyingOption` | Each account a user qualifies for, with rank and monthly result. Rebuilt on every profile save |
| `SavedOption` | The user's library |
| `Conversation`, `Message` | Chats with the agents, the facts given and the accounts shown |
| `Subscription` | Plus: status, PayFast token, paid-until date |
| `Payment` | Each confirmed payment. Kept without the person's details if they delete their account |

## API

All under `/api/`. Everything needs a login except `session/`, `register/`, `login/`, `options/` and `billing/notify/`. Changes need Django's CSRF token.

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

## Where things are

- `backend/banking/engine.py`: eligibility and cost arithmetic, with no Django in it
- `backend/banking/data/catalogue.json`: account data. After editing it, run `python manage.py refresh_options`
- `backend/banking/agents/`: the two Groq agents and their safeguards
- `backend/banking/static/logos/`: the banks' logos
- `backend/mcp_server.py`: the MCP server
- `backend/banking/tests.py` and `test_mcp.py`: run with `python manage.py test`
- `frontend/src/app/store.ts`: all calls to the API
- `frontend/src/app/shell.ts`: the dark app layout; `landing.ts`: the light landing page

## Render Deployment 

The `Dockerfile` builds the Angular app, puts it inside Django and starts one web server. `render.yaml` describes that service and a PostgreSQL database, both in Frankfurt.

To run the image on your own computer in development mode: `docker build -t accountfit .`, then `docker run -p 8000:10000 -e DJANGO_DEBUG=1 -e DJANGO_SECRET_KEY=local -e DATABASE_URL=sqlite:////tmp/db.sqlite3 accountfit`, and open http://localhost:8000. Its data disappears with the container.

## Data

Fees, income limits and benefits come from Discovery Bank's public comparison tool, dated August 2026. Reward tiers and limits come from the banks' reward pages, read in December 2026, plus one third-party guide for some FNB limits. Tiers that weren't found (Discovery, Investec, and some travel and card spending) are estimates. This is information, not financial advice.

The look borrows layout ideas from Spotify and Vercel. It uses no logos, artwork or fonts of theirs apart from Geist, which Vercel publishes under an open licence.
