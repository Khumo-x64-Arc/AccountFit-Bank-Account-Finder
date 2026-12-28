import { Component, computed, effect, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { Account, Store, netText, problems } from './store';
import { Cover } from './ui';

@Component({
  selector: 'app-compare', imports: [RouterLink, FormsModule, Cover],
  template: `
  <h1>Compare side by side</h1>
  @if (!store.user()?.plus) { <p class="muted">Plus puts up to 4 accounts next to each other on all 16 criteria, and lets you download the result for Excel. You can still open any account to see its details on the Free plan.</p><a class="pill go" routerLink="/app/plan">See Plus</a> }
  @else {
    <div class="picks">@for (i of [0, 1, 2, 3]; track i) { <label><span class="muted">Account {{ i + 1 }}</span><select [ngModel]="picks()[i] ?? ''" (ngModelChange)="pick(i, $event)"><option value="">None</option>@for (a of sorted(); track a.slug) { <option [value]="a.slug" [disabled]="picks().includes(a.slug) && picks()[i] !== a.slug">{{ a.bank }} {{ a.name }}</option> }</select></label> }</div>
    @if (error()) { <p class="error" role="alert">{{ error() }}</p> }
    @if (rows().length > 1) {
      <div class="scroll"><table><thead><tr><td></td>@for (a of rows(); track a.slug) { <th scope="col"><app-cover [account]="a" [text]="false"/>{{ a.bank }} {{ a.name }}</th> }</tr></thead>
      <tbody><tr class="sum"><th scope="row">Result a month</th>@for (a of rows(); track a.slug) { <td [class.up]="(a.result?.net ?? 0) >= .5">{{ a.result ? netText(a.result.net) : a.blockers.join('. ') || 'Add your income' }}</td> }</tr>
      @for (c of rows()[0].criteria; track c[0]; let j = $index) { <tr><th scope="row">{{ c[0] }}</th>@for (a of rows(); track a.slug) { <td>{{ a.criteria[j][1] }}</td> }</tr> }</tbody></table></div>
      <a class="pill quiet" [href]="file()" download>Download for Excel (CSV)</a>
    } @else { <p class="muted">Choose at least two accounts.</p> } }`,
  styles: `:host{display:grid;grid-template-columns:minmax(0,1fr);gap:20px;padding:28px 28px 48px;justify-items:start}h1{font-size:clamp(32px,4.2vw,52px);font-weight:800;letter-spacing:-.045em;line-height:1.02}p{line-height:1.5;max-width:64ch}.picks{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,190px),1fr));gap:12px;width:100%}label{display:grid;gap:6px;font-size:14px}select{height:46px;width:100%;background:#121212;border:1px solid #6b6b6b;border-radius:4px;padding:0 10px;font-size:16px}.scroll{overflow-x:auto;width:100%}table{border-collapse:collapse;width:100%;font-size:15px}th,td{text-align:start;vertical-align:top;padding:12px 14px 12px 0;border-bottom:1px solid #333;line-height:1.4;min-width:150px}thead th{font-weight:700}thead app-cover{width:56px;margin-bottom:8px}tbody th{font-weight:500;color:#b3b3b3;min-width:120px;width:17%}.sum td{font-weight:700}.sum .up{color:var(--green)}@media(max-width:560px){:host{padding:22px 16px}}`,
})
export class Compare {
  store = inject(Store);
  netText = netText;
  picks = signal<string[]>((this.store.saved().length > 1 ? this.store.saved() : this.store.matches().map((a) => a.slug)).slice(0, 3));
  rows = signal<Account[]>([]);
  error = signal('');
  sorted = computed(() => [...this.store.accounts()].sort((a, b) => a.bank.localeCompare(b.bank) || a.min_annual_income - b.min_annual_income));
  file = computed(() => '/api/compare/?as=csv&' + this.picks().map((s) => 'slug=' + encodeURIComponent(s)).join('&'));

  constructor() {
    effect(async () => {
      const picks = this.picks(); this.store.accounts(); // compare again when the results change
      if (!this.store.user()?.plus || picks.length < 2) { this.rows.set([]); return; }
      try { const { accounts } = await this.store.compare(picks); if (picks === this.picks()) { this.rows.set(accounts); this.error.set(''); } }
      catch (e) { this.error.set(problems(e)[''] ?? "Couldn't compare those accounts."); }
    });
  }
  pick(i: number, slug: string) {
    const next = [...this.picks()];
    if (slug) next[Math.min(i, next.length)] = slug; else next.splice(i, 1);
    this.picks.set([...new Set(next.filter(Boolean))]);
  }
}
