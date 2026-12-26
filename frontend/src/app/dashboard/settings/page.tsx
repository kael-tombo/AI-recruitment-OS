'use client';

import { useEffect, useState, type FormEvent, type ReactNode } from 'react';
import { errorText, Failure, Field, FIELD, PageTitle, PRIMARY, Rows, SECONDARY } from '@/components/app/ui';
import { meetsRules, PasswordRules } from '@/components/auth/password-rules';
import { useToast } from '@/components/ui/toast';
import { useMe } from '@/hooks/use-me';
import { useText } from '@/hooks/use-text';
import { api } from '@/services/api/client';
import type { AuthTypes } from '@/services/api/types';
import { isCandidate } from '@/lib/registry';
import { useAuthStore } from '@/stores';
import { useLocaleStore, type Locale } from '@/stores/locale-choice';
import { useThemeStore, type ThemeMode } from '@/stores/theme-store';

const INPUT = `${FIELD} h-11`;
const value = (form: HTMLFormElement, name: string) => String(new FormData(form).get(name) ?? '');

function Section({ title, lead, children }: { title: string; lead?: string; children: ReactNode }) {
  return (
    <section className="grid gap-x-12 gap-y-5 border-t border-site-line py-8 lg:grid-cols-[18rem_minmax(0,34rem)]">
      <div>
        <h2 className="text-xl font-semibold">{title}</h2>
        {lead && <p className="mt-1 text-site-muted">{lead}</p>}
      </div>
      <div className="min-w-0 space-y-5">{children}</div>
    </section>
  );
}

function Profile({ me }: { me: AuthTypes.MeResponse }) {
  const text = useText();
  const { push } = useToast();
  const fetchMe = useAuthStore((state) => state.fetchMe);
  const [busy, setBusy] = useState(false);

  const save = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = event.currentTarget;
    const full_name = value(form, 'full_name').trim();
    if (!full_name) return;
    setBusy(true);
    try {
      await api.auth.updateMyProfile({ full_name, phone: value(form, 'phone').trim() || null });
      await fetchMe();
      push('success', text({ en: 'Profile saved', fr: 'Profil enregistré' }));
    } catch (error) {
      push('error', errorText(error));
    } finally {
      setBusy(false);
    }
  };

  return (
    <form onSubmit={save}>
      <Section title={text({ en: 'Profile', fr: 'Profil' })}>
        <Field label={text({ en: 'Full name', fr: 'Nom complet' })}>
          <input name="full_name" defaultValue={me.full_name} required maxLength={255} autoComplete="name" className={INPUT} />
        </Field>
        <Field label={text({ en: 'Phone (optional)', fr: 'Téléphone (facultatif)' })}>
          <input name="phone" type="tel" defaultValue={me.phone ?? ''} maxLength={32} autoComplete="tel" className={INPUT} />
        </Field>
        <p className="text-site-muted">
          {text({ en: 'You sign in with', fr: 'Vous vous connectez avec' })} <span className="break-all font-semibold text-site-text">{me.email}</span>.{' '}
          {text({ en: 'It cannot be changed yet.', fr: 'Cette adresse ne peut pas encore être changée.' })}
        </p>
        <button type="submit" disabled={busy} className={PRIMARY}>
          {text({ en: 'Save profile', fr: 'Enregistrer le profil' })}
        </button>
      </Section>
    </form>
  );
}

