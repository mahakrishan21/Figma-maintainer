# Figma-maintainer: getting started (E2M design team)

Figma-maintainer is our Claude Code plugin for Figma maintenance work. It handles:
- copy and form changes, image swaps, inner pages, mobile and tablet versions, hover and state changes;
- client-comment rounds;
- consistency, content and accessibility audits.

It follows each agency's SOP automatically. Every finished job gets an independent QA check, a Slack update and a ready-to-send client message.

**About 15 minutes to set up, once.** After that, you just ask in plain words.

## 1. Install (once)
**From the team marketplace (recommended).** You get updates with one command.
1. **Get the login:** ask the SOP manager (Mahakrishan) for the team's GitHub login, `E2M-Design-Team`. It has read access to the private repo `E2M-Design/e2m-figma-marketplace`.
2. **Sign in to GitHub on your Mac with it:** install the GitHub CLI (`brew install gh`, or the installer from cli.github.com), run `gh auth login` in Terminal and answer GitHub.com → HTTPS → **Yes** to "Authenticate Git" → Login with a web browser. Being signed in on github.com in the browser alone isn't enough.
3. **Install:** in Claude Code, run:
   ```
   /plugin marketplace add E2M-Design/e2m-figma-marketplace
   /plugin install figma-maintainer@e2m-figma
   ```
4. **Restart Claude Code.**

**Already have the zip version?** Remove it first, so the agents don't load twice:
- **Uploaded zip:** Customize → Plugins → remove figma-maintainer.
- **Folder install:** run `/plugin marketplace remove e2m-figma`.

**No GitHub account?** Get `Figma-maintainer.zip` from the SOP manager and use it exactly as received (don't unzip it and zip it again). In the Claude app, upload it under **Customize → Plugins → Add → Upload plugin**. Then use it in **Claude Code**; in regular Chat its agents and safety checks don't run.

## 2. Connect Figma (once)
**a) Figma access for edits.** Choose one, and sign in with our team Figma account (Design Studio):
- **Figma MCP in Claude Code** (desktop app, VS Code or terminal): run `/plugin install figma@claude-plugins-official`, restart Claude Code, and sign in to Figma when it asks.
- **claude.ai connector** (if you use Claude on the web): claude.ai → Settings → Connectors → Figma → Connect. It also works in Claude Code when you're signed in with the same claude.ai account.

You only need one of the two.

**b) The team Figma token**, for reading comments and checking work. **Everyone uses the same token.** Ask the SOP manager for it in a private message, and never post it in a Slack channel or paste it into chat. Store it in your Mac's Keychain: run this in Terminal and paste the token when asked.
```bash
security add-generic-password -U -s figma-maintainer -a FIGMA_TOKEN -w
```
If the team token is ever replaced, the SOP manager sends the new one: run the same command again.

- **Optional but recommended:**
  - `python3 -m pip install --user pillow`, used for QA's before/after image comparisons;
  - System Settings → Privacy & Security → **Full Disk Access** for Claude Code / VS Code / Terminal, so it can find new client comments from Figma's notifications without a link. Only Figma's notifications are read.

## 3. Check your setup
```
/figma-maintainer:doctor
```
It checks everything above and tells you exactly what to fix. When it says **"Setup is ready."**, you're done.

## 4. How to ask
One line:
```
Use figma-maintainer: <client> — <Figma link to the frame> — <what to change> — images: <source>
```
- **Start with `Use figma-maintainer:`.** A Figma link on its own doesn't switch the plugin on.
- **Name the client** (agency or project). Its SOP loads automatically: image source, delivery account, rules.
- **Link the exact frame** (right-click the frame in Figma → Copy link). Only that frame changes.
- **New inner page from the homepage:** `/figma-maintainer:make-inner-page <homepage frame link> About — copy: <Google Doc link> — images: iStock`. It reuses the homepage's header, footer, styles and sections, and puts the new page next to the homepage.
- **Say the image source** if you know it: `images: iStock` / `Adobe Stock` / `client: <link>` / `no new images`. Otherwise it asks. **iStock** needs no account or install. If it can't reach iStock on your Mac, it tells you why and how to fix it before the job starts.

