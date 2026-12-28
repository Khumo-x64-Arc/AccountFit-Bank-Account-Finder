import { Component, computed, inject, input } from '@angular/core';
import { RouterLink } from '@angular/router';
import { Account, Store, rand } from './store';
import { Cover, SaveButton } from './ui';

@Component({
  selector: 'app-accounts', imports: [RouterLink, Cover, SaveButton],
  template: `
  <h1>{{ bank() || (show() === 'blocked' ? 'Out of reach' : show() === 'saved' ? 'Your library' : store.profile() && !store.search() ? 'Accounts that fit' : 'All accounts') }}</h1>
  <nav aria-label="Filter accounts">
    <a routerLink="." [queryParams]="{ show: null }" queryParamsHandling="merge" [class.on]="!show()">{{ store.profile() ? 'Fits me' : 'All' }}</a>
    @if (store.profile()) { <a routerLink="." [queryParams]="{ show: 'blocked' }" queryParamsHandling="merge" [class.on]="show() === 'blocked'">Out of reach</a> }
    <a routerLink="." [queryParams]="{ show: 'saved' }" queryParamsHandling="merge" [class.on]="show() === 'saved'">Saved</a>
    @if (store.user() && show() === 'saved') { <a routerLink="/app/compare">Compare side by side</a> }
    @if (bank()) { <a routerLink="." [queryParams]="{ bank: null }" queryParamsHandling="merge">All banks</a> }
  </nav>
  @if (rows().length) {
    <table><thead><tr><th class="n">#</th><th>Account</th><th class="num wide">Fee</th><th class="num wide">Charges</th><th class="num wide">Rewards</th><th class="num">Result a month</th><th><span class="hide">Save</span></th></tr></thead>
    <tbody>@for (a of rows(); track a.slug) { <tr [class.sel]="store.selected() === a.slug"><td class="n muted">{{ a.result?.rank ?? '' }}</td>
      <td><button type="button" class="t" (click)="store.selected.set(a.slug)"><app-cover [account]="a" [text]="false"/><span><b>{{ a.name }}</b><small class="muted">{{ a.bank }}{{ a.blockers.length ? '. ' + a.blockers.join('. ') : '' }}</small></span></button></td>
      <td class="num wide muted">{{ rand(a.result?.monthly_fee ?? a.monthly_fee, true) }}</td><td class="num wide muted">{{ a.result ? rand(a.result.transaction_charges, true) : '' }}</td><td class="num wide muted">{{ a.result ? rand(a.result.rewards + a.result.interest, true) : '' }}</td>
      <td class="num net" [class.up]="(a.result?.net ?? 0) >= .5">{{ a.result ? sign(a.result.net) : '' }}</td><td class="s"><app-save [account]="a"/></td></tr> }</tbody></table>
  } @else { <p class="muted none">{{ store.search() ? 'No accounts match "' + store.search() + '" here. Try another word or filter.' : show() === 'saved' ? 'Nothing saved yet. Use the plus button on any account.' : 'No accounts here. Try another filter.' }}</p> }`,
  styles: `:host{display:block;padding:28px 22px 40px}h1{font-size:clamp(34px,4.6vw,60px);font-weight:800;letter-spacing:-.045em;line-height:1}nav{display:flex;flex-wrap:wrap;gap:8px;margin:20px 0 14px}nav a{background:#2a2a2a;border-radius:99px;min-height:40px;padding:0 16px;display:flex;align-items:center;font-size:14px;font-weight:500}nav .on{background:#fff;color:#000}
  table{width:100%;border-collapse:collapse}th{font-size:13px;font-weight:500;color:#b3b3b3;text-align:start;padding:8px;border-bottom:1px solid #333}td{padding:4px 8px}.n{width:36px;text-align:end;font-variant-numeric:tabular-nums}.num{text-align:end;white-space:nowrap;font-variant-numeric:tabular-nums}.net{font-weight:700}.up{color:var(--green)}.s{width:60px}.t{display:flex;gap:12px;align-items:center;width:100%;min-height:56px}.t app-cover{width:44px;border-radius:4px}b{display:block;font-weight:600;line-height:1.3}small{font-size:13px;line-height:1.35}tr.sel{background:#2a2a2a}.none{padding:32px 0}.hide{position:absolute;clip-path:inset(50%)}
  @media(hover:hover){tbody tr:hover{background:#222}}@container(max-width:760px){.wide{display:none}}@media(max-width:1000px){.wide{display:none}}@media(max-width:560px){:host{padding:22px 10px}.n{display:none}td,th{padding-inline:4px}.s{width:48px}}`,
})
export class Accounts {
  store = inject(Store);
  bank = input<string>();
  show = input<string>();
  rand = rand;
  sign = (n: number) => (n < 0 ? '-' : '+') + rand(n, true);
  rows = computed(() => {
    const words = this.store.search().toLowerCase().split(/\s+/).filter(Boolean), s = this.store, all = s.accounts();
    // A search looks through every account unless a filter is chosen.
    const base: Account[] = this.show() === 'saved' ? s.library() : this.show() === 'blocked' ? s.blocked() : s.profile() && !words.length ? s.matches() : all;
    return base.filter((a) => (!this.bank() || a.bank === this.bank()) && words.every((w) => `${a.bank} ${a.name}`.toLowerCase().includes(w)));
  });
}
