# Style selector

A style is a set of decisions (type, colour, density, geometry, elevation,
motion, ornament), not a mood board. Choose it by fit to the product's job, then
translate it into tokens.

## Choose in order
1. **Constraints first:** product job, user and session length, data density,
   trust and consequence, platform, brand maturity, expected lifespan and
   accessibility floor. A style that fails any of these is out, however good it
   looks.
2. **One primary family** from the catalogue. Add at most one accent (a type
   face, an illustration language or a motion trait), never a second structural
   family.
3. **Check anti-fit** below. If the style needs low contrast, hides states, or
   fights tables and forms, pick another.
4. **Write the one-line direction** so the choice is reviewable.
5. **Translate to tokens** using the fingerprint and the precedence rule:
   project tokens win, companion skills own their mechanics.
6. **Test against the real content:** the densest screen, the longest label,
   the empty state, dark mode, the smallest viewport.

One-line direction examples:
- "Reading this as: operations dashboard for warehouse supervisors, enterprise
  data-dense with Swiss grid discipline, compact density, because they scan
  exceptions for a full shift."
- "Reading this as: iOS habit tracker for students, Apple HIG baseline with a
  warm humanist type accent, comfortable density, because speed and calm matter
  more than novelty."

## Fit by product type
Default and avoid entries use the family names below; the first default is the
safest starting point. Other cases: choose the family whose Best for line fits;
when two fit, prefer the one whose density and trust traits match the session.

| Product type | Default families | Avoid |
|---|---|---|
| Analytics, monitoring, ops | Clean product, Enterprise data-dense, Swiss / International, Data-dense terminal | Glassmorphism, Neumorphism / clay, Memphis / postmodern, Playful / toy |
| Admin, CRM, back-office | Clean product, Enterprise data-dense, Warm humanist, Material 3, Fluent 2 | Restrained high-end, Neo-brutalist, Retro / terminal |
| Fintech, money, trading | Swiss / International, Clean product, Enterprise data-dense, Restrained high-end | Playful / toy, Glassmorphism, Cyberpunk / dark neon |
| Health, clinical, regulated | Accessible public-sector, Warm humanist, Swiss / International, Clean product | Editorial, Neo-brutalist, Glassmorphism, Neumorphism / clay |
| Developer tools, consoles | Retro / terminal, Clean product, Enterprise data-dense, Swiss / International | Editorial, Bento / modular, Playful / toy |
| Consumer mobile app | Apple HIG baseline, Material 3, Clean product, Playful / toy, Warm humanist | Enterprise data-dense, Data-dense terminal |
| Marketplace, commerce | Clean product, Editorial, Restrained high-end, Warm humanist | Glassmorphism, Cyberpunk / dark neon |
| Education, learning | Warm humanist, Playful / toy, Editorial, Clean product | Enterprise data-dense, Data-dense terminal |
| Media, content, docs | Document / workspace minimal, Editorial, Swiss / International, Warm humanist | Data-dense terminal, Glassmorphism |
| Internal field tools | Industrial / utilitarian, Clean product, Accessible public-sector | Art Deco, Memphis / postmodern |
| Public sector | Accessible public-sector, Swiss / International, Warm humanist, Scandinavian / humanist modern | Art Deco, Y2K / retro-futurist |
| Luxury, premium | Restrained high-end, Editorial, Art Deco, Document / workspace minimal | Cyberpunk / dark neon, Neo-brutalist |
| Kids, family | Playful / toy, Warm humanist, Accessible public-sector | Enterprise data-dense, Brutalist / raw |
| Gaming | Cyberpunk / dark neon, Playful / toy, Neo-brutalist, Material 3 | Accessible public-sector, Document / workspace minimal |
| Social, community | Clean product, Warm humanist, Playful / toy, Apple HIG baseline, Material 3 | Enterprise data-dense, Brutalist / raw |
| Creative tools | Skeuomorphic / tactile, Document / workspace minimal, Industrial / utilitarian, Cyberpunk / dark neon | Enterprise data-dense, Accessible public-sector |
| Travel, booking | Warm humanist, Editorial, Clean product, Material 3 | Data-dense terminal, Brutalist / raw |
| Wellness, fitness | Warm humanist, Japanese minimal / emptiness, Apple HIG baseline, Playful / toy | Enterprise data-dense, Neo-brutalist |