function Password() {
  const text = useText();
  const logout = useAuthStore((state) => state.logout);
  const [next, setNext] = useState('');
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState('');

  const save = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const current_password = value(event.currentTarget, 'current');
    if (!meetsRules(next)) {
      setFailure(text({ en: 'The new password still needs one of the items listed.', fr: 'Il manque encore un des éléments demandés au nouveau mot de passe.' }));
      return;
    }
    setBusy(true);
    setFailure('');
    try {
      await api.auth.changePassword({ current_password, new_password: next });
      // The API ends every session, this one too.
      await logout('/login?password=changed');
    } catch (error) {
      setFailure(errorText(error));
      setBusy(false);
    }
  };

  return (
    <form onSubmit={save}>
      <Section title={text({ en: 'Password', fr: 'Mot de passe' })} lead={text({ en: 'Changing it signs you out on every device.', fr: 'Le changer vous déconnecte de tous vos appareils.' })}>
        <Field label={text({ en: 'Current password', fr: 'Mot de passe actuel' })}>
          <input name="current" type="password" required autoComplete="current-password" className={INPUT} />
        </Field>
        <div>
          <Field label={text({ en: 'New password', fr: 'Nouveau mot de passe' })}>
            <input
              type="password"
              required
              maxLength={128}
              autoComplete="new-password"
              aria-describedby="password-rules"
              value={next}
              onChange={(event) => setNext(event.target.value)}
              className={INPUT}
            />
          </Field>
          <div id="password-rules" className="mt-2 text-sm text-site-muted">
            <PasswordRules value={next} />
          </div>
        </div>
        {failure && <Failure message={failure} />}
        <button type="submit" disabled={busy} className={PRIMARY}>
          {text({ en: 'Change password', fr: 'Changer le mot de passe' })}
        </button>
      </Section>
    </form>
  );
}

type Step =
  | { name: 'loading' | 'off' | 'disabling' }
  | { name: 'on'; left: number }
  | { name: 'scan'; secret: string; qr: string }
  | { name: 'codes'; codes: string[] };

const readCodes = async (): Promise<Step> => {
  const status = await api.auth.twoFactor.status();
  return status.enabled ? { name: 'on', left: status.backup_codes_remaining } : { name: 'off' };
};

