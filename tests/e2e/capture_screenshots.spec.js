// @ts-check
const { test, expect } = require('@playwright/test');
const fs = require('node:fs');
const path = require('node:path');

const OUT_DIR = path.resolve(__dirname, '../../docs/screenshots');
const BACKEND_URL = process.env.HEALTHMITRA_BACKEND_URL || 'http://127.0.0.1:8000';

// Seeded synthetic local demo accounts (backend/scripts/seed_demo_accounts.py).
// Override with environment variables if needed; never commit real credentials.
const DEMO_PATIENT_EMAIL = process.env.DEMO_PATIENT_EMAIL || 'patient@healthmitra.com';
const DEMO_PATIENT_PASSWORD = process.env.DEMO_PATIENT_PASSWORD || 'Patient@2026';
const DEMO_ASHA_EMAIL = process.env.DEMO_ASHA_EMAIL || 'asha@healthmitra.com';
const DEMO_ASHA_PASSWORD = process.env.DEMO_ASHA_PASSWORD || 'AshaWorker@2026';

async function apiLogin(request, email, password) {
  const res = await request.post(`${BACKEND_URL}/api/v1/auth/login`, {
    data: { email, password },
  });
  expect(
    res.ok(),
    `Demo login failed for ${email} (status ${res.status()}). Run backend/scripts/seed_demo_accounts.py first.`
  ).toBeTruthy();
  const { access_token: token } = await res.json();

  const meRes = await request.get(`${BACKEND_URL}/api/v1/auth/me`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  expect(meRes.ok(), `GET /api/v1/auth/me failed for ${email}`).toBeTruthy();
  const user = await meRes.json();
  return { token, user };
}

async function applySession(page, session, language = 'en') {
  await page.goto('/', { waitUntil: 'domcontentloaded' });
  await page.evaluate(
    ({ token, user, lang }) => {
      localStorage.setItem('token', token);
      localStorage.setItem('user', JSON.stringify(user));
      localStorage.setItem('healthmitra_language', lang);
    },
    { token: session.token, user: session.user, lang: language }
  );
}

async function clearSession(page) {
  await page.goto('/', { waitUntil: 'domcontentloaded' });
  await page.evaluate(() => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    localStorage.setItem('healthmitra_language', 'en');
  });
}

async function waitForPageSettled(page, extraMs = 700) {
  await page.waitForLoadState('domcontentloaded');
  await page.waitForLoadState('networkidle', { timeout: 10_000 }).catch(() => {});
  // Wait for any visible Suspense/loading spinner to disappear
  const spinner = page.getByText(/Loading page\.\.\.|Loading\.\.\./i);
  if (await spinner.isVisible().catch(() => false)) {
    await spinner.waitFor({ state: 'hidden', timeout: 15_000 }).catch(() => {});
  }
  await page.waitForTimeout(extraMs);
}

async function saveShot(page, filename, fullPage = true) {
  const target = path.join(OUT_DIR, filename);
  await page.screenshot({
    path: target,
    fullPage,
    animations: 'disabled',
  });
  const bytes = fs.statSync(target).size;
  expect(bytes, `Screenshot ${filename} should not be empty`).toBeGreaterThan(5_000);
}