## Style families

### Product baselines
- **Clean product (tailored SaaS).** Restrained neutral surfaces, one accent,
  quiet hierarchy, fast states, content first. Best for SaaS, admin, dashboards,
  fintech. Avoid when the brand needs a strong authorial voice.
- **Swiss / International.** Grid-led, neo-grotesque or humanist sans, strong
  alignment, asymmetric space, restrained palette, almost no decoration. Best
  for analytics, public services and editorial systems. Avoid dense playful
  consumer products.
- **Enterprise data-dense.** Compact rows, tabular numerals, dense controls,
  monochrome chrome plus semantic colour, minimal decoration. Best for expert
  consoles, back-office and operations. Avoid consumer or occasional-use tools.
- **Document / workspace minimal.** Calm canvas, strong typography, subtle
  borders, low chrome, search and command entry. Best for notes, docs,
  knowledge and planning tools. Avoid high-throughput operations.
- **Material 3.** Tonal colour roles, rounded geometry, elevation, Android
  navigation and type. Best for Android and cross-platform consumer apps. Avoid
  brand-breaking experiments and dense desktop tables.
- **Apple HIG baseline.** Clarity, direct manipulation, restrained translucency,
  SF-style type, tab bars and sheets. Best for iOS and Apple-first products.
  Avoid dense desktop dashboards; follow HIG for mobile surfaces.
- **Fluent 2.** Windows-native controls, restrained acrylic/mica, Segoe-aligned
  type, accessible focus. Best for Windows and Microsoft-adjacent products.
  Avoid iOS and consumer-lifestyle brands.
- **Bento / modular.** A grid of distinct modules with strong rhythm and clear
  grouping. Best for overview hubs and few-metric dashboards. Avoid many dense
  tables or long reading surfaces.
- **Accessible public-sector.** Plain language, high contrast, obvious focus,
  simple components, no decoration. Best for government, health and regulated
  services. Avoid brand-heavy or experimental UI.

### Expressive and brand-led
- **Restrained high-end.** Precise spacing, refined type, subtle depth and
  choreographed motion, restrained palette. Best for premium products and
  luxury. Avoid high-frequency admin work.
- **Editorial.** Serif or display type, long measure, generous whitespace,
  photography-led composition. Best for media, learning, docs, brand surfaces.
  Avoid dense dashboards and tables.
- **Neo-brutalist.** Raw borders, hard shadows, high-contrast type blocks,
  limited colour. Best for developer tools, culture, portfolios, bold consumer.
  Avoid health, finance and clinical contexts.
- **Brutalist / raw.** Utilitarian layout, system fonts, exposed structure,
  little polish. Best for opinionated tools and creative spaces. Avoid
  trust-heavy or mass-consumer surfaces.
- **Industrial / utilitarian.** Functional colour coding, neutral chrome,
  labelled controls and indicators, tactile feedback. Best for field tools,
  operations and hardware-adjacent products. Avoid when warmth is the point.
- **Retro / terminal.** Monospace, dark or paper palette, command-first,
  minimal decoration. Best for developer tools, ops and gaming-adjacent tools.
  Avoid mainstream consumer products.
- **Playful / toy.** Rounded geometry, saturated accents, expressive
  illustration and motion, large controls. Best for kids, education, social and
  lifestyle. Avoid money, health and admin.
- **Warm humanist.** Organic shapes, warm neutrals, friendly type, gentle
  illustration. Best for consumer, education, community and care-adjacent
  products. Avoid high-density data UI.
- **Glassmorphism.** Translucent surfaces, blur, luminous edges. Best for
  decorative shells, overlays and brand moments. Avoid dense UI, low-end
  devices and accessibility-critical screens.
- **Neumorphism / clay.** Soft extruded surfaces with low contrast. Best for
  niche playful controls. Avoid dashboards, forms and anything needing crisp
  states.
- **Skeuomorphic / tactile.** Physical metaphor, depth and material cues. Best
  for creative tools, music, notes and nostalgia. Avoid enterprise fleets.
- **Memphis / postmodern.** Bold geometric shapes, primary colour, asymmetry.
  Best for youth, culture and events. Avoid regulated or long-session tools.
