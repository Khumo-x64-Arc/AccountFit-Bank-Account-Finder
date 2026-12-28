import { Component, ElementRef, computed, inject, signal, viewChild } from '@angular/core';
import { NavigationEnd, Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { Detail } from './detail';
import { Store, netText, problems, rand } from './store';
import { Cover, Icon, Mark } from './ui';

@Component({
  selector: 'app-shell', imports: [RouterOutlet, RouterLink, RouterLinkActive, Icon, Mark, Cover, Detail], host: { class: 'dark', '(document:keydown.escape)': 'store.selected.set(null)' },
  template: `
  <header>
    <a routerLink="/app" class="logo" aria-label="Accountfit home"><app-mark [size]="34" [dark]="true"/></a>
    <a routerLink="/app" class="round" aria-label="Home"><app-icon name="home" [size]="26"/></a>
    <a routerLink="/app/chat" class="ask" routerLinkActive="on"><app-icon name="chat" [size]="22"/>Ask the chatbot</a>
    <label class="find"><app-icon name="search"/><input type="search" placeholder="Which account are you after?" aria-label="Search accounts" [value]="store.search()" (input)="find($event)"></label>
    <div class="me">@if (store.user(); as u) { @if (u.staff) { <a routerLink="/app/insights" class="tag">Insights</a> }<a routerLink="/app/plan" class="tag" [class.plus]="u.plus">{{ u.plus ? 'Plus' : 'Free plan' }}</a><a routerLink="/app/profile" class="who"><app-icon name="person" [size]="20"/><span>{{ u.first_name }}</span></a><button class="pill" type="button" (click)="leave()">Log out</button> }
      @else { <a routerLink="/login" class="who">Log in</a><a class="pill" routerLink="/register">Sign up</a> }</div>
  </header>
  <aside class="panel lib" aria-label="Your library"><h2>Your library</h2>
    @if (store.loaded() && !store.profile()) { <div class="nudge"><b>Add your income</b><p>It decides which accounts you can open.</p><a class="pill" routerLink="/app/profile">Add income</a></div> }
    @if (store.loaded() && !store.user()) { <div class="nudge"><b>You're not signed up, and that's fine</b><p>Sign up free to save accounts and keep your answers.</p><a class="pill" routerLink="/register">Sign up free</a></div> }
    @else if (store.loaded() && !store.library().length) { <div class="nudge"><b>Save accounts to compare later</b><p>Use the plus button on any account.</p><a class="pill" routerLink="/app/accounts">Browse accounts</a></div> }
    <ul>@for (a of store.library(); track a.slug) { <li><button type="button" (click)="store.selected.set(a.slug)"><app-cover [account]="a" [text]="false"/><span><b>{{ a.bank }} {{ a.name }}</b><small class="muted">{{ a.result ? netText(a.result.net) : a.blockers[0] ?? 'Add your income to see the cost' }}</small></span></button></li> }</ul>
    @if (store.library().length > 1) { <a class="pill quiet cmp" routerLink="/app/compare">Compare side by side</a> }
    @if (store.profile(); as p) { <a class="income" routerLink="/app/profile"><small class="muted">Income before tax</small><b>{{ rand(+p['income']!) }} a month</b></a> }
    <p class="legal muted"><a routerLink="/privacy">Privacy notice</a></p>
  </aside>
  <main class="panel" #main>
    @if (store.error()) { <div class="oops"><p class="error" role="alert">{{ store.error() }}</p><button class="pill quiet" type="button" (click)="store.load()">Try again</button></div> }
    @if (store.notice(); as n) { <div class="oops" role="status"><p>{{ n.text }}</p>@if (n.link) { <a class="pill" [routerLink]="n.link" (click)="store.notice.set(null)">{{ n.label }}</a> }<button class="pill quiet" type="button" (click)="store.notice.set(null)">Not now</button></div> }
    @if (store.loaded()) { <router-outlet/> } @else if (!store.error()) { <p class="muted wait" role="status">Loading your accounts…</p> }
  </main>
  @if (store.open(); as a) { <app-detail class="panel side" [account]="a"/> }
  @if (store.top(); as t) {
    <section class="player" aria-label="Your best match">
      <button type="button" class="now" (click)="store.selected.set(t.slug)"><app-cover [account]="t" [text]="false"/><span><b>{{ t.bank }} {{ t.name }}</b><small class="muted">Your best match</small></span></button>
      <div class="scrub"><label for="level">Reward level <b>{{ level() }}</b> of 5: {{ hint() }}</label><input id="level" type="range" min="1" max="5" step="1" [value]="level()" [style.--p]="(level() - 1) * 25 + '%'" (input)="drag.set(+$any($event.target).value)" (change)="setLevel(+$any($event.target).value)"></div>
      <p class="net" [class.up]="t.result!.net >= .5" aria-live="polite">{{ netText(t.result!.net) }}</p>
    </section>
  } @else if (store.loaded()) {
    <section class="player offer"><p><b>{{ store.profile() ? 'No account matches those must-haves' : 'See the accounts you qualify for' }}</b><span>{{ store.profile() ? 'Relax one of them to get results.' : 'Add your income before tax. You don\\'t need to sign up.' }}</span></p><a class="pill" routerLink="/app/profile">{{ store.profile() ? 'Change my answers' : 'Add my income' }}</a></section>
  }
  <nav class="tabs" aria-label="Sections"><a routerLink="/app" routerLinkActive="on" [routerLinkActiveOptions]="{ exact: true }"><app-icon name="home"/>Home</a><a routerLink="/app/accounts" routerLinkActive="on"><app-icon name="library"/>Accounts</a><a routerLink="/app/chat" routerLinkActive="on"><app-icon name="chat"/>Chat</a><a routerLink="/app/profile" routerLinkActive="on"><app-icon name="person"/>Income</a></nav>`,
  styles: `
  :host{display:grid;height:100dvh;padding:8px;gap:8px;grid-template:auto minmax(0,1fr) auto/300px minmax(0,1fr) auto;grid-template-areas:'h h h' 'l m d' 'p p p'}
  header{grid-area:h;display:grid;grid-template-columns:auto auto auto minmax(0,480px) 1fr;gap:10px;align-items:center;padding:2px 8px}.logo{display:grid;margin-right:12px}.round{width:48px;height:48px;border-radius:50%;background:#1f1f1f;display:grid;place-items:center}.ask{display:flex;align-items:center;gap:10px;height:48px;padding:0 18px;border-radius:99px;background:#1f1f1f;font-weight:600;white-space:nowrap}.ask.on{background:#fff;color:#000}.find{display:flex;align-items:center;gap:10px;height:48px;border-radius:99px;background:#1f1f1f;padding:0 18px;color:#b3b3b3}.find:focus-within{outline:2px solid #fff}.find input{flex:1;background:none;border:0;outline:0;font-size:16px;color:#fff;height:100%}.find input::placeholder{color:#b3b3b3}
  .me{justify-self:end;display:flex;gap:14px;align-items:center}.who{display:flex;gap:8px;align-items:center;min-height:44px;font-weight:600;max-width:200px}.who span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
  .tag{border:1px solid #7c7c7c;border-radius:99px;padding:0 14px;min-height:36px;display:flex;align-items:center;font-size:14px;font-weight:600;white-space:nowrap}.tag.plus{background:var(--green);border-color:var(--green);color:#000}.cmp{margin:0 10px;min-height:40px;font-size:14px}.legal{padding:0 10px;font-size:13px}.legal a{text-decoration:underline}.panel{background:#121212;border-radius:8px;overflow:auto;scrollbar-color:#5a5a5a transparent}.lib{grid-area:l;padding:18px 10px;display:flex;flex-direction:column;gap:14px}.lib h2{font-size:17px;font-weight:700;padding:0 10px}.lib ul{flex:1}.lib li button{display:flex;gap:12px;align-items:center;width:100%;padding:8px 10px;border-radius:6px}.lib li app-cover{width:48px}.lib li b,.now b{display:block;font-weight:600;font-size:15px;line-height:1.3}small{font-size:13px;line-height:1.35;display:block}
  .nudge{background:#1f1f1f;border-radius:8px;padding:18px;display:grid;gap:10px;justify-items:start}.nudge p{font-size:14px;line-height:1.4}.nudge .pill{min-height:38px;font-size:14px;padding:0 16px;margin-top:4px}.income{padding:12px 10px 0;border-top:1px solid #2a2a2a}.income b{font-size:17px}
  main{grid-area:m;background:linear-gradient(#222,#121212 300px)!important}.side{grid-area:d;width:350px}.wait{padding:32px}.oops{display:flex;flex-wrap:wrap;gap:12px 20px;align-items:center;padding:20px 28px 0}
  .player{grid-area:p;display:grid;grid-template-columns:1fr minmax(0,480px) 1fr;gap:20px;align-items:center;padding:6px 10px;min-height:70px}.now{display:flex;gap:12px;align-items:center;justify-self:start}.now app-cover{width:54px}.scrub{display:grid;gap:4px;text-align:center;font-size:13px;color:#b3b3b3}.scrub b{color:#fff}.net{justify-self:end;font-weight:700}.net.up{color:var(--green)}
  input[type=range]{appearance:none;width:100%;height:24px;margin:0;background:none;cursor:pointer}input[type=range]::-webkit-slider-runnable-track{height:5px;border-radius:9px;background:linear-gradient(90deg,var(--green) var(--p),#4d4d4d var(--p))}input[type=range]::-webkit-slider-thumb{appearance:none;width:16px;height:16px;margin-top:-5.5px;border-radius:50%;background:#fff}input[type=range]::-moz-range-track{height:5px;border-radius:9px;background:#4d4d4d}input[type=range]::-moz-range-progress{height:5px;border-radius:9px;background:var(--green)}input[type=range]::-moz-range-thumb{width:16px;height:16px;border:0;border-radius:50%;background:#fff}
  .offer{grid-template-columns:1fr auto;border-radius:8px;padding:10px 20px;background:linear-gradient(90deg,#8d1f8f,#2f62c9)}.offer p{display:grid;gap:2px;font-size:15px}.tabs{display:none}@media(hover:hover){.lib li button:hover{background:#1f1f1f}}
  @media(max-width:1180px){:host{grid-template-columns:240px minmax(0,1fr)}.side{position:fixed;inset:72px 8px 94px auto;z-index:5;box-shadow:0 0 60px #000}}
  @media(max-width:820px){:host{grid-template:auto minmax(0,1fr) auto auto/minmax(0,1fr);grid-template-areas:'h' 'm' 'p' 't';gap:6px;padding:6px}.lib,.round,.ask,.who{display:none}.tag{padding:0 10px;font-size:13px}header{grid-template-columns:auto 1fr auto;padding:0}.logo{margin:0}.me .pill{padding:0 14px;font-size:14px}.player{grid-template-columns:1fr auto;gap:4px 12px;padding:4px}.scrub{grid-column:1/-1}.now app-cover{width:44px}.net{font-size:14px;text-align:end;max-width:110px;grid-area:1/2}.offer{padding:12px 16px}.side{inset:0;width:auto;border-radius:0;z-index:9}.tabs{grid-area:t;display:grid;grid-template-columns:repeat(4,1fr)}.tabs a{display:grid;justify-items:center;gap:2px;font-size:12px;padding:6px;color:#b3b3b3}.tabs .on{color:#fff}}`,
})
export class Shell {
  store = inject(Store);
  private router = inject(Router);
  rand = rand;
  netText = netText;
  drag = signal<number | null>(null);
  level = computed(() => this.drag() ?? Number(this.store.profile()?.['level'] ?? 3));
  hint = computed(() => ['just joined', 'little effort', 'some goals met', 'most goals met', 'top tier'][this.level() - 1]);

  private main = viewChild.required<ElementRef<HTMLElement>>('main');

  constructor() {
    this.store.load();
    // The page scrolls inside <main>, so start each new page at its top.
    this.router.events.pipe(takeUntilDestroyed()).subscribe((e) => { if (e instanceof NavigationEnd) this.main().nativeElement.scrollTop = 0; });
  }

  find(e: Event) {
    this.store.search.set((e.target as HTMLInputElement).value);
    if (!this.router.url.startsWith('/app/accounts')) this.router.navigateByUrl('/app/accounts');
  }
  async setLevel(level: number) {
    try { await this.store.saveProfile({ level }); } catch (e) { this.store.error.set(problems(e)[''] ?? "Couldn't save the reward level."); }
    this.drag.set(null);
  }
  async leave() {
    try { await this.store.signOut(); this.router.navigateByUrl('/'); } catch (e) { this.store.error.set(problems(e)['']); }
  }
}