test.describe('HealthMitra Automated Application Screenshots', () => {
  const createdTriageIds = [];
  const createdReportIds = [];
  let patientSession = null;
  let consoleExceptions = [];

  test.beforeAll(() => {
    fs.mkdirSync(OUT_DIR, { recursive: true });
  });

  test.beforeEach(async ({ page }) => {
    consoleExceptions = [];
    page.on('pageerror', (err) => {
      consoleExceptions.push(err.message);
    });
  });

  test.afterEach(async () => {
    expect(
      consoleExceptions,
      `Unexpected uncaught page errors: ${consoleExceptions.join('; ')}`
    ).toEqual([]);
  });

  test.afterAll(async ({ request }) => {
    // Clean up any synthetic records generated during this run so reruns stay tidy
    if (!patientSession) return;
    const headers = { Authorization: `Bearer ${patientSession.token}` };
    for (const id of createdTriageIds) {
      await request.delete(`${BACKEND_URL}/api/v1/triage/${id}`, { headers }).catch(() => {});
    }
    for (const id of createdReportIds) {
      await request.delete(`${BACKEND_URL}/api/v1/reports/${id}`, { headers }).catch(() => {});
    }
    await request.post(`${BACKEND_URL}/api/v1/auth/logout`, { headers }).catch(() => {});
  });

  test('1. Public pages (landing, login, register, hospital locator, multilingual, medicines)', async ({
    page,
  }) => {
    await clearSession(page);

    // Landing page
    await page.goto('/', { waitUntil: 'domcontentloaded' });
    await waitForPageSettled(page, 900);
    await expect(page.getByText(/HealthMitra/i).first()).toBeVisible();
    await saveShot(page, 'landing-page.png', true);

    // Login page (shows both Patient / Citizen & ASHA Worker tabs)
    await page.goto('/login', { waitUntil: 'domcontentloaded' });
    await waitForPageSettled(page, 600);
    await expect(page.getByRole('tab', { name: /Patient \/ Citizen/i })).toBeVisible();
    await expect(page.getByRole('tab', { name: /ASHA Worker/i })).toBeVisible();
    await saveShot(page, 'login.png', true);

    // Registration page
    await page.goto('/register', { waitUntil: 'domcontentloaded' });
    await waitForPageSettled(page, 600);
    await expect(page.getByRole('heading', { name: /Create Your Account/i })).toBeVisible();
    await saveShot(page, 'register.png', true);

    // Hospital Locator (Leaflet map + facility list)
    await page.goto('/hospitals', { waitUntil: 'domcontentloaded' });
    await waitForPageSettled(page, 2500);
    await page.locator('.leaflet-container').first().waitFor({ state: 'visible', timeout: 15_000 }).catch(() => {});
    await page.waitForTimeout(1500);
    await saveShot(page, 'hospital-locator.png', true);

    // Medicine Information (existing bonus module)
    await page.goto('/medicines', { waitUntil: 'domcontentloaded' });
    await waitForPageSettled(page, 800);
    const checkBtn = page.getByRole('button', { name: /Check Reference Note/i }).first();
    if (await checkBtn.isVisible().catch(() => false)) {
      await checkBtn.click();
      await page.waitForTimeout(700);
    }
    await saveShot(page, 'medicine-information.png', true);

    // Multilingual Interface (Gujarati on Schemes page)
    await page.evaluate(() => localStorage.setItem('healthmitra_language', 'gu'));
    await page.goto('/schemes', { waitUntil: 'domcontentloaded' });
    await waitForPageSettled(page, 1200);
    await saveShot(page, 'multilingual-gujarati.png', true);
    await page.evaluate(() => localStorage.setItem('healthmitra_language', 'en'));
  });

  test('2. Patient dashboard, health history, symptom checker, and medical report analyzer', async ({
    page,
    request,
  }) => {
    patientSession = await apiLogin(request, DEMO_PATIENT_EMAIL, DEMO_PATIENT_PASSWORD);
    await applySession(page, patientSession, 'en');

    // Main patient dashboard (full page)
    await page.goto('/dashboard', { waitUntil: 'domcontentloaded' });
    await waitForPageSettled(page, 1500);
    await expect(page.getByText(/Patient Health Dashboard/i)).toBeVisible();
    await saveShot(page, 'patient-dashboard.png', true);

    // Patient health history (viewport focused on saved lab reports, triage & medical history)
    const historyHeading = page.getByText(/Saved Lab Reports/i).first();
    if (await historyHeading.isVisible().catch(() => false)) {
      await historyHeading.scrollIntoViewIfNeeded();
      await page.evaluate(() => window.scrollBy(0, -80));
      await page.waitForTimeout(500);
    }
    await saveShot(page, 'health-history.png', false);

    // AI Symptom Checker (input + live triage results)
    await page.goto('/symptoms', { waitUntil: 'domcontentloaded' });
    await waitForPageSettled(page, 800);
    const symptomInput = page.locator('textarea').first();
    await expect(symptomInput).toBeVisible();
    await symptomInput.fill('Mild fever, sore throat, and fatigue for 2 days');

    const triageResponsePromise = page.waitForResponse(
      (res) => res.url().includes('/api/v1/triage/check') && res.request().method() === 'POST',
      { timeout: 25_000 }
    );
    await page.getByRole('button', { name: /Analyze & Check Urgency/i }).click();
    const triageRes = await triageResponsePromise;
    expect(triageRes.ok(), `Triage API failed with ${triageRes.status()}`).toBeTruthy();
    const triageBody = await triageRes.json().catch(() => null);
    if (triageBody?.record_id) createdTriageIds.push(triageBody.record_id);
    if (triageBody?.id) createdTriageIds.push(triageBody.id);

    await waitForPageSettled(page, 800);
    await saveShot(page, 'symptom-checker.png', true);

    // Medical Report Upload interface
    await page.goto('/reports', { waitUntil: 'domcontentloaded' });
    await waitForPageSettled(page, 800);
    await page.getByRole('button', { name: /Upload Document/i }).click();
    await page.waitForTimeout(500);
    await saveShot(page, 'medical-report-upload.png', true);

    // Medical Report Analyzer — run the project's built-in synthetic 13-Biomarker Panel preset
    // (clicking a preset button in Reports.tsx populates the text and triggers analysis immediately)
    await page.getByRole('button', { name: /Enter \/ Paste Report Values/i }).click();
    await page.waitForTimeout(400);
    const presetBtn = page.getByRole('button', { name: /Full 13-Biomarker Panel/i });
    await expect(presetBtn).toBeVisible();

    const reportResponsePromise = page.waitForResponse(
      (res) => res.url().includes('/api/v1/reports/analyze-text') && res.request().method() === 'POST',
      { timeout: 30_000 }
    );
    await presetBtn.click();
    const reportRes = await reportResponsePromise;
    expect(reportRes.ok(), `Report analyzer API failed with ${reportRes.status()}`).toBeTruthy();
    const reportBody = await reportRes.json().catch(() => null);
    if (reportBody?.report_id) createdReportIds.push(reportBody.report_id);
    if (reportBody?.id) createdReportIds.push(reportBody.id);

    await expect(page.locator('table').first()).toBeVisible({ timeout: 15_000 });
    await waitForPageSettled(page, 800);
    await saveShot(page, 'medical-report-analysis.png', true);
  });

  test('3. ASHA worker dashboard', async ({ page, request }) => {
    const ashaSession = await apiLogin(request, DEMO_ASHA_EMAIL, DEMO_ASHA_PASSWORD);
    try {
      await applySession(page, ashaSession, 'en');
      await page.goto('/dashboard', { waitUntil: 'domcontentloaded' });
      await waitForPageSettled(page, 1500);
      await expect(page.getByText(/ASHA Healthcare Portal/i)).toBeVisible();
      await expect(page.getByText(/Village Patient Roster/i)).toBeVisible();
      await saveShot(page, 'asha-dashboard.png', true);
    } finally {
      await request
        .post(`${BACKEND_URL}/api/v1/auth/logout`, {
          headers: { Authorization: `Bearer ${ashaSession.token}` },
        })
        .catch(() => {});
    }
  });
});
