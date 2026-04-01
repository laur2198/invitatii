# Design System: Editorial Botanical Elegance

## 1. Overview & Creative North Star
The Creative North Star for this design system is **"The Living Archive."** 

Unlike standard digital platforms that rely on rigid, symmetrical grids and heavy borders, this system treats the screen as a bespoke botanical journal. It is an intentional, curated space where high-end editorial layouts meet organic breathability. We move beyond the "template" look by utilizing massive negative space, intentional asymmetry, and elements that "bleed" or overlap to create a sense of tactile heritage. Every interaction should feel like turning the page of a rare, cloth-bound book.

---

## 2. Colors & Surface Architecture
The palette is rooted in deep silvan tones and warm, aged paper. 

### The "No-Line" Rule
**Explicit Instruction:** You are prohibited from using 1px solid borders for sectioning. Structural boundaries must be defined exclusively through background color shifts or the deliberate use of negative space. 
*   *Implementation:* To separate a hero section from a gallery, transition from `surface` (#FBF9F4) to `surface-container-low` (#F5F3EE).

### Surface Hierarchy & Nesting
Treat the UI as a series of physical layers—stacked sheets of fine parchment. Use the surface-container tiers to define importance:
*   **Base:** `surface` (#FBF9F4) for the widest layout areas.
*   **Secondary Zones:** `surface-container-low` (#F5F3EE) for subtle sectioning.
*   **Interactive Focus:** `surface-container-highest` (#E4E2DD) for nested elements like sidebar modules or detail cards.

### Signature Textures & Glassmorphism
To avoid a flat "digital" feel, use **Glassmorphism** for floating overlays (e.g., navigation bars or modal headers). Use `surface` colors at 85% opacity with a `20px` backdrop-blur. 
For primary CTAs or high-impact backgrounds, apply a subtle linear gradient from `primary` (#03150A) to `primary_container` (#172A1E) at a 145-degree angle to provide a velvet-like depth.

---

## 3. Typography
The typographic soul of the system lies in the tension between the heritage of Noto Serif and the modern precision of Plus Jakarta Sans.

*   **Display & Headlines (Noto Serif):** These are your "Editorial Statements." Use `display-lg` and `headline-lg` with generous tracking (letter-spacing) for titles. They should feel authoritative and high-contrast.
*   **Body & Titles (Plus Jakarta Sans):** For functional data, navigation, and long-form reading. This sans-serif provides a clean, modern counterpoint to the serif’s tradition.
*   **Labels (Plus Jakarta Sans):** Use `label-sm` in all-caps with `0.05rem` letter-spacing for metadata or botanical classifications to mimic archival tagging.

---

## 4. Elevation & Depth
Traditional drop shadows are replaced by **Tonal Layering** and **Ambient Light.**

*   **The Layering Principle:** Depth is achieved by stacking. A card using `surface_container_lowest` (#FFFFFF) placed on a `surface_container` (#F0EEE9) background creates a natural "lift" without a single shadow pixel.
*   **Ambient Shadows:** If a floating element (like a mobile FAB or a dropdown) requires a shadow, use a "Tinted Diffusion":
    *   *Values:* `0px 20px 40px` blur.
    *   *Color:* `on_surface` (#1B1C19) at 5% opacity. Never use pure black or grey.
*   **The "Ghost Border" Fallback:** If a container absolutely requires a boundary for accessibility, use the `outline_variant` token at **15% opacity**. It should be felt, not seen.

---

## 5. Components

### Buttons
*   **Primary:** Background: `primary_container` (#172A1E); Text: `on_primary` (#FFFFFF). 8px corner radius.
*   **Secondary:** Background: `secondary_fixed` (#DAE8BE); Text: `on_secondary_fixed` (#141F05).
*   **Tertiary (Ghost):** No background. Text: `primary`. Use for low-emphasis actions like "Cancel" or "View Details."

### Cards & Lists
*   **Rule:** Forbid divider lines. 
*   **Execution:** Separate list items using `spacing-4` (1.4rem) of vertical white space. For cards, use an asymmetric layout where images overlap the card boundary by `-2.75rem` (spacing-8) to break the "box" feel.

### Input Fields
*   **Style:** Minimalist. No enclosing box. Use a `surface_variant` (#E4E2DD) bottom-only border (2px) that transforms into `primary` on focus.
*   **Error State:** Use `error` (#BA1A1A) for helper text and a subtle `error_container` wash behind the label.

### Signature Component: The "Archival Leaf"
A bespoke component for this platform—a decorative image container with an 8px radius on three corners and a `full` (9999px) radius on one corner, creating a leaf-like organic shape.

---

## 6. Do’s and Don’ts

### Do:
*   **Embrace Asymmetry:** Place a heading at the far left and the body text offset to the right grid columns.
*   **Use Massive White Space:** If you think there is enough white space, add 20% more. Space is a luxury brand attribute.
*   **Overlapping Elements:** Allow botanical illustrations or high-end photography to overlap text containers to create depth.

### Don’t:
*   **Don't Use 1px Borders:** Never use `#CCCCCC` or standard grey lines to separate content.
*   **Don't Use Standard Grids:** Avoid perfectly centered, 3-column "card-wall" layouts. Vary the widths and vertical offsets of columns.
*   **Don't Rush the User:** Avoid aggressive "Buy Now" flashes. Use the "Living Archive" philosophy—calm, intentional, and heritage-focused.