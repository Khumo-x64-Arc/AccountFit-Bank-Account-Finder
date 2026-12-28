import { Component, ElementRef, computed, effect, inject, input, viewChild } from '@angular/core';
import { Account, Store, netText, rand } from './store';
import { Cover, Icon, SaveButton } from './ui';

const LABELS: Record<string, string> = { groceries: 'Groceries', pharmacy: 'Personal care', baby: 'Baby essentials', fuel: 'Fuel', rides: 'Ride hailing', local_flights: 'Local flights', international_flights: 'International flights', hotels_and_car_hire: 'Hotels and car hire', general_spend: 'Other card spending' };

@Component({
  selector: 'app-detail', imports: [Cover, Icon, SaveButton], host: { role: 'complementary', 'aria-label': 'Account details' },
  template: `
  <div class="bar"><h2 #title tabindex="-1">{{ account().bank }}</h2><button type="button" class="x" aria-label="Close details" (click)="store.selected.set(null)"><app-icon name="close" [size]="18"/></button></div>
  <app-cover [account]="account()"/>
  <div class="name"><h3>{{ account().name }}</h3><app-save [account]="account()"/></div>
  @if (account().result; as r) {
    <section><p class="big" [class.up]="r.net >= .5">{{ netText(r.net) }}</p>
      <dl>@for (i of items(); track i[0]) { <div><dt>{{ i[0] }}</dt><dd>{{ i[1] }}</dd></div> }<div class="total"><dt>Monthly result</dt><dd>{{ r.net < 0 ? '-' : '' }}{{ rand(r.net, true) }}</dd></div></dl>
      @if (r.rewards_left_out) { <p class="muted small">The bank's paid rewards programme would cost you more than it earns, so it's left out.</p> }</section>
  } @else if (account().blockers.length) { <section><b>Why it doesn't fit</b><ul>@for (b of account().blockers; track b) { <li>{{ b }}</li> }</ul></section> }
  @else { <section><p class="muted">Add your income to see what this account would cost you.</p></section> }
  <section><b>All 16 criteria</b><dl class="crit">@for (c of account().criteria; track c[0]) { <div><dt class="muted">{{ c[0] }}</dt><dd>{{ c[1] }}</dd></div> }</dl>
    @if (account().note) { <p class="small">{{ account().note }}</p> }<p class="muted small">Data as at August 2026. Confirm with {{ account().bank }} before you apply.</p></section>`,
  styles: `:host{display:block;padding:14px 16px 24px}.bar,.name{display:flex;justify-content:space-between;align-items:center;gap:12px}h2{font-size:16px;font-weight:700;outline:0}.x{width:44px;height:44px;display:grid;place-items:center;border-radius:50%}app-cover{border-radius:8px;margin:6px 0 16px;max-width:340px}h3{font-size:23px;line-height:1.15;font-weight:800;letter-spacing:-.02em}
  section{background:#1f1f1f;border-radius:8px;padding:16px;margin-top:16px;display:grid;gap:12px}.big{font-size:20px;font-weight:700}.up{color:var(--green)}dl{display:grid;gap:9px;font-size:15px}dl div{display:flex;justify-content:space-between;gap:16px}dd{font-variant-numeric:tabular-nums;white-space:nowrap}.total{border-top:1px solid #3a3a3a;padding-top:10px;font-weight:700}.crit{gap:12px}.crit div{display:block}.crit dd{white-space:normal;line-height:1.4}.crit dt{font-size:13px}ul{display:grid;gap:6px}.small{font-size:13px;line-height:1.45}`,
})
export class Detail {
  store = inject(Store);
  account = input.required<Account>();
  title = viewChild.required<ElementRef<HTMLElement>>('title');
  rand = rand;
  netText = netText;
  items = computed(() => {
    const r = this.account().result!, out: string[][] = [['Monthly fee', '-' + rand(r.monthly_fee, true)], ['Transaction charges', '-' + rand(r.transaction_charges, true)]];
    for (const [k, v] of Object.entries(r.reward_items).sort((a, b) => b[1] - a[1])) out.push([`${LABELS[k]} rewards`, rand(v, true)]);
    if (r.interest >= 0.01) out.push(['Interest', rand(r.interest, true)]);
    return out;
  });
  slug = computed(() => this.account().slug);
  constructor() { effect(() => { this.slug(); this.title().nativeElement.focus({ preventScroll: true }); (this.title().nativeElement.closest('app-detail') as HTMLElement).scrollTop = 0; }); }
}
