#!/usr/bin/env node
/**
 * Idempotently updates the "# Application Screenshots" section in README.md.
 *
 * - Preserves all other README documentation untouched.
 * - Uses HTML comment markers so rerunning never creates duplicate sections.
 * - Only embeds screenshot files that actually exist in docs/screenshots/.
 * - Uses relative POSIX paths so images render on GitHub.
 */

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, '..');
const README_PATH = path.join(ROOT, 'README.md');
const SCREENSHOTS_DIR = path.join(ROOT, 'docs', 'screenshots');

const START_MARKER = '<!-- HEALTHMITRA_SCREENSHOTS_START -->';
const END_MARKER = '<!-- HEALTHMITRA_SCREENSHOTS_END -->';

const GROUPS = [
  {
    heading: '### Landing Page',
    items: [
      {
        file: 'landing-page.png',
        alt: 'HealthMitra Landing Page',
        caption:
          'Public landing page with emergency helpline banner (108 / 112), multilingual navigation, SOS button, and feature overview.',
      },
    ],
  },
  {
    heading: '### Authentication',
    items: [
      {
        file: 'login.png',
        alt: 'HealthMitra Login Page',
        caption:
          'Role-aware login screen with dedicated **Patient / Citizen** and **ASHA Worker** tabs backed by bcrypt password hashing and revocable JWT bearer tokens.',
      },
      {
        file: 'register.png',
        alt: 'HealthMitra Registration Page',
        caption:
          'Dual-role account registration supporting standard patient signup and passcode-gated ASHA community worker onboarding.',
      },
    ],
  },
  {
    heading: '### Patient Dashboard & Health History',
    items: [
      {
        file: 'patient-dashboard.png',
        alt: 'HealthMitra Patient Dashboard',
        caption:
          'Patient dashboard showing encrypted profile details (emergency contact and blood group), live counts, quick actions, and wellness overview.',
      },
      {
        file: 'health-history.png',
        alt: 'HealthMitra Patient Health History',
        caption:
          'Persisted owner-scoped patient health history combining saved laboratory reports, symptom triage checks, medical history, and recent consultations.',
      },
    ],
  },
  {
    heading: '### AI Symptom Checker',
    items: [
      {
        file: 'symptom-checker.png',
        alt: 'HealthMitra AI Symptom Checker',
        caption:
          'Natural-language and voice-enabled symptom intake with language selection and 4-tier urgency triage results (`EMERGENCY`, `URGENT`, `ROUTINE`, `SELF_CARE`) guarded by deterministic safety rules.',
      },
    ],
  },
  {
    heading: '### AI Medical Report Analyzer',
    items: [
      {
        file: 'medical-report-upload.png',
        alt: 'HealthMitra Medical Report Upload',
        caption:
          'Validated PDF/image upload dropzone enforcing MIME type, `%PDF` magic-byte checks, 10 MB size cap, and safe in-memory processing.',
      },
      {
        file: 'medical-report-analysis.png',
        alt: 'HealthMitra Medical Report Analysis',
        caption:
          'Synthetic 13-biomarker laboratory panel analysis extracting Hemoglobin, Hematocrit, MCV, MCH, WBC, Platelets, RBC, Fasting Glucose, Lipid Profile, and Creatinine with preserved lab reference ranges.',
      },
    ],
  },
  {
    heading: '### Hospital Locator',
    items: [
      {
        file: 'hospital-locator.png',
        alt: 'HealthMitra Hospital Locator',
        caption:
          'Interactive Leaflet map backed by MongoDB `2dsphere` geospatial queries across curated facilities with distance sorting, filters, and directions.',
      },
    ],
  },
  {
    heading: '### Multilingual Support & Medicine Reference',
    items: [
      {
        file: 'multilingual-gujarati.png',
        alt: 'HealthMitra Gujarati Multilingual Interface',
        caption:
          'Live Gujarati (`ગુજરાતી`) localization demonstrating translated navigation, headings, and scheme cards (full backend and UI support for English, Hindi, Gujarati, Tamil, and Marathi).',
      },
      {
        file: 'medicine-information.png',
        alt: 'HealthMitra Medicine Information Page',
        caption:
          'Safety-first medicine reference guide with precautions, warnings, consultation guidance, and basic interaction checks (no unsafe dosage prescribing).',
      },
    ],
  },
  {
    heading: '### ASHA Worker Dashboard',
    items: [
      {
        file: 'asha-dashboard.png',
        alt: 'HealthMitra ASHA Worker Dashboard',
        caption:
          'Tenant-isolated frontline portal (`asha_id` scoped) showing village resident registry, urgent/maternal alerts, home-visit vitals logging, NHM referral slips, and CSV export.',
      },
    ],
  },
];

function buildSection() {
  const lines = [
    START_MARKER,
    '## Application Screenshots',
    '',
    '> Captured automatically from the running HealthMitra application (`1440×900` desktop viewport via Playwright) using synthetic demo accounts and synthetic sample lab values only. Regenerate anytime with `npm run screenshots`.',
    '',
  ];

  let includedCount = 0;

  for (const group of GROUPS) {
    const existing = group.items.filter((item) =>
      fs.existsSync(path.join(SCREENSHOTS_DIR, item.file))
    );
    if (existing.length === 0) continue;

    lines.push(group.heading, '');
    for (const item of existing) {
      lines.push(`![${item.alt}](docs/screenshots/${item.file})`);
      lines.push(`*${item.caption}*`);
      lines.push('');
      includedCount += 1;
    }
  }

  if (includedCount === 0) {
    lines.push(
      '_No screenshots captured yet. Run `npm run screenshots` to generate them._',
      ''
    );
  }

  lines.push(END_MARKER);
  return { markdown: lines.join('\n'), includedCount };
}

function updateReadme() {
  if (!fs.existsSync(README_PATH)) {
    throw new Error(`README.md not found at ${README_PATH}`);
  }

  const original = fs.readFileSync(README_PATH, 'utf8');
  const eol = original.includes('\r\n') ? '\r\n' : '\n';
  const normalized = original.replace(/\r\n/g, '\n');

  const { markdown, includedCount } = buildSection();
  let updated;

  const startIdx = normalized.indexOf(START_MARKER);
  const endIdx = normalized.indexOf(END_MARKER);

  if (startIdx !== -1 && endIdx !== -1 && endIdx > startIdx) {
    updated =
      normalized.slice(0, startIdx) +
      markdown +
      normalized.slice(endIdx + END_MARKER.length);
  } else {
    // Replace existing "## Application Screenshots" block cleanly if present
    const headingRegex = /\n## Application Screenshots\n[\s\S]*?(?=\n---\n)/;
    if (headingRegex.test(normalized)) {
      updated = normalized.replace(headingRegex, `\n${markdown}\n`);
    } else {
      updated = `${normalized.trimEnd()}\n\n---\n\n${markdown}\n`;
    }
  }

  // Verify no duplicate Application Screenshots headings
  const headingMatches = updated.match(/^##? Application Screenshots$/gm) || [];
  if (headingMatches.length > 1) {
    throw new Error(
      `Duplicate Application Screenshots headings detected (${headingMatches.length}). Aborting write.`
    );
  }

  fs.writeFileSync(README_PATH, updated.replace(/\n/g, eol), 'utf8');
  console.log(`Updated README.md with ${includedCount} verified screenshot(s).`);
}

updateReadme();
