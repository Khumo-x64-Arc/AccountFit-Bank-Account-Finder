import { DatePipe } from '@angular/common';
import { Component, DestroyRef, inject, input, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { Billing, FREE_PLAN, PLUS_PLAN, Store, problems, rand } from './store';

@Component({
  selector: 'app-plan', imports: [RouterLink, DatePipe],
  template: `
  <h1>{{ billing()?.plus ? 'You have Plus' : 'Your plan' }}</h1>
  @if (payment() === 'done' && !billing()?.plus) { <p class="box" role="status">{{ waiting() ? 'Waiting for PayFast to confirm your payment. This usually takes a few seconds.' : 'PayFast hasn\\'t confirmed the payment yet. Plus turns on by itself once it does, so check back in a few minutes. Don\\'t pay again.' }}</p> }
  @if (payment() === 'stopped') { <p class="box" role="status">You left before paying, so nothing was charged.</p> }
  @if (error()) { <p class="error" role="alert">{{ error() }}</p> }
  <div class="plans">
    <article [class.on]="!billing()?.plus"><h2>Free</h2><p class="price">R0</p><ul>@for (x of free; track x) { <li>{{ x }}</li> }</ul>@if (!store.user()) { <a class="pill quiet" routerLink="/register">Sign up free</a> } @else if (!billing()?.plus) { <p class="muted">This is your plan.</p> }</article>
    <article [class.on]="billing()?.plus"><h2>Plus</h2><p class="price">R{{ store.settings()?.plan?.price }} <small>a month</small></p><ul>@for (x of plus; track x) { <li>{{ x }}</li> }</ul>
      @if (!store.user()) { <a class="pill go" routerLink="/register" [queryParams]="{ choice: 'plus' }">Sign up for Plus</a> }
      @else if (billing(); as b) {
        @if (b.status === 'active') { <p>{{ b.plus ? 'Paid until' : 'Last paid month ended' }} {{ b.paid_until | date: 'd MMMM y' }}. Renews every month.</p>
          @if (asking()) { <p>Cancel Plus? You keep it until {{ b.paid_until | date: 'd MMMM y' }}, and you won't be charged again.</p><div class="two"><button class="pill" type="button" [disabled]="busy()" (click)="cancel()">Cancel Plus</button><button class="pill quiet" type="button" (click)="asking.set(false)">Keep Plus</button></div> }
          @else { <button class="pill quiet" type="button" (click)="asking.set(true)">Cancel Plus</button> } }
        @else { @if (b.plus) { <p>Cancelled. You keep Plus until {{ b.paid_until | date: 'd MMMM y' }}.</p> }
          @if (!store.settings()?.plan?.payments_on) { <p class="muted">Payments aren't switched on yet.</p> }
          @else if (!b.plus && payment() !== 'done') { <button class="pill go" type="button" [disabled]="busy()" (click)="pay()">Pay with PayFast</button><p class="muted small">R{{ store.settings()?.plan?.price }} today, then every month until you cancel, for up to 10 years. You enter your card on PayFast's page, and we never see it.@if (store.settings()?.plan?.sandbox) { <b> Test mode: no real money moves.</b> }</p> } } }
    </article></div>
  @if (billing()?.payments?.length) { <h2>Payments</h2><table><thead><tr><th>Date</th><th>PayFast reference</th><th class="num">Amount</th></tr></thead><tbody>@for (p of billing()!.payments; track p.reference) { <tr><td>{{ p.date | date: 'd MMM y' }}</td><td>{{ p.reference }}</td><td class="num">{{ rand(p.amount, true) }}</td></tr> }</tbody></table> }
  <p class="muted small"><a routerLink="/privacy">How we handle your information</a>@if (store.settings()?.operator?.email; as e) { . Questions about a payment: {{ e }} }</p>`,
  styles: `:host{display:grid;gap:22px;padding:28px 28px 48px}h1{font-size:clamp(32px,4.2vw,52px);font-weight:800;letter-spacing:-.045em;line-height:1.02}h2{font-size:20px;font-weight:700}.plans{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,290px),1fr));gap:16px;max-width:860px}article{background:#242424;border:2px solid transparent;border-radius:10px;padding:24px;display:grid;gap:16px;align-content:start;justify-items:start}article.on{border-color:var(--green)}.price{font-size:40px;font-weight:800;letter-spacing:-.04em;line-height:1}.price small{font-size:16px;font-weight:500;letter-spacing:0}li{padding:5px 0;line-height:1.4}.small{font-size:14px;line-height:1.5;max-width:64ch}.box{background:#2a2a2a;border-radius:8px;padding:16px 18px;line-height:1.5;max-width:860px}.two{display:flex;flex-wrap:wrap;gap:10px}a:not(.pill){text-decoration:underline}table{border-collapse:collapse;max-width:860px;width:100%}th,td{text-align:start;padding:10px 8px;border-bottom:1px solid #333}th{font-size:13px;font-weight:500;color:#b3b3b3}.num{text-align:end}@media(max-width:560px){:host{padding:22px 16px}}`,
})
export class Plan {
  store = inject(Store);
  payment = input<string>();
  billing = signal<Billing | null>(null);
  waiting = signal(false);
  asking = signal(false);
  busy = signal(false);
  error = signal('');
  free = FREE_PLAN;
  plus = PLUS_PLAN;
  rand = rand;
  private gone = false;

  constructor() { inject(DestroyRef).onDestroy(() => (this.gone = true)); }

  async ngOnInit() {
    if (!this.store.user()) return;
    this.waiting.set(this.payment() === 'done');
    await this.refresh();
    if (this.payment() !== 'done') return;
    // Only PayFast's message to our server turns Plus on, so keep checking for it.
    for (let i = 0; i < 20 && !this.gone && !this.billing()?.plus; i++) { await new Promise((r) => setTimeout(r, 3000)); if (!this.gone) await this.refresh(); }
    this.waiting.set(false);
  }
  private async refresh() {
    try { this.set(await this.store.billing()); this.error.set(''); } catch (e) { this.error.set(problems(e)['']); }
  }
  private set(b: Billing) {
    this.billing.set(b);
    this.store.user.update((u) => u && { ...u, plus: b.plus });
  }
  async pay() {
    this.busy.set(true); this.error.set('');
    try { await this.store.pay(); } catch (e) { this.error.set(problems(e)['']); this.busy.set(false); }
  }
  async cancel() {
    this.busy.set(true); this.error.set('');
    try { this.set(await this.store.cancelPlus()); this.asking.set(false); } catch (e) { this.error.set(problems(e)['']); }
    this.busy.set(false);
  }
}
