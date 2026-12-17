// src/config.ts — single entry point for site settings. Every site-specific value lives here; never hardcode them in components.
import defaultOgImage from './assets/og-default.png';

export const site = {
  name: 'Melanies Blog',
  description: 'Gedanken, Geschichten und Notizen.',
  url: 'https://melanieschuster.de', // TODO: echte Domain eintragen
  locale: 'de', // 'de' | 'en' | 'ko' | 'hu' — UI strings come from src/i18n/<locale>.ts
  author: 'Melanie',
  defaultOgImage, // 1200×630. A post's heroImage takes precedence
} as const;

export const nav = {
  header: [
    { label: 'Blog', href: '/blog' },
    { label: 'Über mich', href: '/ueber-mich' },
  ],
  footer: [
    {
      title: 'Rechtliches',
      links: [
        //{ label: 'Impressum', href: '/impressum' },
        { label: 'Datenschutz', href: '/datenschutz' },
      ],
    },
  ],
  social: [
    // Icons are Lucide names (https://lucide.dev/icons), e.g. { label: 'Mastodon', href: '…', icon: 'lucide:at-sign' }
  ] as { label: string; href: string; icon: string }[],
};

export const seo = {
  titleTemplate: '%s · Melanies Blog',
  twitterHandle: '',
  jsonLd: { type: 'Person' as 'Person' | 'Organization', name: site.author },
};

export const blog = {
  postsPerPage: 10,
  dropCap: true, // Drop the first letter of a post two lines, in the accent color
};

// Comments: form below posts, sent through Formdall to a mailbox. Always shown in dev.
export const comments = {
  enabled: false,
  action: 'https://api.formdall.de/api/v1/f/dLrTUQZNFG5srMMzjWoLtHZgu7WNttLoUS56luYA',
  honeypot: '_url', // field name from the Formdall embed snippet
};

export const features = {
  darkMode: true,
};

// Forms post to static-friendly services. With an empty value the form still renders but won't submit.
export const forms = {
  web3formsKey: '', // contact form (page removed); access key from https://web3forms.com
  newsletter: {
    action: '', // subscribe URL that accepts a single `email` field
  },
};

// Every provider must be described on the Datenschutz page. 'goatcounter' is a pixel without a script
// and counts only in the deploy workflow (PUBLIC_COUNT_VIEWS); the others load an external script.
export const analytics = {
  provider: 'goatcounter' as null | 'goatcounter' | 'plausible' | 'ga4' | 'umami',
  id: 'melanieschuster',
  // Self-hosted Plausible or Umami: the origin serving the script, no trailing slash.
  // Empty means the hosted service. GA4 ignores it.
  host: '',
};
