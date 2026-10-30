---
name: Morrowfield Payment Control
description: Evidence-led payment operations on warm paper and precise ink-board controls.
colors:
  paper: "oklch(97% 0.006 55)"
  paper-raised: "oklch(94.5% 0.007 55)"
  cotton: "oklch(99% 0.004 70)"
  ink: "oklch(21% 0.012 38)"
  ink-secondary: "oklch(31% 0.013 40)"
  muted: "oklch(45% 0.014 45)"
  rule: "oklch(84% 0.011 55)"
  board: "oklch(23% 0.012 40)"
  board-type: "oklch(96.5% 0.006 70)"
  coral: "oklch(70% 0.14 30)"
  coral-deep: "oklch(48% 0.17 29)"
  success: "oklch(48% 0.11 150)"
  warning: "oklch(46% 0.105 73)"
  danger: "oklch(46% 0.16 24)"
typography:
  display:
    fontFamily: "Avenir Next, Segoe UI, system-ui, sans-serif"
    fontSize: "1.7rem"
    fontWeight: 650
    lineHeight: 1.15
    letterSpacing: "-0.025em"
  title:
    fontFamily: "Avenir Next, Segoe UI, system-ui, sans-serif"
    fontSize: "1.35rem"
    fontWeight: 650
    lineHeight: 1.15
    letterSpacing: "-0.025em"
  body:
    fontFamily: "Avenir Next, Segoe UI, system-ui, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.55
  label:
    fontFamily: "Avenir Next, Segoe UI, system-ui, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 600
    lineHeight: 1.45
  data:
    fontFamily: "SFMono-Regular, Cascadia Code, Consolas, ui-monospace, monospace"
    fontSize: "0.875rem"
    fontWeight: 400
    lineHeight: 1.45
rounded:
  input: "0.375rem"
  card: "0.5rem"
  pill: "999px"
spacing:
  xs: "0.5rem"
  sm: "0.75rem"
  md: "1rem"
  lg: "1.5rem"
  xl: "2rem"
  xxl: "2.5rem"
components:
  button-primary:
    backgroundColor: "{colors.board}"
    textColor: "{colors.board-type}"
    typography: "{typography.label}"
    rounded: "{rounded.input}"
    padding: "0.625rem 1rem"
    height: "2.5rem"
  button-secondary:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    typography: "{typography.label}"
    rounded: "{rounded.input}"
    padding: "0.625rem 1rem"
    height: "2.5rem"
  field:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    typography: "{typography.body}"
    rounded: "{rounded.input}"
    padding: "0.625rem 0.75rem"
    height: "2.5rem"
  work-panel:
    backgroundColor: "{colors.cotton}"
    textColor: "{colors.ink}"
    rounded: "{rounded.card}"
    padding: "2rem"
---

# Design System: Morrowfield Payment Control

## Overview

**Creative North Star: "The Payment Custody Docket"**

Morrowfield is a dense internal operations desk, not a marketing dashboard. One payment remains visually identifiable from initiation through event delivery, journal posting, clearing, retry and resolution. Warm paper surfaces give records a physical custody logic; restrained ink controls keep authority and action unmistakable.

The world is calm but not anonymous. Coral appears as a precise settlement or focus mark rather than a broad brand wash. Tables, state marks, identifiers and ruled facts do the expressive work. The system rejects detached metric-card dashboards and decorative finance imagery.

**Key Characteristics:**

- Warm paper layers with one-pixel evidence rules
- Compact square controls and gently curved record surfaces
- Monospaced identifiers, amounts and event facts
- Semantic state marks that never depend on color alone
- One causal payment docket as the signature component

## Colors

The palette pairs quiet warm neutrals with scarce coral, then reserves green, amber and red for real state.

### Primary

- **Settlement Coral:** marks the active task, focus and proof accents. Its rarity keeps it meaningful.
- **Ink Board:** anchors primary actions and the product mark with high-contrast board type.

### Neutral

- **Cotton Sheet:** primary panel material.
- **Operations Paper:** field and navigation material.
- **Raised Paper:** page ground, secondary controls and quiet state fills.
- **Evidence Ink:** headings, values and decisive controls.
- **Muted Ledger Ink:** supporting copy and metadata.
- **Ruled Line:** separates custody facts without creating heavy boxes.

### Named Rules

**The Scarce Coral Rule.** Coral identifies focus or current custody. It does not fill large panels or decorate neutral information.

**The State Has a Name Rule.** Success, warning and danger always include text or an icon in addition to their semantic color.

## Typography