/** Codes from an authenticator app, asked for at every sign-in. */
function SignInCodes() {
  const text = useText();
  const [step, setStep] = useState<Step>({ name: 'loading' });
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState('');

  const run = async (action: () => Promise<Step>) => {
    setBusy(true);
    setFailure('');
    try {
      setStep(await action());
    } catch (error) {
      setFailure(errorText(error));
    } finally {
      setBusy(false);
    }
  };
  useEffect(() => {
    void run(readCodes);
  }, []);

  return (
    <Section
      title={text({ en: 'Sign-in codes', fr: 'Codes de connexion' })}
      lead={text({ en: 'A code from an app on your phone, asked for after your password.', fr: 'Un code d’une application sur votre téléphone, demandé après le mot de passe.' })}
    >
      {step.name === 'loading' && !failure && <Rows count={1} />}
      {step.name === 'off' && (
        <>
          <p>{text({ en: 'Off. Your password alone opens your account.', fr: 'Désactivés. Votre mot de passe suffit pour ouvrir votre compte.' })}</p>
          <button
            type="button"
            disabled={busy}
            className={SECONDARY}
            onClick={() =>
              void run(async () => {
                const setup = await api.auth.twoFactor.setup();
                return { name: 'scan', secret: setup.secret, qr: setup.qr_code_data_url };
              })
            }
          >
            {text({ en: 'Turn on sign-in codes', fr: 'Activer les codes de connexion' })}
          </button>
        </>
      )}
      {step.name === 'scan' && (
        <form
          className="space-y-5"
          onSubmit={(event) => {
            event.preventDefault();
            const code = value(event.currentTarget, 'code').trim();
            void run(async () => ({ name: 'codes', codes: (await api.auth.twoFactor.enable(code)).backup_codes }));
          }}
        >
          <p>{text({ en: 'Scan this with an authenticator app, or type the key into it.', fr: 'Scannez ce code avec une application d’authentification, ou saisissez-y la clé.' })}</p>
          {/* eslint-disable-next-line @next/next/no-img-element -- a data URL made for this person */}
          <img src={step.qr} alt={text({ en: 'Code to scan', fr: 'Code à scanner' })} width={200} height={200} className="rounded bg-white p-2" />
          <p data-testid="totp-secret" className="select-all break-all font-mono">
            {step.secret}
          </p>
          <Field label={text({ en: 'Six-digit code from the app', fr: 'Code à six chiffres de l’application' })}>
            <input name="code" required inputMode="numeric" pattern="[0-9]{6}" maxLength={6} autoComplete="one-time-code" className={INPUT} />
          </Field>
          <div className="flex flex-wrap gap-3">
            <button type="submit" disabled={busy} className={PRIMARY}>
              {text({ en: 'Check the code and turn on', fr: 'Vérifier le code et activer' })}
            </button>
            <button type="button" onClick={() => void run(readCodes)} className={SECONDARY}>
              {text({ en: 'Cancel', fr: 'Annuler' })}
            </button>
          </div>
        </form>
      )}
      {step.name === 'codes' && (
        <div role="status" className="space-y-4">
          <p className="font-semibold">{text({ en: 'Sign-in codes are on. Keep these backup codes.', fr: 'Les codes de connexion sont activés. Gardez ces codes de secours.' })}</p>
          <p className="text-site-muted">
            {text({
              en: 'Each one opens your account once if you lose your phone. They are shown only now.',
              fr: 'Chacun ouvre votre compte une fois si vous perdez votre téléphone. Ils ne sont affichés que maintenant.',
            })}
          </p>
          <ul className="grid select-all grid-cols-2 gap-2 font-mono">
            {step.codes.map((code) => (
              <li key={code}>{code}</li>
            ))}
          </ul>
          <button type="button" onClick={() => void run(readCodes)} className={SECONDARY}>
            {text({ en: 'I have saved them', fr: 'Je les ai enregistrés' })}
          </button>
        </div>
      )}
      {step.name === 'on' && (
        <>
          <p>{text({ en: `On. Backup codes left: ${step.left}.`, fr: `Activés. Codes de secours restants : ${step.left}.` })}</p>
          <button type="button" onClick={() => setStep({ name: 'disabling' })} className={SECONDARY}>
            {text({ en: 'Turn off', fr: 'Désactiver' })}
          </button>
        </>
      )}
      {step.name === 'disabling' && (
        <form
          className="space-y-5"
          onSubmit={(event) => {
            event.preventDefault();
            const password = value(event.currentTarget, 'password');
            void run(async () => {
              await api.auth.twoFactor.disable(password);
              return { name: 'off' };
            });
          }}
        >
          <Field label={text({ en: 'Your password, to turn codes off', fr: 'Votre mot de passe, pour désactiver les codes' })}>
            <input name="password" type="password" required autoFocus autoComplete="current-password" className={INPUT} />
          </Field>
          <div className="flex flex-wrap gap-3">
            <button type="submit" disabled={busy} className={PRIMARY}>
              {text({ en: 'Turn off sign-in codes', fr: 'Désactiver les codes de connexion' })}
            </button>
            <button type="button" onClick={() => void run(readCodes)} className={SECONDARY}>
              {text({ en: 'Keep them on', fr: 'Les garder' })}
            </button>
          </div>
        </form>
      )}
      {failure && <Failure message={failure} onRetry={step.name === 'loading' ? () => void run(readCodes) : undefined} />}
    </Section>
  );
}

function Display() {
  const text = useText();
  const theme = useThemeStore((state) => state.theme);
  const setTheme = useThemeStore((state) => state.setTheme);
  const locale = useLocaleStore((state) => state.locale);
  const setLocale = useLocaleStore((state) => state.setLocale);
  return (
    <Section title={text({ en: 'Display', fr: 'Affichage' })} lead={text({ en: 'Kept in this browser.', fr: 'Gardé dans ce navigateur.' })}>
      <Field label={text({ en: 'Colours', fr: 'Couleurs' })}>
        <select value={theme} onChange={(event) => setTheme(event.target.value as ThemeMode)} className={`${INPUT} py-0`}>
          <option value="system">{text({ en: 'Same as this device', fr: 'Comme cet appareil' })}</option>
          <option value="light">{text({ en: 'Light', fr: 'Clair' })}</option>
          <option value="dark">{text({ en: 'Dark', fr: 'Sombre' })}</option>
        </select>
      </Field>
      <Field label={text({ en: 'Language', fr: 'Langue' })}>
        <select value={locale === 'fr' ? 'fr' : 'en'} onChange={(event) => setLocale(event.target.value as Locale)} className={`${INPUT} py-0`}>
          <option value="en">English</option>
          <option value="fr">Français</option>
        </select>
      </Field>
    </Section>
  );
}

