import { useEffect, useMemo, useRef, useState, type FocusEvent } from 'react'
import { profile, areas, products, process, type IconName } from './data/profile'
type Tool = { n: string; d: string; c: string; l?: string; b?: string }
const BASE = import.meta.env.BASE_URL
const THIS_YEAR = new Date().getFullYear()   // the footer's © year, read once when the page loads

/* Icons from Magnific stock, drawn as a mask so they take the text colour */
function MIcon({ name, size = 22, label }: { name: IconName; size?: number; label?: string }) {
  const url = `url(${BASE}icons/${name}.svg)`
  return (
    <span
      className="micon"
      role={label ? 'img' : undefined}
      aria-label={label}
      aria-hidden={label ? undefined : true}
      style={{ width: size, height: size, WebkitMaskImage: url, maskImage: url }}
    />
  )
}

/* Reveal sections as they scroll into view. The cards stagger their entrance with an inline transition-delay (up to 300 ms);
   it is dropped once the entrance has finished, or it would also hold back every hover lift and drop of that card. */
function useReveal() {
  useEffect(() => {
    const els = document.querySelectorAll('.reveal')
    if (!('IntersectionObserver' in window)) { els.forEach(e => e.classList.add('in')); return }
    const io = new IntersectionObserver(entries => {
      entries.forEach(e => {
        if (!e.isIntersecting) return
        const el = e.target as HTMLElement
        el.classList.add('in')
        io.unobserve(el)
        const settled = (ev: TransitionEvent) => {
          if (ev.target !== el) return
          el.style.transitionDelay = ''
          el.removeEventListener('transitionend', settled)
        }
        el.addEventListener('transitionend', settled)
      })
    }, { threshold: 0.15 })
    els.forEach(e => io.observe(e))
    return () => io.disconnect()
  }, [])
}

function useClock() {
  const [now, setNow] = useState(() => new Date())
  // Update just after each minute begins. A fixed 30 s interval starts when the page loads, so the minute shown could be up to
  // 30 s behind. Each delay is worked out from the clock, so a timer that fires late or early corrects itself; 50 ms past the
  // minute keeps an early timer from reading the old minute again.
  useEffect(() => {
    let t = 0
    const next = () => {
      t = window.setTimeout(() => { setNow(new Date()); next() }, 60_000 - (Date.now() % 60_000) + 50)
    }
    next()
    return () => window.clearTimeout(t)
  }, [])
  const fmt = new Intl.DateTimeFormat('en-IN', { hour: '2-digit', minute: '2-digit', hour12: true, timeZone: 'Asia/Kolkata' })
  const hour = Number(new Intl.DateTimeFormat('en-IN', { hour: 'numeric', hour12: false, timeZone: 'Asia/Kolkata' }).format(now))
  return { time: fmt.format(now), hour }
}

function CountUp({ to, suffix = '', decimals = 0 }: { to: number; suffix?: string; decimals?: number }) {
  const [v, setV] = useState(0)
  const ref = useRef<HTMLSpanElement>(null)
  // With reduced motion the final number is shown straight away: no animation, and no state update inside the effect
  const [reduce] = useState(() => window.matchMedia('(prefers-reduced-motion: reduce)').matches)
  useEffect(() => {
    const el = ref.current
    if (!el || reduce) return
    const io = new IntersectionObserver(([e]) => {
      if (!e.isIntersecting) return
      io.disconnect()
      const start = performance.now()
      const tick = (t: number) => {
        const p = Math.min(1, (t - start) / 1300)
        setV(to * (1 - Math.pow(1 - p, 3)))
        if (p < 1) requestAnimationFrame(tick)
      }
      requestAnimationFrame(tick)
    }, { threshold: 0.6 })
    io.observe(el)
    return () => io.disconnect()
  }, [to, reduce])
  // The counting number is hidden from screen readers (they could read "0" or a half-way value); a visually hidden copy
  // carries the final number.
  return (
    <>
      <span ref={ref} aria-hidden="true">{(reduce ? to : v).toFixed(decimals)}{suffix}</span>
      <span className="sr">{to.toFixed(decimals)}{suffix}</span>
    </>
  )
}