Examples:
```
Use figma-maintainer: KHL — <frame link> — replace the hero heading with "…" — no new images
Use figma-maintainer: LSD — <frame link> — apply this client feedback, copy word for word: <paste email>
Use figma-maintainer: I got a client comment
Use figma-maintainer: <desktop frame link> — make the mobile and tablet versions
```
It asks which sizes: tablet (768, 768 + 1024 landscape, 820/834 or none) and one to three mobile widths (390, 375, 360, 430). Name them to skip the question, e.g. `— mobile 390 and 375, tablet 768`.
```
Use figma-maintainer: Consistency Audit <frame link>
```
More examples: `/figma-maintainer:prompts`.

## 5. What to expect
- **Questions first, never guesses:** which client, which image source, or "Approve this plan?" for client comments. Nothing changes in Figma before you approve.
- **Originals are never edited:** a current design is duplicated as `<Frame> V<n> - <date>` and only the copy changes.
- **Permission prompts** before risky edits (deleting layers, shared components, styles), or when someone else changed the file mid-job. Check in Figma, then allow or deny.
- **"Font needed: <font>"** when the design uses a font Figma can't load. Install or activate it (e.g. Adobe Fonts), say "installed", and it continues with the real font. It never substitutes a font.
- **QA runs automatically** after every job that changed Figma. The verdict appears at the top of the report. If QA fails, the client message is held until it's fixed. Say `skip QA` only when you really mean to.
- **Every job ends with:**
  - the report, including an **Undo** line;
  - a **Slack update** and a **client message** (with prototype links), ready to copy;
  - an internal usage line: the model, and exact input, output and total tokens.
- **Keep costs down:**
  - **one job per conversation:** start a new conversation or type `/clear` when a job is done, and the plugin reminds you;
  - **Opus or Sonnet, not Fable,** for routine work (`/model opus`);
  - **link the exact frame.**
- **Your work is saved** in `~/.claude/figma-maintainer/work/<you>/<agency>/<project>/`, one folder per job, plus a `PROJECT.md` that remembers the project for next time.

## 6. Rules and corrections
- **SOPs are read-only for you.** They're maintained centrally, so everyone gets the same rules.
- **Teach it something**, e.g. `figma-maintainer: next time, KHL buttons are full width in forms`. Your note becomes a proposal.
- **Send proposals** to the SOP manager: ask `figma-maintainer: zip my SOP proposals` and send the zip. Approved rules reach everyone in the next version.

## 7. Updates
When a new version is live, the plugin asks you at the start of your next session: choose **Update now**, then type `/reload-plugins`.
- **Any time:** `/figma-maintainer:about` shows your version, what it can do and what's new, and offers the update.
- **By hand:** in Terminal, `claude plugin marketplace update e2m-figma` and `claude plugin update figma-maintainer@e2m-figma`, then `/reload-plugins`.
- **To update automatically:** turn on auto-update under `/plugin` → Marketplaces → e2m-figma.
- **Zip users:** upload the new zip the same way and replace the old one.

Then run `/figma-maintainer:doctor`. It also tells you when you're behind. Your work folders aren't touched.

## Help
- **`/figma-maintainer:check-figma`:** which Figma account is connected. It runs by itself before your first Figma job in each conversation: check the name and email, then confirm.
- **`/figma-maintainer:doctor`:** setup problems.
- **`/figma-maintainer:about`:** version, what it can do, what's new, updates.
- **`/figma-maintainer:prompts`:** the prompt cheat sheet.
- **`docs/figma-maintainer-guide.html`** in the plugin folder: the full visual guide (open it in a browser).
- **`README.md`:** the complete reference.
- **Ask the SOP manager** for anything else.
