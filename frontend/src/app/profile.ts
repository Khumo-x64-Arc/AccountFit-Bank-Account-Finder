import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { ProfileData, START, Store, problems } from './store';

type Field = [key: string, label: string, options?: [string, string][] | 'yes'];
const SHOPS: [string, string][] = [['checkers', 'Checkers'], ['picknpay', 'Pick n Pay'], ['woolworths', 'Woolworths'], ['spar', 'SPAR'], ['foodlovers', "Food Lover's Market"], ['other', 'Other']];
const GROUPS: { title: string; fields: Field[] }[] = [
  { title: 'Must-haves', fields: [['credit_card', "I'd take a credit card", 'yes'], ['overdraft', 'I need an overdraft', 'yes'], ['lounge', 'Must include airport lounge visits', 'yes'], ['switch_shops', "I'd switch shops to earn more", 'yes'], ['balance', 'Average balance (R)']] },
  { title: 'Spending a month', fields: [['groceries', 'Groceries (R)'], ['grocer', 'Main grocery shop', SHOPS], ['healthy_share', 'Healthy items, % of basket'], ['pharmacy', 'Personal care (R)'], ['baby', 'Baby essentials (R)'], ['pharmacy_store', 'Main pharmacy', [['clicks', 'Clicks'], ['dischem', 'Dis-Chem'], ['other', 'Other']]], ['fuel', 'Fuel (R)'], ['fuel_brand', 'Main fuel station', [['engen', 'Engen'], ['bp', 'bp'], ['shell', 'Shell'], ['sasol', 'Sasol'], ['caltex', 'Caltex'], ['other', 'Other']]], ['rides', 'Ride hailing (R)'], ['other_card', 'Other card spending (R)']] },
  { title: 'Transactions a month', fields: [['cash_draws', 'Cash withdrawals'], ['cash_amount', 'Amount each time (R)'], ['cash_at', 'Where you draw cash', [['own', 'Own bank ATM'], ['other', "Another bank's ATM"], ['till', 'Shop till']]], ['debits', 'Debit orders'], ['efts', 'EFTs to other banks'], ['instants', 'Instant payments'], ['instant_amount', 'Amount per instant payment (R)'], ['deposit', 'Cash deposited (R)']] },
  { title: 'Travel a year', fields: [['local_flights', 'Local one-way flights'], ['local_fare', 'Price per local flight (R)'], ['intl_trips', 'International bookings'], ['intl_fare', 'Price per booking (R)'], ['hotels', 'Hotels (R)'], ['car_hire', 'Car hire (R)']] },
];

