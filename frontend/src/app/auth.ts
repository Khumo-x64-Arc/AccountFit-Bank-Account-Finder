import { Component, computed, inject, input, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { Store, problems } from './store';
import { Mark } from './ui';

@Component({
  selector: 'app-auth', imports: [FormsModule, RouterLink, Mark], host: { class: 'light' },
  template: `
  <main><a routerLink="/" aria-label="Accountfit home"><app-mark [size]="44"/></a><h1>{{ joining() ? 'Create your account' : 'Log in to Accountfit' }}</h1>
    <form (ngSubmit)="submit()">
      @if (joining()) { <fieldset><legend>Choose a plan</legend>
        <label class="plan"><input type="radio" name="plan" value="free" [(ngModel)]="plan"><span><b>Free</b><small>Rank accounts and save up to 5</small></span><b>R0</b></label>
        <label class="plan"><input type="radio" name="plan" value="plus" [(ngModel)]="plan"><span><b>Plus</b><small>Compare side by side, unlimited library, downloads</small></span><b>R100 a month</b></label></fieldset>
      <label>First name<input name="first_name" [(ngModel)]="form.first_name" required maxlength="80" autocomplete="given-name"></label> @if (errors()['first_name']) { <p class="error">{{ errors()['first_name'] }}</p> } }
      <label>Email<input name="email" type="email" [(ngModel)]="form.email" required autocomplete="email"></label> @if (errors()['email']) { <p class="error" role="alert">{{ errors()['email'] }}</p> }
      <label>Password<input name="password" type="password" [(ngModel)]="form.password" required [attr.autocomplete]="joining() ? 'new-password' : 'current-password'" [attr.aria-describedby]="joining() ? 'hint' : null"></label>
      @if (errors()['password']) { <p class="error" role="alert">{{ errors()['password'] }}</p> } @else if (joining()) { <p id="hint" class="muted">At least 8 characters, and not a common password.</p> }
      @if (joining()) { <label class="tick"><input type="checkbox" name="privacy_seen" [(ngModel)]="form.privacy_seen"><span>I've read the <a routerLink="/privacy" target="_blank">privacy notice</a></span></label> @if (errors()['privacy_seen']) { <p class="error" role="alert">{{ errors()['privacy_seen'] }}</p> } }
      @if (store.hasGuestAnswers()) { <p class="muted">{{ joining() ? 'The answers you gave before signing up will be saved to your account.' : 'If your account has no answers yet, the ones from this tab will be saved to it.' }}</p> }
      @if (errors()['']) { <p class="error" role="alert">{{ errors()[''] }}</p> }
      <button class="pill" [disabled]="busy()">{{ joining() ? (plan === 'plus' ? 'Sign up and go to payment' : 'Sign up free') : 'Log in' }}</button>
    </form>
    <p class="muted"><a routerLink="/app">Carry on without an account</a></p>
    @if (joining()) { <p class="muted">Already signed up? <a routerLink="/login">Log in</a></p> } @else { <p class="muted">New here? <a routerLink="/register">Sign up</a></p> }
  </main>`,
  styles: `:host{display:grid;place-items:center;padding:32px 20px}main{width:min(100%,400px);display:grid;gap:22px;justify-items:center}h1{font-weight:600;font-size:30px;letter-spacing:-.04em;text-align:center}form{display:grid;gap:12px;width:100%}label{display:grid;gap:6px;font-size:14px;font-weight:500}input{min-height:46px;border:1px solid #cfcfcf;border-radius:6px;background:#fff;padding:0 12px;font-size:16px}p{font-size:14px;line-height:1.45}.pill{margin-top:8px;border-radius:6px}p a,.tick a{color:#0060d1;font-weight:500}fieldset{border:0;margin:0 0 6px;padding:0;display:grid;gap:8px}legend{font-size:14px;font-weight:500;padding:0 0 6px}.plan{display:grid;grid-template-columns:auto 1fr auto;gap:12px;align-items:center;border:1px solid #cfcfcf;border-radius:8px;background:#fff;padding:12px 14px;cursor:pointer}.plan:has(:checked){border-color:#171717;box-shadow:inset 0 0 0 1px #171717}.plan input,.tick input{min-height:0;width:18px;height:18px;margin:0;accent-color:#171717}.plan b{font-weight:600}.plan small{display:block;font-size:13px;font-weight:400;color:#595959;line-height:1.35}.tick{display:flex;gap:10px;align-items:center;font-weight:400;min-height:32px}`,
})
export class Auth {
  store = inject(Store);
  private router = inject(Router);
  mode = input<'login' | 'register'>('login');
  joining = computed(() => this.mode() === 'register');
  form = { first_name: '', email: '', password: '', privacy_seen: false };
  plan: 'free' | 'plus' = 'free';
  choice = input<string>(); // ?choice=plus picks Plus from a link
  errors = signal<Record<string, string>>({});
  busy = signal(false);

  ngOnInit() { if (this.choice() === 'plus') this.plan = 'plus'; }

  async submit() {
    const { first_name, email, password } = this.form, missing: Record<string, string> = {};
    if (this.joining() && !first_name.trim()) missing['first_name'] = 'Enter your first name.';
    if (!email.trim()) missing['email'] = 'Enter your email address.';
    if (!password) missing['password'] = 'Enter a password.';
    if (this.joining() && !this.form.privacy_seen) missing['privacy_seen'] = 'Read the privacy notice, then tick the box.';
    this.errors.set(missing);
    if (Object.keys(missing).length) return;
    this.busy.set(true);
    try {
      await this.store.signIn(this.mode(), this.joining() ? this.form : { email, password });
      const next = this.plan === 'plus' ? '/app/plan' : this.store.hasGuestAnswers() ? '/app' : '/app/profile';
      this.router.navigateByUrl(this.joining() ? next : '/app');
    } catch (e) { this.errors.set(problems(e)); }
    finally { this.busy.set(false); }
  }
}
