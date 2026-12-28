import { DatePipe } from '@angular/common';
import { Component, ElementRef, computed, effect, inject, input, signal, untracked, viewChild } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { Chat, ChatItem, ChatKind, ChatResults, Insights, ProfileData, Store, netText, problems } from './store';
import { Cover, Icon } from './ui';

const TEXT = {
  accounts: {
    title: 'Which account suits you?', lead: "Tell me what you earn before tax and what you spend. I'll work out which accounts you qualify for.", wait: 'Checking the accounts…', hint: 'I earn R28,000 a month before tax…', path: '/app/chat',
    tips: ['I earn R28,000 a month before tax and spend R4,000 at Checkers', 'I want a credit card and lounge visits. What do I need to earn?', 'Which accounts have no income requirement?'],
  },
  insights: {
    title: 'What are people asking?', lead: 'Ask about sign-ups and how people use the account chatbot. Questions are shown without names or amounts.', wait: 'Checking the database…', hint: 'How many people signed up this week?', path: '/app/insights',
    tips: ['How many people have signed up, by month?', 'What do people ask the chatbot most?', 'Show me the latest questions about fees'],
  },
};

/** The account chatbot, and the same screen for staff questions about usage. */
@Component({
  selector: 'app-chat', imports: [FormsModule, RouterLink, DatePipe, Cover, Icon],
  template: `
  @if (!store.user()) { <div class="gate"><h1>{{ t().title }}</h1><p class="muted">The chatbot asks what you earn and spend, then shows the accounts you qualify for. It needs a free account so you can come back to your chats.</p><div class="two"><a class="pill go" routerLink="/register">Sign up free</a><a class="pill quiet" routerLink="/login">Log in</a></div><p><a class="link" routerLink="/app/profile">Use the form instead</a></p></div> }
  @else if (kind() === 'insights' && !store.user()!.staff) { <div class="gate"><h1>Staff only</h1><p class="muted">This page is for the people who run Accountfit.</p></div> }
  @else {
    <aside [class.show]="showList()" aria-label="Previous chats"><button class="pill quiet new" type="button" (click)="open(null)"><app-icon name="plus" [size]="18"/>New chat</button>
      <h2>Previous chats</h2>@if (!list().length) { <p class="muted small">Your chats will appear here.</p> }
      <ul>@for (c of list(); track c.id) { <li [class.on]="c.id === id()">
        @if (deleting() === c.id) { <p class="small">Delete this chat for good?</p><div class="two"><button class="pill mini" type="button" (click)="remove(c.id)">Delete</button><button class="pill quiet mini" type="button" (click)="deleting.set(null)">Keep</button></div> }
        @else { <button type="button" class="item" (click)="open(c.id)" [attr.aria-current]="c.id === id() ? 'true' : null"><span>{{ c.title }}</span><small class="muted">{{ c.updated_at | date: 'd MMM, HH:mm' }}</small></button><button type="button" class="x" [attr.aria-label]="'Delete chat: ' + c.title" (click)="deleting.set(c.id)"><app-icon name="close" [size]="14"/></button> }</li> }</ul></aside>
    <section class="talk">
      <button class="pill quiet mini toggle" type="button" [attr.aria-expanded]="showList()" (click)="showList.set(!showList())">{{ showList() ? 'Back to chat' : 'Previous chats' }}</button>
      <div class="log" #log role="log" aria-label="Conversation" tabindex="0">
        @if (stats(); as s) { <dl><div><dd>{{ s.signups }}</dd><dt>people signed up</dt></div><div><dd>{{ s.signups_7_days }}</dd><dt>in the last 7 days</dt></div><div><dd>{{ s.questions }}</dd><dt>questions asked</dt></div><div><dd>{{ s.stopped }}</dd><dt>stopped by safeguards</dt></div></dl> }
        @if (loading()) { <p class="muted" role="status">Opening chat…</p> }
        @else if (!chat() && !pending()) { <div class="start"><h1>{{ t().title }}</h1><p class="muted">{{ t().lead }}</p><ul>@for (x of t().tips; track x) { <li><button type="button" [disabled]="off()" (click)="send(x)">{{ x }}</button></li> }</ul></div> }
        @for (m of chat()?.messages ?? []; track m.id) {
          <div class="msg" [class.me]="m.role === 'user'" [class.stopped]="m.blocked && m.role === 'user'"><p>{{ m.content }}</p>
            @if (m.results; as r) { @if (r.top.length) {
              <ol>@for (a of r.top; track a.slug) { <li><button type="button" (click)="store.selected.set(a.slug)"><app-cover [account]="a" [text]="false"/><span><b>{{ a.bank }} {{ a.name }}</b><small [class.up]="a.net >= .5">{{ netText(a.net) }}</small></span></button></li> }</ol> }
              <p class="small muted">Top {{ r.top.length }} of {{ r.count }} you qualify for. Worked out from: @for (u of r.used; track u[0]; let last = $last) { {{ u[0] }} {{ u[1] }}{{ last ? '.' : ', ' }}}</p>
              @if (m.id === lastResult() && changed(r)) { <button class="pill quiet mini" type="button" [disabled]="store.busy()" (click)="keep(r)">Save these answers to my profile</button> }
              @if (saved() === m.id) { <p class="small" role="status">Saved. Your ranking now uses these answers.</p> } }
          </div> }
        @if (pending(); as p) { <div class="msg me"><p>{{ p }}</p></div><p class="muted" role="status">{{ t().wait }}</p> }
      </div>
      @if (error()) { <p class="error" role="alert">{{ error() }}</p> }
      @if (off()) { <p class="note">The chat isn't switched on yet.@if (kind() === 'accounts') { <a class="link" routerLink="/app/profile"> Use the form instead</a>. } @else { Add GROQ_API_KEY to the server's settings. }</p> }
      <form (ngSubmit)="send()"><textarea #box name="text" rows="1" maxlength="1000" [placeholder]="t().hint" aria-label="Your message" [(ngModel)]="text" [disabled]="off()" (keydown.enter)="enter($event)"></textarea><button class="pill go" type="submit" [disabled]="off() || !!pending() || !text().trim()">Send</button></form>
      <p class="fine muted">Answers come from AI and can be wrong. By sending a message you agree that Groq, in the United States, processes it. Don't share ID or card numbers. <a class="link" routerLink="/privacy">Privacy notice</a></p>
    </section> }`,
  styles: `
  :host{display:grid;grid-template-columns:230px minmax(0,1fr);height:100%}.gate{grid-column:1/-1;display:grid;gap:18px;align-content:start;justify-items:start;padding:28px}h1{font-size:clamp(30px,3.6vw,46px);font-weight:800;letter-spacing:-.04em;line-height:1.04;text-wrap:balance}.gate p,.start>p{line-height:1.5;max-width:58ch}.two{display:flex;flex-wrap:wrap;gap:10px}.link{text-decoration:underline}.small{font-size:14px;line-height:1.45}.mini{min-height:38px;padding:0 16px;font-size:14px}
  aside{display:flex;flex-direction:column;gap:12px;padding:24px 8px 16px 18px;overflow:auto;scrollbar-color:#5a5a5a transparent;border-right:1px solid #2a2a2a}aside h2{font-size:15px;font-weight:700;margin-top:6px}.new{padding:0 16px;min-height:42px;font-size:15px}aside li{display:flex;flex-wrap:wrap;gap:8px;align-items:center;border-radius:6px;padding:2px}aside li.on{background:#2a2a2a}.item{flex:1;padding:8px;min-height:44px}.item span{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:15px}.item small{font-size:12px}.x{width:36px;height:44px;display:grid;place-items:center;color:#b3b3b3}aside li>p{padding:8px 8px 0}aside li>.two{padding:0 8px 8px}
  .talk{display:grid;grid-template-rows:minmax(0,1fr);grid-auto-rows:auto;gap:10px;min-height:0;padding:0 24px 12px}.toggle{display:none}.log{overflow:auto;display:flex;flex-direction:column;gap:18px;padding:28px 6px 12px 0;scrollbar-color:#5a5a5a transparent}.start{display:grid;gap:14px;margin:auto 0}.start ul{display:grid;gap:8px;margin-top:8px;justify-items:start}.start li button{background:#2a2a2a;border-radius:8px;padding:12px 16px;line-height:1.4;font-size:15px}
  dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:16px;padding-bottom:18px;border-bottom:1px solid #333}dl div{display:flex;flex-direction:column}dd{font-size:34px;font-weight:800;letter-spacing:-.03em;line-height:1.1;font-variant-numeric:tabular-nums}dt{font-size:14px;color:#b3b3b3}
  .msg{display:grid;gap:12px;justify-items:start;max-width:680px}.msg>p:first-child{white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.55}.me{align-self:flex-end;max-width:min(560px,86%)}.me p{background:#333;border-radius:16px;padding:10px 16px}.stopped p{color:#b3b3b3;font-style:italic}ol{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,200px),1fr));gap:8px;width:100%}ol button{display:flex;gap:12px;align-items:center;width:100%;height:100%;background:#242424;border-radius:8px;padding:10px}ol app-cover{width:48px}ol b,ol small{display:block;font-size:14px;line-height:1.35}ol b{font-weight:600}ol small{color:#b3b3b3}ol .up{color:var(--green)}
  form{display:flex;gap:10px;align-items:flex-end}textarea{flex:1;font:inherit;color:inherit;font-size:16px;line-height:1.4;background:#2a2a2a;border:1px solid #6b6b6b;border-radius:22px;padding:10px 18px;resize:none;field-sizing:content;min-height:44px;max-height:140px}textarea::placeholder{color:#b3b3b3}.fine{font-size:12.5px;line-height:1.4}.note{line-height:1.45}@media(hover:hover){.item:hover,.x:hover{color:#fff;background:#1f1f1f;border-radius:6px}.start li button:hover:not(:disabled),ol button:hover{background:#383838}}
  @media(max-width:1000px){:host{grid-template-columns:minmax(0,1fr)}aside{display:none;border:0}aside.show{display:flex;grid-row:1;grid-column:1;padding:70px 16px 16px}.talk{grid-row:1;grid-column:1;grid-template-rows:auto minmax(0,1fr);padding:14px 14px 10px}.toggle{display:inline-flex;justify-self:start;z-index:1}aside.show~.talk>:not(.toggle){display:none}aside.show~.talk{align-content:start;pointer-events:none}aside.show~.talk .toggle{pointer-events:auto}.log{padding-top:10px}}`,
})
export class ChatPage {
  store = inject(Store);
  private router = inject(Router);
  kind = input<ChatKind>('accounts');
  id = input<string>();
  t = computed(() => TEXT[this.kind()]);
  off = computed(() => !this.store.settings()?.chat_on);
  list = signal<ChatItem[]>([]);
  chat = signal<Chat | null>(null);
  stats = signal<Insights | null>(null);
  text = signal('');
  pending = signal('');
  error = signal('');
  loading = signal(false);
  showList = signal(false);
  deleting = signal<string | null>(null);
  saved = signal<number | null>(null);
  lastResult = computed(() => this.chat()?.messages.filter((m) => m.results).at(-1)?.id);
  netText = netText;
  private log = viewChild<ElementRef<HTMLElement>>('log');
  private box = viewChild<ElementRef<HTMLTextAreaElement>>('box');

