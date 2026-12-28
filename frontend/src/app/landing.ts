import { Component, inject } from '@angular/core';
import { RouterLink } from '@angular/router';
import { FREE_PLAN, PLUS_PLAN, Store } from './store';
import { Mark, logoBack } from './ui';

@Component({
  selector: 'app-landing', imports: [RouterLink, Mark], host: { class: 'light' },
  template: `
  <header><a routerLink="/" class="brand"><app-mark [size]="28"/>Accountfit</a>
    <nav>@if (store.user()) { <a class="btn solid" routerLink="/app">Open app</a> } @else { <a class="btn" routerLink="/login">Log in</a><a class="btn solid" routerLink="/register">Sign up</a> }</nav></header>
  <main>
    <section class="hero">
      <div><h1>Bank accounts that fit your pay</h1><div class="cta"><a class="pill" routerLink="/app/profile">Find my accounts</a>@if (!store.user()) { <a class="pill quiet" routerLink="/register">Sign up free</a> }</div></div>
      <div class="stage" aria-hidden="true"><div class="glow"></div><div class="bankcard"><i></i><span></span><span></span></div></div>
      <ul><li>No sign-up needed</li><li>See every account you qualify for</li><li>Ranked by what each one costs you</li></ul>
    </section>
    <section class="banks" aria-label="Banks covered">@for (b of banks; track b) { @if (store.settings()?.logos?.[b]; as src) { <img [src]="src" [alt]="b" [class.back]="logoBack(b) !== '#fff'" [style.background]="logoBack(b)"> } @else { <span>{{ b }}</span> } }</section>
    <section class="split">
      <div><h2>The cheapest account changes with your habits</h2><p class="muted">Income decides what you can open. Where you shop, how you draw cash and the reward level you reach decide what it's worth.</p></div>
      <div class="sample"><p>Example: R28,000 a month before tax, reward level 3</p>
        <ol>@for (r of rows; track r[0]) { <li><b>{{ r[0] }}</b><span>{{ r[1] }}</span></li> }</ol></div>
    </section>
    <section class="plans" id="plans"><h2>Free to use. Plus if you want more.</h2><p class="muted">You can rank accounts without signing up. A plan adds a library and saves your answers.</p>
      <div><article><h3>Free</h3><p class="price">R0</p><ul>@for (x of free; track x) { <li>{{ x }}</li> }</ul><a class="pill quiet" routerLink="/register">Sign up free</a></article>
        <article class="dark"><h3>Plus</h3><p class="price">R100 <small>a month</small></p><ul>@for (x of plus; track x) { <li>{{ x }}</li> }</ul><a class="pill" [routerLink]="store.user() ? '/app/plan' : '/register'" [queryParams]="store.user() ? {} : { choice: 'plus' }">Get Plus</a><p class="small">Paid through PayFast. Renews monthly until you cancel.</p></article></div></section>
  </main>
  <footer class="muted"><p>Account data comes from Discovery Bank's public comparison tool, dated August 2026. Confirm fees and eligibility with the bank. This is information, not financial advice. Accountfit isn't connected to any bank. Bank names and logos belong to their owners and are shown only to identify each bank.</p><p><a routerLink="/privacy">Privacy notice</a></p></footer>`,
  styles: `
  :host{display:block}header{display:flex;justify-content:space-between;align-items:center;gap:16px;min-height:72px;padding:0 max(24px,4.5vw);border-bottom:1px solid #eaeaea}.brand{display:flex;gap:10px;align-items:center;font-weight:600;letter-spacing:-.02em;font-size:18px}
  nav{display:flex;gap:10px}.btn{display:inline-flex;align-items:center;min-height:40px;padding:0 14px;border:1px solid #e5e5e5;border-radius:6px;font-weight:500;background:#fff}.btn.solid{background:#171717;color:#fff;border-color:#171717}
  .hero{display:grid;grid-template-columns:1.15fr 1fr .8fr;gap:32px;align-items:center;padding:clamp(48px,8vh,96px) max(24px,4.5vw);min-height:min(620px,calc(100dvh - 170px))}h1{font-weight:500;font-size:clamp(44px,5.6vw,82px);line-height:1;letter-spacing:-.055em;text-wrap:balance}.cta{display:flex;flex-wrap:wrap;gap:12px;margin-top:32px}
  .hero ul{display:grid;gap:14px;font-size:18px;justify-self:end}.stage{position:relative;display:grid;place-items:center;min-height:260px}.glow{position:absolute;width:min(300px,74%);aspect-ratio:1.586;border-radius:18px;transform:rotate(-14deg);box-shadow:-22px 30px 60px 4px #0006,10px -12px 26px 4px #fff}
  .bankcard{position:relative;width:min(300px,74%);aspect-ratio:1.586;border-radius:18px;background:#000;transform:rotate(-14deg)}.bankcard i{position:absolute;left:11%;top:32%;width:15%;aspect-ratio:1.3;border-radius:5px;background:#e9e9e9}.bankcard span{position:absolute;left:11%;bottom:15%;height:7%;width:42%;border-radius:9px;background:#fff}.bankcard span:last-child{left:auto;right:11%;width:17%;background:var(--green)}
  .banks{display:flex;flex-wrap:wrap;justify-content:space-between;gap:18px 32px;padding:36px max(24px,4.5vw) 64px;font-size:20px;font-weight:600;letter-spacing:-.03em}
  .banks{align-items:center}.banks img{height:38px;max-width:128px;object-fit:contain}.banks .back{height:44px;max-width:150px;padding:6px 12px;border-radius:6px}.plans{padding:clamp(48px,7vw,96px) max(24px,4.5vw)}.plans>.muted{margin-top:14px;font-size:18px;line-height:1.5;max-width:56ch}.plans>div{display:grid;grid-template-columns:1fr 1fr;gap:20px;margin-top:36px;max-width:980px}.plans article{border:1px solid #e0e0e0;border-radius:12px;background:#fff;padding:28px;display:grid;gap:18px;align-content:start;justify-items:start}.plans article.dark{background:#121212;border-color:#121212;font-family:inherit}.plans h3{font-size:20px;font-weight:600}.price{font-size:44px;font-weight:500;letter-spacing:-.05em;line-height:1}.price small{font-size:17px;letter-spacing:0}.plans li{padding:7px 0;line-height:1.4}.plans .dark .pill{background:#fff;color:#000}.small{font-size:14px;color:#b3b3b3}footer a{text-decoration:underline}footer p+p{margin-top:12px}.split{display:grid;grid-template-columns:1fr 1.1fr;gap:40px 72px;align-items:center;background:#fff;border-block:1px solid #eaeaea;padding:clamp(48px,7vw,96px) max(24px,4.5vw)}h2{font-weight:500;font-size:clamp(30px,3.4vw,48px);line-height:1.06;letter-spacing:-.045em;text-wrap:balance}.split .muted{margin-top:20px;font-size:18px;line-height:1.5;max-width:46ch}
  .sample{background:#121212;color:#fff;border-radius:12px;padding:24px}.sample p{color:#b3b3b3;font-size:14px;margin-bottom:12px}.sample li{display:flex;justify-content:space-between;gap:16px;padding:13px 0;border-top:1px solid #2c2c2c}.sample b{font-weight:500}.sample span{white-space:nowrap}
  footer{padding:36px max(24px,4.5vw) 56px;font-size:14px;line-height:1.55}footer p{max-width:86ch}
  @media(max-width:900px){.hero{grid-template-columns:1fr;gap:40px}.hero ul{justify-self:start}.split,.plans>div{grid-template-columns:1fr}.banks{justify-content:flex-start}}`,
})
export class Landing {
  logoBack = logoBack;
  store = inject(Store);
  banks = ['Absa', 'Capitec', 'Discovery', 'FNB', 'GoTyme', 'Investec', 'Nedbank', 'RMB', 'Standard Bank'];
  free = FREE_PLAN;
  plus = PLUS_PLAN;
  rows = [['GoTyme EveryDay', 'Costs R20'], ['Absa Ultimate with credit card', 'Costs R31'], ['Nedbank MiGoals', 'Costs R35'], ['FNB Easy (pay as you use)', 'Costs R42']];
  constructor() { this.store.session(); }
}
