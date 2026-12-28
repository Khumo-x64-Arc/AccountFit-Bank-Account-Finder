import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Injectable, computed, inject, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';

export interface User { first_name: string; email: string; plus: boolean; staff: boolean }
export interface Settings {
  logos: Record<string, string>; privacy_version: string; chat_on: boolean;
  operator: { name: string; address: string; email: string; information_officer: string; hosting: string };
  plan: { price: number; library_limit: number; payments_on: boolean; sandbox: boolean };
}
export interface Billing { plus: boolean; status: string | null; paid_until: string | null; payments: { amount: number; date: string; reference: string }[] }
export type ChatKind = 'accounts' | 'insights';
export interface ChatItem { id: string; title: string; updated_at: string }
export interface ChatResults { count: number; used: [string, string][]; from_chat: ProfileData; top: { slug: string; bank: string; name: string; net: number }[] }
export interface Chat extends ChatItem { messages: { id: number; role: 'user' | 'assistant'; content: string; blocked: boolean; results: ChatResults | null }[] }
export interface Insights { signups: number; signups_7_days: number; questions: number; stopped: number }
export interface Notice { text: string; link?: string; label?: string }
export interface Result {
  slug: string; rank: number; net: number; monthly_fee: number; transaction_charges: number; rewards: number; interest: number;
  reward_items: Record<string, number>; rewards_left_out: boolean; calculated_at: string;
}
export interface Account {
  slug: string; bank: string; name: string; min_annual_income: number; max_annual_income: number | null; monthly_fee: number;
  needs_credit_card: boolean; includes_lounge: boolean; criteria: [string, string][]; note: string; result: Result | null; blockers: string[];
}
export interface LevelPick { level: number; slug: string; label: string; net: number }
export type ProfileData = Record<string, string | number | boolean | null>;
interface Options { as_of: string; accounts: Account[]; saved: string[]; best_by_level: LevelPick[] }

export const FREE_PLAN = ['See every account you qualify for', 'Ranked by what each costs or pays you a month', 'Ask the account chatbot', 'Save up to 5 accounts'];
export const PLUS_PLAN = ['Everything in Free', 'Save as many accounts as you like', 'Compare up to 4 accounts side by side', 'Download comparisons for Excel'];
export const START: ProfileData = { income: null, current_account: null, credit_card: false, overdraft: false, lounge: false, switch_shops: false, balance: 0, groceries: 0, grocer: 'other', healthy_share: 30, pharmacy: 0, pharmacy_store: 'other', baby: 0, fuel: 0, fuel_brand: 'other', rides: 0, other_card: 0, local_flights: 0, local_fare: 1500, intl_trips: 0, intl_fare: 15000, hotels: 0, car_hire: 0, cash_draws: 2, cash_amount: 500, cash_at: 'own', debits: 4, efts: 4, instants: 0, instant_amount: 500, deposit: 0, level: 3 };
/** A guest's answers stay in this browser tab. */
const TAB = 'accountfit-guest';
const readTab = (): ProfileData | null => { try { return JSON.parse(sessionStorage.getItem(TAB) ?? 'null'); } catch { return null; } };
const writeTab = (p: ProfileData | null) => { try { if (p) sessionStorage.setItem(TAB, JSON.stringify(p)); else sessionStorage.removeItem(TAB); } catch { /* storage is blocked */ } };

export const rand = (n: number, cents = false) =>
  'R' + Math.abs(n).toLocaleString('en-US', cents ? { minimumFractionDigits: 2, maximumFractionDigits: 2 } : { maximumFractionDigits: 0 });
export const netText = (n: number) => (Math.round(n) > 0 ? `Pays you ${rand(n)} a month` : Math.round(n) < 0 ? `Costs ${rand(n)} a month` : 'Breaks even');

/** Turns a failed request into messages by field. '' holds anything general. */
export function problems(e: unknown): Record<string, string> {
  const err = e as HttpErrorResponse;
  if (err?.status === 429) return { '': 'Too many tries. Wait a minute, then try again.' };
  if (err?.status === 400 && err.error && typeof err.error === 'object')
    return Object.fromEntries(Object.entries(err.error).map(([k, v]) => [k === 'detail' || k === 'non_field_errors' ? '' : k, Array.isArray(v) ? v.join(' ') : String(v)]));
  if ([402, 502, 503].includes(err?.status) && err.error?.detail) return { '': err.error.detail };
  if (err?.status === 403) return { '': 'Your session has ended. Log in again.' };
  return { '': "Couldn't reach the server. Check that it's running, then try again." };
}

/** All server data for the signed-in user. */
@Injectable({ providedIn: 'root' })
export class Store {
  private http = inject(HttpClient);
  private checked = false;

  user = signal<User | null>(null);
  settings = signal<Settings | null>(null);
  notice = signal<Notice | null>(null);
  hasGuestAnswers = () => !!readTab();
  profile = signal<ProfileData | null>(null);
  accounts = signal<Account[]>([]);
  saved = signal<string[]>([]);
  levels = signal<LevelPick[]>([]);
  asOf = signal('');
  loaded = signal(false);
  busy = signal(false);
  error = signal('');
  search = signal('');
  selected = signal<string | null>(null);