const NAV = [
  { id: 'home', label: 'Home' },
  { id: 'about', label: 'About' },
  { id: 'work', label: 'Work' },
  { id: 'process', label: 'Process' },
  { id: 'stack', label: 'AI Stack' },
  { id: 'contact', label: 'Contact' },
]

function Nav() {
  const [open, setOpen] = useState(false)
  const [active, setActive] = useState('home')
  const [bottom, setBottom] = useState(false)
  const navRef = useRef<HTMLElement>(null)
  const burgerRef = useRef<HTMLButtonElement>(null)
  // On a phone the menu opens over the page: Escape closes it. If focus was inside the nav it would be lost when the
  // links disappear, so it goes back to the burger button.
  useEffect(() => {
    if (!open) return
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== 'Escape') return
      setOpen(false)
      if (navRef.current?.contains(document.activeElement)) burgerRef.current?.focus()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [open])
  useEffect(() => {
    const io = new IntersectionObserver(entries => {
      entries.forEach(e => { if (e.isIntersecting) setActive(e.target.id) })
    }, { rootMargin: '-45% 0px -50% 0px' })
    NAV.forEach(n => { const el = document.getElementById(n.id); if (el) io.observe(el) })
    return () => io.disconnect()
  }, [])
  // The observer marks the section across the middle of the window, and in a window about 1500 px tall or more the Contact section
  // is never there, even with the page scrolled to its end: "AI Stack" stayed current. At the very end the last link is current.
  useEffect(() => {
    const check = () => setBottom(window.scrollY > 0 && Math.ceil(window.scrollY + window.innerHeight) >= document.documentElement.scrollHeight - 1)
    check()
    window.addEventListener('scroll', check, { passive: true })
    window.addEventListener('resize', check)
    return () => { window.removeEventListener('scroll', check); window.removeEventListener('resize', check) }
  }, [])
  const current = bottom ? NAV[NAV.length - 1].id : active
  return (
    <header className="nav-wrap">
      <nav ref={navRef} className="nav glass" aria-label="Main">
        <button ref={burgerRef} className="burger" aria-label={open ? 'Close menu' : 'Open menu'} aria-expanded={open} aria-controls="nav-menu" onClick={() => setOpen(o => !o)}>
          <span /><span /><span />
        </button>
        <a href="#home" className="brand" aria-label="R. Rakshith, home" onClick={() => setOpen(false)}>R<span>.</span></a>
        <ul id="nav-menu" className={open ? 'open' : ''}>
          {NAV.map(n => (
            <li key={n.id}>
              <a href={`#${n.id}`} className={current === n.id ? 'on' : ''} aria-current={current === n.id ? 'location' : undefined} onClick={() => setOpen(false)}>{n.label}</a>
            </li>
          ))}
        </ul>
        <a className="nav-cta" href="#contact" onClick={() => setOpen(false)}>Let's talk</a>
      </nav>
      <div className="tab-plate" aria-hidden="true">PORTFOLIO</div>
    </header>
  )
}

