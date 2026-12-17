// Music Playlist Manager - presentation deck (Vercel palette, Geist type)
const path = require("path");
const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const Lu = require("react-icons/lu");
const { applyTheme } = require("./apply_theme.js");

const OUT = process.argv[2] || "deck.pptx";

// ---- Vercel palette (OKLCH converted to sRGB hex) ----
const THEME = {
  name: "Vercel",
  headFontFace: "Geist",
  bodyFontFace: "Geist",
  colors: {
    dk1: "000000", lt1: "FFFFFF", dk2: "525252", lt2: "F5F5F5",
    accent1: "2D62EF", accent2: "FFAE04", accent3: "E54B4F",
    accent4: "A4A4A4", accent5: "747474", accent6: "E4E4E4",
    hlink: "2D62EF", folHlink: "747474",
  },
};
const BG = "FCFCFC";          // light background
const DARK_BAR = "262626";    // equalizer bars on dark slides
const MONO = "Geist Mono";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Music Playlist Manager";
pres.author = "Ahmed Muzaffar Arat, Kung Qing Si Yu, Gabriel Yong Jia Xin Su";
const C = pres.SchemeColor;
const FG = C.text1, MUTED = C.text2, CARD = C.background1, SOFT = C.background2,
      BORDER = C.accent6, AMBER = C.accent2, GREY = C.accent4;

const W = 13.333, M = 0.6, CW = W - 2 * M;

// ---- Layouts ----
const BGDIR = __dirname.replace(/\\/g, "/");
pres.defineSlideMaster({ title: "TITLE_DARK", background: { path: BGDIR + "/bg-title.png" }, objects: [] });
pres.defineSlideMaster({ title: "CLOSING_DARK", background: { path: BGDIR + "/bg-close.png" }, objects: [] });
pres.defineSlideMaster({
  title: "CONTENT",
  background: { path: BGDIR + "/bg-light.png" },
  objects: [{
    placeholder: {
      options: { name: "title", type: "title", x: M, y: 0.45, w: CW, h: 0.85,
                 fontSize: 36, bold: true, color: FG, valign: "middle", align: "left", margin: 0 },
      text: "",
    },
  }],
  slideNumber: { x: W - M - 0.8, y: 6.95, w: 0.8, h: 0.35, fontSize: 14, color: "525252",
                 align: "right", fontFace: "Geist" },
});

// ---- Helpers ----
async function iconPng(Icon, color) {
  const svg = ReactDOMServer.renderToStaticMarkup(
    React.createElement(Icon, { size: 256, color: "#" + color, strokeWidth: 1.75 }));
  const buf = await sharp(Buffer.from(svg)).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}
const ICONS = {};
async function loadIcons(names) {
  for (const n of names) {
    ICONS[n + ":w"] = await iconPng(Lu[n], "FFFFFF");
    ICONS[n + ":k"] = await iconPng(Lu[n], "000000");
  }
}

// Black rounded badge with a white icon (inverted on dark backgrounds)
function badge(s, name, x, y, size = 0.62, inverted = false) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    x, y, w: size, h: size, rectRadius: 0.1, fill: { color: inverted ? CARD : FG },
    line: { type: "none" }, objectName: `badge-${name}`,
  });
  const p = size * 0.24;
  s.addImage({ data: ICONS[name + (inverted ? ":k" : ":w")], x: x + p, y: y + p,
               w: size - 2 * p, h: size - 2 * p, altText: name.replace(/^Lu/, "") + " icon" });
}

function card(s, x, y, w, h, opts = {}) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    x, y, w, h, rectRadius: 0.08, fill: { color: opts.fill || CARD },
    line: opts.noLine ? { type: "none" } : { color: BORDER, width: 0.75 },
    shadow: opts.noShadow ? undefined
      : { type: "outer", color: "000000", opacity: 0.09, blur: 2, offset: 1, angle: 90 },
    objectName: opts.name || "card",
  });
}

// Terminal panel. lines: string or array of [text, color] segments.
function terminal(s, x, y, w, h, lines, fontSize = 15, name = "terminal") {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    x, y, w, h, rectRadius: 0.08, fill: { color: FG }, line: { type: "none" }, objectName: name,
  });
  const runs = [];
  lines.forEach((line, i) => {
    const segs = Array.isArray(line) ? line : [[line, "FFFFFF"]];
    segs.forEach(([text, color], j) => {
      const last = j === segs.length - 1 && i < lines.length - 1;
      runs.push({ text: text === "" ? " " : text, options: { color, breakLine: last } });
    });
  });
  s.addText(runs, {
    x: x + 0.3, y: y + 0.25, w: w - 0.6, h: h - 0.5, fontFace: MONO, fontSize,
    valign: "top", margin: 0, lineSpacingMultiple: 1.1, isTextBox: true, objectName: name + "-text",
  });
}