@Component({
  selector: 'app-profile', imports: [FormsModule, RouterLink],
  template: `
  <h1>Income and spending</h1>
  <form (ngSubmit)="save()">
    <div class="main"><label for="income">Income a month, before tax</label><div class="money"><span aria-hidden="true">R</span><input id="income" name="income" type="number" inputmode="decimal" step="any" [(ngModel)]="d['income']" aria-describedby="why"></div>
      @if (errors()['income']) { <p class="error" role="alert">{{ errors()['income'] }}</p> }<p id="why" class="muted">Banks set their income limits on pay before tax, so don't enter your take-home amount. {{ store.user() ? '' : 'Your answers stay in this browser tab, and we don\\'t store them.' }} <a routerLink="/privacy">Privacy notice</a></p></div>
    <label class="f one"><span>Current account</span><select name="current_account" [(ngModel)]="d['current_account']"><option [ngValue]="null">Not chosen</option>@for (a of sorted; track a.slug) { <option [ngValue]="a.slug">{{ a.bank }} {{ a.name }}</option> }</select></label>
    <div class="groups">@for (g of groups; track g.title) { <fieldset><legend>{{ g.title }}</legend>
      @for (f of g.fields; track f[0]) {
        @if (f[2] === 'yes') { <label class="c"><input type="checkbox" [id]="f[0]" [name]="f[0]" [(ngModel)]="d[f[0]]">{{ f[1] }}</label> }
        @else { <label class="f"><span>{{ f[1] }}</span>@if (f[2]) { <select [id]="f[0]" [name]="f[0]" [(ngModel)]="d[f[0]]">@for (o of $any(f[2]); track o[0]) { <option [ngValue]="o[0]">{{ o[1] }}</option> }</select> } @else { <input type="number" inputmode="decimal" step="any" [id]="f[0]" [name]="f[0]" [(ngModel)]="d[f[0]]"> }</label> @if (errors()[f[0]]) { <p class="error" role="alert">{{ errors()[f[0]] }}</p> } }
      }</fieldset> }</div>
    <div class="save"><button class="pill go" [disabled]="store.busy()">Save and find my accounts</button><p role="status" [class.error]="failed()">{{ message() }}</p></div>
  </form>
  @if (store.user()) { <section class="data"><h2>Your data</h2><p class="muted">We store your name, email, the answers above, your qualifying accounts, your library and any payments. <a routerLink="/privacy">Privacy notice</a></p>
    <button class="pill quiet" type="button" (click)="download()">Download my data</button>
    <form (ngSubmit)="remove()"><label class="f one"><span>To delete your account, enter your password. This also cancels Plus. We keep payment records for tax, without your name or email</span><input type="password" name="pw" [(ngModel)]="password" autocomplete="current-password"></label><button class="pill quiet" [disabled]="!password">Delete my account</button></form>
    @if (dataError()) { <p class="error" role="alert">{{ dataError() }}</p> }</section> }
  @else { <section class="data"><h2>Keep your answers</h2><p class="muted">Sign up free to store them, save accounts to a library and come back later.</p><a class="pill quiet" routerLink="/register">Sign up free</a></section> }`,
  styles: `:host{display:block;padding:28px 28px 48px}h1{font-size:clamp(32px,4.2vw,52px);font-weight:800;letter-spacing:-.045em;line-height:1.02;margin-bottom:26px}h2,legend{font-size:19px;font-weight:700;padding:0}.main{display:grid;gap:10px;margin-bottom:22px}.main label{font-weight:600}.main p{font-size:14px}p a{text-decoration:underline}.money{display:flex;align-items:center;gap:6px;background:#2a2a2a;border-radius:8px;padding:0 18px;width:min(100%,340px);font-size:32px;font-weight:700}.money:focus-within{outline:2px solid var(--green)}.money input{border:0;background:none;outline:0;height:72px;width:100%}
  .groups{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:34px 44px;margin-top:32px}fieldset{border:0;margin:0;padding:0;display:grid;gap:10px;align-content:start}legend{margin-bottom:14px}.f{display:grid;grid-template-columns:minmax(0,1fr) 142px;gap:12px;align-items:center;font-size:15px}.f.one{grid-template-columns:1fr;width:min(100%,340px);gap:8px}.f input,.f select{height:46px;width:100%;border:1px solid #6b6b6b;border-radius:4px;background:#121212;padding:0 10px;font-size:16px}.c{display:flex;gap:12px;align-items:center;min-height:44px;font-size:15px}.c input{width:20px;height:20px;accent-color:var(--green);flex:none}
  .save{position:sticky;bottom:0;display:flex;flex-wrap:wrap;gap:8px 18px;align-items:center;background:#121212;padding:16px 0;margin-top:24px}.data{border-top:1px solid #333;padding-top:26px;margin-top:20px;display:grid;gap:16px;justify-items:start}.data form{display:grid;gap:12px;width:100%;justify-items:start;margin-top:8px}@media(max-width:560px){:host{padding:22px 16px}.f{grid-template-columns:minmax(0,1fr) 128px}}`,
})
export class Profile {
  store = inject(Store);
  private router = inject(Router);
  groups = GROUPS;
  d: ProfileData = { ...START, ...this.store.profile() };
  sorted = [...this.store.accounts()].sort((a, b) => a.bank.localeCompare(b.bank) || a.min_annual_income - b.min_annual_income);
  errors = signal<Record<string, string>>({});
  message = signal('');
  failed = signal(false);
  dataError = signal('');
  password = '';

  async save() {
    this.message.set(''); this.failed.set(false); this.errors.set({});
    if (!this.d['income']) { this.fail({ income: 'Enter your income before tax.' }); return; }
    // The reward level is set from the bar at the bottom, so it isn't sent from here. An emptied number means its starting value.
    const { level, updated_at, ...rest } = this.d;
    const changes = Object.fromEntries(Object.entries(rest).map(([k, v]) => [k, v === null && k !== 'current_account' ? START[k] : v]));
    try { await this.store.saveProfile(changes); this.router.navigateByUrl('/app'); }
    catch (e) { this.fail(problems(e)); }
  }
  private fail(errors: Record<string, string>) {
    this.errors.set(errors); this.failed.set(true); this.message.set(errors[''] || 'Not saved. Fix the marked answers.');
  }
  async download() {
    this.dataError.set('');
    try {
      const url = URL.createObjectURL(new Blob([JSON.stringify(await this.store.everything(), null, 2)], { type: 'application/json' }));
      Object.assign(document.createElement('a'), { href: url, download: 'accountfit-data.json' }).click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (e) { this.dataError.set(problems(e)['']); }
  }
  async remove() {
    this.dataError.set('');
    try { await this.store.deleteMe(this.password); this.router.navigateByUrl('/'); }
    catch (e) { this.dataError.set(problems(e)['']); }
  }
}