function ControlCenter() {
  const [state, setState] = useState({ agents: true, auto: true, online: true, secure: true })
  const items: { key: keyof typeof state; icon: IconName; label: string; on: string; off: string; tone: string }[] = [
    { key: 'agents', icon: 'ai', label: 'AI agents', on: 'Running', off: 'Paused', tone: '#7c3aed' },
    { key: 'auto', icon: 'bot', label: 'Automations', on: 'On', off: 'Off', tone: '#16a34a' },
    { key: 'online', icon: 'wifi', label: 'Availability', on: 'Open to work', off: 'Busy', tone: '#2563eb' },
    { key: 'secure', icon: 'fingerprint', label: 'Secure build', on: 'Enabled', off: 'Off', tone: '#0891b2' },
  ]
  return (
    <div className="widget cc glass" role="group" aria-label="Control center">
      {items.map(it => (
        <button
          key={it.key}
          className={`toggle ${state[it.key] ? 'on' : ''}`}
          style={{ ['--tone' as string]: it.tone }}
          aria-pressed={state[it.key]}
          onClick={() => setState(s => ({ ...s, [it.key]: !s[it.key] }))}
        >
          <span className="dot"><MIcon name={it.icon} size={20} /></span>
          <span className="tl"><b>{it.label}</b><small>{state[it.key] ? it.on : it.off}</small></span>
        </button>
      ))}
    </div>
  )
}

function Hero() {
  const { time, hour } = useClock()
  const greet = hour < 12 ? 'Good morning' : hour < 17 ? 'Good afternoon' : 'Good evening'
  return (
    <section id="home" className="hero">
      <aside className="rail glass" aria-label="Quick links">
        <a href="#about" className="rail-aa" aria-label="About">Aa</a>
        <a href="#stack" aria-label="AI stack"><MIcon name="ai" size={24} /></a>
        <a href="#work" aria-label="Work"><MIcon name="bot" size={24} /></a>
        <a href="#process" aria-label="Process"><MIcon name="fingerprint" size={24} /></a>
        <a href="#contact" aria-label="Contact"><MIcon name="bell" size={22} /></a>
        <span className="rail-line" />
      </aside>

      <div className="stage glass">
        <div className="stage-top">
          <div className="mini-profile">
            <img src={`${BASE}img/avatar-square.webp`} alt="" width="64" height="64" />
            <div>
              <b>{profile.name}</b>
              <span><i className="pulse" /> New post · @AIwithRakshith</span>
            </div>
          </div>
          <div className="dots" aria-hidden="true"><i /><i /><i /></div>
        </div>

        <div className="portfolio-word" aria-hidden="true">Portfolio</div>

        <div className="disciplines" role="group" aria-label="Disciplines">
          {profile.disciplines.map(d => <span key={d}>{d}</span>)}
        </div>

        <img className="avatar" src={`${BASE}img/avatar-cutout.webp`} alt="Illustrated avatar of Rakshith" width="812" height="1200" />

        <div className="title-block">
          <h1 className="chrome">RAKSHITH</h1>
          <p className="hello">{profile.role}</p>
          <p className="lede">{profile.tagline}</p>
          <p className="loc"><span aria-hidden="true">📍</span> {profile.location}</p>
          <div className="hero-ctas">
            <a className="btn primary" href="#work">See my work</a>
            <a className="btn ghost" href="#stack">My AI stack</a>
          </div>
        </div>

        <div className="select-pop" aria-hidden="true">
          <div className="sp-menu"><span>Select</span><span>Select All</span><span>Paste</span></div>
          <div className="sp-word">FOUNDER<i className="h l" /><i className="h r" /></div>
        </div>
      </div>

      <div className="side">
        <div className="widget status glass" role="group" aria-label="Status">
          <span className="sig" aria-hidden="true"><i /><i /><i /><i /></span>
          <MIcon name="wifi" size={18} />
          <span className="clock">{time} IST</span>
          <span className="batt" aria-hidden="true"><i /></span>
        </div>
        <div className="widget weather glass">
          <MIcon name="night" size={54} />
          <div><b>{greet}</b><small>Hassan &amp; Bengaluru</small></div>
        </div>
        <ControlCenter />
        <a className="widget now glass" href="#work">
          <span className="now-top"><span>NOW BUILDING</span><span className="live"><i className="pulse" /> Launching soon</span></span>
          <b>CONTENTBRISK</b>
          <span className="bar" aria-hidden="true"><i /></span>
          <small>Content management for creators and brands</small>
        </a>
      </div>

      <div className="hero-band glass" aria-hidden="true">
        <div className="marquee"><span>BUILD · AUTOMATE · DESIGN · TEACH · REPEAT · </span><span>BUILD · AUTOMATE · DESIGN · TEACH · REPEAT · </span></div>
      </div>
    </section>
  )
}