function text(s, str, o) {
  s.addText(str, Object.assign({ margin: 0, isTextBox: true, valign: "top", color: FG }, o));
}

function arrowRight(s, x, y, w) {
  s.addShape(pres.shapes.LINE, { x, y, w, h: 0, line: { color: "747474", width: 1.5, endArrowType: "triangle" } });
}
function arrowDown(s, x, y, h) {
  s.addShape(pres.shapes.LINE, { x, y, w: 0, h, line: { color: "747474", width: 1.5, endArrowType: "triangle" } });
}

// Equalizer motif for the dark title and closing slides
function equalizer(s, x0, baseY) {
  const hs = [1.2, 2.0, 2.8, 1.6, 3.4, 2.4, 1.4, 2.9, 3.8, 2.2, 1.5, 2.6, 1.0];
  hs.forEach((h, i) => {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, {
      x: x0 + i * 0.32, y: baseY - h, w: 0.18, h, rectRadius: 0.09,
      fill: { color: h === 3.8 ? AMBER : DARK_BAR }, line: { type: "none" },
      objectName: `eq-bar-${i + 1}`,
    });
  });
}

function content(title, section) {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
  s.addText(title, { placeholder: "title", charSpacing: -1 });
  return s;
}

// =====================================================================
async function build() {
  await loadIcons(["LuMusic", "LuListMusic", "LuHeadphones", "LuChartColumn", "LuQuote",
                   "LuShieldCheck", "LuCircleCheck", "LuTriangleAlert", "LuArchive",
                   "LuPencil", "LuTrash2", "LuCircleX", "LuBan", "LuArrowRight"]);

  // ---------------- 1. Title ----------------
  pres.addSection({ title: "Introduction" });
  let s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Introduction" });
  text(s, "Music Playlist Manager", { x: 0.8, y: 1.1, w: 7.4, h: 2.1, fontSize: 60, bold: true,
       color: CARD, charSpacing: -2, valign: "bottom", objectName: "deck-title" });
  text(s, "CSC1024 Programming Principles  ·  Final Project", { x: 0.8, y: 3.45, w: 7.4, h: 0.5,
       fontSize: 22, color: GREY, objectName: "subtitle" });
  const members = [["Ahmed Muzaffar Arat", "Group Leader", "26090688"],
                   ["Kung Qing Si Yu", "", "[ID]"],
                   ["Gabriel Yong Jia Xin Su", "", "[ID]"]];
  members.forEach(([name, role, id], i) => {
    const runs = [{ text: name, options: { color: CARD } }];
    if (role) runs.push({ text: "  ·  " + role, options: { color: GREY } });
    text(s, runs, { x: 0.8, y: 4.55 + i * 0.55, w: 5.2, h: 0.45, fontSize: 20,
                    objectName: `member-${i + 1}` });
    text(s, id, { x: 6.1, y: 4.55 + i * 0.55, w: 1.9, h: 0.45, fontSize: 20, color: GREY,
                  objectName: `member-${i + 1}-id` });
  });
  s.addNotes("Introduce the team and the project: a command-line Python program that manages songs, mood-based playlists and listening activity, stored in plain text files.");

  // ---------------- 2. What it does ----------------
  s = content("Four in One", "Introduction");
  const jobs = [
    ["LuMusic", "Songs", "Add, update and delete songs by their ID"],
    ["LuListMusic", "Playlists", "Mood-based playlists, sorted by title"],
    ["LuHeadphones", "Listening", "Plays add up and each song gets a 1–5 rating"],
    ["LuChartColumn", "Summary", "Top song and top genre, saved to a text file"],
  ];
  const jw = (CW - 3 * 0.3) / 4;
  jobs.forEach(([icon, head, body], i) => {
    const x = M + i * (jw + 0.3), y = 2.1;
    card(s, x, y, jw, 3.4, { name: `job-${head}` });
    badge(s, icon, x + 0.35, y + 0.4);
    text(s, head, { x: x + 0.35, y: y + 1.35, w: jw - 0.7, h: 0.5, fontSize: 24, bold: true });
    text(s, body, { x: x + 0.35, y: y + 2.0, w: jw - 0.7, h: 1.6, fontSize: 18, color: MUTED });
  });
  s.addNotes("The four areas the brief asks for. Everything is driven from a numbered menu in the terminal.");

  // ---------------- 3. Menu ----------------
  s = content("A Menu with Everything", "Introduction");
  terminal(s, M, 1.65, 5.6, 4.75, [
    "MUSIC PLAYLIST MANAGER - MAIN MENU",
    [["2 songs | 2 playlists", "A4A4A4"]],
    "",
    " 1. Add a new song", " 2. Update song details", " 3. Delete a song",
    " 4. Log listening activity", " 5. Display playlist", " 6. Generate listening summary",
    " 7. Export summary to file", " 8. Add a new playlist", " 9. View all songs",
    "10. Check data integrity", " 0. Exit",
  ], 16, "menu-terminal");
  const menuStats = [
    ["7", "required features", "Options 1 to 7, as the brief lists them"],
    ["3", "additions", "Add a playlist, view all songs, check data integrity"],
    ["0", "exits", "Every change has already been saved"],
  ];
  menuStats.forEach(([n, head, body], i) => {
    const y = 1.85 + i * 1.65;
    text(s, n, { x: 6.8, y, w: 0.9, h: 0.75, fontSize: 36, bold: true, objectName: `stat-${n}` });
    text(s, head, { x: 7.8, y: y + 0.05, w: 4.9, h: 0.45, fontSize: 22, bold: true });
    text(s, body, { x: 7.8, y: y + 0.55, w: 4.9, h: 0.8, fontSize: 18, color: MUTED });
  });
  s.addNotes("Real screen from the program. Seven options cover the brief; three more make it usable from an empty library. Exit is 0. Screens redraw in place instead of scrolling.");

  // ---------------- 4. Architecture ----------------
  pres.addSection({ title: "Design" });
  s = content("Nine Modules, Nine Tasks", "Design");
  const pillX0 = 2.9, pillW = W - M - pillX0, pillH = 0.6;
  const rowY = [1.6, 2.7, 3.8, 4.9, 5.95];
  const pill = (label, x, y, w, fill) => {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h: pillH, rectRadius: 0.08,
      fill: { color: fill || CARD }, line: { color: fill === FG ? FG : BORDER, width: 0.75 },
      objectName: `module-${label}` });
    text(s, label, { x, y, w, h: pillH, fontFace: MONO, fontSize: 16, align: "center",
                     valign: "middle", color: fill === FG ? CARD : FG });
  };
  [["Entry point", 0], ["Features", 1], ["Helpers", 2], ["Files", 3]].forEach(([label, r]) =>
    text(s, label, { x: M, y: rowY[r], w: 2.1, h: pillH, fontSize: 18, color: MUTED, valign: "middle" }));
  const cx = pillX0 + pillW / 2;
  pill("main.py", cx - 1.2, rowY[0], 2.4, FG);
  const fw = 2.2, fg = 0.3, fx0 = cx - (4 * fw + 3 * fg) / 2;
  ["songs.py", "playlists.py", "summary.py", "integrity.py"].forEach((m, i) => pill(m, fx0 + i * (fw + fg), rowY[1], fw));
  const hw = 2.4, hx0 = cx - (3 * hw + 2 * fg) / 2;
  ["inputs.py", "library.py", "display.py"].forEach((m, i) => pill(m, hx0 + i * (hw + fg), rowY[2], hw));
  pill("storage.py", cx - 1.2, rowY[3], 2.4);
  pill("data/*.txt", cx + 2.2, rowY[3], 2.4, SOFT);
  s.addShape(pres.shapes.LINE, { x: cx + 1.2, y: rowY[3] + pillH / 2, w: 1.0, h: 0,
    line: { color: "747474", width: 1.5, beginArrowType: "triangle", endArrowType: "triangle" } });
  arrowDown(s, cx, rowY[0] + pillH, rowY[1] - rowY[0] - pillH);
  arrowDown(s, cx, rowY[1] + pillH, rowY[2] - rowY[1] - pillH);
  arrowDown(s, cx, rowY[2] + pillH, rowY[3] - rowY[2] - pillH);
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: M, y: rowY[4], w: CW, h: pillH, rectRadius: 0.08,
    fill: { color: SOFT }, line: { type: "none" }, objectName: "config-row" });
  text(s, [{ text: "config.py", options: { fontFace: MONO } },
           { text: "   shared by every module: file paths, column names and limits", options: { color: MUTED } }],
       { x: M + 0.3, y: rowY[4], w: CW - 0.6, h: pillH, fontSize: 16, valign: "middle" });
  s.addNotes("main.py only runs the menu. Each feature module calls shared helpers for input and display, and storage.py is the only module that touches the files.");

  // ---------------- 5. Data files ----------------
  s = content("Data Where it Belongs", "Design");
  const files = [
    ["songs.txt", "Song ID, title, artist, genre, playlist ID", 'S002,"Quiet, Streets",Mira,lo-fi,P01'],
    ["playlists.txt", "Playlist ID, name, mood", "P01,Night Vibes,Chill"],
    ["listening.txt", "Song ID, play count, rating", "S002,5,2"],
  ];
  files.forEach(([f, fields, ex], i) => {
    const y = 1.75 + i * 1.25;
    card(s, M, y, CW, 1.05, { name: `file-${f}` });
    text(s, f, { x: M + 0.35, y, w: 2.5, h: 1.05, fontFace: MONO, fontSize: 20, bold: true, valign: "middle" });
    text(s, fields, { x: 3.55, y, w: 4.25, h: 1.05, fontSize: 18, valign: "middle" });
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 7.95, y: y + 0.2, w: 4.6, h: 0.65, rectRadius: 0.06,
      fill: { color: SOFT }, line: { type: "none" }, objectName: `file-example-${i + 1}` });
    text(s, ex, { x: 8.1, y: y + 0.2, w: 4.4, h: 0.65, fontFace: MONO, fontSize: 14, valign: "middle", color: MUTED });
  });
  badge(s, "LuQuote", M, 5.6);
  text(s, "Commas inside a title are quoted, never split", { x: M + 0.9, y: 5.6, w: 10, h: 0.62,
       fontSize: 22, bold: true, valign: "middle" });
  s.addNotes("Each file has a header row. Records link by ID: a song points to its playlist, and its listening record shares its Song ID. Python's csv module quotes values containing commas, so a title like Quiet, Streets stays one field.");

  // ---------------- 6. Safe saving ----------------
  s = content("No Data Lost", "Design");
  const steps = [
    ["Update memory", [{ text: "Only after every prompt is answered", options: {} }]],
    ["Write a temp file", [{ text: "songs.txt.tmp", options: { fontFace: MONO } }]],
    ["Swap it in", [{ text: "os.replace()", options: { fontFace: MONO } }, { text: " in one step", options: {} }]],
    ["Repeat", [{ text: "For each of the three files", options: {} }]],
  ];
  const sg = 0.5, sw = (CW - 3 * sg) / 4;
  steps.forEach(([head, body], i) => {
    const x = M + i * (sw + sg), y = 1.75;
    card(s, x, y, sw, 3.2, { name: `save-step-${i + 1}` });
    s.addShape(pres.shapes.OVAL, { x: x + 0.3, y: y + 0.35, w: 0.55, h: 0.55, fill: { color: FG },
      line: { type: "none" }, objectName: `save-step-${i + 1}-num` });
    text(s, String(i + 1), { x: x + 0.3, y: y + 0.35, w: 0.55, h: 0.55, fontSize: 18, bold: true,
         color: CARD, align: "center", valign: "middle" });
    text(s, head, { x: x + 0.3, y: y + 1.1, w: sw - 0.6, h: 0.85, fontSize: 22, bold: true });
    text(s, body, { x: x + 0.3, y: y + 2.05, w: sw - 0.6, h: 0.95, fontSize: 18, color: MUTED });
    if (i < 3) arrowRight(s, x + sw + 0.1, y + 1.6, sg - 0.2);
  });
  card(s, M, 5.25, CW, 1.3, { name: "save-outcome" });
  badge(s, "LuShieldCheck", M + 0.35, 5.59);
  text(s, "A crash mid-save leaves the old file complete", { x: M + 1.25, y: 5.25, w: CW - 1.6, h: 1.3,
       fontSize: 22, bold: true, valign: "middle" });
  s.addNotes("Opening a file for writing empties it, so writing straight into songs.txt is risky. We write a temporary file first and swap it in with os.replace, which happens in one step.");

  // ---------------- 7. Integrity ----------------
  s = content("Recovery, Built-In", "Design");
  const warn = (t) => [["[!] ", "FFAE04"], [t, "FFFFFF"]];
  const fix = (t) => [["    Repair: " + t, "A4A4A4"]];
  terminal(s, M, 1.6, CW, 2.85, [
    warn("listening.txt, line 2: Song S002 has an invalid play count 'abc'"),
    fix("Reset the play count to 0"),
    warn("listening.txt, line 3: Listening record for song 'GHOST', which does not exist"),
    fix("Remove this line"),
    warn("listening.txt, line 4: Expected 3 values but found 1"),
    fix("Remove this line"),
    "",
    "1. Back up the files, then repair them as listed above",
    "2. Leave the files unchanged and exit",
  ], 15, "integrity-terminal");
  const tiers = [
    ["LuCircleCheck", "Notices", [{ text: "Small issues, fixed automatically", options: {} }]],
    ["LuTriangleAlert", "Problems", [{ text: "Listed by file and line, never fixed silently", options: {} }]],
    ["LuArchive", "Backup first", [{ text: "Copied to ", options: {} },
      { text: "data/backups", options: { fontFace: MONO } }, { text: " before repair", options: {} }]],
  ];
  const tw = (CW - 2 * 0.3) / 3;
  tiers.forEach(([icon, head, body], i) => {
    const x = M + i * (tw + 0.3), y = 4.7;
    card(s, x, y, tw, 1.95, { name: `integrity-${head}` });
    badge(s, icon, x + 0.3, y + 0.3);
    text(s, head, { x: x + 1.15, y: y + 0.3, w: tw - 1.4, h: 0.5, fontSize: 22, bold: true });
    text(s, body, { x: x + 1.15, y: y + 0.85, w: tw - 1.4, h: 1.1, fontSize: 18, color: MUTED });
  });
  s.addNotes("Real output from a deliberately damaged listening.txt. Every line of every file is checked before use. The user chooses to back up and repair, or to exit with the files untouched.");

  // ---------------- 8. Add a song ----------------
  pres.addSection({ title: "Features" });
  s = content("Every Field, Checked", "Features");
  const addSteps = [
    ["Song ID", "Must be unique; the next free ID is suggested"],
    ["Title and artist", "Warns if the same song already exists"],
    ["Genre", "Reuses an existing spelling, so k-pop becomes K-Pop"],
    ["Playlist", "Must be one of the playlists listed"],
    ["Save", "Stored with 0 plays and a rating of 0"],
  ];
  addSteps.forEach(([head, body], i) => {
    const y = 1.65 + i * 1.0;
    card(s, M, y, CW, 0.8, { name: `add-step-${i + 1}` });
    s.addShape(pres.shapes.OVAL, { x: M + 0.25, y: y + 0.15, w: 0.5, h: 0.5, fill: { color: FG },
      line: { type: "none" }, objectName: `add-step-${i + 1}-num` });
    text(s, String(i + 1), { x: M + 0.25, y: y + 0.15, w: 0.5, h: 0.5, fontSize: 18, bold: true,
         color: CARD, align: "center", valign: "middle" });
    text(s, head, { x: M + 1.05, y, w: 3.2, h: 0.8, fontSize: 22, bold: true, valign: "middle" });
    text(s, body, { x: 4.6, y, w: 8.0, h: 0.8, fontSize: 18, color: MUTED, valign: "middle" });
  });
  s.addNotes("Every prompt re-asks until the answer is valid. Nothing is stored until the last answer, so typing cancel at any point leaves the library unchanged.");

  // ---------------- 9. Update and delete ----------------
  s = content("Ask Before Changing", "Features");
  const ud = [
    ["LuPencil", "Update", ["Enter keeps the current value", "Shows each change, old to new", "Saves only after you confirm"],
     ["artist: Mira  ->  Mira X", "playlist: P01  ->  P02"]],
    ["LuTrash2", "Delete", ["Shows the song before deleting", "Accepts only y or n", "Removes its listening record too"],
     ["Song ID  : S001", "Title    : Midnight Drive"]],
  ];
  const uw = (CW - 0.4) / 2;
  ud.forEach(([icon, head, bullets, term], i) => {
    const x = M + i * (uw + 0.4), y = 1.85;
    card(s, x, y, uw, 4.6, { name: `${head.toLowerCase()}-card` });
    badge(s, icon, x + 0.4, y + 0.4);
    text(s, head, { x: x + 1.25, y: y + 0.4, w: uw - 1.6, h: 0.62, fontSize: 24, bold: true, valign: "middle" });
    text(s, bullets.map((b, j) => ({ text: b, options: { bullet: { indent: 18 }, breakLine: j < bullets.length - 1 } })),
         { x: x + 0.4, y: y + 1.35, w: uw - 0.8, h: 1.8, fontSize: 18, paraSpaceAfter: 10 });
    terminal(s, x + 0.4, y + 3.05, uw - 0.8, 1.15, term, 16, `${head.toLowerCase()}-terminal`);
  });
  s.addNotes("Both screens come from the program. An update lists exactly what will change before saving. A delete shows the song first and also removes its listening record, so no orphaned data is left.");

  // ---------------- 10. Log listening ----------------
  s = content("Listening, Logged", "Features");
  const tiles = [["0", "before", false], ["3", "new plays", false], ["3", "total", true]];
  const tW = 2.3, tY = 1.75, tH = 1.9;
  tiles.forEach(([n, label, dark], i) => {
    const x = M + i * (tW + 0.6);
    card(s, x, tY, tW, tH, { name: `plays-${label}`, fill: dark ? FG : CARD, noLine: dark });
    text(s, n, { x, y: tY + 0.3, w: tW, h: 0.8, fontSize: 36, bold: true, align: "center", color: dark ? CARD : FG });
    text(s, label, { x, y: tY + 1.1, w: tW, h: 0.5, fontSize: 18, align: "center", color: dark ? GREY : MUTED });
    if (i < 2) text(s, i === 0 ? "+" : "=", { x: x + tW, y: tY, w: 0.6, h: tH, fontSize: 36, bold: true,
                   align: "center", valign: "middle", color: MUTED });
  });
  const rX = M + 3 * (tW + 0.6) + 0.1, rW = W - M - rX;
  card(s, rX, tY, rW, tH, { name: "rating-tile" });
  text(s, "4/5", { x: rX, y: tY + 0.3, w: rW, h: 0.8, fontSize: 36, bold: true, align: "center" });
  text(s, "new rating", { x: rX, y: tY + 1.1, w: rW, h: 0.5, fontSize: 18, align: "center", color: MUTED });
  const rules = ["New plays: a whole number from 1 to 10,000", "Rating: a whole number from 1 to 5",
                 "Anything else is rejected and asked again"];
  text(s, rules.map((b, j) => ({ text: b, options: { bullet: { indent: 18 }, breakLine: j < rules.length - 1 } })),
       { x: M, y: 4.0, w: CW, h: 1.3, fontSize: 18, paraSpaceAfter: 8 });
  terminal(s, M, 5.5, CW, 0.95, [[["[OK] ", "FFAE04"],
    ["Logged 3 play(s) for 'Midnight Drive'. Play count: 0 -> 3. Rating: 4/5.", "FFFFFF"]]], 15, "log-terminal");
  s.addNotes("New plays are added to the stored count; the new rating replaces the old one. In testing, x, 0 and a rating of 7 were all rejected.");

  // ---------------- 11. Display playlist ----------------
  s = content("Playlists at a Glance", "Features");
  terminal(s, M, 2.45, 8.0, 3.0, [
    "Night Vibes  |  Mood: Chill  |  2 song(s)", "",
    [["# | ID   | Title          | Artist | Genre | Plays | Rating", "A4A4A4"]],
    [["--+------+----------------+--------+-------+-------+-------", "747474"]],
    "1 | S001 | Midnight Drive | Nova   | Pop   |     3 |    4/5",
    "2 | S002 | Quiet, Streets | Mira   | lo-fi |     5 |    2/5", "",
    "Total plays in this playlist: 8",
  ], 15, "display-terminal");
  const disp = [["A to Z, ignoring capitals", "apple sorts before Zebra"],
                ["Unrated songs show -", "instead of a rating of 0"],
                ["Long text is shortened", "with ... so columns stay aligned"]];
  disp.forEach(([head, body], i) => {
    const y = 2.25 + i * 1.3;
    text(s, head, { x: 9.0, y, w: 3.75, h: 0.5, fontSize: 22, bold: true });
    text(s, body, { x: 9.0, y: y + 0.55, w: 3.75, h: 0.8, fontSize: 18, color: MUTED });
  });
  s.addNotes("The user picks a playlist from a list. Songs are sorted by title ignoring capitals and printed with artist, genre, plays and rating, then the playlist's total plays.");

  // ---------------- 12. Summary ----------------
  s = content("Your Listening, Wrapped", "Features");
  const head = (t) => [[t, "FFAE04"]];
  terminal(s, M, 1.6, 6.9, 5.05, [
    head("OVERVIEW"),
    "  Total songs      : 2", "  Total playlists  : 2", "  Total plays      : 8", "",
    head("SONGS PER PLAYLIST"),
    "  Playlist    | Mood  | Songs | Plays",
    "  Night Vibes | Chill |     2 |     8",
    "  Focus Flow  | Study |     0 |     0", "",
    head("MOST-PLAYED SONG"),
    "  Quiet, Streets by Mira (5 plays, rating 2/5)", "",
    head("TOP GENRE BY PLAYS"),
    "  lo-fi (5 plays, 62% of all listening)",
  ], 15, "summary-terminal");
  const sumCards = [
    ["Option 6", [{ text: "Prints the summary on screen", options: {} }]],
    ["Option 7", [{ text: "Saves the same text to ", options: {} }, { text: "exports/summary.txt", options: { fontFace: MONO } }]],
    ["Ties", [{ text: "Every tied song or genre is listed", options: {} }]],
  ];
  sumCards.forEach(([h, body], i) => {
    const x = 7.9, y = 1.6 + i * 1.75, w = W - M - x;
    card(s, x, y, w, 1.55, { name: `summary-${i + 1}` });
    text(s, h, { x: x + 0.35, y: y + 0.25, w: w - 0.7, h: 0.5, fontSize: 22, bold: true });
    text(s, body, { x: x + 0.35, y: y + 0.8, w: w - 0.7, h: 0.65, fontSize: 18, color: MUTED });
  });
  s.addNotes("Excerpt of a real summary. Options 6 and 7 use the same function, so the screen and the file always match. The export asks before overwriting an existing file.");

  // ---------------- 13. Validation ----------------
  pres.addSection({ title: "Quality" });
  s = content("Crash-Proof Input", "Quality");
  const vrules = [["Menu choice", "0 to 10 only"], ["IDs", "Letters and digits, unique"],
                  ["Text fields", "1 to 50 printable characters"], ["Plays", "Whole number, 1 to 10,000"],
                  ["Rating", "Whole number, 1 to 5"], ["File names", "Windows-safe characters only"]];
  const vw = (CW - 2 * 0.3) / 3;
  vrules.forEach(([h, b], i) => {
    const x = M + (i % 3) * (vw + 0.3), y = 1.6 + Math.floor(i / 3) * 1.7;
    card(s, x, y, vw, 1.45, { name: `rule-${i + 1}` });
    text(s, h, { x: x + 0.35, y: y + 0.25, w: vw - 0.7, h: 0.45, fontSize: 22, bold: true });
    text(s, b, { x: x + 0.35, y: y + 0.75, w: vw - 0.7, h: 0.45, fontSize: 18, color: MUTED });
  });
  card(s, M, 5.15, CW, 1.5, { name: "cancel-banner", fill: FG, noLine: true });
  badge(s, "LuCircleX", M + 0.4, 5.59, 0.62, true);
  // "Type [cancel] at any prompt to back out" with cancel as an inline-code pill.
  // Widths measured from Geist Bold 24pt ("Type" = 0.79in) and Geist Mono 20pt ("cancel" = 1.0in).
  const lx = M + 1.3, lineY = 5.3, lineH = 0.6, gap = 0.14;
  const cxX = lx + 0.79 + gap, cxW = 1.0 + 0.3, cxH = 0.46;
  text(s, "Type", { x: lx, y: lineY, w: 0.95, h: lineH, fontSize: 24, bold: true, color: CARD, valign: "middle" });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: cxX, y: lineY + (lineH - cxH) / 2, w: cxW, h: cxH,
    rectRadius: 0.08, fill: { color: "333333" }, line: { type: "none" }, objectName: "cancel-code" });
  text(s, "cancel", { x: cxX, y: lineY + (lineH - cxH) / 2, w: cxW, h: cxH, fontFace: MONO, fontSize: 20,
       color: CARD, align: "center", valign: "middle" });
  text(s, "at any prompt to back out", { x: cxX + cxW + gap, y: lineY, w: M + CW - 0.4 - (cxX + cxW + gap),
       h: lineH, fontSize: 24, bold: true, color: CARD, valign: "middle" });
  text(s, "Nothing changes until the last answer is given", { x: M + 1.3, y: 5.9, w: CW - 1.7, h: 0.5,
       fontSize: 18, color: GREY });
  s.addNotes("All prompts go through one input module, so every rule is written once. The main loop also catches Ctrl+C, end of input and any unexpected error, so the program never stops with a traceback.");

  // ---------------- 14. Testing ----------------
  s = content("21 Tests, Zero Crashes", "Quality");
  [["21", "tests passed"], ["0", "crashes"]].forEach(([n, l], i) => {
    const y = 1.65 + i * 2.55;
    card(s, M, y, 3.4, 2.3, { name: `test-stat-${i + 1}` });
    text(s, n, { x: M + 0.4, y: y + 0.45, w: 2.6, h: 0.8, fontSize: 36, bold: true });
    text(s, l, { x: M + 0.4, y: y + 1.3, w: 2.6, h: 0.5, fontSize: 20, color: MUTED });
  });
  const hdr = { bold: true, color: FG, fill: { color: SOFT } };
  const rows = [
    [{ text: "Input", options: hdr }, { text: "Result", options: hdr }],
    [{ text: "99 at the menu" }, { text: "Error shown, menu redrawn" }],
    [{ text: "Quiet, Streets as a title" }, { text: "Saved and reloaded as one field" }],
    [{ text: "A rating of 7" }, { text: "Rejected and asked again" }],
    [{ text: "cancel part-way through" }, { text: "No changes made" }],
    [{ text: "Input ends mid-prompt" }, { text: "Program exits cleanly" }],
    [{ text: "Damaged listening.txt" }, { text: "Four problems listed, file untouched" }],
  ];
  const tX = 4.4, tWd = W - M - tX;
  s.addTable(rows, { x: tX, y: 1.65, w: tWd, colW: [tWd * 0.42, tWd * 0.58], fontSize: 18, color: FG,
    fontFace: "Geist", rowH: 0.69, valign: "middle", margin: [0.05, 0.2, 0.05, 0.2],
    border: { type: "solid", pt: 0.75, color: "E4E4E4" }, fill: { color: "FFFFFF" }, objectName: "test-table" });
  s.addNotes("Tests were run with scripted input from empty data files, then on a corrupted file. After each test the data files were checked directly. The report lists all 21.");

  // ---------------- 15. Limits & next ----------------
  s = content("What Comes Next", "Quality");
  const cols = [
    ["LuBan", "Limits today", ["One playlist per song", "Playlists can't be renamed or deleted",
      "No dates on plays, so no monthly summary", "One user at a time"]],
    ["LuArrowRight", "Next steps", ["Rename and delete playlists", "Songs in several playlists",
      "Dated history for a yearly Wrapped", "Automated unit tests"]],
  ];
  cols.forEach(([icon, h, items], i) => {
    const x = M + i * (uw + 0.4), y = 1.85;
    card(s, x, y, uw, 4.4, { name: `limits-${i + 1}` });
    badge(s, icon, x + 0.4, y + 0.4);
    text(s, h, { x: x + 1.25, y: y + 0.4, w: uw - 1.6, h: 0.62, fontSize: 24, bold: true, valign: "middle" });
    text(s, items.map((b, j) => ({ text: b, options: { bullet: { indent: 18 }, breakLine: j < items.length - 1 } })),
         { x: x + 0.4, y: y + 1.4, w: uw - 0.8, h: 2.7, fontSize: 20, paraSpaceAfter: 14 });
  });
  s.addNotes("One playlist per song follows the data format in the brief. Recording when each play happened would unlock a Spotify Wrapped style yearly summary.");

  // ---------------- 16. Closing ----------------
  pres.addSection({ title: "Close" });
  s = pres.addSlide({ masterName: "CLOSING_DARK", sectionTitle: "Close" });
  text(s, "Thank you", { x: 0.8, y: 2.0, w: 7.4, h: 1.1, fontSize: 60, bold: true, color: CARD,
       charSpacing: -2, valign: "bottom", objectName: "closing-title" });
  text(s, "Questions?", { x: 0.8, y: 3.35, w: 7.4, h: 0.6, fontSize: 28, color: GREY, objectName: "closing-sub" });
  s.addNotes("Thank the audience and invite questions.");

  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
}

build().catch((e) => { console.error(e); process.exit(1); });