- **Y2K / retro-futurist.** Chrome gradients, bitmap or pixel type, neon
  accents. Best for culture, gaming and creative brands. Avoid finance and
  health.
- **Cyberpunk / dark neon.** Dark surfaces, neon accents, grids and glows. Best
  for gaming, developer and event brands. Avoid unless long-session contrast is
  verified.
- **Art Deco.** Geometric ornament, high contrast, metallic accents. Best for
  luxury, hospitality and events. Avoid everyday admin.
- **Japanese minimal / emptiness.** Generous negative space, quiet type, craft
  detail, natural texture. Best for lifestyle, retail, wellness and calm tools.
  Avoid low contrast and data-dense screens.
- **Scandinavian / humanist modern.** Light neutrals, clean type, functional
  warmth. Best for public, commerce and workplace products. Watch for generic
  drift.
- **Data-dense terminal.** Multi-pane workspaces, colour-coded commands,
  command bar, fixed columns. Best for experts who live in the tool for hours.
  Avoid everyone else.

## Token fingerprints
Pick values that express the family, then check them against the floor.
- **Type:** geometric or neo-grotesque sans for product baselines; humanist sans
  for warmth; serif or display for editorial and luxury; monospace for terminal
  and data; weight contrast for hierarchy. Keep the body face readable at
  small sizes.
- **Colour:** restrained (tinted neutrals plus one accent), committed (one
  saturated colour carries the surface), full palette (3 to 4 named roles) or
  drenched. One semantic status set; never colour alone.
- **Geometry:** radius 0 to 4 for structural and Swiss; 6 to 10 for product
  baselines; 12 to 20 for friendly; pills for playful. Borders for structure,
  shadows for elevation.
- **Density:** compact (about 32 to 40px rows) for operators, comfortable (about
  44 to 64px rows) for occasional users; expose a density switch only if the
  product serves both.
- **Elevation:** flat borders for data-dense and public-sector; soft layered
  shadows for product baselines and high-end; translucency only where contrast
  survives.
- **Motion:** minimal and snappy for daily tools; springy for consumer; almost
  none for keyboard-heavy consoles; choreographed only for brand moments.
  Follow `animate`'s decision tables.
- **Ornament:** none for regulated and enterprise; illustration or texture for
  humanist, playful and editorial; patterns for culture and events.

## Anti-fit
- Glassmorphism on a dense dashboard, neumorphism on forms, neo-brutalism on a
  clinical portal, playful on payments, editorial measure on tables, Bloomberg
  density for consumers, high-end choreography on daily admin.
- The category reflex (fintech navy and gold, AI purple gradient, three equal
  feature cards, generic Inter on slate). Use the brief and the style family,
  not the category guess.
- Two structural families on one product; a new kit beside the project's
  library; a style that breaks contrast, focus, hit areas or reading order.
- Novelty that will date before the product's next release. Prefer a calm
  baseline with one distinctive trait over a trend with no longevity.

## Checklist
- [ ] Constraints written before style choice
- [ ] One primary family and at most one accent chosen; anti-fit checked
- [ ] One-line direction states product, users, family, density and reason
- [ ] Token fingerprint applied; existing tokens preserved; floor verified
- [ ] Real densest screen, long label, empty state, dark mode and small viewport tested

## Sources (accessed 2026-12-21)
The taxonomy is a synthesis of current product design systems and the design
canon sources; it is not a copy of any one system.
- Material Design 3: https://m3.material.io/
- Apple Human Interface Guidelines: https://developer.apple.com/design/human-interface-guidelines/
- Microsoft Fluent 2: https://fluent2.microsoft.design/design-principles ; https://fluent2.microsoft.design/components/web/react/
- IBM Carbon Design System: https://carbondesignsystem.com/
- Shopify Polaris: https://polaris-react.shopify.com/
- Atlassian Design System: https://atlassian.design/
- GOV.UK Design System: https://design-system.service.gov.uk/
- Classic and editorial references: see the `design-canon` references
  (`grid-and-layout.md`, `typography-and-literacy.md`, `color-interaction.md`,
  `information-design.md`, `interaction-and-usability.md`, `craft-and-material.md`).