function About() {
  return (
    <section id="about" className="section about">
      <div className="about-card glass reveal">
        <div className="tag">About me</div>
        <h2 className="serif">AI Generalist.<br /><em>Founder.</em></h2>
        <ul className="facts">{profile.about.map((p, i) => <li key={i}>{p}</li>)}</ul>
      </div>
      <div className="intro-card glass reveal">
        <div className="intro-head"><span className="pill">FOUNDER</span><h3>Introduce<br />myself</h3></div>
        <div className="intro-body">
          <div className="photo-frame">
            <img src={`${BASE}img/avatar.webp`} alt="Illustrated portrait of Rakshith" width="600" height="800" loading="lazy" />
            <div className="cam-modes" aria-hidden="true"><span>SLO-MO</span><span>VIDEO</span><b>PHOTO</b><span>PORTRAIT</span></div>
          </div>
          <div className="stat-grid">
            {profile.stats.map(st => (
              <div className="stat" key={st.label}><b><CountUp to={st.value} decimals={st.decimals} suffix={st.suffix} /></b><span>{st.label}</span></div>
            ))}
          </div>
        </div>
      </div>
    </section>
  )
}

function Work() {
  return (
    <section id="work" className="section">
      <header className="sec-head reveal">
        <span className="tag">What I work on</span>
        <h2 className="display">What I <em className="serif">do</em></h2>
      </header>
      <div className="area-grid">
        {areas.map((a, i) => (
          <article key={a.title} className="area glass reveal" style={{ ['--accent' as string]: a.accent, transitionDelay: `${i * 60}ms` }}>
            <span className="area-icon"><MIcon name={a.icon} size={24} /></span>
            <h3>{a.title}</h3>
            <p>{a.text}</p>
            <span className="wc-glow" aria-hidden="true" />
          </article>
        ))}
      </div>

      <header className="sec-head reveal products-head">
        <span className="tag">My products</span>
        <h2 className="display">Built <em className="serif">by me</em></h2>
      </header>
      <div className="work-grid two">
        {products.map((p, i) => (
          <article key={p.name} className="work-card glass reveal" style={{ ['--accent' as string]: p.accent, transitionDelay: `${i * 80}ms` }}>
            <div className="wc-top">
              <span className="wc-kind">{p.kind}</span>
              <span className="wc-status"><i style={{ background: '#facc15' }} />{p.status}</span>
            </div>
            <h3>{p.name}</h3>
            <p>{p.blurb}</p>
            <span className="wc-glow" aria-hidden="true" />
          </article>
        ))}
      </div>
    </section>
  )
}

function Process() {
  return (
    <section id="process" className="section">
      <header className="sec-head reveal">
        <span className="tag">How I work</span>
        <h2 className="display">Stages of <em className="serif">work</em></h2>
      </header>
      <ol className="process">
        {process.map(s => (
          <li key={s.n} className="glass reveal">
            <span className="pn">{s.n}</span>
            <div><h3>{s.title}</h3><p>{s.text}</p></div>
          </li>
        ))}
      </ol>
    </section>
  )
}

/* An entry of tools.json needs a name, a domain and a category (the logo and background are optional); anything else would
   throw while the Stack section renders (`null.c`, `undefined.toLowerCase()`) and blank the whole page. */
function isTool(t: unknown): t is Tool {
  if (typeof t !== 'object' || t === null) return false
  const o = t as Record<string, unknown>
  return typeof o.n === 'string' && typeof o.d === 'string' && typeof o.c === 'string'
    && (o.l === undefined || typeof o.l === 'string') && (o.b === undefined || typeof o.b === 'string')
}

