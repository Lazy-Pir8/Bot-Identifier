# The Browser Extension

This is the fun part: browse Reddit as always, and every name gets a small coloured badge that says how much the account looks like a bot. For Chrome, Brave, Edge and Firefox. Everything runs on your own computer.

---

## 🛠️ Put it in your browser (15 seconds)

### For Chrome, Brave, Edge, Opera:
1. Go to `chrome://extensions` (or `brave://extensions` / `edge://extensions`).
2. Switch on **"Developer mode"**, top right.
3. Click **"Load unpacked"**, top left.
4. Choose this folder:
   ```
   <path to this repo>/extension
   ```
5. Done! The **Reddit Bot Identifier** icon is in your toolbar.

---

## 🚀 Use it

1. **Start the local server** (the extension only draws, the thinking happens there):
   ```bash
   botid serve
   # OR
   python3 -m src.server
   ```
2. **Open any thread on Reddit**:
   * e.g., `https://www.reddit.com/r/technology/` or any thread on `reddit.com`.
3. **Watch the badges appear**:
   * 🟢 **HUMAN** (Green): No strong automation signals found.
   * 🟡 **SUSPECT** (Amber): Unusual posting intervals or low variance.
   * 🔴 **BOT** (Neon Red / Pulsing): Superhuman burst speeds, bot phrases, or high template repetition.
   * ⚪ **?** (Grey): Not enough data for a verdict, or the analysis failed.
4. **Point at a badge**:
   * A card shows the four scores ($S_{\text{meta}}$, $S_{\text{temporal}}$, $S_{\text{linguistic}}$, $S_{\text{network}}$) and what was found.

A badge is a guess, not a proof. The detector still makes mistakes in both directions, so please don't go after people because of a colour.

