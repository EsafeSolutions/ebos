# ebos brand guidelines
Version 1.0 — approved direction, production specifications proposed

## Brand at a glance
ebos brings business operations, accounting, people, tasks, and AI into one guided workspace. The experience should help people understand the business flow, know what needs attention, and take the next permitted action.

| Element | Standard |
| --- | --- |
| Primary logo | Rounded lowercase ebos, plain o |
| Full descriptor | esafe business operating system |
| Product name in formal prose | ESAFE BOS |
| Hosting platform | ESAFE Cloud |
| Primary color | Electric lime, intended digital value #D4F000 |
| Supporting colors | Near-black #080A08 and white #FFFFFF |
| Brand character | Clear, capable, approachable, energetic |
| Product priorities | Beautiful interface, understandable business flow, speed, equal mobile and desktop support |

The name styling and descriptor reflect the latest agreed direction. Exact digital values, production typography, and export geometry are specifications to verify against the approved visual before release.

## Positioning and promise
ebos is a business operating workspace for trading, retail, services, and combined activities. It connects departments through visible processes and gives users practical next actions.

Proposed brand promise: “Understand your business. Move it forward.” This is optional marketing copy, not a replacement for the approved descriptor.

Use concrete benefit statements: see pending work, prepare the next document, track a payment, manage a roster. Avoid unsupported claims such as instant automation, guaranteed compliance, or universal banking support.

## Name and writing
Use “ebos” in the logo and ordinary product references. Use “ESAFE BOS” in formal product headings where expanded parent-brand recognition is useful. Use the exact lowercase descriptor “esafe business operating system” in the logo lockup.

Keep ESAFE Cloud distinct: it deploys and manages ebos. Retain required open-source licenses and attribution. User-facing rebranding does not rename internal DocTypes, Python packages, database tables, or upstream identifiers.

Write “business” correctly. Avoid EBOS, eBOS, eBos, or alternate abbreviations in the logo. Explain an abbreviation at first use in help content.

## Logo system
The primary lockup is the rounded lowercase wordmark with the descriptor beneath. Every letter is lime on a dark background; no letter uses metallic gray. The o remains plain. There is no globe or standalone emblem in this version.

| Application | Wordmark | Descriptor | Surface |
| --- | --- | --- | --- |
| Primary dark | Lime | White | Near-black |
| Reverse | Near-black | Near-black | Lime |
| Light surface, proposed | Near-black | Near-black | White |
| Single-color print | Black or white | Same color | Contrasting plain surface |

The user approved the rounded layout and latest displayed lime color direction. The production logo must be cleaned and exported from vector source; the generated preview is a concept reference, not a finished scalable master.

### Clear space and size
Proposed minimum clear space is one quarter of the lowercase o height on every side. Do not include this clear space in alignment calculations for the visible lettering.

Proposed minimum width for the full lockup is 240 CSS pixels or 45 mm in print. Below that size, use the wordmark without the descriptor, provisionally down to 72 CSS pixels; validate at actual display size. If the descriptor cannot be read comfortably, remove it rather than compressing it.

An app icon and favicon are still to be designed. Proposed direction: a single rounded e on a simple contrasting tile, recognizable at 16, 32, 48, and 192 pixels. Do not use the entire wordmark as a 16-pixel icon.

### Misuse
Do not stretch, skew, outline, rotate, add a globe, or recolor individual letters. Do not add chrome, bevels, glow, drop shadows, or gradients. Do not place lime lettering on white or over busy imagery. Do not reproduce another software brand’s badge, logo, or affiliation marks.

## Color system
| Token | Hex | Intended use |
| --- | --- | --- |
| Brand lime | #D4F000 | Logo on dark, primary action fills, selected accents |
| Near-black | #080A08 | Main text, dark surfaces, text on lime |
| White | #FFFFFF | Light surfaces and high-contrast text |
| Soft surface, proposed | #F5F6F2 | Light-theme grouping |
| Neutral border, proposed | #D9DDD3 | Quiet divisions |
| Muted text, proposed | #5F665A | Secondary information on light backgrounds |

