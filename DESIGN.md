---
name: SalesGenie AI Dark Intelligence
description: Dark-first high-contrast SalesGenie AI workspace adapted from Google Stitch's SalesGenie AI Dark Intelligence system — #0E1511 obsidian canvas, #1A211D tonal surfaces, #4EDEA3 emerald primary, oversized Mulish / Instrument Sans / Spline Sans Mono typography, persistent top navbar, and 4 interactive Altair dashboard charts.
adaptedFrom: Google Stitch — SalesGenie AI Dark Intelligence
mode: Operate
colors:
  primary: "#4EDEA3"
  primary-hover: "#34D399"
  on-primary: "#003824"
  canvas: "#0E1511"
  surface-low: "#161D19"
  surface: "#1A211D"
  surface-muted: "#242C27"
  hairline: "#3C4A42"
  hairline-strong: "#6C7A71"
  ink: "#EBF3EB"
  ink-body: "#DDE4DD"
  ink-muted: "#C1C8C2"
  ink-subtle: "#A7B8AE"
  light-primary: "#006C49"
  light-on-primary: "#FFFFFF"
  light-canvas: "#F4FBF4"
  light-surface: "#FFFFFF"
  chart-emerald: "#4EDEA3"
  chart-sky: "#38BDF8"
  chart-amber: "#FBBF24"
  chart-purple: "#A78BFA"
  chart-won: "#34D399"
  chart-rose: "#FB7185"
typography:
  display:
    fontFamily: "Mulish, Instrument Sans, system-ui, sans-serif"
    fontSize: "2.35rem"
    fontWeight: 800
    lineHeight: 1.2
    letterSpacing: "-0.025em"
  display-mobile:
    fontFamily: "Mulish, Instrument Sans, system-ui, sans-serif"
    fontSize: "1.85rem"
    fontWeight: 800
    lineHeight: 1.2
  hero-score:
    fontFamily: "Mulish, Instrument Sans, system-ui, sans-serif"
    fontSize: "2.25rem"
    fontWeight: 800
    lineHeight: 1
  metric:
    fontFamily: "Mulish, Instrument Sans, system-ui, sans-serif"
    fontSize: "2rem"
    fontWeight: 800
    lineHeight: 1.15
  headline:
    fontFamily: "Mulish, Instrument Sans, system-ui, sans-serif"
    fontSize: "1.55rem"
    fontWeight: 700
    lineHeight: 1.25
    letterSpacing: "-0.02em"
  title:
    fontFamily: "Mulish, Instrument Sans, system-ui, sans-serif"
    fontSize: "1.25rem"
    fontWeight: 700
    lineHeight: 1.3
  subtitle:
    fontFamily: "Instrument Sans, system-ui, sans-serif"
    fontSize: "1.0625rem"
    fontWeight: 600
    lineHeight: 1.45
  body:
    fontFamily: "Instrument Sans, system-ui, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.55
  label-lg:
    fontFamily: "Instrument Sans, system-ui, sans-serif"
    fontSize: "0.9375rem"
    fontWeight: 600
    lineHeight: 1.3
  body-sm:
    fontFamily: "Instrument Sans, system-ui, sans-serif"
    fontSize: "0.9rem"
    fontWeight: 400
    lineHeight: 1.45
  mono:
    fontFamily: "Spline Sans Mono, ui-monospace, SFMono-Regular, Menlo, monospace"
    fontSize: "0.875rem"
    fontWeight: 500
    lineHeight: 1.35
rounded:
  sm: "8px"
  md: "12px"
  pill: "9999px"
spacing:
  sm: "8px"
  md: "16px"
  lg: "24px"
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    rounded: "{rounded.sm}"
    padding: "0.55rem 1rem"
  button-primary-hover:
    backgroundColor: "{colors.primary-hover}"
  button-secondary:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.sm}"
    padding: "0.55rem 1rem"
  card-surface:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink-body}"
    rounded: "{rounded.md}"
    padding: "1rem 1.15rem"
---

# Design System: SalesGenie AI Dark Intelligence

## Overview

**Creative North Star: "Obsidian & Emerald Revenue Intelligence"**

SalesGenie AI implements the **SalesGenie AI Dark Intelligence** design system authored in Google Stitch: a high-contrast obsidian-green dark-first workspace (`#0E1511` canvas, `#1A211D` cards, `#242C27` controls) anchored by luminous `#4EDEA3` emerald accents and generously scaled typography (`Mulish`, `Instrument Sans`, `Spline Sans Mono`). A toggleable `#F4FBF4` / `#006C49` Light Mode remains available one click away in the top navbar.

