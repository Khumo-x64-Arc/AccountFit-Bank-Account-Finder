import { inject } from '@angular/core';
import { CanActivateFn, Router, Routes } from '@angular/router';
import { Store } from './store';

const signedOut: CanActivateFn = async () => {
  const router = inject(Router);
  return (await inject(Store).session()) ? router.parseUrl('/app') : true;
};

export const routes: Routes = [
  { path: '', pathMatch: 'full', title: 'Accountfit', loadComponent: () => import('./landing').then((m) => m.Landing) },
  { path: 'privacy', title: 'Privacy notice | Accountfit', loadComponent: () => import('./privacy').then((m) => m.Privacy) },
  { path: 'login', title: 'Log in | Accountfit', data: { mode: 'login' }, canActivate: [signedOut], loadComponent: () => import('./auth').then((m) => m.Auth) },
  { path: 'register', title: 'Sign up | Accountfit', data: { mode: 'register' }, canActivate: [signedOut], loadComponent: () => import('./auth').then((m) => m.Auth) },
  {
    path: 'app', loadComponent: () => import('./shell').then((m) => m.Shell),
    children: [
      { path: '', pathMatch: 'full', title: 'Home | Accountfit', loadComponent: () => import('./home').then((m) => m.Home) },
      { path: 'accounts', title: 'Accounts | Accountfit', loadComponent: () => import('./accounts').then((m) => m.Accounts) },
      { path: 'chat', title: 'Chat | Accountfit', data: { kind: 'accounts' }, loadComponent: () => import('./chat').then((m) => m.ChatPage) },
      { path: 'insights', title: 'Insights | Accountfit', data: { kind: 'insights' }, loadComponent: () => import('./chat').then((m) => m.ChatPage) },
      { path: 'compare', title: 'Compare | Accountfit', loadComponent: () => import('./compare').then((m) => m.Compare) },
      { path: 'plan', title: 'Your plan | Accountfit', loadComponent: () => import('./plan').then((m) => m.Plan) },
      { path: 'profile', title: 'Income and spending | Accountfit', loadComponent: () => import('./profile').then((m) => m.Profile) },
    ],
  },
  { path: '**', redirectTo: '' },
];
