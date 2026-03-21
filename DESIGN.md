# Design System Strategy: High-End Editorial

## 1. Overview & Creative North Star
The Creative North Star for this design system is **"The Digital Atelier."** 

We are not building a generic utility; we are crafting a digital heirloom. This system moves away from the "app-like" rigidity of standard SaaS platforms and embraces the expansive, intentional layouts of high-end editorial magazines and bespoke wedding stationery. 

To achieve this, we leverage **intentional asymmetry** and **tonal layering**. Elements should feel as though they are laid out on a physical desk—overlapping slightly, with generous breathing room and a tactile quality. We break the "template" look by using exaggerated typographic scales and avoiding the standard 12-column grid in favor of "white-space-as-structure."

---

## 2. Colors: Tonal Depth & The "No-Line" Rule
The palette is rooted in `surface` (#faf9f4), a warm ivory that mimics heavy-stock paper. Our goal is to create depth through color, not decoration.

### The "No-Line" Rule
Standard 1px solid borders are strictly prohibited for sectioning. They create visual "noise" that contradicts the premium feel. Instead, define boundaries through:
- **Background Color Shifts:** Transition from `surface` to `surface-container-low` (#f5f4ef) to denote a new section.
- **Tonal Transitions:** Use a `surface-container` (#efeee9) block to house a group of elements on a `surface` page.

### Surface Hierarchy & Nesting
Treat the UI as a series of physical layers. Use the Material tiers to create a "nested" experience:
- **Base Level:** `surface` (#faf9f4) for the main canvas.
- **Inset Content:** `surface-container-low` (#f5f4ef) for secondary modules.
- **Elevated Items:** `surface-container-lowest` (#ffffff) for primary cards or "floating" stationery pieces.

### The "Glass & Gradient" Rule
To add "soul," use subtle gradients on primary CTAs—blending `primary` (#5b5c5c) into `primary-container` (#737575). For floating navigation or modals, employ **Glassmorphism**: use `surface` at 80% opacity with a `20px` backdrop-blur to allow the sage and charcoal tones to bleed through softly.

---

## 3. Typography: The Editorial Voice
Typography is the primary vehicle for the "Modern Heirloom" atmosphere. We pair the authoritative elegance of a high-contrast serif with the modern clarity of a geometric sans.

- **Display & Headlines (Noto Serif):** Use `display-lg` (3.5rem) and `headline-lg` (2rem) to create moments of "Editorial Impact." These should be used sparingly, often center-aligned or intentionally offset to create an asymmetrical focal point.
- **Body & Labels (Inter):** All functional text uses `body-md` (0.875rem) or `body-lg` (1rem). The geometric nature of Inter provides a professional, stable counterpoint to the romantic serif headings.
- **Tracking:** For `label-md` and `label-sm`, increase letter-spacing by `0.05rem` to mimic the airy feel of high-end brand marks.

---

## 4. Elevation & Depth: Tonal Layering
In this system, depth is felt, not seen. We avoid heavy drop shadows in favor of natural light physics.

- **The Layering Principle:** Instead of shadows, place a `surface-container-lowest` card (Pure White) on a `surface-container-low` background. The slight shift in hex code creates a "soft lift."
- **Ambient Shadows:** When a shadow is required (e.g., for a floating action button or a modal), use an ultra-diffused shadow: `blur: 40px`, `y: 10px`, `color: rgba(27, 28, 25, 0.06)`. This mimics ambient, indirect light.
- **The "Ghost Border" Fallback:** If a container requires a boundary (e.g., an input field), use the `outline-variant` token at **15% opacity**. A 100% opaque border is too aggressive for this aesthetic.
- **Soft, Organic Corners:** Use the `xl` (0.75rem) corner radius for large containers and `md` (0.375rem) for smaller elements like buttons. This provides a "softened edge" reminiscent of high-quality paper cutting.

---

## 5. Components: Refined Primitives

### Buttons
- **Primary:** `primary` (#5b5c5c) background with `on-primary` (#ffffff) text. Use `xl` roundedness. No shadow; use a subtle scale-down (98%) on press.
- **Secondary (The Accent):** `secondary` (#546253) text with a `secondary-container` (#d7e7d3) background. This introduces the sage green accent in a sophisticated way.
- **Tertiary:** Pure text button using `primary` color with an underline that appears only on hover.

### Input Fields
- Avoid "box" inputs. Use a "Minimalist Ledger" style: a transparent background with only a bottom border using `outline-variant` at 20% opacity. Label sits in `label-md` (Inter) above the field.

### Cards & Lists
- **The "No-Divider" Rule:** Forbid the use of line dividers between list items. Use the **Spacing Scale** `3` (1rem) or `3.5` (1.2rem) to create separation through whitespace.
- **Nesting:** Place a list of items on a `surface-container-high` (#e9e8e3) background to group them logically.

### Signature Component: The "Stationery Module"
A specific card style for the wedding context. A `surface-container-lowest` (#ffffff) card with a `2px` "Ghost Border" and an asymmetrical `display-sm` heading that overlaps the top-left edge of the card.

---

## 6. Do's and Don'ts

### Do:
- **Use generous whitespace:** If you think there is enough space, add `1rem` more. Reference the `16` (5.5rem) and `20` (7rem) spacing tokens for section padding.
- **Align to an asymmetrical grid:** Use offset text blocks to create a sense of bespoke curation.
- **Prioritize "Warmth":** Always use the `surface` ivory rather than pure `#ffffff` for backgrounds.

### Don't:
- **Don't use pure black:** Use `on-surface` (#1b1c19) or `primary` (#5b5c5c) for text to keep the look "Deep Charcoal" rather than harsh digital black.
- **Don't use saturated colors:** Stick strictly to the muted sage green (`secondary`) for accents.
- **Don't use standard shadows:** Never use default CSS shadows (e.g., `0 2px 4px rgba(0,0,0,0.5)`). They will break the "Physical Stationery" illusion.