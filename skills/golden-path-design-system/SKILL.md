---
name: "golden-path-design-system"
description: "UI component patterns, accessibility, responsive architecture — branding tokens passed per-client."
---

# Golden Path Design System

> UI component patterns, accessibility standards, responsive architecture, and motion guidelines for Golden Path SEO client websites. Brand-specific tokens (colors, fonts, logo) are passed per-client from Piggy's business data — this skill defines the structural and UX patterns only.

---

## 🏗️ Architecture & Philosophy

- **Mobile-first**: All components start single-column, expand via `md:` / `lg:` breakpoints
- **Semantic HTML**: Sections, nav, main, footer — no div soup
- **Progressive enhancement**: Works without JS, animates with it
- **Consistency over creativity**: Every client site follows the same component hierarchy, just with different brand tokens

---

## 🎨 Brand Tokens (Per-Client Input)

These values are passed per-client and mapped to CSS custom properties:

```css
:root {
  --color-primary:       /* Primary brand color — CTAs, links, key accents */
  --color-primary-dark:  /* Hover/active states */
  --color-accent:        /* Secondary accent — gradient components, highlights */
  --color-accent-light:  /* Lighter accent — backgrounds, soft highlights */
  
  --font-heading:        /* Heading font family (e.g., 'Montserrat', sans-serif) */
  --font-body:           /* Body font family (e.g., 'Open Sans', sans-serif) */
  
  --radius-card:         /* Default card border-radius */
  --radius-button:       /* Button border-radius */
  --radius-input:        /* Input border-radius */
}
```

**In Tailwind CSS**, these are mapped via `tailwind.config.js`:

```js
// tailwind.config.js — per-client build
colors: {
  primary:        'var(--color-primary)',
  primaryDark:    'var(--color-primary-dark)',
  accent:         'var(--color-accent)',
  accentLight:    'var(--color-accent-light)',
}
```

**The skill loads these values, not hardcodes them.** The business data file from Piggy contains the brand tokens; Walter reads them at build time.

### Contrast Requirement
No matter the brand color: primary must pass WCAG AA contrast ratio (4.5:1) on white for body text, or be used for large text (≥18pt bold / ≥24pt) only. Walter should check this. If the brand color fails — use it for decorative/button elements only, never for body content.

---

## 🧩 Component Patterns

### 1. Section Wrapper
Every page section uses this pattern:

```tsx
<section className="relative py-16 md:py-24">
  <div className="container mx-auto max-w-6xl px-4">
    {children}
  </div>
</section>
```

Optional background: alternate between white and a light accent variant (`bg-accentLight/20` or a warm neutral).

### 2. Section Heading
```tsx
<div className="text-center max-w-3xl mx-auto mb-12 md:mb-16">
  <h2 className="font-heading text-3xl md:text-4xl font-bold mb-4">
    {title}
  </h2>
  <p className="text-lg text-gray-600 leading-relaxed">
    {subtitle}
  </p>
</div>
```

### 3. Primary Button
```tsx
<button className="bg-primary text-white font-heading font-bold text-lg px-8 py-4 rounded-[var(--radius-button)] transition-all duration-300 shadow-lg hover:shadow-xl hover:opacity-90 hover:-translate-y-0.5 active:translate-y-0">
  {label}
</button>
```

### 4. Outline Button
```tsx
<button className="border-2 border-primary text-primary hover:bg-primary hover:text-white font-heading font-bold text-lg px-8 py-3 rounded-[var(--radius-button)] transition-all duration-300">
  {label}
</button>
```

### 5. Service / Feature Card
```tsx
<div className="bg-white rounded-[var(--radius-card)] p-6 md:p-8 shadow-sm hover:shadow-md transition-shadow duration-300">
  <div className="w-12 h-12 bg-gradient-to-br from-accentLight to-primary rounded-lg flex items-center justify-center mb-4">
    <Icon className="w-6 h-6 text-white" />
  </div>
  <h3 className="font-heading text-xl font-bold mb-3">{title}</h3>
  <p className="text-gray-600 leading-relaxed">{description}</p>
</div>
```

### 6. Form Field
```tsx
<div>
  <label className="block text-sm font-medium text-gray-700 mb-1.5">{label}</label>
  <input
    type={type}
    placeholder={placeholder}
    className="w-full px-4 py-3 border border-gray-200 rounded-[var(--radius-input)] text-gray-700 focus:outline-none focus:ring-2 focus:ring-primary/30 focus:border-primary transition-all"
    required
  />
</div>
```

### 7. Testimonial / Trust Block
```tsx
<div className="bg-white rounded-[var(--radius-card)] p-8 shadow-sm">
  <p className="text-gray-600 italic mb-6 leading-relaxed">"{quote}"</p>
  <div className="flex items-center gap-3">
    <div className="w-12 h-12 bg-gradient-to-br from-accentLight to-primary rounded-full flex items-center justify-center text-white font-heading font-bold">
      {initials}
    </div>
    <div>
      <p className="font-heading font-semibold text-gray-900">{name}</p>
      <p className="text-sm text-gray-500">{title}</p>
    </div>
  </div>
</div>
```