/** A copy of everything, and the way out. Only for a person's own account, not for an employer's staff. */
function YourData() {
  const text = useText();
  const [asking, setAsking] = useState(false);
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState('');

  const run = async (action: () => Promise<void>) => {
    setBusy(true);
    setFailure('');
    try {
      await action();
    } catch (error) {
      setFailure(errorText(error));
    } finally {
      setBusy(false);
    }
  };

  const download = async () => {
    const data = await api.auth.exportMyData();
    const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' }));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'airos-my-data.json';
    link.click();
    URL.revokeObjectURL(url);
  };

  const erase = async (password: string) => {
    await api.auth.eraseMyAccount(password);
    api.setToken(null);
    window.location.assign('/login?account=erased');
  };

  return (
    <Section
      title={text({ en: 'Your data', fr: 'Vos données' })}
      lead={text({ en: 'Take a copy, or erase everything in your account.', fr: 'Prenez une copie, ou effacez tout ce que contient votre compte.' })}
    >
      <p>
        {text({
          en: 'The copy is a JSON file, made to be read by software. Your original resume file is not in it, only its text.',
          fr: 'La copie est un fichier JSON, fait pour être lu par un logiciel. Le fichier d’origine de votre CV n’y est pas, seulement son texte.',
        })}
      </p>
      <button type="button" disabled={busy} onClick={() => void run(download)} className={SECONDARY}>
        {text({ en: 'Download my data', fr: 'Télécharger mes données' })}
      </button>
      {!asking && (
        <div className="border-t border-site-line pt-5">
          <button type="button" onClick={() => setAsking(true)} className={SECONDARY}>
            {text({ en: 'Erase my account', fr: 'Effacer mon compte' })}
          </button>
        </div>
      )}
      {asking && (
        <form
          className="space-y-5 border-t border-site-line pt-5"
          onSubmit={(event) => {
            event.preventDefault();
            const password = value(event.currentTarget, 'password');
            void run(() => erase(password));
          }}
        >
          <p className="font-semibold">{text({ en: 'This cannot be undone.', fr: 'Cette action est définitive.' })}</p>
          <ul className="list-disc space-y-2 pl-5">
            <li>
              {text({
                en: 'Erased: your profile, resumes, claims, assistant chats and support messages. Everything you shared stops opening.',
                fr: 'Effacés : votre profil, vos CV, vos acquis, vos échanges avec l’assistant et avec l’assistance. Tout ce que vous avez partagé cesse de s’ouvrir.',
              })}
            </li>
            <li>
              {text({
                en: 'Not erased: what an employer keeps about you in its own workspace. Ask that employer.',
                fr: 'Non effacé : ce qu’un employeur garde sur vous dans son propre espace. Demandez-le à cet employeur.',
              })}
            </li>
            <li>
              {text({
                en: 'Not erased yet: backups, and any copy in our AI service if it read a resume of yours.',
                fr: 'Pas encore effacés : les sauvegardes, et toute copie dans notre service d’IA s’il a lu un de vos CV.',
              })}
            </li>
          </ul>
          <Field label={text({ en: 'Your password, to erase the account', fr: 'Votre mot de passe, pour effacer le compte' })}>
            <input name="password" type="password" required autoFocus maxLength={128} autoComplete="current-password" className={INPUT} />
          </Field>
          <div className="flex flex-wrap gap-3">
            <button type="submit" disabled={busy} className={PRIMARY}>
              {text({ en: 'Erase everything', fr: 'Tout effacer' })}
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={() => {
                setAsking(false);
                setFailure('');
              }}
              className={SECONDARY}
            >
              {text({ en: 'Keep my account', fr: 'Garder mon compte' })}
            </button>
          </div>
        </form>
      )}
      {failure && <Failure message={failure} />}
    </Section>
  );
}

export default function SettingsPage() {
  const text = useText();
  const me = useMe();
  return (
    <>
      <PageTitle>{text({ en: 'Settings', fr: 'Paramètres' })}</PageTitle>
      {me ? <Profile key={me.id} me={me} /> : <Rows count={3} />}
      <Password />
      <SignInCodes />
      <Display />
      {me && isCandidate(me.role) && <YourData />}
    </>
  );
}
