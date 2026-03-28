# Design System Documentation: The Editorial Conservatory

## 1. Overview & Creative North Star
**The Creative North Star: "The Editorial Conservatory"**

This design system is built to evoke the feeling of a high-end, bespoke botanical journal. We are moving away from the rigid, "boxed-in" nature of standard web layouts and moving toward a digital experience that feels curated, organic, and intentional. The "Editorial Conservatory" aesthetic relies on the tension between the structured precision of a planner (the "Conservatory") and the fluid, romantic nature of flora (the "Editorial").

To achieve this, we avoid generic grids. Instead, we embrace intentional asymmetry—overlapping images, text that breaks the container line, and a "breathable" hierarchy that uses massive white space as a structural element rather than a void. This is not just a website; it is an invitation to a premium event.

## 2. Colors: Tonal Depth & Organic Harmony
Our palette is rooted in the deep shadows of a forest floor and the lightness of aged parchment.

*   **Primary (#172A1E / #2D4033):** Used for authoritative moments—deep forest greens that provide weight and prestige.
*   **Secondary (#A3B18A / #566342):** The soft sage accent. Use this for moments of growth, interaction, and subtle highlights.
*   **Background (#FBF9F4):** A warm parchment that feels more tactile and expensive than pure white.

### The "No-Line" Rule
Standard UI relies on 1px borders to separate content. In this system, **borders are prohibited for sectioning.** Boundaries must be defined through:
1.  **Background Color Shifts:** Transitioning from `surface` (#FBF9F4) to `surface-container-low` (#F5F3EE) to define a new section.
2.  **Negative Space:** Using the Spacing Scale (specifically tokens `16` and `20`) to create "islands" of content.

### Surface Hierarchy & Nesting
Treat the UI as a physical desk. The `surface` is the tabletop. `surface-container-low` is a sheet of fine paper. `surface-container-highest` is a card placed on top.
*   **Layering:** Place `surface-container-lowest` cards on a `surface-container-low` section to create a soft, natural lift without shadows.

### The "Glass & Gradient" Rule
To add "soul," avoid flat blocks of color. 
*   **Gradients:** Use subtle linear gradients for CTAs, moving from `primary` (#172A1E) to `primary_container` (#2D4033). 
*   **Glassmorphism:** For floating navigation or overlays, use `surface` colors at 80% opacity with a `backdrop-filter: blur(12px)`. This allows the "botanical" imagery beneath to bleed through, softening the interface.

## 3. Typography: The Curated Voice
Our typography represents the duality of the brand: the romance of the event and the precision of the planning.

*   **Headings (Noto Serif):** High-contrast and elegant. `display-lg` should be used sparingly for "heroic" editorial moments. Ensure `headline` scales have tight tracking (-1% to -2%) to maintain a sophisticated, printed-press look.
*   **Body (Plus Jakarta Sans):** Modern and highly legible. This sans-serif provides the "structured" side of the Conservatory.
*   **Editorial Layouts:** Always pair a `display-sm` Noto Serif heading with a `label-md` Plus Jakarta Sans sub-header in all-caps with increased letter-spacing (0.1rem). This is our signature "Editorial Pair."

## 4. Elevation & Depth: Atmospheric Layering
We do not use "drop shadows" in the traditional sense. We use **Tonal Layering** to convey hierarchy.

*   **The Layering Principle:** Depth is achieved by stacking `surface-container` tiers. An object is "higher" if it is lighter or more neutral against a darker or more saturated background.
*   **Ambient Shadows:** If a floating element (like a modal) requires a shadow, it must be an **Ambient Shadow**:
    *   Blur: 32px - 64px.
    *   Opacity: 4% - 6%.
    *   Color: Derived from `on_surface` (#1B1C19) but shifted toward the Forest Green primary to feel integrated with the environment.
*   **The "Ghost Border" Fallback:** If a container needs definition against a similar tone, use the `outline_variant` token at **15% opacity**. This "Ghost Border" provides a whisper of structure without the "template" feel of a solid line.

## 5. Components

### Buttons
*   **Primary:** Background: `primary` (#172A1E); Text: `on_primary` (#FFFFFF). 8px (`DEFAULT`) corner radius. High-end editorial feel requires a slightly wider horizontal padding (use spacing `5` for sides, `2.5` for top/bottom).
*   **Secondary:** Background: `secondary_container` (#D7E5BB); Text: `on_secondary_container` (#5A6745). No border.
*   **Tertiary:** Text only in `primary`. Underline with a 1px offset using `secondary` at 40% opacity.

### Cards & Lists
*   **Rule:** Forbid the use of divider lines. 
*   **Cards:** Use `surface-container-low` with 8px rounding. Use spacing `8` (2.75rem) as the internal padding to ensure the content "breathes."
*   **Lists:** Separate items using background shifts on hover (to `surface-container-high`) or simply via vertical white space (spacing `4`).

### Input Fields
*   **Style:** Minimalist. Background: `surface-container-low`. 
*   **Focus State:** The border transitions from "Ghost Border" to a solid `primary` green, but only at the bottom (2px weight), mimicking a signature line on a contract.

### New Signature Component: The "Feature Overlap"
*   An image set in a `surface-container` with an 8px radius, where the `headline-md` Noto Serif text overlaps the corner of the image by `spacing-4`. This breaks the grid and creates the "Editorial" feel.

## 6. Do's and Don'ts

### Do:
*   **Use Asymmetry:** Place a `display-lg` heading on the left and the body text shifted to the right-center of the grid.
*   **Embrace Large Spacing:** Use the `20` and `24` spacing tokens to separate major editorial sections.
*   **Tint Your Greys:** Every "neutral" should have a hint of the parchment cream or forest green. Pure greys are forbidden.

### Don't:
*   **Don't Use 1px Solid Borders:** It breaks the organic, premium flow. Use tonal shifts or ghost borders.
*   **Don't Over-Round:** Keep to the `DEFAULT` 8px. Going higher (like `xl` or `full`) makes the brand feel "bubbly" and "tech-focused" rather than "sophisticated" and "heritage-focused."
*   **Don't Crowd the Text:** If the serif typeface feels hard to read, add more line-height (use 1.5x minimum) rather than shrinking the font size.