**Display Font:** Avenir Next, with Segoe UI and system sans-serif fallbacks  
**Body Font:** Avenir Next, with Segoe UI and system sans-serif fallbacks  
**Label/Mono Font:** SFMono-Regular, with Cascadia Code and Consolas fallbacks

**Character:** The UI face is direct and operational, using moderate weight rather than oversized spectacle. The data face creates stable visual columns for money, identifiers, attempts and timestamps.

### Hierarchy

- **Display** (650, 1.7rem, 1.15): screen-level task heading.
- **Title** (650, 1.35rem, 1.15): panel and evidence section heading.
- **Body** (400, 1rem, 1.55): instructions and explanations, normally no wider than 70 characters.
- **Label** (600, 0.875rem, 1.45): controls, navigation and field labels.
- **Data** (400, 0.875rem, 1.45): IDs, money, event attempts and compact evidence.

### Named Rules

**The Numbers Hold Still Rule.** Monetary and event evidence uses the monospaced stack with tabular numerals.

## Layout

The shell has a product mast, horizontally persistent task rail, one bounded work region and a compact footer. The content container tops out at 90rem. Primary screens use a two-column workbench only when both columns remain useful; below 60rem they stack into one reading order.

Spacing follows an 8px-root rhythm with 12px, 16px, 24px and 32px as common steps. At 40rem and below, forms become one column, panel headings stack, buttons become at least 48px high, evidence facts become vertical, and the task rail scrolls horizontally without widening the document.

## Elevation & Depth

Depth is structural and restrained. Cotton panels sit over raised paper with a one-pixel rule and a low ambient shadow. Controls use a tighter contact shadow. Hover may lift a button by one pixel; records never float as unrelated glass cards.

### Shadow Vocabulary

- **Panel ambient:** a faint contact edge plus a broad, heavily faded shadow for the work surface.
- **Control contact:** a one-pixel shadow for tactile buttons and the product mark.

**The Paper Before Shadow Rule.** Material separation comes from tone and rules first; shadow only confirms the layer.

## Shapes

Fields and buttons use a compact 6px radius. Panels use an 8px radius. Status marks and local labels are pills because they are annotations, not containers. One-pixel borders are always visible on interactive fields and evidence surfaces.

## Components

### Buttons

- **Shape:** compact, gently curved rectangle (6px radius).
- **Primary:** ink-board fill, light board type and a quiet contact shadow.
- **Secondary:** operations-paper fill, evidence ink and a ruled border.
- **Hover / Focus:** one-pixel lift on hover; two-pixel coral-deep focus outline; active state returns the control to the surface.

### Chips

- **Style:** pill labels with compact text. Local labels use a neutral ruled fill. State marks use semantic ink, a matching soft fill and explicit text or icon.

### Cards / Containers

- **Corner Style:** 8px panel radius.
- **Background:** Cotton Sheet over Raised Paper.
- **Shadow Strategy:** low ambient panel shadow only.
- **Border:** one-pixel Ruled Line.
- **Internal Padding:** 24px to 32px, reduced on narrow screens.

### Inputs / Fields

- **Style:** warm paper fill, visible neutral border, 6px radius and 40px desktop height.
- **Focus:** coral-deep inset outline so geometry does not shift.
- **Error / Disabled:** semantic message text; disabled controls reduce opacity but retain their label and shape.

### Navigation

The task rail is an evidence index, not a tab-card strip. Items are text-led with a small icon. The current task uses evidence ink and a two-pixel coral underline. On narrow screens the rail scrolls horizontally and preserves 48px touch targets.

### Payment Proof Lane

One docket summary leads into an ordered event rail, balanced journal and clearing comparison. The payment identity persists in every section. Replay and retry remain adjacent to the evidence that makes them safe or unsafe.

## Do's and Don'ts

### Do:

- **Do** preserve one payment identity across request, event, journal and clearing evidence.
- **Do** use Cotton Sheet panels, one-pixel rules and the established 6px/8px shape language.
- **Do** keep amounts, IDs and timestamps in the data face.
- **Do** show loading, empty, permission, retry, exception, resolved and settled states explicitly.
- **Do** retain 48px touch controls and document-level overflow protection on narrow screens.

### Don't:

- **Don't** turn the workbench into a grid of decorative KPI cards.
- **Don't** use coral as a large background or as the only state signal.
- **Don't** add remote fonts, stock finance imagery, glass effects or broad gradients.
- **Don't** imply Kafka, cloud, production identity or hosted telemetry through visual labels without execution evidence.
- **Don't** hide replay, retry or exception authority behind unlabeled icon-only controls.
