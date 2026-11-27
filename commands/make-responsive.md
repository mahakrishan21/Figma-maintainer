---
disable-model-invocation: true
description: Create or update mobile and tablet versions of a desktop Figma frame; asks which tablet and mobile sizes (industry-standard options) unless you name them
argument-hint: <desktop frame URL> [mobile 390/375/360/430 | tablet 768/1024 | both] [extra instructions]
---

Use the figma-maintainer agent (figma-maintainer:figma-maintainer) in responsive mode for this request. Launch it with `model: fable` (the Agent tool's `model`): responsive builds are the plugin's heaviest work, and the model is chosen by job weight.

$ARGUMENTS

**Sizes first.** If I named widths (for example "mobile 375", "tablet 768 and 1024"), use exactly those. If the client SOP or the client's responsive task configuration sets breakpoints (for example Digital Drive's 1024 · 768 · 368), use those and tell me in one line. Otherwise, before launching, ask me with AskUserQuestion, two questions in one call:
1. "Include a tablet version of this design?" (single choice): **Tablet 768 portrait (Recommended)** (iPad standard) / Tablet 768 + 1024 landscape / Tablet 820 or 834 (newer iPads) / No tablet.
2. "Which mobile size(s)? Pick 1–3" (multi-select): **390: iPhone 12–16 (Recommended)** / 375: iPhone SE and mini, the classic baseline / 360: most common Android width / 430: large phones (Pro Max, Plus).

If I said only "mobile" or only "tablet", ask only that question.

Add these lines to its task:
- "Breakpoints: Tablet <width(s) or none> · Mobile <width(s)>", from my answer.
- "Image/video source: existing assets in the file". Use a different source only if I asked for new images, and then ask me which source first.

The agent follows ~/.claude/figma-maintainer/guides/responsive-from-desktop.md. When it's done, pass me its report in full: the frames with links, the pattern used for each section, anything removed or changed, and flags for review.

Store every file this produces in the project folder from `python3 -I ~/.claude/figma-maintainer/scripts/workdir.py --url "<figma url>"` (person › agency › project; created only if missing).