type ToolsStatus = 'loading' | 'ready' | 'failed'
const NO_TOOLS_TEXT: Record<ToolsStatus, string> = {
  loading: 'Loading tools…',
  failed: 'The tools list could not be loaded. Please reload the page.',
  ready: 'There are no tools to show.',
}

/* Loads public/data/tools.json. `status` is 'failed' when the request errors, the status is not 2xx or the file is not a list,
   and 'ready' once a list has arrived (even an empty one), so the Stack section never shows "Loading tools…" forever.
   Entries that are not tools (see isTool) are skipped. */
function useTools() {
  const [tools, setTools] = useState<Tool[]>([])
  const [status, setStatus] = useState<ToolsStatus>('loading')
  useEffect(() => {
    let alive = true
    fetch(`${BASE}data/tools.json`)
      .then(r => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json() })
      .then((d: unknown) => {
        if (!Array.isArray(d)) throw new Error('tools.json is not a list')
        if (alive) { setTools(d.filter(isTool)); setStatus('ready') }
      })
      .catch(() => { if (alive) setStatus('failed') })
    return () => { alive = false }
  }, [])
  return { tools, status }
}

/* On a phone the category buttons are one row that scrolls sideways. Moving focus to a button that sticks out of that row only
   scrolls it into view if none of it is visible (Chromium), so a button could be focused with just its first letters showing and
   its focus ring cut off. With the keyboard, a button that sticks out is brought in, to the row's left edge: that is where the
   row's scroll snapping (scroll-snap-align: start) would put it, so the snapping does not move it back out. */
function showWholeButton(e: FocusEvent<HTMLButtonElement>) {
  const button = e.currentTarget
  const row = button.parentElement
  // Not for a click or tap: the button would slide out from under the pointer before the click lands on it
  if (!row || !button.matches(':focus-visible')) return
  const buttonBox = button.getBoundingClientRect()
  const rowBox = row.getBoundingClientRect()
  if (buttonBox.left < rowBox.left || buttonBox.right > rowBox.right) button.scrollIntoView({ block: 'nearest', inline: 'start' })
}

function Stack() {
  const { tools, status } = useTools()
  const [q, setQ] = useState('')
  const [cat, setCat] = useState('All')
  // The search and category bar sticks under the nav while the tools scroll beneath it, and its height depends on how the
  // category buttons wrap. When the keyboard moves focus to a tool above the bar's bottom edge (Shift+Tab up the grid), the browser
  // scrolls the tool only as far as the page's scroll-padding, which leaves it behind the bar. A scroll margin the height of the
  // bar keeps a focused tool clear of it.
  const controlsRef = useRef<HTMLDivElement>(null)
  const [controlsH, setControlsH] = useState(0)
  useEffect(() => {
    const el = controlsRef.current
    if (!el) return
    const ro = new ResizeObserver(() => setControlsH(el.offsetHeight))
    ro.observe(el)
    return () => ro.disconnect()
  }, [])
  const cats = useMemo(() => ['All', ...Array.from(new Set(tools.map(t => t.c)))], [tools])
  const shown = tools.filter(t => (cat === 'All' || t.c === cat) && t.n.toLowerCase().includes(q.trim().toLowerCase()))
  const noMatch = `No tools match “${q}”.`
  // What a screen reader is told about a search or category filter; empty while neither is in use or the list is not there yet
  const searchStatus = tools.length === 0 || (!q.trim() && cat === 'All') ? ''
    : shown.length === 0 ? noMatch : `${shown.length} ${shown.length === 1 ? 'tool' : 'tools'} shown`
  return (
    <section id="stack" className="section">
      <header className="sec-head reveal">
        <span className="tag">My AI stack</span>
        <h2 className="display"><CountUp to={91} /> premium tools I <em className="serif">use</em></h2>
      </header>
      <div ref={controlsRef} className="stack-controls glass">
        <label className="search">
          <span className="sr">Search tools</span>
          <input type="search" placeholder="Search tools…" value={q} onChange={e => setQ(e.target.value)} />
        </label>
        <div className="cats" role="group" aria-label="Categories">
          {cats.map(c => (
            <button key={c} aria-pressed={cat === c} className={cat === c ? 'on' : ''} onFocus={showWholeButton} onClick={() => setCat(c)}>
              {c} <small>{c === 'All' ? tools.length : tools.filter(t => t.c === c).length}</small>
            </button>
          ))}
        </div>
      </div>
      <ul className="tool-grid">
        {shown.map(t => (
          <li key={t.n}>
            <a href={`https://${t.d}`} target="_blank" rel="noopener noreferrer" className="tool glass" style={{ scrollMarginTop: controlsH + 16 }}>
              <span className="tool-logo" style={t.b ? { background: t.b } : undefined}>
                {t.l ? <img src={t.l} alt="" loading="lazy" width="36" height="36" /> : <b>{t.n[0]}</b>}
              </span>
              <span className="tool-name">{t.n}</span>
              <span className="tool-cat">{t.c}</span>
            </a>
          </li>
        ))}
      </ul>
      {tools.length === 0 && <p className="empty" role="status">{NO_TOOLS_TEXT[status]}</p>}
      {tools.length > 0 && shown.length === 0 && <p className="empty" aria-hidden="true">{noMatch}</p>}
      {/* Always in the page, so that a change of its text is announced: a live region added only when needed can be missed */}
      <p className="sr" role="status">{searchStatus}</p>
      <p className="fine">All logos and names are trademarks of their respective owners.</p>
    </section>
  )
}