  matches = computed(() => this.accounts().filter((a) => a.result));
  blocked = computed(() => this.accounts().filter((a) => a.blockers.length));
  top = computed(() => this.matches()[0] ?? null);
  open = computed(() => this.accounts().find((a) => a.slug === this.selected()) ?? null);
  library = computed(() => this.saved().map((s) => this.accounts().find((a) => a.slug === s)).filter((a): a is Account => !!a));

  async session(): Promise<User | null> {
    if (!this.checked) {
      try {
        const { user, ...settings } = await firstValueFrom(this.http.get<{ user: User | null } & Settings>('/api/session/'));
        this.user.set(user); this.settings.set(settings);
        this.checked = true;
      } catch { this.user.set(null); }
    }
    return this.user();
  }

  async signIn(mode: 'login' | 'register', form: object) {
    this.clear();
    if (!this.checked) await this.session(); // makes sure the CSRF cookie exists
    this.user.set((await firstValueFrom(this.http.post<{ user: User }>(`/api/${mode}/`, form))).user);
  }

  async signOut() {
    await firstValueFrom(this.http.post('/api/logout/', {}));
    this.clear();
  }

  async load() {
    this.error.set('');
    try {
      if (!(await this.session())) { // a guest
        const answers = readTab();
        this.apply(await firstValueFrom(answers ? this.http.post<Options>('/api/options/', answers) : this.http.get<Options>('/api/options/')));
        this.profile.set(answers);
        return;
      }
      const [p, o] = await Promise.all([
        firstValueFrom(this.http.get<{ profile: ProfileData | null }>('/api/profile/')),
        firstValueFrom(this.http.get<Options>('/api/options/')),
      ]);
      this.profile.set(p.profile);
      this.apply(o);
      const answers = readTab(); // answers given before signing up move into the account
      if (answers && !p.profile) await this.saveProfile(answers);
      writeTab(null);
    } catch (e) { this.error.set(problems(e)['']); }
  }

  /** Saves changes. The server then rebuilds and stores the qualifying options. */
  async saveProfile(changes: ProfileData) {
    this.busy.set(true);
    try {
      if (!this.user()) {
        const answers = { ...START, ...this.profile(), ...changes };
        this.apply(await firstValueFrom(this.http.post<Options>('/api/options/', answers)));
        this.profile.set(answers); writeTab(answers);
        return;
      }
      this.profile.set((await firstValueFrom(this.http.patch<{ profile: ProfileData }>('/api/profile/', changes))).profile);
      this.apply(await firstValueFrom(this.http.get<Options>('/api/options/')));
    } finally { this.busy.set(false); }
  }

  async toggleSaved(slug: string) {
    this.notice.set(null);
    if (!this.user()) { this.notice.set({ text: 'Sign up free to save accounts to a library.', link: '/register', label: 'Sign up' }); return; }
    const before = this.saved(), had = before.includes(slug), url = `/api/saved/${slug}/`;
    this.saved.set(had ? before.filter((s) => s !== slug) : [slug, ...before]);
    try { await firstValueFrom(had ? this.http.delete(url) : this.http.put(url, {})); }
    catch (e) {
      this.saved.set(before);
      if ((e as HttpErrorResponse).status === 402) this.notice.set({ text: problems(e)[''], link: '/app/plan', label: 'See Plus' });
      else this.error.set(problems(e)['']);
    }
  }

  chats = async (kind: ChatKind) => (await firstValueFrom(this.http.get<{ chats: ChatItem[] }>('/api/chats/', { params: { kind } }))).chats;
  chat = (id: string) => firstValueFrom(this.http.get<Chat>(`/api/chats/${encodeURIComponent(id)}/`));
  sendChat = (kind: ChatKind, text: string, id?: string) => firstValueFrom(this.http.post<Chat>(id ? `/api/chats/${id}/` : '/api/chats/', { text, kind }));
  deleteChat = (id: string) => firstValueFrom(this.http.delete(`/api/chats/${id}/`));
  insights = () => firstValueFrom(this.http.get<Insights>('/api/insights/'));

  billing = () => firstValueFrom(this.http.get<Billing>('/api/billing/'));
  cancelPlus = () => firstValueFrom(this.http.delete<Billing>('/api/billing/'));
  compare = (slugs: string[]) => firstValueFrom(this.http.get<{ accounts: Account[] }>('/api/compare/', { params: { slug: slugs } }));

  /** Sends the browser to PayFast. Card details are entered there, never here. */
  async pay() {
    const { url, fields } = await firstValueFrom(this.http.post<{ url: string; fields: [string, string][] }>('/api/billing/', {}));
    const form = Object.assign(document.createElement('form'), { method: 'POST', action: url });
    for (const [name, value] of fields) form.append(Object.assign(document.createElement('input'), { type: 'hidden', name, value }));
    document.body.append(form);
    form.submit();
  }

  everything = () => firstValueFrom(this.http.get('/api/me/'));

  async deleteMe(password: string) {
    await firstValueFrom(this.http.delete('/api/me/', { body: { password } }));
    this.clear();
  }

  private apply(o: Options) {
    this.accounts.set(o.accounts); this.saved.set(o.saved); this.levels.set(o.best_by_level); this.asOf.set(o.as_of);
    this.loaded.set(true);
  }
  private clear() {
    this.user.set(null); this.profile.set(null); this.accounts.set([]); this.saved.set([]); this.levels.set([]);
    this.loaded.set(false); this.selected.set(null); this.search.set(''); this.error.set(''); this.notice.set(null);
  }
}
