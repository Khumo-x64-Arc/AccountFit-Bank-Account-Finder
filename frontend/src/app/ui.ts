import { Component, computed, inject, input } from '@angular/core';
import { Account, Store, netText, rand } from './store';

const ICONS: Record<string, string> = {
  home: 'M12 3 3 10.2V21h6.5v-6h5v6H21V10.2z',
  search: 'M10.5 3a7.5 7.5 0 0 1 5.9 12.1l4.8 4.8-1.4 1.4-4.8-4.8A7.5 7.5 0 1 1 10.5 3m0 2a5.5 5.5 0 1 0 0 11 5.5 5.5 0 0 0 0-11',
  chat: 'M3 4h18v13H9.4L5 21v-4H3zm2 2v9h2v1.9L8.9 15H19V6z',
  plus: 'M11 4h2v7h7v2h-7v7h-2v-7H4v-2h7z',
  check: 'm9.6 18.2-6-6 1.5-1.5 4.5 4.5 9.3-9.3 1.5 1.5z',
  close: 'm5.4 4 6.6 6.6L18.6 4 20 5.4 13.4 12l6.6 6.6-1.4 1.4-6.6-6.6L5.4 20 4 18.6l6.6-6.6L4 5.4z',
  library: 'M3 4h2.2v16H3zm5 0h2.2v16H8zm5.2.6 2-.7 5.3 15.2-2 .7z',
  person: 'M12 3a4.5 4.5 0 1 1 0 9 4.5 4.5 0 0 1 0-9M3.5 21a8.5 8.5 0 0 1 17 0z',
};

@Component({ selector: 'app-icon', template: '<svg viewBox="0 0 24 24" [attr.width]="size()" [attr.height]="size()" aria-hidden="true"><path [attr.d]="path()" fill="currentColor"/></svg>', styles: ':host{display:inline-flex}' })
export class Icon {
  name = input.required<string>();
  size = input(22);
  path = computed(() => ICONS[this.name()]);
}

@Component({ selector: 'app-mark', template: '<svg viewBox="0 0 32 32" [attr.width]="size()" [attr.height]="size()" aria-hidden="true"><rect width="32" height="32" rx="9" [attr.fill]="dark() ? \'#fff\' : \'#171717\'"/><rect x="7" y="9" width="18" height="5" rx="2.5" [attr.fill]="dark() ? \'#000\' : \'#fff\'"/><rect x="7" y="18" width="11" height="5" rx="2.5" fill="#1ed760"/></svg>', styles: ':host{display:inline-flex}' })
export class Mark { size = input(32); dark = input(false); }

/** Stand-in colours for the cover art. */
const COLOURS: Record<string, [string, string]> = {
  Absa: ['#a3142f', '#e8506a'], Capitec: ['#14498c', '#4f94de'], Discovery: ['#5b2a86', '#b07be0'], FNB: ['#00665f', '#35b8ab'], GoTyme: ['#006980', '#3cc4e0'],
  Investec: ['#33404f', '#8396ab'], Nedbank: ['#24592b', '#7cc36a'], RMB: ['#6b4c12', '#d6a748'], 'Standard Bank': ['#1b38a8', '#6d8cf5'],
};
/** These logos have white lettering, so they need a dark backing. */
const LOGO_BACK: Record<string, string> = { GoTyme: '#262626', 'Standard Bank': '#002445' };
export const logoBack = (bank: string) => LOGO_BACK[bank] ?? '#fff';
export const colour = (bank: string) => COLOURS[bank] ?? ['#444', '#999'];