  constructor() {
    effect(() => { const kind = this.kind(); untracked(() => this.refresh(kind)); });
    effect(() => { const id = this.id(); untracked(() => this.show(id)); });
    effect(() => { // keep the newest message in view
      const log = this.log()?.nativeElement, any = this.chat() || this.pending();
      if (log && any) requestAnimationFrame(() => (log.scrollTop = log.scrollHeight));
    });
  }

  private allowed = () => !!this.store.user() && (this.kind() === 'accounts' || this.store.user()!.staff);

  private async refresh(kind: ChatKind) {
    if (!this.allowed()) return;
    try {
      const [list, stats] = await Promise.all([this.store.chats(kind), kind === 'insights' ? this.store.insights() : null]);
      this.list.set(list); this.stats.set(stats);
    } catch (e) { this.error.set(problems(e)['']); }
  }

  private async show(id?: string) {
    if (id && this.chat()?.id === id) return;
    this.chat.set(null); this.error.set(''); this.saved.set(null);
    if (!id || !this.allowed()) return;
    this.loading.set(true);
    try { const chat = await this.store.chat(id); if (this.id() === id) this.chat.set(chat); }
    catch (e) { if (this.id() === id) this.error.set((e as { status?: number }).status === 404 ? "That chat doesn't exist any more." : problems(e)['']); }
    if (this.id() === id) this.loading.set(false);
  }