Near-black, white, and lime are the approved palette direction. Additional neutral values are proposals for interface design. Keep functional error, warning, information, and success colors distinct from branding; do not label every lime element as success.

Use near-black text on lime action fills. Use lime as an accent rather than a reading background across whole work screens. Verify actual component contrast: aim for WCAG AA text contrast and visible focus/state contrast. Pair state colors with words and icons.

No CMYK, Pantone, or print matching is approved. Obtain a proof before choosing a physical print equivalent.

## Typography
The wordmark uses custom rounded geometric lettering inspired by the supplied reference. Do not substitute a font and claim it is the approved master.

Proposed interface family: a readable sans serif such as Inter, with system sans serif fallbacks. Confirm licensing, available scripts, and font loading cost before adoption. Use one interface family with restrained weights; keep long tables and payroll values easy to scan.

Proposed type scale: 32/40 for page titles, 24/32 for section headings, 18/26 for card headings, 16/24 for body text, and 14/20 for labels and secondary text. Prefer tabular figures in financial tables. Do not shrink essential mobile labels to fit a desktop layout.

## Interface expression across themes
All three themes retain the same ebos identity and capabilities:
- Colorful App Workspace is the default. Module icons may use secondary colors, while primary actions and selection use lime.
- Premium Light uses calm white/soft surfaces, dark readable text, and restrained lime highlights.
- Premium Dark uses near-black surfaces, readable neutral text, and lime accents.

Themes change appearance. Home modes change navigation: Business Flow, App Workspace, and Role Workspace. Keep these settings separate. Save the home mode per user; saving theme per user is proposed.

Use consistent spacing, clear hierarchy, subtle borders, and few competing cards. Animations should explain transitions and respect reduced motion. Every important action needs loading, success, empty, and failure behavior.

## Business flow and contextual help
A flow stage should answer: what happens here, who handles it, what is pending, and what can I do next? Show optional branches, partial work, approvals, and blocked states instead of implying one mandatory linear path.

Use question-mark help beside configuration and important actions. Explain meaning, setup steps, and a short example. Help must work by tap, click, and keyboard; hover alone is insufficient.

Example: “Prepare for approval creates a draft and assigns a reviewer. It does not submit the invoice.”

## Voice and content
Use direct verbs and familiar business terms. Prefer “Create Sales Invoice” to “Execute billing operation.” Explain consequences before irreversible actions.

Give errors a cause and next step: “Choose a warehouse before preparing this delivery.” Say “Payment proof uploaded; awaiting verification” rather than “Paid” when only a receipt was attached.

AI Chat mode explains and finds permitted information. Agent mode acts through the same permissions and process approval settings. Avoid language suggesting that AI bypasses controls.

## Applications
Website headers, login screens, the workspace, documents, WhatsApp materials, and app listings should use the same lockup and palette. Use a compact wordmark in navigation and the full lockup where the descriptor remains legible.

Payroll and financial documents prioritize readable content over large branding. Social graphics may use bold lime/black fields like the supplied reference. Do not imply messaging, bank, or payment-provider connections exist before setup succeeds.

## Asset package and approval
The production package should contain editable SVG masters, transparent PNG exports, dark/light/reverse variants, monochrome variants, wordmark-only variants, app icons, and favicons. Suggested filenames: ebos-logo-dark.svg, ebos-logo-light.svg, ebos-wordmark.svg, and ebos-icon.svg.

Store production assets with the app and maintain a short asset manifest recording colors, dimensions, font licenses, and version. Preserve earlier concept files separately; do not treat generated raster edges as production vector geometry.

Acceptance: exact spelling; plain o; lime/black/white direction; clean vector paths; legibility at agreed sizes; correct alpha; contrast checks; and a reviewed desktop/mobile application preview.

## Current approval boundary
Approved: the simple rounded ebos layout, plain o, descriptor, and latest displayed lime/black direction.
Proposed: numeric design tokens, clear space/minimum sizes, interface font, icon, accessibility/performance targets, and marketing promise.
Pending: production master/export review and confirmation of how broadly ebos replaces ESAFE BOS in formal product naming.