### 8. Footer
```tsx
<footer className="bg-gradient-to-r from-accentLight via-primary to-primaryDark text-white py-12 md:py-16">
  <div className="container mx-auto max-w-6xl px-4">
    <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
      {/* Brand column */}
      <div>
        <h3 className="font-heading text-xl font-bold mb-4">{businessName}</h3>
        <p className="text-white/80 text-sm leading-relaxed">{description}</p>
      </div>
      {/* Links */}
      <div>
        <h4 className="font-heading font-semibold mb-4">Quick Links</h4>
        <ul className="space-y-2 text-sm text-white/80">
          {links.map(l => <li key={l.href}><a href={l.href} className="hover:text-white transition-colors">{l.label}</a></li>)}
        </ul>
      </div>
      {/* Contact */}
      <div>
        <h4 className="font-heading font-semibold mb-4">Contact</h4>
        <ul className="space-y-2 text-sm text-white/80">
          <li>{address}</li>
          <li>{phone}</li>
          <li>{email}</li>
        </ul>
      </div>
    </div>
    <div className="border-t border-white/20 mt-8 pt-8 text-center text-sm text-white/60">
      &copy; {year} {businessName}. All rights reserved.
    </div>
  </div>
</footer>
```

### 9. Navbar (Sticky)
```tsx
<header className="fixed top-0 left-0 right-0 z-50 bg-white/90 backdrop-blur-sm border-b border-gray-100">
  <nav className="container mx-auto max-w-6xl px-4 h-16 flex items-center justify-between">
    <a href="/" className="font-heading text-xl font-bold text-primary">{logoText}</a>
    
    {/* Desktop nav */}
    <ul className="hidden md:flex items-center gap-8">
      {navItems.map(item => (
        <li key={item.href}>
          <a href={item.href} className="text-gray-600 hover:text-primary transition-colors font-medium">{item.label}</a>
        </li>
      ))}
      <li><a href="#contact" className="bg-primary text-white px-6 py-2.5 rounded-[var(--radius-button)] font-heading font-bold text-sm hover:opacity-90 transition-opacity">Get Started</a></li>
    </ul>
    
    {/* Mobile hamburger */}
    <button className="md:hidden p-2" aria-label="Toggle menu" onClick={toggleMenu}>
      <Menu className="w-6 h-6" />
    </button>
  </nav>
  
  {/* Mobile menu panel */}
  {isOpen && (
    <div className="md:hidden bg-white border-t border-gray-100 px-4 py-6">
      <ul className="flex flex-col gap-4">
        {navItems.map(item => (
          <li key={item.href}><a href={item.href} className="text-gray-600 hover:text-primary transition-colors text-lg font-medium">{item.label}</a></li>
        ))}
        <li><a href="#contact" className="bg-primary text-white px-6 py-3 rounded-[var(--radius-button)] font-heading font-bold text-center block">Get Started</a></li>
      </ul>
    </div>
  )}
</header>
```

---

## ♿ Accessibility Standards

Every component must pass these:

- **Focus rings**: All interactive elements → `focus:outline-none focus:ring-2 focus:ring-primary/50`
- **Skip link**: First child of `<body>`:
  ```tsx
  <a href="#main-content" className="sr-only focus:not-sr-only focus:absolute focus:top-4 focus:left-4 focus:z-50 focus:bg-primary focus:text-white focus:px-4 focus:py-2 focus:rounded">
    Skip to main content
  </a>
  ```
- **Form labels**: Every `<input>` must have a `<label>`. Placeholders alone are not labels.
- **Alt text**: Every `<img>` must have descriptive `alt` text
- **Semantic HTML**: `main#main-content`, `nav`, `section`, `header`, `footer`
- **Reduced motion**:
  ```tsx
  import { useReducedMotion } from 'framer-motion';
  const prefersReduced = useReducedMotion();
  const variants = prefersReduced ? { hidden: {}, visible: {} } : { hidden: { opacity: 0, y: 20 }, visible: { opacity: 1, y: 0 } };
  ```

---

## 📱 Responsive Grid Patterns

| Use Case | Grid Template |
|----------|--------------|
| 3 items (services) | `grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 md:gap-8` |
| 2 col content+image | `grid grid-cols-1 lg:grid-cols-2 gap-8 lg:gap-12 items-center` |
| Stats / numbers | `grid grid-cols-2 md:grid-cols-4 gap-6` |
| Testimonials | `grid grid-cols-1 md:grid-cols-2 gap-6 md:gap-8` |
| 4 items | `grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6` |

---

## ⚡ Motion Guidelines (Framer Motion)

- **Scroll trigger**: `whileInView="visible"` with `viewport={{ once: true, margin: "-80px" }}`
- **Stagger children**: `staggerChildren: 0.1` on parent container
- **Duration**: Keep it snappy — `duration: 0.4` to `duration: 0.5`
- **Easing**: Default CSS ease `[0.25, 0.1, 0.25, 1]`
- **Respect reduced motion** (see accessibility section)
- **Don't animate everything** — hero and section headings only. Too much motion is distracting.

---

## 📄 Standard Page Hierarchy

Every client site follows this structure on the home page:

```
Navbar (sticky, transparent → solid on scroll)
Hero (full-viewport, gradient or image background)
Services/Products (3-column card grid)
About/Process (2-column content)
Trust/Testimonials (testimonial cards)
CTA Banner (full-width, brand gradient)
Contact Form (form + business info)
Footer (gradient, 3-column)
```

---

## 🚫 Anti-Patterns

- **Don't** hardcode brand colors in component code — use CSS variables or Tailwind theme tokens
- **Don't** use heading font for body text
- **Don't** stack more than 4 cards per row
- **Don't** use default Tailwind gray palette when warm neutrals fit local business branding
- **Don't** exceed `px-4` horizontal padding on mobile
- **Don't** nest gradient backgrounds
- **Don't** animate the same element more than once (use `viewport={{ once: true }}`)
- **Don't** use spring physics for basic UI — CSS ease is smoother and more performant