  open(id: string | null) {
    this.showList.set(false); this.loading.set(false);
    this.router.navigate([this.t().path], { queryParams: id ? { id } : {} });
    if (!id) this.box()?.nativeElement.focus();
  }

  enter(e: Event) { if (!(e as KeyboardEvent).shiftKey && !(e as KeyboardEvent).isComposing) { e.preventDefault(); this.send(); } }

  async send(text = this.text()) {
    text = text.trim();
    if (!text || this.pending() || this.off()) return;
    const from = this.id();
    this.error.set(''); this.saved.set(null); this.pending.set(text); this.text.set('');
    try {
      const chat = await this.store.sendChat(this.kind(), text, this.chat()?.id);
      if (this.id() === from) { // still looking at the same chat
        this.chat.set(chat);
        if (chat.id !== from) this.router.navigate([this.t().path], { queryParams: { id: chat.id }, replaceUrl: true });
      }
      this.refresh(this.kind());
    } catch (e) { this.error.set(problems(e)['']); this.text.set(text); }
    this.pending.set('');
    setTimeout(() => this.box()?.nativeElement.focus());
  }

  async remove(id: string) {
    try {
      await this.store.deleteChat(id);
      this.list.update((l) => l.filter((c) => c.id !== id));
      if (this.id() === id) this.open(null);
    } catch (e) { this.error.set(problems(e)['']); }
    this.deleting.set(null);
  }

  /** The saved profile changes only when the person asks for it. */
  changed(r: ChatResults) { const p: ProfileData = this.store.profile() ?? {}; return Object.entries(r.from_chat).some(([k, v]) => p[k] !== v); }
  async keep(r: ChatResults) {
    try { await this.store.saveProfile(r.from_chat); this.saved.set(this.lastResult() ?? null); } catch (e) { this.error.set(problems(e)[''] ?? "Couldn't save those answers."); }
  }
}
