async (page) => {
  const ACCOUNT = '';
  const LIBRARY_IDP = 'https://shibboleth.mzk.cz/simplesaml/metadata.xml';
  const USER_WAIT_MS = 5 * 60 * 1000;

  const context = page.context();

  const waitForAny = async (tab, checks, timeout) => {
    const deadline = Date.now() + timeout;
    while (Date.now() < deadline) {
      for (const [name, check] of Object.entries(checks)) {
        if (await check().catch(() => false)) return name;
      }
      await tab.waitForTimeout(500);
    }
    throw new Error(`Timed out waiting for: ${Object.keys(checks).join(', ')} (at ${new URL(tab.url()).host})`);
  };
  const onHost = (tab, host) => async () => new URL(tab.url()).host === host;

  const familySearch = async () => {
    const tab = await context.newPage();
    await tab.goto('https://www.familysearch.org', { waitUntil: 'domcontentloaded' });

    const signIn = tab.locator('#signInLink');
    const state = await waitForAny(tab, {
      signedIn: async () => /\/home\/portal/.test(tab.url()),
      signedOut: () => signIn.isVisible(),
    }, 30000);
    if (state === 'signedIn') return 'already signed in';
    if (!ACCOUNT) throw new Error('set ACCOUNT at the top of the script');

    const acceptCookies = tab.locator('#truste-consent-button');
    await acceptCookies.waitFor({ timeout: 8000 }).then(() => acceptCookies.click(), () => {});

    await signIn.click();
    await tab.locator('#provider-link-google').click();

    const account = tab.locator(`[data-identifier="${ACCOUNT}" i]`).first();
    const otherAccount = tab.getByText(/^(use another account|použít jiný účet)$/i).first();
    const email = tab.locator('#identifierId');
    const done = onHost(tab, 'www.familysearch.org');
    let step = await waitForAny(tab, {
      done,
      account: () => account.isVisible(),
      email: () => email.isVisible(),
      otherAccount: () => otherAccount.isVisible(),
    }, 30000);

    if (step === 'account') await account.click();
    if (step === 'otherAccount') {
      await otherAccount.click();
      await email.waitFor();
      step = 'email';
    }
    if (step === 'email') {
      await email.fill(ACCOUNT);
      await email.press('Enter');
    }

    // The password and 2FA are entered by the user in the browser window, never by this script.
    await tab.bringToFront();
    await waitForAny(tab, { done }, USER_WAIT_MS);
    await tab.waitForLoadState();
    await tab.goto('https://www.familysearch.org', { waitUntil: 'domcontentloaded' });
    await waitForAny(tab, { signedIn: async () => /\/home\/portal/.test(tab.url()) }, 30000);
    return 'signed in';
  };

  const submitCredentials = async (tab, { username, password, remember, submit, done }) => {
    await tab.locator(remember).check();
    const filled = (selector) => tab.locator(selector).evaluate((e) => e.value !== '' || e.matches(':autofill'));
    const prefilled = await waitForAny(tab, {
      yes: async () => (await filled(username)) && (await filled(password)),
    }, 5000).then(() => true, () => false);
    await tab.bringToFront();
    if (prefilled) await tab.locator(submit).click();
    await waitForAny(tab, { done }, prefilled ? 60000 : USER_WAIT_MS);
    return prefilled ? 'signed in' : 'signed in, credentials typed by the user';
  };

  // Also covers kramerius5.nkp.cz: it has no session of its own, its sign-in link leads to ndk.cz.
  const ndk = async () => {
    const tab = await context.newPage();
    await tab.goto('https://ndk.cz', { waitUntil: 'domcontentloaded' });

    const signIn = tab.locator('a', { hasText: /^\s*Přihlásit\s*$/ }).first();
    // The page can show the sign-in link even to a signed-in user, the API roles are reliable.
    const signedIn = () => tab.evaluate(async () => {
      const { roles } = await (await fetch('/search/api/v5.0/user')).json();
      return roles.some((role) => (role.name ?? role) !== 'common_users');
    });
    if (await waitForAny(tab, { signedIn }, 5000).then(() => true, () => false)) return 'already signed in';

    const rejectCookies = tab.getByRole('button', { name: 'Odmítnout všechny' });
    await rejectCookies.waitFor({ timeout: 3000 }).then(() => rejectCookies.click(), () => {});

    await signIn.click();
    await tab.locator('#souhlas').check();
    await tab.getByText('Přihlásit knihovním účtem / eduID').click();
    await tab.locator(`[id="${LIBRARY_IDP}"]`).click();

    const done = onHost(tab, 'ndk.cz');
    const password = '#user_pass';
    const step = await waitForAny(tab, { done, form: () => tab.locator(password).isVisible() }, 30000);
    const status = step === 'done' ? 'signed in' : await submitCredentials(tab, {
      username: '#username', password, remember: '#rememberme', submit: '#wp-submit', done,
    });
    await waitForAny(tab, { signedIn }, 30000);
    return status;
  };

  const acta = async () => {
    const tab = await context.newPage();
    const url = 'https://www.mza.cz/actapublica/matrika/hledani';
    await tab.goto(url, { waitUntil: 'domcontentloaded' });

    const signIn = tab.locator('a.nav-link[href*="/user/login"]');
    const signOut = tab.locator('a[href*="/user/logout"]');
    if (await signOut.count()) return 'already signed in';

    await signIn.first().click();
    const status = await submitCredentials(tab, {
      username: '#username', password: '#password', remember: 'input[name=remember]', submit: 'input[name=submit]',
      done: async () => !tab.url().includes('/user/login'),
    });
    await tab.goto(url, { waitUntil: 'domcontentloaded' });
    if (!(await signOut.count())) throw new Error('no sign-out link after login');
    return status;
  };

  const result = {};
  for (const [name, login] of Object.entries({ familySearch, ndk, acta })) {
    result[name] = await login().catch((e) => `FAILED: ${e.message}`);
  }
  return result;
}