## Colors

### Primary
- **Luminous Emerald (`#4EDEA3` Dark / `#006C49` Light):** Owns active top navigation pills, primary action buttons (`Save snapshot`, `Add lead`, `Generate draft`), active focus rings, and key KPI highlights (`Total leads`). Paired strictly with `#003824` (`on-primary` Dark) or `#FFFFFF` (`on-primary` Light).

### Neutral Tonal Elevation
- **Canvas (`#0E1511` Dark / `#F4FBF4` Light):** Deep obsidian-green workspace ground (never harsh pure `#000000`).
- **Elevated Card Surface (`#1A211D` Dark / `#FFFFFF` Light):** Metric cards, chart panels, Lead directory, and strategy cards.
- **Control / Input Container (`#242C27` Dark / `#E8F0E9` Light):** Text inputs, dropdown triggers, inline `<code>` pills, and secondary hover backgrounds.
- **Outline Variant (`#3C4A42` Dark / `#BBCABF` Light):** Crisp subtle tonal borders.

### Semantic & Chart Series
- **Emerald (`#4EDEA3` / `#34D399`), Sky (`#38BDF8`), Amber (`#FBBF24`), Purple (`#A78BFA`), Rose (`#FB7185`):** Used across Altair pipeline/donut/trend/industry charts and `Spline Sans Mono` status pills.

## Typography

- **Display & Headings (`Mulish` 700–800):** `2.35rem` (`~38px`) `<h1>`, `2rem` (`32px`) KPI readouts, `1.55rem` (`25px`) `<h2>`, `1.25rem` (`20px`) `<h3>`.
- **UI Body & Controls (`Instrument Sans` 400–600):** `1.0625rem` (`17px`) subtitles, `1rem` (`16px`) primary body & buttons, `0.9rem` (`14.4px`) secondary descriptions.
- **Mono Labels, IDs & Pills (`Spline Sans Mono` 500):** `0.875rem` (`14px`) across status pills, lead IDs, timestamps, and score factor tags — enforcing `tabular-nums` with zero sub-14px micro-text.

## Layout

- **Application Shell:** Always-visible two-row Top Header & Horizontal Navigation Bar inside `max-width: 1480px`, featuring `SG SalesGenie AI · Revenue Workspace`, live `API connected` badge, `Light`/`Dark` theme toggle, `API Docs` link, and the 6 icon-labeled page tabs (`Dashboard`, `Leads`, `Add Lead`, `Import CSV`, `Outreach`, `Conversations`).
- **Dashboard 2x2 Chart Grid:** 4-KPI strip -> Row 1 charts (`Pipeline Funnel by Stage` + `Lead Status Breakdown` donut) -> Row 2 charts (`Lead Intake Trend` emerald area + `Top Industries` 6-segment bars) -> 5-column `Pipeline Board` -> `Follow-up Recommendations` + `Recent Automation Activity`.

## Elevation & Depth

Tonal surface stepping (`#0E1511` -> `#1A211D` -> `#242C27`) paired with `#3C4A42` low-contrast borders and soft `0 2px 8px rgba(0, 0, 0, 0.35)` depth.

## Shapes

- **Cards & Containers:** `12px` (`--sg-radius`).
- **Buttons, Inputs & Tabs:** `8px` (`--sg-radius-sm`).
- **Status Pills & Badges:** `9999px` pill radius.

## Components

### Buttons & Navigation
- **Primary:** `#4EDEA3` fill, `#003824` ink, `8px` radius, `min-height: 2.65rem`, `100ms ease-out` hover transition to `#34D399`.
- **Secondary:** `#1A211D` fill, `1px solid #3C4A42`, `#EBF3EB` ink.

### Inputs & Selectors
- Styled across Streamlit `1.68` `stTextInputRootElement`, `stTextAreaRootElement`, `stSelectbox [role="group"]`, and `stNumberInput` using `#1A211D` surfaces and `#4EDEA3` focus rings.

## Do's and Don'ts

### Do:
- **Do** keep `Mulish` on headings/KPIs, `Instrument Sans` on body/controls, and `Spline Sans Mono` (`tabular-nums`) on pills/IDs/metrics.
- **Do** keep all functional text `>= 14px` (`0.875rem`) for effortless mentor/operator readability.

### Don'ts:
- **Don't** revert to pure `#000000` black or cramped `< 12px` micro-text.
- **Don't** use raw Unicode emojis as UI icons.