/** Cover art: the bank's logo over its account name, or a generated pattern if the logo file is missing. */
@Component({
  selector: 'app-cover',
  template: `@if (logo(); as src) { <svg viewBox="0 0 200 200" aria-hidden="true">
    <rect width="200" height="200" [attr.fill]="back()"/>
    @if (text()) {
      <image [attr.href]="src" x="18" y="16" width="164" height="74" preserveAspectRatio="xMidYMid meet"/>
      <rect y="106" width="200" height="94" [attr.fill]="c()[0]"/>
      @for (w of words(); track $index) { <text x="16" [attr.y]="143 + $index * 31" font-size="28" font-weight="800" letter-spacing="-.6" fill="#fff">{{ w }}</text> }
    } @else { <image [attr.href]="src" x="16" y="16" width="168" height="168" preserveAspectRatio="xMidYMid meet"/> }
  </svg> } @else { <svg viewBox="0 0 200 200" aria-hidden="true">
    <rect width="200" height="200" [attr.fill]="c()[0]"/>
    <g [attr.fill]="c()[1]" [attr.stroke]="c()[1]">
      @switch (shape()) {
        @case (0) { @for (r of [96, 70, 44, 18]; track r) { <circle cx="200" cy="200" [attr.r]="r" fill="none" stroke-width="14"/> } }
        @case (1) { @for (x of [0, 1, 2, 3, 4]; track x) { <rect [attr.x]="16 + x * 36" [attr.y]="170 - x * 20" width="22" [attr.height]="40 + x * 20" stroke="none"/> } }
        @case (2) { <circle cx="150" cy="146" r="38" stroke="none"/> <rect x="0" y="146" width="200" height="54" [attr.fill]="c()[0]" stroke="none"/> <rect x="0" y="158" width="200" height="8" stroke="none"/> <rect x="0" y="178" width="200" height="8" stroke="none"/> }
        @default { <path d="M0 200 200 90v44L70 200zM120 200l80-44v44z" stroke="none"/> }
      }
    </g>
    @if (text()) {
      <text x="16" y="34" font-size="17" font-weight="600" fill="#fff">{{ account().bank }}</text>
      @for (w of words(); track $index) { <text x="16" [attr.y]="70 + $index * 31" font-size="29" font-weight="800" letter-spacing="-.6" fill="#fff">{{ w }}</text> }
    }
  </svg> }`,
  styles: ':host{display:block;aspect-ratio:1;border-radius:6px;overflow:hidden;flex:none}svg{display:block;width:100%;height:100%}',
})
export class Cover {
  account = input.required<{ bank: string; name: string }>();
  text = input(true);
  private store = inject(Store);
  logo = computed(() => this.store.settings()?.logos[this.account().bank]);
  back = computed(() => logoBack(this.account().bank));
  c = computed(() => colour(this.account().bank));
  shape = computed(() => [...this.account().name].reduce((n, ch) => n + ch.charCodeAt(0), 0) % 4);
  words = computed(() => {
    const out = ['']; // wrap the name to two short lines
    for (const w of this.account().name.replace(/ (with credit card|\(.*)$/, '').split(' '))
      if ((out.at(-1) + ' ' + w).trim().length <= 11) out[out.length - 1] = (out.at(-1) + ' ' + w).trim(); else out.push(w);
    return out.filter(Boolean).slice(0, 2);
  });
}

@Component({
  selector: 'app-save', imports: [Icon],
  template: `<button type="button" [class.on]="on()" [attr.aria-pressed]="on()" [attr.aria-label]="'Save ' + account().bank + ' ' + account().name + ' to your library'" (click)="store.toggleSaved(account().slug)"><app-icon [name]="on() ? 'check' : 'plus'" [size]="20"/></button>`,
  styles: 'button{width:44px;height:44px;border-radius:50%;display:grid;place-items:center;background:#2a2a2a;border:1px solid #5a5a5a}button.on{background:var(--green);border-color:var(--green);color:#000}',
})
export class SaveButton {
  store = inject(Store);
  account = input.required<Account>();
  on = computed(() => this.store.saved().includes(this.account().slug));
}

@Component({
  selector: 'app-card', imports: [Cover, SaveButton],
  template: `<button type="button" class="open" (click)="store.selected.set(account().slug)"><app-cover [account]="account()"/><b>{{ account().bank }} {{ account().name }}</b><span class="muted">{{ line() }}</span></button><app-save [account]="account()"/>`,
  styles: `:host{position:relative;display:block;border-radius:8px}.open{display:grid;gap:6px;width:100%;padding:10px;border-radius:8px;align-content:start;height:100%}b{font-weight:600;font-size:16px;line-height:1.3;margin-top:4px}span{font-size:14px;line-height:1.4}
    app-save{position:absolute;right:18px;top:18px;transition:opacity .15s}@media(hover:hover){.open:hover{background:#1f1f1f}:host:not(:hover):not(:focus-within) app-save{opacity:0}}`,
})
export class Card {
  store = inject(Store);
  account = input.required<Account>();
  line = computed(() => { const a = this.account(); return a.result ? netText(a.result.net) : a.blockers[0] ?? `${rand(a.monthly_fee, a.monthly_fee % 1 > 0)} monthly fee`; });
}
