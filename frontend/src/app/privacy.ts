import { Component, computed, inject } from '@angular/core';
import { RouterLink } from '@angular/router';
import { Store } from './store';
import { Mark } from './ui';

@Component({
  selector: 'app-privacy', imports: [RouterLink, Mark], host: { class: 'light' },
  template: `
  <header><a routerLink="/" class="brand"><app-mark [size]="28"/>Accountfit</a><a routerLink="/app">Open app</a></header>
  <main>
    <h1>Privacy notice</h1><p class="muted">Version {{ store.settings()?.privacy_version }}</p>
    @if (missing()) { <p class="draft"><b>Draft.</b> The operator hasn't filled in their details yet, so this notice isn't ready for the public.</p> }
    <section><h2>In short</h2><ul>
      <li>You can use Accountfit without an account. We work out your results and don't store your answers.</li>
      <li>If you sign up, we store your answers so we can show your results when you come back.</li>
      <li>If you use the chatbot, a company called Groq in the United States processes your messages. We save your chats so you can return to them.</li>
      <li>PayFast handles payments. We never see your card number.</li>
      <li>We don't sell your information, show adverts or track you across other sites.</li>
      <li>You can download or delete your information in the app at any time.</li></ul></section>
    <section><h2>Who is responsible</h2><dl>
      <div><dt>Responsible party</dt><dd>{{ o()?.name || blank }}</dd></div><div><dt>Address</dt><dd>{{ o()?.address || blank }}</dd></div>
      <div><dt>Information Officer</dt><dd>{{ o()?.information_officer || blank }}</dd></div><div><dt>Email</dt><dd>{{ o()?.email || blank }}</dd></div></dl>
      <p>This notice is given under section 18 of the Protection of Personal Information Act 4 of 2013 (POPIA).</p></section>
    <section><h2>What we collect, and why</h2><div class="scroll"><table><thead><tr><th>Information</th><th>Why we need it</th><th>Do you have to give it?</th></tr></thead><tbody>
      <tr><td>First name, email and password</td><td>To create your account and log you in. The password is stored only in a scrambled (hashed) form.</td><td>Only if you sign up</td></tr>
      <tr><td>Income before tax</td><td>To check which bank accounts you qualify for</td><td>Yes, to see results. Without it you can still browse every account.</td></tr>
      <tr><td>Spending, transactions, travel, balance and current account</td><td>To work out what each account would cost or pay you</td><td>No. Leaving them out makes results less exact.</td></tr>
      <tr><td>Accounts you save, and your results</td><td>To show your library and ranking when you return</td><td>Only if you sign up</td></tr>
      <tr><td>Chatbot messages, the income and spending you mention in them, and the answers</td><td>To answer you, show your previous chats, and see which topics people ask about</td><td>Only if you use the chatbot</td></tr>
      <tr><td>Plus payments: amount, date and PayFast reference</td><td>To run your subscription and keep tax records</td><td>Only if you buy Plus</td></tr>
      <tr><td>Technical records, such as your internet (IP) address and the pages requested</td><td>To limit login attempts, fix faults and keep the service secure</td><td>Collected automatically</td></tr>
      <tr><td>The privacy notice version you saw, and when</td><td>To show that we told you how your information is used</td><td>Recorded when you sign up</td></tr></tbody></table></div>
      <p>You give us most of this yourself. Payment confirmations come from PayFast, and technical records are created when you use the app. We never ask for your ID number, bank account number or banking password. We rely on your consent, and on needing the information to provide the service you signed up for.</p></section>
    <section><h2>Using it without an account</h2><p>Your answers stay in your browser tab. They're sent to our server to work out your results, and aren't saved there. Closing the tab clears them. If you sign up in the same tab, they're saved to your new account.</p></section>
    <section><h2>Who else gets it</h2><ul>
      <li><b>PayFast</b>, if you buy Plus: your first name, email, the amount and a reference. You enter your card details on PayFast's own page, under its privacy policy.</li>
      <li><b>Groq</b>, if you use the chatbot: your message, earlier messages in the same chat, and the income and spending answers you've saved. We don't send your name, email or account number. We take out ID, card and phone numbers and email addresses first, but we can't catch everything, so please leave them out. Groq is in the United States, so this is a transfer outside South Africa, and by sending a message you agree to it. Groq says it doesn't keep messages by default, but may log them for up to 30 days to fix faults or investigate abuse.</li>
      <li><b>Our hosting provider</b>, which stores the data for us: {{ o()?.hosting || blank }}</li>
      <li><b>Authorities</b>, only where the law requires it.</li></ul><p>We don't share anything with the banks. Their logos are stored on our server, so the banks can't see that you visited.</p></section>
    <section><h2>The chatbot</h2><p>An AI model holds the conversation. Our own calculator decides which accounts you qualify for. Automatic checks stop harmful messages, and we don't keep the text of a message they stop, only the reason. Our staff can ask a second AI tool, which also runs on Groq, how many people signed up and what people ask. It shows them questions without your name, contact details or amounts. A question can still contain other things you wrote about yourself.</p></section>
    <section><h2>How long we keep it</h2><p>You can delete any chat on the chat page. We keep your information until you delete your account. Deleting it removes your name, email, answers, results, chats and library straight away, and cancels Plus. We keep payment records for five years for tax, without your name or email.</p></section>
    <section><h2>Cookies and browser storage</h2><p>We use only what the app needs: one cookie that keeps you logged in, and one that protects forms from misuse. A guest's answers are kept in the browser tab. There are no advertising or tracking cookies.</p></section>
    <section><h2>How results are made</h2><p>The ranking is arithmetic on your answers and published bank fees. The chatbot uses the same ranking. It isn't a credit check, a bank's decision or financial advice, and no bank is told about it.</p></section>
    <section><h2>Keeping it safe</h2><p>Passwords are hashed, each person can reach only their own data, and login attempts are limited. The operator's administrators can see stored data when they need to run the service. If someone gets hold of your information without permission, we'll tell you and the Information Regulator, as POPIA requires.</p></section>
    <section><h2>Your rights</h2><p>You can ask to see, correct or delete your information, object to how it's used, or withdraw your consent.</p><ul>
      <li>See it: <b>Download my data</b> on the <a routerLink="/app/profile">Income page</a></li><li>Correct it: change your answers on the same page</li><li>Delete it: <b>Delete my account</b> on the same page</li><li>Anything else: email the Information Officer at {{ o()?.email || blank }}</li></ul></section>
    <section><h2>Complaints</h2><p>Please contact us first so we can fix the problem. You can also complain to the Information Regulator at any time.</p><dl>
      <div><dt>Website</dt><dd><a href="https://inforegulator.org.za">inforegulator.org.za</a></dd></div><div><dt>Email</dt><dd>enquiries&#64;inforegulator.org.za</dd></div><div><dt>Phone</dt><dd>010 023 5200 or 0800 017 160 (toll-free)</dd></div><div><dt>Address</dt><dd>Woodmead North Office Park, 54 Maxwell Drive, Woodmead, Johannesburg, 2191</dd></div></dl></section>
    <section><h2>Changes to this notice</h2><p>The version date at the top changes whenever this notice does.</p></section>
  </main>`,
  styles: `:host{display:block}header{display:flex;justify-content:space-between;align-items:center;min-height:72px;padding:0 max(24px,4.5vw);border-bottom:1px solid #eaeaea}.brand{display:flex;gap:10px;align-items:center;font-weight:600;letter-spacing:-.02em;font-size:18px}main{max-width:820px;margin:auto;padding:56px 24px 80px;line-height:1.6}h1{font-weight:500;font-size:clamp(38px,5vw,60px);line-height:1.02;letter-spacing:-.05em;margin-bottom:12px}section{margin-top:40px;display:grid;grid-template-columns:minmax(0,1fr);gap:12px}h2{font-weight:600;font-size:22px;letter-spacing:-.025em}section ul{list-style:disc;padding-inline-start:20px;display:grid;gap:6px}section a,header a:not(.brand){text-decoration:underline}.draft{margin-top:20px;border:1px solid #171717;border-radius:8px;padding:14px 16px}dl{display:grid;gap:8px}dl div{display:grid;grid-template-columns:180px 1fr;gap:12px}dt{color:#595959}.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;min-width:560px;font-size:15px}th,td{text-align:start;vertical-align:top;padding:12px 16px 12px 0;border-bottom:1px solid #e0e0e0}th{font-weight:600}@media(max-width:560px){dl div{grid-template-columns:1fr;gap:0}}`,
})
export class Privacy {
  store = inject(Store);
  blank = 'Not filled in yet';
  o = computed(() => this.store.settings()?.operator);
  missing = computed(() => { const o = this.o(); return !!o && !Object.values(o).every(Boolean); });
  constructor() { this.store.session(); }
}