function Contact() {
  const links = [
    ...profile.socials,
    { label: 'GitHub', url: profile.github },
    ...(profile.email ? [{ label: profile.email, url: `mailto:${profile.email}` }] : []),
  ]
  return (
    <section id="contact" className="section">
      <div className="collab glass reveal">
        <div>
          <span className="tag">Collaboration</span>
          <h2 className="serif big">Let's build<br /><em>together.</em></h2>
          <p>Need an AI automation, a calling agent, an app or AI content for your business? Tell me what you're working on.</p>
          <ul className="links">
            {links.map(l => <li key={l.label}><a href={l.url} target="_blank" rel="noopener noreferrer">{l.label}<span aria-hidden="true">{'\u00a0'}↗</span></a></li>)}
          </ul>
        </div>
        <img className="collab-avatar" src={`${BASE}img/avatar-square.webp`} alt="" width="320" height="320" loading="lazy" />
      </div>
      <footer className="foot glass">
        <span className="fp"><MIcon name="fingerprint" size={26} /></span>
        <p>{profile.motto.toUpperCase()}</p>
        <span className="copy">© {THIS_YEAR} {profile.name} · MyDesignNexus</span>
      </footer>
    </section>
  )
}

/* Jump to #section links (e.g. from the README) once the page has rendered */
function useHashJump() {
  useEffect(() => {
    let id = window.location.hash.slice(1)
    // A hash that is not valid percent-encoding ("#%") makes decodeURIComponent throw, and the error in this effect
    // unmounted the whole page (blank screen). Look the id up as typed instead.
    try { id = decodeURIComponent(id) } catch { /* use the hash as it is */ }
    if (!id) return
    const t = window.setTimeout(() => document.getElementById(id)?.scrollIntoView({ behavior: 'auto', block: 'start' }), 60)
    return () => window.clearTimeout(t)
  }, [])
}

export default function App() {
  useReveal()
  useHashJump()
  return (
    <>
      <a className="skip" href="#main">Skip to content</a>
      <div className="bg" aria-hidden="true" />
      <Nav />
      <main id="main" tabIndex={-1}>
        <Hero />
        <About />
        <Work />
        <Process />
        <Stack />
        <Contact />
      </main>
    </>
  )
}
