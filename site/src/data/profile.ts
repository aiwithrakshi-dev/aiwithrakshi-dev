// The site's content about you: bio, stats, links, areas, products and process. Edit this file to update them. Not here: the
// AI tools list (public/data/tools.json) and the fixed wording in src/App.tsx (section headings, nav labels and the
// "91 premium tools" count). App.tsx also types a few facts of its own that must be changed there as well: "Hassan & Bengaluru"
// on the weather card (the hero uses `location` below), the "@AIwithRakshith" post label, the "Open to work" availability
// switch, the NOW BUILDING ContentBrisk card and "MyDesignNexus" in the footer.

export const profile = {
  name: 'Rakshith',
  handle: 'aiwithrakshi-dev',
  role: 'Founder & CEO, MyDesignNexus · AI Generalist',
  tagline: 'I help businesses put AI to work: automation, AI calling agents, custom software and AI-produced content.',
  location: 'Hassan & Bengaluru, Karnataka, India',
  disciplines: ['AI', 'APPS', 'CONTENT'],
  about: [
    'Founder & CEO of MyDesignNexus, an MSME-registered AI solutions company.',
    'Computer Science Engineering graduate (2025); went straight into entrepreneurship.',
    'Hands-on with 300+ AI tools (91 premium), with 20+ projects delivered.',
    'Learned AI and tech through US-based communities, then freelanced.',
    '3.2M+ Reel plays on @aiwithrakshi.global, with a top Reel at 1.6M.',
    'Teaching AI in Kannada for Karnataka creators, SME owners and students.',
  ],
  stats: [
    { value: 300, decimals: 0, suffix: '+', label: 'AI tools, hands-on' },
    { value: 20, decimals: 0, suffix: '+', label: 'Projects delivered' },
    { value: 3.2, decimals: 1, suffix: 'M+', label: 'Reel plays' },
    { value: 1.6, decimals: 1, suffix: 'M', label: 'Top Reel' },
  ],
  github: 'https://github.com/aiwithrakshi-dev',
  socials: [
    { label: 'Website · aiwithrakshith.tech', url: 'https://aiwithrakshith.tech/' },
    { label: 'Book a free 1:1 call', url: 'https://aiwithrakshith.tech/booking' },
    { label: 'Instagram (Kannada) · @AIwithRakshith', url: 'https://instagram.com/aiwithrakshi' },
    { label: 'Instagram (Global) · @aiwithrakshi.global', url: 'https://www.instagram.com/aiwithrakshi.global' },
    { label: 'Company · @mydesignnexus.in', url: 'https://instagram.com/mydesignnexus.in' },
  ] as { label: string; url: string }[],
  email: '', // e.g. 'hello@yourdomain.com'
  motto: 'Building AI for India, from Karnataka.',
}

/** Names of the icons in public/icons/*.svg; App.tsx's MIcon loads icons/<name>.svg. */
export type IconName = 'ai' | 'bell' | 'bot' | 'fingerprint' | 'night' | 'wifi'

export const areas: { icon: IconName; title: string; text: string; accent: string }[] = [
  { icon: 'bot', title: 'AI Automation', text: 'Workflow automation and business systems for SMEs', accent: '#c084fc' },
  { icon: 'bell', title: 'AI Calling Agents', text: 'Voice agents for sales, support and lead handling', accent: '#34d399' },
  { icon: 'wifi', title: 'Web & App Development', text: 'Websites, PWAs and mobile apps', accent: '#22d3ee' },
  { icon: 'fingerprint', title: 'Custom Software', text: 'Tailored tools for real business problems', accent: '#60a5fa' },
  { icon: 'night', title: 'AI Content Production', text: 'AI video, UGC ads and visual content', accent: '#f472b6' },
  { icon: 'ai', title: 'AI Education', text: 'Kannada-first AI learning content', accent: '#facc15' },
]

export const products: {
  name: string
  kind: string
  blurb: string
  status: string
  accent: string
}[] = [
  { name: 'ContentBrisk', kind: 'Content management', blurb: 'A content management system for creators and brands.', status: 'Launching soon', accent: '#c084fc' },
  { name: 'Adsynthra', kind: 'AI ad platform', blurb: 'An AI-powered ad platform.', status: 'Coming soon', accent: '#22d3ee' },
]

export const process = [
  { n: '01', title: 'Discovery', text: 'A first call to understand the business, the users and what success looks like.' },
  { n: '02', title: 'Brief', text: 'Goals, scope and constraints written down, so we agree before anything is built.' },
  { n: '03', title: 'Proposal', text: 'Approach, timeline and cost, with the stack chosen for the job.' },
  { n: '04', title: 'Design', text: 'Research, flows and a design system, then hi-fi screens you can click through.' },
  { n: '05', title: 'Build & automate', text: 'The app, the agents and the automations, tested against the brief.' },
  { n: '06', title: 'Launch', text: 'Handover, training and support, then we measure and improve.' },
]
