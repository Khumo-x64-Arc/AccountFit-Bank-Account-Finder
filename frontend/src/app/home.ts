import { Component, computed, inject } from '@angular/core';
import { RouterLink } from '@angular/router';
import { Account, Store, netText, rand } from './store';
import { Card, colour, logoBack } from './ui';

@Component({
  selector: 'app-home', imports: [RouterLink, Card],
  template: `
  @if (store.profile(); as p) {
    @if (store.matches().length) {
      <section><div class="head"><h1>Top options on {{ rand(+p['income']!) }} a month</h1><a routerLink="/app/accounts">Show all {{ store.matches().length }}</a></div><div class="row">@for (a of store.matches().slice(0, 10); track a.slug) { <app-card [account]="a"/> }</div></section>
      <section><div class="head"><h2>Best from each bank</h2></div><div class="row">@for (a of perBank(); track a.slug) { <a class="bank" routerLink="/app/accounts" [queryParams]="{ bank: a.bank }">@if (store.settings()?.logos?.[a.bank]; as src) { <i class="logo" [style.background]="logoBack(a.bank)"><img [src]="src" alt=""></i> } @else { <i [style.background]="disc(a.bank)">{{ a.bank === 'Standard Bank' ? 'Std' : a.bank.slice(0, 3) }}</i> }<b>{{ a.bank }}</b><span class="muted">{{ netText(a.result!.net) }}</span></a> }</div></section>
    }
    <section><div class="head"><h2>How your reward level changes the answer</h2></div><ol class="levels">@for (l of store.levels(); track l.level) { <li [class.on]="l.level === +p['level']!"><button type="button" (click)="store.selected.set(l.slug)"><span>Level {{ l.level }}</span><b>{{ l.label }}</b><small class="muted">{{ netText(l.net) }}</small></button></li> }</ol></section>
    @if (store.blocked().length) { <section><div class="head"><h2>Out of reach on your answers</h2><a routerLink="/app/accounts" [queryParams]="{ show: 'blocked' }">Show all {{ store.blocked().length }}</a></div><div class="row">@for (a of store.blocked().slice(0, 10); track a.slug) { <app-card [account]="a"/> }</div></section> }
  } @else {
    <section><div class="head"><h1>Start with your income</h1></div><p class="muted lead">Once you add it, this page shows the accounts you qualify for and what each would cost you a month.{{ store.user() ? '' : ' You don\\'t need to sign up.' }}</p><a class="pill go" routerLink="/app/profile">Add my income</a><a class="pill quiet" routerLink="/app/chat">Ask the chatbot</a></section>
    <section><div class="head"><h2>No income requirement</h2><a routerLink="/app/accounts">Show all {{ store.accounts().length }}</a></div><div class="row">@for (a of open(); track a.slug) { <app-card [account]="a"/> }</div></section>
  }`,
  styles: `:host{display:grid;grid-template-columns:minmax(0,1fr);gap:34px;padding:28px 18px 40px}.head{display:flex;justify-content:space-between;align-items:baseline;gap:20px;padding:0 10px 10px}h1,h2{font-size:25px;font-weight:800;letter-spacing:-.025em;line-height:1.15;text-wrap:balance}.head a{font-size:14px;font-weight:700;color:#b3b3b3;white-space:nowrap;padding:8px 0}.row{display:grid;grid-auto-flow:column;grid-auto-columns:clamp(150px,18vw,206px);overflow-x:auto;scroll-snap-type:x proximity;scrollbar-color:#4d4d4d transparent;scrollbar-width:thin;padding:3px 0 8px}.row>*{scroll-snap-align:start}
  .bank{display:grid;gap:5px;justify-items:center;text-align:center;padding:10px;border-radius:8px}.bank i{width:100%;aspect-ratio:1;border-radius:50%;display:grid;place-items:center;font-style:normal;font-weight:800;font-size:clamp(28px,3.4vw,44px);line-height:1;letter-spacing:-.04em;margin-bottom:6px}.bank .logo{overflow:hidden}.logo img{width:70%;height:70%;object-fit:contain}.bank span{font-size:14px}.lead{padding:0 10px 18px;line-height:1.5;max-width:56ch}.pill{margin-left:10px}
  .levels{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;padding:0 10px}.levels button{width:100%;height:100%;display:grid;gap:5px;align-content:start;background:#242424;border-radius:8px;padding:14px}.levels span,.levels small{font-size:13px}.levels b{font-weight:600;line-height:1.3}.levels .on button{background:var(--green);color:#000}.levels .on .muted{color:#000}@media(hover:hover){.bank:hover,.levels li:not(.on) button:hover{background:#2e2e2e}.head a:hover{text-decoration:underline}}`,
})
export class Home {
  logoBack = logoBack;
  store = inject(Store);
  rand = rand;
  netText = netText;
  perBank = computed(() => [...this.store.matches().reduce((m, a) => (m.has(a.bank) ? m : m.set(a.bank, a)), new Map<string, Account>()).values()]);
  open = computed(() => this.store.accounts().filter((a) => !a.min_annual_income && !a.needs_credit_card && !a.max_annual_income));
  disc = (bank: string) => `linear-gradient(135deg, ${colour(bank)[0]} 50%, ${colour(bank)[1]} 50%)`;
}
